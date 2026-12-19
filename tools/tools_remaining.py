"""
Remaining Tools
================
file_rename / batch_convert / video_montage / scene_detect / url_clean
"""

import io
import json
import os
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path
from typing import List


# ── file_rename ────────────────────────────────────────────────────────────
def file_rename(zip_bytes: bytes, pattern: str = "{n:03d}", prefix: str = "file") -> bytes:
    """
    إعادة تسمية ملفات في ZIP.
    pattern: '{n:03d}' → 001, 002, ...
    prefix: 'file' → file_001.pdf
    """
    in_zip = zipfile.ZipFile(io.BytesIO(zip_bytes))
    out_buf = io.BytesIO()

    with zipfile.ZipFile(out_buf, "w", zipfile.ZIP_DEFLATED) as out_zip:
        for i, name in enumerate(in_zip.namelist(), 1):
            ext = Path(name).suffix
            try:
                new_name = f"{prefix}_{pattern.format(n=i, original=Path(name).stem)}{ext}"
            except Exception:
                new_name = f"{prefix}_{i:03d}{ext}"
            out_zip.writestr(new_name, in_zip.read(name))

    return out_buf.getvalue()


# ── batch_convert ──────────────────────────────────────────────────────────
def batch_convert(zip_bytes: bytes, target_format: str = "pdf") -> bytes:
    """
    تحويل جماعي لكل الملفات في ZIP.
    يدعم: images → pdf/png/jpg, pdf → txt
    """
    from tools.tools_image import img_convert
    from tools.tools_pdf import pdf_to_text

    in_zip = zipfile.ZipFile(io.BytesIO(zip_bytes))
    out_buf = io.BytesIO()
    target_fmt = target_format.lower().strip(".")

    IMAGE_EXTS = {"jpg", "jpeg", "png", "bmp", "webp", "gif", "tiff"}
    PDF_EXTS   = {"pdf"}

    with zipfile.ZipFile(out_buf, "w", zipfile.ZIP_DEFLATED) as out_zip:
        converted = 0
        skipped   = 0
        for name in in_zip.namelist():
            ext = Path(name).suffix.lower().strip(".")
            data = in_zip.read(name)
            stem = Path(name).stem

            try:
                if ext in IMAGE_EXTS and target_fmt in ("pdf", "png", "jpg", "jpeg", "webp"):
                    if target_fmt == "pdf":
                        from tools.tools_pdf import image_to_pdf
                        result = image_to_pdf([data])
                        out_zip.writestr(f"{stem}.pdf", result)
                    else:
                        result = img_convert(data, target_fmt.upper())
                        out_zip.writestr(f"{stem}.{target_fmt}", result)
                    converted += 1

                elif ext in PDF_EXTS and target_fmt == "txt":
                    result = pdf_to_text(data)
                    out_zip.writestr(f"{stem}.txt", result)
                    converted += 1

                elif ext in PDF_EXTS and target_fmt in ("docx", "word"):
                    from tools.tools_pdf import pdf_to_word
                    result = pdf_to_word(data)
                    out_zip.writestr(f"{stem}.docx", result)
                    converted += 1

                else:
                    # نحتفظ بالملف الأصلي
                    out_zip.writestr(name, data)
                    skipped += 1

            except Exception as e:
                out_zip.writestr(f"{stem}_error.txt", f"Error: {e}")
                skipped += 1

        # تقرير
        out_zip.writestr("_report.txt",
            f"Batch Convert Report\n"
            f"Target format: {target_format}\n"
            f"Converted: {converted}\n"
            f"Skipped: {skipped}\n"
        )

    return out_buf.getvalue()


# ── url_clean ──────────────────────────────────────────────────────────────
_TRACKING_PARAMS = {
    "fbclid", "gclid", "dclid", "msclkid", "mc_cid", "mc_eid", "igshid",
    "yclid", "_ga", "_gl", "ref_src", "ref_url", "spm", "si",
}


