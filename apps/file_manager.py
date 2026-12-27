"""
NovaOS - File Manager.

Browse, create, rename, copy and delete files and folders inside the
user's private NovaOS storage (see core/virtual_fs.py).
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
)

from apps.base_app import BaseApp
from core.virtual_fs import VirtualFS, VirtualFSError

STYLE = """
    #fileManager { background-color: #1c1c2b; }
    #fmButton, #fmDelete {
        background-color: #2a2a3d; color: white; border: none;
        border-radius: 8px; padding: 6px 12px; font-size: 13px;
    }
    #fmButton:hover { background-color: #34344c; }
    #fmButton:disabled { background-color: #22222f; color: #55556a; }
    #fmDelete { background-color: #3d2330; color: #f38ba8; }
    #fmDelete:hover { background-color: #542f40; }
    #pathBox {
        background-color: #2a2a3d; color: white; border: 1px solid #34344c;
        border-radius: 8px; padding: 6px 10px; font-size: 13px;
    }
    #sidebar {
        background-color: #151521; color: white; border: none;
        border-radius: 8px; padding: 6px; font-size: 13px; outline: none;
    }
    #sidebar::item { padding: 8px 10px; border-radius: 6px; }
    #sidebar::item:hover { background-color: #2a2a3d; }
    #sidebar::item:selected { background-color: #4c3d8f; color: white; }
    #fileTree {
        background-color: #151521; color: #e6e6f0;
        border: 1px solid #2a2a3d; border-radius: 8px;
        font-size: 13px; outline: none;
    }
    #fileTree::item { padding: 6px 4px; }
    #fileTree::item:hover { background-color: #22222f; }
    #fileTree::item:selected { background-color: #4c3d8f; color: white; }
    #fileTree QHeaderView::section {
        background-color: #1c1c2b; color: #8a8aa0; border: none; padding: 6px;
    }
    #statusLabel { color: #8a8aa0; font-size: 11px; background: transparent; }
