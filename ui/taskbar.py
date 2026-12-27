"""
NovaOS - The taskbar.

A bar at the bottom of the screen with the Start button, a space for
running applications (used in a later phase), the clock/date and a
notification button.
"""

from PySide6.QtCore import QDateTime, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class Taskbar(QFrame):
    """The bottom bar of NovaOS."""

    # Signals: messages sent to the main window
    start_clicked = Signal()
    notifications_clicked = Signal()

    HEIGHT = 56

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("taskbar")
        self.setFixedHeight(self.HEIGHT)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet("""
            #taskbar {
                background-color: #161622;
                border-top: 1px solid #2a2a3d;
            }
            #taskbar QLabel {
                color: white;
                background: transparent;
            }
            #timeLabel {
                font-size: 14px;
                font-weight: bold;
            }
            #dateLabel {
                font-size: 11px;
                color: #b4b4c8;
            }
            #startButton, #bellButton {
                background: transparent;
                border: none;
                border-radius: 8px;
                color: #89b4fa;
                font-size: 22px;
            }
            #startButton:hover, #bellButton:hover {
                background-color: #2a2a3d;
            }
            #startButton:pressed, #bellButton:pressed {
                background-color: #34344c;
            }
        """)

        # --- Start button (left) ---
        self.start_button = QPushButton("⊞")
        self.start_button.setObjectName("startButton")
        self.start_button.setFixedSize(46, 40)
        self.start_button.setCursor(Qt.PointingHandCursor)
        self.start_button.clicked.connect(self.start_clicked)

        # --- Middle area: running apps will be added here in a later phase ---
        self.tasks_container = QWidget()
        self.tasks_layout = QHBoxLayout(self.tasks_container)
        self.tasks_layout.setContentsMargins(0, 0, 0, 0)
        self.tasks_layout.setSpacing(6)
        self.tasks_layout.addStretch()

        # --- Clock and date (right) ---
        self.time_label = QLabel()
        self.time_label.setObjectName("timeLabel")
        self.time_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        self.date_label = QLabel()
        self.date_label.setObjectName("dateLabel")
        self.date_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        clock_layout = QVBoxLayout()
        clock_layout.setContentsMargins(0, 0, 0, 0)
        clock_layout.setSpacing(0)
        clock_layout.addWidget(self.time_label)
        clock_layout.addWidget(self.date_label)

        # --- Notification button (far right) ---
        self.bell_button = QPushButton("🔔")
        self.bell_button.setObjectName("bellButton")
        self.bell_button.setFixedSize(40, 40)
        self.bell_button.setCursor(Qt.PointingHandCursor)
        self.bell_button.clicked.connect(self.notifications_clicked)

        # --- Put everything in one horizontal row ---
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(10)
        layout.addWidget(self.start_button)
        layout.addWidget(self.tasks_container, 1)  # the 1 means "take the free space"
        layout.addLayout(clock_layout)
        layout.addWidget(self.bell_button)

        # Timer that refreshes the clock every second
        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)
        self.update_clock()

    def update_clock(self):
        """Show the current time and date."""
        now = QDateTime.currentDateTime()
        self.time_label.setText(now.toString("hh:mm"))
        self.date_label.setText(now.toString("dd MMM yyyy"))