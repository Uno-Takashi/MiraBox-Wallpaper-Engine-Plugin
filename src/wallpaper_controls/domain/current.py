"""The wallpaper each monitor shows, read from config.json's selection.

config.json holds one object per Steam account and one named WsiAccount (seen first on the user's PC), so the
section is the first top-level object that has general.wallpaperconfig.selectedwallpapers. Each "Monitor<N>"
entry is expected to be an object with "file", a path inside the wallpaper's folder; a truthy "playlist" or any
other shape makes that monitor unknown (the entry's exact shape is verified only in the live session). The caller
parses the file with the `browser` object dropped, so the mobile pairing secret never reaches this module.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

from .commands import MAX_MONITOR
from .wallpapers import folder_of

_MONITOR_KEY = re.compile(r"^Monitor(\d{1,2})$")


@dataclass(frozen=True)
class CurrentWallpapers:
    folders: Mapping[int, str | None]  # monitor number -> the wallpaper's normalised folder, None = unknown

    def monitors(self) -> tuple[int, ...]:
        return tuple(sorted(self.folders))

    def folder(self, monitor: int) -> str | None:
        return self.folders.get(monitor)

    def shows(self, folder: str, monitor: int | None) -> bool:
        """Whether `folder` is shown on `monitor`; None (all monitors): on every monitor, all of them known."""
        if monitor is not None:
            return self.folders.get(monitor) == folder
        return bool(self.folders) and all(f == folder for f in self.folders.values())


def _dig(value: object, *keys: str) -> object:
    for key in keys:
        if not isinstance(value, Mapping):
            return None
        value = value.get(key)
    return value


def _entry_folder(entry: object) -> str | None:
    if not isinstance(entry, Mapping) or entry.get("playlist"):
        return None
    file = entry.get("file")
    if not isinstance(file, str) or not file:
        return None
    return folder_of(file) or None


def parse_config(data: object) -> CurrentWallpapers | None:
    if not isinstance(data, Mapping):
        return None
    for section in data.values():
        selected = _dig(section, "general", "wallpaperconfig", "selectedwallpapers")
        if isinstance(selected, Mapping):
            break
    else:
        return None
    folders: dict[int, str | None] = {}
    for key, entry in selected.items():
        match = _MONITOR_KEY.match(str(key))
        if match and int(match.group(1)) <= MAX_MONITOR:
            folders[int(match.group(1))] = _entry_folder(entry)
    return CurrentWallpapers(folders)
