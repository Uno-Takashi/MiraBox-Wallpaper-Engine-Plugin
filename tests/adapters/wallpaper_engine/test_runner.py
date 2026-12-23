"""Starting Wallpaper Engine's command line: an argument list, no shell, no window, a timeout (fake subprocess)."""

import subprocess

import pytest

from wallpaper_controls.adapters.wallpaper_engine.runner import CREATE_NO_WINDOW, SubprocessRunner
from wallpaper_controls.domain.errors import CommandFailed


class FakeRun:
    def __init__(self, result=None, error=None):
        self.result, self.error, self.calls = result, error, []

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))
        if self.error:
            raise self.error
        return self.result


def test_windows_gets_a_list_no_shell_and_no_window():
    fake = FakeRun(subprocess.CompletedProcess([], 0, stdout="ok\n"))
    result = SubprocessRunner(run=fake, windows=True).run(("C:\\WE\\wallpaper64.exe", "-control", "pause"), 10.0)
    assert (result.code, result.stdout) == (0, "ok\n")
    args, kwargs = fake.calls[0]
    assert args == ["C:\\WE\\wallpaper64.exe", "-control", "pause"]
    assert kwargs["shell"] is False and kwargs["creationflags"] == CREATE_NO_WINDOW == 0x08000000
    assert kwargs["timeout"] == 10.0 and kwargs["stdin"] == subprocess.DEVNULL and kwargs["capture_output"]


def test_elsewhere_no_creation_flags():
    fake = FakeRun(subprocess.CompletedProcess([], 2, stdout=None))
    result = SubprocessRunner(run=fake, windows=False).run(["x"], 1.0)
    assert result.code == 2 and result.stdout == "" and "creationflags" not in fake.calls[0][1]


def test_a_command_string_is_refused():
    with pytest.raises(TypeError):
        SubprocessRunner(run=FakeRun(), windows=True).run("wallpaper64.exe -control pause", 1.0)


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (subprocess.TimeoutExpired(["x"], 10), "no answer within 10 s"),
        (FileNotFoundError(2, "not found"), "could not start"),
    ],
)
def test_failures(error, message):
    with pytest.raises(CommandFailed, match=message):
        SubprocessRunner(run=FakeRun(error=error), windows=True).run(["x"], 10.0)
