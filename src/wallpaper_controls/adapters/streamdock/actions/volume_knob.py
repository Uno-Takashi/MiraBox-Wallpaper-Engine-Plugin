"""The wallpaper volume knob (US8): Wallpaper Engine's own volume in Windows, never the system volume.

A turn changes the level by 5 per tick (shown at once, written coalesced) and stops at 0 and 100; a press (knob
release) mutes or unmutes Wallpaper Engine's sessions. With no session, or Wallpaper Engine not running, a turn or
a press flashes an alert and changes nothing.
"""

from __future__ import annotations

from PIL import Image

from ....application.volume import OK, SoundView
from ...render import draw_volume_knob
from .. import presenter
from .base import ControlAction


class VolumeKnob(ControlAction):
    def on_appeared(self) -> None:
        super().on_appeared()
        self.services.volume.subscribe(self.context, self._on_sound)

    def leave(self) -> None:
        self.services.volume.unsubscribe(self.context)

    def _on_sound(self, sound: SoundView) -> None:
        self.draw()

    def on_dial_rotate(self, payload: dict) -> None:
        ticks = int(payload.get("ticks") or 0)
        if ticks and not self.services.volume.change(ticks) and self.services.volume.view().status != OK:
            self.show_alert()

    def on_dial_up(self, payload: dict) -> None:
        if not self.services.volume.toggle_mute():
            self.show_alert()

    def picture(self) -> Image.Image:
        return draw_volume_knob(presenter.volume_picture(self.services.volume.view(), self.config))
