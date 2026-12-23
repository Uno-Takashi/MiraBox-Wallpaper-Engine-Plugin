"""Sending commands to Wallpaper Engine: the gate, the running check before every command, one command at a time.

`Engine.send` builds the argument list (the domain's write gate refuses anything not on the allow-list), asks
the process port for a running Wallpaper Engine of the signed-in user, checks that very process again (same pid,
same start time) right before spawning, and only then starts that executable with `-control ...`. When none runs,
nothing is started: running the executable then could start Wallpaper Engine or a second instance of it
(constitution I). The gap left between the last check and the process start is a few microseconds; see
contracts/wallpaper-engine.md.

`CommandQueue` runs commands one at a time on a background task; at most one waits, and a newer press replaces
the waiting one (which is reported as Superseded), so presses never pile up.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass

from ..domain.commands import Command
from ..domain.errors import CommandFailed, NotRunning, Superseded, WallpaperControlsError
from .ports import CommandRunner, EngineProcess, Log, Processes, RunResult, TaskRunner

TIMEOUT = 10.0


class Engine:
    def __init__(self, processes: Processes, runner: CommandRunner, log: Log | None = None, timeout: float = TIMEOUT):
        self.processes = processes
        self.runner = runner
        self.log = log
        self.timeout = timeout

    def running(self) -> EngineProcess | None:
        return self.processes.find_engine()

    def send(self, command: Command) -> RunResult:
        arguments = command.arguments()  # the gate: raises UnsafeCommand before anything else happens
        process = self.processes.find_engine()
        if process is None or not self.processes.still_running(process):
            raise NotRunning("Wallpaper Engine is not running: nothing was sent")
        result = self.runner.run([process.exe, *arguments], self.timeout)
        if result.code != 0:
            raise CommandFailed(f"{command.describe()} exited with {result.code}")
        if self.log is not None:
            self.log.info(f"sent {command.describe()}")
        return result


@dataclass(frozen=True)
class Outcome:
    command: Command
    result: RunResult | None = None
    error: Exception | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


Done = Callable[[Outcome], None]


class CommandQueue:
    def __init__(self, engine: Engine, run_in_background: TaskRunner, log: Log):
        self.engine = engine
        self._run_in_background = run_in_background
        self.log = log
        self._lock = threading.Lock()
        self._busy = False
        self._waiting: tuple[Command, Done] | None = None

    def submit(self, command: Command, done: Done) -> None:
        replaced = start = None
        with self._lock:
            if self._busy:
                replaced, self._waiting = self._waiting, (command, done)
            else:
                self._busy = True
                start = (command, done)
        if replaced is not None:
            self._report(replaced[1], Outcome(replaced[0], error=Superseded("replaced by a newer press")))
        if start is not None:
            self._run_in_background(lambda: self._drain(start))

    def _drain(self, job: tuple[Command, Done] | None) -> None:
        while job is not None:
            command, done = job
            self._report(done, self._run(command))
            with self._lock:
                job, self._waiting = self._waiting, None
                if job is None:
                    self._busy = False

    def _run(self, command: Command) -> Outcome:
        try:
            return Outcome(command, result=self.engine.send(command))
        except WallpaperControlsError as e:
            self.log.warning(f"{command.describe()}: {e}")
            return Outcome(command, error=e)
        except Exception as e:  # an adapter failed in an unexpected way: report it as a failure
            self.log.error(f"{command.describe()}: {e!r}")
            return Outcome(command, error=CommandFailed(str(e)))

    def _report(self, done: Done, outcome: Outcome) -> None:
        try:
            done(outcome)
        except Exception as e:  # a control's callback must not stop the queue
            self.log.error(f"after {outcome.command.describe()}: {e!r}")
