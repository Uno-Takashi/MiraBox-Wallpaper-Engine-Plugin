# Wallpaper Engine Controls for MiraBox Stream Dock

[![CI](https://github.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/actions/workflows/ci.yml/badge.svg)](https://github.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/actions/workflows/ci.yml)
[![Coverage](https://raw.githubusercontent.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/python-coverage-comment-action-data/badge.svg)](https://github.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/tree/python-coverage-comment-action-data)
[![Release](https://img.shields.io/github/v/release/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin)](https://github.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/total)](https://github.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/releases)
![Platform](https://img.shields.io/badge/platform-Windows-informational)
![Python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
[![Spec Kit](https://img.shields.io/badge/docs-GitHub%20Spec%20Kit-6e40c9)](specs/001-wallpaper-engine/spec.md)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A [MiraBox Stream Dock](https://www.mirabox.com/) plugin for [Wallpaper Engine](https://www.wallpaperengine.io/) on
Windows: **pause, play, mute and unmute** your wallpapers, open **favourite wallpapers** from keys that show their
preview, **browse** your wallpapers on an N4 Pro knob, see the **current wallpaper** of each monitor, and change
**Wallpaper Engine's own volume**. A command is sent only when you press a control, and only while Wallpaper
Engine is running: the plugin never starts Wallpaper Engine and never changes its files.

**Unofficial**: this project is not affiliated with, endorsed by or supported by Wallpaper Engine or its
developers, Valve or Steam, or MiraBox.

> **Status**: built and tested against fakes and a simulated Wallpaper Engine. It has **not yet been tried with the
> real Wallpaper Engine or on a device**; the checks for that are listed in
> [docs/testing-windows.md](docs/testing-windows.md).

## Features

- **Pause, Play, Mute, Unmute** keys. Wallpaper Engine cannot tell whether it is paused or muted (and pauses itself
  under fullscreen windows), so each is its own key that sends its command and briefly shows a check; it never
  claims a state it cannot know.
- **Favourite wallpaper** key: its preview is the key face, with the target monitor (1, 2 ... or ALL) and a check
  when it is the wallpaper showing there. Press to open it.
- **Wallpaper browser** knob (control bar, 176 x 112): turn through your installed wallpapers (Workshop, bundled and
  your own) with their preview, title and position; turning sends nothing, pressing opens the one shown. Tap the
  screen above the knob to switch the target monitor.
- **Current wallpaper** on a key or a knob: what a monitor shows; press for its Workshop page; turn the knob to
  switch monitors.
- **Wallpaper volume** knob: Wallpaper Engine's own volume in Windows (its per-app volume, never the system volume);
  press to mute it.
- **Themes**: white like Stream Dock's own knobs (the default), sky to violet, or white with greyscale previews.
- Previews of wallpapers not rated "Everyone" stay hidden unless you allow them. Animated previews show their first
  frame.
- A command line, `wallpaper-controls`, for the same things (and read-only checks).

![The favourite wallpaper key in its states and themes](docs/images/key-states.png)
![The browser and current wallpaper knobs](docs/images/knob-states.png)
![The command keys](docs/images/command-keys.png)
![The volume knob](docs/images/volume-states.png)

The previews in these pictures are placeholder art.

## Requirements

- Windows 10 or 11 with [Wallpaper Engine](https://store.steampowered.com/app/431960/) from Steam (2.8 or later).
- MiraBox Stream Dock 3.10.206 or later; the knob actions need a model with knobs and a control bar (N4 Pro).
- Nothing else: no account, no network, no administrator rights.

## Install

1. Download `com.unotakashi.wallpaperengine.sdPlugin.zip` from the
   [latest release](https://github.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/releases/latest) (check it against
   `SHA256SUMS.txt` if you like).
2. Quit MiraBox Stream Dock completely (tray icon, Quit).
3. Unzip into `%APPDATA%\HotSpot\StreamDock\plugins\` so that the folder
   `com.unotakashi.wallpaperengine.sdPlugin` is there.
4. Start Stream Dock; the actions are in the **Wallpaper Engine** category.

## Usage

| Action | Key | Knob |
|---|---|---|
| Pause / Play / Mute / Unmute wallpapers | press: send the command to every wallpaper | - |
| Favourite wallpaper | shows the preview; press: open it on the chosen monitor (or all) | - |
| Current wallpaper | shows what a monitor shows; press: its Workshop page | turn: switch the monitor; press: its Workshop page |
| Wallpaper browser | - | turn: browse; press: open the one shown; tap: switch the target monitor |
| Wallpaper volume | - | turn: Wallpaper Engine's volume in steps of 5; press: mute or unmute it |

Settings (the panel under the key or knob): the wallpaper (favourite), the monitor, which previews to show, the
theme, and, only if Wallpaper Engine is not found, its folder (the one with `wallpaper64.exe`). "Not running" on a
control means Wallpaper Engine is not running: start it yourself; the plugin never does.

## How it works

- Commands go through [Wallpaper Engine's command line](https://help.wallpaperengine.io/en/functionality/cli.html):
  the plugin finds your running `wallpaper64.exe` and starts it with `-control pause`, `play`, `mute`, `unmute` or
  `openWallpaper -file <project.json> [-monitor N]`. Nothing else is ever sent, and nothing is sent at all while
  Wallpaper Engine is not running (starting the executable then could launch it).
- What is installed and what each monitor shows comes from Wallpaper Engine's own files (`config.json` and each
  wallpaper's `project.json`), read only, never written. These files are not documented by Wallpaper Engine: if an
  update changes them, the display controls show "unknown" while the command keys keep working. The plugin drops the
  mobile pairing secret in `config.json` while reading it and keeps your user name out of its log.
- The volume knob uses Windows' audio sessions of Wallpaper Engine's processes.

The design and the decisions behind it are kept the [GitHub Spec Kit](https://github.com/github/spec-kit) way: the
[constitution](.specify/memory/constitution.md), and the [spec](specs/001-wallpaper-engine/spec.md),
[research](specs/001-wallpaper-engine/research.md), [design](specs/001-wallpaper-engine/design.md),
[plan](specs/001-wallpaper-engine/plan.md), [contracts](specs/001-wallpaper-engine/contracts/) and
[tasks](specs/001-wallpaper-engine/tasks.md) of the first feature.

## Command line

`wallpaper-controls-<version>-windows-x86_64.zip` in each release holds `wallpaper-controls.exe`:

```text
wallpaper-controls status            Wallpaper Engine found, running, and what each monitor shows (read-only)
wallpaper-controls list              the installed wallpapers and their keys (read-only)
wallpaper-controls sound             Wallpaper Engine's own volume in Windows (read-only)
wallpaper-controls doctor            version, found, running, the audio binding loads (read-only)
wallpaper-controls pause | play | mute | unmute
wallpaper-controls open KEY [--monitor N]
wallpaper-controls get-wallpaper [--monitor N]   asks Wallpaper Engine itself (read-only, but a command)
```

`--json` prints JSON, `--simulator` uses a simulated Wallpaper Engine, `--folder` names Wallpaper Engine's folder.
The command line always writes UTF-8 (also into pipes and files). In PowerShell, set
`[Console]::OutputEncoding = [System.Text.Encoding]::UTF8` before piping its output (for example into
`ConvertFrom-Json`, or with `>` in Windows PowerShell 5.1), or titles in other scripts come out garbled.

## Troubleshooting

- **"SET UP" everywhere**: Wallpaper Engine was not found through Steam; set its folder in any control's settings.
- **"NOT RUNNING"**: start Wallpaper Engine; the controls come back within two seconds.
- **"UNKNOWN" on the current wallpaper**: a playlist runs, or Wallpaper Engine's files could not be read.
- **"NO SOUND" on the volume knob**: Wallpaper Engine has no audio session right now (silent wallpapers).
- The log is `logs\plugin.log` in the plugin's folder.

## Development

See [docs/development.md](docs/development.md) and [AGENTS.md](AGENTS.md). In short: `uv sync`, `uv run pytest -q`,
`uv run ruff check .`; everything runs against fakes and the simulator, on any system.

## Credits

The plugin runtime is derived from the [MiraboxSpace StreamDock-Plugin-SDK](https://github.com/MiraboxSpace/StreamDock-Plugin-SDK)
(MIT). The file formats were understood with the help of the
[Raycast Wallpaper Engine extension](https://github.com/raycast/extensions/tree/main/extensions/wallpaperengine) and
[linux-wallpaperengine](https://github.com/Almamu/linux-wallpaperengine) (no code copied). See
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

[MIT](LICENSE). Wallpaper Engine, Steam and MiraBox are trademarks of their owners.
