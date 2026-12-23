"""The current wallpaper (US4): read-only towards Wallpaper Engine; a press opens the Workshop page."""

from tests.application.fakes import paper
from tests.factories import Rig
from wallpaper_controls.adapters.simulator import png_bytes
from wallpaper_controls.domain.wallpapers import OWN

A, B, MINE = paper(1, "Aurora"), paper(2, "Tidal"), paper(3, "Mine", source=OWN)


def test_the_key_shows_its_monitor_and_a_press_opens_the_workshop_page_only():
    rig = Rig([A, B], {0: A, 1: B})
    key = rig.place("current", {"monitor": "1"})
    key.on_key_up({})
    assert rig.socket.events("openUrl") == [
        {"event": "openUrl", "payload": {"url": "https://steamcommunity.com/sharedfiles/filedetails/?id=2000000002"}}
    ]
    assert rig.runner.calls == []
    assert rig.socket.last_image(key.context).size == (144, 144)


def test_a_new_wallpaper_is_shown_after_the_next_poll():
    rig = Rig([A, B], {0: A})
    rig.files.previews[B.key] = png_bytes(64, 64, (4, 47, 46), (103, 232, 249))
    key = rig.place("current")
    before = rig.socket.events("setImage", key.context)[-1]
    rig.files.select({0: B})
    rig.poll()
    assert rig.socket.events("setImage", key.context)[-1] != before


def test_unknown_and_non_workshop_wallpapers_alert():
    rig = Rig([A, MINE], {0: None, 1: MINE})
    key = rig.place("current", {"monitor": "0"}, context="unknown")
    key.on_key_up({})
    own = rig.place("current", {"monitor": "1"}, context="own")
    own.on_key_up({})
    assert rig.socket.events("showAlert", "unknown") and rig.socket.events("showAlert", "own")
    assert rig.socket.events("openUrl") == []


def test_the_knob_switches_the_monitor_shown_and_presses_open_the_page():
    rig = Rig([A, B], {0: A, 1: B})
    k = rig.place("current", {}, controller="Knob")
    assert rig.socket.last_image(k.context).size == (176, 112)
    k.on_dial_rotate({"ticks": 1})
    assert k.settings["monitor"] == "1" and rig.runner.calls == []
    k.on_dial_rotate({"ticks": 1})
    assert len(rig.socket.events("setSettings", k.context)) == 1  # stops at the last monitor
    k.on_dial_rotate({"ticks": 0})
    k.on_dial_up({})
    assert rig.socket.events("openUrl")[-1]["payload"]["url"].endswith("2000000002")


def test_stale_settings_in_turns_do_not_undo_the_monitor():
    rig = Rig([A, B, MINE], {0: A, 1: B, 2: MINE})
    k = rig.place("current", {"monitor": "0"}, controller="Knob")
    k.on_dial_rotate({"settings": {"monitor": "0"}, "ticks": 1})
    k.on_dial_rotate({"settings": {"monitor": "0"}, "ticks": 1})
    assert k.settings["monitor"] == "2"


def test_not_running_and_not_installed_pictures():
    rig = Rig([A], {0: A}, running=False)
    k = rig.place("current", {}, controller="Knob")
    assert rig.socket.last_image(k.context).size == (176, 112)
    rig.files.installation = None
    rig.watcher.set_folder("gone")
    key = rig.place("current", {}, context="key")
    assert rig.socket.last_image(key.context).size == (144, 144)
