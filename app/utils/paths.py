"""Where things live: read-only bundle, user data and the FFmpeg binaries.

Running from source, data stays in the project folder (as before). Running as a
PyInstaller build, the install folder may be read-only (``Program Files``), so the
database, logs and temporary files go to the per-user data folder instead.
"""

import os
import platform
import shutil
import sys
from pathlib import Path
from typing import Mapping, Optional

APP_NAME = "PHOENIX Converter"


def is_frozen() -> bool:
    """True when running from a PyInstaller build"""
    return bool(getattr(sys, "frozen", False))


def project_dir() -> Path:
    """Repository root when running from source"""
    return Path(__file__).resolve().parent.parent.parent


def bundle_dir() -> Path:
    """Folder holding the bundled read-only resources"""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return project_dir()


def user_data_dir(
    system: Optional[str] = None,
    env: Optional[Mapping[str, str]] = None,
    home: Optional[Path] = None,
) -> Path:
    """Per-user writable folder for the database, logs and temporary files"""
    system = system or platform.system()
    env = os.environ if env is None else env
    home = home or Path.home()

    if system == "Windows":
        base = Path(env.get("LOCALAPPDATA") or home / "AppData" / "Local")
        return base / APP_NAME
    if system == "Darwin":
        return home / "Library" / "Application Support" / APP_NAME
    base = Path(env.get("XDG_DATA_HOME") or home / ".local" / "share")
    return base / "phoenix-converter"


def data_dir() -> Path:
    """Writable data folder: user data dir when frozen, project folder otherwise"""
    return user_data_dir() if is_frozen() else project_dir()


def binary_candidates(name: str, system: Optional[str] = None) -> list:
    """Places where a bundled ``name`` (ffmpeg/ffprobe) may be, best first"""
    system = system or platform.system()
    filename = f"{name}.exe" if system == "Windows" else name
    return [
        bundle_dir() / "ffmpeg" / filename,                     # inside the PyInstaller bundle
        Path(sys.executable).resolve().parent / "ffmpeg" / filename,  # next to the executable
        project_dir() / "vendor" / "ffmpeg" / filename,         # running from source with vendored binaries
    ]


def find_binary(name: str) -> str:
    """Path of a bundled binary, else the bare name so the system PATH resolves it"""
    for candidate in binary_candidates(name):
        if candidate.is_file():
            return str(candidate)
    return shutil.which(name) or name
