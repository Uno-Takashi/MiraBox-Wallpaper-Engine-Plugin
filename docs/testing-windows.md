# Testing on Windows with the real Wallpaper Engine

Everything in the repository is tested against fakes and a simulated Wallpaper Engine. These checks are the first
contact with the real one: they run **only with the owner of the PC present and agreeing**, in this order, and
stop at the first surprise. Record the results (date, Windows, Wallpaper Engine and Stream Dock versions, what was
seen) in `specs/001-wallpaper-engine/research.md`, "Verified and unverified", and fix the contract and the code
where the real behaviour differs.

## Setup (a Windows clone)

```powershell
git clone https://github.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin C:\Users\<you>\source\MiraBox-Wallpaper-Engine-Plugin
cd C:\Users\<you>\source\MiraBox-Wallpaper-Engine-Plugin
uv sync --frozen
```

## Part 1: read only (no command is sent)

1. `uv run --frozen python cli.py doctor`: expect `installed: True`, `running: True` while Wallpaper Engine runs,
   the folder, the number of wallpapers, `audio_binding: loaded`.
2. `uv run --frozen python cli.py status` and `uv run --frozen python cli.py list`: reads `config.json` (without
   its `browser` object) and every `project.json`. Check:
   - each Wallpaper Engine monitor appears ("Monitor 1", "Monitor 2") with the wallpaper you see there; an
     "unknown" means the entry's shape differs from the contract (look at the keys of
     `general.wallpaperconfig.selectedwallpapers.Monitor0` together, without printing other parts of the file);
   - titles, including Japanese ones, and the number of wallpapers match Wallpaper Engine's own list.
3. The audio sessions, listed and read only:
   `$env:WALLPAPER_CONTROLS_LIVE_AUDIO=1; uv run --frozen pytest -q -s --no-cov tests/adapters/audio/test_windows_live.py`
   prints each session's process, level and mute. With a wallpaper that plays sound: does `wallpaper64.exe` (or a
   helper inside Wallpaper Engine's folder) have a session? Then `uv run --frozen python cli.py sound`.

## Part 2: one command each, while the owner watches

4. `uv run --frozen python cli.py get-wallpaper --monitor 0` (then 1 and 2): read-only, but a `-control` call. Does
   it print a path (stdout capture), and which display is monitor 0, 1, 2?
5. `cli.py pause`, then `cli.py play`; `cli.py mute`, then `cli.py unmute` (with a wallpaper that plays sound). For
   each: does it act, how long does it take, does a console window flash?
6. `cli.py open <key from list> --monitor 1`, then open the previous wallpaper again. Does `cli.py status` show the
   change, and how soon (the watcher reads `config.json` every 1.5 s)?
7. `cli.py open <key>` without `--monitor`: does it go to every monitor?
8. Maximise a window (Wallpaper Engine pauses itself), then `cli.py play`: does it override the automatic pause?
9. Quit Wallpaper Engine yourself, then `cli.py pause`: expect "not running"; check in Task Manager that no
   `wallpaper64.exe` appeared. Start Wallpaper Engine again.

## Part 3: the plugin on the device

10. Build: `uv run pyinstaller --noconfirm main.spec`, `uv run python scripts/exe_smoke.py` (the simulator; add
    `--this-pc` for the read-only run on this PC, with the owner's agreement), then `uv run pyinstaller --noconfirm cli.spec`, `scripts/licenses.py` and
    `scripts/package.py plugin --win dist/WallpaperControls.exe --licenses <file>`.
11. Quit MiraBox Stream Dock completely, unzip the plugin into `%APPDATA%\HotSpot\StreamDock\plugins\`, start Stream
    Dock.
12. Place every action and check the acceptance scenarios in `specs/001-wallpaper-engine/spec.md`: the command keys
    (check mark, "NOT RUNNING" with Wallpaper Engine quit), the favourite key (preview, badge, current check,
    opening), the browser knob (turns send nothing; press opens; tap above the knob switches the target: upstream
    `touchTap`), the current wallpaper (press opens the Workshop page: upstream `openUrl`; the knob switches
    monitors), the volume knob (Wallpaper Engine's volume in the Windows volume mixer follows; press mutes), each
    theme.
13. Look at the volume knob's picture with the owner (its design is still a proposal, design.md).
