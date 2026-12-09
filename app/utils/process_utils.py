"""Helpers for launching external programs (FFmpeg, nvidia-smi, ...) safely."""

import subprocess
import sys
from typing import Any, Dict

try:
    import psutil
except ImportError:  # then nothing can be done about leftover processes
    psutil = None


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


def kill_child_ffmpeg_processes() -> int:
    """Kill FFmpeg/FFprobe processes started by this app that are still alive.

    Last resort of the app shutdown, for a worker that did not end in time: an orphan FFmpeg
    would keep running (and writing) after the window is gone. Returns how many were killed.
    """
    if psutil is None:
        return 0
    killed = 0
    try:
        children = psutil.Process().children(recursive=True)
    except psutil.Error:
        return 0
    for child in children:
        try:
            if "ffmpeg" in child.name().lower() or "ffprobe" in child.name().lower():
                child.kill()
                killed += 1
        except psutil.Error:
            pass
    return killed
