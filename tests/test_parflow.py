"""Offline tests for ParFlow's local core and CLI."""

import asyncio
import io
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import openpyxl
import pytest
from PIL import Image
from pypdf import PdfReader
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.executor import ParallelExecutor, ToolDispatcher
from core.models import Task
from core.registry import TOOLS
from main import NETWORK_TOOLS, OPTIONAL_AI_TOOLS, OPTIONAL_TOOLS
from nlp.hybrid_nlp import parse


@pytest.fixture(scope="module")
def dispatcher():
    return ToolDispatcher()


def make_png() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (120, 80), (40, 90, 220)).save(buffer, format="PNG")
    return buffer.getvalue()


def make_pdf() -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(72, 760, "ParFlow PDF test")
    pdf.showPage()
    pdf.drawString(72, 760, "Second page")
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def make_xlsx() -> bytes:
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(["name", "score"])
    sheet.append(["Alice", 10])
    sheet.append(["Bob", 20])
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def test_registry_has_54_labelled_tools():
    assert len(TOOLS) == 54
    assert NETWORK_TOOLS == set()
    assert OPTIONAL_AI_TOOLS == set()
    assert OPTIONAL_TOOLS == set()
    # All 54 tools are local and deterministic: no models, network, or API keys.
    assert len(set(TOOLS) - NETWORK_TOOLS - OPTIONAL_TOOLS) == 54


def test_rule_parser_supports_arabic_and_english_without_ai():
    assert any(task.tool_id == "pdf_to_word" for task in parse("حول PDF إلى Word"))
    assert any(task.tool_id == "pdf_to_word" for task in parse("convert PDF to Word"))
    assert any(task.tool_id == "image_palette" for task in parse("استخرج ألوان الصورة"))


def test_image_text_excel_and_pdf_tools(dispatcher):
    png = make_png()
    resized = dispatcher.dispatch("img_resize", png, {"width": 60, "height": 40})
    assert Image.open(io.BytesIO(resized)).size == (60, 40)

    assert dispatcher.dispatch("text_case", b"hello", {"mode": "upper"}) == b"HELLO"
    assert dispatcher.dispatch("grammar_fix", b"This are a test.", {}) == b"This is a test."

    csv = dispatcher.dispatch("excel_to_csv", make_xlsx(), {}).decode()
    assert "Alice,10" in csv

    pdf = make_pdf()
    assert b"ParFlow PDF test" in dispatcher.dispatch("pdf_to_text", pdf, {})
    compressed = dispatcher.dispatch("pdf_compress", pdf, {})
    assert len(PdfReader(io.BytesIO(compressed)).pages) == 2
    split = dispatcher.dispatch("pdf_split", pdf, {})
    with zipfile.ZipFile(io.BytesIO(split)) as archive:
        assert archive.namelist() == ["page_001.pdf", "page_002.pdf"]


def test_parallel_executor_processes_many_files():
    png = make_png()
    files = {f"{index}.png": png for index in range(12)}
    tasks = [
        Task(
            tool_id="img_convert",
            params={"target_format": "JPEG"},
            file_key=key,
        )
        for key in files
    ]
    results = asyncio.run(ParallelExecutor(max_parallel=5).run(tasks, files))
    assert len(results) == 12
    assert all(result.success and result.data for result in results)


def test_cli_list_and_run(tmp_path):
    listed = subprocess.run(
        [sys.executable, "main.py", "list-tools"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "54 tools total" in listed.stdout
    assert "All 54 tools are local" in listed.stdout

    source = tmp_path / "sample.txt"
    output = tmp_path / "sample.json"
    source.write_text("one\ntwo\n", encoding="utf-8")
    subprocess.run(
        [sys.executable, "main.py", "run", "text_to_json", str(source), "-o", str(output)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(output.read_text(encoding="utf-8")) == {
        "lines": ["one", "two"],
        "count": 2,
    }


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg is not installed")
def test_cli_demo_converts_image_text_and_audio(tmp_path):
    result = subprocess.run(
        [sys.executable, "main.py", "demo", "--output-dir", str(tmp_path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "no AI models" in result.stdout
    assert (tmp_path / "sample-image.pdf").stat().st_size > 0
    assert (tmp_path / "sample-text.json").stat().st_size > 0
    assert (tmp_path / "sample-audio.mp3").stat().st_size > 0
