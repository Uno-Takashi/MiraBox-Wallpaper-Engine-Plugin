"""Finding Wallpaper Engine's folder: the `folder` setting when it holds the executable, else through Steam.

Steam's folder comes from the registry (HKCU\\Software\\Valve\\Steam\\SteamPath; read only), its libraries from
steamapps\\libraryfolders.vdf (libraries that list Wallpaper Engine's app id 431960 are tried first). Wallpaper
Engine lives in <library>\\steamapps\\common\\wallpaper_engine and its Workshop items in
<library>\\steamapps\\workshop\\content\\431960.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from ...application.ports import Installation

STEAM_KEY = r"Software\Valve\Steam"
APP_ID = "431960"
EXECUTABLES = ("wallpaper64.exe", "wallpaper32.exe")
MAX_VDF = 1 << 20


def read_steam_path(winreg: Any = None) -> str | None:
    """Steam's folder from the current user's registry, or None (not Windows, or no Steam). `winreg` can be given
    (tests); by default the standard module, imported here so the module loads on any system."""
    if winreg is None:
        try:
            import winreg
        except ImportError:
            return None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STEAM_KEY) as key:
            value, _ = winreg.QueryValueEx(key, "SteamPath")
    except OSError:
        return None
    return str(value) if value else None


def _tokens(text: str):
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1
        elif text.startswith("//", i):
            end = text.find("\n", i)
            i = n if end < 0 else end + 1
        elif c in "{}":
            yield c
            i += 1
        elif c == '"':
            out, i = [], i + 1
            while i < n and text[i] != '"':
                if text[i] == "\\" and i + 1 < n:
                    i += 1
                out.append(text[i])
                i += 1
            yield ("s", "".join(out))
            i += 1
        else:
            i += 1  # unquoted tokens do not occur in libraryfolders.vdf: skipped


def parse_vdf(text: str) -> dict:
    """Valve's KeyValues text format, as nested dicts (enough for libraryfolders.vdf)."""
    root: dict = {}
    stack = [root]
    key: str | None = None
    for token in _tokens(text):
        if token == "{":
            child: dict = {}
            if key is not None:
                stack[-1][key] = child
            stack.append(child)
            key = None
        elif token == "}":
            if len(stack) > 1:
                stack.pop()
            key = None
        elif key is None:
            key = token[1]
        else:
            stack[-1][key] = token[1]
            key = None
    return root


def library_folders(steam: Path) -> list[Path]:
    """Steam's libraries, those listing Wallpaper Engine first; Steam's own folder is always among them."""
    first: list[Path] = []
    rest: list[Path] = [steam]
    vdf = steam / "steamapps" / "libraryfolders.vdf"
    try:
        if vdf.stat().st_size <= MAX_VDF:
            data = parse_vdf(vdf.read_text(encoding="utf-8", errors="replace"))
            folders = data.get("libraryfolders", {})
            for entry in folders.values() if isinstance(folders, dict) else ():
                if isinstance(entry, dict) and isinstance(entry.get("path"), str):
                    apps = entry.get("apps")
                    (first if isinstance(apps, dict) and APP_ID in apps else rest).append(Path(entry["path"]))
    except OSError:
        pass
    seen: set[str] = set()
    ordered = []
    for folder in first + rest:
        if str(folder).lower() not in seen:
            seen.add(str(folder).lower())
            ordered.append(folder)
    return ordered


def is_engine_folder(folder: Path) -> bool:
    return any((folder / name).is_file() for name in EXECUTABLES)


def installation(folder: Path, workshop: Path | None) -> Installation:
    found = workshop if workshop is not None and workshop.is_dir() else None
    return Installation(str(folder), str(found) if found else "", str(folder / "config.json"))


def locate(folder: str = "", steam_path: Callable[[], str | None] = read_steam_path) -> Installation | None:
    if folder:
        own = Path(folder)
        if is_engine_folder(own):
            # <library>\steamapps\common\wallpaper_engine -> <library>\steamapps\workshop\content\431960
            return installation(own, own.parent.parent / "workshop" / "content" / APP_ID)
    steam = steam_path()
    if not steam:
        return None
    for library in library_folders(Path(steam)):
        engine = library / "steamapps" / "common" / "wallpaper_engine"
        if is_engine_folder(engine):
            return installation(engine, library / "steamapps" / "workshop" / "content" / APP_ID)
    return None
