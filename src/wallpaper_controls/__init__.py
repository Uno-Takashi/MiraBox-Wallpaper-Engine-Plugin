"""Wallpaper Engine controls: a MiraBox Stream Dock plugin, a command line and a Python library (Windows).

Layers (each imports only the ones before it): `domain` (the write gate of commands, wallpapers, the current
selection, monitors, volume steps; pure), `application` (ports, sending commands safely, the shared watcher, the
volume model), `adapters` (wallpaper_engine, audio, simulator, render, streamdock, cli). This module and `library`
wire them for library users; `main` wires the MiraBox Stream Dock plugin.

Unofficial: not affiliated with or endorsed by Wallpaper Engine or its developers, Valve or Steam, or MiraBox.
"""

from ._version import VERSION as __version__
from .domain import commands
from .domain.errors import (
    AudioUnavailable,
    CommandFailed,
    NotInstalled,
    NotRunning,
    UnsafeCommand,
    WallpaperControlsError,
)
from .domain.wallpapers import Wallpaper
from .library import SIMULATOR_ENV, Services, SimulatorSetting, engine, open_services

__all__ = [
    "SIMULATOR_ENV",
    "AudioUnavailable",
    "CommandFailed",
    "NotInstalled",
    "NotRunning",
    "Services",
    "SimulatorSetting",
    "UnsafeCommand",
    "Wallpaper",
    "WallpaperControlsError",
    "__version__",
    "commands",
    "engine",
    "open_services",
]
