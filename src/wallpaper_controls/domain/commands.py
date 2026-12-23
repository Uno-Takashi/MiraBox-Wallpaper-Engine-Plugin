"""The write gate: the only Wallpaper Engine commands this package may build, and the checks on their arguments.

Every command the plugin or the command line sends is a `Command` whose `arguments()` passes `verdict`. The
allow-list is the one in specs/001-wallpaper-engine/contracts/wallpaper-engine.md: pause, play, mute, unmute and
openWallpaper (the controls), and getWallpaper (read-only, only when the user runs the command line). Stop,
nextWallpaper and everything else are refused. Arguments are a tuple handed to the process as a list: nothing
here is ever joined into a command string.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .errors import UnsafeCommand

PAUSE = "pause"
PLAY = "play"
MUTE = "mute"
UNMUTE = "unmute"
OPEN = "openWallpaper"
GET = "getWallpaper"

ALLOWED = frozenset({PAUSE, PLAY, MUTE, UNMUTE, OPEN, GET})
READ_ONLY = frozenset({GET})
_TAKES_FILE = frozenset({OPEN})
_TAKES_MONITOR = frozenset({OPEN, GET})

MAX_MONITOR = 15
MAX_PATH = 260
_WINDOWS_ABSOLUTE = re.compile(r"^[A-Za-z]:[\\/]")
_PROJECT_FILE = re.compile(r"[\\/]project\.json$", re.IGNORECASE)
_BAD_CHARACTERS = re.compile(r'[\x00-\x1f\x7f"<>|?*]')


@dataclass(frozen=True)
class Command:
    verb: str
    file: str = ""
    monitor: int | None = None  # None: every monitor (openWallpaper) or the default (getWallpaper)

    @property
    def read_only(self) -> bool:
        return self.verb in READ_ONLY

    def arguments(self) -> tuple[str, ...]:
        """What follows Wallpaper Engine's executable: ("-control", verb, ...). Raises UnsafeCommand."""
        verdict(self)
        args = ["-control", self.verb]
        if self.file:
            args += ["-file", self.file]
        if self.monitor is not None:
            args += ["-monitor", str(self.monitor)]
        return tuple(args)

    def describe(self) -> str:
        """For logs: the verb and the target, never the path (it may hold the user's name)."""
        if self.verb not in _TAKES_MONITOR:
            return self.verb
        target = "all monitors" if self.monitor is None else f"monitor {self.monitor + 1}"
        return f"{self.verb} ({target})"


def _check_file(path: str) -> None:
    if not path:
        raise UnsafeCommand("openWallpaper needs a project.json")
    if len(path) > MAX_PATH or _BAD_CHARACTERS.search(path) or path.startswith("-"):
        raise UnsafeCommand("the wallpaper's path has characters a Windows path cannot have")
    if not _WINDOWS_ABSOLUTE.match(path) or not _PROJECT_FILE.search(path):
        raise UnsafeCommand("the wallpaper's path must be an absolute Windows path to a project.json")


def verdict(command: Command) -> None:
    """Raise UnsafeCommand unless `command` is on the allow-list with arguments of the documented shape."""
    if command.verb not in ALLOWED:
        raise UnsafeCommand(f"{command.verb!r} is not a command this plugin sends")
    if command.verb in _TAKES_FILE:
        _check_file(command.file)
    elif command.file:
        raise UnsafeCommand(f"{command.verb} takes no file")
    if command.monitor is not None:
        if command.verb not in _TAKES_MONITOR:
            raise UnsafeCommand(f"{command.verb} takes no monitor")
        if type(command.monitor) is not int or not 0 <= command.monitor <= MAX_MONITOR:
            raise UnsafeCommand(f"monitor {command.monitor!r} is not between 0 and {MAX_MONITOR}")


def pause() -> Command:
    return Command(PAUSE)


def play() -> Command:
    return Command(PLAY)


def mute() -> Command:
    return Command(MUTE)


def unmute() -> Command:
    return Command(UNMUTE)


def open_wallpaper(project_file: str, monitor: int | None) -> Command:
    return Command(OPEN, project_file, monitor)


def get_wallpaper(monitor: int | None) -> Command:
    return Command(GET, "", monitor)
