"""The ports the application needs, as protocols; the adapters implement them (real, simulated or fake)."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

from ..domain.volume import Volume
from ..domain.wallpapers import Wallpaper


@dataclass(frozen=True)
class EngineProcess:
    pid: int
    exe: str  # the full path of the running wallpaper32.exe / wallpaper64.exe
    create_time: float = 0.0  # tells the process apart from a later one that reuses its pid


@dataclass(frozen=True)
class RunResult:
    code: int
    stdout: str


@dataclass(frozen=True)
class Installation:
    folder: str  # Wallpaper Engine's folder (holds wallpaper32.exe / wallpaper64.exe, config.json, projects/)
    workshop: str  # steamapps/workshop/content/431960, or "" when not found
    config_file: str


class Processes(Protocol):
    def find_engine(self) -> EngineProcess | None:
        """The running Wallpaper Engine of the signed-in user, or None."""

    def still_running(self, process: EngineProcess) -> bool:
        """Whether that very process (same pid and start time) is still running."""

    def executable(self, pid: int) -> str | None:
        """The executable path of a process, or None when it cannot be read."""


class CommandRunner(Protocol):
    def run(self, arguments: Sequence[str], timeout: float) -> RunResult:
        """Start `arguments` (a list, no shell, no window) and wait; raises CommandFailed when it cannot run."""


class EngineFiles(Protocol):
    def locate(self, folder: str = "") -> Installation | None:
        """Wallpaper Engine's installation: in `folder` when given, else found through Steam."""

    def config_stamp(self, installation: Installation) -> float | None:
        """config.json's modification time, or None when it is missing."""

    def read_config(self, installation: Installation) -> Mapping | None:
        """config.json parsed without its `browser` object, or None when it cannot be read."""

    def scan(self, installation: Installation) -> list[Wallpaper]:
        """Every installed wallpaper whose project.json can be read."""

    def preview_stamp(self, wallpaper: Wallpaper) -> float | None:
        """The preview's modification time, or None when there is no readable preview."""

    def read_preview(self, wallpaper: Wallpaper) -> bytes | None:
        """The preview file's bytes (size-limited, inside the item's folder), or None."""


class AppVolume(Protocol):
    def read(self, folder: str) -> Volume | None:
        """The volume of the first audio session of a process inside `folder`; None when there is none."""

    def set_level(self, folder: str, level: int) -> None:
        """Set every such session's volume (0 to 100)."""

    def set_muted(self, folder: str, muted: bool) -> None:
        """Mute or unmute every such session."""


class Scheduler(Protocol):
    def set_interval(self, key: str, delay_ms: float, callback: Callable[[], None]) -> None: ...

    def clear_interval(self, key: str) -> None: ...


class Log(Protocol):
    def info(self, message: str) -> None: ...

    def warning(self, message: str) -> None: ...

    def error(self, message: str) -> None: ...


TaskRunner = Callable[[Callable[[], None]], None]
