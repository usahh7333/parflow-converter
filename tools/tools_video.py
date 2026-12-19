"""
Video & Audio Tools — Tier 3-4
video_trim / video_merge / video_convert / video_compress
video_frames / video_metadata / audio_extract / audio_waveform
"""

import io
import json
import os
import subprocess
import tempfile
import zipfile
from pathlib import Path
from typing import Optional, Tuple


def _run_ffmpeg(args: list, timeout: int = 120) -> Tuple[bool, str]:
    """تشغيل ffmpeg command."""
    try:
        result = subprocess.run(
            ["ffmpeg", "-y"] + args,
            capture_output=True, timeout=timeout
        )
        return result.returncode == 0, result.stderr.decode("utf-8", errors="replace")
    except FileNotFoundError:
        return False, "ffmpeg not installed"
    except subprocess.TimeoutExpired:
        return False, "Timeout"


def _has_ffmpeg() -> bool:
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, timeout=5)
        return True
    except Exception:
        return False


# ── video_trim ─────────────────────────────────────────────────────────────
def video_trim(video_bytes: bytes, start: float, end: float, ext: str = "mp4") -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, f"input.{ext}")
        out = os.path.join(tmp, f"output.{ext}")
        Path(inp).write_bytes(video_bytes)
        ok, err = _run_ffmpeg([
            "-i", inp,
            "-ss", str(start),
            "-to", str(end),
            "-c", "copy",
            out
        ])
        if ok and os.path.exists(out):
            return Path(out).read_bytes()
        raise RuntimeError(f"video_trim failed: {err}")


# ── video_merge ────────────────────────────────────────────────────────────
def video_merge(video_bytes_list: list, ext: str = "mp4") -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        list_file = os.path.join(tmp, "list.txt")
        out = os.path.join(tmp, f"merged.{ext}")
        with open(list_file, "w") as f:
            for i, b in enumerate(video_bytes_list):
                p = os.path.join(tmp, f"v{i}.{ext}")
                Path(p).write_bytes(b)
                f.write(f"file '{p}'\n")
        ok, err = _run_ffmpeg([
            "-f", "concat", "-safe", "0",
            "-i", list_file,
            "-c", "copy",
            out
        ])
        if ok and os.path.exists(out):
            return Path(out).read_bytes()
        raise RuntimeError(f"video_merge failed: {err}")


# ── video_convert ──────────────────────────────────────────────────────────
def video_convert(video_bytes: bytes, src_ext: str = "", target_ext: str = "mp4") -> bytes:
    """تحويل فيديو — src_ext اختياري، يُكتشف تلقائياً من magic bytes لو مش محدد."""
    if not src_ext:
        # كشف الامتداد من magic bytes
        magic = video_bytes[:12]
        if magic[:4] == b"\x00\x00\x00" and magic[4:8] in (b"ftyp", b"moov"):
            src_ext = "mp4"
        elif magic[:4] == b"RIFF":
            src_ext = "avi"
        elif magic[:4] == b"\x1a\x45\xdf\xa3":
            src_ext = "mkv"
        elif magic[:3] == b"FLV":
            src_ext = "flv"
        else:
            src_ext = "mp4"  # default آمن

    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, f"input.{src_ext}")
        out = os.path.join(tmp, f"output.{target_ext}")
        Path(inp).write_bytes(video_bytes)
        ok, err = _run_ffmpeg(["-i", inp, out])
        if ok and os.path.exists(out):
            return Path(out).read_bytes()
        raise RuntimeError(f"video_convert failed: {err}")


# ── video_compress ─────────────────────────────────────────────────────────
def video_compress(video_bytes: bytes, ext: str = "mp4", crf: int = 28) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, f"input.{ext}")
        out = os.path.join(tmp, f"output.{ext}")
        Path(inp).write_bytes(video_bytes)
        ok, err = _run_ffmpeg([
            "-i", inp,
            "-vcodec", "libx264",
            "-crf", str(crf),
            out
        ])
        if ok and os.path.exists(out):
            return Path(out).read_bytes()
        raise RuntimeError(f"video_compress failed: {err}")


