# Implementation Plan: Wallpaper Engine controls for MiraBox Stream Dock

**Branch**: `001-wallpaper-engine` (git branch `feat/initial`) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Note**: written by hand following `speckit-plan` (Spec Kit 1.5.1) and the building-streamdock-integrations
skill's plan template.

## Summary

A MiraBox Stream Dock plugin for Wallpaper Engine on Windows. The feasibility verdict, approved by the user on
2026-12-23, is **go with limits** ([research.md](./research.md)): Wallpaper Engine's official command line
(`wallpaper64.exe -control <command>`) carries the commands; its local files (`config.json`, each item's
`project.json` and preview) give the installed wallpapers and the current wallpaper per monitor; paused and
muted state cannot be read, so the Pause, Play, Mute and Unmute keys are stateless. The first release has
eight actions: Pause, Play, Mute and Unmute keys (US1, US5), the Favourite wallpaper key (US2), the Current
wallpaper key or knob (US4), the Wallpaper browser knob (US3) and the Wallpaper volume knob (US8), which uses the
Windows per-app volume of Wallpaper Engine's audio session. A command is sent only on a key or knob release,
only after a check that Wallpaper Engine runs, and only from the allow-list. The look follows
[design.md](./design.md): framed icons in the sky / violet gradient, control bar layout B, key face A, themes
`mono` (default), `gradient` and `grey`.

## Technical Context

**Language/Version**: Python 3.12 (`.python-version` 3.12.16), uv with a lockfile and `exclude-newer = "1 day"`.

