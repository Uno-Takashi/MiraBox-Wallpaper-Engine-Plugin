"""The `AppVolume` port on Windows: Wallpaper Engine's audio sessions in Core Audio (contracts/windows-audio.md).

A session belongs to Wallpaper Engine when the executable of its process lies inside Wallpaper Engine's folder
(wallpaper64.exe and any helper it starts from there). Reading takes the first such session; a change goes to all
of them. Every COM call runs on one worker thread of its own (COM initialised there once, multithreaded
apartment). The COM interfaces come from `windows_api` (comtypes, static definitions), loaded by the worker on its
first call; `load_api` can be replaced, which is how the tests run this module with fake COM objects anywhere.
The matched sessions are kept for `ttl` seconds and dropped when a call on them fails.
"""

from __future__ import annotations

import queue
import threading
import time
from collections.abc import Callable
from typing import Any

from ...domain.errors import AudioUnavailable
from ...domain.volume import Volume, level_of, scalar_of
from ...domain.wallpapers import normalise_folder


def load_api() -> Any:
    """The comtypes binding (imports comtypes: call it on the worker thread only)."""
    from . import windows_api

    windows_api.initialize_thread()
    return windows_api


def inside(path: str | None, folder: str) -> bool:
    if not path or not folder:
        return False
    return normalise_folder(path).startswith(normalise_folder(folder) + "/")


class WindowsAppVolume:
    def __init__(
        self,
        executable_of: Callable[[int], str | None],
        load_api: Callable[[], Any] = load_api,
        timeout: float = 5.0,
        ttl: float = 2.0,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.executable_of = executable_of
        self._load_api = load_api
        self.timeout = timeout
        self.ttl = ttl
        self.clock = clock
        self._jobs: queue.Queue = queue.Queue()
        self._start_lock = threading.Lock()
        self._thread: threading.Thread | None = None
        # worker thread only:
        self._api: Any = None
        self._enumerator: Any = None
        self._load_error: Exception | None = None
        self._matched: tuple[float, str, list[Any]] | None = None

    # --- the worker thread ---
    def _work(self) -> None:
        try:
            self._api = self._load_api()
            self._enumerator = self._api.create_enumerator()
        except ImportError as e:
            self._load_error = AudioUnavailable(f"audio binding missing: {e}")
        except Exception as e:
            self._load_error = AudioUnavailable(f"Core Audio is not available: {e}")
        while True:
            job, done, box = self._jobs.get()
            try:
                if self._load_error is not None:
                    raise self._load_error
                box.append((True, job()))
            except Exception as e:
                box.append((False, e))
            done.set()

    def _call[T](self, job: Callable[[], T], what: str) -> T:
        with self._start_lock:
            if self._thread is None:
                self._thread = threading.Thread(target=self._work, name="core-audio", daemon=True)
                self._thread.start()
        done, box = threading.Event(), []
        self._jobs.put((job, done, box))
        if not done.wait(self.timeout):
            raise AudioUnavailable(f"{what}: Core Audio did not answer in {self.timeout:g} s")
        ok, value = box[0]
        if ok:
            return value
        if isinstance(value, AudioUnavailable):
            raise value
        raise AudioUnavailable(f"{what}: {value}") from value

    def _sessions(self, folder: str) -> list[Any]:
        now = self.clock()
        if self._matched is not None and self._matched[1] == folder and now - self._matched[0] < self.ttl:
            return self._matched[2]
        matched = [
            volume
            for pid, volume in self._api.sessions(self._enumerator)
            if pid and inside(self.executable_of(pid), folder)
        ]
        self._matched = (now, folder, matched)
        return matched

    def _on_sessions[T](self, folder: str, job: Callable[[list[Any]], T]) -> T:
        try:
            return job(self._sessions(folder))
        except Exception:
            self._matched = None
            raise

    # --- the port ---
    def read(self, folder: str) -> Volume | None:
        def job(sessions: list[Any]) -> Volume | None:
            if not sessions:
                return None
            first = sessions[0]
            return Volume(level_of(first.GetMasterVolume()), bool(first.GetMute()))

        return self._call(lambda: self._on_sessions(folder, job), "reading Wallpaper Engine's volume")

    def set_level(self, folder: str, level: int) -> None:
        scalar = scalar_of(level)

        def job(sessions: list[Any]) -> None:
            for session in sessions:
                session.SetMasterVolume(scalar, None)

        self._call(lambda: self._on_sessions(folder, job), "setting Wallpaper Engine's volume")

    def set_muted(self, folder: str, muted: bool) -> None:
        def job(sessions: list[Any]) -> None:
            for session in sessions:
                session.SetMute(1 if muted else 0, None)

        self._call(lambda: self._on_sessions(folder, job), "muting Wallpaper Engine")
