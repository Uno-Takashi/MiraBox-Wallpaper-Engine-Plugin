"""Installed wallpapers: what project.json says, cleaned up, and how wallpapers are keyed, compared and ordered.

Workshop content is untrusted (constitution III): titles become plain text of at most 120 characters, the
preview must be a bare file name, unknown types become "unknown". Paths are compared after `normalise_folder`
(lower case, forward slashes), the form `config.json`'s entries are matched in.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

WORKSHOP = "workshop"
BUNDLED = "bundled"
OWN = "own"
SOURCES = (WORKSHOP, BUNDLED, OWN)
KINDS = ("scene", "video", "web", "application", "preset")
EVERYONE = "Everyone"
MAX_TITLE = 120
MAX_NAME = 255
WORKSHOP_PAGE = "https://steamcommunity.com/sharedfiles/filedetails/?id="


@dataclass(frozen=True)
class ProjectInfo:
    title: str
    kind: str
    preview: str  # a bare file name, or ""
    rating: str  # "Everyone", "Questionable", "Mature", or "" when unset


@dataclass(frozen=True)
class Wallpaper:
    key: str  # "<source>/<folder name>": stable across scans, saved in the favourite key's settings
    title: str
    kind: str
    source: str
    folder: str
    project_file: str
    preview_file: str  # "" when there is none
    rating: str
    workshop_id: str  # "" when not a Workshop item

    @property
    def everyone(self) -> bool:
        return self.rating == EVERYONE

    @property
    def folder_id(self) -> str:
        return normalise_folder(self.folder)

    @property
    def workshop_url(self) -> str | None:
        return WORKSHOP_PAGE + self.workshop_id if self.workshop_id.isdigit() else None


def _plain(value: object) -> str:
    """Text without control or format characters, whitespace runs collapsed."""
    text = value if isinstance(value, str) else ("" if value is None else str(value))
    kept = []
    for ch in text:
        category = unicodedata.category(ch)
        if ch.isspace():
            kept.append(" ")
        elif category not in ("Cc", "Cf", "Cs", "Co", "Cn"):
            kept.append(ch)
    return " ".join("".join(kept).split())


def clean_title(value: object) -> str:
    title = _plain(value)
    if not title:
        return "Untitled"
    return title if len(title) <= MAX_TITLE else title[: MAX_TITLE - 3] + "..."


def safe_file_name(value: object) -> str:
    """The name when it is a bare file name in the item's folder, else ""."""
    if not isinstance(value, str) or not value or len(value) > MAX_NAME:
        return ""
    if (
        value in (".", "..")
        or any(c in value for c in "/\\:")
        or _plain(value) != value.strip()
        or value != value.strip()
    ):
        return ""
    return value


def parse_project(data: object) -> ProjectInfo | None:
    if not isinstance(data, Mapping):
        return None
    kind = str(data.get("type") or "").strip().lower()
    rating = data.get("contentrating")
    return ProjectInfo(
        title=clean_title(data.get("title")),
        kind=kind if kind in KINDS else "unknown",
        preview=safe_file_name(data.get("preview")),
        rating=_plain(rating)[:40] if isinstance(rating, str) else "",
    )


def wallpaper_key(source: str, folder_name: str) -> str:
    return f"{source}/{folder_name}"


def workshop_id(source: str, folder_name: str) -> str:
    return folder_name if source == WORKSHOP and folder_name.isdigit() else ""


def normalise_folder(path: str) -> str:
    return path.replace("\\", "/").rstrip("/").lower()


def folder_of(path: str) -> str:
    """The folder of a file path, normalised ("" when the path has no folder)."""
    normal = normalise_folder(path)
    return normal.rsplit("/", 1)[0] if "/" in normal else ""


def sorted_library(wallpapers: Iterable[Wallpaper]) -> tuple[Wallpaper, ...]:
    return tuple(sorted(wallpapers, key=lambda w: (w.title.casefold(), w.key)))


def find(wallpapers: Iterable[Wallpaper], key: str) -> Wallpaper | None:
    if not key:
        return None
    return next((w for w in wallpapers if w.key == key), None)


def find_by_folder(wallpapers: Iterable[Wallpaper], folder: str | None) -> Wallpaper | None:
    if not folder:
        return None
    return next((w for w in wallpapers if w.folder_id == folder), None)
