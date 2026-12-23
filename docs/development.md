# Development

## Set-up

- [uv](https://docs.astral.sh/uv/) (it installs the pinned Python, `.python-version`: 3.12.16, the newest 3.12).
- `uv sync` creates `.venv` from `uv.lock`. Dependencies are resolved at their latest releases at least a day old
  (`exclude-newer = "1 day"` in `pyproject.toml`).
- Node.js 18+ only for the building-streamdock-integrations skill's checks (`check-plugin.mjs`,
  `fake-streamdock.mjs`, `svg-tools.mjs`).

```bash
uv sync
uv run pytest -q
uv run ruff check . && uv run ruff format --check .
```

Nothing here needs Wallpaper Engine, Windows, a network or a device: the tests use fixtures, fakes and the simulated
Wallpaper Engine. Do not run `-control` commands or read the real Wallpaper Engine's files while developing; the
checks with the real one are in [testing-windows.md](testing-windows.md), with the owner present.

### Dev Container

`.devcontainer/` (Ubuntu 26.04, uv, Node.js, gh, Claude Code) sets `WALLPAPER_CONTROLS_SIMULATOR=1`: the command
line and the plugin use the simulated Wallpaper Engine there.

### Spec Kit

The documents follow [GitHub Spec Kit](https://github.com/github/spec-kit) 1.5.1 (`specify-cli`; the command skills
are in `.claude/skills/speckit-*`). A change of behaviour starts in the feature's `spec.md` (or a new feature folder
via `speckit-specify`), then the plan, tasks and code. `.specify/feature.json` is local state: in a fresh clone write
`{"feature_directory": "specs/001-wallpaper-engine"}` there before `speckit-plan`, `speckit-tasks`,
`speckit-analyze`, `speckit-implement` or `speckit-converge`.

### Maintenance and releases

`/maintenance` (`.claude/skills/maintenance/SKILL.md`) updates dependencies, the Dev Container and the Actions;
`/release` (`.claude/skills/release/SKILL.md`) publishes a version.

## Layers and the dependency rule

See [AGENTS.md](../AGENTS.md#layers-clean-architecture). `tests/test_architecture.py` enforces it: the domain is pure,
the application reaches the world only through ports, and the risky libraries stay in one adapter each (psutil,
subprocess, winreg, comtypes).

## Running with the simulated Wallpaper Engine

```bash
uv run python cli.py --simulator status
WALLPAPER_CONTROLS_SIMULATOR=1 node <skill>/scripts/fake-streamdock.mjs --plugin-dir com.unotakashi.wallpaperengine.sdPlugin -- uv run --frozen python main.py
uv run python scripts/exe_smoke.py --source
```

The simulator has two monitors, seven wallpapers (one rated "Questionable", one without a preview, one with a
Japanese title, one bundled) and an audio session at 40 %.

## Building

On Windows (PyInstaller does not cross-compile; from WSL use the Windows `uv.exe` in a Windows clone):

```powershell
uv run pyinstaller --noconfirm main.spec        # dist\WallpaperControls.exe
uv run python scripts/exe_smoke.py              # the simulated Wallpaper Engine only
uv run pyinstaller --noconfirm cli.spec         # dist\wallpaper-controls.exe
uv run python scripts/cli_smoke.py
uv run python scripts/licenses.py --platform windows-x86_64 --build build/main --build build/cli --out dist/THIRD_PARTY_LICENSES-windows-x86_64.txt
uv run python scripts/package.py plugin --win dist/WallpaperControls.exe --licenses dist/THIRD_PARTY_LICENSES-windows-x86_64.txt
uv run python scripts/package.py cli --binary dist/wallpaper-controls.exe --platform windows-x86_64 --licenses dist/THIRD_PARTY_LICENSES-windows-x86_64.txt
```

Both smoke tests use only the simulated Wallpaper Engine by default. `--this-pc` adds read-only runs on this PC
(the Steam registry value, Wallpaper Engine's files, the process list; never the audio sessions): CI passes it on its
runner, which has no Wallpaper Engine. On a PC with Wallpaper Engine that is a read-only probe: pass it there only
with the owner's agreement.

## Images

- `docs/images/*.png` come from the real renderer (`scripts/screenshots.py`, Pillow's built-in font, simulator
  previews); CI regenerates them and fails when they differ.
- The plugin's icons come from `design/final/*.svg` (the user's picks, `specs/001-wallpaper-engine/design.md`):
  `uv run python scripts/export_icons.py --chrome <chrome.exe> --workdir <a folder Chrome can write>` renders them
  with headless Chrome at the manifest's sizes, plus the `-mono` key pictures the renderer uses.
- The design sheets are in `specs/001-wallpaper-engine/design/` with their sources in `design/`.

## Releasing

CI builds on every push; a tag `vX.Y.Z` matching the three version files runs `release.yml`: tests, the Windows
build, checksums, build provenance, and a GitHub release whose notes come from `CHANGELOG.md`.
