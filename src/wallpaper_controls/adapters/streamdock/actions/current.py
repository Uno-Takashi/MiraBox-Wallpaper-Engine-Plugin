"""The current wallpaper (US4), on a key or a knob: what a monitor shows. Read-only towards Wallpaper Engine.

A key release or a knob press opens the wallpaper's Workshop page in the browser (Stream Dock's openUrl, upstream);
a wallpaper that is not a Workshop item, or an unknown one, flashes an alert. On a knob, a turn switches the
monitor shown and saves it (`monitor`).
"""

from __future__ import annotations

from PIL import Image

from ....domain import monitors
from ...render import draw_wallpaper_key, draw_wallpaper_knob
from .. import presenter
from .base import ControlAction


class CurrentWallpaper(ControlAction):
    def _open_page(self) -> None:
        wallpaper = presenter.wallpaper_on(self.view, self.config)
        url = wallpaper.workshop_url if wallpaper is not None else None
        if url:
            self.open_url(url)
        else:
            self.show_alert()

    def on_key_up(self, payload: dict) -> None:
        self.take_settings(payload)
        self._open_page()

    # Dial events carry Stream Dock's copy of the settings, which can lag behind the monitor saved a moment ago.
    def on_dial_up(self, payload: dict) -> None:
        self._open_page()

    def on_dial_rotate(self, payload: dict) -> None:
        ticks = int(payload.get("ticks") or 0)
        current = self.config.monitor if self.config.monitor is not None else 0
        new = monitors.step(current, self.view.monitors() or (0,), ticks) if ticks else current
        if new != current:
            self.save(monitor=str(new))
            self.draw()

    def picture(self) -> Image.Image:
        config, view = self.config, self.view
        preview = self.preview_of(presenter.wallpaper_on(view, config))
        if self.on_knob:
            return draw_wallpaper_knob(presenter.current_knob_picture(view, config, preview))
        return draw_wallpaper_key(presenter.current_key_picture(view, config, preview))
