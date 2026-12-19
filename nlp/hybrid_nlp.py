"""Local Arabic/English rule-based request parser.

No model download and no network call: a request such as
"convert PDF to Word and extract the image palette" becomes a list of tool tasks.
"""

import re
import sys
from typing import List, Optional, Dict, Tuple

from core.models import Task

try:
    from core.registry import TOOLS
except ImportError:
    try:
        from registry import TOOLS
    except ImportError:
        TOOLS = {}


# ══════════════════════════════════════════════════════
# LAYER 1: Rule-based
# ══════════════════════════════════════════════════════

INTENT_RULES = [
    # PDF
    (r"pdf.{0,10}(word|وورد|docx)",                                        "pdf_to_word",    0.95),
    (r"(word|وورد|docx).{0,10}pdf",                                        "word_to_pdf",    0.95),
    (r"pdf.{0,10}(text|نص|txt)",                                           "pdf_to_text",    0.95),
    (r"(دمج\w*|merge|اجمع).{0,10}pdf|pdf.{0,10}(دمج\w*|merge)",           "pdf_merge",      0.90),
    (r"(قسم|split|افصل).{0,10}pdf",                                        "pdf_split",      0.90),
    (r"(ضغط\w*|compress).{0,10}pdf|pdf.{0,10}(ضغط\w*|compress)",          "pdf_compress",   0.90),
    (r"(صورة|image).{0,10}pdf",                                            "image_to_pdf",   0.85),
    (r"(صور|images).{0,10}pdf|pdf.{0,10}(صور|images)",                    "pdf_images",     0.85),
    # Image
    (r"(resize|تغيير حجم|كبّر\w*|صغّر\w*)",                               "img_resize",     0.90),
    (r"(compress|ضغط\w*).{0,10}(image|صورة)",                             "img_compress",   0.90),
    (r"(قص\w*|crop|اقطع).{0,10}صورة",                                     "img_crop",       0.90),
    (r"(دوّر\w*|rotate).{0,10}صورة",                                       "img_rotate",     0.90),
    (r"(حول\w*|convert).{0,10}(صورة|image)|صورة.{0,10}(png|jpg|jpeg|webp|bmp)|convert.{0,15}(png|jpg|jpeg|webp|bmp)", "img_convert", 0.85),
    (r"(بيانات|metadata|exif).{0,10}صورة",                                "img_metadata",   0.85),
    (r"(ووترمارك|watermark|علامة مائية)",                                  "watermark_add",  0.95),
    (r"(qr|كود qr|qr code)",                                               "qr_generate",    0.98),
    (r"(ازل\w*|احذف|remove|حذف).{0,10}(خلفية|background)|"
     r"(خلفية|background).{0,10}(ازل\w*|remove|احذف|حذف)",              "img_bg_remove",  0.90),
    (r"(palette|dominant colors|ألوان|لوحة ألوان)", "image_palette", 0.95),
    # Excel
    (r"(excel|اكسل).{0,10}csv",                                            "excel_to_csv",   0.95),
    (r"csv.{0,10}(excel|اكسل)",                                            "csv_to_excel",   0.95),
    (r"(نظف\w*|clean).{0,10}(excel|اكسل)",                                "excel_clean",    0.90),
    (r"(excel|اكسل).{0,10}(تقرير|report|word|وورد)",                      "excel_report",   0.90),
    (r"طلع.{0,5}تقرير|تقرير.{0,5}(excel|اكسل)",                          "excel_report",   0.85),
    (r"(دمج\w*|merge).{0,10}(excel|اكسل)",                                "excel_merge",    0.90),
    (r"(فلتر|filter|صنّف).{0,10}(excel|اكسل)",                            "excel_filter",   0.85),
    (r"(تحقق|validate).{0,10}csv",                                         "csv_validate",   0.90),
    (r"(ملخص|summary|احصاء|stats).{0,10}(بيانات|data)",                   "data_summary",   0.85),
    (r"(عمود|column).{0,10}(استخرج|extract)",                             "col_extractor",  0.85),
    # Text
    (r"(transliterate|نقحرة|فرانكو|حروف لاتينية)", "text_transliterate", 0.95),
    (r"(لخّ?ص\w*|لخص\w*|summarize|ملخص\w*|summary)",                     "text_summarize", 0.90),
    (r"(كلمات مفتاحية|keywords|keyword)",                                  "keyword_extract",0.90),
    (r"(تصحيح|grammar|إملاء|spell)",                                       "grammar_fix",    0.90),
    (r"(uppercase|lowercase|كابيتال|كبير|صغير).{0,10}(نص|text)",          "text_case",      0.85),
    (r"(نظف\w*|clean).{0,10}(نص|text)",                                   "text_clean",     0.85),
    (r"(تكرار|duplicate|مكرر)",                                            "remove_dupes",   0.90),
    (r"(استخرج|extract).{0,15}(ايميل|ايميلات|إيميل|إيميلات|email)|(ايميلات|إيميلات|emails)", "extract_emails", 0.95),
    (r"(استخرج|extract).{0,15}(تليفون|phone|رقم|ارقام)|ارقام.{0,10}تليفون|(phones|phone numbers)", "extract_phones", 0.95),
    (r"(json|تحويل json)",                                                 "text_to_json",   0.90),
    (r"(باسورد|password|كلمة مرور)",                                       "password_gen",   0.95),
    (r"(رابط|url|لينك|link).{0,10}(نظف|clean|tracking)|(نظف|clean).{0,10}(رابط|url|لينك|link)", "url_clean", 0.90),
    # Video
    (r"(قطع\w*|trim|cut).{0,10}(فيديو|video)",                            "video_trim",     0.95),
    (r"(دمج\w*|merge).{0,10}(فيديو|video)",                               "video_merge",    0.95),
    (r"(حول\w*|convert).{0,10}(فيديو|video)",                             "video_convert",  0.90),
    (r"(ضغط\w*|compress).{0,10}(فيديو|video)|(فيديو|video).{0,10}(ضغط\w*|compress)", "video_compress", 0.90),
    (r"(فريم|frame|صور من فيديو)",                                         "video_frames",   0.90),
    (r"(بيانات|metadata|info).{0,10}(فيديو|video)",                       "video_metadata", 0.85),
    (r"(استخرج|extract).{0,10}(صوت|audio)|(صوت|audio).{0,10}(استخرج|extract)", "audio_extract", 0.90),
    (r"(waveform|موجة صوت|رسم صوتي)", "audio_waveform", 0.90),
    (r"(اسم|rename|سمّ\w*).{0,10}(ملف|file)",                             "file_rename",    0.85),
    (r"(نظّم\w*|organize|رتّب\w*).{0,10}(ملف|file)",                      "file_organizer", 0.85),
    (r"(مونتاج|montage|video edit)",                                       "video_montage",  0.90),
    (r"(مشاهد|scene).{0,10}(كشف|detect)",                                 "scene_detect",   0.90),
    (r"(batch image|تقرير صور|كل الصور)", "batch_image_info", 0.90),
    (r"(batch|جماعي|كل الملفات).{0,10}(convert|تحويل)",                   "batch_convert",  0.85),
]

