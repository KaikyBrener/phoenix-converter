"""
Constants for PHOENIX Converter application
"""

import os
from enum import Enum
from pathlib import Path

from app.utils.paths import data_dir, find_binary, is_frozen

# Application paths
# Read-only resources live next to the code; writable data (database, logs, temp) lives in
# the project folder when running from source and in the per-user data folder when packaged.
APP_DIR = Path(__file__).parent.parent
PROJECT_DIR = APP_DIR.parent
DATA_DIR = data_dir()
LOGS_DIR = DATA_DIR / "logs"
TEMP_DIR = DATA_DIR / "temp"
ASSETS_DIR = APP_DIR / "assets"
ICONS_DIR = ASSETS_DIR / "icons"
DATABASE_DIR = DATA_DIR
DATABASE_BACKUP_DIR = DATA_DIR / "backups"  # one consistent copy per start, before migrating
DATABASE_BACKUPS_KEPT = 5

# Create writable directories if they don't exist (never inside a packaged, read-only bundle)
for directory in [LOGS_DIR, TEMP_DIR] + ([] if is_frozen() else [ASSETS_DIR, ICONS_DIR]):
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
# Bundled binaries (ffmpeg/ folder of the build) win over the system PATH
FFMPEG_EXECUTABLE = find_binary('ffmpeg')
FFMPEG_PROBE_EXECUTABLE = find_binary('ffprobe')
FFMPEG_LOG_LEVEL = 'info'
FFMPEG_TIMEOUT = 3600  # 1 hour: wait for FFmpeg to exit once its output has ended
# FFmpeg prints its progress about twice a second: this long with no output at all (a pause
# does not count) means it is stuck, e.g. on an unreachable network drive, and it is killed
FFMPEG_STALL_TIMEOUT = 300  # seconds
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
MIN_DISK_SPACE_GB = 2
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
    'logs_dir': LOGS_DIR,
    'temp_dir': TEMP_DIR,
    'assets_dir': ASSETS_DIR,
    'icons_dir': ICONS_DIR,
    'database_dir': DATABASE_DIR,
}
