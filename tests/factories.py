"""A fake MiraBox Stream Dock side for the controls: the plugin object, its socket and the services, all in memory."""

from __future__ import annotations

import base64
import io
import json
from pathlib import Path

from PIL import Image

from tests.application.fakes import FakeAudio, FakeFiles, FakeLog, FakeProcesses, FakeRunner, FakeScheduler, inline
from wallpaper_controls.adapters.simulator import png_bytes
from wallpaper_controls.adapters.streamdock.actions import PREFIX, Services, action_factory
from wallpaper_controls.adapters.streamdock.previews import PreviewStore
from wallpaper_controls.application.engine import CommandQueue, Engine
from wallpaper_controls.application.volume import VolumeMonitor
from wallpaper_controls.application.watcher import Watcher

IMAGES = Path(__file__).resolve().parents[1] / "com.unotakashi.wallpaperengine.sdPlugin" / "static" / "img"
PREVIEW = png_bytes(64, 64, (30, 27, 75), (244, 114, 182), (253, 230, 138))


class Socket:
    def __init__(self):
        self.sent: list[dict] = []

    def send(self, text: str) -> None:
        self.sent.append(json.loads(text))

    def events(self, name: str, context: str | None = None) -> list[dict]:
        return [m for m in self.sent if m["event"] == name and (context is None or m.get("context") == context)]

    def last_image(self, context: str) -> Image.Image:
        url = self.events("setImage", context)[-1]["payload"]["image"]
        return Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1])))


class Timers(FakeScheduler):
    """set_interval / clear_interval (the watcher) and set_timeout (the controls), fired by hand."""

    def __init__(self):
        super().__init__()
        self.timeouts: dict[str, tuple[float, object]] = {}

    def set_timeout(self, key, delay_ms, callback):
        self.timeouts[key] = (delay_ms, callback)

    def fire_timeout(self, key):
        _, callback = self.timeouts.pop(key)
        callback()


class Rig:
    """Everything a control needs, with fakes: Wallpaper Engine's files and process, the runner, the audio."""

    def __init__(self, wallpapers=(), selected=None, running=True, previews=True):
        self.files = FakeFiles(wallpapers, selected)
        if previews:
            for w in wallpapers:
                if w.preview_file:
                    self.files.previews[w.key] = PREVIEW
        self.processes = FakeProcesses(running)
        self.runner = FakeRunner()
        self.audio = FakeAudio()
        self.log = FakeLog()
        self.timers = Timers()
        self.watcher = Watcher(self.files, self.processes, self.timers, inline, self.log)
        self.queue = CommandQueue(Engine(self.processes, self.runner, self.log), inline, self.log)
        self.volume = VolumeMonitor(
            self.audio, lambda: (self.watcher.view().running, self.watcher.view().folder), self.timers, inline, self.log
        )
        self.services = Services(self.watcher, self.queue, self.volume, PreviewStore(self.files, inline, self.log),
                                 IMAGES, self.timers)  # fmt: skip
        self.socket = Socket()
        self.timer = self.timers
        self.ws = self.socket
        self.create = action_factory(self.services)

    def place(self, kind: str, settings: dict | None = None, controller: str = "Keypad", context: str | None = None):
        action = self.create(PREFIX + kind, context or f"{kind}-{controller.lower()}", settings or {}, self)
        action.controller = controller
        action.on_appeared()
        return action

    def poll(self):
        self.timers.fire(Watcher.KEY)
