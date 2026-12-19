"""
Drop Zone — سحب وإفلات الملفات
"""

from pathlib import Path

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor
from PyQt5.QtWidgets import QWidget

from parflow.theme import BRAND_A


class DropZone(QWidget):
    files_dropped = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self._over = False

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self._over = True
            self.update()

    def dragLeaveEvent(self, e):
        self._over = False
        self.update()

    def dropEvent(self, e):
        self._over = False
        self.update()
        ext_col = {'.xlsx', '.xls', '.docx', '.doc', '.pptx', '.ppt',
                   '.pdf', '.jpg', '.jpeg', '.png', '.gif', '.webp',
                   '.bmp', '.mp4', '.avi', '.mov', '.mkv', '.mp3',
                   '.wav', '.csv', '.zip', '.txt'}
        paths = [u.toLocalFile() for u in e.mimeData().urls()
                 if Path(u.toLocalFile()).suffix.lower() in ext_col]
        if paths:
            self.files_dropped.emit(paths)

    def paintEvent(self, e):
        if not self._over:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(BRAND_A), 1.5, Qt.DashLine))
        p.setBrush(QBrush(QColor(BRAND_A + '18')))
        p.drawRoundedRect(self.rect().adjusted(2, 2, -2, -2), 10, 10)
        p.end()
