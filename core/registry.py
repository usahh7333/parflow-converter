"""Tool registry: metadata for ParFlow's 54 local-first tools."""

from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class ToolMeta:
    id: str
    name: str
    group: int
    accepts: List[str]          # ["pdf", "image", "any", ...]
    returns: str                # "pdf", "text", "excel", ...
    keywords_ar: List[str]      # كلمات عربية للـ intent parser
    keywords_en: List[str]      # كلمات إنجليزية
    description: str = ""



TOOLS: dict[str, ToolMeta] = {}

def _reg(tool: ToolMeta):
    TOOLS[tool.id] = tool
    return tool

# ══════════════════════════════════════════════════════
# GROUP 1 — everyday conversions
# ══════════════════════════════════════════════════════

_reg(ToolMeta("pdf_to_word",    "PDF to Word",         1, ["pdf"],          "docx",  ["حول","وورد","word"],       ["convert","word","docx"]))
_reg(ToolMeta("pdf_to_text",    "PDF to Text",         1, ["pdf"],          "txt",   ["نص","استخرج نص"],          ["text","extract","txt"]))
_reg(ToolMeta("pdf_merge",      "Merge PDFs",            1, ["pdf"],          "pdf",   ["دمج","اجمع"],              ["merge","combine"]))
_reg(ToolMeta("pdf_split",      "Split PDF",          1, ["pdf"],          "zip",   ["قسم","افصل"],              ["split","separate"]))
_reg(ToolMeta("pdf_compress",   "Compress PDF",            1, ["pdf"],          "pdf",   ["ضغط"],                    ["compress","reduce"]))
_reg(ToolMeta("image_to_pdf",   "Image to PDF",         1, ["image"],        "pdf",   ["صورة لـ pdf","حول صورة"], ["image to pdf"]))
_reg(ToolMeta("word_to_pdf",    "Word to PDF",         1, ["docx","doc"],   "pdf",   ["وورد لـ pdf"],            ["word to pdf"]))
_reg(ToolMeta("excel_to_csv",   "Excel to CSV",        1, ["xlsx","xls"],   "csv",   ["اكسل csv","حول اكسل"],   ["excel to csv"]))
_reg(ToolMeta("csv_to_excel",   "CSV to Excel",        1, ["csv"],          "xlsx",  ["csv اكسل"],               ["csv to excel"]))
_reg(ToolMeta("img_resize",     "Resize Image",    1, ["image"],        "image", ["حجم","كبّر","صغّر"],       ["resize","scale"]))
_reg(ToolMeta("img_compress",   "Compress Image",          1, ["image"],        "image", ["ضغط صورة"],               ["compress image"]))
_reg(ToolMeta("img_crop",       "Crop Image",           1, ["image"],        "image", ["قص","اقطع"],              ["crop"]))
_reg(ToolMeta("img_rotate",     "Rotate Image",        1, ["image"],        "image", ["دوّر"],                   ["rotate"]))
_reg(ToolMeta("img_convert",    "Convert Image Format",  1, ["image"],        "image", ["حول صورة","png","jpg"],    ["convert image","format"]))
_reg(ToolMeta("img_metadata",   "Image Metadata",     1, ["image"],        "text",  ["بيانات","معلومات صورة"],  ["metadata","exif"]))
_reg(ToolMeta("qr_generate",    "Generate QR Code",     1, ["text"],         "image", ["qr","كود qr"],            ["qr","qrcode"]))
_reg(ToolMeta("watermark_add",  "Add Watermark",    1, ["image","pdf"],  "image", ["ووترمارك","علامة مائية"], ["watermark"]))
_reg(ToolMeta("text_case",      "Change Text Case",   1, ["text"],         "text",  ["كابيتال","صغير","كبير"],  ["uppercase","lowercase","case"]))
_reg(ToolMeta("text_clean",     "Clean Text",        1, ["text"],         "text",  ["نظف","ازل مسافات"],       ["clean","remove spaces"]))
_reg(ToolMeta("remove_dupes",   "Remove Duplicate Lines",       1, ["text","csv"],   "text",  ["تكرار","ازل المكرر"],     ["duplicate","remove duplicates"]))
_reg(ToolMeta("extract_emails", "Extract Email Addresses",  1, ["text","pdf"],   "text",  ["ايميل","استخرج ايميل"],   ["email","extract emails"]))
_reg(ToolMeta("extract_phones", "Extract Phone Numbers",    1, ["text","pdf"],   "text",  ["رقم","تليفون","موبايل"],   ["phone","extract numbers"]))
_reg(ToolMeta("text_to_json",   "Text to JSON",        1, ["text"],         "json",  ["json","تحويل json"],       ["json","convert json"]))
_reg(ToolMeta("password_gen",   "Generate Password",  1, ["none"],         "text",  ["باسورد","كلمة مرور"],      ["password","generate"]))
_reg(ToolMeta("file_rename",    "Rename Files in ZIP", 1, ["any"],          "any",   ["اسم","غيّر الاسم"],        ["rename","batch rename"]))

# ══════════════════════════════════════════════════════
# GROUP 2 — documents, data, and text
# ══════════════════════════════════════════════════════

