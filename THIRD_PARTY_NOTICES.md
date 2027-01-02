# Third-party notices

Wallpaper Engine Controls for MiraBox Stream Dock includes or is derived from the following work. It is unofficial:
not affiliated with or endorsed by Wallpaper Engine or its developers, Valve or Steam, or MiraBox.

## MiraboxSpace StreamDock-Plugin-SDK (MIT)

The plugin runtime in `src/wallpaper_controls/adapters/streamdock/runtime/` (WebSocket connection, event dispatch, action
base class, timer, logger) is derived from the Python SDK (`SDPythonSDK`) of
<https://github.com/MiraboxSpace/StreamDock-Plugin-SDK>, commit
`f4195b985c72211476f0268f48db5f2f2a16185b`, in the same rewritten and trimmed form as the sibling plugins (see the
docstring of `runtime/plugin.py` for the changes).

```text
MIT License

Copyright (c) 2024 MiraboxSpace

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Wallpaper Engine (not bundled)

[Wallpaper Engine](https://www.wallpaperengine.io/) is the user's own software from Steam. **Nothing of Wallpaper
Engine is part of this project or its binaries**: the plugin starts the user's own `wallpaper64.exe` with the
documented `-control` command-line arguments while it runs, and reads its `config.json` and the wallpapers'
`project.json` files and previews read-only. The repository contains no Workshop images: the previews in the
design sheets, the tests and the simulator are placeholder art drawn for this project.

## Formats consulted only

`config.json`, `project.json` and Steam's `libraryfolders.vdf` were read with the help of these open-source
projects; **no code was copied from them**:

- [Raycast Wallpaper Engine extension](https://github.com/raycast/extensions/tree/main/extensions/wallpaperengine) (MIT).
- [linux-wallpaperengine](https://github.com/Almamu/linux-wallpaperengine) (GPL-3.0; read for the `project.json`
  fields only).

## Bundled in the release binaries

The release binaries (`WallpaperControls.exe`, the plugin; `wallpaper-controls.exe`, the command line) are built
with PyInstaller on Windows and contain, unmodified, the following software under its own licence. Every plugin zip
and command line archive carries this file, [LICENSE](LICENSE) and **THIRD_PARTY_LICENSES.txt**: the full licence
and copyright texts of everything the binaries bundle, with the exact versions, written at build time by
`scripts/licenses.py` from the build environment (the licence files of the installed distributions, Python's
LICENSE.txt, PyInstaller's COPYING.txt) and, for what that environment does not carry (the libraries linked into
Python), from the upstream texts in `packaging/licenses/`. None of it is under the LGPL or another licence that asks
for the sources to be shipped with the binaries; to use other versions of these components, build the binaries
yourself from this repository (see docs/development.md, "Building"). The binaries leave out the Universal C
run-time, which ships with Windows 10 and later.

| Software | Licence | In | Source |
|---|---|---|---|
| Python 3.14 (interpreter and standard library) | Python Software Foundation License 2.0 | both | <https://www.python.org/> |
| PyInstaller bootloader | GPL-2.0 with the bootloader exception (the built programs may use any licence) | both | <https://github.com/pyinstaller/pyinstaller> |
| psutil | BSD-3-Clause | both | <https://github.com/giampaolo/psutil> |
| comtypes | MIT | both | <https://github.com/enthought/comtypes> |
| OpenSSL 3 (`libssl`, `libcrypto`) | Apache-2.0 | both | <https://www.openssl.org/> |
| libffi (for `ctypes`) | MIT | both | <https://github.com/libffi/libffi> |
| Microsoft Visual C++ runtime (`VCRUNTIME140.dll`) | Microsoft Visual C++ Redistributable licence | both | <https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist> |
| Pillow | MIT-CMU (HPND) | the plugin | <https://github.com/python-pillow/Pillow> |
| Pillow's bundled libraries (as its Windows wheel carries them): FreeType, HarfBuzz, libjpeg-turbo, libpng, zlib, libtiff, libwebp, Little CMS, OpenJPEG, libavif, Brotli, Zstandard, XZ Utils and others | their own licences: FreeType Project License (or GPL-2.0), MIT, IJG / BSD-3-Clause / zlib, libpng, zlib, libtiff, BSD-2-Clause, BSD-3-Clause, 0BSD, ... | the plugin | each with its full text in Pillow's wheel licence file, which THIRD_PARTY_LICENSES.txt reproduces |
| websocket-client | Apache-2.0 | the plugin | <https://github.com/websocket-client/websocket-client> |

The command line bundles neither Pillow nor websocket-client. The libraries linked into Python (bzip2, XZ Utils,
Zstandard, zlib-ng, HACL\*) are listed with their texts in THIRD_PARTY_LICENSES.txt.
