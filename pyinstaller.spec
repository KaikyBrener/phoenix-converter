# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for PHOENIX Converter
Build with: pyinstaller pyinstaller.spec
"""
from PyInstaller.utils.hooks import collect_submodules, collect_data_files
import os
import sys

# Collect all submodules and data files
hiddenimports = []
hiddenimports += collect_submodules('PySide6')
hiddenimports += collect_submodules('cv2')
hiddenimports += collect_submodules('loguru')
hiddenimports += collect_submodules('pydantic')

binaries = []
datas = [
    ('app/ui/themes', 'app/ui/themes'),
    ('app/assets', 'app/assets'),
    ('config.json', '.'),
]

# Collect PySide6 data files
datas += collect_data_files('PySide6')

# Collect OpenCV data files
datas += collect_data_files('cv2')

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
    icon='app/assets/icons/app.ico',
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