_reg(ToolMeta("image_palette", "Extract Image Color Palette", 2, ["image"], "json", ["ألوان","لوحة ألوان"], ["palette","dominant colors","color palette"]))
_reg(ToolMeta("pdf_images",     "Extract PDF Images",  2, ["pdf"],          "zip",   ["صور من pdf","استخرج صور"],        ["extract images pdf"]))
_reg(ToolMeta("excel_clean",    "Clean Excel",      2, ["xlsx"],         "xlsx",  ["نظف اكسل","ازل فراغات"],          ["clean excel"]))
_reg(ToolMeta("excel_report",   "Excel to Word Report",   2, ["xlsx"],         "docx",  ["تقرير","حول اكسل لتقرير"],        ["excel report","word report"]))
_reg(ToolMeta("excel_filter",   "Filter Excel",       2, ["xlsx"],         "xlsx",  ["فلتر","صنّف"],                   ["filter","sort excel"]))
_reg(ToolMeta("excel_merge",    "Merge Excel Files",        2, ["xlsx"],         "xlsx",  ["دمج اكسل"],                      ["merge excel"]))
_reg(ToolMeta("csv_validate",   "Validate CSV",    2, ["csv"],          "text",  ["تحقق","صحة csv"],                 ["validate csv"]))
_reg(ToolMeta("data_summary",   "Data Summary",    2, ["xlsx","csv"],   "text",  ["ملخص","احصاء","stats"],          ["summary","statistics"]))
_reg(ToolMeta("col_extractor",  "Extract Column",    2, ["xlsx","csv"],   "csv",   ["عمود","استخرج عمود"],            ["column","extract column"]))
_reg(ToolMeta("text_transliterate", "Arabic/Latin Transliteration", 2, ["text"], "text", ["نقحرة","حروف لاتينية","فرانكو"], ["transliterate","arabic latin","franco"]))
_reg(ToolMeta("text_summarize", "Summarize Text",        2, ["text","pdf"],   "text",  ["لخّص","ملخص"],                   ["summarize","summary"]))
_reg(ToolMeta("keyword_extract","Extract Keywords",   2, ["text"],         "text",  ["كلمات مفتاحية","استخرج كلمات"],  ["keywords","extract keywords"]))
_reg(ToolMeta("grammar_fix",    "Grammar Cleanup",      2, ["text"],         "text",  ["تصحيح","نحو","إملاء"],           ["grammar","spell check"]))
_reg(ToolMeta("audio_extract",  "Extract / Convert Audio",     2, ["video"],        "mp3",   ["صوت","استخرج صوت"],              ["audio","extract audio"]))
_reg(ToolMeta("img_bg_remove", "Remove Solid Background", 2, ["image"], "image", ["خلفية","ازل الخلفية"], ["background","remove background","transparent"]))
_reg(ToolMeta("url_clean", "Clean Tracking URL", 2, ["text"], "text", ["نظف رابط","رابط","لينك"], ["url","clean link","tracking"]))
_reg(ToolMeta("file_organizer", "Organize Files in ZIP",     2, ["any"],          "zip",   ["رتّب","نظّم ملفات"],             ["organize","sort files"]))

# ══════════════════════════════════════════════════════
# GROUP 3 — media and batch work
# ══════════════════════════════════════════════════════

_reg(ToolMeta("video_trim",     "Trim Video",       3, ["video"],        "video", ["قطع","اقطع فيديو","trim"],       ["trim","cut video"]))
_reg(ToolMeta("video_merge",    "Merge Videos",    3, ["video"],        "video", ["دمج فيديو","اجمع فيديو"],        ["merge video","combine video"]))
_reg(ToolMeta("video_convert",  "Convert Video",3, ["video"],        "video", ["حول فيديو","mp4","avi"],         ["convert video","video format"]))
_reg(ToolMeta("video_compress", "Compress Video",       3, ["video"],        "video", ["ضغط فيديو"],                    ["compress video"]))
_reg(ToolMeta("video_frames",   "Extract Video Frames", 3, ["video"],        "zip",   ["فريم","صور من فيديو"],           ["frames","extract frames"]))
_reg(ToolMeta("video_metadata", "Video Metadata",  3, ["video"],        "text",  ["بيانات فيديو","معلومات فيديو"], ["video metadata","video info"]))
_reg(ToolMeta("audio_waveform", "Audio Waveform Image", 3, ["audio","video"], "image", ["موجة صوت","رسم صوتي"], ["waveform","audio image"]))
_reg(ToolMeta("batch_image_info", "Batch Image Report", 3, ["zip","image"], "csv", ["تقرير صور","كل الصور"], ["batch image info","image report"]))
_reg(ToolMeta("batch_convert",  "Batch Convert ZIP",    3, ["zip"],           "zip",   ["تحويل جماعي","كل الملفات"],     ["batch convert","bulk convert"]))

# ══════════════════════════════════════════════════════
# GROUP 4 — advanced media pipelines
# ══════════════════════════════════════════════════════

_reg(ToolMeta("video_montage",  "Video Montage",    4, ["video","image"], "video", ["مونتاج","تعديل فيديو"],         ["montage","video editing"]))
_reg(ToolMeta("scene_detect",   "Detect Video Scenes",     4, ["video"],        "text",  ["مشاهد","كشف مشاهد"],            ["scene detection","scenes"]))
_reg(ToolMeta("multi_tool",     "Multi-Tool Pipeline",    4, ["any"],           "zip",   ["كل حاجة","متعدد"],              ["multiple","parallel tools"]))

def get_tool(tool_id: str) -> Optional[ToolMeta]:
    return TOOLS.get(tool_id)

def search_tools(query: str) -> List[ToolMeta]:
    """Search by tool id, display name, or Arabic/English keyword."""
    q = query.lower()
    return [t for t in TOOLS.values()
            if q in t.id or q in t.name.lower()
            or any(q in k for k in t.keywords_en)
            or any(q in k for k in t.keywords_ar)]

def list_by_group(group: int) -> List[ToolMeta]:
    return [t for t in TOOLS.values() if t.group == group]
