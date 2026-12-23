"""Wallpaper Engine's audio sessions on Windows, with fake COM objects (runs on any system)."""

import pytest

from wallpaper_controls.adapters.audio.unsupported import UnsupportedAppVolume
from wallpaper_controls.adapters.audio.windows import WindowsAppVolume, inside
from wallpaper_controls.domain.errors import AudioUnavailable
from wallpaper_controls.domain.volume import Volume

ENGINE = r"C:\Steam\steamapps\common\wallpaper_engine"


class FakeSession:
    def __init__(self, level=0.4, muted=False, broken=False):
        self.level, self.muted, self.broken = level, muted, broken

    def GetMasterVolume(self):  # noqa: N802 (COM names)
        if self.broken:
            raise OSError("session gone")
        return self.level

    def GetMute(self):  # noqa: N802
        return 1 if self.muted else 0

    def SetMasterVolume(self, level, ctx):  # noqa: N802
        assert ctx is None
        self.level = level

    def SetMute(self, muted, ctx):  # noqa: N802
        self.muted = bool(muted)


class FakeApi:
    def __init__(self, sessions):
        self.list, self.calls = sessions, 0

    def create_enumerator(self):
        return "enumerator"

    def sessions(self, enumerator):
        assert enumerator == "enumerator"
        self.calls += 1
        return self.list


EXES = {
    10: ENGINE + r"\wallpaper64.exe",
    11: ENGINE + r"\bin\webwallpaper32.exe",
    20: r"C:\Program Files\Browser\browser.exe",
    30: None,
}


def make(sessions, clock=lambda: 0.0):
    api = FakeApi(sessions)
    return WindowsAppVolume(EXES.get, load_api=lambda: api, clock=clock), api


def test_only_wallpaper_engine_sessions_are_read_and_changed():
    we, helper, browser, unknown, system = (
        FakeSession(0.45),
        FakeSession(0.9),
        FakeSession(0.7),
        FakeSession(),
        FakeSession(),
    )
    volume, _ = make([(0, system), (20, browser), (10, we), (11, helper), (30, unknown)])
    assert volume.read(ENGINE) == Volume(45, False)
    volume.set_level(ENGINE, 60)
    volume.set_muted(ENGINE, True)
    assert we.level == helper.level == 0.6 and we.muted and helper.muted
    assert browser.level == 0.7 and not browser.muted and system.level == 0.4


def test_no_session_reads_none_and_changes_nothing():
    browser = FakeSession(0.7)
    volume, _ = make([(20, browser)])
    assert volume.read(ENGINE) is None
    volume.set_level(ENGINE, 10)
    assert browser.level == 0.7


def test_the_match_is_kept_for_two_seconds_and_dropped_on_failure():
    now = [0.0]
    session = FakeSession(0.5)
    volume, api = make([(10, session)], clock=lambda: now[0])
    volume.read(ENGINE)
    volume.read(ENGINE)
    assert api.calls == 1
    now[0] = 3.0
    volume.read(ENGINE)
    assert api.calls == 2
    session.broken = True
    with pytest.raises(AudioUnavailable, match="session gone"):
        volume.read(ENGINE)
    session.broken = False
    volume.read(ENGINE)
    assert api.calls == 3


def test_a_missing_binding_or_core_audio_is_unavailable():
    def missing():
        raise ImportError("no comtypes")

    with pytest.raises(AudioUnavailable, match="binding missing"):
        WindowsAppVolume(EXES.get, load_api=missing).read(ENGINE)

    def broken():
        raise OSError("no audio service")

    with pytest.raises(AudioUnavailable, match="not available"):
        WindowsAppVolume(EXES.get, load_api=broken).read(ENGINE)


def test_a_hung_worker_times_out():
    import threading

    gate = threading.Event()

    class Slow(FakeApi):
        def sessions(self, enumerator):
            gate.wait(2)
            return []

    volume = WindowsAppVolume(EXES.get, load_api=lambda: Slow([]), timeout=0.05)
    with pytest.raises(AudioUnavailable, match="did not answer"):
        volume.read(ENGINE)
    gate.set()


def test_inside():
    assert inside(ENGINE + r"\wallpaper64.exe", ENGINE) and inside(
        "c:/steam/steamapps/common/wallpaper_engine/x.exe", ENGINE
    )
    assert not inside(ENGINE + "2\\x.exe", ENGINE) and not inside(None, ENGINE) and not inside("x", "")


def test_unsupported_elsewhere():
    volume = UnsupportedAppVolume()
    for call in (
        lambda: volume.read(ENGINE),
        lambda: volume.set_level(ENGINE, 1),
        lambda: volume.set_muted(ENGINE, True),
    ):
        with pytest.raises(AudioUnavailable, match="Windows"):
            call()
