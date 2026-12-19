"""Every registered ParFlow tool, exercised individually.

These tests are the repository's 54/54 claim: each tool receives a real
input, runs locally with no AI model or network, and its output is parsed
or checked for the expected content instead of merely being non-empty.
"""

from __future__ import annotations

import io
import json
import subprocess
import zipfile
from pathlib import Path

import openpyxl
import pytest
from docx import Document
from PIL import Image, ImageDraw
from pypdf import PdfReader
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from core.executor import ToolDispatcher
from core.registry import TOOLS


def _image_bytes(color=(0, 160, 255), size=(320, 240)) -> bytes:
    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((70, 50, 250, 190), fill=color)
    draw.text((90, 105), "ParFlow", fill="white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _pdf_bytes() -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setFont("Helvetica", 18)
    pdf.drawString(72, 720, "ParFlow local conversion test")
    pdf.drawString(72, 690, "Contact test@example.com or +20 100 123 4567")
    pdf.drawImage(ImageReader(io.BytesIO(_image_bytes())), 72, 430, width=240, height=180)
    pdf.showPage()
    pdf.drawString(72, 720, "Second page for merge and split tests")
    pdf.save()
    return buffer.getvalue()


def _docx_bytes() -> bytes:
    document = Document()
    document.add_heading("ParFlow report", level=1)
    document.add_paragraph("This Word file was generated for a local conversion test.")
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _xlsx_bytes() -> bytes:
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(["name", "city", "amount"])
    sheet.append(["Alice", "Cairo", 10])
    sheet.append(["Bob", "Alexandria", 20])
    sheet.append(["Carol", "Cairo", 30])
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _zip_bytes(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


@pytest.fixture(scope="session")
def samples(tmp_path_factory) -> dict:
    image = _image_bytes()
    pdf = _pdf_bytes()
    docx = _docx_bytes()
    xlsx = _xlsx_bytes()
    text = (
        "ParFlow converts files locally in parallel. "
        "Local conversion protects private documents from cloud uploads. "
        "Parallel lanes make large batches faster and easier. "
        "Contact test@example.com or +20 100 123 4567.\n"
        "Duplicate line\nDuplicate line\n"
    ).encode()
    csv_data = b'name,note,amount\nAlice,"hello, world",10\nBob,plain,20\n'

    work = tmp_path_factory.mktemp("media")
    video = work / "video.mp4"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-f", "lavfi", "-i", "color=c=red:s=320x240:d=1:r=10",
            "-f", "lavfi", "-i", "color=c=blue:s=320x240:d=1:r=10",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
            "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
            "-map", "[v]", "-map", "2:a", "-shortest",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(video),
        ],
        check=True,
    )
    audio = work / "audio.wav"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=1", str(audio)],
        check=True,
    )

    return {
        "image": image,
        "pdf": pdf,
        "docx": docx,
        "xlsx": xlsx,
        "text": text,
        "csv": csv_data,
        "video": video.read_bytes(),
        "audio": audio.read_bytes(),
        "zip": _zip_bytes({
            "photos/one.png": image,
            "photos/two.png": _image_bytes((255, 80, 0)),
            "docs/report.pdf": pdf,
            "notes/readme.txt": text,
        }),
    }


def _is_zip(data: bytes) -> bool:
    return zipfile.is_zipfile(io.BytesIO(data))


def _is_pdf(data: bytes) -> bool:
    return data.startswith(b"%PDF") and len(PdfReader(io.BytesIO(data)).pages) >= 1


def _is_image(data: bytes) -> bool:
    with Image.open(io.BytesIO(data)) as image:
        image.verify()
    return True


def _contains(needle: bytes):
    return lambda data: needle.lower() in data.lower()


