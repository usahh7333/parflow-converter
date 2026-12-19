"""
ParFlow — Parallel File Converter
54 local tools | 5 parallel lanes | no AI models
"""

import sys

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPalette, QColor

from parflow.theme import BG0, BG1, BG2, BRAND_A, T1
from parflow.ui.main_window import ParFlowWindow


APP_NAME = "ParFlow"


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setLayoutDirection(Qt.LeftToRight)

    pal = QPalette()
    for role, c in [
        (QPalette.Window, BG0),
        (QPalette.WindowText, T1),
        (QPalette.Base, BG1),
        (QPalette.AlternateBase, BG2),
        (QPalette.Text, T1),
        (QPalette.Button, BG2),
        (QPalette.ButtonText, T1),
        (QPalette.Highlight, BRAND_A),
        (QPalette.HighlightedText, "#FFFFFF"),
    ]:
        pal.setColor(role, QColor(c))
    app.setPalette(pal)

    win = ParFlowWindow()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
