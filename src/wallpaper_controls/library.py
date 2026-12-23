"""The library facade: Wallpaper Engine on this PC (or the simulated one), wired for the command line, the plugin and
Python users.

    from wallpaper_controls import open_services, engine, commands

    services = open_services()                 # this PC (or WALLPAPER_CONTROLS_SIMULATOR's simulation)
    installation = services.files.locate()     # Wallpaper Engine's folder, found through Steam
    papers = services.files.scan(installation)
    engine(services).send(commands.pause())    # only when Wallpaper Engine runs; never starts it

WALLPAPER_CONTROLS_SIMULATOR: "1" (or on, true) for the simulated Wallpaper Engine, "" or "0" (off, false) for this
PC; anything else is refused (SimulatorSetting), so a typo cannot reach the real Wallpaper Engine by accident.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .adapters.audio.unsupported import UnsupportedAppVolume
from .adapters.audio.windows import WindowsAppVolume
from .adapters.simulator import Simulation
from .adapters.wallpaper_engine.files import LocalFiles
from .adapters.wallpaper_engine.processes import PsutilProcesses
from .adapters.wallpaper_engine.runner import SubprocessRunner
from .application.engine import Engine
from .application.ports import AppVolume, CommandRunner, EngineFiles, Log, Processes

SIMULATOR_ENV = "WALLPAPER_CONTROLS_SIMULATOR"
_ON = ("1", "on", "true", "yes")
_OFF = ("", "0", "off", "false", "no")


class SimulatorSetting(ValueError):
    """WALLPAPER_CONTROLS_SIMULATOR holds something other than on or off."""


@dataclass(frozen=True)
class Services:
    files: EngineFiles
    processes: Processes
    runner: CommandRunner
    audio: AppVolume
    simulation: Any = None  # the Simulation when simulated


def simulator_requested(environ: Mapping[str, str] | None = None) -> bool:
    value = (os.environ if environ is None else environ).get(SIMULATOR_ENV, "").strip().lower()
    if value in _ON:
        return True
    if value in _OFF:
        return False
    raise SimulatorSetting(f"{SIMULATOR_ENV}={value!r}: use 1 for the simulator or 0 for this PC")


def open_services(simulator: bool | None = None, platform: str = sys.platform) -> Services:
    if simulator is None:
        simulator = simulator_requested()
    if simulator:
        sim = Simulation()
        return Services(sim.files, sim.processes, sim.runner, sim.audio, sim)
    processes = PsutilProcesses()
    audio: AppVolume = WindowsAppVolume(processes.executable) if platform == "win32" else UnsupportedAppVolume()
    return Services(LocalFiles(), processes, SubprocessRunner(), audio)


def engine(services: Services, log: Log | None = None) -> Engine:
    return Engine(services.processes, services.runner, log)