_COMPILED = [(re.compile(re.sub(r"[أإآ]", "ا", p), re.IGNORECASE | re.DOTALL), tid, conf)
             for p, tid, conf in INTENT_RULES]

# Connector verbs for splitting
_CONNECTOR_VERBS = [
    "اعمل", "ارفع", "استخرج", "ضغط", "حول", "ترجم", "لخص", "انسخ", "نسخ",
    "دمج", "قسم", "قطع", "طلع", "نظف", "ازل", "دوّر",
    "كبّر", "صغّر", "قص", "سمّ", "نظّم", "كشف",
]


def _preprocess(text: str) -> str:
    """تنظيف النص."""
    text = re.sub(r'[أإآ]', 'ا', text)
    text = re.sub(r'[\u064B-\u065F]', '', text)
    return text.strip()


def _split_segments(text: str) -> List[str]:
    """تقسيم الجملة على الـ connectors."""
    verbs_pattern = "|".join(_CONNECTOR_VERBS)
    pattern = re.compile(
        rf'\s+(?=و(?:{verbs_pattern})|and\s|then\s|ثم\s|بعدين\s)',
        re.IGNORECASE
    )
    parts = pattern.split(text)
    if len(parts) > 1:
        return [p.strip() for p in parts if p.strip()]
    parts2 = re.split(r'[،,;]\s*', text)
    if len(parts2) > 1:
        return [p.strip() for p in parts2 if p.strip()]
    return [text.strip()]


