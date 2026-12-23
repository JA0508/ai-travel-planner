"""Transient screenshot transcription. The caller reviews the text before import."""
import asyncio
import io
import platform
import subprocess
from pathlib import Path
from threading import BoundedSemaphore

from fastapi import APIRouter, HTTPException, Request, Response
from PIL import Image, ImageOps
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from app.api.routes.trips import validate_write_origin

router = APIRouter()
UPLOAD_SECONDS = 12
MAX_BYTES = 8 * 1024 * 1024
MAX_BODY = MAX_BYTES + 16 * 1024
MAX_PIXELS = 16_000_000
_SLOTS = BoundedSemaphore(2)


class NoteText(BaseModel):
    text: str


class _MemoryParser(MultiPartParser):
    # Bound the stream below both versions of Starlette's disk spill threshold.
    spool_max_size = MAX_BODY
    max_file_size = MAX_BODY


async def _bounded_stream(request: Request):
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > MAX_BODY:
            raise HTTPException(413, "截图不能超过 8 MB。")
        yield chunk


async def _read_image(request: Request) -> tuple[bytes, str]:
    if request.headers.get("content-type", "").split(";")[0].lower() != "multipart/form-data":
        raise HTTPException(400, "请上传一张截图。")
    parser = _MemoryParser(request.headers, _bounded_stream(request), max_files=1, max_fields=0)
    try:
        form = await parser.parse()
    except (MultiPartException, ValueError, KeyError) as exc:
        raise HTTPException(400, "请上传一张截图。") from exc
    try:
        file = form.get("file")
        if not isinstance(file, UploadFile):
            raise HTTPException(400, "请上传一张截图。")
        if not file.size or file.size > MAX_BYTES:
            raise HTTPException(413, "请上传不超过 8 MB 的非空截图。")
        return await file.read(), file.content_type or ""
    finally:
        await form.close()


def _normalize(data: bytes, mime: str) -> bytes:
    try:
        with Image.open(io.BytesIO(data), formats=("PNG", "JPEG")) as image:
            if image.get_format_mimetype() != mime or getattr(image, "is_animated", False):
                raise HTTPException(415, "仅支持静态 PNG 或 JPEG 截图。")
            if image.width * image.height > MAX_PIXELS or max(image.size) > 16384:
                raise HTTPException(413, "截图尺寸过大，请裁剪后再试。")
            oriented = ImageOps.exif_transpose(image)
            if "A" in oriented.getbands() or "transparency" in oriented.info:
                rgba = oriented.convert("RGBA")
                rgb = Image.new("RGB", rgba.size, "white")
                rgb.paste(rgba, mask=rgba.getchannel("A"))
            else:
                rgb = oriented.convert("RGB")
            output = io.BytesIO()
            Image.frombytes("RGB", rgb.size, rgb.tobytes()).save(output, "PNG")
            return output.getvalue()
    except Image.DecompressionBombError as exc:
        raise HTTPException(413, "截图尺寸过大，请裁剪后再试。") from exc
    except (OSError, ValueError, SyntaxError) as exc:
        raise HTTPException(415, "截图无法读取，请上传 PNG 或 JPEG。") from exc


def _recognize(data: bytes, mime: str) -> NoteText:
    if platform.system() != "Darwin":
        raise HTTPException(503, "当前服务不支持截图识别，请粘贴文字。")
    image = _normalize(data, mime)
    try:
        result = subprocess.run(
            ["/usr/bin/swift", str(Path(__file__).with_suffix(".swift"))],
            input=image, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=30, check=True,
        )
        text = result.stdout.decode("utf-8").strip()
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(504, "截图识别超时，请裁剪后再试。") from exc
    except (OSError, subprocess.CalledProcessError, UnicodeError) as exc:
        raise HTTPException(503, "截图识别暂不可用，请粘贴文字。") from exc
    if not text:
        raise HTTPException(422, "未识别到文字，请换一张清晰截图。")
    return NoteText(text=text)


# Describe the upload explicitly because parsing is deferred until after admission.
_FILE_SCHEMA = {
    "type": "object",
    "required": ["file"],
    "properties": {"file": {"type": "string", "format": "binary"}},
}


@router.post(
    "/imports/note-ocr",
    response_model=NoteText,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"multipart/form-data": {"schema": _FILE_SCHEMA}},
        }
    },
)
async def note_ocr(request: Request, response: Response):
    if error := validate_write_origin(request):
        return error
    if not _SLOTS.acquire(blocking=False):
        raise HTTPException(429, "截图识别繁忙，请稍后再试。")
    try:
        try:
            data, mime = await asyncio.wait_for(_read_image(request), timeout=UPLOAD_SECONDS)
        except asyncio.TimeoutError:
            raise HTTPException(408, "上传超时，请重试。") from None
        response.headers["Cache-Control"] = "no-store"
        return await run_in_threadpool(_recognize, data, mime)
    finally:
        _SLOTS.release()
