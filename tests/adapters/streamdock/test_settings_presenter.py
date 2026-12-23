"""Settings parsing, the presenter's states and the preview store."""

import pytest

from tests.application.fakes import Deferred, FakeFiles, FakeLog, inline, paper
from wallpaper_controls.adapters.streamdock import presenter
from wallpaper_controls.adapters.streamdock.previews import LOADING, NONE, READY, PreviewStore
from wallpaper_controls.adapters.streamdock.settings import ActionSettings
from wallpaper_controls.application.volume import SoundView
from wallpaper_controls.application.watcher import EngineView
from wallpaper_controls.domain.current import CurrentWallpapers

A, HIDDEN = paper(1, "Aurora"), paper(2, "Bloom", rating="Mature")


@pytest.mark.parametrize(
    ("raw", "kind", "parsed"),
    [
        (None, "", ActionSettings()),
        ({"theme": "neon", "monitor": "x", "previews": "some"}, "favourite", ActionSettings()),
        ({"theme": "gradient", "wallpaper": " workshop/1 ", "monitor": "1", "previews": "all", "folder": " D:\\WE ",
          "selected": "own/x"}, "favourite",
         ActionSettings("gradient", "workshop/1", 1, True, "D:\\WE", "own/x")),
        ({}, "current", ActionSettings(monitor=0)),
        ({"monitor": ""}, "current", ActionSettings(monitor=0)),
        ({"wallpaper": 5, "folder": ["x"]}, "favourite", ActionSettings()),
    ],
)  # fmt: skip
def test_settings(raw, kind, parsed):
    assert ActionSettings.parse(raw, kind) == parsed


def view(**kw):
    base = dict(
        installed=True,
        running=True,
        current=CurrentWallpapers({0: A.folder_id}),
        library=(A, HIDDEN),
        scanned=True,
        folder="C:\\WE",
    )
    base.update(kw)
    return EngineView(**base)


def test_favourite_states():
    config = ActionSettings(wallpaper=A.key, monitor=0)
    ready = (READY, object())
    assert presenter.favourite_picture(view(), config, ready, False).current
    assert presenter.favourite_picture(view(installed=False), config, ready, False).caption == "SET UP"
    assert presenter.favourite_picture(view(), ActionSettings(), ready, False).caption == "SET UP"
    missing = presenter.favourite_picture(view(), ActionSettings(wallpaper="own/x"), ready, False)
    assert missing.caption == "MISSING" and missing.placeholder == "missing"
    loading = presenter.favourite_picture(
        view(scanned=False, library=()), ActionSettings(wallpaper="own/x"), ready, False
    )
    assert loading.caption == ""
    hidden = presenter.favourite_picture(view(), ActionSettings(wallpaper=HIDDEN.key), ready, False)
    assert hidden.placeholder == "hidden" and hidden.caption == "HIDDEN" and hidden.preview is None
    shown = presenter.favourite_picture(view(), ActionSettings(wallpaper=HIDDEN.key, previews_all=True), ready, False)
    assert shown.preview is ready[1]
    assert presenter.favourite_picture(view(), config, (LOADING, None), False).caption == ""
    assert presenter.favourite_picture(view(), config, (NONE, None), False).caption == "NO PREVIEW"
    gone = presenter.favourite_picture(view(), ActionSettings(wallpaper=A.key, monitor=3), ready, False)
    assert gone.caption == "NO MONITOR" and gone.tone == "warn"
    assert (
        presenter.browser_picture(view(), ActionSettings(selected=A.key, monitor=3), ready, False).caption
        == "NO MONITOR"
    )
    assert view(current=None).has_monitor(7) and view().has_monitor(None)
    off = presenter.favourite_picture(view(running=False), config, ready, True)
    assert off.dim and off.caption == "NOT RUNNING" and off.pending and not off.current


def test_browser_states():
    config = ActionSettings(selected=A.key)
    ready = (READY, object())
    shown = presenter.browser_picture(view(), config, ready, False)
    assert shown.caption == "CURRENT" and shown.current and shown.position == "1/2" and shown.badge == "ALL"
    assert presenter.browser_picture(view(current=None), config, ready, True).caption == "OPENING..."
    assert presenter.browser_picture(view(current=None), config, ready, False).caption == "SCENE"
    assert presenter.browser_picture(view(library=()), config, ready, False).caption == "NO WALLPAPERS"
    gone = presenter.browser_picture(view(installed=False, library=(), scanned=False), config, ready, False)
    assert gone.title == "Not found" and gone.caption == "SET UP" and gone.badge == "--"
    off = presenter.browser_picture(view(running=False), config, ready, False)
    assert off.caption == "NOT RUNNING" and off.faded and not off.current


def test_current_states():
    config = ActionSettings(monitor=0)
    ready = (READY, object())
    assert presenter.current_knob_picture(view(), config, ready).caption == "NOW"
    assert presenter.current_key_picture(view(), config, ready).caption == ""
    unknown = presenter.current_knob_picture(view(current=CurrentWallpapers({0: None})), config, ready)
    assert unknown.caption == "UNKNOWN" and unknown.title == "--"
    off = presenter.current_key_picture(view(running=False, current=None), config, ready)
    assert off.caption == "NOT RUNNING" and off.dim
    gone = presenter.current_knob_picture(view(installed=False), config, ready)
    assert gone.title == "Not found" and gone.badge == "--"
    assert presenter.wallpaper_on(view(), ActionSettings(monitor=None)) == A


def test_volume_states():
    assert presenter.volume_picture(SoundView("ok", 45, False), ActionSettings()).value == "45"
    muted = presenter.volume_picture(SoundView("ok", 45, True, pending=50), ActionSettings(theme="gradient"))
    assert muted.caption == "MUTED" and muted.pending and muted.value == "50" and muted.faded
    for status, caption in (
        ("no-sound", "NO SOUND"),
        ("not-running", "NOT RUNNING"),
        ("unavailable", "NO AUDIO"),
        ("unknown", ""),
    ):
        assert presenter.volume_picture(SoundView(status), ActionSettings()).caption == caption


def test_preview_store_loads_in_the_background_and_calls_back():
    files = FakeFiles([A])
    files.previews[A.key] = b"bytes"
    deferred = Deferred()
    store = PreviewStore(files, deferred, FakeLog(), decode=lambda data: ("image", data))
    called = []
    assert store.get(A, lambda: called.append(1)) == (LOADING, None)
    assert store.get(A, lambda: called.append(2)) == (LOADING, None)
    store.get(A)
    deferred.run_all()
    assert called == [1, 2] and store.get(A) == (READY, ("image", b"bytes"))
    assert store.get(None) == (NONE, None) and store.get(paper(3, preview=False)) == (NONE, None)


def test_preview_store_failures_and_capacity():
    files = FakeFiles([A])
    log = FakeLog()

    def broken(data):
        raise ValueError("bad picture")

    store = PreviewStore(files, inline, log, decode=broken)
    assert store.get(A) == (NONE, None) and any("bad picture" in line for _, line in log.lines)
    store = PreviewStore(files, inline, log, decode=lambda data: "img", capacity=2)
    papers = [paper(n) for n in range(5)]
    store.prefetch(papers)
    assert len(store._cache) == 2

    def failing_callback():
        raise RuntimeError("draw")

    store2 = PreviewStore(files, Deferred(), log, decode=lambda d: "img")
    store2.get(A, failing_callback)
    store2._run_in_background.run_all()
    assert any("draw" in line for _, line in log.lines)