# ── video_frames ───────────────────────────────────────────────────────────
def video_frames(video_bytes: bytes, ext: str = "mp4", fps: float = 1.0) -> bytes:
    """استخراج فريمات → ZIP."""
    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, f"input.{ext}")
        Path(inp).write_bytes(video_bytes)
        ok, err = _run_ffmpeg([
            "-i", inp,
            "-vf", f"fps={fps}",
            os.path.join(tmp, "frame_%04d.jpg")
        ])
        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            frames = sorted(Path(tmp).glob("frame_*.jpg"))
            if not frames:
                zf.writestr("error.txt", err or "No frames extracted")
            for frame in frames:
                zf.write(frame, frame.name)
        return zip_buf.getvalue()


# ── video_metadata ─────────────────────────────────────────────────────────
def video_metadata(video_bytes: bytes, ext: str = "mp4") -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, f"input.{ext}")
        Path(inp).write_bytes(video_bytes)
        try:
            result = subprocess.run(
                ["ffprobe", "-v", "quiet", "-print_format", "json",
                 "-show_format", "-show_streams", inp],
                capture_output=True, timeout=15
            )
            return result.stdout or b"{}"
        except Exception as e:
            return json.dumps({"error": str(e)}).encode()


# ── audio_extract ──────────────────────────────────────────────────────────
def audio_extract(video_bytes: bytes, ext: str = "mp4") -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, f"input.{ext}")
        out = os.path.join(tmp, "audio.mp3")
        Path(inp).write_bytes(video_bytes)
        ok, err = _run_ffmpeg([
            "-i", inp,
            "-q:a", "0",
            "-map", "a",
            out
        ])
        if ok and os.path.exists(out):
            return Path(out).read_bytes()
        raise RuntimeError(f"audio_extract failed: {err}")


# ── audio_waveform ─────────────────────────────────────────────────────────
def audio_waveform(audio_bytes: bytes, ext: str = "mp3", width: int = 1200, height: int = 320) -> bytes:
    """Render an audio waveform PNG with FFmpeg + Pillow; no AI model."""
    from array import array

    from PIL import Image, ImageDraw

    with tempfile.TemporaryDirectory() as tmp:
        input_path = Path(tmp) / f"audio.{ext.lstrip('.')}"
        input_path.write_bytes(audio_bytes)
        result = subprocess.run(
            [
                "ffmpeg", "-v", "error", "-i", str(input_path),
                "-ac", "1", "-ar", "8000", "-f", "s16le", "-",
            ],
            capture_output=True,
            timeout=120,
        )
    if result.returncode != 0 or not result.stdout:
        error = result.stderr.decode("utf-8", errors="replace")[-500:]
        raise RuntimeError(f"audio_waveform failed: {error}")

    samples = array("h")
    samples.frombytes(result.stdout[: len(result.stdout) // 2 * 2])
    width = max(320, min(2400, int(width)))
    height = max(120, min(900, int(height)))
    image = Image.new("RGB", (width, height), (8, 12, 24))
    draw = ImageDraw.Draw(image)
    middle = height // 2
    draw.line((0, middle, width, middle), fill=(45, 65, 95), width=1)
    bucket = max(1, len(samples) // width)
    for x in range(width):
        chunk = samples[x * bucket:(x + 1) * bucket]
        if not chunk:
            continue
        peak = max(abs(sample) for sample in chunk) / 32768
        bar = max(1, int(peak * (height // 2 - 8)))
        draw.line((x, middle - bar, x, middle + bar), fill=(0, 200, 255), width=1)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()

# ── file_organizer ─────────────────────────────────────────────────────────
# file_organizer معرف في tools_remaining.py — هذا تكرار، نحتفظ بـ alias للتوافق فقط
from tools.tools_remaining import file_organizer  # noqa: F401
