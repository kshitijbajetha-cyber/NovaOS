"""
NovaOS - A single desktop icon (symbol + name).

This is a reusable component: the Desktop creates one DesktopIcon
for every application shortcut.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class DesktopIcon(QWidget):
    """A clickable icon that can be hovered, selected and double-clicked."""

    # Signals: messages this widget can send out to others
    clicked = Signal(object)       # sends the icon itself (used for selection)
    activated = Signal(str, str)   # sends (app_id, title) on double-click

    WIDTH = 96
    HEIGHT = 104

    def __init__(self, app_id, title, symbol, parent=None):
        super().__init__(parent)

        self.app_id = app_id
        self.title = title
        self._selected = False
        self._hovered = False

        self.setObjectName("desktopIcon")
        self.setFixedSize(self.WIDTH, self.HEIGHT)
        self.setAttribute(Qt.WA_StyledBackground, True)  # allows a background colour
        self.setCursor(Qt.PointingHandCursor)

        # Big symbol (emoji for now; we can swap in real icon files later)
        self.symbol_label = QLabel(symbol)
        self.symbol_label.setAlignment(Qt.AlignCenter)
        self.symbol_label.setStyleSheet("font-size: 40px; background: transparent;")
        self.symbol_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)

        # Name under the symbol
        self.text_label = QLabel(title)
        self.text_label.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        self.text_label.setWordWrap(True)
        self.text_label.setStyleSheet(
            "color: white; font-size: 12px; background: transparent;"
        )
        self.text_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 8, 6, 6)
        layout.setSpacing(4)
        layout.addWidget(self.symbol_label)
        layout.addWidget(self.text_label)

        self._update_style()

    # ---------- Public methods ----------

    def set_selected(self, selected):
        """Highlight (or un-highlight) this icon."""
        self._selected = selected
        self._update_style()

    # ---------- Internal helpers ----------

    def _update_style(self):
        """Choose the look depending on whether the icon is selected or hovered."""
        if self._selected:
            background = "rgba(255, 255, 255, 60)"
            border = "1px solid rgba(255, 255, 255, 90)"
        elif self._hovered:
            background = "rgba(255, 255, 255, 30)"
            border = "1px solid transparent"
        else:
            background = "transparent"
            border = "1px solid transparent"

        self.setStyleSheet(
            f"#desktopIcon {{ background-color: {background}; "
            f"border: {border}; border-radius: 10px; }}"
        )

    # ---------- Qt event handlers (Qt calls these automatically) ----------

    def enterEvent(self, event):
        self._hovered = True
        self._update_style()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self._update_style()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.activated.emit(self.app_id, self.title)