"""The favourite wallpaper key (US2)."""

from tests.application.fakes import paper
from tests.factories import Rig
from wallpaper_controls.domain.errors import CommandFailed

A, B, HIDDEN = paper(1, "Aurora"), paper(2, "Tidal"), paper(3, "Bloom", rating="Mature")


def test_a_release_opens_the_wallpaper_on_its_monitor_and_waits_for_confirmation():
    rig = Rig([A, B], {0: B, 1: B})
    key = rig.place("favourite", {"wallpaper": A.key, "monitor": "0"})
    before = rig.socket.events("setImage", key.context)[-1]
    key.on_key_up({"settings": {"wallpaper": A.key, "monitor": "0"}})
    args, _ = rig.runner.calls[-1]
    assert args[1:] == ["-control", "openWallpaper", "-file", A.project_file, "-monitor", "0"]
    pending = rig.socket.events("setImage", key.context)[-1]
    assert pending != before
    rig.files.select({0: A, 1: B})
    rig.poll()
    confirmed = rig.socket.events("setImage", key.context)[-1]
    assert confirmed != pending and confirmed != before  # the current check, no ring


def test_all_monitors_sends_no_monitor_and_the_pending_ring_times_out():
    rig = Rig([A], {0: None})
    key = rig.place("favourite", {"wallpaper": A.key})
    first = rig.socket.events("setImage", key.context)[-1]
    key.on_key_up({})
    assert rig.runner.calls[-1][0][1:] == ["-control", "openWallpaper", "-file", A.project_file]
    rig.timers.fire_timeout(f"{key.context}:pending")
    assert rig.socket.events("setImage", key.context)[-1] == first


def test_not_set_up_missing_and_not_installed_send_nothing():
    rig = Rig([A], {0: A})
    for settings in ({}, {"wallpaper": "workshop/999"}):
        key = rig.place("favourite", settings, context=str(settings))
        key.on_key_up({})
        assert rig.socket.events("showAlert", key.context)
    rig.files.installation = None
    rig.watcher.set_folder("x")
    key = rig.place("favourite", {"wallpaper": A.key}, context="gone")
    key.on_key_up({})
    assert rig.runner.calls == [] and rig.socket.events("showAlert", "gone")


def test_a_monitor_that_disappeared_sends_nothing():
    rig = Rig([A], {0: A, 1: A})
    key = rig.place("favourite", {"wallpaper": A.key, "monitor": "1"})
    rig.files.select({0: A})  # monitor 2 is gone
    rig.poll()
    key.on_key_up({})
    assert rig.runner.calls == [] and rig.socket.events("showAlert", key.context)


def test_not_running_dims_and_a_release_alerts():
    rig = Rig([A], {0: A}, running=False)
    key = rig.place("favourite", {"wallpaper": A.key})
    key.on_key_up({})
    assert rig.runner.calls == [] and rig.socket.events("showAlert", key.context)


def test_a_failed_open_alerts():
    rig = Rig([A], {0: B})
    key = rig.place("favourite", {"wallpaper": A.key})
    rig.runner.error = CommandFailed("exited with 1")
    key.on_key_up({})
    assert rig.socket.events("showAlert", key.context)


def test_hidden_previews_are_not_read_unless_allowed():
    rig = Rig([HIDDEN], {0: HIDDEN})
    rig.place("favourite", {"wallpaper": HIDDEN.key}, context="hidden")
    assert HIDDEN.key not in rig.files.preview_reads
    rig.place("favourite", {"wallpaper": HIDDEN.key, "previews": "all"}, context="shown")
    assert HIDDEN.key in rig.files.preview_reads


def test_the_picture_is_144_and_redrawn_only_when_it_changes():
    rig = Rig([A], {0: A})
    key = rig.place("favourite", {"wallpaper": A.key})
    count = len(rig.socket.events("setImage", key.context))
    key.draw()
    assert len(rig.socket.events("setImage", key.context)) == count
    assert rig.socket.last_image(key.context).size == (144, 144)
