# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for PHOENIX Converter
Build with: pyinstaller pyinstaller.spec
"""
from PyInstaller.utils.hooks import collect_submodules
import os
import sys
from pathlib import Path

# Only collect submodules for packages actually imported by the app.
# PySide6 does NOT need collect_submodules(): the app only imports
# QtWidgets/QtCore/QtGui, and PyInstaller's own per-submodule hooks
# (triggered by those real imports) already pull in the binaries/plugins
# those modules need. Forcing collect_submodules('PySide6') previously
# pulled in ~74 unused submodules (QtWebEngine, Qt3D, QtMultimedia,
# QtQuick/QML, QtBluetooth, QtSql, etc.), which dominated Analysis time.
# Only dependencies actually imported by app/ and main.py are declared in
# requirements.txt, so nothing needs to be excluded or collected by hand.
hiddenimports = []
hiddenimports += collect_submodules('loguru')

# FFmpeg/FFprobe are bundled from vendor/ffmpeg (see scripts/build_windows.ps1), so the
# installed app needs no FFmpeg on the user's PATH. They go to the "ffmpeg" folder of the
# bundle, where app/utils/paths.py looks for them first.
vendor_ffmpeg = Path(SPECPATH) / 'vendor' / 'ffmpeg'
bundled_ffmpeg = [
    (str(f), 'ffmpeg')
    for f in sorted(vendor_ffmpeg.glob('*'))
    if f.is_file() and f.name.lower().split('.')[0] in ('ffmpeg', 'ffprobe', 'license', 'readme')
] if vendor_ffmpeg.is_dir() else []

binaries = [item for item in bundled_ffmpeg if Path(item[0]).stem.lower() in ('ffmpeg', 'ffprobe')]
datas = [
    ('app/ui/themes', 'app/ui/themes'),
    ('app/assets', 'app/assets'),
    # Licenses that must travel with the binaries (FFmpeg is GPL, Qt is LGPL)
    ('LICENSE', '.'),
    ('THIRD_PARTY_NOTICES.md', '.'),
] + [item for item in bundled_ffmpeg if Path(item[0]).stem.lower() not in ('ffmpeg', 'ffprobe')]

# Windows "Details" tab of the .exe: version and product name, read from app/__init__.py
import re
from PyInstaller.utils.win32.versioninfo import (
    VSVersionInfo, FixedFileInfo, StringFileInfo, StringTable, StringStruct, VarFileInfo, VarStruct,
)
app_version = re.search(r'__version__ = "([^"]+)"',
                        (Path(SPECPATH) / 'app' / '__init__.py').read_text(encoding='utf-8')).group(1)
version_tuple = tuple(int(part) for part in (app_version.split('.') + ['0'] * 4)[:4])
version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=version_tuple, prodvers=version_tuple),
    kids=[
        StringFileInfo([StringTable('041604B0', [
            StringStruct('CompanyName', 'Phoenix Development Team'),
            StringStruct('FileDescription', 'PHOENIX Converter'),
            StringStruct('FileVersion', app_version),
            StringStruct('InternalName', 'PHOENIX_Converter'),
            StringStruct('LegalCopyright', 'MIT License'),
            StringStruct('OriginalFilename', 'PHOENIX_Converter.exe'),
            StringStruct('ProductName', 'PHOENIX Converter'),
            StringStruct('ProductVersion', app_version),
        ])]),
        VarFileInfo([VarStruct('Translation', [0x0416, 1200])]),
    ],
)

# Application icon: used when a real .ico exists (see docs/backlog.md)
icon_file = Path(SPECPATH) / 'app' / 'assets' / 'icons' / 'app.ico'

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludedimports=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=None)

# One-folder build (dist/PHOENIX_Converter/): faster start-up than one-file, nothing is
# unpacked to %TEMP% on every launch, and the bundled ffmpeg/ folder stays inspectable.
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='PHOENIX_Converter',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version=version_info,
    # No icon is invented: the build uses app/assets/icons/app.ico only if it exists.
    icon=str(icon_file) if icon_file.is_file() else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='PHOENIX_Converter',
)
