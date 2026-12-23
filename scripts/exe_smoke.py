"""End-to-end smoke test of the packaged plugin binary against a fake MiraBox Stream Dock.

    uv run python scripts/exe_smoke.py [path/to/WallpaperControls.exe] [--this-pc]
    uv run python scripts/exe_smoke.py --source [--this-pc]     # `python main.py` instead of a binary

The fake Stream Dock is a WebSocket server on 127.0.0.1. The plugin is started the way Stream Dock starts it
(-port -pluginUUID -registerEvent -info), and must register, then:

1. Simulated Wallpaper Engine (WALLPAPER_CONTROLS_SIMULATOR=1): every action appears on each controller the manifest
   gives it and gets a PNG of the right size (144x144 on a key, 176x112 on a knob's control bar); the command keys
   and the favourite key are pressed, the browser, current and volume knobs turned and pressed, settings changed,
   and each gesture brings a new picture (the current key asks Stream Dock to open a URL); when the WebSocket
   closes, the plugin exits by itself with code 0.
2. Only with --this-pc (CI passes it: its runner has no Wallpaper Engine): this PC, read only
   (WALLPAPER_CONTROLS_SIMULATOR=0). Every action but the volume knob appears and gets a picture ("set up" on the
   runner). This loads the real adapters inside the frozen binary. Nothing is pressed or turned, so nothing can be
   sent; the volume knob stays out so no audio session is read. On a PC with Wallpaper Engine this reads its Steam
   registry value, config.json, every project.json and preview: a probe that needs the owner's agreement, which is
   why it is not the default.

After each part, the new lines of the log (logs/plugin.log next to the binary; with --source, a temporary folder)
must exist and must not show a module that PyInstaller left out. Needs no Wallpaper Engine and no Stream Dock.
Exit 0 when everything passed, 1 otherwise, 2 when the binary is missing.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
from collections.abc import Awaitable, Callable
from pathlib import Path

from websockets.asyncio.server import ServerConnection, serve

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "com.unotakashi.wallpaperengine.sdPlugin"
PREFIX = "com.unotakashi.wallpaperengine."
SIZES = {"Keypad": (144, 144), "Knob": (176, 112)}
PLUGIN_UUID = "smoke-plugin-uuid"
REGISTER_EVENT = "registerPlugin"
DATA_URL = "data:image/png;base64,"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
TIMEOUT = 20.0  # seconds for one picture (a one-file binary unpacks itself first; CI runners are slow)
MISSING_MODULE = re.compile(r"No module named|ModuleNotFoundError")


def controls() -> list[tuple[str, str]]:
    """(action, controller) for every action and controller in the manifest."""
    manifest = json.loads((PLUGIN / "manifest.json").read_text(encoding="utf-8"))
    return [(a["UUID"][len(PREFIX) :], c) for a in manifest["Actions"] for c in a["Controllers"]]


class SmokeFailure(Exception):
    """The binary did not behave as MiraBox Stream Dock expects."""


def png_size(data: bytes) -> tuple[int, int]:
    """The width and height in a PNG's IHDR chunk."""
    if data[:8] != PNG_SIGNATURE or data[12:16] != b"IHDR":
        raise SmokeFailure("the picture is not a PNG")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def picture_size(message: dict) -> tuple[int, int]:
    """The size of the PNG data URL a setImage message carries."""
    image = (message.get("payload") or {}).get("image", "")
    if not isinstance(image, str) or not image.startswith(DATA_URL):
        raise SmokeFailure(f"setImage without a PNG data URL: {str(image)[:60]!r}")
    return png_size(base64.b64decode(image[len(DATA_URL) :]))


def info(version: str) -> str:
    """The -info argument, shaped like Stream Dock's."""
    system = "windows" if sys.platform == "win32" else "mac"
    return json.dumps(
        {
            "application": {"font": "", "language": "en", "platform": system, "platformVersion": "", "version": "3"},
            "plugin": {"uuid": PREFIX.rstrip("."), "version": version},
            "devicePixelRatio": 1,
            "devices": [{"id": "smoke-device", "name": "N4 Pro", "size": {"columns": 5, "rows": 3}, "type": 0}],
        }
    )


