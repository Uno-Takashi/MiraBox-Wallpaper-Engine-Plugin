"""The simulated Wallpaper Engine (see the package docstring)."""

from __future__ import annotations

import struct
import threading
import zlib
from collections.abc import Sequence
from dataclasses import dataclass, field

from ...application.ports import EngineProcess, Installation, RunResult
from ...domain.commands import GET, MUTE, OPEN, PAUSE, PLAY, UNMUTE
from ...domain.errors import AudioUnavailable
from ...domain.volume import Volume
from ...domain.wallpapers import BUNDLED, WORKSHOP, Wallpaper, folder_of, normalise_folder, wallpaper_key, workshop_id

SIM_FOLDER = r"C:\Simulated\steamapps\common\wallpaper_engine"
SIM_WORKSHOP = r"C:\Simulated\steamapps\workshop\content\431960"
EXE = SIM_FOLDER + r"\wallpaper64.exe"
PID = 4242

Colour = tuple[int, int, int]


def png_bytes(width: int, height: int, top: Colour, bottom: Colour, sun: Colour | None = None) -> bytes:
    """A small PNG: a vertical gradient with an optional disc, encoded here (no imaging library)."""
    rows = []
    for y in range(height):
        t = y / max(1, height - 1)
        base = tuple(round(a + (b - a) * t) for a, b in zip(top, bottom, strict=True))
        row = bytearray(b"\x00")
        for x in range(width):
            inside = sun is not None and (x - width * 0.68) ** 2 + (y - height * 0.32) ** 2 < (width * 0.12) ** 2
            row += bytes(sun if inside and sun is not None else base)
        rows.append(bytes(row))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(b"".join(rows)))
        + chunk(b"IEND", b"")
    )


@dataclass(frozen=True)
class _Sample:
    folder_name: str
    title: str
    kind: str
    source: str
    rating: str
    colours: tuple[Colour, Colour, Colour] | None  # top, bottom, sun; None = no preview


SAMPLES = (
    _Sample(
        "2000000001", "Aurora Peaks", "scene", WORKSHOP, "Everyone", ((30, 27, 75), (244, 114, 182), (253, 230, 138))
    ),
    _Sample("2000000002", "Tidal Glow", "video", WORKSHOP, "Everyone", ((4, 47, 46), (103, 232, 249), (236, 254, 255))),
    _Sample("2000000003", "Night Market", "web", WORKSHOP, "Everyone", ((15, 23, 42), (126, 34, 206), (240, 171, 252))),
    _Sample("2000000004", "Midnight Bloom", "scene", WORKSHOP, "Questionable", ((20, 10, 30), (120, 40, 90), None)),
    _Sample("2000000005", "Untitled web wallpaper", "web", WORKSHOP, "Everyone", None),
    _Sample(
        "2000000006", "夜の街 Night City", "scene", WORKSHOP, "Everyone", ((10, 10, 40), (60, 20, 120), (255, 200, 80))
    ),
    _Sample("aurora_default", "Built-in Lines", "scene", BUNDLED, "", ((0, 0, 0), (40, 40, 60), None)),
)


def _wallpaper(sample: _Sample) -> Wallpaper:
    root = SIM_WORKSHOP if sample.source == WORKSHOP else SIM_FOLDER + r"\projects\defaultprojects"
    folder = f"{root}\\{sample.folder_name}"
    return Wallpaper(
        key=wallpaper_key(sample.source, sample.folder_name),
        title=sample.title,
        kind=sample.kind,
        source=sample.source,
        folder=folder,
        project_file=folder + r"\project.json",
        preview_file=folder + r"\preview.png" if sample.colours else "",
        rating=sample.rating,
        workshop_id=workshop_id(sample.source, sample.folder_name),
    )


