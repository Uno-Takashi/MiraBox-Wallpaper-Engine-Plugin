---
description: "Task list for the Wallpaper Engine controls (first release)"
---

# Tasks: Wallpaper Engine controls for MiraBox Stream Dock

**Input**: `specs/001-wallpaper-engine/` (spec, research, design, plan, data-model, contracts, quickstart)

**Tests**: required by the constitution (IV) and spec FR-033: every story lists its tests first; they must fail
before the code exists.

**Organization**: by user story in priority order (US1, US2 are P1; US3, US4, US5, US8 are P2). US6 and US7 are a
later feature. Paths are from the repository root; the package is `src/wallpaper_controls/`. Tasks marked
**[USER]** need the user present and are not done by the agent alone.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency)
- **[Story]**: the user story (US1 ...)

---

## Phase 1: Setup (skill step 6)

- [x] T001 Project files: `pyproject.toml` (Python 3.12, websocket-client, Pillow, psutil, comtypes on Windows;
  dev: pyinstaller, pytest, pytest-cov, ruff, websockets; `exclude-newer = "1 day"`; coverage at least 90 %
  branch; ruff), `uv.lock`, `.gitignore`, `src/wallpaper_controls/__init__.py`, `_version.py`, `main.py`, `cli.py`
- [x] T002 [P] Plugin folder `com.unotakashi.wallpaperengine.sdPlugin/manifest.json` (Windows only, the eight
  actions and their controllers, images), `propertyInspector/` (index.html, pi.js, pi.css)
- [x] T003 [P] `scripts/export_icons.py` (headless Chrome) and the exported PNGs from `design/final/` into
  `static/img/` (plugin 144, category 56, action icons 72, key images 144, knob images 176x112, the `-mono`
  key pictures)
