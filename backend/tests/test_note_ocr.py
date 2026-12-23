import io
import subprocess
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

from app.imports import note_ocr


@pytest.fixture
def client(monkeypatch):
    app = FastAPI()
    app.include_router(note_ocr.router)
    monkeypatch.setenv("TRIP_ALLOWED_ORIGINS", "http://localhost:3000")
    monkeypatch.setattr(note_ocr.platform, "system", lambda: "Darwin")
    return TestClient(app)


def picture(fmt="PNG"):
    data = io.BytesIO()
    Image.new("RGB", (128, 128), "white").save(data, fmt)
    return data.getvalue()


def upload(client, data, mime="image/png", **kwargs):
    return client.post("/imports/note-ocr", files={"file": ("note", data, mime)}, **kwargs)


@pytest.mark.parametrize("fmt", ["PNG", "JPEG"])
def test_screenshot(client, monkeypatch, fmt):
    run = Mock(return_value=subprocess.CompletedProcess([], 0, "西安\n大雁塔\n".encode()))
    monkeypatch.setattr(subprocess, "run", run)
    response = upload(client, picture(fmt), "image/" + fmt.lower())
    assert response.json() == {"text": "西安\n大雁塔"}
    assert response.headers["cache-control"] == "no-store"
    assert run.call_args.kwargs["timeout"] > 0
    assert run.call_args.kwargs["input"].startswith(b"\x89PNG")


def test_reject_before_vision(client, monkeypatch):
    run = Mock()
    monkeypatch.setattr(subprocess, "run", run)
    assert upload(client, picture(), headers={"Origin": "https://other.invalid"}).status_code == 403
    assert upload(client, picture(), "image/jpeg").status_code == 415
    assert upload(client, b"abc").status_code == 415
    assert upload(client, picture("GIF"), "image/gif").status_code == 415
    assert client.post("/imports/note-ocr").status_code == 400
    assert upload(client, b"x" * (note_ocr.MAX_BYTES + 1)).status_code == 413
    assert upload(client, b"x" * (note_ocr.MAX_BODY + 1)).status_code == 413
    monkeypatch.setattr(note_ocr, "MAX_PIXELS", 10)
    assert upload(client, picture()).status_code == 413
    run.assert_not_called()


@pytest.mark.parametrize(("error", "status"), [
    (subprocess.TimeoutExpired("private", 10), 504),
    (OSError("private"), 503),
    (subprocess.CalledProcessError(1, "private"), 503),
])
def test_private_errors(client, monkeypatch, error, status):
    monkeypatch.setattr(subprocess, "run", Mock(side_effect=error))
    response = upload(client, picture())
    assert response.status_code == status
    assert "private" not in response.text


def test_no_text_and_unsupported(client, monkeypatch):
    monkeypatch.setattr(subprocess, "run", Mock(return_value=subprocess.CompletedProcess([], 0, b"")))
    assert upload(client, picture()).status_code == 422
    monkeypatch.setattr(note_ocr.platform, "system", lambda: "Linux")
    assert upload(client, picture()).status_code == 503


def test_form_contract_and_busy_response(client, monkeypatch):
    operation = client.get("/openapi.json").json()["paths"]["/imports/note-ocr"]["post"]
    schema = operation["requestBody"]["content"]["multipart/form-data"]["schema"]
    assert schema["required"] == ["file"]
    assert client.post("/imports/note-ocr", files={"other": ("x", b"data")}).status_code == 400
    assert client.post("/imports/note-ocr", headers={"Content-Type": "multipart/form-data"}).status_code == 400
    monkeypatch.setattr(note_ocr, "_SLOTS", note_ocr.BoundedSemaphore(0))
    assert upload(client, picture()).status_code == 429


def test_ocr_flattens_transparent_pixels_on_paper():
    data = io.BytesIO()
    Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(data, "PNG")
    normalized = note_ocr._normalize(data.getvalue(), "image/png")
    with Image.open(io.BytesIO(normalized)) as rgb:
        assert rgb.getpixel((0, 0)) == (255, 255, 255)


def test_stalled_upload_releases_slot(client, monkeypatch):
    import asyncio

    async def stall(request):
        await asyncio.sleep(0.1)

    monkeypatch.setattr(note_ocr, "UPLOAD_SECONDS", 0.01, raising=False)
    monkeypatch.setattr(note_ocr, "_read_image", stall)
    for _ in range(3):
        assert upload(client, picture()).status_code == 408
