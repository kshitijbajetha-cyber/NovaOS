"""
NovaOS - Shared constants.

Keeping names and folder paths in one place means we change them
here only, instead of hunting through many files later.
"""

from pathlib import Path

APP_NAME = "NovaOS"
APP_VERSION = "0.1"

# BASE_DIR is the main NovaOS folder (the one that contains main.py)
BASE_DIR = Path(__file__).resolve().parent.parent

ASSETS_DIR = BASE_DIR / "assets"
WALLPAPER_DIR = ASSETS_DIR / "wallpapers"
DATA_DIR = BASE_DIR / "data"