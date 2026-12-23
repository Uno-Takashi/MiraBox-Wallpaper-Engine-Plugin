"""The browser knob's selection: a position in the library that stops at the first and the last wallpaper."""

from __future__ import annotations

from collections.abc import Sequence


def step(index: int, count: int, ticks: int) -> int:
    if count <= 0:
        return 0
    return max(0, min(count - 1, index + ticks))


def position(index: int, count: int) -> str:
    return f"{index + 1}/{count}" if count > 0 else "0/0"


def index_of(keys: Sequence[str], key: str) -> int:
    return keys.index(key) if key in keys else 0
