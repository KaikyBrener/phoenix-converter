"""Helpers for launching external programs (FFmpeg, nvidia-smi, ...) safely."""

import subprocess
import sys
from typing import Any, Dict


def subprocess_kwargs(text: bool = False) -> Dict[str, Any]:
    """Keyword arguments every subprocess call of the app should use.

    - Windows: ``CREATE_NO_WINDOW``. The packaged app has no console, so without it
      a console window flashes for every ffmpeg/ffprobe/nvidia-smi call.
    - ``text=True``: decode output as UTF-8 and never raise on bad bytes. The default
      is the Windows ANSI code page, which breaks on accented file names (``ç``, ``ã``).
    """
    kwargs: Dict[str, Any] = {}
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    if text:
        kwargs.update(encoding="utf-8", errors="replace")
    return kwargs
