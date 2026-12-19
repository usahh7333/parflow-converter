"""
Sidebar — شريط جانبي بالـ Logo + Lane Cards + Output folder
"""

from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from parflow.theme import BG1, BG2, BORD, BRAND_B, T1, T3, BORD2, T2, GREEN, BRAND_A, AMBER
from parflow.ui.logo_widget import LogoWidget
from parflow.ui.lane_card import LaneCard


class Sidebar(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(268)
        self.setStyleSheet(f"QFrame{{ background:{BG1}; border-right:1px solid {BORD}; }}")
        self.lane_cards = {}
        self._build_ui()

    def _build_ui(self):
        sl = QVBoxLayout(self)
        sl.setContentsMargins(14, 18, 14, 14)
        sl.setSpacing(0)

        # Logo + name
        logo_row = QHBoxLayout()
        self.logo = LogoWidget(46)
        logo_row.addWidget(self.logo)
        logo_row.addSpacing(10)
        nc = QVBoxLayout()
        nc.setSpacing(1)
        name_l = QLabel("ParFlow")
        name_l.setFont(QFont("Segoe UI", 18, QFont.Bold))
        name_l.setStyleSheet(f"color:{BRAND_B};")
        tag_l = QLabel("5 parallel lanes · 54 tools")
        tag_l.setFont(QFont("Segoe UI", 9))
        tag_l.setStyleSheet(f"color:{T3};")
        tag_l.setWordWrap(True)
        nc.addWidget(name_l)
        nc.addWidget(tag_l)
        logo_row.addLayout(nc)
        logo_row.addStretch()
        sl.addLayout(logo_row)

        # Status
        self.status_l = QLabel("● Ready")
        self.status_l.setFont(QFont("Segoe UI", 11))
        self.status_l.setStyleSheet(f"color:{GREEN}; margin:8px 0 16px 0;")
        sl.addWidget(self.status_l)

        # Supported conversions
        sl.addWidget(self._sec_label("SUPPORTED TOOLS"))
        conv_frame = QFrame()
        conv_frame.setStyleSheet(f"QFrame{{ background:{BG2}; border:1px solid {BORD}; border-radius:8px; }}")
        cfl = QVBoxLayout(conv_frame)
        cfl.setContentsMargins(10, 8, 10, 8)
        cfl.setSpacing(3)
        items = [
            (GREEN, "PDF", "convert · merge · split"),
            (BRAND_A, "Images", "resize · crop · palette"),
            (AMBER, "Video", "convert · trim · frames"),
            (BRAND_B, "Excel", "CSV · report · clean"),
        ]
        for col, src, dst in items:
            row = QHBoxLayout()
            row.setSpacing(6)
            dot = QLabel("●")
            dot.setFont(QFont("Segoe UI", 9))
            dot.setStyleSheet(f"color:{col}; border:none; background:transparent;")
            src_l = QLabel(src)
            src_l.setFont(QFont("Segoe UI", 11, QFont.Bold))
            src_l.setStyleSheet(f"color:{T1}; border:none; background:transparent;")
            arr = QLabel(dst)
            arr.setFont(QFont("Segoe UI", 10))
            arr.setStyleSheet(f"color:{T2}; border:none; background:transparent;")
            row.addWidget(dot)
            row.addWidget(src_l)
            row.addStretch()
            row.addWidget(arr)
            cfl.addLayout(row)
        sl.addWidget(conv_frame)
        sl.addSpacing(14)

        # Output folder
        sl.addWidget(self._sec_label("OUTPUT FOLDER"))
        self.out_lbl = QLabel("ParFlow_Output")
        self.out_lbl.setFont(QFont("Segoe UI", 10))
        self.out_lbl.setStyleSheet(f"color:{T2};")
        sl.addWidget(self.out_lbl)

        open_out = QPushButton("📂  Open Output")
        open_out.setFixedHeight(30)
        open_out.setFont(QFont("Segoe UI", 11))
        open_out.setStyleSheet(f"""
            QPushButton {{ background:transparent; border:1px solid {BORD};
                color:{T2}; border-radius:7px; text-align:left; padding-left:8px; margin-top:4px; }}
            QPushButton:hover {{ color:{T1}; border-color:{BORD2}; }}
        """)
        self.open_out_btn = open_out
        sl.addWidget(open_out)
        sl.addSpacing(14)

        # Lane cards
        sl.addWidget(self._sec_label("PARALLEL LANES"))
        lanes_sc = QScrollArea()
        lanes_sc.setWidgetResizable(True)
        lanes_sc.setFrameShape(QFrame.NoFrame)
        lanes_sc.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        self.lanes_w = QWidget()
        self.lanes_w.setStyleSheet("background:transparent;")
        self.lanes_lay = QVBoxLayout(self.lanes_w)
        self.lanes_lay.setSpacing(5)
        self.lanes_lay.setContentsMargins(0, 0, 0, 0)

        for i in range(5):
            card = LaneCard(i, 0)
            self.lane_cards[i] = card
            self.lanes_lay.addWidget(card)
        self.lanes_lay.addStretch()

        lanes_sc.setWidget(self.lanes_w)
        sl.addWidget(lanes_sc)

    def _sec_label(self, txt):
        l = QLabel(txt)
        l.setFont(QFont("Segoe UI", 9, QFont.Bold))
        l.setStyleSheet(f"color:{T3}; letter-spacing:2px; margin:10px 0 5px 0;")
        return l

    def set_output_dir(self, path):
        short = ('…' + path[-26:]) if len(path) > 28 else path
        self.out_lbl.setText(short)

    def on_lane_update(self, lane, done, total, pct):
        if lane in self.lane_cards:
            self.lane_cards[lane].update_progress(done, total, pct)

    def reset_lanes(self):
        for i in range(5):
            self.lane_cards[i].reset(0)

    def preview_lanes(self, files, max_lanes=5):
        n = len(files)
        for i in range(5):
            lane_files = files[i::max_lanes]
            cnt = len(lane_files)
            self.lane_cards[i].reset(cnt)
