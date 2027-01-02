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


def test_the_python_version_is_pinned_to_3_14():
    assert (ROOT / ".python-version").read_text().strip().startswith("3.14.")
    assert 'requires-python = ">=3.14,<3.15"' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")


def test_uv_uses_only_its_own_python():
    """Otherwise a Python of CI's Windows image is bundled, which the licence texts and lists do not describe."""
    settings = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["uv"]
    assert settings["python-preference"] == "only-managed"
