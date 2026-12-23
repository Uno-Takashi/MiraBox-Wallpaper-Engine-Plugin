"""In-memory fakes of the application's ports, shared by the application, Stream Dock and command-line tests."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from wallpaper_controls.application.ports import EngineProcess, Installation, RunResult
from wallpaper_controls.domain.errors import AudioUnavailable, CommandFailed
from wallpaper_controls.domain.volume import Volume
from wallpaper_controls.domain.wallpapers import WORKSHOP, Wallpaper

ENGINE_FOLDER = r"C:\Steam\steamapps\common\wallpaper_engine"
WORKSHOP_FOLDER = r"C:\Steam\steamapps\workshop\content\431960"
EXE = ENGINE_FOLDER + r"\wallpaper64.exe"


def paper(n: int, title: str | None = None, rating: str = "Everyone", preview: bool = True, source=WORKSHOP):
    folder = f"{WORKSHOP_FOLDER}\\{2000000000 + n}"
    return Wallpaper(
        key=f"{source}/{2000000000 + n}",
        title=title or f"Wallpaper {n}",
        kind="scene",
        source=source,
        folder=folder,
        project_file=folder + r"\project.json",
        preview_file=folder + r"\preview.jpg" if preview else "",
        rating=rating,
        workshop_id=str(2000000000 + n) if source == WORKSHOP else "",
    )


def config_for(selected: dict[int, Wallpaper | None]) -> dict:
    entries = {
        f"Monitor{m}": ({"file": w.folder + r"\scene.pkg"} if w else {"playlist": True}) for m, w in selected.items()
    }
    return {"WsiAccount": {}, "someone": {"general": {"wallpaperconfig": {"selectedwallpapers": entries}}}}


class FakeProcesses:
    def __init__(self, running: bool = True, exe: str = EXE):
        self.running, self.exe, self.calls, self.error = running, exe, 0, None
        self.rechecks, self.exited_before_spawn = 0, False
        self.executables: dict[int, str] = {}

    def find_engine(self) -> EngineProcess | None:
        self.calls += 1
        if self.error:
            raise self.error
        return EngineProcess(4242, self.exe, 1000.0) if self.running else None

    def still_running(self, process: EngineProcess) -> bool:
        self.rechecks += 1
        return self.running and not self.exited_before_spawn

    def executable(self, pid: int) -> str | None:
        return self.executables.get(pid)


class FakeRunner:
    def __init__(self, code: int = 0, stdout: str = ""):
        self.code, self.stdout, self.error = code, stdout, None
        self.calls: list[tuple[list[str], float]] = []
        self.before: Callable[[], None] | None = None  # runs inside run(), e.g. to submit another command

    def run(self, arguments: Sequence[str], timeout: float) -> RunResult:
        self.calls.append((list(arguments), timeout))
        if self.before:
            self.before()
        if self.error:
            raise self.error
        return RunResult(self.code, self.stdout)

    @property
    def verbs(self) -> list[str]:
        return [args[2] for args, _ in self.calls]


class FakeFiles:
    def __init__(self, wallpapers: Sequence[Wallpaper] = (), selected: dict[int, Wallpaper | None] | None = None):
        self.installation: Installation | None = Installation(
            ENGINE_FOLDER, WORKSHOP_FOLDER, ENGINE_FOLDER + r"\config.json"
        )
        self.wallpapers = list(wallpapers)
        self.config: dict | None = config_for(selected if selected is not None else {0: None})
        self.stamp: float | None = 1.0
        self.located: list[str] = []
        self.config_reads = 0
        self.scans = 0
        self.previews: dict[str, bytes] = {}
        self.preview_reads: list[str] = []

    def select(self, selected: dict[int, Wallpaper | None]) -> None:
        """Wallpaper Engine wrote a new selection."""
        self.config = config_for(selected)
        self.stamp = (self.stamp or 0) + 1

    def locate(self, folder: str = "") -> Installation | None:
        self.located.append(folder)
        return self.installation

    def config_stamp(self, installation: Installation) -> float | None:
        return self.stamp

    def read_config(self, installation: Installation) -> dict | None:
        self.config_reads += 1
        return self.config

    def scan(self, installation: Installation) -> list[Wallpaper]:
        self.scans += 1
        return list(self.wallpapers)

    def preview_stamp(self, wallpaper: Wallpaper) -> float | None:
        return 1.0 if wallpaper.key in self.previews else None

    def read_preview(self, wallpaper: Wallpaper) -> bytes | None:
        self.preview_reads.append(wallpaper.key)
        return self.previews.get(wallpaper.key)


DEFAULT_VOLUME = Volume(40, False)


class FakeAudio:
    def __init__(self, volume: Volume | None = DEFAULT_VOLUME):
        self.volume, self.error = volume, None
        self.writes: list[tuple[str, object]] = []
        self.folders: list[str] = []

    def read(self, folder: str) -> Volume | None:
        self.folders.append(folder)
        if self.error:
            raise self.error
        return self.volume

    def set_level(self, folder: str, level: int) -> None:
        if self.error:
            raise self.error
        self.writes.append(("level", level))
        self.volume = Volume(level, self.volume.muted if self.volume else False)

    def set_muted(self, folder: str, muted: bool) -> None:
        if self.error:
            raise self.error
        self.writes.append(("muted", muted))
        self.volume = Volume(self.volume.level if self.volume else 0, muted)


class FakeScheduler:
    def __init__(self):
        self.intervals: dict[str, tuple[float, Callable[[], None]]] = {}
        self.cleared: list[str] = []

    def set_interval(self, key: str, delay_ms: float, callback: Callable[[], None]) -> None:
        self.intervals[key] = (delay_ms, callback)

    def clear_interval(self, key: str) -> None:
        self.cleared.append(key)
        self.intervals.pop(key, None)

    def fire(self, key: str) -> None:
        self.intervals[key][1]()


class FakeLog:
    def __init__(self):
        self.lines: list[tuple[str, str]] = []

    def info(self, message: str) -> None:
        self.lines.append(("info", message))

    def warning(self, message: str) -> None:
        self.lines.append(("warning", message))

    def error(self, message: str) -> None:
        self.lines.append(("error", message))


class Clock:
    def __init__(self, now: float = 100.0):
        self.now = now

    def __call__(self) -> float:
        return self.now


def inline(job: Callable[[], None]) -> None:
    """run_in_background for tests: at once, on this thread."""
    job()


class Deferred:
    """run_in_background for tests that need to interleave: jobs wait until `run_all`."""

    def __init__(self):
        self.jobs: list[Callable[[], None]] = []

    def __call__(self, job: Callable[[], None]) -> None:
        self.jobs.append(job)

    def run_all(self) -> None:
        while self.jobs:
            self.jobs.pop(0)()


__all__ = ["AudioUnavailable", "CommandFailed"]