def url_clean(url_bytes: bytes) -> bytes:
    """Remove tracking parameters and normalize a URL locally."""
    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

    lines = [line.strip() for line in url_bytes.decode("utf-8", errors="replace").splitlines() if line.strip()]
    if not lines:
        raise ValueError("No URL provided")
    cleaned = []
    for url in lines:
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        if not host:
            raise ValueError(f"Invalid URL: {url}")
        port = parts.port
        netloc = host
        if parts.username:
            netloc = parts.username + ("@" if not parts.password else f":{parts.password}@") + netloc
        if port and not ((parts.scheme == "https" and port == 443) or (parts.scheme == "http" and port == 80)):
            netloc = f"{netloc}:{port}"
        query = [
            (key, value)
            for key, value in parse_qsl(parts.query, keep_blank_values=True)
            if key.lower() not in _TRACKING_PARAMS and not key.lower().startswith("utm_")
        ]
        cleaned.append(urlunsplit((parts.scheme.lower(), netloc, parts.path or "/", urlencode(sorted(query)), "")))
    return "\n".join(cleaned).encode("utf-8")

# ── scene_detect ───────────────────────────────────────────────────────────
def scene_detect(video_bytes: bytes, ext: str = "mp4", threshold: float = 0.4) -> bytes:
    """
    كشف المشاهد في الفيديو باستخدام ffmpeg.
    بيحلل الـ histogram differences بين الـ frames.
    """
    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, f"input.{ext}")
        Path(inp).write_bytes(video_bytes)

        # ffmpeg scene detection
        try:
            result = subprocess.run([
                "ffmpeg", "-i", inp,
                "-vf", f"select='gt(scene,{threshold})',showinfo",
                "-vsync", "vfr",
                "-f", "null", "-"
            ], capture_output=True, timeout=120)

            output = result.stderr.decode("utf-8", errors="replace")

            # استخراج timestamps من output
            scenes = []
            for line in output.splitlines():
                if "pts_time" in line:
                    m = re.search(r"pts_time:([\d.]+)", line)
                    if m:
                        ts = float(m.group(1))
                        scenes.append(ts)

            if not scenes:
                return b"No scene changes detected (try lowering threshold)"

            report = ["Scene Detection Report", "=" * 30, ""]
            report.append(f"Total scenes detected: {len(scenes)}")
            report.append(f"Threshold: {threshold}")
            report.append("")
            report.append("Scene timestamps (seconds):")
            for i, ts in enumerate(scenes, 1):
                minutes = int(ts // 60)
                seconds = ts % 60
                report.append(f"  Scene {i:3d}: {minutes:02d}:{seconds:05.2f} ({ts:.2f}s)")

            return "\n".join(report).encode("utf-8")

        except FileNotFoundError:
            raise RuntimeError("Scene detection requires FFmpeg installed and on PATH")
        except subprocess.TimeoutExpired:
            return b"[Scene Detect] Timeout - video too long"
        except Exception as e:
            raise RuntimeError(f"Scene detection failed: {e}") from e


# ── video_montage ──────────────────────────────────────────────────────────
def video_montage(
    video_bytes_list: List[bytes],
    transition: str = "fade",
    duration_per_clip: float = 5.0,
    ext: str = "mp4"
) -> bytes:
    """
    مونتاج فيديو: يدمج clips مع transitions.
    transitions: fade, dissolve, wipeleft, wiperight
    """
    with tempfile.TemporaryDirectory() as tmp:
        # حفظ الـ clips
        clip_paths = []
        for i, b in enumerate(video_bytes_list):
            p = os.path.join(tmp, f"clip_{i:03d}.{ext}")
            Path(p).write_bytes(b)
            clip_paths.append(p)

        if not clip_paths:
            raise ValueError("No clips provided")

        if len(clip_paths) == 1:
            return video_bytes_list[0]

        out = os.path.join(tmp, f"montage.{ext}")

        # Build filter complex for transitions
        try:
            if transition == "fade":
                # Simple concat with fade
                inputs = []
                for p in clip_paths:
                    inputs.extend(["-i", p])

                # Trim each clip + add fade in/out
                filter_parts = []
                for i in range(len(clip_paths)):
                    filter_parts.append(
                        f"[{i}:v]trim=duration={duration_per_clip},"
                        f"fade=t=in:st=0:d=0.5,"
                        f"fade=t=out:st={duration_per_clip-0.5}:d=0.5,"
                        f"setpts=PTS-STARTPTS[v{i}];"
                        f"[{i}:a]atrim=duration={duration_per_clip},"
                        f"afade=t=in:st=0:d=0.5,"
                        f"afade=t=out:st={duration_per_clip-0.5}:d=0.5,"
                        f"asetpts=PTS-STARTPTS[a{i}]"
                    )

                v_labels = "".join(f"[v{i}]" for i in range(len(clip_paths)))
                a_labels = "".join(f"[a{i}]" for i in range(len(clip_paths)))
                n = len(clip_paths)
                filter_str = ";".join(filter_parts) + \
                             f";{v_labels}concat=n={n}:v=1:a=0[vout]" + \
                             f";{a_labels}concat=n={n}:v=0:a=1[aout]"

                cmd = inputs + [
                    "-filter_complex", filter_str,
                    "-map", "[vout]", "-map", "[aout]",
                    "-c:v", "libx264", "-c:a", "aac",
                    out
                ]

            else:
                # Simple concat without transitions
                list_file = os.path.join(tmp, "list.txt")
                with open(list_file, "w") as f:
                    for p in clip_paths:
                        f.write(f"file '{p}'\n")
                cmd = [
                    "-f", "concat", "-safe", "0",
                    "-i", list_file,
                    "-c", "copy",
                    out
                ]

            result = subprocess.run(
                ["ffmpeg", "-y"] + cmd,
                capture_output=True, timeout=300
            )

            if os.path.exists(out):
                return Path(out).read_bytes()

            # Fallback: simple concat
            list_file = os.path.join(tmp, "list.txt")
            with open(list_file, "w") as f:
                for p in clip_paths:
                    f.write(f"file '{p}'\n")
            result = subprocess.run([
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0",
                "-i", list_file,
                "-c", "copy",
                os.path.join(tmp, "fallback.mp4")
            ], capture_output=True, timeout=120)

            fallback = os.path.join(tmp, "fallback.mp4")
            if os.path.exists(fallback):
                return Path(fallback).read_bytes()

            raise RuntimeError(f"Montage failed: {result.stderr.decode()[:200]}")

        except FileNotFoundError:
            raise RuntimeError("ffmpeg not installed")


# ── file_organizer (moved from tools_video) ────────────────────────────────
import zipfile as _zipfile
import io as _io
from pathlib import Path as _Path

def file_organizer(zip_bytes: bytes) -> bytes:
    """تنظيم الملفات حسب النوع → ZIP منظم."""
    categories = {
        "images":      [".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"],
        "documents":   [".pdf", ".doc", ".docx", ".txt", ".rtf"],
        "spreadsheets":[".xlsx", ".xls", ".csv"],
        "videos":      [".mp4", ".avi", ".mov", ".mkv"],
        "audio":       [".mp3", ".wav", ".aac", ".flac"],
        "other":       []
    }
    in_zip  = _zipfile.ZipFile(_io.BytesIO(zip_bytes))
    out_buf = _io.BytesIO()
    with _zipfile.ZipFile(out_buf, "w", _zipfile.ZIP_DEFLATED) as out_zip:
        for name in in_zip.namelist():
            ext = _Path(name).suffix.lower()
            cat = next((c for c, exts in categories.items() if ext in exts), "other")
            out_zip.writestr(f"{cat}/{_Path(name).name}", in_zip.read(name))
    return out_buf.getvalue()
