"""Pause, Play, Mute and Unmute (US1, US5): stateless keys that send one command each on release.

Wallpaper Engine cannot report whether it is paused or muted (and pauses itself under fullscreen windows), so each
key always shows its own icon: a dashed ring while the command runs, a check for 1.5 s once it was sent, and the
icon dimmed with "NOT RUNNING" when Wallpaper Engine is not running (then nothing is sent and the key flashes an
alert). A key that is held sends nothing until it is released.
"""

from __future__ import annotations

from PIL import Image

from ....application.engine import Outcome
from ....application.watcher import EngineView
from ....domain import commands
from ....domain.errors import NotRunning, Superseded
from ...render import draw_command_key
from .. import presenter
from .base import ControlAction

VERBS = {"pause": commands.pause, "play": commands.play, "mute": commands.mute, "unmute": commands.unmute}
SENT_MS = 1500


class CommandKey(ControlAction):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._pending = False
        self._sent = False
        self._refused = False  # Wallpaper Engine was not running at the last release

    def on_key_up(self, payload: dict) -> None:
        self.take_settings(payload)
        self._pending, self._sent = True, False
        self.draw()
        self.services.queue.submit(VERBS[self.kind](), self._done)

    def _done(self, outcome: Outcome) -> None:
        self._pending = False
        if outcome.ok:
            self._sent, self._refused = True, False
            self.later("sent", SENT_MS, self._clear_sent)
        elif not isinstance(outcome.error, Superseded):
            self._refused = isinstance(outcome.error, NotRunning)
            self.show_alert()
        self.draw()

    def _clear_sent(self) -> None:
        self._sent = False
        self.draw()

    def on_view(self, view: EngineView) -> None:
        if view.running:
            self._refused = False

    def picture(self) -> Image.Image:
        p = presenter.command_picture(
            self.kind, self.config, self.services.images, self.view.running, self._sent, self._pending, self._refused
        )
        return draw_command_key(p)
