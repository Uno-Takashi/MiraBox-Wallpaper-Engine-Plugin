"""Smoke test of the built command line: the simulator, the JSON it prints, its exit codes, and a read-only run here.

    uv run python scripts/cli_smoke.py [path/to/wallpaper-controls[.exe]]
    uv run python scripts/cli_smoke.py --source           # `python cli.py` instead of a binary

1. The simulated Wallpaper Engine (`--simulator`, and WALLPAPER_CONTROLS_SIMULATOR=1): `status --json`,
   `list --json`, `sound --json`, `doctor --json` and `pause --json` exit 0 and print the documented shape.
2. Refusals: an unknown simulator value exits 2, an unknown command exits 2, a command on a wallpaper that is not
   installed exits 1.
3. This PC, read only: `status --json` and `doctor --json` exit 0 (Wallpaper Engine is not installed on a CI
   runner). `doctor` loads the Windows audio binding (comtypes) inside the frozen binary without listing any audio
   session; a module PyInstaller left out shows up as an error naming it, and fails the test. No command is sent.

Needs no Wallpaper Engine. Exit 0 when everything passed, 1 otherwise, 2 when the binary is missing.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "wallpaper-controls.exe" if sys.platform == "win32" else "wallpaper-controls"
MISSING_MODULE = re.compile(r"No module named|ModuleNotFoundError")


class ShapeError(Exception):
    """The output does not have the documented shape."""


def expect(condition: object, why: str) -> None:
    if not condition:
        raise ShapeError(why)


def check_status(data: object) -> None:
    expect(isinstance(data, dict), "status: not a JSON object")
    assert isinstance(data, dict)
    expect({"installed", "running", "folder", "wallpapers", "monitors"} <= set(data), f"status: keys {sorted(data)}")
    expect(isinstance(data["monitors"], list), "status: monitors is not a list")


def check_simulated_status(data: object) -> None:
    check_status(data)
    assert isinstance(data, dict)
    expect(data["installed"] and data["running"] and data["wallpapers"] == 7, f"status on the simulator: {data}")
    expect([m["monitor"] for m in data["monitors"]] == [0, 1], "status: the simulator has two monitors")


def check_list(data: object) -> None:
    expect(isinstance(data, list) and len(data) == 7, "list: seven simulated wallpapers")
    assert isinstance(data, list)
    expect(all({"key", "title", "kind", "rating"} <= set(item) for item in data), "list: the keys of each item")


def check_sound(data: object) -> None:
    expect(isinstance(data, dict) and data.get("session") is True and data.get("level") == 40, f"sound: {data}")


def check_doctor(simulated: bool) -> Callable[[object], None]:
    def check(data: object) -> None:
        expect(isinstance(data, dict) and data.get("version") == version(), f"doctor: {data}")
        assert isinstance(data, dict)
        binding = data.get("audio_binding")
        if simulated:
            expect(binding == "simulated", f"doctor: binding {binding!r}")
        elif sys.platform == "win32":
            expect(binding == "loaded", f"doctor: the Windows audio binding did not load: {binding!r}")

    return check


def check_sent(data: object) -> None:
    expect(isinstance(data, dict) and data.get("sent") == "pause", f"pause: {data}")


def version() -> str:
    text = (ROOT / "src" / "wallpaper_controls" / "_version.py").read_text(encoding="utf-8")
    match = re.search(r'^VERSION\s*=\s*"([^"]+)"', text, re.M)
    return match.group(1) if match else "0.0.0"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("binary", nargs="?", type=Path, default=ROOT / "dist" / NAME, help=f"default: dist/{NAME}")
    ap.add_argument("--source", action="store_true", help="run `python cli.py` instead of a binary")
    args = ap.parse_args(argv)
    if args.source:
        start = [sys.executable, str(ROOT / "cli.py")]
    else:
        exe = args.binary.resolve()
        if not exe.is_file():
            print(f"{exe} not found: build it first (uv run pyinstaller --noconfirm cli.spec)", file=sys.stderr)
            return 2
        start = [str(exe)]

    def run(*arguments: str, simulator: str | None = None) -> subprocess.CompletedProcess:
        env = {**os.environ, "WALLPAPER_CONTROLS_SIMULATOR": simulator if simulator is not None else "0"}
        return subprocess.run(
            [*start, *arguments], capture_output=True, text=True, errors="replace", timeout=180, env=env
        )

    def output(check: Callable[[object], None]) -> Callable[[subprocess.CompletedProcess], None]:
        return lambda result: check(json.loads(result.stdout))

    checks: list[tuple[tuple[str, ...], str | None, int, Callable[[subprocess.CompletedProcess], None] | None]] = [
        (("--simulator", "--json", "status"), None, 0, output(check_simulated_status)),
        (("--json", "status"), "1", 0, output(check_simulated_status)),
        (("--simulator", "--json", "list"), None, 0, output(check_list)),
        (("--simulator", "--json", "sound"), None, 0, output(check_sound)),
        (("--simulator", "--json", "doctor"), None, 0, output(check_doctor(True))),
        (("--simulator", "--json", "pause"), None, 0, output(check_sent)),
        (("status",), "perhaps", 2, None),
        (("stop",), None, 2, None),
        (("--simulator", "open", "workshop/999"), None, 1, None),
        (("--json", "status"), "0", 0, output(check_status)),
        (("--json", "doctor"), "0", 0, output(check_doctor(False))),
    ]
    for arguments, simulator, code, check in checks:
        title = " ".join(arguments) + (f" (WALLPAPER_CONTROLS_SIMULATOR={simulator})" if simulator else "")
        result = run(*arguments, simulator=simulator)
        problems = []
        if result.returncode != code:
            problems.append(f"exit {result.returncode}, expected {code}")
        if MISSING_MODULE.search(result.stderr + result.stdout):
            problems.append("a module is missing from the binary")
        if not problems and check is not None:
            try:
                check(result)
            except (ShapeError, json.JSONDecodeError) as e:
                problems.append(str(e))
        if problems:
            print(
                f"FAIL {title}: {'; '.join(problems)}\n{result.stdout[-2000:]}\n{result.stderr[-2000:]}",
                file=sys.stderr,
            )
            return 1
        print(f"ok   {title}")
    print("command line smoke test: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
