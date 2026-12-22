# MiraBox Wallpaper Engine Plugin Constitution

## Core Principles

### I. Wallpaper Engine and the desktop are protected (NON-NEGOTIABLE)

- The plugin sends a Wallpaper Engine command only when the user explicitly presses a control: a key
  release or a knob press. Turning a knob, a timer, start-up, a control appearing, a settings change or a
  file change never sends a command; a knob turn may only move a selection or change what is shown.
- Before every `-control` command the plugin checks that Wallpaper Engine (`wallpaper32.exe` or
  `wallpaper64.exe`) is running as the signed-in user, and sends the command through that same executable.
  When it is not running, nothing is sent and the control shows "not running": the plugin never starts
  Wallpaper Engine or a second instance of it.
- Only the commands in the allow-list of `specs/*/contracts/wallpaper-engine.md` are sent, through one write
  gate in the domain layer. Never sent: undocumented commands (for example `revealWallpaper`), anything that
  starts, quits, restarts or reconfigures Wallpaper Engine or its service, and anything that subscribes to,
  unsubscribes from or deletes Workshop items.
- Wallpaper Engine's files are read-only: the plugin never writes, moves or deletes `config.json`,
  `project.json`, previews or anything else under the Wallpaper Engine or Steam folders.
- Tests, CI and development runs never start `wallpaper32.exe` or `wallpaper64.exe` and never send a
  `-control` command: they use a fake process runner, fake Wallpaper Engine folders and a fake Stream Dock.
  Read-only probes of the real installation run only with the user's consent; a `-control` command on the
  real PC (even `getWallpaper`) is sent only with the user present and agreeing.

Rationale: every command changes the user's desktop, and starting the executable while Wallpaper Engine is
not running may launch a second instance.

### II. Private data stays private

- The plugin needs no credentials. It reads only the keys of `config.json` it needs and never reads, logs,
  prints, stores or draws `browser.pairingguid` (the mobile pairing secret).
- The Steam account name (the section name in `config.json`) and the user's profile path are never logged,
  printed, committed or drawn; logs redact them.
- No one opens a `.env` file, another app's credential or token store, or a credentials file they did not
  create.

### III. Workshop content is untrusted

- Titles, descriptions, `project.json` files and preview images come from third parties. They are parsed
  with size limits, shown as plain text only, and decoded with Pillow's decompression-bomb limit kept on;
  a file that fails to parse is skipped, never fatal.
- Paths taken from Wallpaper Engine's files are resolved and accepted only inside the Wallpaper Engine and
  Steam library folders. Nothing from a Workshop item is executed or opened by the plugin.
- Every process is started with its arguments as a list, never through a shell or a command string, and
  without a console window. JSON passed to Wallpaper Engine is built and validated by the plugin.
- The repository never contains Workshop images or Wallpaper Engine assets: documents and tests use
  placeholder art and fixtures drawn for this project.

### IV. Test-first against fakes

Tests are written before the code they cover and fail first. Tests are organised by layer:
`tests/domain`, `tests/application` (with in-memory fakes in `tests/application/fakes.py`),
`tests/adapters/*` (against fake processes, fixture folders and fake Windows APIs) and `tests/e2e` (the plugin
between a fake Stream Dock and a fake Wallpaper Engine). `tests/test_architecture.py` enforces the dependency
rule and `tests/test_versions.py` the version agreement. `uv run pytest -q` passes with the network off and
without Windows or Wallpaper Engine, with branch coverage at or above 90 %; `ruff check` and
`ruff format --check` pass. Windows-only adapters (the process list, displays, audio sessions) sit behind
ports; on Windows they are exercised read-only by live tests and by the smoke test of the frozen binary.

### V. Clean Architecture

`domain <- application <- adapters <- composition root`. The domain is pure Python (no I/O, threads,
clocks, subprocess, Pillow, websocket or Windows APIs) and holds the write gate. Application code reaches
time, files, processes and Wallpaper Engine only through ports defined as `typing.Protocol`. Concrete
adapters are wired only in a composition root. Starting processes, reading files and decoding images run off
the WebSocket thread.

### VI. Verified facts only

Every statement about MiraBox Stream Dock, Wallpaper Engine or Windows is verified (with the device, OS and
versions) or labelled "upstream" with its source, or "CI only". Wallpaper Engine's local files are
undocumented: the plugin fails soft when they change, and documents say so. Documents and specs match the
code; unverified behaviour is written down as unverified.

## Product Constraints

- Windows only: Wallpaper Engine runs only on Windows, so the manifest lists Windows alone and no macOS build
  or release asset is made.
- Unofficial: the README's first paragraph says the plugin is not affiliated with or endorsed by Wallpaper
  Engine or its developers, Valve or Steam, or MiraBox; their names are used only to say what it works with.
- The user makes every user-facing choice: the spec, go / no-go, icons, colours, the control-bar layout, key
  faces and releases. The control bar defaults to mono (white on black); colour themes are optional.
- Action UUIDs never change after a release; versions agree in `pyproject.toml`, `manifest.json` and the
  version module.
- Supported: MiraBox Stream Dock 3.10.206 or later on Windows 11 with Wallpaper Engine 2.8 or later from
  Steam; the N4 Pro's keys (144x144) and knob segments (176x112).
- Stack: Python 3.12, websocket-client, Pillow, PyInstaller on Windows, uv; plugin id prefix
  `com.unotakashi.`.

## Development Workflow

- Spec Kit flow per feature: specify, clarify, plan, tasks, analyze, implement, converge. The feasibility
  verdict (go / no-go) is approved by the user before any design or code is accepted.
- English for code, comments, UI strings, documents and commit messages; Conventional Commits.
- Installing anything outside the project, quitting MiraBox Stream Dock, copying into its plugins folder,
  sending any command to the real Wallpaper Engine, tagging and publishing happen only with the user's
  consent.
- The test bar matches the sibling plugin MiraBox-Corsair-Headset-Plugin: tests by layer, the architecture
  and version tests, branch coverage at least 90 %, ruff lint and format, all in CI on every push.

## Governance

This constitution overrides other practices in this repository. Amendments go through
`speckit-constitution` with a version bump (MAJOR for removing or redefining a principle, MINOR for a new
one, PATCH for wording) and a note in the pull request; plans re-check the gates after each amendment.

**Version**: 1.0.0 | **Ratified**: 2026-12-22 | **Last Amended**: 2026-12-22