- [x] T004 `node <skill>/scripts/check-plugin.mjs com.unotakashi.wallpaperengine.sdPlugin` reports no errors
- [x] T005 [P] `THIRD_PARTY_NOTICES.md` (the MiraboxSpace SDK's MIT notice for the runtime)

---

## Phase 2: Foundational (skill steps 7, 8, 13)

### Tests first

- [x] T006 [P] `tests/test_architecture.py`: the dependency rule; psutil only in `adapters/wallpaper_engine/processes.py`,
  subprocess only in `adapters/wallpaper_engine/runner.py`, comtypes only in `adapters/audio/windows_api.py`, winreg only
  in `adapters/wallpaper_engine/install.py`, PIL only in render and the streamdock layer
- [x] T007 [P] `tests/domain/test_commands.py`: the allow-list, argument lists, refused verbs, monitors and files
- [x] T008 [P] `tests/domain/test_wallpapers.py`, `tests/domain/test_current.py`, `tests/domain/test_small.py`
  (monitors, browse, volume, redaction)
- [x] T009 [P] `tests/application/test_engine.py` (running check before every command, NotRunning sends nothing,
  one running and one waiting command, failures) and `tests/application/test_watcher.py` (polling only while
  subscribed, config re-read on change, library rescans, views) with `tests/application/fakes.py`
- [x] T010 [P] `tests/adapters/wallpaper_engine/`: `test_install.py` (registry reader stub, `libraryfolders.vdf`
  fixtures, the folder override), `test_files.py` (fixture trees in `tests/data/`; the `browser` object dropped;
  size limits; previews contained), `test_processes.py` (fake psutil), `test_runner.py` (fake subprocess: list,
  no shell, no window flag, timeout)
- [x] T011 [P] `tests/adapters/streamdock/test_runtime.py` (dispatch, registration, a failing handler, the log file
  under `logs/` next to the executable, FR-034), `tests/adapters/streamdock/test_settings_presenter.py` and
  `tests/adapters/simulator/test_simulator.py`
- [x] T012 [P] `tests/test_versions.py` and `tests/test_composition.py` (the plugin's composition root, the
  simulator setting)

### Implementation

- [x] T013 `src/wallpaper_controls/domain/`: `errors.py`, `commands.py` (the write gate), `wallpapers.py`
  (data-model.md `Wallpaper.title`: plain text, at most 120 characters, "Untitled"; `Wallpaper.everyone`: only
  `rating` "Everyone"), `current.py` (data-model.md `CurrentWallpapers`), `monitors.py`, `browse.py`, `redact.py`
- [x] T014 `src/wallpaper_controls/application/`: `ports.py`, `engine.py`, `watcher.py`
- [x] T015 `src/wallpaper_controls/adapters/wallpaper_engine/`: `install.py`, `files.py`, `processes.py`,
  `runner.py`
- [x] T016 [P] `src/wallpaper_controls/adapters/simulator/` (processes, files with generated previews, a runner
  that updates the current wallpaper, audio)
- [x] T017 [P] `src/wallpaper_controls/adapters/streamdock/runtime/` (from the sibling plugins; MiraboxSpace SDK
  notice) and `settings.py` (data-model.md Settings: `theme` mono / gradient / grey, default mono; `wallpaper`;
  `monitor` "" or "0" to "15", current without All; `previews` everyone / all; `folder` used only when it holds
  Wallpaper Engine's executable; `selected`)
- [x] T018 `src/wallpaper_controls/adapters/render/pictures.py` base: canvas, fonts, previews, `data_url`
- [x] T019 `src/wallpaper_controls/library.py` and `src/wallpaper_controls/main.py` (composition roots); the
  fake Stream Dock run of quickstart scenario 3 passes

**Checkpoint**: the plugin registers and draws a placeholder for every action against the fake Stream Dock.

---

## Phase 3: User Story 1 - Pause and resume every wallpaper (P1) MVP

### Tests for User Story 1

- [x] T020 [P] [US1] `tests/adapters/streamdock/test_command_keys.py`: release queues one pause / play; not
  running: nothing sent, `showAlert`, "not running" picture; a held key sends nothing; the sent mark clears
- [x] T021 [P] [US1] `tests/adapters/render/test_pictures.py`: command key pictures (sizes, themes, overlays)

### Implementation for User Story 1

- [x] T022 [US1] `src/wallpaper_controls/adapters/streamdock/actions/command_key.py` and the registry in
  `actions/__init__.py`; `presenter.py` for command keys
- [x] T023 [US1] `render/pictures.py`: `draw_command_key` over the exported icons
- [x] T024 [US1] property inspector: the theme row for every action

**Checkpoint**: Pause and Play work against the fakes.

---

## Phase 4: User Story 2 - Favourite wallpaper key (P1)

### Tests for User Story 2

- [x] T025 [P] [US2] `tests/adapters/streamdock/test_wallpaper_key.py`: open on the target, pending until
  confirmed, current mark, missing, set up, hidden previews, not running
- [x] T026 [P] [US2] `tests/adapters/render/test_pictures.py`: key face A in every state and theme; animated
  GIF and WebP previews drawn from their first frame (FR-019); a decompression bomb and an undecodable file give
  the placeholder

### Implementation for User Story 2

- [x] T027 [US2] `actions/wallpaper_key.py` (favourite) and its presenter part
- [x] T028 [US2] `render/pictures.py`: `draw_wallpaper_key` (key face A)
- [x] T029 [US2] property inspector: wallpaper, monitor, previews and folder rows; the `describe` answer

---

## Phase 5: User Story 3 - Wallpaper browser knob (P2)

### Tests for User Story 3

- [x] T030 [P] [US3] `tests/adapters/streamdock/test_browser_knob.py`: turns move and clamp without sending,
  the selection saved, a press opens, empty library, not running, touch switches the target
- [x] T031 [P] [US3] `tests/adapters/render/test_pictures.py`: control bar B in every state and theme

### Implementation for User Story 3

- [x] T032 [US3] `actions/browser_knob.py` and its presenter part
- [x] T033 [US3] `render/pictures.py`: `draw_wallpaper_knob` (control bar B)

---

## Phase 6: User Story 4 - Current wallpaper display (P2)

### Tests for User Story 4

- [x] T034 [P] [US4] `tests/adapters/streamdock/test_current.py`: key and knob show the monitor's wallpaper,
  unknown, a turn switches the monitor, a press sends only `openUrl` for Workshop items

### Implementation for User Story 4

- [x] T035 [US4] `actions/current.py` (key and knob) and `runtime/action.py` `open_url`

---

## Phase 7: User Story 5 - Mute and unmute wallpaper sound (P2)

### Tests for User Story 5

- [x] T036 [P] [US5] `tests/adapters/streamdock/test_command_keys.py`: mute and unmute as US1

### Implementation for User Story 5

- [x] T037 [US5] the mute and unmute entries of the command-key registry and their icons

---

## Phase 8: User Story 8 - Wallpaper volume knob (P2)

### Tests for User Story 8

- [x] T038 [P] [US8] `tests/domain/test_small.py` (volume steps), `tests/application/test_volume.py` (coalescing, pending,
  no sound, not running), `tests/adapters/audio/test_windows.py` (fake COM objects: sessions matched by folder,
  every session changed), `tests/adapters/audio/test_windows_live.py` (read-only listing, skipped unless the user
  sets `WALLPAPER_CONTROLS_LIVE_AUDIO=1` on Windows), `tests/adapters/streamdock/test_volume_knob.py`
- [x] T039 [P] [US8] `tests/adapters/render/test_pictures.py`: the volume knob in every state and theme

### Implementation for User Story 8

- [x] T040 [US8] `domain/volume.py` (data-model.md `SoundView.level`: 0 to 100, steps of 5, clamped),
  `application/volume.py` (`SoundView.pending` until confirmed or 2 s)
- [x] T041 [US8] `adapters/audio/windows.py`, `adapters/audio/windows_api.py` (comtypes, out of coverage),
  `adapters/audio/unsupported.py`, the simulator's audio
- [x] T042 [US8] `actions/volume_knob.py`, `render/pictures.py` `draw_volume_knob`

---

## Phase 9: Polish & Cross-Cutting Concerns (skill steps 13 to 17)

- [x] T043 [P] `src/wallpaper_controls/adapters/cli/app.py` (`status`, `list`, `sound`, `pause`, `play`, `mute`,
  `unmute`, `open`, `get-wallpaper`, and the read-only `doctor`; `--simulator`, `--json`) and
  `tests/adapters/cli/test_cli.py`
- [x] T044 [P] `tests/e2e/test_e2e.py`: the plugin between a fake Stream Dock (websockets) and the simulator;
  the log written during the run holds no profile path, account name or pairing GUID (SC-006)
- [x] T045 [P] `scripts/screenshots.py` and `docs/images/` (from the real renderer, built-in font)
- [x] T046 [P] `main.spec`, `cli.spec`, `scripts/exe_smoke.py`, `scripts/cli_smoke.py`, `scripts/licenses.py`,
  `scripts/package.py`, `packaging/licenses/`; `tests/test_packaging.py`, `tests/test_licenses.py`,
  `tests/test_exe_smoke.py`, `tests/test_plugin_folder.py`
- [x] T047 [P] `.github/workflows/` (`ci.yml`, `test.yml`, `build.yml` on Windows, `release.yml`, `coverage.yml`;
  actions pinned to commits, least privilege, attestations), `dependabot.yml`, PR and issue templates;
  `tests/test_workflows.py`
- [x] T048 [P] `.devcontainer/` (Python 3.12, uv, Node.js for the skill's checks) and
  `.claude/skills/maintenance`, `.claude/skills/release`
- [x] T049 Documents: `README.md` (badges, unofficial notice), `AGENTS.md`, `CLAUDE.md`, `CHANGELOG.md`,
  `CONTRIBUTING.md`, `SECURITY.md`, `docs/development.md`, `docs/testing-windows.md` (the live checks in order)
- [x] T050 Coverage at least 90 %, ruff clean, `check-plugin.mjs` clean, the fake Stream Dock scenario passes
- [x] T051 `speckit-converge` by hand: every requirement traced to code and tests; the Spec Kit documents match
  the code
- [ ] T052 [USER] Read-only checks on the user's PC (`docs/testing-windows.md` part 1), then each command once
  (part 2); results into `research.md`
- [ ] T053 [USER] Install into MiraBox Stream Dock and check every acceptance scenario on the N4 Pro (skill
  steps 14 and 16)
- [ ] T054 [USER] Review the volume knob's picture (design.md); a release only when the user asks (step 15)

---

## Dependencies & Execution Order

- Setup (T001 to T005) first; Foundational (T006 to T019) blocks every story.
- US1 (T020 to T024) is the MVP; US5 (T036, T037) reuses its command key; US2 (T025 to T029) before US3 and US4,
  which reuse the wallpaper pictures and the `describe` answer; US8 (T038 to T042) is independent of US2 to US5.
- Polish (T043 to T051) after the stories; T052 to T054 need the user.
- Within a story: tests first (they fail), then the implementation, then the property inspector part.
- FR-014 (Stop, Next, Random) has no task on purpose: User Stories 6 and 7 are a later feature (FR-030).

## Consistency analysis (`speckit-analyze` by hand, 2026-12-23)

Run with `.specify/feature.json` set to `specs/001-wallpaper-engine`; spec, plan, data model, contracts, tasks
and the constitution read.

| ID | Category | Severity | Location | Finding | Fixed |
|---|---|---|---|---|---|
| E1 | Coverage | HIGH | data-model.md Settings, tasks T017 | the constrained settings fields were not cited by the implementing task | T017 cites every Settings field and its rule |
| E2 | Coverage | HIGH | data-model.md `Wallpaper.title`, `SoundView.level` | constrained fields not cited | T013 and T040 cite them |
| E3 | Coverage | MEDIUM | spec FR-019 | no test named the first-frame rule | T026 |
| E4 | Coverage | MEDIUM | spec FR-034, SC-006 | the log file and its redaction had no test task | T011, T044 |
| F1 | Inconsistency | MEDIUM | plan.md Constitution Check IV, tasks | the plan names a Windows live audio test that no task created | T038 |
| E5 | Coverage | LOW | spec FR-014 | no task | intended: later feature (note above) |
| E6 | Coverage | LOW | spec SC-003 | the 3 s target cannot be built, only measured | T052 measures it |

After the fixes: no CRITICAL or HIGH finding. Coverage: FR-001 to FR-013 and FR-015 to FR-034 each have at
least one task (FR-001, FR-002, FR-003: T009, T014, T020, T022, T025; FR-004: T007, T013; FR-005 to FR-008: T010,
T015; FR-010: US1, US5; FR-011: US2; FR-012: US3; FR-013: US4; FR-015: US8; FR-016: T025, T030, T038;
FR-017: T008, T029; FR-018: T025, T029; FR-019: T026; FR-020: T009, T010; FR-021: T021, T024; FR-031: T002,
T047; FR-032: T002, T049; FR-033: every phase; FR-034: T011). The constitution's gates (allow-list, running
check, read-only files, no `browser` object, argument lists, test bar, layers) map to T006, T007, T009, T010.

## Phase 10: Convergence (`speckit-converge` by hand, 2026-12-23)

Checked against the code: FR-001 to FR-021 and FR-030 to FR-034 (FR-014 is a later feature), SC-001 to SC-008, the
acceptance scenarios of US1 to US5 and US8, the edge cases, the plan's decisions (polling, queue, config parsing,
per-app volume, pictures, icons, simulator, builds, dependency versions) and the six constitution principles.

| ID | Gap Type | Severity | Source | Evidence | Remaining Work |
|---|---|---|---|---|---|
| F1 | missing | MEDIUM | spec Edge Cases (monitor that disappears) | the favourite key and the browser sent `-monitor N` for a monitor config.json no longer listed | show "NO MONITOR", send nothing (T055) |

Not code gaps (they need the user, T052 to T054): SC-001, SC-003 and SC-007 measured on the device, SC-008 the volume
knob's picture approved, every `-control` command and the audio sessions tried for real.

- [x] T055 Show "NO MONITOR" and send nothing when the chosen monitor is no longer listed, per spec Edge Cases
  (missing): `EngineView.has_monitor`, `presenter._target`, `WallpaperKey` / `BrowserKnob` releases, tests in
  `tests/adapters/streamdock/`, data-model state `no-monitor`

After T055: converged; every remaining task is a [USER] task.

