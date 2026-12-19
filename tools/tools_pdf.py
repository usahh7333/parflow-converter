"""PDF tools built on permissively licensed local libraries.

The original prototype used PyMuPDF. This public core uses pypdf instead,
so the default install stays small and the project code can be offered
under the MIT licence without bundling an AGPL PDF engine.
"""

import io
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from typing import List

from docx import Document
from PIL import Image
from pypdf import PdfReader, PdfWriter


def _reader(pdf_bytes: bytes) -> PdfReader:
    return PdfReader(io.BytesIO(pdf_bytes))


def _write(writer: PdfWriter) -> bytes:
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def pdf_to_text(pdf_bytes: bytes) -> bytes:
    reader = _reader(pdf_bytes)
    text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
    return text.encode("utf-8")


def pdf_to_word(pdf_bytes: bytes) -> bytes:
    reader = _reader(pdf_bytes)
    document = Document()
    for index, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        if text.strip():
            document.add_paragraph(text)
        if index < len(reader.pages) - 1:
            document.add_page_break()
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def pdf_merge(pdf_bytes_list: List[bytes]) -> bytes:
    writer = PdfWriter()
    for pdf_bytes in pdf_bytes_list:
        for page in _reader(pdf_bytes).pages:
            writer.add_page(page)
    return _write(writer)


def pdf_split(pdf_bytes: bytes) -> bytes:
    reader = _reader(pdf_bytes)
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for index, page in enumerate(reader.pages, start=1):
            writer = PdfWriter()
            writer.add_page(page)
            archive.writestr(f"page_{index:03d}.pdf", _write(writer))
    return zip_buffer.getvalue()


def pdf_compress(pdf_bytes: bytes) -> bytes:
    """Rewrite a PDF with compressed content streams.

    This is a safe structural pass; it does not promise image recompression
    or a smaller file for every input.
    """
    reader = _reader(pdf_bytes)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    for page in writer.pages:
        page.compress_content_streams()
    if hasattr(writer, "compress_identical_objects"):
        writer.compress_identical_objects()
    return _write(writer)


def image_to_pdf(image_bytes_list: List[bytes]) -> bytes:
    images = [Image.open(io.BytesIO(data)).convert("RGB") for data in image_bytes_list]
    if not images:
        raise ValueError("image_to_pdf requires at least one image")
    buffer = io.BytesIO()
    images[0].save(
        buffer,
        format="PDF",
        save_all=len(images) > 1,
        append_images=images[1:],
    )
    return buffer.getvalue()


def _word_to_pdf_fallback(docx_bytes: bytes) -> bytes:
    """Create a readable text PDF when LibreOffice is unavailable."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    from xml.sax.saxutils import escape

    document = Document(io.BytesIO(docx_bytes))
    paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
    buffer = io.BytesIO()
    pdf = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="ParFlow document",
    )
    style = getSampleStyleSheet()["BodyText"]
    story = []
    for paragraph in paragraphs or [""]:
        story.append(Paragraph(escape(paragraph).replace("\n", "<br/>"), style))
        story.append(Spacer(1, 4 * mm))
    pdf.build(story)
    return buffer.getvalue()


def word_to_pdf(docx_bytes: bytes) -> bytes:
    """Convert Word to PDF, preferring LibreOffice for layout fidelity."""
    with tempfile.TemporaryDirectory() as tmp:
        docx_path = Path(tmp) / "input.docx"
        docx_path.write_bytes(docx_bytes)
        candidates = [
            "libreoffice",
            "soffice",
            "/usr/bin/libreoffice",
            "/usr/bin/soffice",
            "/usr/lib/libreoffice/program/soffice",
        ]
        libreoffice = next((candidate for candidate in candidates if shutil.which(candidate)), None)
        if libreoffice:
            try:
                result = subprocess.run(
                    [
                        libreoffice,
                        "--headless",
                        "--convert-to",
                        "pdf",
                        "--outdir",
                        tmp,
                        str(docx_path),
                    ],
                    capture_output=True,
                    timeout=60,
                    check=False,
                )
                pdf_path = Path(tmp) / "input.pdf"
                if result.returncode == 0 and pdf_path.exists():
                    return pdf_path.read_bytes()
            except (OSError, subprocess.TimeoutExpired):
                pass
    return _word_to_pdf_fallback(docx_bytes)


def pdf_extract_images(pdf_bytes: bytes) -> bytes:
    reader = _reader(pdf_bytes)
    zip_buffer = io.BytesIO()
    count = 0
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for page_number, page in enumerate(reader.pages, start=1):
            for image_number, image in enumerate(page.images, start=1):
                suffix = Path(image.name).suffix or ".bin"
                archive.writestr(
                    f"page{page_number}_img{image_number}{suffix}",
                    image.data,
                )
                count += 1
        if count == 0:
            archive.writestr("no_images.txt", "No images found in PDF.")
    return zip_buffer.getvalue()
