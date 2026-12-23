"""Reading Wallpaper Engine's files (fixtures written from the documentation; read-only; limits; no pairing secret)."""

import json
import os
from dataclasses import replace
from pathlib import Path

import pytest

from wallpaper_controls.adapters.wallpaper_engine import files as f
from wallpaper_controls.application.ports import Installation
from wallpaper_controls.domain.wallpapers import BUNDLED, OWN, WORKSHOP


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def tree(tmp_path):
    engine = tmp_path / "wallpaper_engine"
    workshop = tmp_path / "workshop" / "431960"
    engine.mkdir()
    write_json(
        engine / "config.json",
        {
            "WsiAccount": {"general": {}},
            "someone": {
                "browser": {"pairingguid": "SECRET-PAIRING-GUID", "explore": {}},
                "general": {"wallpaperconfig": {"selectedwallpapers": {"Monitor0": {"file": "C:/x/1/scene.pkg"}}}},
            },
        },
    )
    item = workshop / "2000000001"
    write_json(
        item / "project.json",
        {"title": "Aurora", "type": "scene", "preview": "preview.jpg", "contentrating": "Everyone"},
    )
    (item / "preview.jpg").write_bytes(b"\xff\xd8 jpeg bytes")
    write_json(workshop / "2000000002" / "project.json", {"title": "Escaping", "preview": "../../secret.txt"})
    (workshop / "2000000003").mkdir()  # no project.json
    write_json(workshop / "notanumber" / "project.json", {"title": "Odd folder"})
    (workshop / "2000000004").mkdir()
    (workshop / "2000000004" / "project.json").write_text("{broken", encoding="utf-8")
    (workshop / "a file").write_text("not a folder")
    write_json(
        engine / "projects" / "defaultprojects" / "builtin" / "project.json", {"title": "Built-in", "type": "web"}
    )
    write_json(engine / "projects" / "myprojects" / "mine" / "project.json", {"title": "Mine", "preview": "p.gif"})
    (tmp_path / "secret.txt").write_text("not a picture")
    installation = Installation(str(engine), str(workshop), str(engine / "config.json"))
    return tmp_path, installation


def test_config_is_read_without_the_browser_object(tree):
    _, installation = tree
    files = f.LocalFiles(locate=lambda folder: installation)
    data = files.read_config(installation)
    text = json.dumps(data)
    assert "SECRET-PAIRING-GUID" not in text and "browser" not in text
    assert data["someone"]["general"]["wallpaperconfig"]["selectedwallpapers"]["Monitor0"]["file"] == "C:/x/1/scene.pkg"
    assert files.config_stamp(installation) == os.stat(installation.config_file).st_mtime_ns
    assert files.locate("x") is installation


def test_unreadable_configs(tree):
    _, installation = tree
    files = f.LocalFiles(locate=lambda folder: None)
    Path(installation.config_file).write_text("[1, 2]")
    assert files.read_config(installation) is None  # not an object
    Path(installation.config_file).write_text("{not json")
    assert files.read_config(installation) is None
    Path(installation.config_file).write_bytes(b"\xff\xfe\x00bad")
    assert files.read_config(installation) is None
    Path(installation.config_file).unlink()
    assert files.read_config(installation) is None and files.config_stamp(installation) is None


def test_a_bom_is_accepted(tree):
    _, installation = tree
    Path(installation.config_file).write_bytes(b"\xef\xbb\xbf" + json.dumps({"a": {"b": 1}}).encode())
    assert f.LocalFiles().read_config(installation) == {"a": {"b": 1}}


def test_a_too_large_config_is_not_read(tree, monkeypatch):
    _, installation = tree
    monkeypatch.setattr(f, "MAX_CONFIG", 10)
    assert f.LocalFiles().read_config(installation) is None


