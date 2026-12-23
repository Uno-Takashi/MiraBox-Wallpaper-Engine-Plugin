"""The controls, by the last part of their manifest UUID (com.unotakashi.wallpaperengine.<kind>)."""

from __future__ import annotations

from collections.abc import Callable

from .base import ControlAction, Services
from .browser_knob import BrowserKnob
from .command_key import CommandKey
from .current import CurrentWallpaper
from .volume_knob import VolumeKnob
from .wallpaper_key import WallpaperKey

PREFIX = "com.unotakashi.wallpaperengine."
ACTIONS: dict[str, type[ControlAction]] = {
    "pause": CommandKey,
    "play": CommandKey,
    "mute": CommandKey,
    "unmute": CommandKey,
    "favourite": WallpaperKey,
    "current": CurrentWallpaper,
    "browse": BrowserKnob,
    "volume": VolumeKnob,
}

ActionFactory = Callable[[str, str, dict, object], "ControlAction | None"]


def action_factory(services: Services) -> ActionFactory:
    """`create_action(uuid, context, settings, plugin)` for the plugin runtime, with `services` injected."""

    def create_action(uuid: str, context: str, settings: dict, plugin) -> ControlAction | None:
        if not uuid.startswith(PREFIX):
            return None
        cls = ACTIONS.get(uuid[len(PREFIX) :])
        return cls(uuid, context, settings, plugin, services) if cls else None

    return create_action


__all__ = ["ACTIONS", "PREFIX", "Services", "action_factory"]
