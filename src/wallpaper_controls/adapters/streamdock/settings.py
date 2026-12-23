"""An action's settings, as the property inspector saves them, parsed with defaults for anything missing or odd
(specs/001-wallpaper-engine/data-model.md, "Settings").

{"theme": "mono" | "gradient" | "grey",
 "wallpaper": "workshop/2000000001",  # favourite: the chosen wallpaper's key ("" = not set up)
 "monitor": "" | "0" ... "15",        # favourite and browse: "" = all monitors; current: a monitor (default "0")
 "previews": "everyone" | "all",      # show previews of wallpapers not rated "Everyone"
 "folder": "",                        # Wallpaper Engine's folder ("" = found through Steam)
 "selected": "workshop/2000000002"}   # browse: the wallpaper shown (saved by the knob)
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ...domain import monitors
from ..render import DEFAULT_THEME, THEMES

MAX_FOLDER = 260


def _text(value: Any, limit: int = 200) -> str:
    return value.strip()[:limit] if isinstance(value, str) else ""


@dataclass(frozen=True)
class ActionSettings:
    theme: str = DEFAULT_THEME
    wallpaper: str = ""
    monitor: int | None = None
    previews_all: bool = False
    folder: str = ""
    selected: str = ""

    @classmethod
    def parse(cls, raw: Mapping[str, Any] | None, kind: str = "") -> ActionSettings:
        raw = raw if isinstance(raw, Mapping) else {}
        current = kind == "current"
        theme = raw.get("theme")
        return cls(
            theme=theme if theme in THEMES else DEFAULT_THEME,
            wallpaper=_text(raw.get("wallpaper")),
            monitor=monitors.parse_setting(raw.get("monitor"), allow_all=not current, default=0 if current else None),
            previews_all=raw.get("previews") == "all",
            folder=_text(raw.get("folder"), MAX_FOLDER),
            selected=_text(raw.get("selected")),
        )
