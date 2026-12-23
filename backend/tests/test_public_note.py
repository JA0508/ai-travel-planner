import gzip
from collections import deque

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.imports import public_note
from app.imports.url_fetcher import FixtureHTTPTransport, FixtureHostResolver, FixturePage, SecureURLFetcher

SHORT = "https://xhslink.com/a/AB"
NOTE = "https://www.xiaohongshu.com/discovery/item/123?xsec_token=private"
ROBOTS = "https://www.xiaohongshu.com/robots.txt"
ALLOW = FixturePage(body=b"User-agent: *\nAllow: /")
ENDPOINT = "/imports/public-note"


@pytest.fixture
def preview(monkeypatch):
    monkeypatch.setattr(public_note, "_attempts", deque(maxlen=30))
    pages = {
        "https://xhslink.com/robots.txt": ALLOW,
        SHORT: FixturePage(302, {"location": NOTE}),
        ROBOTS: ALLOW,
        NOTE: FixturePage(body='<meta property="og:title" content="上海"><meta name="description" content="豫园 &amp; 外滩"><script>private</script>'.encode()),
    }
    transport = FixtureHTTPTransport(pages)
    resolver = FixtureHostResolver({host: ["93.184.216.34"] for host in ("xhslink.com", "www.xiaohongshu.com")})
    monkeypatch.setattr(public_note, "get_url_fetcher", lambda: SecureURLFetcher(transport=transport, resolver=resolver))
    monkeypatch.setenv("IMPORT_URL_ENABLED", "true")
    app = FastAPI()
    app.include_router(public_note.router)
    return TestClient(app), pages


def test_preview(preview):
    client, _ = preview
    response = client.post(ENDPOINT, json={"url": SHORT.replace("https:", "http:")})
    assert response.json() == {"text": "上海\n豫园 & 外滩"}
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("target", [
    "https://xhslink.com.evil.com/a/AB", "https://www.xiaohongshu.com/login",
    "https://127.0.0.1/", "https://www.xiaohongshu.com:8443/explore/abc", NOTE+"\r\nX: leaked",
    "https://www.xiaohongshu.com/explore/abc?token=private",
])
def test_disallowed_each_hop(preview, target):
    client, pages = preview
    pages[SHORT] = FixturePage(302, {"location": target})
    for url in (target, SHORT):
        response = client.post(ENDPOINT, json={"url": url})
        assert response.status_code == 422
        assert "private" not in response.text


@pytest.mark.parametrize("page", [
    FixturePage(404), FixturePage(body=b"<html>login</html>"),
    FixturePage(headers={"content-encoding": "gzip"}, body=gzip.compress(b"User-agent: *\nDisallow: /")),
    FixturePage(403), FixturePage(503), FixturePage(body=b"User-agent: *\nDisallow: /"),
])
def test_robots_block_target(preview, page):
    client, pages = preview
    pages[ROBOTS] = page
    assert client.post(ENDPOINT, json={"url": SHORT}).status_code == 422


@pytest.mark.parametrize("body", [
    '<meta name="description" content="private">请登录后查看',
    '<script>private</script>', '<title>登录</title><meta name="description" content="private">',
])
def test_no_login_or_script_content(preview, body):
    client, pages = preview
    pages[NOTE] = FixturePage(body=body.encode())
    response = client.post(ENDPOINT, json={"url": NOTE})
    assert response.status_code == 422
    assert "private" not in response.text


def test_controls(preview, monkeypatch):
    client, _ = preview
    monkeypatch.setenv("TRIP_ALLOWED_ORIGINS", "https://app.example")
    assert client.post(ENDPOINT, json={"url": NOTE}, headers={"Origin": "https://other.example"}).status_code == 403
    monkeypatch.setenv("IMPORT_URL_ENABLED", "false")
    assert client.post(ENDPOINT, json={"url": NOTE}).status_code == 503


def test_limits_and_no_input_echo(preview, monkeypatch):
    client, _ = preview
    assert client.post(ENDPOINT, content=b"private").status_code == 415
    assert client.post(ENDPOINT, json={"url": NOTE * 300}).status_code == 413
    invalid = client.post(ENDPOINT, json={"url": [NOTE]})
    assert invalid.status_code == 422 and "private" not in invalid.text
    monkeypatch.setattr(public_note, "_attempts", deque(maxlen=1))
    assert client.post(ENDPOINT, json={"url": NOTE}).status_code == 200
    assert client.post(ENDPOINT, json={"url": NOTE}).status_code == 429


def test_wechat_o_share_keeps_redirect_validation(preview):
    client, pages = preview
    link = "https://xhslink.com/o/example"
    pages[link] = pages[SHORT]
    assert client.post(ENDPOINT, json={"url": link}).status_code == 200
    pages[link] = FixturePage(302, {"location": "https://example.com/explore/example"})
    assert client.post(ENDPOINT, json={"url": link}).status_code == 422
    pages[link + "/extra"] = pages[SHORT]
    assert client.post(ENDPOINT, json={"url": link + "/extra"}).status_code == 422


def test_missing_short_host_policy_is_distinct_from_an_unreadable_note(preview):
    client, pages = preview
    pages["https://xhslink.com/robots.txt"] = FixturePage(404)
    result = client.post(ENDPOINT, json={"url": SHORT})
    assert result.status_code == 422
    assert result.json()["detail"] == "public_note_policy_unavailable"
