"""
NovaOS - Virtual file system.

NovaOS never touches your real Windows files. Everything it saves lives
inside the project's data folder:

    NovaOS/data/users/<username>/

Paths used by the apps are RELATIVE to that folder and use "/" as the
separator, for example "Documents/notes/todo.txt". An empty text ("")
means the home folder itself. This class is the only place that reads
and writes files, and it refuses to go outside the user's folder.
"""

import shutil
from dataclasses import dataclass
from datetime import datetime

from core.constants import DATA_DIR


class VirtualFSError(Exception):
    """Raised when a file operation fails (the message is safe to show)."""


@dataclass
class FileEntry:
    """One file or folder shown in the File Manager."""

    name: str
    is_dir: bool
    size: int
    modified: datetime


class VirtualFS:
    """Safe access to the current user's files."""

    DEFAULT_FOLDERS = ("Documents", "Downloads", "Pictures")
    FORBIDDEN_CHARACTERS = '\\/:*?"<>|'

    def __init__(self, username="admin"):
        self.root = DATA_DIR / "users" / username
        try:
            for folder in self.DEFAULT_FOLDERS:
                (self.root / folder).mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise VirtualFSError(f"Could not prepare your files: {error}")

        self._root = self.root.resolve()
        # These folders can never be deleted or renamed
        self._protected = {self._root} | {self._root / f for f in self.DEFAULT_FOLDERS}

    # ---------- Path helpers ----------

    @staticmethod
    def join(parent, name):
        """join('Documents', 'a.txt') -> 'Documents/a.txt'"""
        return f"{parent}/{name}" if parent else name

    @staticmethod
    def parent_of(relative):
        """parent_of('Documents/a.txt') -> 'Documents'"""
        return relative.rsplit("/", 1)[0] if "/" in relative else ""

    def resolve(self, relative=""):
        """Full path on disk, guaranteed to stay inside the user's folder."""
        path = (self._root / relative).resolve()
        if path != self._root and self._root not in path.parents:
            raise VirtualFSError("That location is outside your NovaOS files.")
        return path

    def clean_name(self, name):
        """Check that a file or folder name is allowed."""
        name = name.strip()
        if not name or name in (".", ".."):
            raise VirtualFSError("The name cannot be empty.")
        if any(char in name for char in self.FORBIDDEN_CHARACTERS):
            raise VirtualFSError(
                'A name cannot contain any of these: \\ / : * ? " < > |'
            )
        if len(name) > 100:
            raise VirtualFSError("That name is too long.")
        return name

    def _check_not_protected(self, path, verb):
        if path in self._protected:
            raise VirtualFSError(f"This is a system folder and cannot be {verb}.")

    # ---------- Reading ----------

    def list_dir(self, relative=""):
        """All items in a folder: folders first, then files, A to Z."""
        folder = self.resolve(relative)
        entries = []
        try:
            for item in folder.iterdir():
                info = item.stat()
                is_dir = item.is_dir()
                entries.append(
                    FileEntry(
                        name=item.name,
                        is_dir=is_dir,
                        size=0 if is_dir else info.st_size,
                        modified=datetime.fromtimestamp(info.st_mtime),
                    )
                )
        except OSError as error:
            raise VirtualFSError(f"Could not read the folder: {error}")

        entries.sort(key=lambda entry: (not entry.is_dir, entry.name.lower()))
        return entries

    def list_text_files(self, folder="Documents"):
        """Names of the .txt files directly inside a folder."""
        try:
            return sorted(
                p.name for p in self.resolve(folder).glob("*.txt") if p.is_file()
            )
        except OSError as error:
            raise VirtualFSError(f"Could not read the folder: {error}")

    def exists(self, relative):
        return self.resolve(relative).exists()

    def read_text(self, relative):
        name = relative.rsplit("/", 1)[-1]
        try:
            return self.resolve(relative).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            raise VirtualFSError(f"'{name}' is not a plain text file.")
        except OSError as error:
            raise VirtualFSError(f"Could not open '{name}': {error}")

    # ---------- Writing ----------

    def write_text(self, relative, content):
        name = relative.rsplit("/", 1)[-1]
        try:
            self.resolve(relative).write_text(content, encoding="utf-8")
        except OSError as error:
            raise VirtualFSError(f"Could not save '{name}': {error}")

    def make_folder(self, parent, name):
        """Create a folder inside 'parent'. Returns its new path."""
        name = self.clean_name(name)
        relative = self.join(parent, name)
        path = self.resolve(relative)
        if path.exists():
            raise VirtualFSError(f"'{name}' already exists here.")
        try:
            path.mkdir()
        except OSError as error:
            raise VirtualFSError(f"Could not create the folder: {error}")
        return relative

    def make_file(self, parent, name):
        """Create an empty file inside 'parent'. Returns its new path."""
        name = self.clean_name(name)
        relative = self.join(parent, name)
        path = self.resolve(relative)
        if path.exists():
            raise VirtualFSError(f"'{name}' already exists here.")
        try:
            path.write_text("", encoding="utf-8")
        except OSError as error:
            raise VirtualFSError(f"Could not create the file: {error}")
        return relative

    def rename(self, relative, new_name):
        """Rename a file or folder. Returns its new path."""
        new_name = self.clean_name(new_name)
        source = self.resolve(relative)
        self._check_not_protected(source, "renamed")

        new_relative = self.join(self.parent_of(relative), new_name)
        target = self.resolve(new_relative)
        if target.exists() and target != source:
            raise VirtualFSError(f"'{new_name}' already exists here.")
        try:
            source.rename(target)
        except OSError as error:
            raise VirtualFSError(f"Could not rename: {error}")
        return new_relative

    def delete(self, relative):
        """Delete a file, or a folder with everything inside it."""
        path = self.resolve(relative)
        self._check_not_protected(path, "deleted")
        try:
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
        except OSError as error:
            raise VirtualFSError(f"Could not delete: {error}")

    def copy(self, relative, destination_folder):
        """Copy a file or folder into another folder. Returns the new name."""
        source = self.resolve(relative)
        folder = self.resolve(destination_folder)

        if not source.exists():
            raise VirtualFSError("The copied item no longer exists.")
        if not folder.is_dir():
            raise VirtualFSError("The destination folder does not exist.")
        if source.is_dir() and (folder == source or source in folder.parents):
            raise VirtualFSError("A folder cannot be copied into itself.")

        if source.is_dir():
            stem, suffix = source.name, ""
        else:
            stem, suffix = source.stem, source.suffix

        # If the name is taken, use "name - Copy", "name - Copy (2)", ...
        target = folder / source.name
        number = 1
        while target.exists():
            label = " - Copy" if number == 1 else f" - Copy ({number})"
            target = folder / f"{stem}{label}{suffix}"
            number += 1

        try:
            if source.is_dir():
                shutil.copytree(source, target)
            else:
                shutil.copy2(source, target)
        except OSError as error:
            raise VirtualFSError(f"Could not copy: {error}")
        return target.name