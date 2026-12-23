"""The wallpaper volume knob (US8): Wallpaper Engine's own volume, coalesced, muted on press."""

from tests.factories import Rig
from wallpaper_controls.domain.volume import Volume


def test_turns_change_the_level_and_presses_mute():
    rig = Rig()
    k = rig.place("volume", {}, controller="Knob")
    assert rig.socket.last_image(k.context).size == (176, 112)
    k.on_dial_rotate({"ticks": 1})
    assert rig.audio.writes == [("level", 45)]
    k.on_dial_up({})
    assert rig.audio.writes[-1] == ("muted", True)
    k.on_dial_rotate({"ticks": 0})
    k.on_will_disappear()
    assert not rig.timers.intervals


def test_no_session_or_not_running_alerts_and_changes_nothing():
    rig = Rig()
    rig.audio.volume = None
    k = rig.place("volume", {}, controller="Knob")
    k.on_dial_rotate({"ticks": 1})
    k.on_dial_up({})
    assert rig.audio.writes == [] and len(rig.socket.events("showAlert", k.context)) == 2
    rig.processes.running = False
    rig.poll()
    rig.timers.fire("volume-monitor")
    assert rig.volume.view().status == "not-running"


def test_at_the_end_a_turn_is_quiet():
    rig = Rig()
    rig.audio.volume = Volume(100, False)
    k = rig.place("volume", {}, controller="Knob")
    k.on_dial_rotate({"ticks": 1})
    assert rig.audio.writes == [] and rig.socket.events("showAlert", k.context) == []
