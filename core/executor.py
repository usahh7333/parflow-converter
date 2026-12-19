"""
Parallel Executor
=================
بيشغل Tasks بالتوازي وبيبعت progress updates.

مثال:
    executor = ParallelExecutor()
    results = await executor.run(tasks, files, progress_cb=my_callback)
"""

import asyncio
from concurrent.futures import ProcessPoolExecutor
import io
import time
import traceback

import zipfile
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from core.models import Task



# ══════════════════════════════════════════════════════
# Result
# ══════════════════════════════════════════════════════

@dataclass
class TaskResult:
    tool_id: str
    success: bool
    data: Optional[bytes] = None
    error: str = ""
    duration: float = 0.0
    filename: str = ""

    @property
    def size_kb(self) -> float:
        return len(self.data) / 1024 if self.data else 0


# ══════════════════════════════════════════════════════
# Tool Dispatcher — يربط tool_id بالفانكشن الصح
# ══════════════════════════════════════════════════════

class ToolDispatcher:
    def __init__(self):
        self._handlers: Dict[str, Callable] = {}
        self._register_all()

    def _register_all(self):
        # PDF tools
        from tools.tools_pdf import (
            pdf_to_word, pdf_to_text, pdf_merge, pdf_split,
            pdf_compress, image_to_pdf, word_to_pdf,
            pdf_extract_images
        )
        # Image tools
        from tools.tools_image import (
            img_resize, img_compress, img_crop, img_rotate,
            img_convert, img_metadata, watermark_add,
            qr_generate, image_palette, batch_image_info, img_bg_remove
        )
        # Excel / Text tools
        from tools.tools_excel_text import (
            excel_to_csv, csv_to_excel, excel_clean, excel_report,
            excel_merge, excel_filter, data_summary, col_extractor, csv_validate,
            text_case, text_clean, remove_dupes, extract_emails,
            extract_phones, text_to_json, password_gen,
            text_transliterate, text_summarize, keyword_extract, grammar_fix
        )
        # Video tools
        from tools.tools_video import (
            video_trim, video_merge, video_convert, video_compress,
            video_frames, video_metadata, audio_extract, audio_waveform,
        )
        # Remaining tools
        from tools.tools_remaining import (
            file_rename as _file_rename,
            batch_convert as _batch_convert,
            url_clean as _url_clean,
            scene_detect as _scene_detect,
            video_montage as _video_montage,
            file_organizer as _file_organizer,
        )

        self._handlers = {
            # PDF
            "pdf_to_word":    lambda f, p: pdf_to_word(f),
            "pdf_to_text":    lambda f, p: pdf_to_text(f),
            "pdf_merge":      lambda f, p: pdf_merge(f if isinstance(f, list) else [f]),
            "pdf_split":      lambda f, p: pdf_split(f),
            "pdf_compress":   lambda f, p: pdf_compress(f),
            "image_to_pdf":   lambda f, p: image_to_pdf(f if isinstance(f, list) else [f]),
            "word_to_pdf":    lambda f, p: word_to_pdf(f),
            "pdf_images":     lambda f, p: pdf_extract_images(f),
            # Image
            "img_resize":     lambda f, p: img_resize(f, p.get("width",800), p.get("height",600)),
            "img_compress":   lambda f, p: img_compress(f, p.get("quality",60)),
            "img_crop":       lambda f, p: img_crop(f, p.get("left",0), p.get("top",0), p.get("right",200), p.get("bottom",200)),
            "img_rotate":     lambda f, p: img_rotate(f, p.get("degrees",90)),
            "img_convert":    lambda f, p: img_convert(f, p.get("target_format","PNG")),
            "img_metadata":   lambda f, p: img_metadata(f, p.get("remove",False)),
            "watermark_add":  lambda f, p: watermark_add(f, p.get("text","ParFlow")),
            "qr_generate":    lambda f, p: qr_generate(p.get("text", str(f[:50]))),
            "image_palette": lambda f, p: image_palette(f, p.get("colors", 8)),
            "img_bg_remove":  lambda f, p: img_bg_remove(f, p.get("tolerance", 36)),
            # Excel / Text
            "excel_to_csv":   lambda f, p: excel_to_csv(f),
            "csv_to_excel":   lambda f, p: csv_to_excel(f),
            "excel_clean":    lambda f, p: excel_clean(f),
            "excel_report":   lambda f, p: excel_report(f),
            "excel_merge":    lambda f, p: excel_merge(f if isinstance(f, list) else [f]),
            "excel_filter":   lambda f, p: excel_filter(f, p.get("col_name",""), p.get("value","")),
            "data_summary":   lambda f, p: data_summary(f),
            "col_extractor":  lambda f, p: col_extractor(f, p.get("col_name","A")),
            "csv_validate":   lambda f, p: csv_validate(f),
            "text_case":      lambda f, p: text_case(f, p.get("mode","upper")),
            "text_clean":     lambda f, p: text_clean(f),
            "remove_dupes":   lambda f, p: remove_dupes(f),
            "extract_emails": lambda f, p: extract_emails(f),
            "extract_phones": lambda f, p: extract_phones(f),
            "text_to_json":   lambda f, p: text_to_json(f),
            "password_gen":   lambda f, p: password_gen(p.get("length",16)),
            "text_transliterate": lambda f, p: text_transliterate(f, p.get("direction", "auto")),
            "text_summarize": lambda f, p: text_summarize(f, p.get("sentences",3)),
            "keyword_extract":lambda f, p: keyword_extract(f),
            "grammar_fix":    lambda f, p: grammar_fix(f),
            # Video
            "video_trim":     lambda f, p: video_trim(f, p.get("start",0), p.get("end",30), p.get("ext","mp4")),
            "video_merge":    lambda f, p: video_merge(f if isinstance(f, list) else [f], p.get("ext","mp4")),
            "video_convert":  lambda f, p: video_convert(f, p.get("src_ext",""), p.get("target_ext","mp4")),
            "video_compress": lambda f, p: video_compress(f, p.get("ext","mp4"), crf=p.get("crf",28)),
            "video_frames":   lambda f, p: video_frames(f, p.get("ext","mp4"), fps=p.get("fps",1.0)),
            "video_metadata": lambda f, p: video_metadata(f, p.get("ext","mp4")),
            "audio_extract":  lambda f, p: audio_extract(f, p.get("ext","mp4")),
            "audio_waveform": lambda f, p: audio_waveform(f, p.get("ext", "mp3")),
            "file_organizer": lambda f, p: _file_organizer(f),
            "file_rename":    lambda f, p: _file_rename(f, p.get("pattern","{n:03d}"), p.get("prefix","file")),
            "url_clean":  lambda f, p: _url_clean(f),
            "batch_image_info": lambda f, p: batch_image_info(f),
            "batch_convert":  lambda f, p: _batch_convert(f, p.get("target_format","pdf")),
            "video_montage":  lambda f, p: _video_montage(f if isinstance(f, list) else [f], p.get("transition","fade"), ext=p.get("ext","mp4")),
            "scene_detect":   lambda f, p: _scene_detect(f, p.get("ext","mp4"), p.get("threshold",0.4)),
            "multi_tool":     lambda f, p: _multi_tool(f, p),
        }

    def dispatch(self, tool_id: str, file_bytes: Any, params: dict) -> bytes:
        handler = self._handlers.get(tool_id)
        if not handler:
            raise ValueError(f"Unknown tool: {tool_id}")
        return handler(file_bytes, params)


