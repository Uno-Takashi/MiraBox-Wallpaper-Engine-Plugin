"""Decoded previews for the controls, loaded on a background task and kept for the most recent wallpapers.

`get` never reads a file on the caller's thread (the WebSocket thread, while a knob turns): a preview not loaded
yet is "loading" and the caller is called back once it is there. At most `capacity` previews are kept (each at most
352 px); a wallpaper whose preview cannot be read or decoded is "none".
"""

from __future__ import annotations

import threading
from collections import OrderedDict
from collections.abc import Callable, Iterable
from typing import Any

from ...application.ports import EngineFiles, Log, TaskRunner
from ...domain.wallpapers import Wallpaper
from ..render import decode_preview

LOADING, READY, NONE = "loading", "ready", "none"
Ready = Callable[[], None]


class PreviewStore:
    def __init__(
        self,
        files: EngineFiles,
        run_in_background: TaskRunner,
        log: Log,
        decode: Callable[[bytes | None], Any] = decode_preview,
        capacity: int = 96,
    ):
        self.files = files
        self._run_in_background = run_in_background
        self.log = log
        self.decode = decode
        self.capacity = capacity
        self._lock = threading.Lock()
        self._cache: OrderedDict[tuple[str, str], Any] = OrderedDict()
        self._loading: dict[tuple[str, str], list[Ready]] = {}

    def get(self, wallpaper: Wallpaper | None, ready: Ready | None = None) -> tuple[str, Any]:
        """(READY, image), (LOADING, None) or (NONE, None)."""
        if wallpaper is None or not wallpaper.preview_file:
            return NONE, None
        key = (wallpaper.key, wallpaper.preview_file)
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                image = self._cache[key]
                return (READY, image) if image is not None else (NONE, None)
            waiting = self._loading.get(key)
            if waiting is not None:
                if ready is not None:
                    waiting.append(ready)
                return LOADING, None
            self._loading[key] = [ready] if ready is not None else []
        self._run_in_background(lambda: self._load(wallpaper, key))
        with self._lock:  # a runner that ran the job at once has filled the cache already
            if key in self._cache:
                image = self._cache[key]
                return (READY, image) if image is not None else (NONE, None)
        return LOADING, None

    def prefetch(self, wallpapers: Iterable[Wallpaper]) -> None:
        for wallpaper in wallpapers:
            self.get(wallpaper)

    def _load(self, wallpaper: Wallpaper, key: tuple[str, str]) -> None:
        try:
            image = self.decode(self.files.read_preview(wallpaper))
        except Exception as e:  # an unreadable preview is shown as the placeholder
            self.log.warning(f"preview of {wallpaper.key}: {e!r}")
            image = None
        with self._lock:
            self._cache[key] = image
            self._cache.move_to_end(key)
            while len(self._cache) > self.capacity:
                self._cache.popitem(last=False)
            callbacks = self._loading.pop(key, [])
        for callback in callbacks:
            try:
                callback()
            except Exception as e:
                self.log.error(f"redrawing after a preview loaded: {e!r}")
