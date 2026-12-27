"""
NovaOS - The window frame.

Wraps any application in a window with a title bar and the
minimize / maximize / close buttons. The title bar can be dragged.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout


class TitleBar(QFrame):
    """The top strip of a window. Dragging it moves the window."""

    HEIGHT = 40

    def __init__(self, frame):
        super().__init__(frame)
        self.frame = frame
        self._drag_offset = None

        self.setObjectName("titleBar")
        self.setFixedHeight(self.HEIGHT)
        self.setAttribute(Qt.WA_StyledBackground, True)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            # Remember where inside the window we grabbed it
            self._drag_offset = event.globalPosition().toPoint() - self.frame.pos()
            self.frame.activated.emit(self.frame)

    def mouseMoveEvent(self, event):
        if self._drag_offset is None or self.frame.is_maximized:
            return
        new_pos = event.globalPosition().toPoint() - self._drag_offset
        self.frame.move_clamped(new_pos)

    def mouseReleaseEvent(self, event):
        self._drag_offset = None

    def mouseDoubleClickEvent(self, event):
        # Double-click the title bar to maximize / restore
        if event.button() == Qt.LeftButton and self.frame.app.RESIZABLE:
            self.frame.toggle_maximize()


class WindowFrame(QFrame):
    """A window that holds one application."""

    # Signals sent to the WindowManager
    activated = Signal(object)   # window was clicked / should come to front
    minimized = Signal(object)
    closed = Signal(object)

    EXTRA_WIDTH = 2     # left + right border
    EXTRA_HEIGHT = 9    # border + bottom space

    def __init__(self, app_widget, parent=None):
        super().__init__(parent)

        self.app = app_widget
        self.is_maximized = False
        self._normal_geometry = None

        self.setObjectName("windowFrame")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet("""
            #windowFrame {
                background-color: #1c1c2b;
                border: 1px solid #34344c;
                border-radius: 8px;
            }
            #titleBar QLabel {
                color: white;
                background: transparent;
                font-size: 13px;
            }
            #titleBar QPushButton {
                background: transparent;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 14px;
            }
            #titleBar QPushButton:hover {
                background-color: #3a3a52;
            }
            #titleBar #closeButton:hover {
                background-color: #e5484d;
            }
        """)

        # --- Title bar ---
        self.title_bar = TitleBar(self)
        bar = QHBoxLayout(self.title_bar)
        bar.setContentsMargins(12, 0, 6, 0)
        bar.setSpacing(6)

        bar.addWidget(QLabel(app_widget.SYMBOL))
        bar.addWidget(QLabel(app_widget.TITLE))
        bar.addStretch()

        self.min_button = self._make_button("—", "minButton", self.minimize)
        self.max_button = self._make_button("☐", "maxButton", self.toggle_maximize)
        self.close_button = self._make_button("✕", "closeButton", self.close_window)
        bar.addWidget(self.min_button)
        bar.addWidget(self.max_button)
        bar.addWidget(self.close_button)

        # Apps that cannot be resized (like the Calculator) get no maximize button
        if not app_widget.RESIZABLE:
            self.max_button.hide()

        # --- Title bar on top, the application below ---
        layout = QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 8)
        layout.setSpacing(0)
        layout.addWidget(self.title_bar)
        layout.addWidget(app_widget, 1)

        # --- Window size ---
        width, height = app_widget.DEFAULT_SIZE
        total_width = width + self.EXTRA_WIDTH
        total_height = TitleBar.HEIGHT + height + self.EXTRA_HEIGHT
        if app_widget.RESIZABLE:
            self.resize(total_width, total_height)
        else:
            self.setFixedSize(total_width, total_height)

        self.set_active(True)

    # ---------- Helpers ----------

    def _make_button(self, text, name, callback):
        button = QPushButton(text)
        button.setObjectName(name)
        button.setFixedSize(40, 30)
        button.setCursor(Qt.PointingHandCursor)
        button.setFocusPolicy(Qt.NoFocus)
        button.clicked.connect(callback)
        return button

    def set_active(self, active):
        """The window in front gets a lighter title bar."""
        color = "#2a2a3d" if active else "#1c1c2b"
        self.title_bar.setStyleSheet(
            f"#titleBar {{ background-color: {color}; "
            f"border-top-left-radius: 7px; border-top-right-radius: 7px; }}"
        )

    def move_clamped(self, position):
        """Move the window, but never let it leave the screen completely."""
        parent = self.parentWidget()
        x = max(-self.width() + 80, min(position.x(), parent.width() - 80))
        y = max(0, min(position.y(), parent.height() - TitleBar.HEIGHT))
        self.move(x, y)

    # ---------- Window actions ----------

    def minimize(self):
        self.hide()
        self.minimized.emit(self)

    def toggle_maximize(self):
        parent = self.parentWidget()
        if self.is_maximized:
            self.setGeometry(self._normal_geometry)
            self.is_maximized = False
            self.max_button.setText("☐")
        else:
            self._normal_geometry = self.geometry()
            self.setGeometry(parent.rect())
            self.is_maximized = True
            self.max_button.setText("❐")
        self.activated.emit(self)

    def close_window(self):
        if not self.app.can_close():
            return
        self.closed.emit(self)
        self.hide()
        self.deleteLater()

    def mousePressEvent(self, event):
        self.activated.emit(self)