**Primary Dependencies**: websocket-client (Stream Dock), Pillow (pictures, preview decoding), psutil (finding
Wallpaper Engine's process), comtypes on Windows (the per-app audio session); PyInstaller, pytest, pytest-cov,
ruff and websockets (the smoke test's fake Stream Dock) for development.

**Storage**: action settings in MiraBox Stream Dock (`setSettings`); nothing else is stored. Wallpaper Engine's
files are read only. No credentials exist.

**Testing**: pytest with branch coverage of at least 90 %, by layer: domain, application (in-memory fakes),
adapters (fixture folders written from the documentation, a fake process list, a recording command runner, fake
COM objects), streamdock actions (a fake plugin socket), end-to-end (the plugin between a fake Stream Dock and the
simulated Wallpaper Engine). The frozen binaries are smoke-tested in CI on Windows with the simulator only.

**Target Platform**: MiraBox Stream Dock 3.10.206 or later on Windows 10 and 11 (the manifest lists Windows only),
Wallpaper Engine 2.8 or later from Steam; the N4 Pro (keys 144x144, knob segments 176x112). The library and the
command line import on Linux so the tests run there.

**Project Type**: desktop plugin (a MiraBox Stream Dock plugin folder with a PyInstaller executable), plus a
command line (`wallpaper-controls`) and a Python library (`wallpaper_controls`).

**Performance Goals**: a picture changes within 0.2 s of a release (SC-001); the running check and
`config.json`'s modification time are polled every 1.5 s while a control is visible, so "not running" shows
within 2 s (SC-002) and a new current wallpaper within 5 s (SC-004); a knob step redraws from cached previews
(SC-005).

**Constraints**: images 144x144 and 176x112 as PNG data URLs, resent whole and never twice the same; the manifest
is read only at start-up; one command runs at a time, at most one waits; Wallpaper Engine's files are
undocumented and may change: fail soft; no console window for any process the plugin starts.

**Scale/Scope**: 8 actions, a few to a dozen controls placed; libraries of up to about 500 wallpapers.

## Constitution Check

*GATE: passed before Phase 0 and re-checked after Phase 1 (2026-12-23).*

| Principle | How the plan meets it |
|---|---|
| I. Wallpaper Engine and the desktop are protected | Commands are built only in key-release and knob-release handlers (`adapters/streamdock/actions/`); the write gate `domain/commands.py` (`verdict`) holds the allow-list of [contracts/wallpaper-engine.md](./contracts/wallpaper-engine.md); `application/engine.py` (`Engine.send`) asks the process port for a running `wallpaper32.exe` / `wallpaper64.exe` of the signed-in user before every command and runs that executable, else raises `NotRunning` and sends nothing. The files adapter opens files read-only. Tests use `tests/application/fakes.py`, fixture folders and the simulator; nothing in the suite starts a real process. |
| II. Private data stays private | `adapters/wallpaper_engine/files.py` parses `config.json` with a hook that drops the `browser` object (which holds `pairingguid`) while parsing; the Steam account section name is never logged (`domain/redact.py` redacts paths under the user profile and account names in log lines). No credentials, no `.env`. |
| III. Workshop content is untrusted | Size limits on `config.json` (32 MiB), `project.json` (1 MiB) and previews (20 MiB); titles cleaned to plain text (`domain/wallpapers.py`); preview names must be bare file names and resolved paths must stay inside the item folder; previews over 16 megapixels are refused on their header before decoding and Pillow's decompression-bomb error stays on; the runner takes an argument list with `shell=False` and `CREATE_NO_WINDOW`. Fixtures and screenshots use placeholder art drawn by the project. |
| IV. Test-first against fakes | Every task in [tasks.md](./tasks.md) lists its tests first; the suite runs on Linux without Wallpaper Engine; `tests/test_architecture.py` and `tests/test_versions.py`; branch coverage at least 90 %, ruff lint and format, all in CI. The comtypes interface module `adapters/audio/windows_api.py` is left out of coverage (as in the Corsair plugin) and exercised only by a Windows live test that is skipped unless the user opts in. |
| V. Clean Architecture | `domain <- application <- adapters <- composition roots` (`wallpaper_controls/__init__.py`, `library.py`, `main.py`, `adapters/cli/app.py`); processes, files, audio and pictures run off the WebSocket thread (the watcher's timer, the command worker, the audio worker). |
| VI. Verified facts only | Every `-control` command is "upstream" (official documentation) until the live session; `openUrl` and `touchTap` are upstream Stream Dock features; `config.json`'s monitor entries and playlist flag are written from the research and marked unverified in the contract. |

No violations: Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-wallpaper-engine/
├── spec.md, checklists/requirements.md
├── research.md          feasibility (step 2) and the plan decisions below it
├── design.md, design/   icon, colour, control-bar and key-face rounds and the user's picks
├── plan.md              this file
├── data-model.md        settings, view models, states
├── contracts/
│   ├── streamdock.md        events handled and commands sent
│   ├── wallpaper-engine.md  the command allow-list and the files read
│   └── windows-audio.md     the per-app audio session calls
├── quickstart.md
└── tasks.md
```

### Source Code (repository root)

```text
main.py, main.spec                 the plugin's entry point and PyInstaller build (WallpaperControls.exe)
cli.py, cli.spec                   the command line's entry point and build (wallpaper-controls.exe)
src/wallpaper_controls/
├── __init__.py, library.py        the library facade (composition root for library users)
├── main.py                        the plugin's composition root
├── _version.py
├── domain/                        pure: commands (the write gate), wallpapers, current, monitors, browse,
│                                  volume, redact, errors
├── application/                   ports, engine (running check + command queue), watcher (polling and views),
│                                  volume (coalescing), use_cases
└── adapters/
    ├── wallpaper_engine/          install (Steam discovery), files (read-only parsing), processes (psutil),
    │                              runner (subprocess, no shell, no window)
    ├── audio/                     windows (logic, worker thread), windows_api (comtypes), unsupported
    ├── simulator/                 a simulated Wallpaper Engine (processes, files, runner, audio)
    ├── render/                    Pillow pictures from plain view models
    ├── streamdock/                runtime (from the MiraboxSpace SDK), settings, presenter, actions
    └── cli/                       the `wallpaper-controls` command line
com.unotakashi.wallpaperengine.sdPlugin/   manifest.json, propertyInspector/, static/img/
design/                            design sources; design/final feeds scripts/export_icons.py
scripts/                           export_icons, screenshots, licenses, package, exe_smoke, cli_smoke
tests/                             domain, application, adapters, e2e, repository-wide tests
docs/                              development, testing on Windows with the user, images
.github/, .devcontainer/, .claude/skills/{maintenance,release}/
```

**Structure Decision**: the single-project layout of the sibling plugins (MiraBox-Corsair-Headset-Plugin,
MiraBox-System-Monitor-Plugin) with a `src/` package, so the patterns (runtime, scripts, CI, tests) carry over.

## Integration details

| Gesture or timer | Wallpaper Engine or Windows call | Read or write | Expected latency |
|---|---|---|---|
| Pause / Play / Mute / Unmute key released | running check, then `wallpaper64.exe -control pause|play|mute|unmute` | write (allow-list) | unmeasured; target under 1 s |
| Favourite key released | running check, then `-control openWallpaper -file <project.json> [-monitor N]` | write | unmeasured; SC-003 target 3 s |
| Browser knob turned | none (selection only, cached previews) | - | under 0.2 s |
| Browser knob released | as the favourite key, for the selection | write | as above |
| Current wallpaper pressed | Stream Dock `openUrl` with the Workshop page | none to Wallpaper Engine | - |
| Current wallpaper knob turned | none (the monitor shown changes) | - | under 0.2 s |
| Volume knob turned / released | Windows: `ISimpleAudioVolume::SetMasterVolume` / `SetMute` on Wallpaper Engine's sessions | write (Windows audio of Wallpaper Engine only) | under 0.2 s, coalesced |
| Watcher timer, every 1.5 s while a control is visible | process list; `config.json` modification time; `config.json` re-read when it changed; the library rescanned every 60 s | read | milliseconds |
| Volume timer, every 0.5 s while a volume knob is visible | `ISimpleAudioVolume::GetMasterVolume` / `GetMute` | read | milliseconds |

There is no quota. Feedback: a pending ring at once after a release; `showAlert` and the real picture back
when the command failed or Wallpaper Engine is not running; `--` before the first read; "not running" dimmed
when Wallpaper Engine is not running; "unknown" when the files cannot tell; "set up" while Wallpaper Engine's
folder is not found. No credentials exist; the folder override comes from the actions' `folder` setting.

## Design

The user's picks and the sheets: [design.md](./design.md). The renderer (`adapters/render/pictures.py`)
draws control bar layout B, key face A, the stateless command keys (the exported gradient or mono icon with a
"sent" mark or "not running" overlay) and the volume knob proposal, in the themes `mono`, `gradient` and
`grey`; the state names are those of [data-model.md](./data-model.md).

## Complexity Tracking

No deviation from the constitution.