class FakeStreamDock:
    """The WebSocket server side of MiraBox Stream Dock, for one plugin process."""

    def __init__(self) -> None:
        self.received: asyncio.Queue[dict] = asyncio.Queue()
        self.connected = asyncio.Event()
        self.closed = asyncio.Event()
        self.ws: ServerConnection | None = None
        self.register: dict | None = None

    async def handler(self, ws: ServerConnection) -> None:
        if self.ws is not None:
            await ws.close(1008, "one plugin only")
            return
        self.ws = ws
        try:
            self.register = json.loads(await ws.recv())
            self.connected.set()
            async for message in ws:
                await self.received.put(json.loads(message))
        finally:
            self.closed.set()

    async def send(self, event: str, action: str, context: str, payload: dict) -> None:
        assert self.ws is not None
        message = {"event": event, "action": PREFIX + action, "context": context, "device": "smoke-device"}
        await self.ws.send(json.dumps({**message, "payload": payload}))

    def drain(self) -> None:
        """Forget what came before, so the next picture is one sent after the next event."""
        while not self.received.empty():
            self.received.get_nowait()

    async def event(self, name: str, why: str) -> dict:
        """Wait for a message `name` (any context)."""
        try:
            async with asyncio.timeout(TIMEOUT):
                while True:
                    message = await self.received.get()
                    if message.get("event") == name:
                        return message
        except TimeoutError:
            raise SmokeFailure(f"no {name} within {TIMEOUT:.0f} s after {why}") from None

    async def picture(self, context: str, controller: str, why: str) -> None:
        """Wait for a setImage of `context` and check its size."""
        try:
            async with asyncio.timeout(TIMEOUT):
                while True:
                    message = await self.received.get()
                    if message.get("event") == "setImage" and message.get("context") == context:
                        break
        except TimeoutError:
            raise SmokeFailure(f"{context}: no picture within {TIMEOUT:.0f} s after {why}") from None
        size = picture_size(message)
        if size != SIZES[controller]:
            raise SmokeFailure(f"{context}: a {size[0]}x{size[1]} picture after {why}, expected {SIZES[controller]}")


def appear_payload(controller: str, column: int, settings: dict | None = None) -> dict:
    coordinates = {"column": column, "row": 0}
    return {"settings": settings or {}, "controller": controller, "coordinates": coordinates, "state": 0}


SETTINGS = {"favourite": {"wallpaper": "workshop/2000000002", "monitor": "1"}, "current": {"monitor": "0"}}
GESTURES = [  # (action, controller, event, payload): each must bring a new picture
    ("pause", "Keypad", "keyUp", {"settings": {}}),
    ("play", "Keypad", "keyUp", {"settings": {}}),
    ("mute", "Keypad", "keyUp", {"settings": {}}),
    ("unmute", "Keypad", "keyUp", {"settings": {}}),
    ("favourite", "Keypad", "keyUp", {"settings": SETTINGS["favourite"]}),
    ("current", "Knob", "dialRotate", {"settings": SETTINGS["current"], "ticks": 1}),
    ("browse", "Knob", "dialRotate", {"settings": {}, "ticks": 1}),
    ("browse", "Knob", "dialUp", {"settings": {}}),
    ("volume", "Knob", "dialRotate", {"settings": {}, "ticks": 1}),
    ("volume", "Knob", "dialUp", {"settings": {}}),
    ("pause", "Keypad", "didReceiveSettings", {"settings": {"theme": "gradient"}}),
    ("browse", "Knob", "didReceiveSettings", {"settings": {"theme": "grey"}}),
]


async def simulated_steps(dock: FakeStreamDock) -> None:
    for column, (action, controller) in enumerate(controls()):
        context = f"{action}-{controller.lower()}"
        await dock.send("willAppear", action, context, appear_payload(controller, column, SETTINGS.get(action)))
        await dock.picture(context, controller, "willAppear")
    await asyncio.sleep(1.0)  # the first poll and the previews
    for action, controller, event, payload in GESTURES:
        context = f"{action}-{controller.lower()}"
        dock.drain()
        await dock.send(event, action, context, payload)
        await dock.picture(context, controller, event)
    dock.drain()
    await dock.send("keyUp", "current", "current-keypad", {"settings": SETTINGS["current"]})
    await dock.event("openUrl", "keyUp on the current wallpaper key")
    for action, controller in controls():
        await dock.send("willDisappear", action, f"{action}-{controller.lower()}", {"settings": {}})


def this_pc_controls() -> list[tuple[str, str]]:
    """The controls of the read-only run on this PC: every one but the volume knob (it would read audio sessions)."""
    return [(action, controller) for action, controller in controls() if action != "volume"]


async def real_steps(dock: FakeStreamDock) -> None:
    """Read only: every action but the volume knob appears; nothing is pressed or turned."""
    for column, (action, controller) in enumerate(this_pc_controls()):
        context = f"{action}-{controller.lower()}"
        await dock.send("willAppear", action, context, appear_payload(controller, column))
        await dock.picture(context, controller, "willAppear (this PC)")


def _read_from(path: Path, offset: int) -> str:
    with path.open("rb") as f:
        f.seek(offset)
        return f.read().decode("utf-8", "replace")


def log_tail(log: Path, offset: int) -> str:
    """What was written to `log` since it was `offset` bytes long. When the log rotated meanwhile (it is shorter now:
    the plugin's handler renamed it to plugin.log.1 at 1 MB), the rest of the rotated file and the whole new one."""
    if not log.is_file():
        return ""
    if log.stat().st_size >= offset:
        return _read_from(log, offset)
    rotated = log.with_name(log.name + ".1")
    before = _read_from(rotated, offset) if rotated.is_file() else ""
    return before + _read_from(log, 0)


