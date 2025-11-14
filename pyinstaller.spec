# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path

block_cipher = None

project_root = Path(__file__).parent if '__file__' in globals() else Path.cwd()


a = Analysis(
    ['canmatrix_gui.py'],
    pathex=[str(project_root)],
    binaries=[],
    datas=[],
    hiddenimports=[
        'canmatrix.cli.convert',
        'canmatrix.formats.dbc',
        'canmatrix.formats.arxml',
        'canmatrix.formats.xlsx',
        'canmatrix.formats.sym',
        'canmatrix.formats.kcd',
        'canmatrix.formats.json',
        'canmatrix.formats.yaml',
        'canmatrix.formats.csv',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='canmatrix-gui',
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
    icon=str(project_root / 'assets' / 'app.ico'),
)