def _multi_tool(file_bytes: bytes, params: dict) -> bytes:
    """
    تشغيل أدوات متعددة على نفس الملف بالتسلسل.
    params["tools"] = ["pdf_to_text", "keyword_extract"]  ← قائمة أدوات
    params["params"] = {"pdf_to_text": {}, "keyword_extract": {"top_n": 10}}
    الـ output من كل أداة يصبح input للأداة التالية (pipeline).
    """
    tools_list = params.get("tools", [])
    tool_params = params.get("params", {})

    if not tools_list:
        raise ValueError("multi_tool requires params['tools'] list")

    dispatcher = ToolDispatcher()
    out_buf = io.BytesIO()
    current = file_bytes

    with zipfile.ZipFile(out_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for tool_id in tools_list:
            try:
                tp = tool_params.get(tool_id, {})
                result = dispatcher.dispatch(tool_id, current, tp)
                zf.writestr(f"{tool_id}_output.bin", result)
                current = result   # pipeline: output → next input
            except Exception as e:
                zf.writestr(f"{tool_id}_error.txt", f"Tool '{tool_id}' failed: {e}")

        zf.writestr("_pipeline_order.txt", "\n".join(tools_list))

    return out_buf.getvalue()


# ══════════════════════════════════════════════════════
# Parallel Executor
# ══════════════════════════════════════════════════════

import os as _os
def _worker_count() -> int:
    try:
        return max(1, min(32, int(_os.getenv("PARFLOW_WORKERS", "5"))))
    except ValueError:
        return 5


MAX_PARALLEL = _worker_count()

def _dispatch_in_process(tool_id: str, file_bytes: Any, params: dict) -> bytes:
    """Top-level worker entry point for the optional process backend."""
    return ToolDispatcher().dispatch(tool_id, file_bytes, params)


class ParallelExecutor:
    """Run independent tool tasks concurrently (5 lanes by default).

    The thread backend is the safe default. The process backend can be
    faster for CPU-heavy batches on a multi-core desktop, at the cost of
    copying file bytes between processes.
    """

    def __init__(self, max_parallel: int = MAX_PARALLEL, backend: str = "thread"):
        if backend not in {"thread", "process"}:
            raise ValueError("backend must be 'thread' or 'process'")
        self.dispatcher = ToolDispatcher()
        self.max_parallel = max(1, int(max_parallel))
        self.backend = backend
        self.semaphore = asyncio.Semaphore(self.max_parallel)

    async def _run_one(
        self,
        task: Task,
        file_bytes: Any,
        progress_cb: Optional[Callable] = None,
        process_pool: Optional[ProcessPoolExecutor] = None,
    ) -> TaskResult:
        async with self.semaphore:
            start = time.time()
            if progress_cb:
                await progress_cb(task.tool_id, "started")
            try:
                # شغّل الـ tool في thread pool عشان متبلكش الـ event loop
                loop = asyncio.get_running_loop()
                if process_pool is not None:
                    data = await loop.run_in_executor(
                        process_pool,
                        _dispatch_in_process,
                        task.tool_id,
                        file_bytes,
                        task.params,
                    )
                else:
                    data = await loop.run_in_executor(
                        None,
                        self.dispatcher.dispatch,
                        task.tool_id,
                        file_bytes,
                        task.params,
                    )
                duration = time.time() - start
                if progress_cb:
                    await progress_cb(task.tool_id, "done")
                return TaskResult(
                    tool_id=task.tool_id,
                    success=True,
                    data=data,
                    duration=duration,
                    filename=_default_filename(task.tool_id)
                )
            except Exception as e:
                duration = time.time() - start
                if progress_cb:
                    await progress_cb(task.tool_id, f"error: {e}")
                return TaskResult(
                    tool_id=task.tool_id,
                    success=False,
                    error=str(e),
                    duration=duration
                )

    async def run(
        self,
        tasks: List[Task],
        files: Dict[str, bytes],
        progress_cb: Optional[Callable] = None
    ) -> List[TaskResult]:
        """
        شغّل كل الـ tasks بالتوازي.

        files: dict اسم الملف → bytes
               لو في ملف واحد: {"main": bytes_data}
               لو أكثر: {"file1": ..., "file2": ...}
        """
        if not tasks:
            return []

        process_pool = None
        if self.backend == "process" and self.max_parallel > 1 and len(tasks) > 1:
            process_pool = ProcessPoolExecutor(max_workers=self.max_parallel)
        try:
            coroutines = [
                self._run_one(task, _pick_file(task, files), progress_cb, process_pool)
                for task in tasks
            ]
            results = await asyncio.gather(*coroutines, return_exceptions=False)
            return list(results)
        finally:
            if process_pool is not None:
                process_pool.shutdown(wait=True, cancel_futures=True)

    async def run_with_progress(
        self,
        tasks: List[Task],
        files: Dict[str, bytes],
        send_message: Callable
    ) -> List[TaskResult]:
        """
        نفس run() بس بيبعت progress messages للـ chat.
        send_message: async function تبعت string للـ user
        """
        completed = []
        total = len(tasks)

        async def progress_cb(tool_id: str, status: str):
            if "done" in status:
                completed.append(tool_id)
                await send_message(
                    f"✅ {tool_id} خلص ({len(completed)}/{total})"
                )
            elif "error" in status:
                await send_message(f"❌ {tool_id}: {status}")

        await send_message(f"⏳ جاري تشغيل {total} {'أداة' if total == 1 else 'أدوات'} بالتوازي...")
        results = await self.run(tasks, files, progress_cb)
        return results


def _pick_file(task: Task, files: Dict[str, bytes]) -> Any:
    """Pick the input bound to a task, or infer one for GUI/chat tasks."""
    tool_id = task.tool_id
    if not files:
        return b""
    if task.file_key is not None:
        return files[task.file_key]

    # Multi-file tools
    multi_tools = {"pdf_merge", "image_to_pdf", "excel_merge", "video_merge", "video_montage"}
    if tool_id in multi_tools:
        vals = list(files.values())
        return vals if len(vals) > 1 else vals[0]

    # Single file — prefer "main"
    if "main" in files:
        return files["main"]

    # Try to match by extension hint
    tool_ext_hints = {
        "pdf": ["pdf_to_word","pdf_to_text","pdf_split","pdf_compress","pdf_images","image_palette"],
        "xlsx": ["excel_to_csv","excel_clean","excel_report","excel_filter","data_summary","col_extractor"],
        "csv": ["csv_to_excel","csv_validate"],
        "video": ["video_trim","video_convert","video_compress","video_frames","video_metadata","audio_extract","audio_waveform","scene_detect"],
    }
    for ext, tools in tool_ext_hints.items():
        if tool_id in tools:
            for name, data in files.items():
                if ext in name.lower():
                    return data

    return list(files.values())[0]


def _default_filename(tool_id: str) -> str:
    """اسم الملف الناتج."""
    ext_map = {
        "pdf_to_word": "output.docx",
        "pdf_to_text": "output.txt",
        "pdf_merge": "merged.pdf",
        "pdf_split": "pages.zip",
        "pdf_compress": "compressed.pdf",
        "image_to_pdf": "output.pdf",
        "word_to_pdf": "output.pdf",
        "pdf_images": "images.zip",
        "img_resize": "resized.png",
        "img_compress": "compressed.jpg",
        "img_crop": "cropped.png",
        "img_rotate": "rotated.png",
        "img_convert": "converted.png",
        "img_metadata": "metadata.json",
        "watermark_add": "watermarked.png",
        "qr_generate": "qrcode.png",
        "image_palette": "palette.json",
        "img_bg_remove": "no_bg.png",
        "excel_to_csv": "output.csv",
        "csv_to_excel": "output.xlsx",
        "excel_clean": "cleaned.xlsx",
        "excel_report": "report.docx",
        "excel_merge": "merged.xlsx",
        "data_summary": "summary.txt",
        "col_extractor": "column.csv",
        "csv_validate": "validation.txt",
        "text_transliterate": "transliterated.txt",
        "text_summarize": "summary.txt",
        "keyword_extract": "keywords.txt",
        "grammar_fix": "fixed.txt",
        "video_trim": "trimmed.mp4",
        "video_merge": "merged.mp4",
        "video_convert": "converted.mp4",
        "video_compress": "compressed.mp4",
        "video_frames": "frames.zip",
        "video_metadata": "metadata.json",
        "audio_extract": "audio.mp3",
        "audio_waveform": "waveform.png",
        "file_organizer": "organized.zip",
        "password_gen": "password.txt",
        "extract_emails": "emails.txt",
        "extract_phones": "phones.txt",
        "text_to_json": "output.json",
        "remove_dupes": "unique.txt",
        "text_case": "output.txt",
        "text_clean": "clean.txt",
        "batch_image_info": "image_report.csv",
    }
    return ext_map.get(tool_id, "output.bin")
