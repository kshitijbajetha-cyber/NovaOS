"""
NovaOS - Base class for all applications.

Every NovaOS app (Calculator, Notepad, ...) inherits from BaseApp.
It tells the window system the app's name, symbol and size.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget


class BaseApp(QWidget):
    """Parent class of every application."""

    # Each app overrides these values
    APP_ID = "base"
    TITLE = "Application"
    SYMBOL = "🧩"
    DEFAULT_SIZE = (600, 400)   # (width, height) of the app area
    RESIZABLE = True            # False = no maximize button, fixed size

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)

    def can_close(self):
        """
        Called before the window closes. An app can return False to
        stop the closing (for example, when there are unsaved changes).
        """
        return True