"""
NovaOS - The Start menu.

A panel that opens above the taskbar. It shows a search box, the list of
applications, the current user and a power button.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from ui.desktop import Desktop


class StartMenu(QFrame):
    """The Start menu panel."""

    app_requested = Signal(str, str)  # (app_id, title)
    power_requested = Signal()

    WIDTH = 360
    HEIGHT = 520

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("startMenu")
        self.setFixedSize(self.WIDTH, self.HEIGHT)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet("""
            #startMenu {
                background-color: #1c1c2b;
                border: 1px solid #34344c;
                border-radius: 16px;
            }
            #startMenu QLabel {
                color: white;
                background: transparent;
            }
            #menuTitle {
                font-size: 20px;
                font-weight: bold;
                color: #89b4fa;
            }
            #userLabel {
                font-size: 14px;
            }
            #searchBox {
                background-color: #2a2a3d;
                color: white;
                border: 1px solid #34344c;
                border-radius: 10px;
                padding: 10px 14px;
                font-size: 13px;
            }
            #searchBox:focus {
                border: 1px solid #89b4fa;
            }
            #appButton {
                background: transparent;
                color: white;
                border: none;
                border-radius: 10px;
                padding: 12px 14px;
                text-align: left;
                font-size: 14px;
            }
            #appButton:hover {
                background-color: #2a2a3d;
            }
            #powerButton {
                background: transparent;
                color: #f38ba8;
                border: none;
                border-radius: 10px;
                font-size: 20px;
            }
            #powerButton:hover {
                background-color: #2a2a3d;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 14)
        layout.setSpacing(10)

        # --- Title ---
        title = QLabel("NovaOS")
        title.setObjectName("menuTitle")
        layout.addWidget(title)

        # --- Search box (it really filters the list below) ---
        self.search_box = QLineEdit()
        self.search_box.setObjectName("searchBox")
        self.search_box.setPlaceholderText("Search apps...")
        self.search_box.textChanged.connect(self._filter_apps)
        layout.addWidget(self.search_box)

        # --- One button for every application ---
        self.app_buttons = []  # list of (button, title)
        for app_id, app_title, symbol in Desktop.DEFAULT_APPS:
            button = QPushButton(f"{symbol}    {app_title}")
            button.setObjectName("appButton")
            button.setCursor(Qt.PointingHandCursor)
            # The a=app_id, t=app_title part remembers THIS button's values
            button.clicked.connect(
                lambda checked=False, a=app_id, t=app_title: self._launch(a, t)
            )
            layout.addWidget(button)
            self.app_buttons.append((button, app_title))

        layout.addStretch()  # pushes the bottom row down

        # --- Bottom row: user name and power button ---
        bottom = QHBoxLayout()
        user_label = QLabel("👤   Admin")
        user_label.setObjectName("userLabel")

        power_button = QPushButton("⏻")
        power_button.setObjectName("powerButton")
        power_button.setFixedSize(40, 40)
        power_button.setCursor(Qt.PointingHandCursor)
        power_button.clicked.connect(self.power_requested)

        bottom.addWidget(user_label)
        bottom.addStretch()
        bottom.addWidget(power_button)
        layout.addLayout(bottom)

    # ---------- Public methods ----------

    def show_menu(self):
        """Open the menu with an empty search box."""
        self.search_box.clear()
        self.show()
        self.raise_()
        self.search_box.setFocus()

    # ---------- Internal helpers ----------

    def _launch(self, app_id, title):
        """An app was chosen: tell the main window, then close the menu."""
        self.app_requested.emit(app_id, title)
        self.hide()

    def _filter_apps(self, text):
        """Show only the apps whose name contains the typed text."""
        text = text.strip().lower()
        for button, title in self.app_buttons:
            button.setVisible(text in title.lower())