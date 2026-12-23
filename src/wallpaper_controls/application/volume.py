"""The volume knob's model: Wallpaper Engine's per-app volume in Windows.

While a volume knob is visible, the sessions are read every 0.5 s. A turn shows the new level at once (pending)
and writes it on a background task; while a write is in flight only the last requested level is kept. The
pending level is dropped when a read agrees, or after 2 s. Nothing is read or written while Wallpaper Engine is
not running.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, replace

from ..domain.errors import AudioUnavailable
from ..domain.volume import step
from .ports import AppVolume, Log, Scheduler, TaskRunner

INTERVAL = 0.5
SETTLE = 2.0

UNKNOWN, OK, NO_SOUND, NOT_RUNNING, UNAVAILABLE = "unknown", "ok", "no-sound", "not-running", "unavailable"


@dataclass(frozen=True)
class SoundView:
    status: str = UNKNOWN
    level: int | None = None
    muted: bool = False
    pending: int | None = None

    @property
    def shown_level(self) -> int | None:
        return self.pending if self.pending is not None else self.level


EngineState = Callable[[], tuple[bool | None, str]]  # (running, Wallpaper Engine's folder)
Subscriber = Callable[[SoundView], None]


class VolumeMonitor:
    KEY = "volume-monitor"

    def __init__(
        self,
        audio: AppVolume,
        engine_state: EngineState,
        scheduler: Scheduler,
        run_in_background: TaskRunner,
        log: Log,
        clock: Callable[[], float] = time.monotonic,
        interval: float = INTERVAL,
        settle: float = SETTLE,
    ):
        self.audio = audio
        self.engine_state = engine_state
        self.scheduler = scheduler
        self._run_in_background = run_in_background
        self.log = log
        self.clock = clock
        self.interval = interval
        self.settle = settle
        self._lock = threading.Lock()
        self._subscribers: dict[str, Subscriber] = {}
        self._view = SoundView()
        self._pending_since = 0.0
        self._target: int | None = None  # the level waiting to be written
        self._writing = False
        self._reading = False

    # --- subscribers ---
    def subscribe(self, key: str, callback: Subscriber) -> None:
        with self._lock:
            first = not self._subscribers
            self._subscribers[key] = callback
            view = self._view
        if first:
            self.scheduler.set_interval(self.KEY, self.interval * 1000, self._tick)
            self._tick()
        else:
            callback(view)

    def unsubscribe(self, key: str) -> None:
        with self._lock:
            last = self._subscribers.pop(key, None) is not None and not self._subscribers
        if last:
            self.scheduler.clear_interval(self.KEY)

    def view(self) -> SoundView:
        return self._view

    # --- reading ---
    def _tick(self) -> None:
        with self._lock:
            if self._reading:
                return
            self._reading = True
        self._run_in_background(self._read_once)

    def _read_once(self) -> None:
        try:
            self.poll()
        finally:
            with self._lock:
                self._reading = False

    def poll(self) -> SoundView:
        running, folder = self.engine_state()
        if running is False or not folder:
            return self._publish(SoundView(NOT_RUNNING))
        try:
            volume = self.audio.read(folder)
        except AudioUnavailable as e:
            self.log.warning(f"reading Wallpaper Engine's volume: {e}")
            return self._publish(SoundView(UNAVAILABLE))
        if volume is None:
            return self._publish(SoundView(NO_SOUND))
        pending = self._view.pending
        if pending is not None and (volume.level == pending or self.clock() - self._pending_since > self.settle):
            pending = None
        return self._publish(SoundView(OK, volume.level, volume.muted, pending))

    # --- changing ---
    def change(self, ticks: int) -> bool:
        """Turn the volume by `ticks` steps; False when nothing changes (no session, or at an end)."""
        view = self._view
        base = view.shown_level
        if view.status != OK or base is None:
            return False
        target = step(base, ticks)
        if target == base:
            return False
        self._pending_since = self.clock()
        self._publish(replace(view, pending=target))
        with self._lock:
            self._target = target
            start = not self._writing
            self._writing = True
        if start:
            self._run_in_background(self._write_levels)
        return True

    def _write_levels(self) -> None:
        while True:
            with self._lock:
                target, self._target = self._target, None
                if target is None:
                    self._writing = False
                    return
            _, folder = self.engine_state()
            try:
                self.audio.set_level(folder, target)
            except AudioUnavailable as e:
                self.log.warning(f"setting Wallpaper Engine's volume: {e}")

    def toggle_mute(self) -> bool:
        view = self._view
        if view.status != OK:
            return False
        muted = not view.muted
        self._publish(replace(view, muted=muted))
        _, folder = self.engine_state()

        def write() -> None:
            try:
                self.audio.set_muted(folder, muted)
            except AudioUnavailable as e:
                self.log.warning(f"muting Wallpaper Engine: {e}")

        self._run_in_background(write)
        return True

    def _publish(self, view: SoundView) -> SoundView:
        if view == self._view:
            return view
        self._view = view
        with self._lock:
            subscribers = list(self._subscribers.values())
        for callback in subscribers:
            try:
                callback(view)
            except Exception as e:
                self.log.error(f"the volume knob could not show the new level: {e!r}")
        return view
