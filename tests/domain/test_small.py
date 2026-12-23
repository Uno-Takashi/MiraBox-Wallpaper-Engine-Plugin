"""Monitors, the browser's position, volume steps and log redaction."""

import pytest

from wallpaper_controls.domain import browse, monitors, redact, volume


def test_monitor_badges_and_labels():
    assert monitors.badge(None) == "ALL" and monitors.badge(0) == "1" and monitors.badge(1) == "2"
    assert monitors.label(None) == "All monitors" and monitors.label(2) == "Monitor 3"


@pytest.mark.parametrize(
    ("value", "allow_all", "default", "parsed"),
    [
        ("", True, None, None),
        ("", False, 0, 0),
        ("0", True, None, 0),
        ("15", True, None, 15),
        ("16", True, None, None),
        ("-1", False, 0, 0),
        ("x", True, None, None),
        (None, False, 0, 0),
        (3, True, None, 3),
        (True, True, None, None),
    ],
)
def test_monitor_settings(value, allow_all, default, parsed):
    assert monitors.parse_setting(value, allow_all=allow_all, default=default) == parsed


def test_next_monitor_cycles_through_all_and_the_monitors():
    assert monitors.cycle(None, (0, 1)) == 0 and monitors.cycle(0, (0, 1)) == 1 and monitors.cycle(1, (0, 1)) is None
    assert monitors.cycle(7, (0, 1)) is None and monitors.cycle(None, ()) is None


def test_monitor_steps_stop_at_the_ends():
    assert monitors.step(0, (0, 1, 2), 1) == 1 and monitors.step(2, (0, 1, 2), 5) == 2
    assert monitors.step(1, (0, 1, 2), -9) == 0 and monitors.step(9, (0, 1), 1) == 0 and monitors.step(0, (), 1) == 0


def test_browse_steps_stop_at_the_ends():
    assert browse.step(0, 38, 1) == 1 and browse.step(37, 38, 1) == 37 and browse.step(3, 38, -10) == 0
    assert browse.step(5, 0, 1) == 0 and browse.step(50, 10, 0) == 9
    assert browse.position(11, 38) == "12/38" and browse.position(0, 0) == "0/0"
    assert browse.index_of(["a", "b"], "b") == 1 and browse.index_of(["a"], "z") == 0 and browse.index_of([], "") == 0


def test_volume_steps_and_scalars():
    assert volume.STEP == 5
    assert volume.step(40, 1) == 45 and volume.step(98, 1) == 100 and volume.step(3, -1) == 0
    assert volume.step(50, -3) == 35
    assert volume.level_of(0.454) == 45 and volume.level_of(1.7) == 100 and volume.level_of(-0.2) == 0
    assert volume.scalar_of(45) == 0.45 and volume.scalar_of(140) == 1.0
    assert volume.Volume(45, True).muted


def test_redaction():
    text = r"failed: C:\Users\Someone\AppData\x and c:/users/someone/y by Someone"
    out = redact.redact(text, [r"C:\Users\Someone", "Someone", ""])
    assert "Someone" not in out and "someone" not in out.lower().replace("<redacted>", "")
    assert out.startswith("failed: <redacted>")
    assert redact.redact("nothing", []) == "nothing"
    assert redact.variants(r"C:\Users\A") == {r"C:\Users\A", "C:/Users/A"}
