"""Excel, CSV, and deterministic text tools."""

import csv
import io
import json
import re
import secrets
import string
import zipfile
from typing import List, Optional

import openpyxl
from docx import Document


# ══════════════════════════════════════════════════════
# EXCEL TOOLS
# ══════════════════════════════════════════════════════

def excel_to_csv(excel_bytes: bytes) -> bytes:
    """Convert the active Excel sheet to correctly quoted CSV."""
    workbook = openpyxl.load_workbook(io.BytesIO(excel_bytes), read_only=True, data_only=True)
    sheet = workbook.active
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    for row in sheet.iter_rows(values_only=True):
        writer.writerow(["" if cell is None else cell for cell in row])
    return output.getvalue().encode("utf-8")


def csv_to_excel(csv_bytes: bytes) -> bytes:
    """Convert CSV to Excel, preserving quoted commas and newlines."""
    text = csv_bytes.decode("utf-8-sig", errors="replace")
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    for row in csv.reader(io.StringIO(text)):
        sheet.append(row)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def excel_clean(excel_bytes: bytes) -> bytes:
    """حذف الصفوف الفارغة + trim كل الخلايا."""
    wb = openpyxl.load_workbook(io.BytesIO(excel_bytes))
    ws = wb.active
    rows_to_delete = []
    for i, row in enumerate(ws.iter_rows(), 1):
        all_empty = all(c.value is None or str(c.value).strip() == "" for c in row)
        if all_empty:
            rows_to_delete.append(i)
        else:
            for cell in row:
                if isinstance(cell.value, str):
                    cell.value = cell.value.strip()
    for i in reversed(rows_to_delete):
        ws.delete_rows(i)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def excel_report(excel_bytes: bytes) -> bytes:
    """Excel → Word report."""
    wb = openpyxl.load_workbook(io.BytesIO(excel_bytes), read_only=True, data_only=True)
    ws = wb.active
    doc = Document()
    doc.add_heading("Data Report", 0)
    table = doc.add_table(rows=1, cols=ws.max_column or 1)
    table.style = "Table Grid"
    # Header
    headers = [str(c.value or "") for c in next(ws.iter_rows(min_row=1, max_row=1))]
    for i, h in enumerate(headers):
        table.rows[0].cells[i].text = h
    # Rows
    for row in ws.iter_rows(min_row=2, values_only=True):
        cells = table.add_row().cells
        for i, val in enumerate(row):
            if i < len(cells):
                cells[i].text = str(val) if val is not None else ""
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def excel_merge(excel_bytes_list: List[bytes]) -> bytes:
    """دمج عدة ملفات Excel في ملف واحد."""
    merged_wb = openpyxl.Workbook()
    merged_wb.remove(merged_wb.active)
    for idx, b in enumerate(excel_bytes_list):
        src_wb = openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True)
        for sheet_name in src_wb.sheetnames:
            src_ws = src_wb[sheet_name]
            new_ws = merged_wb.create_sheet(title=f"File{idx+1}_{sheet_name}"[:31])
            for row in src_ws.iter_rows(values_only=True):
                new_ws.append(list(row))
    buf = io.BytesIO()
    merged_wb.save(buf)
    return buf.getvalue()


