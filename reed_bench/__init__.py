"""REED QR Bench: measured operations, repeatable experiments, inspectable evidence."""

import os
import sys
from pathlib import Path

_wheel_data = Path(__file__).resolve().with_name("_data")
INSTALLED = (_wheel_data / "VERSION").is_file()
ROOT = _wheel_data if INSTALLED else _wheel_data.parents[1]
__version__ = (ROOT / "VERSION").read_text("utf-8").strip()


def state_directory(root=ROOT):
    if not INSTALLED or root != ROOT:
        return root / ".cache/bench-v2"
    if sys.platform == "win32":
        base = Path(os.getenv("LOCALAPPDATA") or Path.home() / "AppData/Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library/Application Support"
    else:
        base = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share")
    return base / "reed-qr-bench"


def dotenv_path(root=ROOT):
    directory = state_directory(root) if INSTALLED and root == ROOT else root
    return directory / ".env"
