"""
Image Tools — Tier 1-2
img_resize / img_compress / img_crop / img_rotate / img_convert
img_metadata / watermark_add / qr_generate / img_bg_remove / image_palette
"""

import csv
import io
import json
import zipfile
from collections import Counter, deque
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import qrcode


# ── img_resize ─────────────────────────────────────────────────────────────
def img_resize(image_bytes: bytes, width: int, height: int) -> bytes:
    source = Image.open(io.BytesIO(image_bytes))
    image_format = source.format or "PNG"
    img = source.resize((max(1, int(width)), max(1, int(height))), Image.LANCZOS)
    if image_format == "JPEG" and img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format=image_format)
    return buf.getvalue()


# ── img_compress ───────────────────────────────────────────────────────────
def img_compress(image_bytes: bytes, quality: int = 60) -> bytes:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality, optimize=True)
    return buf.getvalue()


# ── img_crop ───────────────────────────────────────────────────────────────
def img_crop(image_bytes: bytes, left: int, top: int, right: int, bottom: int) -> bytes:
    source = Image.open(io.BytesIO(image_bytes))
    image_format = source.format or "PNG"
    box = (
        max(0, int(left)), max(0, int(top)),
        min(source.width, int(right)), min(source.height, int(bottom)),
    )
    if box[2] <= box[0] or box[3] <= box[1]:
        raise ValueError("Crop box is empty or outside the image")
    img = source.crop(box)
    if image_format == "JPEG" and img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format=image_format)
    return buf.getvalue()


# ── img_rotate ─────────────────────────────────────────────────────────────
def img_rotate(image_bytes: bytes, degrees: int) -> bytes:
    source = Image.open(io.BytesIO(image_bytes))
    image_format = source.format or "PNG"
    img = source.rotate(degrees, expand=True)
    if image_format == "JPEG" and img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format=image_format)
    return buf.getvalue()


# ── img_convert ────────────────────────────────────────────────────────────
def img_convert(image_bytes: bytes, target_format: str = "PNG") -> bytes:
    fmt = target_format.upper()
    img = Image.open(io.BytesIO(image_bytes))
    if fmt == "JPG":
        fmt = "JPEG"
    if fmt == "JPEG" and img.mode in ("RGBA", "LA", "P"):
        rgba = img.convert("RGBA")
        background = Image.new("RGB", rgba.size, "white")
        background.paste(rgba, mask=rgba.getchannel("A"))
        img = background
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


# ── img_metadata ───────────────────────────────────────────────────────────
def img_metadata(image_bytes: bytes, remove: bool = False) -> bytes:
    img = Image.open(io.BytesIO(image_bytes))
    if remove:
        # صورة جديدة بدون EXIF
        clean = Image.new(img.mode, img.size)
        clean.putdata(list(img.getdata()))
        buf = io.BytesIO()
        clean.save(buf, format=img.format or "PNG")
        return buf.getvalue()
    else:
        info = {
            "format": img.format,
            "mode": img.mode,
            "size": img.size,
            "width": img.width,
            "height": img.height,
        }
        try:
            exif = img._getexif()
            if exif:
                info["exif_keys"] = list(exif.keys())[:10]
        except Exception:
            pass
        return json.dumps(info, ensure_ascii=False, indent=2).encode("utf-8")


