"""Finding the running Wallpaper Engine: a wallpaper64.exe (preferred) or wallpaper32.exe of the signed-in user.

The command line is started with that same executable, so a command never starts Wallpaper Engine (constitution I).
Processes of other users (the LocalSystem service, other sessions) and processes whose path cannot be read do not
count. psutil keeps the Process objects of earlier process_iter calls and does not notice a reused pid, so the cache
is cleared before each search: a restarted Wallpaper Engine that got the old pid is seen with its new start time.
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
        clear = getattr(self._psutil.process_iter, "cache_clear", None)
        if clear is not None:
            clear()
        found: dict[str, EngineProcess] = {}
        for process in self._psutil.process_iter(["pid", "name", "username", "exe", "create_time"]):
            info = process.info
            name = (info.get("name") or "").lower()
            if name in NAMES and same_user(info.get("username"), self.user) and info.get("exe"):
                created = float(info.get("create_time") or 0.0)
                found.setdefault(name, EngineProcess(int(info["pid"]), str(info["exe"]), created))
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