def _extract_params(segment: str, tool_id: str) -> Dict:
    params = {}
    numbers = re.findall(r'\d+', segment)
    if tool_id == "img_resize":
        params["width"]  = int(numbers[0]) if len(numbers) > 0 else 800
        params["height"] = int(numbers[1]) if len(numbers) > 1 else 600
    elif tool_id == "img_compress":
        params["quality"] = int(numbers[0]) if numbers else 60
    elif tool_id == "img_rotate":
        params["degrees"] = int(numbers[0]) if numbers else 90
    elif tool_id == "img_convert":
        for fmt in ["png","jpg","jpeg","webp","bmp","gif"]:
            if fmt in segment.lower():
                params["target_format"] = fmt.upper(); break
        else:
            params["target_format"] = "PNG"
    elif tool_id == "text_case":
        if any(w in segment.lower() for w in ["upper","كبير","capital"]):
            params["mode"] = "upper"
        elif any(w in segment.lower() for w in ["lower","صغير"]):
            params["mode"] = "lower"
        else:
            params["mode"] = "title"
    elif tool_id == "video_trim":
        params["start"] = float(numbers[0]) if len(numbers) > 0 else 0
        params["end"]   = float(numbers[1]) if len(numbers) > 1 else 30
    elif tool_id == "video_frames":
        params["fps"] = float(numbers[0]) if numbers else 1.0
    elif tool_id == "password_gen":
        params["length"] = int(numbers[0]) if numbers else 16
    elif tool_id == "watermark_add":
        m = re.search(r'["\'](.+?)["\']', segment)
        params["text"] = m.group(1) if m else "ParFlow"

    return params


def rule_based_parse(text: str) -> List[Task]:
    tasks, seen = [], set()

    def try_match_text(seg: str, original: str) -> bool:
        """جرب تمسك tool من نص."""
        for pattern, tool_id, conf in _COMPILED:
            if pattern.search(seg) and tool_id not in seen:
                params = _extract_params(original, tool_id)
                tasks.append(Task(tool_id=tool_id, params=params,
                                  raw_text=original, confidence=conf, source="rule"))
                seen.add(tool_id)
                return True
        return False

    # Pass 1: segment by segment
    segments = _split_segments(text)
    for seg in segments:
        # جرب الـ segment كاملاً
        if not try_match_text(seg, seg):
            # جرب بعد حذف الـ و من الأول
            cleaned = re.sub(r'^و', '', seg).strip()
            try_match_text(cleaned, seg)

    # Pass 2: full text scan للـ tools اللي الـ splitter فاتها
    for pattern, tool_id, conf in _COMPILED:
        if tool_id not in seen and pattern.search(text):
            params = _extract_params(text, tool_id)
            tasks.append(Task(tool_id=tool_id, params=params,
                              raw_text=text, confidence=conf * 0.9, source="rule"))
            seen.add(tool_id)

    return tasks


# ══════════════════════════════════════════════════════
# Main parser
# ══════════════════════════════════════════════════════

def parse(text: str) -> List[Task]:
    """Parse an Arabic or English request into tool tasks."""
    if not text.strip():
        return []
    return rule_based_parse(_preprocess(text))


def parse_menu_choice(choice: str) -> Optional[Task]:
    tools_list = list(TOOLS.values())
    m = re.match(r'^(\d+)$', choice.strip())
    if m:
        idx = int(m.group(1)) - 1
        if 0 <= idx < len(tools_list):
            return Task(tool_id=tools_list[idx].id)
    if choice.strip() in TOOLS:
        return Task(tool_id=choice.strip())
    q = choice.lower()
    for tool in tools_list:
        if q in tool.name.lower() or q in tool.id:
            return Task(tool_id=tool.id)
    return None


def nlp_status() -> dict:
    return {"rule_based": True, "network": False}
