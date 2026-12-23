"""Read-only listing of the real Windows audio sessions, through the comtypes definitions.

Opt-in: runs only on Windows with WALLPAPER_CONTROLS_LIVE_AUDIO=1 set by the user (the live session of
docs/testing-windows.md). It lists sessions and reads volumes; it never changes anything.
"""

import os
import sys

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" or os.environ.get("WALLPAPER_CONTROLS_LIVE_AUDIO") != "1",
    reason="opt-in: Windows with WALLPAPER_CONTROLS_LIVE_AUDIO=1",
)


def test_sessions_can_be_listed_and_read():
    from wallpaper_controls.adapters.audio.windows import load_api
    from wallpaper_controls.adapters.wallpaper_engine.processes import PsutilProcesses

    api = load_api()
    found = api.sessions(api.create_enumerator())
    processes = PsutilProcesses()
    for pid, volume in found:
        level = volume.GetMasterVolume()
        assert 0.0 <= level <= 1.0
        print(pid, os.path.basename(processes.executable(pid) or "?"), round(level * 100), bool(volume.GetMute()))
