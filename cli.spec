# -*- mode: python ; coding: utf-8 -*-
# PyInstaller build of the command line: uv run pyinstaller --noconfirm cli.spec
# -> dist/wallpaper-controls.exe on Windows (dist/wallpaper-controls elsewhere, for tests only). The command line needs
# neither Pillow nor websocket-client: they are left out. tests/test_packaging.py checks this file.

import os
import re
import sys

# --- shared with main.spec (keep both copies the same; tests/test_packaging.py checks it) ------------------------
SRC = os.path.join(SPECPATH, 'src')
# Modules the code imports lazily (inside a function), listed so PyInstaller bundles them for sure: the comtypes
# interface definitions, loaded by the audio worker thread on its first call. A name that is not there fails the
# build.
LAZY_MODULES = ('wallpaper_controls.adapters.audio.windows_api',)


def lazy_modules(src=SRC, modules=LAZY_MODULES):
    """The lazily imported modules, checked against the source tree (nothing is imported)."""
    for name in modules:
        path = os.path.join(src, *name.split('.')) + '.py'
        if not os.path.isfile(path):
            raise SystemExit(f'{path}: a lazily imported module is missing (LAZY_MODULES in main.spec and cli.spec)')
    return list(modules)


def is_ucrt(dest):
    """A forwarder of the Universal C run-time, which ships with Windows 10 and later (the manifest's minimum)."""
    return re.match(r'(api-ms-win-.*|ucrtbase)\.dll$', dest.replace('\\', '/').rsplit('/', 1)[-1], re.I) is not None


# --- end of the shared part ------------------------------------------------------------------------------------

hidden = lazy_modules()

a = Analysis(
    ['cli.py'],
    pathex=['src'],
    binaries=[],
    datas=[],
    hiddenimports=hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'PIL', 'websocket', 'websockets'],
    noarchive=False,
    optimize=0,
)

if sys.platform == 'win32':
    # Leave out the forwarders PyInstaller finds in a PATH folder (a JDK, for example); scripts/licenses.py fails if
    # one is bundled.
    a.binaries = [b for b in a.binaries if not is_ucrt(b[0])]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='wallpaper-controls',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
