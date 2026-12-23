"""The release packaging: scripts/package.py, the PyInstaller specs, the manifest's names and the notices.

Most tests build a small repository in a temporary folder, so they check the packaging rules on their own; the tests
named "this repository" check the real files.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import stat
import tarfile
import tomllib
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("package", ROOT / "scripts" / "package.py")
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)

VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
ACTIONS = ("pause", "play", "mute", "unmute", "favourite", "current", "browse", "volume")


def licences(tmp_path, platform="windows-x86_64"):
    f = tmp_path / f"THIRD_PARTY_LICENSES-{platform}.txt"
    f.write_text(f"Third-party licences of the Wallpaper Engine Controls 1.2.3 binaries for {platform}\n...\n")
    return [f]


@pytest.fixture
def repo(tmp_path):
    """A small copy of the repository with the litter a local run leaves in the plugin folder."""
    root = tmp_path / "repo"
    for name in ("pyproject.toml", "LICENSE", "THIRD_PARTY_NOTICES.md"):
        root.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, root / name)
    (root / package.VERSION_FILE).parent.mkdir(parents=True)
    (root / package.VERSION_FILE).write_text(f'VERSION = "{VERSION}"\n', encoding="utf-8")
    folder = root / package.PLUGIN
    files = {
        "manifest.json": json.dumps({"Version": VERSION, "CodePathWin": package.WIN_EXE}),
        "propertyInspector/index.html": "<html></html>",
        "static/img/plugin.png": "png",
        "logs/plugin.log": "a log",
        "something.env": "secret",
        "propertyInspector/.env.local": "secret",
        "static/img/Thumbs.db": "explorer",
        "static/img/desktop.ini": "explorer",
        package.WIN_EXE: "an old copy",
    }
    for name, text in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")
    return root


@pytest.fixture
def exe(tmp_path):
    path = tmp_path / "WallpaperControls.exe"
    path.write_bytes(b"MZ windows")
    return path


def test_the_versions_agree_in_this_repository():
    assert package.check_version(None) == VERSION == package.check_version("v" + VERSION)


def test_a_wrong_tag_or_disagreeing_files_fail(repo):
    with pytest.raises(SystemExit, match="does not match"):
        package.check_version("v9.9.9", repo)
    (repo / package.VERSION_FILE).write_text('VERSION = "0.0.0-other"\n', encoding="utf-8")
    with pytest.raises(SystemExit, match="mismatch"):
        package.check_version(None, repo)
    (repo / package.PLUGIN / "manifest.json").unlink()
    with pytest.raises(SystemExit, match="manifest.json carries the version"):
        package.check_version(None, repo)


def test_the_plugin_zip(tmp_path, repo, exe):
    out = package.package_plugin(exe, tmp_path / "out.zip", True, licences(tmp_path), repo)
    with zipfile.ZipFile(out) as z:
        names = set(z.namelist())
        p = package.PLUGIN
        assert names == {
            f"{p}/manifest.json",
            f"{p}/propertyInspector/index.html",
            f"{p}/static/img/plugin.png",
            f"{p}/LICENSE",
            f"{p}/THIRD_PARTY_NOTICES.md",
            f"{p}/THIRD_PARTY_LICENSES.txt",
            f"{p}/{package.WIN_EXE}",
        }  # no logs, .env files, OS litter or the old copy of the binary
        assert z.read(f"{p}/{package.WIN_EXE}") == b"MZ windows"
        for info in z.infolist():
            assert stat.S_IMODE(info.external_attr >> 16) in (0o644, 0o755)


def test_the_plugin_zip_needs_the_binary_and_the_licences(tmp_path, repo, exe):
    with pytest.raises(SystemExit, match="give --win"):
        package.package_plugin(None, tmp_path / "out.zip", False, licences(tmp_path), repo)
    with pytest.raises(SystemExit, match="not found"):
        package.package_plugin(tmp_path / "missing.exe", tmp_path / "out.zip", False, licences(tmp_path), repo)
    with pytest.raises(SystemExit, match="give --licenses"):
        package.package_plugin(exe, tmp_path / "out.zip", False, [], repo)
    with pytest.raises(SystemExit, match="run scripts/licenses.py"):
        package.package_plugin(exe, tmp_path / "out.zip", False, [tmp_path / "nope.txt"], repo)
    with pytest.raises(SystemExit, match="Windows build"):
        package.package_plugin(exe, tmp_path / "out.zip", True, licences(tmp_path, "linux-x86_64"), repo)
    (repo / package.PLUGIN / "manifest.json").unlink()
    with pytest.raises(SystemExit, match="manifest.json not found"):
        package.package_plugin(exe, tmp_path / "out.zip", False, licences(tmp_path), repo)


def test_the_cli_archives(tmp_path, repo):
    binary = tmp_path / "wallpaper-controls.exe"
    binary.write_bytes(b"MZ cli")
    out = package.package_cli(binary, "windows-x86_64", tmp_path / "dist", VERSION, licences(tmp_path), repo)
    folder = f"wallpaper-controls-{VERSION}-windows-x86_64"
    assert out.name == f"{folder}.zip"
    with zipfile.ZipFile(out) as z:
        names = set(z.namelist())
        assert {f"{folder}/wallpaper-controls.exe", f"{folder}/README.txt", f"{folder}/LICENSE"} <= names
        assert b"Unofficial" in z.read(f"{folder}/README.txt") and f"{folder}/THIRD_PARTY_LICENSES.txt" in names
    other = package.package_cli(binary, "linux-x86_64", tmp_path / "dist", VERSION, licences(tmp_path), repo)
    with tarfile.open(other) as tar:
        assert tar.getmember(f"wallpaper-controls-{VERSION}-linux-x86_64/wallpaper-controls.exe").mode == 0o755
    with pytest.raises(SystemExit, match="not found"):
        package.package_cli(tmp_path / "missing", "windows-x86_64", tmp_path, VERSION, licences(tmp_path), repo)


def test_main_entry(tmp_path, exe, capsys, monkeypatch):
    lic = licences(tmp_path)[0]
    out = tmp_path / "plugin.zip"
    assert package.main(["plugin", "--win", str(exe), "--licenses", str(lic), "--out", str(out), "--require-all"]) == 0
    assert out.is_file() and f"version {VERSION}" in capsys.readouterr().out
    binary = tmp_path / "wallpaper-controls.exe"
    binary.write_bytes(b"MZ")
    args = ["cli", "--binary", str(binary), "--platform", "windows-x86_64", "--licenses", str(lic)]
    assert package.main([*args, "--out-dir", str(tmp_path), "--check-tag", f"v{VERSION}"]) == 0


def test_the_manifest_of_this_repository():
    manifest = json.loads((ROOT / package.PLUGIN / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["CodePathWin"] == manifest["CodePath"] == package.WIN_EXE and "CodePathMac" not in manifest
    assert [os["Platform"] for os in manifest["OS"]] == ["windows"]
    assert [a["UUID"].rsplit(".", 1)[-1] for a in manifest["Actions"]] == list(ACTIONS)
    assert "Unofficial" in manifest["Description"]


def test_the_notices_name_what_the_binaries_bundle():
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    for bundled in ("MiraboxSpace", "psutil", "comtypes", "Pillow", "websocket-client", "Apache-2.0", "OpenSSL",
                    "PyInstaller", "Python Software Foundation", "THIRD_PARTY_LICENSES.txt", "not bundled",
                    "no code was copied", "placeholder art"):  # fmt: skip
        assert bundled in notices, bundled


# --- the PyInstaller specs -----------------------------------------------------------------------------------


def shared_part(name: str) -> str:
    source = (ROOT / name).read_text(encoding="utf-8")
    start, end = source.index("# --- shared with"), source.index("# --- end of the shared part")
    return source[source.index("\n", start) : end]


def test_both_specs_share_the_same_helpers():
    assert shared_part("main.spec") == shared_part("cli.spec")


def run_spec(name: str, platform: str, monkeypatch, specpath: Path = ROOT, binaries=()) -> dict:
    """Run a spec with a stand-in PyInstaller (Analysis, PYZ, EXE) and record what it asks for."""
    seen: dict = {}

    class Analysis:
        def __init__(self, scripts, **options):
            seen.update(options, scripts=scripts)
            self.binaries, self.pure, self.scripts, self.datas = list(binaries), [], [], []

    def exe(*parts, **options):
        seen["exe"] = options
        seen["binaries"] = parts[2]

    monkeypatch.setattr("sys.platform", platform)
    namespace = {"Analysis": Analysis, "PYZ": lambda pure: "pyz", "EXE": exe, "SPECPATH": str(specpath)}
    exec(compile((ROOT / name).read_text(encoding="utf-8"), name, "exec"), namespace)
    return seen


def test_the_plugin_spec(monkeypatch):
    seen = run_spec("main.spec", "win32", monkeypatch)
    assert seen["scripts"] == ["main.py"] and seen["exe"]["name"] == "WallpaperControls"
    assert seen["exe"]["console"] is False  # no console window on Windows
    assert "wallpaper_controls.adapters.audio.windows_api" in seen["hiddenimports"]


def test_the_command_line_spec(monkeypatch):
    seen = run_spec("cli.spec", "win32", monkeypatch)
    assert seen["scripts"] == ["cli.py"] and seen["exe"]["name"] == "wallpaper-controls" and seen["exe"]["console"]
    assert {"PIL", "websocket"} <= set(seen["excludes"])


@pytest.mark.parametrize("name", ["main.spec", "cli.spec"])
def test_the_specs_leave_the_universal_c_runtime_out(monkeypatch, name):
    binaries = [("api-ms-win-core-file-l1-1-0.dll", "x", "BINARY"), ("ucrtbase.dll", "x", "BINARY"),
                ("python312.dll", "x", "BINARY")]  # fmt: skip
    seen = run_spec(name, "win32", monkeypatch, binaries=binaries)
    assert [b[0] for b in seen["binaries"]] == ["python312.dll"]
    assert len(run_spec(name, "linux", monkeypatch, binaries=binaries)["binaries"]) == 3


def test_a_missing_lazy_module_fails_the_build(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="lazily imported module is missing"):
        run_spec("main.spec", "win32", monkeypatch, specpath=tmp_path)


def test_the_specs_name_the_binaries_the_workflows_and_scripts_use():
    build = (ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
    assert "dist/WallpaperControls.exe" in build and "dist/wallpaper-controls.exe" in build
    smoke = (ROOT / "scripts" / "exe_smoke.py").read_text(encoding="utf-8")
    assert '"WallpaperControls.exe"' in smoke
    assert '"wallpaper-controls.exe"' in (ROOT / "scripts" / "cli_smoke.py").read_text(encoding="utf-8")