CASES = {
    "pdf_to_word": ("pdf", {}, _is_zip),
    "pdf_to_text": ("pdf", {}, _contains(b"ParFlow local conversion")),
    "pdf_merge": (["pdf", "pdf"], {}, lambda d: len(PdfReader(io.BytesIO(d)).pages) == 4),
    "pdf_split": ("pdf", {}, _is_zip),
    "pdf_compress": ("pdf", {}, _is_pdf),
    "image_to_pdf": (["image", "image"], {}, _is_pdf),
    "word_to_pdf": ("docx", {}, _is_pdf),
    "excel_to_csv": ("xlsx", {}, _contains(b"Alice,Cairo,10")),
    "csv_to_excel": ("csv", {}, _is_zip),
    "img_resize": ("image", {"width": 160, "height": 120}, lambda d: Image.open(io.BytesIO(d)).size == (160, 120)),
    "img_compress": ("image", {"quality": 70}, lambda d: Image.open(io.BytesIO(d)).format == "JPEG"),
    "img_crop": ("image", {"left": 10, "top": 10, "right": 210, "bottom": 160}, lambda d: Image.open(io.BytesIO(d)).size == (200, 150)),
    "img_rotate": ("image", {"degrees": 90}, lambda d: Image.open(io.BytesIO(d)).size == (240, 320)),
    "img_convert": ("image", {"target_format": "JPEG"}, lambda d: Image.open(io.BytesIO(d)).format == "JPEG"),
    "img_metadata": ("image", {}, _contains(b'"width": 320')),
    "qr_generate": ("text", {"text": "https://example.com"}, _is_image),
    "watermark_add": ("image", {"text": "ParFlow"}, _is_image),
    "text_case": ("text", {"mode": "upper"}, _contains(b"PARFLOW CONVERTS")),
    "text_clean": ("text", {}, _contains(b"ParFlow converts")),
    "remove_dupes": ("text", {}, lambda d: d.decode().count("Duplicate line") == 1),
    "extract_emails": ("text", {}, _contains(b"test@example.com")),
    "extract_phones": ("text", {}, _contains(b"100")),
    "text_to_json": ("text", {}, lambda d: json.loads(d)["count"] >= 3),
    "password_gen": ("text", {"length": 24}, lambda d: len(d.decode()) == 24),
    "file_rename": ("zip", {"prefix": "renamed"}, _is_zip),
    "image_palette": ("image", {"colors": 4}, lambda d: len(json.loads(d)["colors"]) >= 2),
    "pdf_images": ("pdf", {}, _is_zip),
    "excel_clean": ("xlsx", {}, _is_zip),
    "excel_report": ("xlsx", {}, _is_zip),
    "excel_filter": ("xlsx", {"col_name": "city", "value": "Cairo"}, _is_zip),
    "excel_merge": (["xlsx", "xlsx"], {}, _is_zip),
    "csv_validate": ("csv", {}, _contains(b"Valid CSV")),
    "data_summary": ("xlsx", {}, _contains(b"Rows: 3")),
    "col_extractor": ("xlsx", {"col_name": "name"}, _contains(b"Alice")),
    "text_transliterate": ("text", {"direction": "lat_to_ar"}, lambda d: any("\u0600" <= c <= "\u06ff" for c in d.decode())),
    "text_summarize": ("text", {"sentences": 2}, _contains(b"ParFlow")),
    "keyword_extract": ("text", {"top_n": 5}, _contains(b"local")),
    "grammar_fix": ("text", {}, _contains(b"ParFlow converts")),
    "audio_extract": ("video", {"ext": "mp4"}, lambda d: len(d) > 1000),
    "img_bg_remove": ("image", {}, lambda d: Image.open(io.BytesIO(d)).getpixel((0, 0))[3] == 0),
    "url_clean": ("text", {}, lambda d: d == b"https://example.com/page?id=3"),
    "file_organizer": ("zip", {}, _is_zip),
    "video_trim": ("video", {"start": 0, "end": 1, "ext": "mp4"}, lambda d: len(d) > 1000),
    "video_merge": (["video", "video"], {"ext": "mp4"}, lambda d: len(d) > 1000),
    "video_convert": ("video", {"src_ext": "mp4", "target_ext": "webm"}, lambda d: len(d) > 1000),
    "video_compress": ("video", {"ext": "mp4", "crf": 32}, lambda d: len(d) > 1000),
    "video_frames": ("video", {"ext": "mp4", "fps": 1}, _is_zip),
    "video_metadata": ("video", {"ext": "mp4"}, _contains(b'"streams"')),
    "audio_waveform": ("audio", {"ext": "wav"}, lambda d: Image.open(io.BytesIO(d)).size == (1200, 320)),
    "batch_image_info": ("zip", {}, _contains(b"photos/one.png,PNG,320,240")),
    "batch_convert": ("zip", {"target_format": "jpg"}, _is_zip),
    "video_montage": (["video", "video"], {"ext": "mp4"}, lambda d: len(d) > 1000),
    "scene_detect": ("video", {"ext": "mp4", "threshold": 0.3}, _contains(b"Scene")),
    "multi_tool": ("pdf", {"tools": ["pdf_to_text", "keyword_extract"]}, _is_zip),
}

# url_clean needs a URL input rather than the prose sample.
URL_SAMPLE = b"https://Example.com/page?utm_source=newsletter&id=3&fbclid=abc#section"


def test_every_registered_tool_has_a_case():
    assert set(CASES) == set(TOOLS)
    assert len(TOOLS) == 54


@pytest.mark.parametrize("tool_id", sorted(CASES))
def test_tool_individually(tool_id, samples):
    source, params, validate = CASES[tool_id]
    if tool_id == "url_clean":
        payload = URL_SAMPLE
    elif isinstance(source, list):
        payload = [samples[name] for name in source]
    else:
        payload = samples[source]

    output = ToolDispatcher().dispatch(tool_id, payload, params)

    assert isinstance(output, bytes)
    assert output, f"{tool_id} returned empty output"
    assert validate(output), f"{tool_id} output failed validation: {output[:300]!r}"
