"""What every control shares: settings, subscribing to the watcher, drawing only changed pictures, the property
inspector's "describe" answer and one-shot timers.

A control subscribes to the shared watcher while it is visible (willAppear to willDisappear), so Wallpaper Engine is
polled only while someone looks. Pictures are drawn by the presenter and the renderer and sent with setImage only
when they changed. Nothing here sends a command to Wallpaper Engine: the subclasses do that, only on a key or knob
release, through the command queue.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from PIL import Image

from ....application.engine import CommandQueue
from ....application.volume import VolumeMonitor
from ....application.watcher import EngineView, Watcher
from ....domain.wallpapers import Wallpaper
from ...render import data_url
from ..previews import PreviewStore
from ..runtime.action import Action
from ..settings import ActionSettings

KNOB = "Knob"


class Timers(Protocol):
    def set_timeout(self, key: str, delay_ms: float, callback: Callable[[], None]) -> None: ...

    def clear_interval(self, key: str) -> None: ...


@dataclass
class Services:
    watcher: Watcher
    queue: CommandQueue
    volume: VolumeMonitor
    previews: PreviewStore
    images: Path  # the plugin folder's static/img (the exported icons)
    timers: Timers
    clock: Callable[[], float] = field(default=time.monotonic)


class ControlAction(Action):
    def __init__(self, action: str, context: str, settings: dict, plugin: Any, services: Services):
        super().__init__(action, context, settings, plugin)
        self.kind = action.rsplit(".", 1)[-1]
        self.services = services
        self._image: str | None = None
        self._draw_lock = threading.RLock()  # a preview loaded on this thread redraws from inside draw()
        self._inspector_waiting = False

    @property
    def config(self) -> ActionSettings:
        return ActionSettings.parse(self.settings, self.kind)

    @property
    def view(self) -> EngineView:
        return self.services.watcher.view()

    @property
    def on_knob(self) -> bool:
        return self.controller == KNOB

    # --- lifecycle ---
    def on_appeared(self) -> None:
        self.set_title("")  # the picture carries everything
        self._image = None
        if self.config.folder:
            self.services.watcher.set_folder(self.config.folder)
        self.draw()
        self.services.watcher.subscribe(self.context, self._on_view)

    def on_will_disappear(self) -> None:
        self.services.watcher.unsubscribe(self.context)
        self.leave()

    def on_delete_action(self, data: dict) -> None:
        self.on_will_disappear()

    def leave(self) -> None:
        """More to undo when the control leaves the screen (subclasses)."""

    def on_did_receive_settings(self, settings: dict) -> None:
        before = self.config.folder
        super().on_did_receive_settings(settings)
        if self.config.folder != before:  # only this control's own change: another control's theme keeps the folder
            self.services.watcher.set_folder(self.config.folder)
        self.draw()

    def take_settings(self, payload: dict) -> None:
        """keyUp events carry the key's current settings (dial events too, but they may lag behind a setSettings the
        knob just sent, so the knobs do not take them)."""
        if isinstance(payload.get("settings"), dict):
            self.settings = payload["settings"]

    def save(self, **changes: str) -> None:
        self.set_settings({**self.settings, **changes})

    # --- views and drawing ---
    def _on_view(self, view: EngineView) -> None:
        self.on_view(view)
        self.draw()
        if self._inspector_waiting:
            self._inspector_waiting = False
            self.send_to_property_inspector({"describe": self.describe()})

    def on_view(self, view: EngineView) -> None:
        """React to a new view before it is drawn (subclasses: confirm a pending command)."""

    def picture(self) -> Image.Image:
        raise NotImplementedError

    def draw(self) -> None:
        with self._draw_lock:
            url = data_url(self.picture())
            if url != self._image:
                self.set_image(url)
                self._image = url

    def preview_of(self, wallpaper: Wallpaper | None) -> tuple[str, Any]:
        """The wallpaper's decoded preview; a preview the settings hide is never read (untrusted content)."""
        if wallpaper is not None and not wallpaper.everyone and not self.config.previews_all:
            wallpaper = None
        return self.services.previews.get(wallpaper, self.draw)

    def later(self, name: str, delay_ms: float, callback: Callable[[], None]) -> None:
        self.services.timers.set_timeout(f"{self.context}:{name}", delay_ms, callback)

    # --- the property inspector ---
    def describe(self) -> dict:
        view = self.view
        return {
            "action": self.kind,
            "installed": view.installed,
            "running": view.running,
            "folder": view.folder,
            "monitors": list(view.monitors()),
            "wallpapers": [{"key": w.key, "title": w.title, "kind": w.kind, "source": w.source} for w in view.library],
        }

    def on_send_to_plugin(self, payload: dict) -> None:
        """{"request": "describe"} -> {"describe": {...}}; {"request": "refresh"}: read everything again, then the
        same answer (once more when the new view arrives)."""
        request = payload.get("request")
        if request == "refresh":
            self._inspector_waiting = True
            self.services.watcher.refresh()
        if request in ("describe", "refresh"):
            self.send_to_property_inspector({"describe": self.describe()})