def excel_filter(excel_bytes: bytes, col_name: str = "", value: str = "") -> bytes:
    """تصفية صفوف الـ Excel حسب قيمة عمود معين."""
    wb = openpyxl.load_workbook(io.BytesIO(excel_bytes), data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return b"Empty file"

    headers = [str(c).lower() if c is not None else "" for c in rows[0]]

    # لو مافيش col_name أو value → نرجع الملف كما هو بعد clean
    if not col_name or not value:
        return excel_clean(excel_bytes)

    try:
        col_idx = headers.index(col_name.lower())
    except ValueError as exc:
        raise ValueError(
            f"Column '{col_name}' not found. Available: {', '.join(headers)}"
        ) from exc

    new_wb = openpyxl.Workbook()
    new_ws = new_wb.active
    new_ws.append(list(rows[0]))  # header
    matched = 0
    for row in rows[1:]:
        cell_val = str(row[col_idx]) if col_idx < len(row) and row[col_idx] is not None else ""
        if value.lower() in cell_val.lower():
            new_ws.append(list(row))
            matched += 1

    # A header-only workbook is the honest result when nothing matches;
    # returning plain text with an .xlsx filename would corrupt the output.

    buf = io.BytesIO()
    new_wb.save(buf)
    return buf.getvalue()


def data_summary(data_bytes: bytes) -> bytes:
    """Summarize an Excel or CSV table without AI or a network call."""
    try:
        workbook = openpyxl.load_workbook(io.BytesIO(data_bytes), read_only=True, data_only=True)
        rows = list(workbook.active.iter_rows(values_only=True))
        source = "Excel"
    except Exception:
        text = data_bytes.decode("utf-8-sig", errors="replace")
        rows = [tuple(row) for row in csv.reader(io.StringIO(text)) if row]
        source = "CSV"

    if not rows:
        raise ValueError("The table is empty or could not be read")

    headers = [str(header) if header is not None else f"Column {index}" for index, header in enumerate(rows[0], 1)]
    data_rows = rows[1:]
    lines = [
        "Data summary",
        "=" * 40,
        f"Rows: {len(data_rows):,}",
        f"Columns: {len(headers)}",
        f"Source: {source}",
        "",
        "Columns:",
    ]
    for index, header in enumerate(headers):
        values = [
            row[index]
            for row in data_rows
            if index < len(row) and row[index] is not None and str(row[index]).strip() != ""
        ]
        missing = len(data_rows) - len(values)
        numbers = []
        for value in values:
            try:
                numbers.append(float(str(value).replace(",", "")))
            except (TypeError, ValueError):
                numbers = []
                break
        if numbers:
            stats = f"min={min(numbers):g}, max={max(numbers):g}, avg={sum(numbers) / len(numbers):.2f}"
        else:
            stats = f"{len(values)} text values"
        missing_text = f" | missing: {missing}" if missing else ""
        lines.append(f"  - {header}: {stats}{missing_text}")
    return "\n".join(lines).encode("utf-8")


def col_extractor(excel_bytes: bytes, col_name: str) -> bytes:
    """Extract one Excel column as correctly quoted CSV."""
    workbook = openpyxl.load_workbook(io.BytesIO(excel_bytes), read_only=True, data_only=True)
    rows = list(workbook.active.iter_rows(values_only=True))
    if not rows:
        raise ValueError("The Excel file is empty")
    headers = [str(cell).lower() if cell is not None else "" for cell in rows[0]]
    try:
        index = headers.index(col_name.lower())
    except ValueError as exc:
        raise ValueError(
            f"Column '{col_name}' not found. Available: {', '.join(headers)}"
        ) from exc
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    for row in rows:
        writer.writerow([row[index] if index < len(row) and row[index] is not None else ""])
    return output.getvalue().encode("utf-8")


def csv_validate(csv_bytes: bytes) -> bytes:
    """Validate that every CSV record has the same number of columns."""
    text = csv_bytes.decode("utf-8-sig", errors="replace")
    try:
        rows = list(csv.reader(io.StringIO(text), strict=True))
    except csv.Error as exc:
        return f"Invalid CSV: {exc}".encode("utf-8")
    if not rows:
        raise ValueError("The CSV file is empty")
    column_count = len(rows[0])
    errors = [
        f"Row {index}: expected {column_count} columns, got {len(row)}"
        for index, row in enumerate(rows[1:], start=2)
        if len(row) != column_count
    ]
    if errors:
        return ("Validation failed:\n" + "\n".join(errors[:20])).encode("utf-8")
    return f"Valid CSV - {len(rows)} rows, {column_count} columns".encode("utf-8")

# ══════════════════════════════════════════════════════
# TEXT TOOLS
# ══════════════════════════════════════════════════════

def text_case(text: bytes, mode: str = "upper") -> bytes:
    t = text.decode("utf-8", errors="replace")
    if mode == "upper":
        return t.upper().encode()
    elif mode == "lower":
        return t.lower().encode()
    elif mode == "title":
        return t.title().encode()
    return t.encode()


def text_clean(text: bytes) -> bytes:
    t = text.decode("utf-8", errors="replace")
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'[^\w\s\u0600-\u06FF.,!?@#$%&*()-]', '', t)
    return t.encode("utf-8")


