"""The simulated Wallpaper Engine behaves like the contract says the real one does."""

import io

import pytest
from PIL import Image

from wallpaper_controls.adapters.simulator import SIM_FOLDER, Simulation, png_bytes
from wallpaper_controls.application.engine import Engine
from wallpaper_controls.domain import commands
from wallpaper_controls.domain.current import parse_config
from wallpaper_controls.domain.errors import NotRunning
from wallpaper_controls.domain.volume import Volume


def test_png_bytes_is_a_real_png():
    with Image.open(io.BytesIO(png_bytes(8, 6, (0, 0, 0), (255, 255, 255), (255, 0, 0)))) as img:
        assert img.size == (8, 6) and img.mode == "RGB"


def test_commands_change_the_simulated_state():
    sim = Simulation()
    engine = Engine(sim.processes, sim.runner)
    night = next(w for w in sim.wallpapers if w.title == "Night Market")
    engine.send(commands.open_wallpaper(night.project_file, 1))
    current = parse_config(sim.files.read_config(sim.installation()))
    assert current.folder(1) == night.folder_id and current.folder(0) != night.folder_id
    engine.send(commands.open_wallpaper(night.project_file, None))
    assert set(parse_config(sim.config()).folders.values()) == {night.folder_id}
    engine.send(commands.pause())
    engine.send(commands.mute())
    assert sim.paused and sim.muted
    engine.send(commands.play())
    engine.send(commands.unmute())
    assert not sim.paused and not sim.muted
    assert engine.send(commands.get_wallpaper(1)).stdout.strip().endswith("scene.pkg")
    assert len(sim.commands) == 7


def test_unknown_files_and_verbs_fail_and_not_running_sends_nothing():
    sim = Simulation()
    assert sim.execute(["x", "-control", "openWallpaper", "-file", "C:\\nowhere\\project.json"]).code == 1
    assert sim.execute(["x", "-control", "stop"]).code == 1
    assert sim.runner.run(["C:\\other\\wallpaper64.exe", "-control", "pause"], 1).code == 1
    sim.running = False
    with pytest.raises(NotRunning):
        Engine(sim.processes, sim.runner).send(commands.pause())
    assert sim.processes.executable(4242) is None


def test_files_and_audio():
    sim = Simulation()
    inst = sim.files.locate("")
    assert inst.folder == SIM_FOLDER and sim.files.config_stamp(inst) == 1.0
    papers = sim.files.scan(inst)
    with_preview = [w for w in papers if w.preview_file]
    assert len(papers) == 7 and len(with_preview) == 6
    assert sim.files.read_preview(with_preview[0]).startswith(b"\x89PNG") and sim.files.preview_stamp(with_preview[0])
    no_preview = next(w for w in papers if not w.preview_file)
    assert sim.files.read_preview(no_preview) is None and sim.files.preview_stamp(no_preview) is None
    assert sim.audio.read(SIM_FOLDER) == Volume(40, False)
    sim.audio.set_level(SIM_FOLDER, 55)
    sim.audio.set_muted(SIM_FOLDER, True)
    assert sim.audio.read(SIM_FOLDER) == Volume(55, True)
    assert sim.audio.read("C:\\elsewhere") is None
    sim.has_sound = False
    assert sim.audio.read(SIM_FOLDER) is None
    sim.audio.set_level(SIM_FOLDER, 10)
    sim.installed = False
    assert sim.files.locate("") is None
