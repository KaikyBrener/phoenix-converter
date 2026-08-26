# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for PHOENIX Converter

Build with:
    pyinstaller pyinstaller.spec --clean --noconfirm

Production fixes applied here vs. the previous version:
  * The previous spec referenced 'app/assets/icons/app.ico', which does not
    exist in this repo -> PyInstaller failed immediately on build. The icon
    is now optional: used if present, otherwise the build proceeds without
    one (Windows will show a generic exe icon).
  * ffmpeg.exe / ffprobe.exe are bundled from ./ffmpeg/ next to this spec so
    the packaged app never depends on FFmpeg being on the system PATH. Put
    the official Windows builds there before packaging:
        ffmpeg/ffmpeg.exe
        ffmpeg/ffprobe.exe
    If they are missing, the build still succeeds (useful for CI / non-
    Windows dev builds) but the packaged app will show the same
    "FFmpeg not found" dialog a user without them would see at runtime.
  * No database file, temp files, logs, or __pycache__ from the dev tree
    are bundled - only source-controlled application code and static
    assets, matching app/utils/constants.py's AppData-based data paths.
"""
from PyInstaller.utils.hooks import collect_submodules, collect_data_files
import os

SPEC_DIR = os.path.dirname(os.path.abspath(SPEC))

# Collect all submodules and data files
hiddenimports = []
hiddenimports += collect_submodules('PySide6')
hiddenimports += collect_submodules('cv2')
hiddenimports += collect_submodules('loguru')
hiddenimports += collect_submodules('pydantic')

# --- FFmpeg/FFprobe bundling ------------------------------------------------
# Expected layout (create this folder before building on Windows):
#   <project>/ffmpeg/ffmpeg.exe
#   <project>/ffmpeg/ffprobe.exe
binaries = []
_ffmpeg_dir = os.path.join(SPEC_DIR, 'ffmpeg')
for _bin_name in ('ffmpeg.exe', 'ffprobe.exe'):
    _bin_path = os.path.join(_ffmpeg_dir, _bin_name)
    if os.path.isfile(_bin_path):
        # Destination 'ffmpeg' -> lands in dist/PHOENIX_Converter/ffmpeg/<name>,
        # matching the lookup path used by app/utils/constants.py.
        binaries.append((_bin_path, 'ffmpeg'))

# --- Static/data files -------------------------------------------------
datas = [
    ('app/ui/themes', 'app/ui/themes'),
    ('app/assets', 'app/assets'),
    ('config.json', '.'),
]

datas += collect_data_files('PySide6')
datas += collect_data_files('cv2')

# Optional icon: only pass a path to EXE() if the file actually exists.
_icon_path = os.path.join(SPEC_DIR, 'app', 'assets', 'icons', 'app.ico')
ICON = _icon_path if os.path.isfile(_icon_path) else None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='PHOENIX_Converter',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=ICON,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='PHOENIX_Converter',
)