@dataclass
class Simulation:
    running: bool = True
    installed: bool = True
    has_sound: bool = True
    volume: Volume = Volume(40, False)
    paused: bool = False
    muted: bool = False
    wallpapers: tuple[Wallpaper, ...] = field(default_factory=lambda: tuple(_wallpaper(s) for s in SAMPLES))
    current: dict[int, str] = field(default_factory=dict)
    commands: list[list[str]] = field(default_factory=list)
    stamp: int = 1

    def __post_init__(self) -> None:
        self._lock = threading.Lock()
        if not self.current:
            first = self.wallpapers[0].folder
            self.current = {0: first, 1: first}
        self._previews = {
            w.key: png_bytes(96, 96, *s.colours) for w, s in zip(self.wallpapers, SAMPLES, strict=False) if s.colours
        }
        self.files = SimulatedFiles(self)
        self.processes = SimulatedProcesses(self)
        self.runner = SimulatedRunner(self)
        self.audio = SimulatedAudio(self)

    def installation(self) -> Installation | None:
        return Installation(SIM_FOLDER, SIM_WORKSHOP, SIM_FOLDER + r"\config.json") if self.installed else None

    def config(self) -> dict:
        selected = {f"Monitor{m}": {"file": folder + r"\scene.pkg"} for m, folder in sorted(self.current.items())}
        return {"WsiAccount": {}, "simulated": {"general": {"wallpaperconfig": {"selectedwallpapers": selected}}}}

    def execute(self, arguments: Sequence[str]) -> RunResult:
        with self._lock:
            self.commands.append(list(arguments))
            args = list(arguments[1:])
            verb = args[1] if len(args) > 1 and args[0] == "-control" else ""
            options = dict(zip(args[2::2], args[3::2], strict=False))
            monitor = int(options["-monitor"]) if "-monitor" in options else None
            if verb in (PAUSE, PLAY):
                self.paused = verb == PAUSE
            elif verb in (MUTE, UNMUTE):
                self.muted = verb == MUTE
            elif verb == OPEN:
                folder = folder_of(options.get("-file", ""))
                match = next((w.folder for w in self.wallpapers if w.folder_id == folder), None)
                if match is None:
                    return RunResult(1, "")
                for m in [monitor] if monitor is not None else list(self.current):
                    self.current[m] = match
                self.stamp += 1
            elif verb == GET:
                folder = self.current.get(monitor if monitor is not None else 0)
                return RunResult(0, (folder + "\\scene.pkg\n") if folder else "")
            else:
                return RunResult(1, "")
            return RunResult(0, "")


class SimulatedProcesses:
    def __init__(self, sim: Simulation):
        self.sim = sim

    def find_engine(self) -> EngineProcess | None:
        return EngineProcess(PID, EXE, 1.0) if self.sim.running else None

    def still_running(self, process: EngineProcess) -> bool:
        return self.sim.running and process == EngineProcess(PID, EXE, 1.0)

    def executable(self, pid: int) -> str | None:
        return EXE if pid == PID and self.sim.running else None


class SimulatedRunner:
    def __init__(self, sim: Simulation):
        self.sim = sim

    def run(self, arguments: Sequence[str], timeout: float) -> RunResult:
        if normalise_folder(arguments[0]) != normalise_folder(EXE):
            return RunResult(1, "")
        return self.sim.execute(arguments)


class SimulatedFiles:
    def __init__(self, sim: Simulation):
        self.sim = sim

    def locate(self, folder: str = "") -> Installation | None:
        return self.sim.installation()

    def config_stamp(self, installation: Installation) -> float | None:
        return float(self.sim.stamp)

    def read_config(self, installation: Installation) -> dict | None:
        return self.sim.config()

    def scan(self, installation: Installation) -> list[Wallpaper]:
        return list(self.sim.wallpapers)

    def preview_stamp(self, wallpaper: Wallpaper) -> float | None:
        return 1.0 if wallpaper.key in self.sim._previews else None

    def read_preview(self, wallpaper: Wallpaper) -> bytes | None:
        return self.sim._previews.get(wallpaper.key)


class SimulatedAudio:
    def __init__(self, sim: Simulation):
        self.sim = sim

    def _session(self, folder: str) -> bool:
        if normalise_folder(folder) != normalise_folder(SIM_FOLDER):
            return False
        return self.sim.running and self.sim.has_sound

    def read(self, folder: str) -> Volume | None:
        return self.sim.volume if self._session(folder) else None

    def set_level(self, folder: str, level: int) -> None:
        if self._session(folder):
            self.sim.volume = Volume(level, self.sim.volume.muted)

    def set_muted(self, folder: str, muted: bool) -> None:
        if self._session(folder):
            self.sim.volume = Volume(self.sim.volume.level, muted)


__all__ = ["AudioUnavailable"]
