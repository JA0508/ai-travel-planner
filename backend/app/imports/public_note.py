"""Transient preview of public Xiaohongshu note metadata, without cookies or JavaScript."""
import re
from collections import deque
from dataclasses import replace
from html.parser import HTMLParser
from threading import Lock
from time import monotonic
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.concurrency import run_in_threadpool

from app.api.routes.trips import validate_write_origin
from app.core.runtime_config import get_import_url_enabled
from app.imports.dependencies import get_url_fetcher
from app.imports.url_fetcher import RawHTTPResponse, SecureURLFetcher, decode_content
from app.imports.url_policy import NormalizedURL, URLNetworkPolicy
from app.trips.errors import TripError

router = APIRouter(tags=["imports"])
_SHORT = {"xhslink.com", "www.xhslink.com"}
_LONG = {"xiaohongshu.com", "www.xiaohongshu.com"}
_WALL = re.compile(r"登录后|请登录|扫码登录|安全验证|访问受限|笔记不存在|暂时无法浏览|login required|log in to", re.I)
_attempts: deque[float] = deque(maxlen=30)
_lock = Lock()


class NoteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(min_length=1, max_length=4096)


class NotePreview(BaseModel):
    text: str = Field(min_length=1, max_length=12000)


def _check_url(value: str) -> None:
    if len(value) > 4096 or re.search(r"[\s\x00-\x1f\x7f\\]", value):
        raise ValueError("Invalid URL")


class NotePolicy(URLNetworkPolicy):
    def normalize_url(self, raw_url: str) -> NormalizedURL:
        _check_url(raw_url)
        url = super().normalize_url(raw_url)
        if url.scheme != "https" or url.port != 443 or url.host not in _SHORT | _LONG:
            raise ValueError("Unsupported host")
        pattern = r"/(?:[ao]/)?[\w-]+/?" if url.host in _SHORT else r"/(?:explore|discovery/item)/[\w-]+/?"
        if url.path != "/robots.txt" and not re.fullmatch(pattern, url.path, re.ASCII):
            raise ValueError("Unsupported path")
        return url

    def validate_redirect(self, *, from_url: NormalizedURL, location: str) -> NormalizedURL:
        _check_url(location)
        target = super().validate_redirect(from_url=from_url, location=location)
        if target.path == "/robots.txt":
            raise ValueError("Unsupported redirect")
        return target


class NotePolicyUnavailable(ValueError):
    pass


class _NoteFetcher(SecureURLFetcher):
    def _validated_get(self, url: NormalizedURL) -> RawHTTPResponse:
        response = super()._validated_get(url)
        if url.path != "/robots.txt":
            return response
        # The shared parser expects uncompressed rules and only reads the first 256 KiB.
        if response.status_code != 200:
            raise NotePolicyUnavailable("Robots policy unavailable")
        rules = decode_content(response.body, response.headers.get("content-encoding"), limits=self.limits)
        if len(rules) > 256 * 1024 or not re.search(r"(?im)^user-agent\s*:", rules.decode("utf-8")):
            raise NotePolicyUnavailable("Robots policy unreadable")
        return replace(response, body=rules)


class _Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = {}
        self.title = False
        self.blocked = False

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "title":
            self.title = True
        if tag == "input" and attributes.get("type") == "password":
            self.blocked = True
        if tag == "meta":
            key = (attributes.get("property") or attributes.get("name") or "").lower()
            if key in ("og:title", "og:description", "description"):
                self.fields[key] = (attributes.get("content") or "").strip()

    def handle_endtag(self, tag):
        if tag == "title":
            self.title = False

    def handle_data(self, data):
        if self.title and ("登录" in data or "login" in data.lower()):
            self.blocked = True
        if self.cdata_elem is None and _WALL.search(data):
            self.blocked = True


def read_public_note(raw_url: str) -> NotePreview:
    configured = get_url_fetcher()
    policy = NotePolicy(allowed_ports=configured.policy.allowed_ports)
    limits = replace(configured.limits, robots_fail_closed=True, max_redirects=min(3, configured.limits.max_redirects))
    fetcher = _NoteFetcher(
        policy=policy, limits=limits, resolver=configured.resolver,
        transport=configured.transport, user_agent=configured.user_agent,
    )
    url = policy.normalize_url(re.sub("^http://", "https://", raw_url, flags=re.I))
    if url.path == "/robots.txt":
        raise ValueError("Not a note")
    document = fetcher.fetch(url.normalized_url)
    if urlsplit(document.final_url).hostname not in _LONG or document.content_type == "text/plain":
        raise ValueError("Not a note")
    parser = _Metadata()
    parser.feed(document.body.decode("utf-8"))
    parser.close()
    title = parser.fields.get("og:title", "")
    description = parser.fields.get("og:description") or parser.fields.get("description")
    if parser.blocked or not description or _WALL.search(title + description):
        raise ValueError("Public description unavailable")
    return NotePreview(text="\n".join(dict.fromkeys((title, description))).strip())


@router.post(
    "/imports/public-note",
    response_model=NotePreview,
    openapi_extra={"requestBody": {
        "required": True,
        "content": {"application/json": {"schema": NoteRequest.model_json_schema()}},
    }},
)
async def public_note(request: Request, response: Response):
    if error := validate_write_origin(request):
        return error
    if not get_import_url_enabled():
        raise HTTPException(503, "public_note_disabled")
    if request.headers.get("content-type", "").split(";")[0].strip() != "application/json":
        raise HTTPException(415, "public_note_invalid")
    # Bound even chunked requests and avoid echoing private query values in validation errors.
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 8192:
            raise HTTPException(413, "public_note_too_large")
        body.extend(chunk)
    try:
        payload = NoteRequest.model_validate_json(body)
    except ValidationError:
        raise HTTPException(422, "public_note_invalid") from None
    with _lock:
        now = monotonic()
        if len(_attempts) == _attempts.maxlen and now - _attempts[0] < 60:
            raise HTTPException(429, "public_note_busy")
        _attempts.append(now)
    response.headers["Cache-Control"] = "no-store"
    try:
        return await run_in_threadpool(read_public_note, payload.url)
    except NotePolicyUnavailable:
        raise HTTPException(422, "public_note_policy_unavailable") from None
    except (TripError, ValueError, OSError, AssertionError):
        raise HTTPException(422, "public_note_unavailable") from None
