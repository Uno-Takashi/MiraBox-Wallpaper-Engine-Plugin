"""Monitor targets: Wallpaper Engine's monitor numbers (0-based, shown 1-based), or None for all monitors."""

from __future__ import annotations

from collections.abc import Sequence

from .commands import MAX_MONITOR


def badge(monitor: int | None) -> str:
    return "ALL" if monitor is None else str(monitor + 1)


def label(monitor: int | None) -> str:
    return "All monitors" if monitor is None else f"Monitor {monitor + 1}"


def parse_setting(value: object, allow_all: bool, default: int | None) -> int | None:
    """A saved monitor setting: "" means all monitors (where allowed); anything odd means `default`."""
    if value is None or value == "":
        return None if allow_all else default
    if isinstance(value, bool):
        return default
    try:
        number = int(str(value).strip())
    except ValueError:
        return default
    return number if 0 <= number <= MAX_MONITOR else default


def cycle(current: int | None, monitors: Sequence[int]) -> int | None:
    """The next target after `current`: all, then each monitor, then all again."""
    order: list[int | None] = [None, *monitors]
    if current not in order:
        return None
    return order[(order.index(current) + 1) % len(order)]


def step(current: int, monitors: Sequence[int], ticks: int) -> int:
    """The monitor `ticks` places from `current` in `monitors`, stopping at the first and the last."""
    if not monitors:
        return 0
    if current not in monitors:
        return monitors[0]  # the saved monitor is gone: start again at the first
    index = monitors.index(current)
    return monitors[max(0, min(len(monitors) - 1, index + ticks))]
