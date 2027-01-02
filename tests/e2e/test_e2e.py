"""End to end: the real plugin process (main.py) on the simulated Wallpaper Engine (WALLPAPER_CONTROLS_SIMULATOR=1)
against a fake MiraBox Stream Dock (a WebSocket server on 127.0.0.1 in this test).

Every action appears and gets a PNG of the right size; the command keys are pressed, the favourite key opens a
wallpaper on monitor 2 and the current wallpaper knob on monitor 2 shows it after the next poll, the browser knob
turns (saving its selection) and opens, the volume knob turns and mutes, the property inspector gets its
description. When the WebSocket closes, the plugin exits by itself with code 0. The log holds no error and no
profile path. scripts/exe_smoke.py runs a shorter version against the packaged binary.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from websockets.asyncio.server import ServerConnection, serve

ROOT = Path(__file__).resolve().parents[2]
PREFIX = "com.unotakashi.wallpaperengine."
SIZES = {"Keypad": (144, 144), "Knob": (176, 112)}
DATA_URL = "data:image/png;base64,"
TIMEOUT = 10.0
TIDAL = "workshop/2000000002"
CONTROLS = {
    "pause-keypad": ("Keypad", {}),
    "play-keypad": ("Keypad", {"theme": "gradient"}),
    "mute-keypad": ("Keypad", {}),
    "unmute-keypad": ("Keypad", {"theme": "grey"}),
    "favourite-keypad": ("Keypad", {"wallpaper": TIDAL, "monitor": "1"}),
    "current-keypad": ("Keypad", {"monitor": "0"}),
    "current-knob": ("Knob", {"monitor": "1", "theme": "gradient"}),
    "browse-knob": ("Knob", {}),
    "volume-knob": ("Knob", {"theme": "gradient"}),
}


def plugin_command(port: int) -> list[str]:
    info = json.dumps({"application": {"platform": "windows", "version": "3"}, "devices": []})
    return [sys.executable, "main.py", "-port", str(port), "-pluginUUID", "e2e-uuid", "-registerEvent",
            "registerPlugin", "-info", info]  # fmt: skip


def png_size(url: str) -> tuple[int, int]:
    assert url.startswith(DATA_URL), url[:40]
    data = base64.b64decode(url[len(DATA_URL) :])
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR"
    return struct.unpack(">II", data[16:24])


class FakeStreamDock:
    def __init__(self) -> None:
        self.received: asyncio.Queue[dict] = asyncio.Queue()
        self.connected = asyncio.Event()
        self.ws: ServerConnection | None = None
        self.register: dict | None = None
        self.last_image: dict[str, str] = {}
        self.sizes: list[tuple[str, tuple[int, int]]] = []
        self.urls: list[str] = []

    async def handler(self, ws: ServerConnection) -> None:
        self.ws = ws
        self.register = json.loads(await ws.recv())
        self.connected.set()
        async for raw in ws:
            message = json.loads(raw)
            if message.get("event") == "setImage":
                self.sizes.append((message["context"], png_size(message["payload"]["image"])))
                self.last_image[message["context"]] = message["payload"]["image"]
            if message.get("event") == "openUrl":
                self.urls.append(message["payload"]["url"])
            await self.received.put(message)

    async def send(self, event: str, context: str, payload: dict) -> None:
        assert self.ws is not None
        kind = context.split("-")[0]
        await self.ws.send(
            json.dumps({"event": event, "action": PREFIX + kind, "context": context, "payload": payload})
        )

    async def expect(self, event: str, context: str | None, check=lambda payload: True) -> dict:
        async with asyncio.timeout(TIMEOUT):
            while True:
                message = await self.received.get()
                if message.get("event") == event and (context is None or message.get("context") == context):
                    if check(message.get("payload", {})):
                        return message.get("payload", {})

    async def new_picture(self, context: str, before: str) -> str:
        payload = await self.expect("setImage", context, lambda p: p["image"] != before)
        return payload["image"]

    async def appear(self, context: str) -> None:
        controller, settings = CONTROLS[context]
        await self.send("willAppear", context, {"settings": settings, "controller": controller,
                                                "coordinates": {"column": 0, "row": 0}})  # fmt: skip
        assert await self.expect("setTitle", context) == {"title": "", "target": 0}
        await self.expect("setImage", context)

    async def gesture(self, context: str, event: str, payload: dict) -> str:
        before = self.last_image[context]
        await self.send(event, context, payload)
        return await self.new_picture(context, before)


async def steps(dock: FakeStreamDock) -> None:
    for context in CONTROLS:
        await dock.appear(context)
    await asyncio.sleep(0.5)  # the first poll and the previews

    for kind in ("pause", "play", "mute", "unmute"):
        pending = await dock.gesture(f"{kind}-keypad", "keyUp", {"settings": CONTROLS[f"{kind}-keypad"][1]})
        # wait for the sent face too: the next press would replace a command that still waits in the queue
        await dock.new_picture(f"{kind}-keypad", pending)

    # the favourite opens Tidal Glow on monitor 2; the current knob on monitor 2 shows it after the next poll
    before = dock.last_image["current-knob"]
    await dock.gesture("favourite-keypad", "keyUp", {"settings": CONTROLS["favourite-keypad"][1]})
    await dock.new_picture("current-knob", before)

    # the browser turns (saved, nothing sent) and opens the selection
    await dock.send("dialRotate", "browse-knob", {"settings": {}, "ticks": 2})
    saved = await dock.expect("setSettings", "browse-knob")
    assert saved["selected"]
    await dock.gesture("browse-knob", "dialUp", {"settings": saved})

    # the current knob turns to monitor 1; a press asks Stream Dock to open the Workshop page
    await dock.send("dialRotate", "current-knob", {"settings": CONTROLS["current-knob"][1], "ticks": -1})
    assert (await dock.expect("setSettings", "current-knob"))["monitor"] == "0"
    await dock.send("keyUp", "current-keypad", {"settings": {"monitor": "0"}})
    await dock.expect("openUrl", None)

    # the volume knob
    await dock.gesture("volume-knob", "dialRotate", {"settings": {}, "ticks": 2})
    await dock.gesture("volume-knob", "dialUp", {"settings": {}})

    # new settings redraw
    await dock.gesture("pause-keypad", "didReceiveSettings", {"settings": {"theme": "gradient"}})

    # the property inspector asks what to offer
    await dock.send("sendToPlugin", "favourite-keypad", {"request": "describe"})
    described = (await dock.expect("sendToPropertyInspector", "favourite-keypad"))["describe"]
    assert described["running"] and described["monitors"] == [0, 1] and len(described["wallpapers"]) == 7

    for context, (controller, _) in CONTROLS.items():
        await dock.send("willDisappear", context, {"settings": {}, "controller": controller})


async def run_plugin(log_dir: str) -> tuple[FakeStreamDock, int, str]:
    dock = FakeStreamDock()
    env = {
        **os.environ,
        "WALLPAPER_CONTROLS_SIMULATOR": "1",
        "PLUGIN_LOG_DIR": log_dir,
        "WALLPAPER_CONTROLS_FONT": "builtin",
    }
    with tempfile.TemporaryFile() as output:
        async with serve(dock.handler, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            proc = subprocess.Popen(plugin_command(port), cwd=ROOT, env=env, stdout=output, stderr=subprocess.STDOUT)
            try:
                async with asyncio.timeout(30):
                    await dock.connected.wait()
                await steps(dock)
                assert proc.poll() is None, "the plugin stopped during the test"
                assert dock.ws is not None
                await dock.ws.close()
                code = await asyncio.to_thread(proc.wait, 10)
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=10)
                output.seek(0)
                printed = output.read().decode("utf-8", "replace")
                if proc.returncode != 0:
                    print(printed[-4000:], file=sys.stderr)
    return dock, code, printed


def test_the_plugin_end_to_end(tmp_path):
    dock, code, printed = asyncio.run(run_plugin(str(tmp_path / "logs")))
    assert dock.register == {"event": "registerPlugin", "uuid": "e2e-uuid"}
    assert code == 0  # it left by itself when the WebSocket closed
    assert {context for context, _ in dock.sizes} == set(CONTROLS)
    assert all(size == SIZES[CONTROLS[context][0]] for context, size in dock.sizes)
    assert dock.urls == ["https://steamcommunity.com/sharedfiles/filedetails/?id=2000000001"]
    assert " - ERROR - " not in printed and "Traceback" not in printed, printed[-4000:]
    for line in (
        "plugin start",
        "WebSocket connected",
        "sent pause",
        "sent openWallpaper (monitor 2)",
        "plugin stopped",
    ):
        assert line in printed, line
    log = (tmp_path / "logs" / "plugin.log").read_text(encoding="utf-8")
    home = os.path.expanduser("~")
    assert "sent unmute" in log and home not in log and home not in printed  # SC-006: no profile path
