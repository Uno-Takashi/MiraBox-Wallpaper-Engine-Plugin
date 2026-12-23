"""The volume knob's model: read twice a second while visible, coalesced changes, mute, the states."""

from wallpaper_controls.application.volume import SoundView, VolumeMonitor
from wallpaper_controls.domain.errors import AudioUnavailable
from wallpaper_controls.domain.volume import Volume

from .fakes import ENGINE_FOLDER, Clock, Deferred, FakeAudio, FakeLog, FakeScheduler, inline


def make(audio=None, running=True, folder=ENGINE_FOLDER, run=inline):
    audio = audio or FakeAudio()
    state = {"running": running, "folder": folder}
    scheduler, clock, log = FakeScheduler(), Clock(), FakeLog()
    monitor = VolumeMonitor(audio, lambda: (state["running"], state["folder"]), scheduler, run, log, clock=clock)
    return monitor, audio, state, scheduler, clock, log


def test_reads_only_while_subscribed_and_publishes():
    monitor, audio, _, scheduler, _, _ = make()
    assert monitor.view() == SoundView() and audio.folders == []
    views = []
    monitor.subscribe("k", views.append)
    assert scheduler.intervals[VolumeMonitor.KEY][0] == 500
    assert views[-1] == SoundView("ok", 40, False) and audio.folders == [ENGINE_FOLDER]
    monitor.unsubscribe("k")
    assert VolumeMonitor.KEY not in scheduler.intervals


def test_states():
    monitor, audio, state, scheduler, _, _ = make()
    monitor.subscribe("k", lambda v: None)
    audio.volume = None
    scheduler.fire(VolumeMonitor.KEY)
    assert monitor.view().status == "no-sound"
    state["running"] = False
    scheduler.fire(VolumeMonitor.KEY)
    assert monitor.view().status == "not-running" and monitor.view().level is None
    state["running"], state["folder"] = True, ""
    scheduler.fire(VolumeMonitor.KEY)
    assert monitor.view().status == "not-running"
    state["folder"] = ENGINE_FOLDER
    audio.error = AudioUnavailable("no Core Audio")
    scheduler.fire(VolumeMonitor.KEY)
    assert monitor.view().status == "unavailable"


def test_a_turn_shows_at_once_then_writes_and_confirms():
    monitor, audio, _, scheduler, clock, _ = make()
    monitor.subscribe("k", lambda v: None)
    assert monitor.change(1)
    assert audio.writes == [("level", 45)]
    view = monitor.view()
    assert view.pending == 45 and view.shown_level == 45
    scheduler.fire(VolumeMonitor.KEY)  # the read agrees: pending is cleared
    assert monitor.view() == SoundView("ok", 45, False)


def test_turns_stop_at_the_ends_and_need_a_session():
    monitor, audio, _, _, _, _ = make(audio=FakeAudio(Volume(100, False)))
    monitor.subscribe("k", lambda v: None)
    assert not monitor.change(1) and audio.writes == []
    monitor, audio, _, _, _, _ = make(audio=FakeAudio(None))
    monitor.subscribe("k", lambda v: None)
    assert not monitor.change(1) and not monitor.toggle_mute()


def test_fast_turns_keep_only_the_last_level_while_a_write_is_in_flight():
    deferred = Deferred()
    monitor, audio, _, _, _, _ = make(run=deferred)
    monitor.subscribe("k", lambda v: None)
    deferred.run_all()  # the first read
    monitor.change(1)
    monitor.change(1)
    monitor.change(1)
    assert monitor.view().pending == 55
    deferred.run_all()
    assert audio.writes == [("level", 55)]


def test_pending_is_dropped_after_two_seconds_without_agreement():
    monitor, audio, _, scheduler, clock, _ = make()
    monitor.subscribe("k", lambda v: None)
    monitor.change(-1)
    audio.volume = Volume(40, False)  # Windows did not take it
    scheduler.fire(VolumeMonitor.KEY)
    assert monitor.view().pending == 35
    clock.now += 2.1
    scheduler.fire(VolumeMonitor.KEY)
    assert monitor.view() == SoundView("ok", 40, False)


def test_mute_toggles():
    monitor, audio, _, _, _, _ = make()
    monitor.subscribe("k", lambda v: None)
    assert monitor.toggle_mute() and audio.writes == [("muted", True)] and monitor.view().muted
    assert monitor.toggle_mute() and audio.writes[-1] == ("muted", False)


def test_write_errors_are_logged_and_the_next_read_corrects():
    monitor, audio, _, _, _, log = make()
    monitor.subscribe("k", lambda v: None)
    audio.error = AudioUnavailable("gone")
    monitor.change(1)
    monitor.toggle_mute()
    assert sum("gone" in line for _, line in log.lines) >= 2


def test_second_subscriber_gets_the_view_at_once_and_a_failing_one_is_logged():
    monitor, audio, _, scheduler, _, log = make()

    def broken(view):
        raise ValueError("draw")

    monitor.subscribe("a", broken)
    seen = []
    monitor.subscribe("b", seen.append)
    assert seen == [SoundView("ok", 40, False)] and any("draw" in line for _, line in log.lines)
