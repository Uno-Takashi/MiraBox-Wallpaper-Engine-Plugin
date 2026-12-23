"""The plugin folder: the manifest's images exist at the sizes MiraBox Stream Dock uses (verified on a device by the
sibling plugins), the chosen icons have their sources, the renderer's base pictures exist, and the property
inspector binds exactly the settings the plugin reads."""

from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import Image

from wallpaper_controls.adapters.streamdock.actions import ACTIONS, PREFIX
from wallpaper_controls.adapters.streamdock.actions.command_key import VERBS

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "com.unotakashi.wallpaperengine.sdPlugin"
MANIFEST = json.loads((PLUGIN / "manifest.json").read_text(encoding="utf-8"))
SETTINGS = {"theme", "wallpaper", "monitor", "previews", "folder"}  # "selected" is saved by the knob itself


def png(path: str) -> Path:
    return PLUGIN / (path if path.endswith(".png") else path + ".png")


def test_every_image_exists_at_its_size():
    expected = {MANIFEST["Icon"]: (144, 144), MANIFEST["CategoryIcon"]: (56, 56)}
    for action in MANIFEST["Actions"]:
        expected[action["Icon"]] = (72, 72)
        knob_only = action["Controllers"] == ["Knob"]
        for state in action["States"]:
            expected[state["Image"]] = (176, 112) if knob_only else (144, 144)
    for path, size in expected.items():
        with Image.open(png(path)) as img:
            assert img.format == "PNG" and img.size == size, path


def test_every_image_comes_from_a_chosen_svg():
    names = {Path(p).stem for p in [MANIFEST["Icon"], MANIFEST["CategoryIcon"]]}
    names |= {Path(p).stem for a in MANIFEST["Actions"] for p in [a["Icon"]] + [s["Image"] for s in a["States"]]}
    names |= {f"key-{kind}-mono" for kind in VERBS}  # the renderer's base pictures for the mono and grey themes
    for name in names:
        assert (ROOT / "design" / "final" / f"{name}.svg").is_file(), name
        assert (PLUGIN / "static" / "img" / f"{name}.png").is_file(), name


def test_the_actions_match_the_controls():
    assert [a["UUID"] for a in MANIFEST["Actions"]] == [PREFIX + kind for kind in ACTIONS]
    controllers = {a["UUID"][len(PREFIX) :]: a["Controllers"] for a in MANIFEST["Actions"]}
    assert controllers["browse"] == controllers["volume"] == ["Knob"] and controllers["current"] == ["Keypad", "Knob"]
    for kind in ("pause", "play", "mute", "unmute", "favourite"):
        assert controllers[kind] == ["Keypad"]
    for action in MANIFEST["Actions"]:
        assert action["UserTitleEnabled"] is False and (PLUGIN / action["PropertyInspectorPath"]).is_file()


def test_the_property_inspector_binds_the_settings_the_plugin_reads():
    html = (PLUGIN / "propertyInspector" / "index.html").read_text(encoding="utf-8")
    assert set(re.findall(r'data-setting="([^"]+)"', html)) == SETTINGS
    settings = (ROOT / "src" / "wallpaper_controls" / "adapters" / "streamdock" / "settings.py").read_text("utf-8")
    for key in SETTINGS | {"selected"}:
        assert f'raw.get("{key}")' in settings, key
    defaults = dict(re.findall(r'data-setting="([^"]+)" data-default="([^"]*)"', html))
    assert defaults == {"wallpaper": "", "monitor": "", "previews": "everyone", "theme": "mono", "folder": ""}
    options = set(re.findall(r'<option value="([^"]*)"', html))
    assert {"mono", "gradient", "grey", "everyone", "all"} <= options


def test_the_property_inspector_speaks_the_plugins_protocol_and_inserts_text_safely():
    js = (PLUGIN / "propertyInspector" / "pi.js").read_text(encoding="utf-8")
    assert 'request("describe")' in js and 'request("refresh")' in js and "payload.describe" in js
    assert 'event: "setSettings"' in js and "textContent" in js and "innerHTML" not in js
