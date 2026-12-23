"""The `wallpaper-controls` command line.

    wallpaper-controls status              is Wallpaper Engine installed and running, and what each monitor shows
    wallpaper-controls list                the installed wallpapers and their keys
    wallpaper-controls sound               Wallpaper Engine's own volume in Windows (read-only)
    wallpaper-controls pause | play | mute | unmute
    wallpaper-controls open KEY [--monitor N]
    wallpaper-controls get-wallpaper [--monitor N]   ask Wallpaper Engine itself (read-only, but a -control call)
    wallpaper-controls doctor              version, Wallpaper Engine found and running, the audio binding loads

status, list, sound and doctor only read files, the process list and the audio sessions. The commands go through
the same write gate and running check as the plugin: nothing is sent, and nothing is started, while Wallpaper Engine
is not running. --simulator uses the simulated Wallpaper Engine; --json prints JSON; --folder sets Wallpaper Engine's
folder when Steam does not know it. Exit codes: 0 done, 1 refused or failed, 2 usage.

Output is UTF-8 (undecodable characters replaced) whatever the stream's code page: on Windows a pipe or a file
would otherwise use the ANSI code page, and a title such as "夜の街" would stop the command line.
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
from collections.abc import Sequence
from typing import TextIO

from ..._version import VERSION
from ...application.watcher import EngineView
from ...domain import commands, monitors
from ...domain.current import parse_config
from ...domain.errors import WallpaperControlsError
from ...domain.wallpapers import find, sorted_library
from ...library import Services, SimulatorSetting, engine, open_services

COMMANDS = {"pause": commands.pause, "play": commands.play, "mute": commands.mute, "unmute": commands.unmute}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wallpaper-controls",
        description="Wallpaper Engine from the command line (unofficial; not affiliated with Wallpaper Engine).",
    )
    parser.add_argument("--simulator", action="store_true", help="use the simulated Wallpaper Engine")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--folder", default="", help="Wallpaper Engine's folder, when Steam does not know it")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="installed, running, the current wallpaper per monitor (read-only)")
    sub.add_parser("list", help="the installed wallpapers (read-only)")
    sub.add_parser("sound", help="Wallpaper Engine's own volume in Windows (read-only)")
    for name in COMMANDS:
        sub.add_parser(name, help=f"send {name} (only while Wallpaper Engine runs)")
    opener = sub.add_parser("open", help="open an installed wallpaper (a key from `list`)")
    opener.add_argument("key")
    opener.add_argument("--monitor", type=int, default=None, help="0-based; all monitors when left out")
    getter = sub.add_parser("get-wallpaper", help="ask Wallpaper Engine what a monitor shows (a -control call)")
    getter.add_argument("--monitor", type=int, default=None)
    sub.add_parser("doctor", help="version, Wallpaper Engine found and running, the audio binding (read-only)")
    return parser


def audio_binding(platform: str = sys.platform, timeout: float = 10.0) -> str:
    """Whether the Windows audio binding (comtypes) loads; it lists no session and changes nothing."""
    if platform != "win32":
        return "not on Windows"
    box: list[str] = []

    def load() -> None:
        try:
            from ..audio import windows

            windows.load_api()
            box.append("loaded")
        except Exception as e:  # report it: this is a diagnostic
            box.append(f"failed: {e}")

    thread = threading.Thread(target=load, daemon=True)  # COM is initialised for this thread only
    thread.start()
    thread.join(timeout)
    return box[0] if box else "timed out"


def _view(services: Services, folder: str) -> EngineView:
    installation = services.files.locate(folder)
    running = services.processes.find_engine() is not None
    if installation is None:
        return EngineView(False, running)
    data = services.files.read_config(installation)
    current = parse_config(data) if data is not None else None
    library = sorted_library(services.files.scan(installation))
    return EngineView(True, running, current, library, True, installation.folder)


def _status(view: EngineView) -> dict:
    shown = []
    for m in view.monitors():
        wallpaper = view.on_monitor(m)
        shown.append(
            {
                "monitor": m,
                "label": monitors.label(m),
                "wallpaper": wallpaper.key if wallpaper else None,
                "title": wallpaper.title if wallpaper else None,
                "known": view.known(m),
            }
        )
    return {
        "installed": view.installed,
        "running": view.running,
        "folder": view.folder,
        "wallpapers": len(view.library),
        "monitors": shown,
    }


def _print_status(status: dict, out: TextIO) -> None:
    if not status["installed"]:
        print("Wallpaper Engine: not found (try --folder)", file=out)
    else:
        print(f"Wallpaper Engine: {'running' if status['running'] else 'not running'} ({status['folder']})", file=out)
        print(f"Installed wallpapers: {status['wallpapers']}", file=out)
    for m in status["monitors"]:
        what = (
            f"{m['title']} [{m['wallpaper']}]" if m["wallpaper"] else ("unknown" if not m["known"] else "not installed")
        )
        print(f"{m['label']}: {what}", file=out)


def utf8(stream: TextIO | None) -> None:
    """Make a text stream write UTF-8, replacing what cannot be encoded (streams without reconfigure: left as is)."""
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is not None:
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):  # a stream that cannot change its encoding any more
            pass


def run(argv: Sequence[str] | None = None, out: TextIO | None = None, services: Services | None = None) -> int:
    out = out or sys.stdout
    utf8(out)
    utf8(sys.stderr)
    args = _parser().parse_args(argv)
    try:
        services = services or open_services(True if args.simulator else None)
    except SimulatorSetting as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    try:
        if args.command in ("status", "list"):
            view = _view(services, args.folder)
            if args.command == "status":
                result: object = _status(view)
                if not args.json:
                    _print_status(result, out)  # type: ignore[arg-type]
            else:
                result = [{"key": w.key, "title": w.title, "kind": w.kind, "rating": w.rating} for w in view.library]
                if not args.json:
                    for w in view.library:
                        print(f"{w.key}\t{w.kind}\t{w.title}", file=out)
        elif args.command == "doctor":
            view = _view(services, args.folder)
            binding = audio_binding()  # the real binding even with --simulator: it lists no session
            result = {"version": VERSION, "platform": sys.platform, "installed": view.installed,
                      "running": view.running, "folder": view.folder, "wallpapers": len(view.library),
                      "audio_binding": binding}  # fmt: skip
            if not args.json:
                for key, value in result.items():
                    print(f"{key}: {value}", file=out)
        elif args.command == "sound":
            view = _view(services, args.folder)
            volume = services.audio.read(view.folder) if view.running and view.folder else None
            result = {"running": view.running, "session": volume is not None,
                      "level": volume.level if volume else None, "muted": volume.muted if volume else None}  # fmt: skip
            if not args.json:
                print("no Wallpaper Engine audio session" if volume is None else
                      f"{volume.level} %{' (muted)' if volume.muted else ''}", file=out)  # fmt: skip
        else:
            if args.command in COMMANDS:
                command = COMMANDS[args.command]()
            elif args.command == "open":
                wallpaper = find(_view(services, args.folder).library, args.key)
                if wallpaper is None:
                    print(f"error: no installed wallpaper {args.key!r} (see `list`)", file=sys.stderr)
                    return 1
                command = commands.open_wallpaper(wallpaper.project_file, args.monitor)
            else:
                command = commands.get_wallpaper(args.monitor)
            output = engine(services).send(command).stdout.strip()
            result = {"sent": command.describe(), "output": output}
            if not args.json:
                print(output or f"sent {command.describe()}", file=out)
    except WallpaperControlsError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2), file=out)
    return 0
