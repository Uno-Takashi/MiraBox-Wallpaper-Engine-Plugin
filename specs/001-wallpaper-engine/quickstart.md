# Quickstart: Wallpaper Engine controls

## Prerequisites

- uv and Python 3.12; Node.js 18+ for the building-streamdock-integrations skill's checks; set-up in
  `docs/development.md`.
- No Wallpaper Engine, network or device for scenarios 1 to 4.

## 1. Tests (no device, no Wallpaper Engine)

    uv run --frozen pytest -q

Expected: all pass, branch coverage at least 90 %.

## 2. The plugin folder

    node <skill folder>/scripts/check-plugin.mjs com.unotakashi.wallpaperengine.sdPlugin

Expected: no errors.

## 3. Against a fake Stream Dock and the simulated Wallpaper Engine

    WALLPAPER_CONTROLS_SIMULATOR=1 node <skill folder>/scripts/fake-streamdock.mjs --plugin-dir com.unotakashi.wallpaperengine.sdPlugin -- uv run --frozen python main.py

Expected: the plugin registers; every image is 144x144 (keys) or 176x112 (knobs). The repository's own smoke
test does more (presses, turns, the not-running case), with the simulator only:
`uv run python scripts/exe_smoke.py --source` (never add `--this-pc` on a PC with Wallpaper Engine without the
owner's agreement: it reads that PC's Wallpaper Engine files).

## 4. The command line on the simulator

    uv run --frozen python cli.py --simulator status
    uv run --frozen python cli.py --simulator list

Expected: a running simulated Wallpaper Engine with two monitors and its wallpapers.

## 5. On the PC and the device (with the user)

The read-only checks and the command tests in `docs/testing-windows.md`, in its order: first the read-only
`status` and `list` of the command line, the audio-session listing, then each command once while the user
watches. Then:

1. Quit MiraBox Stream Dock completely (tray icon, Quit).
2. Unzip the build into `%APPDATA%\HotSpot\StreamDock\plugins\`.
3. Start Stream Dock, place the eight actions, set a favourite wallpaper and monitors.
4. Check each user story's acceptance scenarios in `spec.md`.

Record what was seen (device, Stream Dock version, Windows, Wallpaper Engine version, date) in `research.md`,
"Verified and unverified".
