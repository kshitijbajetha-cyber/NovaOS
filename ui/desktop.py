"""
NovaOS - The desktop surface.

Draws the wallpaper, arranges the desktop icons and can show a small
message pop-up at the bottom of the screen.
"""

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap, QRadialGradient
from PySide6.QtWidgets import QLabel, QWidget

from core.constants import WALLPAPER_DIR
from ui.desktop_icon import DesktopIcon


class Desktop(QWidget):
    """The main desktop: wallpaper + icons."""

    # Sent when the user double-clicks an icon: (app_id, title)
    app_requested = Signal(str, str)

    # Sent when the user clicks anything on the desktop (an icon or empty space)
    desktop_clicked = Signal()

    # (app_id, name shown under the icon, symbol)
    DEFAULT_APPS = [
        ("files", "File Manager", "📁"),
        ("notepad", "Notepad", "📝"),
        ("calculator", "Calculator", "🧮"),
        ("browser", "Browser", "🌐"),
        ("taskmanager", "Task Manager", "📊"),
        ("settings", "Settings", "⚙️"),
    ]

    MARGIN = 20   # space around the screen edge
    SPACING = 12  # space between icons

    def __init__(self, parent=None):
        super().__init__(parent)

        self._wallpaper = self._find_wallpaper()
        self._scaled_wallpaper = None  # cached resized picture

        # Create one DesktopIcon for each application shortcut
        self.icons = []
        for app_id, title, symbol in self.DEFAULT_APPS:
            icon = DesktopIcon(app_id, title, symbol, parent=self)
            icon.clicked.connect(self._on_icon_clicked)
            icon.activated.connect(self.app_requested)
            self.icons.append(icon)

        # Small message pop-up (hidden until needed)
        self.toast = QLabel(self)
        self.toast.setStyleSheet(
            "background-color: rgba(20, 20, 30, 220); color: white; "
            "padding: 12px 24px; border-radius: 12px; font-size: 14px;"
        )
        self.toast.hide()

        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self.toast.hide)

    # ---------- Public methods ----------

    def show_message(self, text):
        """Show a short message at the bottom of the screen for 2.5 seconds."""
        self.toast.setText(text)
        self.toast.adjustSize()
        x = (self.width() - self.toast.width()) // 2
        y = self.height() - self.toast.height() - 60
        self.toast.move(x, y)
        self.toast.show()
        self.toast.raise_()
        self._toast_timer.start(2500)

    def arrange_icons(self):
        """Place icons in columns, top to bottom, starting at the top-left."""
        x = self.MARGIN
        y = self.MARGIN
        step_x = DesktopIcon.WIDTH + self.SPACING
        step_y = DesktopIcon.HEIGHT + self.SPACING

        for icon in self.icons:
            # Not enough room left in this column? Start a new column.
            if y + DesktopIcon.HEIGHT > self.height() - self.MARGIN and y > self.MARGIN:
                y = self.MARGIN
                x += step_x
            icon.move(x, y)
            y += step_y

    # ---------- Wallpaper ----------

    def _find_wallpaper(self):
        """Return the first image found in assets/wallpapers, or None."""
        if not WALLPAPER_DIR.exists():
            return None
        for pattern in ("*.jpg", "*.jpeg", "*.png"):
            for path in sorted(WALLPAPER_DIR.glob(pattern)):
                pixmap = QPixmap(str(path))
                if not pixmap.isNull():
                    return pixmap
        return None

    def _paint_image(self, painter):
        """Draw the picture so it fills the screen (cropping the edges)."""
        if self._scaled_wallpaper is None:
            self._scaled_wallpaper = self._wallpaper.scaled(
                self.size(),
                Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation,
            )
        x = (self.width() - self._scaled_wallpaper.width()) // 2
        y = (self.height() - self._scaled_wallpaper.height()) // 2
        painter.drawPixmap(x, y, self._scaled_wallpaper)

    def _paint_gradient(self, painter):
        """Draw the built-in wallpaper: a gradient with two soft glows."""
        w, h = self.width(), self.height()

        base = QLinearGradient(0, 0, w, h)
        base.setColorAt(0.0, QColor("#0b1020"))
        base.setColorAt(0.5, QColor("#1e1b4b"))
        base.setColorAt(1.0, QColor("#4c1d95"))
        painter.fillRect(self.rect(), base)

        glow_blue = QRadialGradient(w * 0.75, h * 0.25, max(w, h) * 0.5)
        glow_blue.setColorAt(0.0, QColor(99, 102, 241, 120))
        glow_blue.setColorAt(1.0, QColor(99, 102, 241, 0))
        painter.fillRect(self.rect(), glow_blue)

        glow_pink = QRadialGradient(w * 0.2, h * 0.85, max(w, h) * 0.45)
        glow_pink.setColorAt(0.0, QColor(236, 72, 153, 90))
        glow_pink.setColorAt(1.0, QColor(236, 72, 153, 0))
        painter.fillRect(self.rect(), glow_pink)

    # ---------- Event handlers ----------

    def _on_icon_clicked(self, clicked_icon):
        """Select the clicked icon and un-select all the others."""
        for icon in self.icons:
            icon.set_selected(icon is clicked_icon)
        self.desktop_clicked.emit()

    def mousePressEvent(self, event):
        """Clicking empty desktop space clears the selection."""
        for icon in self.icons:
            icon.set_selected(False)
        self.desktop_clicked.emit()

    def resizeEvent(self, event):
        self._scaled_wallpaper = None  # picture must be resized again
        self.arrange_icons()
        super().resizeEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        if self._wallpaper is not None:
            self._paint_image(painter)
        else:
            self._paint_gradient(painter)