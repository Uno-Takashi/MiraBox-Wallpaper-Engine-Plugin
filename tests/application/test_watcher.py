"""The watcher: polls only while someone watches, re-reads config.json only when it changed, rescans the library."""

from wallpaper_controls.application.watcher import EngineView, Watcher
from wallpaper_controls.domain.current import CurrentWallpapers

from .fakes import ENGINE_FOLDER, Clock, Deferred, FakeFiles, FakeLog, FakeProcesses, FakeScheduler, inline, paper

A, B, C = paper(1, "Aurora"), paper(2, "Tidal"), paper(3, "Night")


def make(files=None, processes=None, run=inline, clock=None):
    files = files or FakeFiles([B, A, C], {0: A, 1: B})
    processes = processes or FakeProcesses()
    scheduler, log, clock = FakeScheduler(), FakeLog(), clock or Clock()
    w = Watcher(files, processes, scheduler, run, log, clock=clock)
    return w, files, processes, scheduler, clock, log


def test_nothing_is_polled_until_someone_subscribes():
    w, files, processes, scheduler, _, _ = make()
    assert w.view() == EngineView() and processes.calls == 0 and scheduler.intervals == {}


def test_the_first_subscriber_starts_polling_and_gets_a_view():
    w, files, processes, scheduler, _, _ = make()
    views = []
    w.subscribe("a", views.append)
    assert Watcher.KEY in scheduler.intervals and scheduler.intervals[Watcher.KEY][0] == 1500
    view = views[-1]
    assert view.installed and view.running and view.scanned and view.folder == ENGINE_FOLDER
    assert [p.title for p in view.library] == ["Aurora", "Night", "Tidal"]
    assert view.current == CurrentWallpapers({0: A.folder_id, 1: B.folder_id})
    assert view.monitors() == (0, 1) and view.on_monitor(1) == B and view.find(C.key) == C
    assert view.known(0) and not view.known(5)


def test_config_is_read_again_only_when_it_changed():
    w, files, _, scheduler, _, _ = make()
    views = []
    w.subscribe("a", views.append)
    reads = files.config_reads
    scheduler.fire(Watcher.KEY)
    assert files.config_reads == reads and len(views) == 1  # nothing changed: no new view
    files.select({0: C, 1: C})
    scheduler.fire(Watcher.KEY)
    assert files.config_reads == reads + 1 and views[-1].on_monitor(0) == C


def test_running_changes_are_published():
    w, files, processes, scheduler, _, _ = make()
    views = []
    w.subscribe("a", views.append)
    processes.running = False
    scheduler.fire(Watcher.KEY)
    assert views[-1].running is False


def test_a_failed_read_keeps_the_last_selection_for_two_polls_then_shows_unknown():
    w, files, _, scheduler, _, _ = make()
    views = []
    w.subscribe("a", views.append)
    files.config, files.stamp = None, 9.0  # mid-write
    scheduler.fire(Watcher.KEY)
    scheduler.fire(Watcher.KEY)
    assert w.view().current is not None
    scheduler.fire(Watcher.KEY)
    assert w.view().current is None
    files.select({0: B})
    scheduler.fire(Watcher.KEY)
    assert w.view().on_monitor(0) == B


def test_the_library_is_rescanned_every_minute():
    w, files, _, scheduler, clock, _ = make()
    w.subscribe("a", lambda v: None)
    assert files.scans == 1
    clock.now += 30
    scheduler.fire(Watcher.KEY)
    assert files.scans == 1
    clock.now += 31
    scheduler.fire(Watcher.KEY)
    assert files.scans == 2
    w.refresh()
    assert files.scans == 3


def test_not_installed():
    files = FakeFiles([A])
    files.installation = None
    w, *_ = make(files=files)
    w.subscribe("a", lambda v: None)
    view = w.view()
    assert not view.installed and view.library == () and view.current is None and not view.scanned


def test_the_folder_setting_relocates():
    w, files, _, scheduler, _, _ = make()
    w.subscribe("a", lambda v: None)
    w.set_folder(r"D:\Games\wallpaper_engine")
    assert files.located[-1] == r"D:\Games\wallpaper_engine"
    count = len(files.located)
    w.set_folder(r"D:\Games\wallpaper_engine")  # unchanged: no new search
    scheduler.fire(Watcher.KEY)
    assert len(files.located) == count


def test_not_found_is_searched_again_on_each_poll():
    files = FakeFiles([A])
    files.installation = None
    w, files, _, scheduler, _, _ = make(files=files)
    w.subscribe("a", lambda v: None)
    scheduler.fire(Watcher.KEY)
    assert len(files.located) == 2


def test_the_last_unsubscribe_stops_polling():
    w, _, _, scheduler, _, _ = make()
    w.subscribe("a", lambda v: None)
    w.subscribe("b", lambda v: None)
    w.unsubscribe("a")
    assert Watcher.KEY in scheduler.intervals
    w.unsubscribe("b")
    w.unsubscribe("never")
    assert Watcher.KEY not in scheduler.intervals


def test_polls_do_not_overlap():
    deferred = Deferred()
    w, files, processes, scheduler, _, _ = make(run=deferred)
    w.subscribe("a", lambda v: None)
    scheduler.fire(Watcher.KEY)  # the first poll has not run yet: no second one queued
    assert len(deferred.jobs) == 1
    deferred.run_all()
    assert processes.calls == 1


def test_errors_are_logged_and_polling_goes_on():
    w, files, processes, scheduler, _, log = make()
    processes.error = RuntimeError("psutil broke")
    w.subscribe("a", lambda v: None)
    assert any("psutil broke" in line for _, line in log.lines)
    processes.error = None
    scheduler.fire(Watcher.KEY)
    assert w.view().running is True


def test_a_failing_scan_keeps_the_view_and_waits_for_the_next_rescan():
    files = FakeFiles([A], {0: A})
    w, files, processes, scheduler, clock, log = make(files=files)

    def broken(installation):
        files.scans += 1
        raise RecursionError("maximum recursion depth exceeded")

    files.scan = broken
    views = []
    w.subscribe("a", views.append)
    assert views and views[-1].installed and views[-1].running and views[-1].current is not None  # still published
    errors = sum(level == "error" for level, _ in log.lines)
    scheduler.fire(Watcher.KEY)
    scheduler.fire(Watcher.KEY)
    assert files.scans == 1 and sum(level == "error" for level, _ in log.lines) == errors  # not every 1.5 s
    clock.now += 61
    scheduler.fire(Watcher.KEY)
    assert files.scans == 2


def test_a_failing_subscriber_does_not_stop_the_others():
    w, files, _, scheduler, _, log = make()
    seen = []

    def broken(view):
        raise ValueError("draw failed")

    w.subscribe("a", broken)
    w.subscribe("b", seen.append)
    files.select({0: B})
    scheduler.fire(Watcher.KEY)
    assert seen and any("draw failed" in line for _, line in log.lines)