def test_scan_finds_the_three_sources_and_skips_bad_items(tree):
    _, installation = tree
    found = {w.key: w for w in f.LocalFiles().scan(installation)}
    assert set(found) == {
        "workshop/2000000001",
        "workshop/2000000002",
        "workshop/notanumber",
        "bundled/builtin",
        "own/mine",
    }
    aurora = found["workshop/2000000001"]
    assert aurora.title == "Aurora" and aurora.source == WORKSHOP and aurora.workshop_id == "2000000001"
    assert aurora.preview_file.endswith("preview.jpg") and aurora.project_file.endswith("project.json")
    assert aurora.everyone
    assert found["workshop/2000000002"].preview_file == ""  # a preview outside the item's folder is refused
    assert found["workshop/notanumber"].workshop_id == ""
    assert found["bundled/builtin"].source == BUNDLED and found["bundled/builtin"].kind == "web"
    assert found["own/mine"].source == OWN and found["own/mine"].preview_file == ""  # p.gif does not exist


def test_scan_without_workshop_or_projects(tmp_path):
    engine = tmp_path / "e"
    engine.mkdir()
    assert f.LocalFiles().scan(Installation(str(engine), "", str(engine / "config.json"))) == []


def test_previews_are_read_inside_the_item_folder_only(tree):
    root, installation = tree
    files = f.LocalFiles()
    aurora = next(w for w in files.scan(installation) if w.key == "workshop/2000000001")
    assert files.read_preview(aurora) == b"\xff\xd8 jpeg bytes"
    assert files.preview_stamp(aurora) is not None
    escaped = replace(aurora, preview_file=str(root / "secret.txt"))
    assert files.read_preview(escaped) is None and files.preview_stamp(escaped) is None
    assert files.read_preview(replace(aurora, preview_file="")) is None
    assert files.read_preview(replace(aurora, preview_file=str(Path(aurora.folder) / "gone.jpg"))) is None


def test_a_too_large_preview_is_not_read(tree, monkeypatch):
    _, installation = tree
    files = f.LocalFiles()
    aurora = next(w for w in files.scan(installation) if w.key == "workshop/2000000001")
    monkeypatch.setattr(f, "MAX_PREVIEW", 4)
    assert files.read_preview(aurora) is None and files.preview_stamp(aurora) is None


def test_deeply_nested_json_is_skipped_not_fatal(tree):
    root, installation = tree
    bomb = "[" * 100_000 + "]" * 100_000  # 200 KB: json raises RecursionError, not ValueError
    item = Path(installation.workshop) / "2000000009"
    item.mkdir()
    (item / "project.json").write_text(bomb, encoding="utf-8")
    keys = {w.key for w in f.LocalFiles().scan(installation)}
    assert "workshop/2000000001" in keys and "workshop/2000000009" not in keys
    Path(installation.config_file).write_text(bomb, encoding="utf-8")
    assert f.LocalFiles().read_config(installation) is None


def test_one_failing_item_does_not_stop_the_scan(tree, monkeypatch):
    _, installation = tree
    real = f.LocalFiles._wallpaper

    def flaky(self, source, folder):
        if folder.name == "2000000002":
            raise RuntimeError("odd item")
        return real(self, source, folder)

    monkeypatch.setattr(f.LocalFiles, "_wallpaper", flaky)
    keys = {w.key for w in f.LocalFiles().scan(installation)}
    assert "workshop/2000000001" in keys and "workshop/2000000002" not in keys


def test_a_too_large_project_is_skipped(tree, monkeypatch):
    _, installation = tree
    monkeypatch.setattr(f, "MAX_PROJECT", 5)
    assert f.LocalFiles().scan(installation) == []


def test_at_most_max_items_per_source(tree, monkeypatch):
    _, installation = tree
    monkeypatch.setattr(f, "MAX_ITEMS", 1)
    assert len([w for w in f.LocalFiles().scan(installation) if w.source == WORKSHOP]) == 1


@pytest.mark.skipif(os.name == "nt", reason="symbolic links need privileges on Windows")
def test_a_symlinked_preview_that_escapes_is_refused(tree):
    root, installation = tree
    item = Path(installation.workshop) / "2000000005"
    item.mkdir()
    write_json(item / "project.json", {"title": "Link", "preview": "preview.jpg"})
    os.symlink(root / "secret.txt", item / "preview.jpg")
    link = next(w for w in f.LocalFiles().scan(installation) if w.key == "workshop/2000000005")
    assert link.preview_file == ""
