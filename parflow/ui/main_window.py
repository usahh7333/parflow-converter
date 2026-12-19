"""
ParFlow Main Window — يجمع كل UI components
"""

import os
import platform
import subprocess
import time
from pathlib import Path

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QColor, QPalette
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QPushButton, QFileDialog, QLineEdit, QComboBox, QScrollArea,
    QFrame,
)

from parflow.theme import (
    BG0, BG1, BG2, BG3, BORD, BORD2, BRAND_A, BRAND_B,
    PURPLE, GREEN, AMBER, T1, T2, T3, QSS, make_icon_button, make_badge,
    make_convert_button, make_send_button,
)
from parflow.ui.sidebar import Sidebar
from parflow.ui.bubble import Bubble, FileChip
from parflow.ui.drop_zone import DropZone
from parflow.engine import Engine, MAX_LANES

APP_NAME = "ParFlow"

EXT_COL = {
    '.xlsx': GREEN, '.xls': GREEN,
    '.docx': BRAND_A, '.doc': BRAND_A,
    '.pptx': AMBER, '.ppt': AMBER,
    '.pdf': "#F5524F",
}


class ParFlowWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — 54 Tool Parallel File Converter")
        self.setMinimumSize(1200, 760)
        self.resize(1440, 880)
        self.setStyleSheet(QSS)

        self.engine = Engine()
        self.files = []
        self.history = []
        self._cw = None

        self._build_ui()

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        main = QHBoxLayout(root)
        main.setSpacing(0)
        main.setContentsMargins(0, 0, 0, 0)

        # Sidebar
        self.sidebar = Sidebar()
        self.sidebar.open_out_btn.clicked.connect(self._open_out)
        main.addWidget(self.sidebar)

        # Main panel
        mw = QWidget()
        mw.setStyleSheet(f"background:{BG0};")
        ml = QVBoxLayout(mw)
        ml.setSpacing(0)
        ml.setContentsMargins(0, 0, 0, 0)

        # Topbar
        tb = QFrame()
        tb.setFixedHeight(52)
        tb.setStyleSheet(f"QFrame{{background:{BG1};border-bottom:1px solid {BORD};}}")
        tbl = QHBoxLayout(tb)
        tbl.setContentsMargins(20, 0, 14, 0)
        title = QLabel(f"{APP_NAME} — Parallel File Converter")
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        title.setStyleSheet(f"color:{T1};")
        tbl.addWidget(title)
        tbl.addStretch()

        for icon, tip, slot in [("×", "Clear chat", self._clear),
                                 ("≡", "Settings", self._settings)]:
            b = make_icon_button(icon, tip)
            b.clicked.connect(slot)
            tbl.addWidget(b)

        tbl.addWidget(make_badge("Offline core", GREEN))

        tbl.addWidget(make_badge(f"⚡ {MAX_LANES} lanes", AMBER))
        ml.addWidget(tb)

        # Messages
        self.msg_sc = QScrollArea()
        self.msg_sc.setWidgetResizable(True)
        self.msg_sc.setFrameShape(QFrame.NoFrame)
        self.msg_sc.setStyleSheet(f"QScrollArea{{background:{BG0};border:none;}}")
        self.msg_w = QWidget()
        self.msg_w.setStyleSheet(f"background:{BG0};")
        self.msg_lay = QVBoxLayout(self.msg_w)
        self.msg_lay.setSpacing(12)
        self.msg_lay.setContentsMargins(22, 18, 22, 18)
        self.msg_lay.addStretch()
        self.msg_sc.setWidget(self.msg_w)
        ml.addWidget(self.msg_sc, 1)

        # Input area (with drop zone)
        self.dz = DropZone()
        self.dz.files_dropped.connect(self._on_drop)
        self.dz.setStyleSheet(f"background:{BG1}; border-top:1px solid {BORD};")
        dz_lay = QVBoxLayout(self.dz)
        dz_lay.setContentsMargins(14, 10, 14, 10)
        dz_lay.setSpacing(6)

        # Chips
        self.chips_sc = QScrollArea()
        self.chips_sc.setWidgetResizable(True)
        self.chips_sc.setFixedHeight(36)
        self.chips_sc.setFrameShape(QFrame.NoFrame)
        self.chips_sc.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        self.chips_w = QWidget()
        self.chips_w.setStyleSheet("background:transparent;")
        self.chips_lay = QHBoxLayout(self.chips_w)
        self.chips_lay.setContentsMargins(0, 0, 0, 0)
        self.chips_lay.setSpacing(5)
        self.chips_lay.addStretch()
        self.chips_sc.setWidget(self.chips_w)
        self.chips_sc.setVisible(False)
        dz_lay.addWidget(self.chips_sc)

        # Input row
        ir = QHBoxLayout()
        ir.setSpacing(7)

        att = QPushButton("📎")
        att.setFixedSize(40, 40)
        att.setFont(QFont("Segoe UI", 16))
        att.setToolTip("Add files")
        att.clicked.connect(self._upload)
        ir.addWidget(att)

        self.tool_selector = QComboBox()
        self.tool_selector.setMinimumWidth(220)
        self.tool_selector.setFixedHeight(40)
        self._build_tool_selector()
        ir.addWidget(self.tool_selector)

        self.inp = QLineEdit()
        self.inp.setPlaceholderText("Type a request in English or Arabic, or choose a tool…")
        self.inp.setFixedHeight(40)
        self.inp.returnPressed.connect(self._send)
        ir.addWidget(self.inp, 1)

        self.send_btn = make_send_button()
        self.send_btn.clicked.connect(self._send)
        ir.addWidget(self.send_btn)

        self.conv_btn = make_convert_button()
        self.conv_btn.clicked.connect(self._convert)
        ir.addWidget(self.conv_btn)

        dz_lay.addLayout(ir)

        hint = QLabel(f"Drop files here  •  {MAX_LANES} parallel lanes  •  54 local tools  •  no AI models")
        hint.setFont(QFont("Segoe UI", 10))
        hint.setStyleSheet(f"color:{T3};")
        hint.setAlignment(Qt.AlignCenter)
        dz_lay.addWidget(hint)

        ml.addWidget(self.dz)
        main.addWidget(mw)

        self._welcome()

    def _build_tool_selector(self):
        self.tool_selector.addItem("Auto-detect (local rules)", "__auto__")
        tools_by_group = self.engine.list_tools_by_group()
        group_names = {1: "Everyday conversions", 2: "Documents, data & text",
                       3: "Media & batch", 4: "Advanced pipelines"}
        for group in [1, 2, 3, 4]:
            tools = tools_by_group.get(group, [])
            if not tools:
                continue
            self.tool_selector.addItem(f"— {group_names[group]} ({len(tools)}) —", None)
            for t in tools:
                self.tool_selector.addItem(f"  {t.id}", t.id)

    def _welcome(self):
        self._add_bubble(
            f"Welcome to {APP_NAME}! ⚡\n\n"
            "54 file tools, all local. No AI models, API keys, or uploads.\n"
            "Drop files, choose a tool, or type a request such as: convert PDF to Word.\n\n"
            "PDF · Images · Video · Audio · Excel · CSV · Text · ZIP",
            "ai"
        )

    def _add_bubble(self, text, role):
        from PyQt5.QtWidgets import QWidget, QHBoxLayout
        from PyQt5.QtGui import QFont
        rw = QWidget()
        rw.setStyleSheet("background:transparent;")
        rl = QHBoxLayout(rw)
        rl.setSpacing(8)
        bbl = Bubble(text, role)
        bbl.setMaximumWidth(680)
        av = QLabel("You" if role == "user" else "PF")
        av.setFixedSize(30, 30)
        av.setAlignment(Qt.AlignCenter)
        av.setFont(QFont("Segoe UI", 9, QFont.Bold))
        av.setStyleSheet(f"""
            background:{'rgba(79,110,247,0.25)' if role == 'user' else 'rgba(0,200,255,0.15)'};
            border-radius:15px;
            color:{BRAND_A if role == 'user' else BRAND_B};
        """)
        if role == "user":
            rl.addStretch()
            rl.addWidget(bbl)
            rl.addWidget(av)
        else:
            rl.addWidget(av)
            rl.addWidget(bbl)
            rl.addStretch()
        self.msg_lay.insertWidget(self.msg_lay.count() - 1, rw)
        QTimer.singleShot(30, self._scroll_bot)
        return bbl

    def _scroll_bot(self):
        sb = self.msg_sc.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _upload(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "اختر الملفات", "",
            "All Supported (*.pdf *.jpg *.jpeg *.png *.gif *.webp *.bmp "
            "*.mp4 *.avi *.mov *.mkv *.mp3 *.wav "
            "*.xlsx *.xls *.docx *.doc *.pptx *.ppt "
            "*.csv *.zip *.txt);;All (*)"
        )
        if paths:
            self._add_files(paths)

    def _on_drop(self, paths):
        self._add_files(paths)
        if paths:
            self._add_bubble(f"📂 تم استقبال {len(paths)} ملف", "user")

    def _add_files(self, paths):
        added = 0
        for p in paths:
            if p not in self.files:
                self.files.append(p)
                chip = FileChip(p)
                chip.remove_sig.connect(self._rm_file)
                self.chips_lay.insertWidget(self.chips_lay.count() - 1, chip)
                added += 1
        if added:
            self.chips_sc.setVisible(True)
            n = len(self.files)
            self.conv_btn.setEnabled(True)
            self.conv_btn.setText(f"⚡ Convert {n} file{'s' if n > 1 else ''}")
            self.sidebar.preview_lanes(self.files)

    def _rm_file(self, path):
        self.files.remove(path)
        for i in range(self.chips_lay.count() - 1):
            w = self.chips_lay.itemAt(i)
            if w and isinstance(w.widget(), FileChip) and w.widget().path == path:
                w.widget().deleteLater()
                break
        n = len(self.files)
        if not n:
            self.chips_sc.setVisible(False)
            self.conv_btn.setEnabled(False)
            self.conv_btn.setText("⚡ Convert Now")
        else:
            self.conv_btn.setText(f"⚡ Convert {n} file{'s' if n > 1 else ''}")
        self.sidebar.preview_lanes(self.files)

    def _send(self):
        """Explain the deterministic local rule match; no AI service is used."""
        txt = self.inp.text().strip()
        user_txt = txt or f"رفعت {len(self.files)} ملف"
        self.inp.clear()
        self._add_bubble(user_txt, "user")
        self.history.append({"role": "user", "content": user_txt})

        tasks = self.engine.parse_request(txt) if txt else []
        if tasks:
            tools = "\n".join(f"• {task.tool_id}" for task in tasks)
            reply = f"✅ فهمت طلبك بقواعد محلية. هشتغل على:\n{tools}\n\nاضغط Convert للتنفيذ."
        elif self.files:
            reply = "اختر أداة من القائمة أو اكتب طلباً مثل: حول PDF إلى Word، ثم اضغط Convert."
        else:
            reply = "ارفع ملفاً واختر أداة من القائمة، أو اكتب طلب التحويل."
        self._add_bubble(reply, "ai")
        self.history.append({"role": "assistant", "content": reply})

    def _convert(self):
        if not self.files:
            self._add_bubble("⚠ ارفع ملفات أولاً.", "ai")
            return

        selected = self.tool_selector.currentData()

        if selected and selected != "__auto__":
            tool_id = selected
        else:
            last_msg = self.history[-1]["content"] if self.history else ""
            tasks = self.engine.parse_request(last_msg)
            if tasks:
                tool_id = tasks[0].tool_id
            else:
                self._add_bubble("لم أفهم الطلب. اختر أداة من القائمة.", "ai")
                return

        n = len(self.files)
        self._add_bubble(
            f"⚡ بدأ التشغيل: {tool_id}\n"
            f"{n} ملف على {min(5, n)} مسارات متوازية\n"
            f"المخرجات في: {self.engine.get_output_dir()}",
            "ai"
        )

        self.conv_btn.setEnabled(False)
        self._start_time = time.time()
        self.sidebar.preview_lanes(self.files)
        self._run_tool(tool_id, self.files, self.engine.get_output_dir())

    def _run_tool(self, tool_id, file_paths, out_dir):
        from core.models import Task
        import asyncio

        multi_input_tools = {
            "pdf_merge", "image_to_pdf", "excel_merge", "video_merge", "video_montage"
        }
        files = {}
        tasks = []
        for index, file_path in enumerate(file_paths):
            path = Path(file_path)
            key = f"{index:04d}-{path.name}"
            files[key] = path.read_bytes()
            if tool_id not in multi_input_tools:
                params = {}
                if path.suffix:
                    params["ext"] = path.suffix.lstrip(".").lower()
                tasks.append(Task(tool_id=tool_id, params=params, file_key=key))
        if tool_id in multi_input_tools:
            params = {}
            if file_paths and Path(file_paths[0]).suffix:
                params["ext"] = Path(file_paths[0]).suffix.lstrip(".").lower()
            tasks = [Task(tool_id=tool_id, params=params)]

        self.sidebar.status_l.setText(f"● Running {tool_id}")
        loop = asyncio.new_event_loop()

        async def run():
            try:
                executor = self.engine.get_executor()
                self._worker = executor

                async def progress(msg):
                    self._add_bubble(msg, "ai")

                results = await executor.run_with_progress(tasks, files, progress)
                ok = sum(1 for result in results if result.success)
                fail = sum(1 for result in results if not result.success)
                elapsed = time.time() - self._start_time
                stamp = int(time.time())

                for index, result in enumerate(results, start=1):
                    if result.success and result.data:
                        suffix = Path(result.filename).suffix or ".bin"
                        stem = Path(result.filename).stem or tool_id
                        out_path = Path(out_dir) / f"{stem}_{stamp}_{index:03d}{suffix}"
                        out_path.write_bytes(result.data)
                        self._add_bubble(
                            f"✅ {result.tool_id} → {out_path} ({result.duration:.1f}s)", "ai"
                        )
                    elif not result.success:
                        self._add_bubble(f"❌ {result.tool_id}: {result.error}", "ai")

                self._add_bubble(f"✅ اكتمل: {ok} نجح / {fail} فشل / {elapsed:.1f}s", "ai")
            except Exception as exc:
                self._add_bubble(f"❌ خطأ: {exc}", "ai")
            finally:
                self.sidebar.status_l.setText("● Ready")
                self.conv_btn.setEnabled(True)
                count = len(self.files)
                self.conv_btn.setText(
                    f"⚡ Convert {count} file{'s' if count > 1 else ''}" if count else "⚡ Convert Now"
                )

        loop.run_until_complete(run())
        loop.close()

    def _clear(self):
        self.history.clear()
        while self.msg_lay.count() > 1:
            item = self.msg_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._welcome()

    def _settings(self):
        d = QFileDialog.getExistingDirectory(self, "مجلد الإخراج", self.engine.get_output_dir())
        if d:
            self.engine.set_output_dir(d)
            self.sidebar.set_output_dir(d)

    def _open_out(self):
        path = self.engine.get_output_dir()
        try:
            if platform.system() == "Windows":
                os.startfile(path)
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception:
            pass
