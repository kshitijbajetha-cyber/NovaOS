"""
NovaOS - The window manager.

Opens applications in windows, remembers which windows exist, decides
which one is in front, and keeps the taskbar buttons up to date.
"""

from PySide6.QtCore import QObject, Qt
from PySide6.QtWidgets import QPushButton

from ui.window_frame import WindowFrame

# Look of the taskbar buttons
_BUTTON_NORMAL = """
    QPushButton {
        background-color: transparent; color: white; border: none;
        border-bottom: 3px solid transparent; border-radius: 8px;
        padding: 0 12px; font-size: 13px;
    }
    QPushButton:hover { background-color: #2a2a3d; }
"""
_BUTTON_ACTIVE = """
    QPushButton {
        background-color: #2a2a3d; color: white; border: none;
        border-bottom: 3px solid #89b4fa; border-radius: 8px;
        padding: 0 12px; font-size: 13px;
    }
"""
_BUTTON_MINIMIZED = """
    QPushButton {
        background-color: transparent; color: #8a8aa0; border: none;
        border-bottom: 3px solid transparent; border-radius: 8px;
        padding: 0 12px; font-size: 13px;
    }
    QPushButton:hover { background-color: #2a2a3d; }
"""


class WindowManager(QObject):
    """Creates and tracks all application windows."""

    def __init__(self, desktop, taskbar):
        super().__init__()
        self.desktop = desktop      # windows are placed on the desktop
        self.taskbar = taskbar      # buttons are placed on the taskbar

        self.registry = {}          # app_id -> application class
        self.windows = []           # all open windows
        self.buttons = {}           # window -> its taskbar button
        self.active_window = None
        self._open_count = 0        # used to stagger new windows

    # ---------- Registering and opening apps ----------

    def register_app(self, app_class):
        """Tell the manager that an application exists."""
        self.registry[app_class.APP_ID] = app_class

    def open_app(self, app_id, path=None):
        """
        Open an app in a new window. Returns False if the app is unknown.
        If 'path' is given, the app opens that file (e.g. Notepad).
        """
        app_class = self.registry.get(app_id)
        if app_class is None:
            return False

        app = app_class()
        app.window_manager = self   # lets an app open other apps

        if path is not None and hasattr(app, "open_path"):
            app.open_path(path)

        frame = WindowFrame(app, self.desktop)

        # Stagger new windows so they do not hide each other exactly
        step = self._open_count % 8
        frame.move(140 + step * 32, 50 + step * 32)
        self._open_count += 1

        frame.activated.connect(self.focus)
        frame.minimized.connect(self._on_minimized)
        frame.closed.connect(self._on_closed)

        # Taskbar button for this window
        button = QPushButton(f"{app.SYMBOL}  {app.TITLE}")
        button.setFixedHeight(40)
        button.setMinimumWidth(120)
        button.setMaximumWidth(180)
        button.setCursor(Qt.PointingHandCursor)
        button.clicked.connect(
            lambda checked=False, f=frame: self._on_taskbar_button(f)
        )
        layout = self.taskbar.tasks_layout
        layout.insertWidget(layout.count() - 1, button)  # before the stretch

        self.windows.append(frame)
        self.buttons[frame] = button

        frame.show()
        self.focus(frame)
        return True

    # ---------- Focus handling ----------

    def focus(self, frame):
        """Bring a window to the front and mark it as the active one."""
        if frame.isHidden():
            frame.show()
        frame.raise_()
        self.active_window = frame
        for window in self.windows:
            window.set_active(window is frame)
        frame.app.setFocus()
        self._refresh_buttons()

    def _refresh_buttons(self):
        """Update the look of every taskbar button."""
        for frame, button in self.buttons.items():
            if frame.isHidden():
                button.setStyleSheet(_BUTTON_MINIMIZED)
            elif frame is self.active_window:
                button.setStyleSheet(_BUTTON_ACTIVE)
            else:
                button.setStyleSheet(_BUTTON_NORMAL)

    # ---------- Reactions to signals ----------

    def _on_taskbar_button(self, frame):
        """Taskbar button: restore, minimize or bring to front."""
        if frame.isHidden():
            self.focus(frame)
        elif frame is self.active_window:
            frame.minimize()
        else:
            self.focus(frame)

    def _on_minimized(self, frame):
        if self.active_window is frame:
            self.active_window = None
        self._refresh_buttons()

    def _on_closed(self, frame):
        if frame in self.windows:
            self.windows.remove(frame)

        button = self.buttons.pop(frame, None)
        if button is not None:
            self.taskbar.tasks_layout.removeWidget(button)
            button.hide()
            button.deleteLater()

        if self.active_window is frame:
            self.active_window = None

        # Give focus to another window that is still visible
        for other in reversed(self.windows):
            if not other.isHidden():
                self.focus(other)
                break
        else:
            self._refresh_buttons()