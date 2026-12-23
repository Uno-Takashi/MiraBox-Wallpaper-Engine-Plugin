"""The favourite wallpaper key (US2): its preview as the face; a release opens it on the chosen monitor (or all).

After a release the key shows a dashed ring until config.json shows the wallpaper on its target, or 5 s pass; a
failed command flashes an alert. A key without a wallpaper, or whose wallpaper is no longer installed, flashes an
alert and sends nothing.
"""

from __future__ import annotations

from PIL import Image

from ....application.engine import Outcome
from ....application.watcher import EngineView
from ....domain import commands
from ....domain.errors import Superseded
from ...render import draw_wallpaper_key
from .. import presenter
from .base import ControlAction

PENDING_MS = 5000


class OpensWallpapers(ControlAction):
    """A control that opens a wallpaper on release and waits for config.json to confirm it."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._pending: tuple[str, int | None] | None = None  # (the wallpaper's folder, the target)

    def open(self, project_file: str, folder_id: str, monitor: int | None) -> None:
        self._pending = (folder_id, monitor)
        self.draw()
        self.later("pending", PENDING_MS, self._clear_pending)
        self.services.queue.submit(commands.open_wallpaper(project_file, monitor), self._done)

    def _done(self, outcome: Outcome) -> None:
        if outcome.ok or isinstance(outcome.error, Superseded):
            return
        self._pending = None
        self.show_alert()
        self.draw()

    def _clear_pending(self) -> None:
        self._pending = None
        self.draw()

    def on_view(self, view: EngineView) -> None:
        if self._pending is not None and view.current is not None and view.current.shows(*self._pending):
            self._pending = None


class WallpaperKey(OpensWallpapers):
    def on_key_up(self, payload: dict) -> None:
        self.take_settings(payload)
        config, view = self.config, self.view
        wallpaper = view.find(config.wallpaper)
        if wallpaper is None or not view.has_monitor(config.monitor):
            self.show_alert()
            self.draw()
            return
        self.open(wallpaper.project_file, wallpaper.folder_id, config.monitor)

    def picture(self) -> Image.Image:
        config, view = self.config, self.view
        preview = self.preview_of(view.find(config.wallpaper))
        return draw_wallpaper_key(presenter.favourite_picture(view, config, preview, self._pending is not None))
