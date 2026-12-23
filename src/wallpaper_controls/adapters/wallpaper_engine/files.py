"""Reading Wallpaper Engine's files, read-only (contracts/wallpaper-engine.md "Files read").

- config.json is parsed with an object hook that drops every key named "browser", so the mobile pairing
  secret (browser.pairingguid) never reaches an object the plugin keeps (constitution II); at most 32 MiB.
- project.json of every Workshop item, bundled project and own project: at most 1 MiB each, at most 5000 items per
  source; a file that cannot be read (missing, too large, invalid or too deeply nested JSON) is skipped, and so is
  an item that fails in any other way.
- previews: the bare file name from project.json, resolved, and accepted only when it lies in the item's own
  folder (no "..", no symbolic link out of it); at most 20 MiB.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Mapping
from pathlib import Path

from ...application.ports import Installation
from ...domain.wallpapers import BUNDLED, OWN, WORKSHOP, Wallpaper, parse_project, wallpaper_key, workshop_id
from . import install

MAX_CONFIG = 32 << 20
MAX_PROJECT = 1 << 20
MAX_PREVIEW = 20 << 20
MAX_ITEMS = 5000


def _without_browser(pairs: list[tuple[str, object]]) -> dict:
    return {key: value for key, value in pairs if key != "browser"}


def load_json(path: Path, limit: int) -> object | None:
    """The parsed file, or None when it is missing, too large or not valid JSON."""
    try:
        if path.stat().st_size > limit:
            return None
        with path.open("rb") as file:  # read-only
            raw = file.read(limit + 1)
        return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_without_browser)
    except (OSError, ValueError, RecursionError):  # RecursionError: deeply nested arrays or objects
        return None


def _contained(folder: str, file: str) -> Path | None:
    """`file` resolved, when it is a regular file directly inside `folder`."""
    if not file:
        return None
    try:
        resolved = Path(file).resolve(strict=True)
        if resolved.parent != Path(folder).resolve(strict=True) or not resolved.is_file():
            return None
    except OSError:
        return None
    return resolved


class LocalFiles:
    def __init__(self, locate: Callable[[str], Installation | None] = install.locate):
        self._locate = locate

    def locate(self, folder: str = "") -> Installation | None:
        return self._locate(folder)

    def config_stamp(self, installation: Installation) -> float | None:
        try:
            return os.stat(installation.config_file).st_mtime_ns
        except OSError:
            return None

    def read_config(self, installation: Installation) -> Mapping | None:
        data = load_json(Path(installation.config_file), MAX_CONFIG)
        return data if isinstance(data, dict) else None

    def _sources(self, installation: Installation) -> list[tuple[str, Path]]:
        projects = Path(installation.folder) / "projects"
        sources = [(BUNDLED, projects / "defaultprojects"), (OWN, projects / "myprojects")]
        if installation.workshop:
            sources.insert(0, (WORKSHOP, Path(installation.workshop)))
        return sources

    def _wallpaper(self, source: str, folder: Path) -> Wallpaper | None:
        info = parse_project(load_json(folder / "project.json", MAX_PROJECT))
        if info is None:
            return None
        preview = folder / info.preview if info.preview else None
        preview_file = str(preview) if preview is not None and _contained(str(folder), str(preview)) else ""
        return Wallpaper(
            key=wallpaper_key(source, folder.name),
            title=info.title,
            kind=info.kind,
            source=source,
            folder=str(folder),
            project_file=str(folder / "project.json"),
            preview_file=preview_file,
            rating=info.rating,
            workshop_id=workshop_id(source, folder.name),
        )

    def scan(self, installation: Installation) -> list[Wallpaper]:
        found: list[Wallpaper] = []
        for source, root in self._sources(installation):
            try:
                folders = sorted(p for p in root.iterdir() if p.is_dir())[:MAX_ITEMS]
            except OSError:
                continue
            for folder in folders:
                try:
                    wallpaper = self._wallpaper(source, folder)
                except Exception:  # one odd item is skipped, the rest of the library still loads
                    continue
                if wallpaper is not None:
                    found.append(wallpaper)
        return found

    def _preview(self, wallpaper: Wallpaper) -> Path | None:
        path = _contained(wallpaper.folder, wallpaper.preview_file)
        try:
            return path if path is not None and path.stat().st_size <= MAX_PREVIEW else None
        except OSError:
            return None

    def preview_stamp(self, wallpaper: Wallpaper) -> float | None:
        path = self._preview(wallpaper)
        try:
            return path.stat().st_mtime_ns if path is not None else None
        except OSError:
            return None

    def read_preview(self, wallpaper: Wallpaper) -> bytes | None:
        path = self._preview(wallpaper)
        if path is None:
            return None
        try:
            with path.open("rb") as file:
                data = file.read(MAX_PREVIEW + 1)
        except OSError:
            return None
        return data if len(data) <= MAX_PREVIEW else None
