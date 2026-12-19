"""
Chat Bubble + File Chip
"""

from datetime import datetime
from pathlib import Path

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QSizePolicy
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QSizePolicy, QPushButton

from parflow.theme import BRAND_A, BG2, BG3, BORD, T1, T2, T3, GREEN, AMBER, RED


class Bubble(QFrame):
    def __init__(self, text, role, parent=None):
        super().__init__(parent)
        is_u = role == "user"
        self.setStyleSheet(f"""
            QFrame {{
                background:{BRAND_A + '22' if is_u else BG2};
                border:1px solid {BRAND_A + '44' if is_u else BORD};
                border-radius:12px;
                {'border-bottom-right-radius:3px;' if is_u else 'border-bottom-left-radius:3px;'}
            }}
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(13, 9, 13, 9)
        lay.setSpacing(2)
        self.lbl = QLabel(text)
        self.lbl.setWordWrap(True)
        self.lbl.setFont(QFont("Segoe UI", 13))
        self.lbl.setStyleSheet(f"color:{T1}; background:transparent; border:none;")
        self.lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        lay.addWidget(self.lbl)
        ts = QLabel(datetime.now().strftime("%H:%M"))
        ts.setFont(QFont("Segoe UI", 10))
        ts.setStyleSheet(f"color:{T3}; background:transparent; border:none;")
        ts.setAlignment(Qt.AlignRight if is_u else Qt.AlignLeft)
        lay.addWidget(ts)

    def append(self, t):
        self.lbl.setText(self.lbl.text() + t)


EXT_COL = {
    '.xlsx': GREEN, '.xls': GREEN,
    '.docx': BRAND_A, '.doc': BRAND_A,
    '.pptx': AMBER, '.ppt': AMBER,
    '.pdf': RED,
}


class FileChip(QFrame):
    remove_sig = pyqtSignal(str)

    def __init__(self, path, parent=None):
        super().__init__(parent)
        self.path = path
        ext = Path(path).suffix.lower()
        col = EXT_COL.get(ext, T2)
        name = Path(path).name
        disp = name[:22] + '…' if len(name) > 24 else name

        self.setFixedHeight(26)
        self.setStyleSheet(f"""
            QFrame {{ background:{BG3}; border:1px solid {col}55;
                      border-radius:13px; }}
        """)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 0, 5, 0)
        lay.setSpacing(4)

        tag = QLabel(ext.upper().lstrip('.'))
        tag.setFont(QFont("Segoe UI", 9, QFont.Bold))
        tag.setStyleSheet(f"color:{col}; border:none; background:transparent;")
        lay.addWidget(tag)

        nl = QLabel(disp)
        nl.setFont(QFont("Segoe UI", 11))
        nl.setStyleSheet(f"color:{T1}; border:none; background:transparent;")
        lay.addWidget(nl)

        xb = QPushButton("×")
        xb.setFixedSize(14, 14)
        xb.setStyleSheet(f"""
            QPushButton {{ background:transparent; border:none;
                color:{T3}; font-size:14px; padding:0; }}
            QPushButton:hover {{ color:{RED}; }}
        """)
        xb.clicked.connect(lambda: self.remove_sig.emit(self.path))
        lay.addWidget(xb)
        self.setFixedWidth(self.sizeHint().width() + 4)
