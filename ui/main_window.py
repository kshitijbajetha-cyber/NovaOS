"""
NovaOS - The main window.

A fullscreen, frameless window that stacks the desktop (top) and the
taskbar (bottom). The Start menu floats above them when opened.
The WindowManager opens applications in windows on the desktop.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QMainWindow, QVBoxLayout, QWidget

from apps import ALL_APPS
from core.constants import APP_NAME
from core.window_manager import WindowManager
from ui.desktop import Desktop
from ui.start_menu import StartMenu
from ui.taskbar import Taskbar


class MainWindow(QMainWindow):
    """The window that fills the whole screen."""

    def __init__(self):
        super().__init__()

        self.setWindowTitle(APP_NAME)
        self.setWindowFlags(Qt.FramelessWindowHint)  # no Windows title bar

        # A container that holds the desktop above and the taskbar below
        self.container = QWidget()
        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.desktop = Desktop()
        self.taskbar = Taskbar()
        layout.addWidget(self.desktop, 1)   # desktop takes all the free space
        layout.addWidget(self.taskbar)      # taskbar keeps its fixed height

        self.setCentralWidget(self.container)

        # The Start menu is NOT in the layout: it floats above everything
        self.start_menu = StartMenu(self.container)
        self.start_menu.hide()

        # The window manager opens apps in windows
        self.window_manager = WindowManager(self.desktop, self.taskbar)
        for app_class in ALL_APPS:
            self.window_manager.register_app(app_class)

        # Connect signals to actions
        self.desktop.app_requested.connect(self.on_app_requested)
        self.desktop.desktop_clicked.connect(self.start_menu.hide)
        self.taskbar.start_clicked.connect(self.toggle_start_menu)
        self.taskbar.notifications_clicked.connect(self.on_notifications_clicked)
        self.start_menu.app_requested.connect(self.on_app_requested)
        self.start_menu.power_requested.connect(self.on_power_requested)

        # TEMPORARY: press Ctrl+Q to quit while we develop.
        # It will be replaced by a proper Shutdown option in a later phase.
        self.exit_shortcut = QShortcut(QKeySequence("Ctrl+Q"), self)
        self.exit_shortcut.activated.connect(self.close)

    # ---------- Start menu ----------

    def toggle_start_menu(self):
        """Open the Start menu if closed, close it if open."""
        if self.start_menu.isVisible():
            self.start_menu.hide()
        else:
            self.position_start_menu()
            self.start_menu.show_menu()

    def position_start_menu(self):
        """Place the Start menu just above the taskbar, near the left edge."""
        x = 12
        y = (
            self.container.height()
            - self.taskbar.height()
            - self.start_menu.height()
            - 12
        )
        self.start_menu.move(x, y)

    # ---------- Reactions to signals ----------

    def on_app_requested(self, app_id, title):
        """Runs when an app is chosen from the desktop or the Start menu."""
        print(f"Open requested: {app_id}")
        if not self.window_manager.open_app(app_id):
            self.desktop.show_message(f"{title} is coming soon")

    def on_notifications_clicked(self):
        self.start_menu.hide()
        self.desktop.show_message("Notification panel coming soon")

    def on_power_requested(self):
        self.start_menu.hide()
        self.desktop.show_message("Power options coming in a later phase")

    # ---------- Closing NovaOS ----------

    def closeEvent(self, event):
        """Before quitting, give every open app a chance to save its work."""
        for frame in list(self.window_manager.windows):
            if not frame.app.can_close():
                event.ignore()   # an app said "cancel": keep NovaOS open
                return
        event.accept()