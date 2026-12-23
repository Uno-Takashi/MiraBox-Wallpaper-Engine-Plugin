"""The wallpaper browser knob (US3): turn through the installed wallpapers, press to open the one shown.

A turn moves the selection by its ticks, stops at the first and the last wallpaper, saves it (`selected`) and sends
nothing to Wallpaper Engine (loading a wallpaper costs GPU time); the neighbours' previews are loaded ahead. A
press (knob release) opens the selection on the target monitor. A tap on the screen above the knob (upstream:
touchTap) switches the target: all monitors, then each monitor.
"""

from __future__ import annotations

from PIL import Image

from ....domain import browse, monitors
from ...render import draw_wallpaper_knob
from .. import presenter
from .wallpaper_key import OpensWallpapers

AHEAD = 3


class BrowserKnob(OpensWallpapers):
    def _selection(self):
        view = self.view
        if not view.library:
            return None, 0
        index = presenter.browser_index(view, self.config)
        return view.library[index], index

    # Dial events carry Stream Dock's copy of the settings, which can lag behind the selection saved a moment ago:
    # the knob keeps its own (willAppear, didReceiveSettings and its setSettings).
    def on_dial_rotate(self, payload: dict) -> None:
        ticks = int(payload.get("ticks") or 0)
        library = self.view.library
        if not ticks or not library:
            return
        _, index = self._selection()
        new = browse.step(index, len(library), ticks)
        if new != index:
            self.save(selected=library[new].key)
            ahead = library[max(0, new - AHEAD) : new + AHEAD + 1]
            self.services.previews.prefetch(w for w in ahead if w.everyone or self.config.previews_all)
            self.draw()

    def on_dial_up(self, payload: dict) -> None:
        wallpaper, _ = self._selection()
        if wallpaper is None or not self.view.has_monitor(self.config.monitor):
            self.show_alert()
            return
        self.open(wallpaper.project_file, wallpaper.folder_id, self.config.monitor)

    def on_touch_tap(self, payload: dict) -> None:
        target = monitors.cycle(self.config.monitor, self.view.monitors())
        self.save(monitor="" if target is None else str(target))
        self.draw()

    def picture(self) -> Image.Image:
        config, view = self.config, self.view
        wallpaper, _ = self._selection()
        preview = self.preview_of(wallpaper)
        return draw_wallpaper_knob(presenter.browser_picture(view, config, preview, self._pending is not None))
