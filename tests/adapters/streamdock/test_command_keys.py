"""Pause, Play, Mute and Unmute (US1, US5): one command per release, only while Wallpaper Engine runs."""

import pytest

from tests.application.fakes import EXE
from tests.factories import Rig
from wallpaper_controls.domain.errors import CommandFailed


@pytest.mark.parametrize("kind", ["pause", "play", "mute", "unmute"])
def test_a_release_sends_exactly_one_command_and_shows_it_was_sent(kind):
    rig = Rig()
    key = rig.place(kind)
    assert rig.socket.events("setTitle", key.context)[0]["payload"]["title"] == ""
    first = rig.socket.events("setImage", key.context)[-1]
    key.on_key_up({"settings": {}})
    assert rig.runner.calls == [([EXE, "-control", kind], 10.0)]
    sent = rig.socket.events("setImage", key.context)[-1]
    assert sent != first and rig.socket.last_image(key.context).size == (144, 144)
    rig.timers.fire_timeout(f"{key.context}:sent")
    assert rig.socket.events("setImage", key.context)[-1] == first  # the check mark is gone


def test_a_held_key_sends_nothing():
    rig = Rig()
    key = rig.place("pause")
    key.on_key_down({})
    assert rig.runner.calls == []


def test_not_running_sends_nothing_starts_nothing_and_alerts():
    rig = Rig(running=False)
    key = rig.place("play")
    before = len(rig.socket.events("setImage", key.context))
    key.on_key_up({})
    assert rig.runner.calls == [] and rig.socket.events("showAlert", key.context)
    assert len(rig.socket.events("setImage", key.context)) >= before
    rig.processes.running = True
    rig.poll()
    rig.processes.running = False
    key.on_key_up({})  # still refused: the release checks again
    assert rig.runner.calls == []


def test_a_failed_command_alerts_and_the_picture_comes_back():
    rig = Rig()
    key = rig.place("mute")
    first = rig.socket.events("setImage", key.context)[-1]
    rig.runner.error = CommandFailed("no answer within 10 s")
    key.on_key_up({})
    assert rig.socket.events("showAlert", key.context)
    assert rig.socket.events("setImage", key.context)[-1] == first


def test_the_theme_changes_the_icon_and_settings_redraw():
    rig = Rig()
    key = rig.place("pause", {"theme": "mono"})
    mono = rig.socket.events("setImage", key.context)[-1]
    key.on_did_receive_settings({"theme": "gradient"})
    assert rig.socket.events("setImage", key.context)[-1] != mono
    key.on_did_receive_settings({"theme": "grey"})
    assert rig.socket.events("setImage", key.context)[-1] == mono  # grey uses the white icons too


def test_the_watcher_runs_only_while_a_control_is_visible():
    rig = Rig()
    key = rig.place("pause")
    assert rig.timers.intervals
    key.on_will_disappear()
    assert not rig.timers.intervals
    key.on_appeared()
    key.on_delete_action({"context": key.context})
    assert not rig.timers.intervals


def test_the_property_inspector_gets_a_description_and_can_refresh():
    from tests.application.fakes import paper

    rig = Rig([paper(1, "Aurora")], {0: paper(1, "Aurora")})
    key = rig.place("pause")
    key.on_send_to_plugin({"request": "describe"})
    answer = rig.socket.events("sendToPropertyInspector", key.context)[-1]["payload"]["describe"]
    assert answer["action"] == "pause" and answer["installed"] and answer["running"]
    assert answer["monitors"] == [0] and answer["wallpapers"][0]["title"] == "Aurora"
    scans = rig.files.scans
    key.on_send_to_plugin({"request": "refresh"})
    assert rig.files.scans == scans + 1
    key.on_send_to_plugin({"request": "something else"})
    count = len(rig.socket.events("sendToPropertyInspector", key.context))
    rig.files.wallpapers.append(paper(2, "Tidal"))
    key.on_send_to_plugin({"request": "refresh"})
    assert len(rig.socket.events("sendToPropertyInspector", key.context)) >= count + 1


def test_a_folder_setting_reaches_the_watcher():
    rig = Rig()
    rig.place("pause", {"folder": r"D:\Games\wallpaper_engine"})
    assert rig.files.located[0] == r"D:\Games\wallpaper_engine"


def test_another_controls_settings_do_not_reset_the_folder():
    rig = Rig()
    with_folder = rig.place("pause", {"folder": r"D:\Games\wallpaper_engine"})
    other = rig.place("play", {}, context="other")
    other.on_did_receive_settings({"theme": "gradient"})  # it never had a folder: the shared one stays
    assert rig.watcher._folder == r"D:\Games\wallpaper_engine"
    with_folder.on_did_receive_settings({"folder": r"D:\Games\wallpaper_engine", "theme": "grey"})  # unchanged
    assert rig.watcher._folder == r"D:\Games\wallpaper_engine"
    with_folder.on_did_receive_settings({})  # its folder was cleared: found through Steam again
    assert rig.watcher._folder == ""
