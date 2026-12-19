"""
Animated Logo — 5 lanes flowing into a spark
"""

import math

from PyQt5.QtCore import Qt, QTimer, QPointF, QRectF
from PyQt5.QtGui import QPainter, QBrush, QPen, QColor, QRadialGradient, QPolygonF
from PyQt5.QtWidgets import QWidget

from parflow.theme import LANE_COLORS, BRAND_A, BRAND_B


class LogoWidget(QWidget):
    def __init__(self, size=52, parent=None):
        super().__init__(parent)
        self.sz = size
        self.setFixedSize(size, size)
        self._phase = 0.0
        self._dots  = [i / 5 for i in range(5)]
        t = QTimer(self)
        t.timeout.connect(self._tick)
        t.start(30)

    def _tick(self):
        self._phase = (self._phase + 0.025) % 1.0
        speeds = [1.0, 0.85, 1.15, 0.9, 1.05]
        self._dots = [(self._dots[i] + 0.012 * speeds[i]) % 1.0 for i in range(5)]
        self.update()

    def _lane_path(self, ly, cy, steps=30):
        sz = self.sz
        cx = sz * 0.60
        pts = []
        for k in range(steps + 1):
            tt = k / steps
            p0x, p0y = sz * 0.06, ly
            p1x, p1y = sz * 0.30, ly
            p2x, p2y = sz * 0.45, cy
            p3x, p3y = cx, cy
            x = (1-tt)**3*p0x + 3*(1-tt)**2*tt*p1x + 3*(1-tt)*tt**2*p2x + tt**3*p3x
            y = (1-tt)**3*p0y + 3*(1-tt)**2*tt*p1y + 3*(1-tt)*tt**2*p2y + tt**3*p3y
            pts.append(QPointF(x, y))
        return pts

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        sz = self.sz
        cx = sz * 0.60
        cy = sz * 0.50
        lane_ys = [sz * (0.15 + i * 0.175) for i in range(5)]

        for i, (ly, col) in enumerate(zip(lane_ys, LANE_COLORS)):
            pts = self._lane_path(ly, cy)
            pen = QPen(QColor(col), 1.4)
            p.setPen(pen)
            for k in range(0, len(pts) - 1, 2):
                p.drawLine(pts[k], pts[k + 1])
            t_pos = self._dots[i]
            idx = min(int(t_pos * len(pts)), len(pts) - 1)
            dot = pts[idx]
            p.setBrush(QBrush(QColor(col)))
            p.setPen(Qt.NoPen)
            p.drawEllipse(dot, 2.6, 2.6)

        ax = cx + sz * 0.04
        pen = QPen(QColor(BRAND_B), 1.6)
        p.setPen(pen)
        p.drawLine(QPointF(ax, cy), QPointF(sz * 0.90, cy))
        tip = [QPointF(sz * 0.88, cy - 2.5), QPointF(sz * 0.93, cy), QPointF(sz * 0.88, cy + 2.5)]
        p.setBrush(QBrush(QColor(BRAND_B)))
        p.setPen(Qt.NoPen)
        p.drawPolygon(QPolygonF(tip))

        pulse = 0.85 + 0.15 * math.sin(self._phase * 2 * math.pi * 3)
        r0 = sz * 0.10 * pulse
        grad = QRadialGradient(cx, cy, r0 * 1.8)
        grad.setColorAt(0.0, QColor("#FFFFFF"))
        grad.setColorAt(0.3, QColor(BRAND_B))
        grad.setColorAt(0.7, QColor(BRAND_A))
        grad.setColorAt(1.0, QColor(BRAND_A))
        p.setBrush(QBrush(grad))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(cx, cy), r0, r0)

        ray_pen = QPen(QColor(255, 255, 255, 140), 0.7)
        p.setPen(ray_pen)
        for angle in range(0, 360, 45):
            rad = math.radians(angle + self._phase * 90)
            inner = r0 * 0.85
            outer = r0 * 1.6
            p.drawLine(
                QPointF(cx + math.cos(rad) * inner, cy + math.sin(rad) * inner),
                QPointF(cx + math.cos(rad) * outer, cy + math.sin(rad) * outer)
            )
        p.end()
