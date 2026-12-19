"""
Lane Card — عرض حالة كل مسار في الـ Sidebar
"""

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar

from parflow.theme import LANE_COLORS, BG2, BORD, T1, T2, T3, AMBER, GREEN


class LaneCard(QFrame):
    def __init__(self, idx, total_files=0, parent=None):
        super().__init__(parent)
        self.idx = idx
        self.color = LANE_COLORS[idx]
        self.setFixedHeight(70)
        self.setObjectName("laneCard")
        self.setStyleSheet(f"""
            QFrame#laneCard {{
                background:{BG2};
                border:1px solid {BORD};
                border-left:3px solid {self.color};
                border-radius:8px;
            }}
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 6, 10, 6)
        lay.setSpacing(4)

        top = QHBoxLayout()
        self.lane_lbl = QLabel(f"Lane {idx + 1}")
        self.lane_lbl.setFont(QFont("Segoe UI", 11, QFont.Bold))
        self.lane_lbl.setStyleSheet(f"color:{self.color};")
        self.count_lbl = QLabel(f"0 / {total_files} files")
        self.count_lbl.setFont(QFont("Segoe UI", 10))
        self.count_lbl.setStyleSheet(f"color:{T2};")
        self.status_lbl = QLabel("standby")
        self.status_lbl.setFont(QFont("Segoe UI", 10))
        self.status_lbl.setStyleSheet(f"""
            color:{AMBER}; background:rgba(245,166,35,0.12);
            border-radius:6px; padding:1px 8px;
        """)
        top.addWidget(self.lane_lbl)
        top.addWidget(self.count_lbl)
        top.addStretch()
        top.addWidget(self.status_lbl)
        lay.addLayout(top)

        self.bar = QProgressBar()
        self.bar.setValue(0)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(5)
        self.bar.setStyleSheet(f"""
            QProgressBar {{ background:{BORD}; border:none; border-radius:2px; }}
            QProgressBar::chunk {{ background:{self.color}; border-radius:2px; }}
        """)
        lay.addWidget(self.bar)

        self.pct_lbl = QLabel("0%")
        self.pct_lbl.setFont(QFont("Segoe UI", 10))
        self.pct_lbl.setStyleSheet(f"color:{T3};")
        lay.addWidget(self.pct_lbl)

    def update_progress(self, done, total, pct):
        self.bar.setValue(pct)
        self.count_lbl.setText(f"{done} / {total} files")
        self.pct_lbl.setText(f"{pct}%")
        if pct >= 100:
            self.status_lbl.setText("✓ done")
            self.status_lbl.setStyleSheet(f"""
                color:{GREEN}; background:rgba(30,217,138,0.12);
                border-radius:6px; padding:1px 8px;
            """)
        else:
            self.status_lbl.setText("⟳ running")
            self.status_lbl.setStyleSheet(f"""
                color:{self.color}; background:rgba(79,110,247,0.12);
                border-radius:6px; padding:1px 8px;
            """)

    def reset(self, total_files=0):
        self.count_lbl.setText(f"0 / {total_files} files")
        self.bar.setValue(0)
        self.pct_lbl.setText("0%")
        if total_files > 0:
            self.status_lbl.setText("ready")
            self.status_lbl.setStyleSheet(f"""
                color:{self.color}; background:rgba(79,110,247,0.12);
                border-radius:6px; padding:1px 8px;
            """)
        else:
            self.status_lbl.setText("standby")
            self.status_lbl.setStyleSheet(f"""
                color:{AMBER}; background:rgba(245,166,35,0.12);
                border-radius:6px; padding:1px 8px;
            """)
