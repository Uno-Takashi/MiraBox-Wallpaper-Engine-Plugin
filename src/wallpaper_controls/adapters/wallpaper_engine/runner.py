"""Starting Wallpaper Engine's command line: an argument list, never a shell or a command string, no console
window (CREATE_NO_WINDOW on Windows), stdin closed, stdout captured, a timeout (constitution III)."""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable, Sequence

from ...application.ports import RunResult
from ...domain.errors import CommandFailed

CREATE_NO_WINDOW = 0x08000000


class SubprocessRunner:
    def __init__(self, run: Callable[..., subprocess.CompletedProcess] = subprocess.run, windows: bool | None = None):
        self._run = run
        self.windows = sys.platform == "win32" if windows is None else windows

    def run(self, arguments: Sequence[str], timeout: float) -> RunResult:
        if isinstance(arguments, str):
            raise TypeError("arguments must be a list, never a command string")
        options: dict = {
            "shell": False,
            "stdin": subprocess.DEVNULL,
            "capture_output": True,
            "text": True,
            "errors": "replace",
            "timeout": timeout,
            "check": False,
        }
        if self.windows:
            options["creationflags"] = CREATE_NO_WINDOW
        try:
            completed = self._run(list(arguments), **options)
        except subprocess.TimeoutExpired:
            raise CommandFailed(f"no answer within {timeout:g} s") from None
        except OSError as e:
            raise CommandFailed(f"could not start Wallpaper Engine's command line ({e.strerror or e})") from None
        return RunResult(completed.returncode, completed.stdout or "")
