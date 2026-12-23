"""Watching Wallpaper Engine for the controls: one poller shared by every visible control.

Every 1.5 s while at least one control is subscribed: is Wallpaper Engine running, did config.json change (by
its modification time; only then is it read again), and every 60 s the installed wallpapers are scanned again.
A new `EngineView` goes to every subscriber when anything changed. A config.json that cannot be read (Wallpaper
Engine may be writing it) keeps the last selection for two more polls, then the selection becomes unknown.
Polls run on a background task and never overlap.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from ..domain.current import CurrentWallpapers, parse_config
from ..domain.wallpapers import Wallpaper, find, find_by_folder, sorted_library
from .ports import EngineFiles, Installation, Log, Processes, Scheduler, TaskRunner

INTERVAL = 1.5
RESCAN = 60.0
FAILED_READS_KEPT = 2
_NEVER = object()


@dataclass(frozen=True)
class EngineView:
    installed: bool = False
    running: bool | None = None  # None: not checked yet
    current: CurrentWallpapers | None = None
    library: tuple[Wallpaper, ...] = ()
    scanned: bool = False
    folder: str = ""  # Wallpaper Engine's folder, "" when not found

    def monitors(self) -> tuple[int, ...]:
        return self.current.monitors() if self.current is not None else ()

    def find(self, key: str) -> Wallpaper | None:
        return find(self.library, key)

    def known(self, monitor: int) -> bool:
        return self.current is not None and self.current.folder(monitor) is not None

    def has_monitor(self, monitor: int | None) -> bool:
        """Whether a target still exists: all monitors always; a monitor number when config.json lists it (or when
        the selection is unknown, so it cannot tell)."""
        return monitor is None or self.current is None or monitor in self.current.folders

    def on_monitor(self, monitor: int) -> Wallpaper | None:
        return find_by_folder(self.library, self.current.folder(monitor)) if self.current is not None else None


Subscriber = Callable[[EngineView], None]


class Watcher:
    KEY = "engine-watcher"

    def __init__(
        self,
        files: EngineFiles,
        processes: Processes,
        scheduler: Scheduler,
        run_in_background: TaskRunner,
        log: Log,
        clock: Callable[[], float] = time.monotonic,
        interval: float = INTERVAL,
        rescan: float = RESCAN,
    ):
        self.files = files
        self.processes = processes
        self.scheduler = scheduler
        self._run_in_background = run_in_background
        self.log = log
        self.clock = clock
        self.interval = interval
        self.rescan = rescan
        self._lock = threading.Lock()
        self._subscribers: dict[str, Subscriber] = {}
        self._view = EngineView()
        self._polling = False
        # the poll's own state (one poll at a time):
        self._folder = ""
        self._installation: Installation | None = None
        self._located_for: object = _NEVER
        self._stamp: object = _NEVER
        self._failed_reads = 0
        self._scanned_at: float | None = None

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
            had = self._subscribers.pop(key, None) is not None
            last = had and not self._subscribers
        if last:
            self.scheduler.clear_interval(self.KEY)

    def view(self) -> EngineView:
        return self._view

    # --- requests ---
    def set_folder(self, folder: str) -> None:
        """The `folder` setting of the controls ("" = find Wallpaper Engine through Steam)."""
        folder = folder.strip()
        if folder != self._folder:
            self._folder = folder
            self._tick()

    def refresh(self) -> None:
        """Read everything again at the next poll (the property inspector's refresh button)."""
        self._scanned_at = None
        self._stamp = _NEVER
        self._tick()

    # --- polling ---
    def _tick(self) -> None:
        with self._lock:
            if self._polling:
                return
            self._polling = True
        self._run_in_background(self._poll_once)

    def _poll_once(self) -> None:
        try:
            self.poll()
        except Exception as e:  # the next poll tries again
            self.log.error(f"watching Wallpaper Engine: {e!r}")
        finally:
            with self._lock:
                self._polling = False

    def _locate(self) -> Installation | None:
        if self._installation is None or self._located_for != self._folder:
            self._located_for = self._folder
            self._installation = self.files.locate(self._folder)
            self._stamp, self._scanned_at, self._failed_reads = _NEVER, None, 0
        return self._installation

    def _running(self) -> bool | None:
        try:
            return self.processes.find_engine() is not None
        except Exception as e:
            self.log.error(f"looking for Wallpaper Engine's process: {e!r}")
            return self._view.running

    def _current(self, installation: Installation, previous: CurrentWallpapers | None) -> CurrentWallpapers | None:
        stamp = self.files.config_stamp(installation)
        if stamp == self._stamp:
            return previous
        data = self.files.read_config(installation) if stamp is not None else None
        if data is None and stamp is not None:
            self._failed_reads += 1
            if self._failed_reads <= FAILED_READS_KEPT:
                return previous  # read again at the next poll (the stamp is not remembered)
            self._stamp = stamp
            return None
        self._stamp, self._failed_reads = stamp, 0
        return parse_config(data) if data is not None else None

    def poll(self) -> EngineView:
        """One polling round; publishes the new view when it changed."""
        installation = self._locate()
        running = self._running()
        previous = self._view
        if installation is None:
            view = EngineView(installed=False, running=running)
        else:
            current = self._current(installation, previous.current)
            library, scanned = previous.library, previous.scanned
            now = self.clock()
            if self._scanned_at is None or now - self._scanned_at >= self.rescan:
                self._scanned_at = now  # a failing scan waits for the next rescan, not the next poll
                try:
                    library, scanned = sorted_library(self.files.scan(installation)), True
                except Exception as e:  # keep the last library; the rest of the view is still published
                    self.log.error(f"reading the installed wallpapers: {e!r}")
            view = EngineView(True, running, current, library, scanned, installation.folder)
        if view != previous:
            self._view = view
            self._publish(view)
        return view

    def _publish(self, view: EngineView) -> None:
        with self._lock:
            subscribers = list(self._subscribers.values())
        for callback in subscribers:
            try:
                callback(view)
            except Exception as e:
                self.log.error(f"a control could not show the new state: {e!r}")
