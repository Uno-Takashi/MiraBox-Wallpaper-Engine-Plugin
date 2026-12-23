"""The composition roots: the plugin is wired from the simulator or this PC; a bad simulator setting stops it."""

import pytest

import wallpaper_controls
from wallpaper_controls import library
from wallpaper_controls import main as plugin_main
from wallpaper_controls.adapters.audio.unsupported import UnsupportedAppVolume
from wallpaper_controls.adapters.audio.windows import WindowsAppVolume
from wallpaper_controls.adapters.wallpaper_engine.files import LocalFiles


@pytest.mark.parametrize(
    ("value", "on"), [("1", True), ("on", True), ("TRUE", True), ("", False), ("0", False), ("off", False)]
)
def test_simulator_setting(value, on):
    assert library.simulator_requested({library.SIMULATOR_ENV: value}) is on


def test_a_bad_simulator_setting_is_refused():
    with pytest.raises(library.SimulatorSetting):
        library.simulator_requested({library.SIMULATOR_ENV: "maybe"})


def test_services_for_this_pc_and_the_simulator(monkeypatch):
    monkeypatch.delenv(library.SIMULATOR_ENV, raising=False)
    real = library.open_services(platform="linux")
    assert (
        isinstance(real.files, LocalFiles) and isinstance(real.audio, UnsupportedAppVolume) and real.simulation is None
    )
    assert isinstance(library.open_services(False, platform="win32").audio, WindowsAppVolume)
    sim = library.open_services(True)
    assert sim.simulation is not None and library.engine(sim).running() is not None
    monkeypatch.setenv(library.SIMULATOR_ENV, "1")
    assert library.open_services().simulation is not None


def test_the_package_exports():
    assert wallpaper_controls.__version__ == "0.1.0"
    assert wallpaper_controls.commands.pause().verb == "pause"


def test_build_plugin_wires_every_action(tmp_path):
    plugin = plugin_main.build_plugin(1, "uuid", "registerPlugin", services=library.open_services(True), connect=False)
    for kind in ("pause", "play", "mute", "unmute", "favourite", "current", "browse", "volume"):
        assert plugin._create_action(f"com.unotakashi.wallpaperengine.{kind}", kind, {}, plugin) is not None
    assert plugin._create_action("com.unotakashi.wallpaperengine.stop", "x", {}, plugin) is None
    assert plugin._create_action("com.other.pause", "x", {}, plugin) is None
    assert plugin_main.images_folder().joinpath("key-pause.png").is_file()


def test_images_folder_when_frozen(monkeypatch, tmp_path):
    monkeypatch.setattr(plugin_main.sys, "frozen", True, raising=False)
    monkeypatch.setattr(plugin_main.sys, "executable", str(tmp_path / "WallpaperControls.exe"))
    assert plugin_main.images_folder() == tmp_path / "static" / "img"


def test_main_waits_until_stopped_and_refuses_bad_settings(monkeypatch):
    class Stopped:
        def __init__(self):
            self.stopped = type("E", (), {"wait": lambda self: None})()

    built = []
    monkeypatch.setattr(plugin_main, "sleep", lambda s: None)
    monkeypatch.setattr(plugin_main, "build_plugin", lambda *a, **k: built.append(a) or Stopped())
    argv = ["-port", "1", "-pluginUUID", "u", "-registerEvent", "r", "-info", "{}"]
    plugin_main.main(argv)
    assert built == [(1, "u", "r")]

    def refuse(*a, **k):
        raise library.SimulatorSetting("bad")

    monkeypatch.setattr(plugin_main, "build_plugin", refuse)
    with pytest.raises(SystemExit) as stop:
        plugin_main.main(argv)
    assert stop.value.code == 2
    with pytest.raises(SystemExit):
        plugin_main.main([])


def test_start_thread_runs_the_job():
    import threading

    done = threading.Event()
    plugin_main.start_thread(done.set)
    assert done.wait(2)