# ── watermark_add ──────────────────────────────────────────────────────────
def watermark_add(image_bytes: bytes, text: str = "ParFlow") -> bytes:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font_size = max(20, img.width // 20)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
    except Exception:
        font = ImageFont.load_default(size=font_size)
    # وسط الصورة
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (img.width - tw) // 2
    y = (img.height - th) // 2
    draw.text((x, y), text, font=font, fill=(255, 255, 255, 100))
    watermarked = Image.alpha_composite(img, overlay).convert("RGB")
    buf = io.BytesIO()
    watermarked.save(buf, format="PNG")
    return buf.getvalue()


# ── qr_generate ────────────────────────────────────────────────────────────
def qr_generate(text: str) -> bytes:
    qr = qrcode.make(text)
    buf = io.BytesIO()
    qr.save(buf, format="PNG")
    return buf.getvalue()


# ── image_palette ──────────────────────────────────────────────────────────
def image_palette(image_bytes: bytes, colors: int = 8) -> bytes:
    """Extract dominant colors as JSON. Deterministic; no AI model."""
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    image.thumbnail((256, 256))
    count = max(1, min(32, int(colors)))
    quantized = image.quantize(colors=count, method=Image.MEDIANCUT)
    palette = quantized.getpalette() or []
    counts = Counter(getattr(quantized, "get_flattened_data", quantized.getdata)())
    total = sum(counts.values()) or 1
    result = []
    for index, pixels in counts.most_common(count):
        red, green, blue = palette[index * 3:index * 3 + 3]
        result.append({
            "hex": f"#{red:02X}{green:02X}{blue:02X}",
            "rgb": [red, green, blue],
            "share_percent": round(pixels * 100 / total, 2),
        })
    return json.dumps({"colors": result}, indent=2).encode("utf-8")


# ── batch_image_info ───────────────────────────────────────────────────────
def batch_image_info(zip_bytes: bytes) -> bytes:
    """Inspect every image in a ZIP and return a CSV report."""
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["name", "format", "width", "height", "mode", "bytes", "error"])
    image_suffixes = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tiff", ".tif"}
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        for name in archive.namelist():
            if name.endswith("/") or Path(name).suffix.lower() not in image_suffixes:
                continue
            data = archive.read(name)
            try:
                with Image.open(io.BytesIO(data)) as image:
                    writer.writerow([name, image.format, image.width, image.height, image.mode, len(data), ""])
            except Exception as exc:
                writer.writerow([name, "", "", "", "", len(data), str(exc)])
    return output.getvalue().encode("utf-8")


# ── img_bg_remove ──────────────────────────────────────────────────────────
def img_bg_remove(image_bytes: bytes, tolerance: int = 36) -> bytes:
    """Remove a solid/near-solid background without an AI model.

    The background color is estimated from the image border. Only pixels
    connected to the border are made transparent, so a foreground object
    containing a similar color is not punched through. This is deliberately
    honest about its scope: it works best on product/logo/screenshot-style
    images with a plain background, not complex photographic scenes.
    """
    image = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
    width, height = image.size
    pixels = image.load()

    border = []
    step_x = max(1, width // 64)
    step_y = max(1, height // 64)
    for x in range(0, width, step_x):
        border.append(pixels[x, 0][:3])
        border.append(pixels[x, height - 1][:3])
    for y in range(0, height, step_y):
        border.append(pixels[0, y][:3])
        border.append(pixels[width - 1, y][:3])
    background = tuple(sorted(channel)[len(channel) // 2] for channel in zip(*border))
    limit = max(0, min(255, int(tolerance))) ** 2 * 3

    def is_background(x: int, y: int) -> bool:
        red, green, blue, _ = pixels[x, y]
        return (
            (red - background[0]) ** 2
            + (green - background[1]) ** 2
            + (blue - background[2]) ** 2
        ) <= limit

    visited = bytearray(width * height)
    queue: deque[tuple[int, int]] = deque()
    for x in range(width):
        queue.append((x, 0))
        queue.append((x, height - 1))
    for y in range(height):
        queue.append((0, y))
        queue.append((width - 1, y))

    while queue:
        x, y = queue.popleft()
        index = y * width + x
        if visited[index] or not is_background(x, y):
            continue
        visited[index] = 1
        red, green, blue, _ = pixels[x, y]
        pixels[x, y] = (red, green, blue, 0)
        if x > 0:
            queue.append((x - 1, y))
        if x + 1 < width:
            queue.append((x + 1, y))
        if y > 0:
            queue.append((x, y - 1))
        if y + 1 < height:
            queue.append((x, y + 1))

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
