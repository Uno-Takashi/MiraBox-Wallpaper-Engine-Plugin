"""The smoke-test script's own logic (the scripts run against the binaries in CI; here, from the source)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


exe_smoke = load("exe_smoke")
cli_smoke = load("cli_smoke")


def test_png_sizes_and_bad_pictures():
    import base64

    from wallpaper_controls.adapters.simulator import png_bytes

    url = "data:image/png;base64," + base64.b64encode(png_bytes(5, 3, (0, 0, 0), (1, 1, 1))).decode()
    assert exe_smoke.picture_size({"payload": {"image": url}}) == (5, 3)
    with pytest.raises(exe_smoke.SmokeFailure):
        exe_smoke.picture_size({"payload": {"image": "data:image/svg+xml,<svg/>"}})
    with pytest.raises(exe_smoke.SmokeFailure):
        exe_smoke.png_size(b"GIF89a" + b"\0" * 30)


def test_the_controls_come_from_the_manifest():
    found = exe_smoke.controls()
    assert ("current", "Knob") in found and ("current", "Keypad") in found and ("browse", "Keypad") not in found
    assert len(found) == 9
    assert {g[0] for g in exe_smoke.GESTURES} <= {action for action, _ in found}


def test_the_log_tail_follows_a_rotation(tmp_path):
    log = tmp_path / "plugin.log"
    assert exe_smoke.log_tail(log, 0) == ""
    log.write_bytes(b"old line\nnew line\n")  # bytes: the offsets are byte offsets on every system
    assert exe_smoke.log_tail(log, 9) == "new line\n"
    (tmp_path / "plugin.log.1").write_bytes(b"old line\nmore\n")
    log.write_bytes(b"fresh\n")
    assert exe_smoke.log_tail(log, 9) == "more\nfresh\n"


def test_this_pc_is_read_only_when_asked():
    """The default smoke runs touch only the simulator; --this-pc (CI's runner) adds the read-only runs here."""
    assert [simulator for _, simulator, _ in exe_smoke.parts(this_pc=False)] == ["1"]
    assert [simulator for _, simulator, _ in exe_smoke.parts(this_pc=True)] == ["1", "0"]
    assert ("volume", "Knob") not in exe_smoke.this_pc_controls()  # the audio sessions stay unread
    assert all(simulator != "0" for _, simulator, _, _ in cli_smoke.checks(this_pc=False))
    assert any(simulator == "0" for _, simulator, _, _ in cli_smoke.checks(this_pc=True))


def test_the_cli_smoke_test_reads_utf8():
    source = (ROOT / "scripts" / "cli_smoke.py").read_text(encoding="utf-8")
    # the command line writes UTF-8 to pipes: decoding with the locale's code page would garble the titles
    assert 'capture_output=True, encoding="utf-8"' in source


def test_missing_binaries_exit_2(tmp_path, capsys):
    assert exe_smoke.main([str(tmp_path / "nope.exe")]) == 2
    assert cli_smoke.main([str(tmp_path / "nope.exe")]) == 2
    assert "build it first" in capsys.readouterr().err


def test_the_cli_shape_checks():
    cli_smoke.check_list([{"key": "k", "title": "t", "kind": "scene", "rating": ""}] * 7)
    with pytest.raises(cli_smoke.ShapeError):
        cli_smoke.check_list([])
    with pytest.raises(cli_smoke.ShapeError):
        cli_smoke.check_status([])
    with pytest.raises(cli_smoke.ShapeError):
        cli_smoke.check_sound({"session": False})
    cli_smoke.check_sent({"sent": "pause"})
    v = cli_smoke.version()
    cli_smoke.check_doctor("win32")({"version": v, "audio_binding": "loaded"})
    cli_smoke.check_doctor("linux")({"version": v, "audio_binding": "not on Windows"})
    with pytest.raises(cli_smoke.ShapeError, match="did not load"):
        cli_smoke.check_doctor("win32")({"version": v, "audio_binding": "failed: no comtypes"})
    with pytest.raises(cli_smoke.ShapeError):
        cli_smoke.check_doctor("linux")({"version": v, "audio_binding": "loaded"})
    cli_smoke.check_doctor()({"version": v, "audio_binding": "loaded" if sys.platform == "win32" else "not on Windows"})
    assert exe_smoke.version() == cli_smoke.version() == "0.1.0"