async def run_plugin(
    command: Callable[[int], list[str]],
    cwd: Path,
    log: Path,
    simulator: str,
    steps: Callable[[FakeStreamDock], Awaitable[None]],
    check: Callable[[str], None] | None = None,
    extra_env: dict[str, str] | None = None,
) -> None:
    dock = FakeStreamDock()
    offset = log.stat().st_size if log.is_file() else 0
    env = {**os.environ, "WALLPAPER_CONTROLS_SIMULATOR": simulator, **(extra_env or {})}
    with tempfile.TemporaryFile() as output:
        async with serve(dock.handler, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            proc = subprocess.Popen(command(port), cwd=cwd, env=env, stdout=output, stderr=subprocess.STDOUT)
            try:
                try:
                    async with asyncio.timeout(60):
                        await dock.connected.wait()
                except TimeoutError:
                    raise SmokeFailure(f"the plugin did not connect within 60 s (exit code {proc.poll()})") from None
                want = {"event": REGISTER_EVENT, "uuid": PLUGIN_UUID}
                if dock.register is None or any(dock.register.get(k) != v for k, v in want.items()):
                    raise SmokeFailure(f"the plugin registered with {dock.register}, expected {want}")
                await steps(dock)
                if proc.poll() is not None:
                    raise SmokeFailure(f"the plugin stopped during the test (exit code {proc.returncode})")
                if dock.ws is not None:
                    await dock.ws.close()
                try:
                    code = await asyncio.to_thread(proc.wait, 15)
                except subprocess.TimeoutExpired:
                    raise SmokeFailure("the plugin did not exit within 15 s after the WebSocket closed") from None
                if code != 0:
                    raise SmokeFailure(f"the plugin exited with code {code} after the WebSocket closed")
            except BaseException:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=10)
                output.seek(0)
                printed = output.read().decode("utf-8", "replace").strip()
                if printed:
                    print(f"--- the plugin's output ---\n{printed[-4000:]}", file=sys.stderr)
                tail = log_tail(log, offset).strip()
                if tail:
                    print(f"--- the new lines of {log} ---\n{tail[-4000:]}", file=sys.stderr)
                raise
    written = log_tail(log, offset)
    if not log.is_file():
        raise SmokeFailure(f"{log} was not written (the plugin logs next to its binary, or in PLUGIN_LOG_DIR)")
    for line in written.splitlines():
        if MISSING_MODULE.search(line):
            raise SmokeFailure(f"{log}: a module is missing from the binary: {line.strip()}")
    if check is not None:
        check(written)


def version() -> str:
    text = (ROOT / "src" / "wallpaper_controls" / "_version.py").read_text(encoding="utf-8")
    match = re.search(r'^(?:__version__|VERSION)\s*=\s*"([^"]+)"', text, re.M)
    return match.group(1) if match else "0.0.0"


def parts(this_pc: bool) -> list[tuple[str, str, Callable]]:
    """(title, WALLPAPER_CONTROLS_SIMULATOR, steps) of each run; this PC only when asked."""
    planned: list[tuple[str, str, Callable]] = [
        ("simulated Wallpaper Engine: every action, presses, turns, settings, exit", "1", simulated_steps)
    ]
    if this_pc:
        planned.append(("this PC, read only: every action but the volume knob appears and draws", "0", real_steps))
    return planned


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    name = "WallpaperControls.exe" if sys.platform == "win32" else "WallpaperControls"
    ap.add_argument("binary", nargs="?", type=Path, default=ROOT / "dist" / name, help=f"default: dist/{name}")
    ap.add_argument("--source", action="store_true", help="run `python main.py` instead of a binary")
    ap.add_argument("--this-pc", action="store_true", help="also read this PC (CI's runner; else only with consent)")
    args = ap.parse_args(argv)
    arguments = ["-pluginUUID", PLUGIN_UUID, "-registerEvent", REGISTER_EVENT, "-info", info(version())]
    extra_env: dict[str, str] = {}
    if args.source:
        folder = Path(tempfile.mkdtemp(prefix="wallpaper-controls-smoke-"))
        log, cwd = folder / "plugin.log", ROOT
        extra_env["PLUGIN_LOG_DIR"] = str(folder)
        start = [sys.executable, "main.py"]
    else:
        exe = args.binary.resolve()
        if not exe.is_file():
            print(f"{exe} not found: build it first (uv run pyinstaller --noconfirm main.spec)", file=sys.stderr)
            return 2
        log, cwd = exe.parent / "logs" / "plugin.log", exe.parent
        start = [str(exe)]

    def command(port: int) -> list[str]:
        return [*start, "-port", str(port), *arguments]

    for title, simulator, steps in parts(args.this_pc):
        try:
            asyncio.run(run_plugin(command, cwd, log, simulator, steps, None, extra_env))
        except SmokeFailure as e:
            print(f"FAIL {title}: {e}", file=sys.stderr)
            return 1
        print(f"ok   {title}")
    print("plugin smoke test: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