"""


class FileManager(BaseApp):
    """The File Manager application."""

    APP_ID = "files"
    TITLE = "File Manager"
    SYMBOL = "📁"
    DEFAULT_SIZE = (780, 500)
    RESIZABLE = True

    # (text in the sidebar, folder it opens)
    PLACES = [
        ("🏠  Home", ""),
        ("📄  Documents", "Documents"),
        ("⬇️  Downloads", "Downloads"),
        ("🖼️  Pictures", "Pictures"),
    ]

    # File types that open in Notepad
    TEXT_EXTENSIONS = (".txt", ".md", ".py", ".csv", ".log", ".json")

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("fileManager")
        self.setStyleSheet(STYLE)

        self.fs = VirtualFS()
        self.current = ""        # folder being shown ("" = Home)
        self.history = []        # folders visited before (for the Back button)
        self.clipboard = None    # path of the item that was copied
        self.item_count = 0

        self._build_ui()
        self._add_shortcuts()
        self.navigate("", record=False)

    # ---------- Building the screen ----------

    def _button(self, text, action, name="fmButton"):
        button = QPushButton(text)
        button.setObjectName(name)
        button.setCursor(Qt.PointingHandCursor)
        button.setFocusPolicy(Qt.NoFocus)
        button.clicked.connect(lambda checked=False, a=action: a())
        return button

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)

        # --- Row 1: navigation ---
        nav = QHBoxLayout()
        nav.setSpacing(6)
        self.back_button = self._button("◀", self.go_back)
        self.up_button = self._button("▲", self.go_up)
        self.path_box = QLineEdit()
        self.path_box.setObjectName("pathBox")
        self.path_box.setReadOnly(True)
        self.path_box.setFocusPolicy(Qt.NoFocus)
        nav.addWidget(self.back_button)
        nav.addWidget(self.up_button)
        nav.addWidget(self.path_box, 1)
        nav.addWidget(self._button("⟳", self.refresh))
        layout.addLayout(nav)

        # --- Row 2: file operations ---
        tools = QHBoxLayout()
        tools.setSpacing(6)
        tools.addWidget(self._button("New Folder", self.new_folder))
        tools.addWidget(self._button("New File", self.new_file))
        tools.addWidget(self._button("Rename", self.rename_selected))
        tools.addWidget(self._button("Copy", self.copy_selected))
        tools.addWidget(self._button("Paste", self.paste))
        tools.addStretch()
        tools.addWidget(self._button("Delete", self.delete_selected, "fmDelete"))
        layout.addLayout(tools)

        # --- Body: sidebar + file list ---
        body = QHBoxLayout()
        body.setSpacing(8)

        self.sidebar = QListWidget()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(150)
        self.sidebar.setFocusPolicy(Qt.NoFocus)
        for text, path in self.PLACES:
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, path)
            self.sidebar.addItem(item)
        self.sidebar.itemClicked.connect(
            lambda item: self.navigate(item.data(Qt.UserRole) or "")
        )
        body.addWidget(self.sidebar)

        self.tree = QTreeWidget()
        self.tree.setObjectName("fileTree")
        self.tree.setHeaderLabels(["Name", "Date modified", "Size"])
        self.tree.setRootIsDecorated(False)
        self.tree.setUniformRowHeights(True)
        self.tree.setColumnWidth(0, 300)
        self.tree.setColumnWidth(1, 150)
        self.tree.itemDoubleClicked.connect(self._on_double_click)
        body.addWidget(self.tree, 1)
        layout.addLayout(body, 1)

        # --- Status line ---
        self.status_label = QLabel()
        self.status_label.setObjectName("statusLabel")
        layout.addWidget(self.status_label)

        # Keyboard keys go to the file list
        self.setFocusProxy(self.tree)

    def _add_shortcuts(self):
        shortcuts = (
            ("F2", self.rename_selected),
            ("Delete", self.delete_selected),
            ("Ctrl+C", self.copy_selected),
            ("Ctrl+V", self.paste),
            ("Return", self.open_selected),
            ("Backspace", self.go_up),
        )
        for keys, action in shortcuts:
            shortcut = QShortcut(QKeySequence(keys), self)
            shortcut.setContext(Qt.WidgetWithChildrenShortcut)
            shortcut.activated.connect(lambda a=action: a())

    # ---------- Navigation ----------

    def navigate(self, path, record=True):
        """Show the contents of a folder."""
        try:
            entries = self.fs.list_dir(path)
        except VirtualFSError as error:
            QMessageBox.warning(self, "File Manager", str(error))
            return

        if record and path != self.current:
            self.history.append(self.current)
        self.current = path
        self.item_count = len(entries)
        self._populate(entries)
        self._update_ui()

    def refresh(self):
        self.navigate(self.current, record=False)

    def go_back(self):
        if self.history:
            self.navigate(self.history.pop(), record=False)

    def go_up(self):
        if self.current:
            self.navigate(self.fs.parent_of(self.current))

    def _populate(self, entries):
        """Fill the file list."""
        self.tree.clear()
        for entry in entries:
            icon = "📁" if entry.is_dir else "📄"
            size = "" if entry.is_dir else self._format_size(entry.size)
            item = QTreeWidgetItem(
                [
                    f"{icon}  {entry.name}",
                    entry.modified.strftime("%d %b %Y  %H:%M"),
                    size,
                ]
            )
            item.setData(0, Qt.UserRole, self.fs.join(self.current, entry.name))
            item.setData(0, Qt.UserRole + 1, entry.is_dir)
            self.tree.addTopLevelItem(item)

    def _update_ui(self):
        self.path_box.setText("NovaOS:/" + self.current)
        self.back_button.setEnabled(bool(self.history))
        self.up_button.setEnabled(self.current != "")

        text = f"{self.item_count} item(s)"
        if self.clipboard:
            text += f"   |   Copied: {self.clipboard.rsplit('/', 1)[-1]}"
        self.status_label.setText(text)

    @staticmethod
    def _format_size(size):
        if size < 1024:
            return f"{size} B"
        if size < 1024 ** 2:
            return f"{size / 1024:.1f} KB"
        return f"{size / 1024 ** 2:.1f} MB"

    # ---------- Opening items ----------

    def _on_double_click(self, item, column):
        self._open_item(item.data(0, Qt.UserRole), item.data(0, Qt.UserRole + 1))

    def open_selected(self):
        path, is_dir = self._selected()
        if path is not None:
            self._open_item(path, is_dir)

    def _open_item(self, path, is_dir):
        if is_dir:
            self.navigate(path)
            return

        name = path.rsplit("/", 1)[-1]
        if name.lower().endswith(self.TEXT_EXTENSIONS):
            manager = getattr(self, "window_manager", None)
            if manager is None or not manager.open_app("notepad", path=path):
                QMessageBox.warning(self, "Open", "Notepad could not be started.")
        else:
            QMessageBox.information(
                self, "Open", f"NovaOS cannot open '{name}' yet.\nOnly text files are supported."
            )

    # ---------- File operations ----------

    def _selected(self):
        """Return (path, is_directory) of the selected row, or (None, None)."""
        items = self.tree.selectedItems()
        if not items:
            return None, None
        return items[0].data(0, Qt.UserRole), items[0].data(0, Qt.UserRole + 1)

    def _need_selection(self):
        """Return the selected path, or show a hint if nothing is selected."""
        path, _ = self._selected()
        if path is None:
            QMessageBox.information(
                self, "File Manager", "Click a file or folder first."
            )
        return path

    def _ask_name(self, title, label, default):
        name, ok = QInputDialog.getText(self, title, label, text=default)
        return name if ok else None

    def _run(self, action):
        """Run a file operation. Shows the error (if any) and refreshes."""
        try:
            action()
        except VirtualFSError as error:
            QMessageBox.warning(self, "File Manager", str(error))
            return False
        self.refresh()
        return True

    def new_folder(self):
        name = self._ask_name("New folder", "Folder name:", "New Folder")
        if name is not None:
            self._run(lambda: self.fs.make_folder(self.current, name))

    def new_file(self):
        name = self._ask_name("New file", "File name:", "New File.txt")
        if name is None:
            return
        if "." not in name:
            name += ".txt"
        self._run(lambda: self.fs.make_file(self.current, name))

    def rename_selected(self):
        path = self._need_selection()
        if path is None:
            return
        old_name = path.rsplit("/", 1)[-1]
        new_name = self._ask_name("Rename", "New name:", old_name)
        if new_name is not None and new_name != old_name:
            self._run(lambda: self.fs.rename(path, new_name))

    def delete_selected(self):
        path, is_dir = self._selected()
        if path is None:
            self._need_selection()
            return

        name = path.rsplit("/", 1)[-1]
        extra = " and everything inside it" if is_dir else ""
        answer = QMessageBox.question(
            self,
            "Delete",
            f"Delete '{name}'{extra}?\nThis cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self._run(lambda: self.fs.delete(path))

    def copy_selected(self):
        path = self._need_selection()
        if path is not None:
            self.clipboard = path
            self._update_ui()

    def paste(self):
        if self.clipboard is None:
            QMessageBox.information(
                self, "Paste", "Nothing has been copied yet.\nSelect an item and click Copy."
            )
            return
        self._run(lambda: self.fs.copy(self.clipboard, self.current))