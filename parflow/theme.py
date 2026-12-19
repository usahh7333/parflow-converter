"""
ParFlow Theme — Colors, QSS, Palette
كل ألوان التطبيق في مكان واحد
"""

BG0   = "#07080C"
BG1   = "#0D1119"
BG2   = "#121A28"
BG3   = "#192035"
BORD  = "#1E2A40"
BORD2 = "#2A3A58"

BRAND_A = "#4F6EF7"
BRAND_B = "#00C8FF"
PURPLE  = "#7B5EF8"
GREEN   = "#1ED98A"
AMBER   = "#F5A623"
RED     = "#F5524F"

T1 = "#E8EDF7"
T2 = "#8494B0"
T3 = "#3E4E6A"

LANE_COLORS = [BRAND_A, "#5A9BFF", BRAND_B, GREEN, PURPLE]

QSS = f"""
* {{ font-family:'Segoe UI',system-ui; }}
QMainWindow,QWidget {{ background:{BG0}; color:{T1}; }}
QScrollBar:vertical {{ background:{BG1}; width:5px; border-radius:2px; }}
QScrollBar::handle:vertical {{ background:{BORD2}; border-radius:2px; min-height:20px; }}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{ height:0; }}
QScrollBar:horizontal {{ background:{BG1}; height:5px; border-radius:2px; }}
QScrollBar::handle:horizontal {{ background:{BORD2}; border-radius:2px; }}
QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal {{ width:0; }}
QPushButton {{ background:{BG2}; border:1px solid {BORD}; border-radius:8px;
    color:{T1}; padding:7px 14px; font-size:13px; font-weight:500; }}
QPushButton:hover {{ background:{BG3}; border-color:{BORD2}; }}
QPushButton:disabled {{ color:{T3}; border-color:{BORD}; }}
QLineEdit {{ background:{BG2}; border:1px solid {BORD}; border-radius:8px;
    color:{T1}; padding:9px 13px; font-size:13px; }}
QLineEdit:focus {{ border-color:{BRAND_A}; }}
QComboBox {{ background:{BG2}; border:1px solid {BORD}; border-radius:8px;
    color:{T1}; padding:7px 11px; font-size:13px; }}
QComboBox::drop-down {{ border:none; width:18px; }}
QComboBox QAbstractItemView {{ background:{BG2}; border:1px solid {BORD2};
    color:{T1}; selection-background-color:{BG3}; }}
QProgressBar {{ background:{BORD}; border:none; border-radius:3px; height:5px; }}
QProgressBar::chunk {{ border-radius:3px; }}
"""


def make_icon_button(text, tooltip="", font_size=15):
    from PyQt5.QtWidgets import QPushButton
    from PyQt5.QtGui import QFont
    b = QPushButton(text)
    b.setFixedSize(34, 34)
    b.setFont(QFont("Segoe UI", font_size))
    if tooltip:
        b.setToolTip(tooltip)
    return b


def make_badge(text, color):
    from PyQt5.QtWidgets import QLabel
    from PyQt5.QtGui import QFont
    lbl = QLabel(text)
    lbl.setFont(QFont("Segoe UI", 11))
    lbl.setStyleSheet(f"""
        color:{color}; background:rgba(0,0,0,0.3);
        border:1px solid {color}55; border-radius:11px; padding:3px 10px; margin-left:6px;
    """)
    return lbl


def make_convert_button():
    from PyQt5.QtWidgets import QPushButton
    from PyQt5.QtGui import QFont
    b = QPushButton("⚡ Convert Now")
    b.setFixedHeight(40)
    b.setMinimumWidth(130)
    b.setFont(QFont("Segoe UI", 12, QFont.Bold))
    b.setStyleSheet(f"""
        QPushButton{{ background:{GREEN}; border:none; color:#061A10;
            border-radius:8px; font-weight:800; padding:0 14px; }}
        QPushButton:hover{{ background:#28FFAA; }}
        QPushButton:disabled{{ background:{BORD}; color:{T3}; }}
    """)
    b.setEnabled(False)
    return b


def make_send_button():
    from PyQt5.QtWidgets import QPushButton
    from PyQt5.QtGui import QFont
    b = QPushButton("Send ↗")
    b.setFixedHeight(40)
    b.setMinimumWidth(90)
    b.setFont(QFont("Segoe UI", 12, QFont.Bold))
    b.setStyleSheet(f"""
        QPushButton{{ background:qlineargradient(x1:0,y1:0,x2:1,y2:0,
            stop:0 {BRAND_A},stop:1 {BRAND_B});
            border:none; color:#fff; border-radius:8px; font-weight:700; }}
        QPushButton:hover{{ opacity:.88; }}
        QPushButton:disabled{{ background:{BORD}; color:{T3}; }}
    """)
    return b
