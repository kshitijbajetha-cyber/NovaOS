"""
NovaOS - The list of installed applications.

To add a new app: import it here and add it to ALL_APPS.
"""

from apps.calculator import Calculator
from apps.file_manager import FileManager
from apps.notepad import Notepad

ALL_APPS = [FileManager, Calculator, Notepad]