"""
NovaOS - Notepad.

A text editor that creates, opens and saves text files in the user's
folders (see core/virtual_fs.py). The File Manager can open a file in
Notepad by calling open_path().
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from apps.base_app import BaseApp
from core.virtual_fs import VirtualFS, VirtualFSError

STYLE = """
    #notepad { background-color: #1c1c2b; }
    #toolButton {
        background-color: #2a2a3d; color: white; border: none;
        border-radius: 8px; padding: 6px 14px; font-size: 13px;
    }
    #toolButton:hover { background-color: #34344c; }
    #fileLabel { color: #b4b4c8; font-size: 12px; background: transparent; }
    #editor {
        background-color: #151521; color: #e6e6f0;
        border: 1px solid #2a2a3d; border-radius: 8px; padding: 8px;
        selection-background-color: #4c3d8f;
    }
    #statusLabel { color: #8a8aa0; font-size: 11px; background: transparent; }
"""


class Notepad(BaseApp):
    """The Notepad application."""

    APP_ID = "notepad"
    TITLE = "Notepad"
    SYMBOL = "📝"
    DEFAULT_SIZE = (640, 460)
    RESIZABLE = True

    DEFAULT_FOLDER = "Documents"   # where new files are saved by default

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("notepad")
        self.setStyleSheet(STYLE)

        self.fs = VirtualFS()       # access to the user's files
        self.current_path = None    # e.g. "Documents/hello.txt" (None = never saved)

        self._build_ui()
        self._add_shortcuts()
        self._update_status()

    # ---------- Building the screen ----------

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)

        # --- Top row: buttons and file name ---
        top = QHBoxLayout()
        top.setSpacing(6)
        for text, action in (
            ("New", self.new_file),
            ("Open", self.open_file),
            ("Save", self.save_file),
            ("Save As", self.save_file_as),
        ):
            button = QPushButton(text)
            button.setObjectName("toolButton")
            button.setCursor(Qt.PointingHandCursor)
            button.setFocusPolicy(Qt.NoFocus)
            button.clicked.connect(lambda checked=False, a=action: a())
            top.addWidget(button)

        top.addStretch()
        self.file_label = QLabel("Untitled")
        self.file_label.setObjectName("fileLabel")
        top.addWidget(self.file_label)
        layout.addLayout(top)

        # --- The text area ---
        self.editor = QPlainTextEdit()
        self.editor.setObjectName("editor")
        self.editor.setFont(QFont("Consolas", 12))
        self.editor.setPlaceholderText("Start typing...")
        self.editor.cursorPositionChanged.connect(self._update_status)
        self.editor.textChanged.connect(self._update_status)
        self.editor.document().modificationChanged.connect(self._update_status)
        layout.addWidget(self.editor, 1)

        # --- Status line ---
        self.status_label = QLabel()
        self.status_label.setObjectName("statusLabel")
        layout.addWidget(self.status_label)

        # Keyboard typing goes straight into the text area
        self.setFocusProxy(self.editor)

    def _add_shortcuts(self):
        """Ctrl+N / Ctrl+O / Ctrl+S / Ctrl+Shift+S, only inside this window."""
        shortcuts = (
            ("Ctrl+N", self.new_file),
            ("Ctrl+O", self.open_file),
            ("Ctrl+S", self.save_file),
            ("Ctrl+Shift+S", self.save_file_as),
        )
        for keys, action in shortcuts:
            shortcut = QShortcut(QKeySequence(keys), self)
            shortcut.setContext(Qt.WidgetWithChildrenShortcut)
            shortcut.activated.connect(lambda a=action: a())

    # ---------- Opening files ----------

    def open_path(self, path):
        """Open a file by its path (used by the File Manager)."""
        self._load(path)

    def _load(self, path):
        """Read a file into the editor. Returns True on success."""
        try:
            text = self.fs.read_text(path)
        except VirtualFSError as error:
            QMessageBox.warning(self, "Open", str(error))
            return False

        self.editor.setPlainText(text)
        self.current_path = path
        self.editor.document().setModified(False)
        self._update_status()
        return True

    def new_file(self):
        if not self._confirm_discard():
            return
        self.editor.clear()
        self.current_path = None
        self.editor.document().setModified(False)
        self._update_status()

    def open_file(self):
        if not self._confirm_discard():
            return
        try:
            files = self.fs.list_text_files(self.DEFAULT_FOLDER)
        except VirtualFSError as error:
            QMessageBox.warning(self, "Open", str(error))
            return

        if not files:
            QMessageBox.information(
                self, "Open", "There are no saved files yet.\nSave a file first."
            )
            return

        name, ok = QInputDialog.getItem(
            self, "Open file", "Choose a file from Documents:", files, 0, False
        )
        if ok:
            self._load(self.fs.join(self.DEFAULT_FOLDER, name))

    # ---------- Saving files ----------

    def save_file(self):
        """Save. Returns True if the file was saved."""
        if self.current_path is None:
            return self.save_file_as()
        return self._write(self.current_path)

    def save_file_as(self):
        """Ask for a name, then save. Returns True if the file was saved."""
        if self.current_path:
            folder = self.fs.parent_of(self.current_path)
            default_name = self.current_path.rsplit("/", 1)[-1]
        else:
            folder = self.DEFAULT_FOLDER
            default_name = "Untitled.txt"

        name, ok = QInputDialog.getText(
            self,
            "Save as",
            f"File name (saved in {folder or 'Home'}):",
            text=default_name,
        )
        if not ok:
            return False

        try:
            name = self.fs.clean_name(name)
            if "." not in name:
                name += ".txt"
            path = self.fs.join(folder, name)
            already_exists = self.fs.exists(path)
        except VirtualFSError as error:
            QMessageBox.warning(self, "Save as", str(error))
            return False

        if already_exists and path != self.current_path:
            answer = QMessageBox.question(
                self,
                "Replace file?",
                f"'{name}' already exists. Do you want to replace it?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return False

        return self._write(path)

    def _write(self, path):
        try:
            self.fs.write_text(path, self.editor.toPlainText())
        except VirtualFSError as error:
            QMessageBox.warning(self, "Save", str(error))
            return False

        self.current_path = path
        self.editor.document().setModified(False)
        self._update_status()
        return True

    # ---------- Unsaved changes ----------

    def _confirm_discard(self):
        """Return True if it is OK to throw away the current text."""
        if not self.editor.document().isModified():
            return True

        name = self.current_path.rsplit("/", 1)[-1] if self.current_path else "Untitled"
        answer = QMessageBox.question(
            self,
            "Unsaved changes",
            f"Do you want to save the changes to '{name}'?",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
            QMessageBox.Save,
        )
        if answer == QMessageBox.Save:
            return self.save_file()
        return answer == QMessageBox.Discard

    def can_close(self):
        """The window asks this before closing (see BaseApp)."""
        return self._confirm_discard()

    # ---------- Status line ----------

    def _update_status(self):
        name = self.current_path or "Untitled"
        modified = self.editor.document().isModified()
        self.file_label.setText(f"{name}{'  ●' if modified else ''}")

        cursor = self.editor.textCursor()
        line = cursor.blockNumber() + 1
        column = cursor.positionInBlock() + 1
        characters = self.editor.document().characterCount() - 1
        self.status_label.setText(
            f"Ln {line}, Col {column}   |   {characters} characters"
        )