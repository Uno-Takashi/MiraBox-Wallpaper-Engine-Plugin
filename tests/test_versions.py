"""One version everywhere: pyproject.toml, the plugin's manifest.json and _version.py (the release checks the tag)."""

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_versions_agree():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    manifest = json.loads((ROOT / "com.unotakashi.wallpaperengine.sdPlugin" / "manifest.json").read_text("utf-8"))[
        "Version"
    ]
    module = re.search(
        r'VERSION = "([^"]+)"', (ROOT / "src" / "wallpaper_controls" / "_version.py").read_text("utf-8")
    ).group(1)
    assert project == manifest == module


def test_the_python_version_is_pinned_to_3_12():
    assert (ROOT / ".python-version").read_text().strip().startswith("3.12.")
    assert 'requires-python = ">=3.12,<3.13"' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")