def remove_dupes(text: bytes) -> bytes:
    lines = text.decode("utf-8", errors="replace").splitlines()
    seen = set()
    result = []
    for line in lines:
        if line not in seen:
            seen.add(line)
            result.append(line)
    return "\n".join(result).encode("utf-8")


def extract_emails(text: bytes) -> bytes:
    t = text.decode("utf-8", errors="replace")
    emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', t)
    return "\n".join(set(emails)).encode("utf-8") or b"No emails found"


def extract_phones(text: bytes) -> bytes:
    t = text.decode("utf-8", errors="replace")
    phones = re.findall(r'[\+]?[\d\s\-\(\)]{8,15}', t)
    cleaned = [re.sub(r'\s', '', p) for p in phones if len(re.sub(r'\D', '', p)) >= 7]
    return "\n".join(dict.fromkeys(cleaned)).encode("utf-8") or b"No phone numbers found"


def text_to_json(text: bytes) -> bytes:
    lines = text.decode("utf-8", errors="replace").splitlines()
    result = {"lines": lines, "count": len(lines)}
    return json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8")


def text_clean_extended(text: bytes) -> bytes:
    return text_clean(text)


def password_gen(length: int = 16) -> bytes:
    chars = string.ascii_letters + string.digits + "!@#$%^&*"
    pwd = ''.join(secrets.choice(chars) for _ in range(length))
    return pwd.encode("utf-8")


_ARABIC_TO_LATIN = {
    "ا": "a", "أ": "a", "إ": "i", "آ": "a", "ب": "b", "ت": "t", "ث": "th",
    "ج": "j", "ح": "h", "خ": "kh", "د": "d", "ذ": "dh", "ر": "r", "ز": "z",
    "س": "s", "ش": "sh", "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "'",
    "غ": "gh", "ف": "f", "ق": "q", "ك": "k", "ل": "l", "م": "m", "ن": "n",
    "ه": "h", "و": "w", "ي": "y", "ة": "a", "ى": "a", "ؤ": "w", "ئ": "y",
    "ء": "'", "َ": "a", "ِ": "i", "ُ": "u", "ْ": "", "ّ": "",
}
_LATIN_TO_ARABIC = [
    ("sh", "ش"), ("kh", "خ"), ("th", "ث"), ("dh", "ذ"), ("gh", "غ"),
    ("a", "ا"), ("b", "ب"), ("t", "ت"), ("j", "ج"), ("h", "ح"), ("d", "د"),
    ("r", "ر"), ("z", "ز"), ("s", "س"), ("f", "ف"), ("q", "ق"), ("k", "ك"),
    ("l", "ل"), ("m", "م"), ("n", "ن"), ("w", "و"), ("y", "ي"), ("e", "ي"),
    ("i", "ي"), ("o", "و"), ("u", "و"), ("p", "ب"), ("v", "ف"), ("g", "ج"),
    ("c", "ك"), ("x", "كس"),
]


def text_transliterate(text: bytes, direction: str = "auto") -> bytes:
    """Transliterate Arabic <-> Latin letters locally; no model or network."""
    decoded = text.decode("utf-8", errors="replace")
    has_arabic = any("\u0600" <= char <= "\u06ff" for char in decoded)
    if direction == "auto":
        direction = "ar_to_lat" if has_arabic else "lat_to_ar"
    if direction == "ar_to_lat":
        return "".join(_ARABIC_TO_LATIN.get(char, char) for char in decoded).encode("utf-8")
    if direction == "lat_to_ar":
        lowered = decoded.lower()
        output = []
        index = 0
        while index < len(lowered):
            for latin, arabic in _LATIN_TO_ARABIC:
                if lowered.startswith(latin, index):
                    output.append(arabic)
                    index += len(latin)
                    break
            else:
                output.append(decoded[index])
                index += 1
        return "".join(output).encode("utf-8")
    raise ValueError("direction must be auto, ar_to_lat, or lat_to_ar")

