"""
NovaOS - Program entry point.

Run this file to start NovaOS:   python main.py
"""

import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from core.constants import APP_NAME
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setFont(QFont("Segoe UI", 10))

    window = MainWindow()
    window.showFullScreen()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()