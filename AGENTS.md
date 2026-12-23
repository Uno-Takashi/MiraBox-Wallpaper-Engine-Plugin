# AGENTS.md

Guidance for AI coding agents (Claude Code, Codex, Copilot and others) working on this repository.
Humans: see [README.md](README.md) and [docs/development.md](docs/development.md).

## What this is

A MiraBox Stream Dock plugin for Wallpaper Engine on Windows, written in Python and packaged with PyInstaller as
`WallpaperControls.exe`, plus a command line (`wallpaper-controls`) and a Python library (`wallpaper_controls`).
Eight actions (`com.unotakashi.wallpaperengine.<kind>`): `pause`, `play`, `mute`, `unmute` (stateless keys),
`favourite` (a key showing a wallpaper's preview; press opens it), `current` (key or knob: what a monitor shows),
`browse` (knob: turn through the wallpapers, press opens) and `volume` (knob: Wallpaper Engine's per-app volume in
Windows). Commands go through Wallpaper Engine's documented `-control` command line, only on a key or knob
release, only while Wallpaper Engine runs. Unofficial; not affiliated with Wallpaper Engine, Valve or MiraBox.

The documents are kept the GitHub Spec Kit way (specify-cli 1.5.1): the rules in
`.specify/memory/constitution.md`, the first feature in `specs/001-wallpaper-engine/` (spec, research, design and
its sheets, plan, data model, contracts, quickstart, tasks). Keep them true when the code changes; a new feature
gets a new folder (`speckit-specify`), and before `speckit-plan` / `tasks` / `analyze` / `implement` / `converge` in
a checkout without `.specify/feature.json`, write `{"feature_directory": "specs/<NNN-name>"}` there (it is local
state, git-ignored).

## Commands

```bash
uv sync                          # set up
uv run pytest -q                 # tests with branch coverage (fails under 90 %); no Wallpaper Engine needed
uv run ruff check . && uv run ruff format --check .
uv run python cli.py --simulator status     # the command line on the simulated Wallpaper Engine
uv run python scripts/screenshots.py        # after changing adapters/render or the presenter (CI checks docs/images)
uv run python scripts/exe_smoke.py --source                    # the plugin against a fake Stream Dock (simulator)
uv run python scripts/export_icons.py --chrome <chrome> --workdir <dir>   # after changing design/final/*.svg
```

Building (Windows only): `uv run pyinstaller --noconfirm main.spec` then `scripts/exe_smoke.py`;
`uv run pyinstaller --noconfirm cli.spec` then `scripts/cli_smoke.py` (both use only the simulator by default;
`--this-pc` adds read-only runs on this PC: CI's runner passes it; on a PC with Wallpaper Engine never pass it
without the owner's agreement); then `scripts/licenses.py` and
`scripts/package.py plugin|cli`. CI (`ci.yml`) runs the checks (`test.yml`, Linux) and the build (`build.yml`,
windows-latest) on every push to `main` and every pull request; a `v*` tag runs both again and publishes a release
(`release.yml`). Environment: `.devcontainer/` (the simulator). Maintenance: `.claude/skills/maintenance/SKILL.md`;
releases: `.claude/skills/release/SKILL.md`.

## Layers (Clean Architecture)

`src/wallpaper_controls/`, with the dependency rule enforced by `tests/test_architecture.py`:

```
domain  <-  application  <-  adapters  <-  composition roots
```

- `domain/` - pure Python: `commands` (the write gate: the allow-list and argument checks), `wallpapers`
  (project.json, plain-text titles, safe preview names, keys), `current` (config.json's selection), `monitors`,
  `browse`, `volume`, `redact`, `errors`.
- `application/` - `ports` (protocols), `engine` (`Engine.send`: gate, running check, run; `CommandQueue`: one runs,
  one waits), `watcher` (one poller for every visible control: process, config.json's modification time, library
  every 60 s; `EngineView`), `volume` (`VolumeMonitor`, coalesced writes; `SoundView`).
- `adapters/`:
  - `wallpaper_engine/` - `install` (Steam registry, `libraryfolders.vdf`, the folder setting), `files` (read-only
    parsing; the `browser` object of config.json dropped while parsing; size limits; contained previews),
    `processes` (psutil), `runner` (subprocess: a list, no shell, `CREATE_NO_WINDOW`).
  - `audio/` - `windows` (logic on a COM worker thread) over `windows_api` (comtypes, static interfaces; out of
    coverage, Windows only), `unsupported`.
  - `simulator/` - a simulated Wallpaper Engine (processes, files with generated previews, runner, audio).
  - `render/` - Pillow pictures from plain view models (imports no domain or application).
  - `streamdock/` - `runtime/` (WebSocket, dispatch, `Action`, `Timer`, `Logger` with redaction; derived from the
    MiraboxSpace SDK), `actions/` (`CommandKey`, `WallpaperKey`, `CurrentWallpaper`, `BrowserKnob`, `VolumeKnob`;
    `action_factory(services)`), `presenter`, `previews` (`PreviewStore`), `settings`.
  - `cli/` - `wallpaper-controls`, a second composition root.
- Composition roots: `wallpaper_controls/__init__.py` + `library.py` (`open_services`, the simulator switch
  `WALLPAPER_CONTROLS_SIMULATOR`), `main.py` (the plugin), `adapters/cli/app.py`. The root `main.py` and `cli.py` only
  put `src` on the path.

## Rules

- **Wallpaper Engine is protected.** Commands only from `domain/commands.py`'s allow-list (pause, play, mute,
  unmute, openWallpaper; getWallpaper only from the command line), only from a key or knob release, only through
  `Engine.send` (which checks that Wallpaper Engine runs and uses that executable). Never send any other command
  (stop, nextWallpaper, closeWallpaper, applyProperties, revealWallpaper ...), never start, quit or reconfigure
  Wallpaper Engine or its service, never write any of its files or Steam's. Widening the allow-list needs a spec
  change, the contract, tests, and a try with the user present.
- **No real Wallpaper Engine during development.** Never run `-control` commands, never start `wallpaper32.exe` /
  `wallpaper64.exe`, and never read the real `config.json` or Steam files without the user's agreement; the tests use
  fixtures and the simulator. Never read or log `browser.pairingguid`. Never enumerate or change the real audio
  sessions without the user present (`tests/adapters/audio/test_windows_live.py` is opt-in).
- **Untrusted Workshop content.** Titles are plain text, previews are decoded with Pillow's limits and only from the
  item's own folder, hidden previews are never read. Arguments are lists; never a shell.
- **MiraBox Stream Dock.** Do not copy into its plugins folder, quit it or restart it unless the user asks.
- **Secrets.** Never read, print or copy a `.env` file. Logs hide the user's name and profile path.
- **Dependency rule.** Inner layers never import outer ones; psutil only in `adapters/wallpaper_engine/processes.py`,
  subprocess only in `runner.py`, winreg only in `install.py`, comtypes and ctypes only in `audio/windows_api.py`, PIL
  only in render and the streamdock layer. Native bindings load lazily so every module imports on Linux.
- **Language.** English for code, comments, docs, commit messages and UI strings; "MiraBox Stream Dock" in prose.
- **Style.** Python 3.12, ruff (line length 120), small typed modules, explicit registration (actions in
  `adapters/streamdock/actions/__init__.py`; lazily imported modules in `LAZY_MODULES` of both specs).
- **Tests.** By layer (`tests/domain`, `tests/application` with `fakes.py`, `tests/adapters/*`, `tests/e2e`, and the
  repository-wide tests). Every behaviour change comes with tests that run without Wallpaper Engine. Never replace
  `time.sleep` itself (patch `main.sleep`); `tests/conftest.py` fails a test that does.
- **Pictures.** Drawing only in `adapters/render`, content only in the presenter; keep the chosen designs (key face
  A, control bar B, framed icons in the sky / violet gradient; themes mono (default), gradient, grey). Regenerate
  `docs/images` with the script; re-export the icons from `design/final` with `scripts/export_icons.py`.
- **Versions.** `pyproject.toml`, `manifest.json` and `src/wallpaper_controls/_version.py` agree (a test checks it);
  CHANGELOG entry for user-visible changes. Never rename an action UUID or a setting key.
- **Threads.** Processes, files, audio and preview decoding never run on the WebSocket thread: the watcher's timer
  thread, the command queue's worker, the audio worker and the preview loader do.

## Gotchas

- WSL sees Linux, not Windows: from WSL, run Windows checks with the Windows `uv.exe` in a Windows clone.
- `config.json` has a `WsiAccount` section before the account's: the selection is in the first section that has
  `general.wallpaperconfig.selectedwallpapers`.
- Windows reports more displays than Wallpaper Engine's monitors (3 against 2 on the user's PC): targets are
  Wallpaper Engine's monitor numbers.
- Wallpaper Engine pauses itself under fullscreen windows: paused and muted state cannot be shown.
- Stream Dock must be quit before replacing `WallpaperControls.exe` and reads the manifest only at start-up.
- The packaged plugin has no console window; logs go to `logs/plugin.log` next to the executable (`PLUGIN_LOG_DIR`
  moves them, for tests).
- `setImage` has no state field: the controls resend the whole picture when anything changes (never twice the same).
