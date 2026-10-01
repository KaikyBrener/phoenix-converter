# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for PHOENIX Converter
Build with: pyinstaller pyinstaller.spec
"""
from PyInstaller.utils.hooks import collect_submodules
import os
import sys

# Only collect submodules for packages actually imported by the app.
# PySide6 does NOT need collect_submodules(): the app only imports
# QtWidgets/QtCore/QtGui, and PyInstaller's own per-submodule hooks
# (triggered by those real imports) already pull in the binaries/plugins
# those modules need. Forcing collect_submodules('PySide6') previously
# pulled in ~74 unused submodules (QtWebEngine, Qt3D, QtMultimedia,
# QtQuick/QML, QtBluetooth, QtSql, etc.), which dominated Analysis time.
# cv2 (opencv-python) and pydantic are declared in requirements.txt but
# are not imported anywhere in app/ or main.py, so they are not collected.
hiddenimports = []
hiddenimports += collect_submodules('loguru')

binaries = []
datas = [
    ('app/ui/themes', 'app/ui/themes'),
    ('app/assets', 'app/assets'),
    ('config.json', '.'),
]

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

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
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
    # No legitimate icon file exists in the repo (app/assets/icons/ is empty).
    # Do not invent one — build without a custom icon until a real .ico is
    # added to the project. See docs/backlog.md.
    icon=None,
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
