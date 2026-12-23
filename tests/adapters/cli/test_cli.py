"""The command line on the simulated Wallpaper Engine (and the refusals)."""

import io
import json

import pytest

from wallpaper_controls.adapters.cli.app import run
from wallpaper_controls.library import SIMULATOR_ENV, open_services


def cli(*argv, services=None):
    out = io.StringIO()
    code = run(list(argv), out=out, services=services)
    return code, out.getvalue()


def test_status_list_and_sound():
    code, text = cli("--simulator", "status")
    assert code == 0 and "running" in text and "Monitor 1: Aurora Peaks" in text
    code, text = cli("--simulator", "--json", "status")
    status = json.loads(text)
    assert (
        status["installed"]
        and status["wallpapers"] == 7
        and status["monitors"][1]["wallpaper"] == "workshop/2000000001"
    )
    code, text = cli("--simulator", "list")
    assert "workshop/2000000002\tvideo\tTidal Glow" in text
    assert json.loads(cli("--simulator", "--json", "list")[1])[0]["key"] == "workshop/2000000001"
    assert cli("--simulator", "sound")[1].strip() == "40 %"
    assert json.loads(cli("--simulator", "--json", "sound")[1])["level"] == 40


def test_commands_go_to_the_running_engine():
    services = open_services(True)
    assert cli("pause", services=services) == (0, "sent pause\n")
    assert cli("open", "workshop/2000000003", "--monitor", "1", services=services)[0] == 0
    assert services.simulation.current[1].endswith("2000000003")
    code, text = cli("get-wallpaper", "--monitor", "1", services=services)
    assert code == 0 and text.strip().endswith("2000000003\\scene.pkg")
    assert json.loads(cli("--json", "mute", services=services)[1])["sent"] == "mute"


def test_refusals(capsys):
    services = open_services(True)
    assert cli("open", "workshop/999", services=services)[0] == 1
    services.simulation.running = False
    assert cli("play", services=services)[0] == 1
    assert "not running" in capsys.readouterr().err
    assert cli("sound", services=services)[1].strip() == "no Wallpaper Engine audio session"
    services.simulation.installed = False
    assert "not found" in cli("status", services=services)[1]
    with pytest.raises(SystemExit):
        cli("stop")


def test_a_bad_simulator_setting(monkeypatch, capsys):
    monkeypatch.setenv(SIMULATOR_ENV, "perhaps")
    assert cli("status")[0] == 2 and "perhaps" in capsys.readouterr().err


def test_unknown_monitor_entries_print_unknown():
    services = open_services(True)
    services.simulation.current[0] = "C:\\Elsewhere\\notinstalled"
    text = cli("status", services=services)[1]
    assert "Monitor 1: not installed" in text


def test_doctor(monkeypatch):
    from wallpaper_controls.adapters.audio import windows
    from wallpaper_controls.adapters.cli import app

    code, text = cli("--simulator", "doctor")
    assert code == 0 and "version: 0.1.0" in text and f"audio_binding: {app.audio_binding()}" in text
    assert app.audio_binding("linux") == "not on Windows"
    monkeypatch.setattr(windows, "load_api", lambda: None)
    assert app.audio_binding("win32") == "loaded"

    def broken():
        raise ImportError("no comtypes")

    monkeypatch.setattr(windows, "load_api", broken)
    assert app.audio_binding("win32") == "failed: no comtypes"

    import threading

    gate = threading.Event()
    monkeypatch.setattr(windows, "load_api", lambda: gate.wait(2))
    assert app.audio_binding("win32", timeout=0.05) == "timed out"
    gate.set()
    from tests.application.fakes import FakeAudio, FakeFiles, FakeProcesses, FakeRunner
    from wallpaper_controls.library import Services

    fake = Services(FakeFiles(), FakeProcesses(), FakeRunner(), FakeAudio())  # never the real Wallpaper Engine
    assert json.loads(cli("--json", "doctor", services=fake)[1])["audio_binding"] == app.audio_binding()
