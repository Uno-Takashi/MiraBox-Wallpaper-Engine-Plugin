"""Finding the running Wallpaper Engine: a wallpaper64.exe (preferred) or wallpaper32.exe of the signed-in user.

The command line is started with that same executable, so a command never starts Wallpaper Engine (constitution I).
Processes of other users (the LocalSystem service, other sessions) and processes whose path cannot be read do not
count. psutil keeps the Process objects of earlier process_iter calls and does not notice a reused pid, so the cache
is cleared before each search: a restarted Wallpaper Engine that got the old pid is seen with its new start time.
Every process is asked only for its name; the user, path and start time (slow on Windows for processes the user may
not open: psutil then takes a full system snapshot) are asked of wallpaper32.exe / wallpaper64.exe only.
"""

from __future__ import annotations

import getpass
from typing import Any

import psutil

from ...application.ports import EngineProcess

NAMES = ("wallpaper64.exe", "wallpaper32.exe")


def same_user(owner: str | None, user: str) -> bool:
    """Whether psutil's "DOMAIN\\name" (or "name") is `user`."""
    return bool(owner and user) and owner.rsplit("\\", 1)[-1].casefold() == user.casefold()


class PsutilProcesses:
    def __init__(self, psutil_module: Any = psutil, user: str | None = None):
        self._psutil = psutil_module
        self.user = user if user is not None else getpass.getuser()

    def find_engine(self) -> EngineProcess | None:
        # psutil keeps the Process objects of earlier calls and does not notice a reused pid: start afresh each time.
        self._psutil.process_iter.cache_clear()
        found: dict[str, EngineProcess] = {}
        # Only the name for every process: on Windows the start time of an admin or SYSTEM process is denied and
        # psutil falls back to a full system snapshot per process, so the slow questions go to the matches only.
        for process in self._psutil.process_iter(["name"]):
            name = (process.info.get("name") or "").lower()
            if name not in NAMES or name in found:
                continue
            try:
                if not same_user(process.username(), self.user):
                    continue
                exe = process.exe()
                created = float(process.create_time() or 0.0)
            except self._psutil.Error:
                continue
            if exe:
                found[name] = EngineProcess(int(process.pid), str(exe), created)
        return next((found[name] for name in NAMES if name in found), None)

    def still_running(self, process: EngineProcess) -> bool:
        try:
            current = self._psutil.Process(process.pid)
            return bool(current.is_running()) and current.create_time() == process.create_time
        except self._psutil.Error:
            return False

    def executable(self, pid: int) -> str | None:
        try:
            return self._psutil.Process(pid).exe() or None
        except self._psutil.Error:
            return None
