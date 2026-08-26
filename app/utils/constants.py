"""
Constants for PHOENIX Converter application
"""

import os
import sys
from enum import Enum
from pathlib import Path

# ---------------------------------------------------------------------------
# Frozen (PyInstaller) vs. source-run detection
# ---------------------------------------------------------------------------
IS_FROZEN = bool(getattr(sys, 'frozen', False))

# Directory containing the running executable (frozen) or this package (dev).
if IS_FROZEN:
    APP_DIR = Path(sys.executable).parent
else:
    APP_DIR = Path(__file__).parent.parent

PROJECT_DIR = APP_DIR if IS_FROZEN else APP_DIR.parent

# Read-only assets always ship next to the code/executable.
ASSETS_DIR = (Path(sys._MEIPASS) / "app" / "assets") if (IS_FROZEN and hasattr(sys, "_MEIPASS")) else (
    (Path(__file__).parent.parent / "assets")
)
ICONS_DIR = ASSETS_DIR / "icons"


def _get_writable_data_dir() -> Path:
    """
    Directory PHOENIX is allowed to write to (db, logs, temp, backups, config).

    On Windows this resolves to %LOCALAPPDATA%\\PHOENIX Converter so the app
    never depends on write access inside Program Files. On other platforms
    (dev machines, CI) it falls back to the user's home directory. When
    running from source (not frozen) it keeps using the project directory so
    local development behaviour is unchanged.
    """
    if not IS_FROZEN:
        # Development mode: keep legacy behaviour (data lives inside the repo).
        return PROJECT_DIR

    if os.name == 'nt':
        base = os.environ.get('LOCALAPPDATA') or os.environ.get('APPDATA')
        if base:
            return Path(base) / "PHOENIX Converter"
        # Extremely unlikely fallback if the env vars are missing.
        return Path.home() / "AppData" / "Local" / "PHOENIX Converter"

    # macOS / Linux packaged builds (not the primary target, but kept sane).
    return Path.home() / ".phoenix-converter"


DATA_DIR = _get_writable_data_dir()
LOGS_DIR = DATA_DIR / "logs"
TEMP_DIR = DATA_DIR / "temp"
BACKUPS_DIR = DATA_DIR / "backups"
DATABASE_DIR = DATA_DIR

