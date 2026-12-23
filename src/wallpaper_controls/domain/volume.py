"""Wallpaper Engine's per-app volume in Windows: levels 0 to 100, knob steps of 5 that stop at the ends."""

from __future__ import annotations

from dataclasses import dataclass

STEP = 5


@dataclass(frozen=True)
class Volume:
    level: int
    muted: bool


def clamp(level: int) -> int:
    return max(0, min(100, level))


def step(level: int, ticks: int) -> int:
    return clamp(level + ticks * STEP)


def level_of(scalar: float) -> int:
    return clamp(round(scalar * 100))


def scalar_of(level: int) -> float:
    return clamp(level) / 100
