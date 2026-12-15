# -*- mode: python ; coding: utf-8 -*-
import sys

if sys.platform == 'darwin' or sys.platform == 'win32':
    ICON = 'assets/icon/app-icon.ico'
else:
    ICON = None

a = Analysis(
    ['pac-man.py'],
    pathex=[],
    binaries=[],
    datas=[('assets', 'assets/')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='pac-man',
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
    icon=ICON
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='pac-man',
)

if sys.platform == 'darwin':
    app = BUNDLE(
        coll,
        name='Pac-Man.app',
        icon=ICON,
        bundle_identifier=None,
    )