def text_summarize(text: bytes, sentences: int = 3) -> bytes:
    """Deterministic extractive summary; no AI model or network call."""
    decoded = text.decode("utf-8", errors="replace")
    raw = re.split(r"(?<=[.!?؟])\s+|\n+", decoded)
    candidates = []
    seen = set()
    for part in raw:
        sentence = " ".join(part.strip().split())
        key = sentence.lower()
        if len(sentence.split()) >= 4 and key not in seen:
            candidates.append(sentence)
            seen.add(key)
    if not candidates:
        return decoded.strip()[:500].encode("utf-8")

    stop = {
        "the", "a", "an", "is", "in", "on", "at", "to", "of", "and", "or",
        "for", "with", "that", "this", "it", "from", "into", "are", "was",
        "were", "be", "by", "as", "at", "في", "من", "إلى", "على", "أن", "إن",
        "ما", "لا", "هو", "هي", "مع", "عن", "بعد", "قبل", "عند", "لدى",
    }
    frequency = {}
    for word in re.findall(r"\b\w{3,}\b", decoded.lower()):
        if word not in stop:
            frequency[word] = frequency.get(word, 0) + 1

    scored = []
    for index, sentence in enumerate(candidates):
        words = [word for word in re.findall(r"\b\w{3,}\b", sentence.lower()) if word not in stop]
        score = sum(frequency.get(word, 0) for word in words) / max(1, len(words) ** 0.5)
        if index == 0:
            score *= 1.25  # the opening sentence usually states the topic
        scored.append((score, index, sentence))
    chosen = sorted(
        sorted(scored, key=lambda item: item[0], reverse=True)[: max(1, sentences)],
        key=lambda item: item[1],
    )
    return " ".join(sentence for _, _, sentence in chosen).encode("utf-8")

def keyword_extract(text: bytes, top_n: int = 10) -> bytes:
    t = text.decode("utf-8", errors="replace")
    # بسيط: أكثر كلمات تكرراً (مش stop words)
    stop = {"the","a","an","is","in","on","at","to","of","and","or","for","with","that","this","it","as","be","by","from","are","was","were"}
    words = re.findall(r'\b[a-zA-Z\u0600-\u06FF]{3,}\b', t.lower())
    freq = {}
    for w in words:
        if w not in stop:
            freq[w] = freq.get(w, 0) + 1
    top = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:top_n]
    return "\n".join(f"{w}: {c}" for w, c in top).encode("utf-8")


def grammar_fix(text: bytes) -> bytes:
    """Basic deterministic grammar cleanup; no model or network."""
    decoded = text.decode("utf-8", errors="replace")
    fixed = re.sub(r"[ 	]+", " ", decoded)
    fixed = re.sub(r"\s+([,.!?;:])", r"\1", fixed)
    fixed = re.sub(r"([,.!?;:])([^\s\d])", r"\1 \2", fixed)
    fixed = re.sub(r"\b(\w+)(\s+\1\b)+", r"\1", fixed, flags=re.IGNORECASE)
    replacements = {
        r"\bthis are\b": "this is",
        r"\bthat are\b": "that is",
        r"\bI is\b": "I am",
        r"\bhe are\b": "he is",
        r"\bshe are\b": "she is",
        r"\bit are\b": "it is",
        r"\bthey is\b": "they are",
        r"\bwe is\b": "we are",
        r"\byou is\b": "you are",
    }
    for pattern, replacement in replacements.items():
        fixed = re.sub(pattern, replacement, fixed, flags=re.IGNORECASE)
    fixed = re.sub(
        r"(^|[.!?]\s+)([a-z])",
        lambda match: match.group(1) + match.group(2).upper(),
        fixed.strip(),
    )
    return fixed.encode("utf-8")