# Create directories if they don't exist. Only the writable/user-data dirs
# need creating at import time; ASSETS_DIR/ICONS_DIR ship read-only with the
# app and must already exist.
for directory in [LOGS_DIR, TEMP_DIR, BACKUPS_DIR, DATA_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Supported formats
SUPPORTED_INPUT_FORMATS = {
    'video': ['mp4', 'avi', 'mov', 'mkv', 'flv', 'wmv', 'webm', 'dav', 
              'm4v', 'mpg', 'mpeg', '3gp', '3g2', 'mxf', 'ogv', 'ts', 'vob'],
    'audio': ['mp3', 'wav', 'aac', 'flac', 'm4a', 'wma', 'ogg', 'opus'],
}

SUPPORTED_OUTPUT_FORMATS = {
    'video': ['mp4', 'avi', 'mov', 'mkv', 'flv', 'wmv', 'webm', 'm4v', 'mpg', 'ogv'],
    'audio': ['mp3', 'wav', 'aac', 'flac', 'm4a', 'ogg', 'opus'],
}

ALL_SUPPORTED_FORMATS = list(SUPPORTED_INPUT_FORMATS['video'] + 
                             SUPPORTED_INPUT_FORMATS['audio'])

# Video codecs
VIDEO_CODECS = {
    'h264': 'H.264 (libx264)',
    'h265': 'H.265/HEVC (libx265)',
    'vp8': 'VP8 (libvpx)',
    'vp9': 'VP9 (libvpx-vp9)',
    'av1': 'AV1 (libaom-av1)',
    'mpeg4': 'MPEG-4 (mpeg4)',
    'mjpeg': 'Motion JPEG (mjpeg)',
}

# Audio codecs
AUDIO_CODECS = {
    'aac': 'AAC (aac)',
    'libmp3lame': 'MP3 (libmp3lame)',
    'libvorbis': 'Vorbis (libvorbis)',
    'libopus': 'Opus (libopus)',
    'pcm_s16le': 'PCM 16-bit (pcm_s16le)',
    'flac': 'FLAC (flac)',
    'libfdk_aac': 'AAC (libfdk_aac)',
}

# Quality presets
QUALITY_PRESETS = {
    'low': {
        'bitrate_video': '1500k',
        'bitrate_audio': '96k',
        'fps': 24,
        'description': 'Baixa Qualidade'
    },
    'medium': {
        'bitrate_video': '5000k',
        'bitrate_audio': '192k',
        'fps': 30,
        'description': 'Qualidade Média'
    },
    'high': {
        'bitrate_video': '8000k',
        'bitrate_audio': '256k',
        'fps': 30,
        'description': 'Alta Qualidade'
    },
    'hq': {
        'bitrate_video': '15000k',
        'bitrate_audio': '320k',
        'fps': 60,
        'description': 'Altíssima Qualidade'
    },
}

# Resolution presets
RESOLUTION_PRESETS = {
    'original': (None, None, 'Originalidade'),
    '4k': (3840, 2160, '4K (3840x2160)'),
    '1080p': (1920, 1080, 'Full HD (1920x1080)'),
    '720p': (1280, 720, 'HD (1280x720)'),
    '480p': (854, 480, 'SD (854x480)'),
    '360p': (640, 360, 'Mobile (640x360)'),
}

# Conversion states
class ConversionState(Enum):
    """Enumeration of conversion states"""
    PENDING = "pending"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"

# UI Colors
class UIColors(Enum):
    """UI Color definitions"""
    PRIMARY = "#ff7f00"
    PRIMARY_DARK = "#cc6600"
    BACKGROUND = "#0a0a0a"
    SURFACE = "#1a1a1a"
    SURFACE_LIGHT = "#2a2a2a"
    TEXT_PRIMARY = "#ffffff"
    TEXT_SECONDARY = "#b0b0b0"
    BORDER = "#3a3a3a"
    SUCCESS = "#00d084"
    WARNING = "#ffa500"
    ERROR = "#ff4444"
    INFO = "#00a8ff"

# FFmpeg settings
def _resolve_ffmpeg_binary(name: str) -> str:
    """
    Resolve the path to ffmpeg/ffprobe.

    Priority:
      1. A binary bundled next to the executable (frozen build) under
         'ffmpeg/<name>.exe' (Windows) or 'ffmpeg/<name>' (other OS) — this
         is what production installs use, so no PATH dependency exists.
      2. The bare command name, resolved via the system PATH (dev machines
         that already have FFmpeg installed).
    """
    exe_name = f"{name}.exe" if os.name == 'nt' else name
    if IS_FROZEN:
        bundled = APP_DIR / "ffmpeg" / exe_name
        if bundled.exists():
            return str(bundled)
    return name


FFMPEG_EXECUTABLE = _resolve_ffmpeg_binary('ffmpeg')
FFMPEG_PROBE_EXECUTABLE = _resolve_ffmpeg_binary('ffprobe')
FFMPEG_LOG_LEVEL = 'info'
FFMPEG_TIMEOUT = 3600  # 1 hour
FFMPEG_BUFFER_SIZE = 8192

# Database settings
DATABASE_NAME = 'phoenix.db'
DATABASE_TIMEOUT = 30
DATABASE_CHECK_SAME_THREAD = False
DATABASE_JOURNAL_MODE = 'WAL'

# Performance settings
MAX_CONCURRENT_CONVERSIONS = 2
QUEUE_CHECK_INTERVAL = 500  # milliseconds
PROGRESS_UPDATE_INTERVAL = 1000  # milliseconds
LOG_BUFFER_SIZE = 1000

# Security settings
MIN_DISK_SPACE_GB = 10
AUTO_CLEANUP_TEMP = True
TEMP_FILE_RETENTION_DAYS = 1
VERIFY_FILE_INTEGRITY = True
CHECK_DISK_SPACE = True

# Logging settings
LOG_LEVEL = 'INFO'
LOG_ROTATION = '500 MB'
LOG_RETENTION = '7 days'
LOG_FORMAT = '{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}'

# GPU acceleration options
GPU_ACCELERATION = {
    'nvidia': 'cuda',
    'intel': 'qsv',
    'amd': 'amf',
}

# File size formatting
FILE_SIZE_UNITS = ['B', 'KB', 'MB', 'GB', 'TB']

# Default window sizes
DEFAULT_WINDOW_WIDTH = 1400
DEFAULT_WINDOW_HEIGHT = 900
DEFAULT_MIN_WIDTH = 1000
DEFAULT_MIN_HEIGHT = 700

# Sidebar width
SIDEBAR_WIDTH = 250

# Animation duration
ANIMATION_DURATION = 300  # milliseconds

# Icon sizes
ICON_SIZE_SMALL = 16
ICON_SIZE_MEDIUM = 24
ICON_SIZE_LARGE = 32
ICON_SIZE_EXTRA_LARGE = 48

# Border radius
BORDER_RADIUS = 8

# Application paths configuration
APPLICATION_PATHS = {
    'app_dir': APP_DIR,
    'project_dir': PROJECT_DIR,
    'data_dir': DATA_DIR,
    'logs_dir': LOGS_DIR,
    'temp_dir': TEMP_DIR,
    'backups_dir': BACKUPS_DIR,
    'assets_dir': ASSETS_DIR,
    'icons_dir': ICONS_DIR,
    'database_dir': DATABASE_DIR,
}
