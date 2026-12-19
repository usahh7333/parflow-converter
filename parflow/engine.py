"""
ParFlow Engine
===============
يربط UI بـ ToolDispatcher + ParallelExecutor
54 أداة — 5 Lanes متوازية
"""

import logging
import os
from pathlib import Path
from typing import Callable, Dict, Optional

from core.executor import ToolDispatcher, ParallelExecutor
from nlp.hybrid_nlp import parse as nlp_parse

log = logging.getLogger("parflow.engine")

MAX_LANES = 5
OUTPUT_DIR = os.getenv("PARFLOW_OUTPUT", str(Path.home() / "ParFlow_Output"))


class Engine:
    """Bridge between the ParFlow UI and the local tool engine."""

    def __init__(self):
        self.dispatcher = ToolDispatcher()
        self.executor: Optional[ParallelExecutor] = None
        os.makedirs(OUTPUT_DIR, exist_ok=True)

    def get_executor(self) -> ParallelExecutor:
        if self.executor is None:
            self.executor = ParallelExecutor()
        return self.executor

    def list_tools_by_group(self) -> Dict[int, list]:
        from core.registry import list_by_group
        return {group: list_by_group(group) for group in [1, 2, 3, 4]}

    def search_tools(self, query: str) -> list:
        from core.registry import search_tools
        return search_tools(query)

    def parse_request(self, text: str) -> list:
        """تحويل طلب المستخدم إلى list of tasks."""
        try:
            return nlp_parse(text)
        except Exception as e:
            log.warning(f"NLP parse failed: {e}")
            return []

    def build_progress_callback(self, send_message: Callable):
        completed = []

        async def cb(tool_id: str, status: str):
            if "done" in status:
                completed.append(tool_id)
                await send_message(f"✅ {tool_id} ({len(completed)} tasks)")
            elif "error" in status:
                await send_message(f"❌ {tool_id}: {status}")

        return cb

    def default_filename(self, tool_id: str) -> str:
        ext_map = {
            "pdf_to_word": "output.docx", "pdf_to_text": "output.txt",
            "pdf_merge": "merged.pdf", "pdf_split": "pages.zip",
            "pdf_compress": "compressed.pdf", "image_to_pdf": "output.pdf",
            "word_to_pdf": "output.pdf", "pdf_images": "images.zip",
            "img_resize": "resized.png", "img_compress": "compressed.jpg",
            "img_crop": "cropped.png", "img_rotate": "rotated.png",
            "img_convert": "converted.png", "img_metadata": "metadata.json",
            "watermark_add": "watermarked.png", "qr_generate": "qrcode.png",
            "image_palette": "palette.json", "img_bg_remove": "no_bg.png",
            "excel_to_csv": "output.csv", "csv_to_excel": "output.xlsx",
            "excel_clean": "cleaned.xlsx", "excel_report": "report.docx",
            "excel_merge": "merged.xlsx", "data_summary": "summary.txt",
            "col_extractor": "column.csv", "csv_validate": "validation.txt",
            "text_transliterate": "transliterated.txt", "text_summarize": "summary.txt",
            "keyword_extract": "keywords.txt", "grammar_fix": "fixed.txt",
            "video_trim": "trimmed.mp4", "video_merge": "merged.mp4",
            "video_convert": "converted.mp4", "video_compress": "compressed.mp4",
            "video_frames": "frames.zip", "video_metadata": "metadata.json",
            "audio_extract": "audio.mp3", "audio_waveform": "waveform.png",
            "file_organizer": "organized.zip", "password_gen": "password.txt",
            "extract_emails": "emails.txt", "extract_phones": "phones.txt",
            "text_to_json": "output.json", "remove_dupes": "unique.txt",
            "text_case": "output.txt", "text_clean": "clean.txt",
            "batch_image_info": "image_report.csv", "batch_convert": "converted.zip",
            "scene_detect": "scenes.json", "video_montage": "montage.mp4",
        }
        return ext_map.get(tool_id, "output.bin")

    def get_output_dir(self) -> str:
        return OUTPUT_DIR

    def set_output_dir(self, path: str):
        global OUTPUT_DIR
        OUTPUT_DIR = path
        os.makedirs(path, exist_ok=True)
