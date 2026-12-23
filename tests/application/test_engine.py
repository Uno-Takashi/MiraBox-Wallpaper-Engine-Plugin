"""Sending commands: the gate, the running check before every command, and the queue (one runs, one waits)."""

import pytest

from wallpaper_controls.application.engine import CommandQueue, Engine
from wallpaper_controls.domain import commands
from wallpaper_controls.domain.errors import CommandFailed, NotRunning, Superseded, UnsafeCommand

from .fakes import EXE, Deferred, FakeLog, FakeProcesses, FakeRunner, inline

PROJECT = r"C:\Steam\steamapps\workshop\content\431960\1\project.json"


def engine(running=True, **runner):
    processes, run = FakeProcesses(running), FakeRunner(**runner)
    return Engine(processes, run, FakeLog()), processes, run


def test_a_command_runs_the_running_executable_with_an_argument_list():
    e, processes, runner = engine()
    e.send(commands.open_wallpaper(PROJECT, 1))
    assert runner.calls == [([EXE, "-control", "openWallpaper", "-file", PROJECT, "-monitor", "1"], 10.0)]
    assert processes.calls == 1


def test_every_command_checks_first_and_nothing_starts_when_not_running():
    e, processes, runner = engine(running=False)
    for command in (commands.pause(), commands.play(), commands.mute(), commands.unmute()):
        with pytest.raises(NotRunning):
            e.send(command)
    assert runner.calls == [] and processes.calls == 4


def test_the_found_process_is_checked_again_right_before_spawning():
    e, processes, runner = engine()
    e.send(commands.pause())
    assert processes.rechecks == 1
    processes.exited_before_spawn = True  # it quit between finding it and starting the command
    with pytest.raises(NotRunning):
        e.send(commands.play())
    assert len(runner.calls) == 1


def test_the_gate_comes_before_anything_else():
    e, processes, runner = engine()
    with pytest.raises(UnsafeCommand):
        e.send(commands.Command("stop"))
    assert runner.calls == [] and processes.calls == 0


def test_a_non_zero_exit_is_a_failure():
    e, _, _ = engine(code=3)
    with pytest.raises(CommandFailed, match="exited with 3"):
        e.send(commands.pause())


def test_read_only_command_returns_the_output():
    e, _, _ = engine(stdout="C:/x/scene.pkg\n")
    assert e.send(commands.get_wallpaper(0)).stdout == "C:/x/scene.pkg\n"
    assert e.running().exe == EXE


def outcomes():
    seen = []
    return seen, seen.append


def test_the_queue_reports_each_outcome():
    e, _, runner = engine()
    q = CommandQueue(e, inline, FakeLog())
    seen, done = outcomes()
    q.submit(commands.pause(), done)
    assert [o.ok for o in seen] == [True] and seen[0].command == commands.pause() and runner.verbs == ["pause"]


def test_failures_become_outcomes_not_exceptions():
    e, processes, runner = engine(running=False)
    q = CommandQueue(e, inline, FakeLog())
    seen, done = outcomes()
    q.submit(commands.play(), done)
    assert isinstance(seen[0].error, NotRunning) and not seen[0].ok
    processes.running = True
    runner.error = OSError("boom")
    q.submit(commands.play(), done)
    assert isinstance(seen[1].error, CommandFailed)


def test_one_runs_one_waits_and_a_newer_press_replaces_the_waiting_one():
    e, _, runner = engine()
    deferred = Deferred()
    q = CommandQueue(e, deferred, FakeLog())
    seen, done = outcomes()
    q.submit(commands.pause(), done)  # starts (deferred)
    q.submit(commands.play(), done)  # waits
    q.submit(commands.mute(), done)  # replaces play
    assert [o.command.verb for o in seen] == ["play"] and isinstance(seen[0].error, Superseded)
    deferred.run_all()
    assert runner.verbs == ["pause", "mute"]
    assert [o.command.verb for o in seen[1:]] == ["pause", "mute"] and all(o.ok for o in seen[1:])
    q.submit(commands.unmute(), done)  # idle again: starts at once
    deferred.run_all()
    assert runner.verbs[-1] == "unmute"


def test_a_failing_callback_does_not_stop_the_queue():
    e, _, runner = engine()
    log = FakeLog()
    q = CommandQueue(e, inline, log)

    def broken(outcome):
        raise RuntimeError("callback")

    q.submit(commands.pause(), broken)
    seen, done = outcomes()
    q.submit(commands.play(), done)
    assert seen[0].ok and any("callback" in line for _, line in log.lines)


def test_unexpected_errors_are_failures():
    e, _, runner = engine()
    runner.error = ValueError("odd")
    seen, done = outcomes()
    CommandQueue(e, inline, FakeLog()).submit(commands.pause(), done)
    assert isinstance(seen[0].error, CommandFailed)
