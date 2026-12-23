"""The composition root of the MiraBox Stream Dock plugin: wires the concrete adapters into the application.

Stream Dock starts the plugin as:

WallpaperControls.exe -port <port> -pluginUUID <uuid> -registerEvent <event> -info <json>

Wallpaper Engine is this PC's, or the simulated one when WALLPAPER_CONTROLS_SIMULATOR=1 (see `library`); with a
value that is neither on nor off, the plugin logs it and does not start.
"""

from __future__ import annotations

import argparse
import os
import sys
import threading
from collections.abc import Callable, Sequence
from pathlib import Path
from time import sleep  # a name of this module: tests replace it here, not in the shared time module

from .adapters.streamdock.actions import Services as PluginServices
from .adapters.streamdock.actions import action_factory
from .adapters.streamdock.previews import PreviewStore
from .adapters.streamdock.runtime.logger import Logger
from .adapters.streamdock.runtime.plugin import Plugin
from .adapters.streamdock.runtime.timer import Timer
from .application.engine import CommandQueue
from .application.volume import VolumeMonitor
from .application.watcher import Watcher
from .library import Services, SimulatorSetting, engine, open_services

PLUGIN_FOLDER = "com.unotakashi.wallpaperengine.sdPlugin"


def start_thread(job: Callable[[], None]) -> None:
    threading.Thread(target=job, daemon=True).start()


def images_folder() -> Path:
    """static/img of the plugin folder: next to the exe when packaged, else in the repository."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "static" / "img"
    return Path(__file__).resolve().parents[2] / PLUGIN_FOLDER / "static" / "img"


def build_plugin(
    port: int,
    plugin_uuid: str,
    register_event: str,
    services: Services | None = None,
    connect: bool = True,
    images: Path | None = None,
) -> Plugin:
    """The plugin with everything wired: Wallpaper Engine -> engine, queue, watcher, volume -> controls -> runtime."""
    services = services or open_services()
    timer = Timer()
    watcher = Watcher(services.files, services.processes, timer, start_thread, Logger)
    volume = VolumeMonitor(
        services.audio, lambda: (watcher.view().running, watcher.view().folder), timer, start_thread, Logger
    )
    plugin_services = PluginServices(
        watcher=watcher,
        queue=CommandQueue(engine(services, Logger), start_thread, Logger),
        volume=volume,
        previews=PreviewStore(services.files, start_thread, Logger),
        images=images or images_folder(),
        timers=timer,
    )
    return Plugin(port, plugin_uuid, register_event, action_factory(plugin_services), connect=connect, timer=timer)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Wallpaper Engine Controls plugin for MiraBox Stream Dock")
    parser.add_argument("-port", type=int, required=True, help="Stream Dock's WebSocket port")
    parser.add_argument("-pluginUUID", required=True, help="the plugin's id for this session")
    parser.add_argument("-registerEvent", required=True, help="the event that registers the plugin")
    parser.add_argument("-info", required=True, help="Stream Dock and device information (JSON)")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None, startup_delay: float = 1.0) -> None:
    try:
        args = parse_args(argv)
    except SystemExit:
        Logger.error("not starting: Stream Dock's arguments are missing (-port, -pluginUUID, -registerEvent, -info)")
        raise
    Logger.info(f"plugin start (pid {os.getpid()})")
    sleep(startup_delay)  # as the SDK does: give Stream Dock a moment before connecting
    try:
        plugin = build_plugin(args.port, args.pluginUUID, args.registerEvent)
    except SimulatorSetting as e:
        Logger.error(f"not starting: {e}")
        raise SystemExit(2) from e
    plugin.stopped.wait()  # set by the runtime however the connection ends, even before this line runs
    Logger.info("plugin stopped")
