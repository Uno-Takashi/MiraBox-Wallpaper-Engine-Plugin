"""The wallpaper browser knob (US3): turns send nothing, a press opens, a tap switches the monitor."""

from tests.application.fakes import paper
from tests.factories import Rig

PAPERS = [paper(n, f"Wallpaper {n:02d}") for n in range(1, 39)]


def knob(rig, settings=None):
    return rig.place("browse", settings or {}, controller="Knob")


def test_turning_moves_and_saves_the_selection_without_sending():
    rig = Rig(PAPERS, {0: PAPERS[0]})
    k = knob(rig, {"selected": PAPERS[11].key})
    k.on_dial_rotate({"ticks": 1, "settings": {"selected": PAPERS[11].key}})
    assert k.settings["selected"] == PAPERS[12].key and rig.runner.calls == []
    assert rig.socket.events("setSettings", k.context)[-1]["payload"]["selected"] == PAPERS[12].key
    assert rig.socket.last_image(k.context).size == (176, 112)


def test_stale_settings_in_turns_do_not_undo_the_selection():
    rig = Rig(PAPERS, {0: PAPERS[0]})
    k = knob(rig, {"selected": PAPERS[5].key})
    stale = {"settings": {"selected": PAPERS[5].key}}  # Stream Dock may still send the settings of before
    k.on_dial_rotate({**stale, "ticks": 1})
    k.on_dial_rotate({**stale, "ticks": 1})
    assert k.settings["selected"] == PAPERS[7].key
    k.on_dial_up(stale)
    assert rig.runner.calls[-1][0][4] == PAPERS[7].project_file


def test_turns_stop_at_the_ends():
    rig = Rig(PAPERS, {0: PAPERS[0]})
    k = knob(rig, {"selected": PAPERS[-1].key})
    k.on_dial_rotate({"ticks": 3})
    assert rig.socket.events("setSettings", k.context) == []
    k.on_dial_rotate({"ticks": -100})
    assert k.settings["selected"] == PAPERS[0].key
    k.on_dial_rotate({"ticks": 0})


def test_fast_turns_load_the_neighbours_ahead():
    rig = Rig(PAPERS, {0: PAPERS[0]})
    k = knob(rig)
    k.on_dial_rotate({"ticks": 10})
    assert {PAPERS[n].key for n in range(7, 14)} <= set(rig.files.preview_reads)


def test_a_press_opens_the_selection_on_the_target_and_marks_it_current():
    rig = Rig(PAPERS, {0: PAPERS[0], 1: PAPERS[0]})
    k = knob(rig, {"selected": PAPERS[4].key, "monitor": "1"})
    k.on_dial_up({})
    assert rig.runner.calls[-1][0][1:] == [
        "-control",
        "openWallpaper",
        "-file",
        PAPERS[4].project_file,
        "-monitor",
        "1",
    ]
    rig.files.select({0: PAPERS[0], 1: PAPERS[4]})
    rig.poll()
    assert k._pending is None


def test_an_empty_library_and_not_installed():
    rig = Rig([], {0: None})
    k = knob(rig)
    k.on_dial_up({})
    k.on_dial_rotate({"ticks": 1})
    assert rig.runner.calls == [] and rig.socket.events("showAlert", k.context)
    rig.files.installation = None
    rig.watcher.set_folder("elsewhere")
    assert rig.socket.last_image(k.context).size == (176, 112)


def test_not_running_still_browses_but_a_press_sends_nothing():
    rig = Rig(PAPERS, {0: PAPERS[0]}, running=False)
    k = knob(rig)
    k.on_dial_rotate({"ticks": 2})
    assert k.settings["selected"] == PAPERS[2].key
    k.on_dial_up({})
    assert rig.runner.calls == [] and rig.socket.events("showAlert", k.context)


def test_a_monitor_that_disappeared_sends_nothing():
    rig = Rig(PAPERS, {0: PAPERS[0]})
    k = knob(rig, {"monitor": "3"})
    k.on_dial_up({})
    assert rig.runner.calls == [] and rig.socket.events("showAlert", k.context)


def test_a_tap_switches_the_target_through_all_and_each_monitor():
    rig = Rig(PAPERS, {0: PAPERS[0], 1: PAPERS[0]})
    k = knob(rig)
    k.on_touch_tap({})
    assert k.settings["monitor"] == "0"
    k.on_touch_tap({})
    assert k.settings["monitor"] == "1"
    k.on_touch_tap({})
    assert k.settings["monitor"] == ""


def test_a_step_through_500_wallpapers_redraws_well_within_0_2_s():
    """SC-005: measured about 12 ms per step on the development machine; the bound leaves room for slow runners."""
    import time

    library = [paper(n, f"Wallpaper {n:03d}") for n in range(500)]
    rig = Rig(library, {0: library[0]})
    k = knob(rig, {"theme": "gradient"})
    start = time.perf_counter()
    for _ in range(10):
        k.on_dial_rotate({"ticks": 1})
    assert (time.perf_counter() - start) / 10 < 0.2
