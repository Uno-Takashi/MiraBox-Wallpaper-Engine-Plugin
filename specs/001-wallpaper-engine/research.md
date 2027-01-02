# Research: MiraBox Wallpaper Engine Plugin

Phase 0 research for [spec.md](spec.md), written in step 2 of the building-streamdock-integrations skill
before `speckit-plan` runs. Checked on 2026-12-22. Nothing was sent to Wallpaper Engine: every check only read
files, the process list or the web. No `-control` command was run, not even `getWallpaper`.

## Feasibility verdict

- **Decision**: **Go with limits**, approved by the user on 2026-12-23 (answer: approve Wallpaper Engine
  among the plugins "to build with limits"). The read-only checks and command tests in "Open questions" happen
  later, with the user present.
- **Rationale**: Wallpaper Engine has an official command-line control (`wallpaper64.exe -control <command>`)
  that a plugin running as the signed-in user can call, and its local files give the installed wallpapers,
  titles, previews and the current wallpaper per monitor. Every control in the spec can be built, but some only
  with limits (below).
- **Alternatives considered**: driving Wallpaper Engine's window or tray menu with simulated input (fragile,
  steals focus); the Android companion app's pairing channel (undocumented and needs the pairing secret the
  plugin must not read); Wallpaper Engine's web wallpaper API (runs inside a wallpaper, not outside it).
- Not possible / limits:
  - Paused, stopped and muted state cannot be read back, and Wallpaper Engine pauses itself while a window is
    maximised or fullscreen (on this PC), so a key cannot show the true state (decision D1).
  - Pause, stop and mute apply to every monitor; per-monitor pause or mute is impossible.
  - Wallpaper Engine's own volume cannot be read or set; the Windows per-app volume of `wallpaper64.exe` is the
    alternative, unverified (decision D4).
  - Windows only: Wallpaper Engine has no macOS or Linux version.

## Summary

- Interface: Wallpaper Engine's official command-line control, `wallpaper32.exe` / `wallpaper64.exe -control
  <command>` while Wallpaper Engine runs; only `getWallpaper` returns anything (a path on stdout). Installed
  wallpapers and the current wallpaper per monitor come from local files Wallpaper Engine does not document
  (`config.json`, each item's `project.json` and preview).
- Authentication: none. Wallpaper Engine runs as the signed-in user and is not elevated.
- Limits: commands go one way; no push, so `config.json` is polled; the delay per command is unmeasured.
- Operating systems: Windows only (the official help page); the manifest lists Windows alone.
- Stream Dock: N4 Pro, MiraBox Stream Dock 3.10.206.1211 (found running on 2026-12-22): keys 144x144, knob
  segment 176x112. Most previews are square and fit keys.
- Spec Kit: 1.5.1 via `specify init --here --force --non-interactive --integration claude --script sh
  --ignore-agent-tools`.

## Decisions for the user

All answered by the user on 2026-12-23 and recorded under Clarifications in the spec.

### D1. Pause/Play and Mute/Unmute: stateless keys or a toggle (FR-010)

**Answered on 2026-12-23: A, separate stateless keys** (Pause, Play, Mute, Unmute; no toggle).

| Option | What the user sees | Trade-off |
|---|---|---|
| A. Stateless keys (recommended) | Separate Pause, Play, Mute and Unmute keys, each always showing its own icon | Never wrong, because it claims nothing; costs two keys per pair |
| B. Toggle showing the last command | One key per pair; each press alternates, the face shows the last command sent, with an "assumed" mark | Saves a key, but goes wrong when Wallpaper Engine pauses itself (maximised or fullscreen window, sleep) or the tray menu is used |
| C. Both | Both action types in the actions list | More to build and test |

Not offered: detecting the paused state from the process's CPU load (unmeasured, would need probes).

### D2. Which features first (FR-030)

**Answered on 2026-12-23: A plus the volume knob** (US1, US2, US3, US4, US5 and US8; Stop, Next and Random
later).

| Option | Contents |
|---|---|
| A. Proposed first release | Pause/Play (US1), Favourite key (US2), Browser knob (US3), Current wallpaper (US4), Mute (US5) |
| B. Keys only | US1, US2, US4 (key form), US5, US6; knobs in a later feature |
| C. Everything in the spec | US1 to US8 |

Later candidates (out of scope for 001, from the controls table below): playlist and profile keys (nothing is
saved today), desktop icons toggle, clear monitor, property presets, property and scheme-colour knobs, pop-out
window, undo of the last wallpaper change.

### D3. Animated key faces (FR-019)

**Answered on 2026-12-23: A, first frame only.**

8 of the 20 Workshop previews here are animated GIFs and one is an animated WebP with the wrong extension.

| Option | Trade-off |
|---|---|
| A. First frame only (recommended for 001) | Cheapest and safest; every preview still shows |
| B. Animation option, off by default | Plays GIF/WebP on keys by resending images; the CPU load and the frame rate MiraBox Stream Dock accepts are unmeasured |
| C. Always animated | Same cost, with no way to turn it off |

### D4. Volume knob through the Windows per-app audio session (US8)

**Answered on 2026-12-23: A, build it.** The read-only listing of the audio sessions happens later with the
user present; until then the knob is tested with fakes only.

| Option | Trade-off |
|---|---|
| A. Include it, after a read-only probe | Reads and sets the volume of `wallpaper64.exe`'s audio session with Windows Core Audio, as the Corsair headset plugin does for its output; reads back the real value. Needs a read-only listing of the audio sessions with the user present: web wallpapers may play sound from helper processes instead |
| B. Leave it out | No volume control; the Mute key only |

### D5. Approve the verdict and the probes

**Answered on 2026-12-23: verdict approved (go with limits).** The probes run later, with the user present.

Approve "go with limits" (or stop), and allow the read-only checks and the command tests in "Open questions"
with the user present (the first one, `getWallpaper`, is read-only but still a `-control` command).

## Sources

| Source | Official or undocumented | What it covers | Checked |
|---|---|---|---|
| [Command Line Controls](https://help.wallpaperengine.io/en/functionality/cli.html) | official | every `-control` command and its parameters | 2026-12-22 |
| [Wallpaper Engine on Linux or macOS](https://help.wallpaperengine.io/en/functionality/linuxmacos.html) | official | Windows only, "no immediate plans" for other platforms | 2026-12-22 |
| [Developer's 2019 announcement of command-line control](https://steamcommunity.com/app/431960/discussions/0/1697221160916833027) | official (forum post) | planned state queries, never documented | 2026-12-22 |
| [Raycast Wallpaper Engine extension](https://github.com/raycast/extensions/tree/main/extensions/wallpaperengine) | undocumented formats (MIT, last commit 2026-11-17) | parsing `config.json` and `project.json`, install discovery | 2026-12-22 |
| [linux-wallpaperengine](https://github.com/Almamu/linux-wallpaperengine) | undocumented formats (GPL-3.0, last push 2026-10-30; read, not copied) | `project.json` format | 2026-12-22 |
| Local installation (read-only) | undocumented | files, processes, command table in the executable | 2026-12-22 |

## Findings

| Question | Answer | Source | Checked |
|---|---|---|---|
| Interface exists and is documented | Yes: `-control pause`, `stop`, `play`, `mute`, `unmute` (every wallpaper); `openWallpaper -file <project.json or media> [-monitor N / -location ID] [-preset name] [-playInWindow ...]`; `nextWallpaper [-monitor / -location]`; `closeWallpaper`; `openPlaylist -playlist name`; `openProfile -profile name`; `applyProperties -properties RAW~({json})~END`; `hideIcons` / `showIcons`; `getWallpaper [-monitor / -location]` prints the path | official CLI page | 2026-12-22 |
| Reading state back | Only the current wallpaper's path (`getWallpaper` on stdout, or `config.json` `selectedwallpapers`). No paused, muted, volume or live property query; the 2.8.42 command table has none | forum post; strings in the local executable | 2026-12-22 |
| Local data | `config.json`: current wallpaper per monitor, recent list, playlists and profiles when saved, playback rules. `project.json` per item: title, type, preview, content rating, user properties. Undocumented but parsed by two maintained projects; must fail soft | local files; Raycast; linux-wallpaperengine | 2026-12-22 |
| Authentication and credentials | None. `config.json` holds a mobile pairing GUID (`browser.pairingguid`): never read or logged | local config | 2026-12-22 |
| Elevation | None: `wallpaper64.exe` runs as the user, not elevated; its parent is the "Wallpaper Engine Service" (LocalSystem), which only starts it | local process check | 2026-12-22 |
| Rate limits, push or poll, latency | No push. Poll `config.json`'s modification time (about every 1 to 2 s), re-parse on change, retry when mid-write. Each command starts a short-lived process; delay unmeasured. Coalesce knob work | official CLI page; local files | 2026-12-22 |
| Reach on Windows | Process start with an argument list (no shell, no console window), file reads, Win32 for displays; install found through `HKCU\Software\Valve\Steam\SteamPath` and `libraryfolders.vdf`, with a folder setting as fallback | local; Raycast discovery code | 2026-12-22 |
| Reach on macOS | None: Wallpaper Engine is Windows-only | official help page | 2026-12-22 |
| Stream Dock controls on the user's device | N4 Pro, 3.10.206.1211: keys 144x144, knob segment 176x112, `dialRotate` / `dialUp` verified in earlier plugins; `touchTap` and `ApplicationsToMonitor` upstream only | skill `references/hardware-notes.md` | 2026-12-22 |
| Exclusive access | Not exclusive: Wallpaper Engine's window, tray menu and other tools also send commands. Running the executable while Wallpaper Engine is not running may start a second instance or show its "second instance" dialog (strings in the executable; the docs do not say) | official CLI page; executable strings | 2026-12-22 |
| Write risks | Every command except `getWallpaper` changes the desktop; none deletes anything and all can be undone. `closeWallpaper` blanks a monitor. A bad `applyProperties` value can make a wallpaper look wrong until reloaded. Never write `config.json` | official CLI page | 2026-12-22 |

## Found on this PC (read-only, 2026-12-22)

| Item | Value |
|---|---|
| Install | `C:\Program Files (x86)\Steam\steamapps\common\wallpaper_engine\`, version 2.8.42 (`version.json`) |
| Processes | `wallpaper64.exe -safe -silent -service` as the user, not elevated, started by `wallpaperservice32.exe` |
| Steam libraries | the default one plus a second library on another drive (no Wallpaper Engine content there) |
| Workshop items | 20: 12 scene, 4 web, 3 video, 1 preset; each with `project.json`, a title and a preview. Content rating "Everyone" for 18, unset for 2 |
| Previews | 11 JPEG (square, 512 to 1079 px), 8 animated GIF (square, 250 to 350 px), 1 animated WebP with a different extension |
| Other projects | 18 bundled wallpapers in `projects\defaultprojects\`; `projects\myprojects\` empty |
| User properties | 19 of 20 items declare them (slider, bool, color, text, combo, textinput, file, directory, scenetexture); only `schemecolor` is common |
| Current wallpaper | `config.json`, the user section that holds `general.wallpaperconfig.selectedwallpapers` (not the first top-level section, `WsiAccount`): `Monitor0` and `Monitor1` show the same Workshop scene |
| Playlists, profiles, favourites | none saved |
| Playback rules | pause when a window is fullscreen or maximised, stop on sleep, otherwise run |
| Monitors | Windows reports 3 displays (1920x1080 each); Wallpaper Engine's selection lists only `Monitor0` and `Monitor1`; its `monitormap` holds about 30 old and new Windows display ids |
| Logs | `log.txt` has no pause or play events; unusable for state |
| Command table in the executable | pause, stop, play, mute, unmute, openWallpaper, openPlaylist, openProfile, closeWallpaper, applyProperties, nextWallpaper, hideIcons, showIcons, revealWallpaper (undocumented), getWallpaper; no state query |

## Proposed controls

CLI is `wallpaper64.exe -control`, CFG is reading `config.json`, PJ is reading `project.json` and its preview,
OS is a Windows API.

| # | Control | Story | Interface | Feasibility |
|---|---|---|---|---|
| 1 | Pause / Play (keys or toggle) | US1 | CLI `pause` / `play` | With limits: state unreadable (D1) |
| 2 | Stop | US6 | CLI `stop` | Feasible (no state shown) |
| 3 | Mute / Unmute | US5 | CLI `mute` / `unmute` | With limits: state unreadable (D1) |
| 4 | Favourite wallpaper key | US2 | CLI `openWallpaper -file <project.json> -monitor N`; PJ; CFG | Feasible; when `config.json` is written after a change is to verify |
| 5 | Current wallpaper (key or knob) | US4 | CFG; PJ; `openUrl` to the Workshop page | Feasible; inside a playlist only `getWallpaper` knows the item (stdout capture unverified) |
| 6 | Next wallpaper | US7 | CLI `nextWallpaper [-monitor N]` | With limits: needs a playlist (none saved); behaviour without one unknown |
| 7 | Random wallpaper | US7 | CLI `openWallpaper`; PJ | Feasible (the plugin's own pick) |
| 8 | Wallpaper browser knob | US3 | PJ; CLI `openWallpaper` on press only | Feasible |
| 9 | Wallpaper volume knob | US8 | OS: Windows Core Audio per-app session | With limits, unverified (D4) |
| 10 | Animated key faces | FR-019 | PJ; repeated `setImage` | With limits: load unmeasured (D3) |
| - | Playlist, profile, desktop icons, clear monitor, property preset, property knob, scheme-colour knob, pop-out window | later | CLI `openPlaylist`, `openProfile`, `hideIcons` / `showIcons`, `closeWallpaper`, `applyProperties`, `openWallpaper -playInWindow` | Feasible or with limits; out of scope for 001 |
| - | Per-monitor pause or mute; real paused / muted state; Wallpaper Engine's own volume; Workshop subscribe; `revealWallpaper`; macOS | - | - | Not feasible or not used |

## Technical findings

### Command interface

- **Decision**: use the documented `-control` commands through the executable of the running Wallpaper Engine
  process, started with an argument list, no shell and no console window (`CREATE_NO_WINDOW`).
- **Rationale**: the only official interface; argument lists cannot be injected through titles or paths.
- **Alternatives considered**: undocumented commands such as `revealWallpaper` (rejected by the constitution);
  UI automation (fragile).

### Running check before every command

- **Decision**: before each command, look up a `wallpaper32.exe` / `wallpaper64.exe` process owned by the
  signed-in user and use its executable path; if none runs, send nothing and show "not running".
- **Rationale**: running the executable without a running instance may start Wallpaper Engine or a second
  instance (strings in the executable; undocumented).
- **Alternatives considered**: trusting a cached "running" flag (stale between polls); the upstream
  `ApplicationsToMonitor` manifest field (unverified; may supplement the check, not replace it).

### Reading the current wallpaper and the library

- **Decision**: read `config.json` (only `general.wallpaperconfig.selectedwallpapers` of the user section that
  has it, never `browser.pairingguid`) and each `project.json`, polling the modification time; never write.
- **Rationale**: the only source of the current wallpaper without a `-control` call; the Raycast extension
  reads the first section and would pick the wrong one on this PC.
- **Alternatives considered**: `getWallpaper` on every poll (a `-control` call each time; needs consent and
  stdout capture is unverified); `log.txt` (has no state).

### Monitor targets

- **Decision**: offer Wallpaper Engine's monitors (from `selectedwallpapers`) plus All; label them with Windows
  display names and sizes only where the mapping is verified.
- **Rationale**: Windows reports 3 displays and Wallpaper Engine 2 here; `-monitor N` indexing is unverified.
- **Alternatives considered**: Windows' display list (would offer a monitor Wallpaper Engine does not use);
  `-location` ids (they change as displays reconnect).

### Untrusted Workshop content

- **Decision**: size-limited JSON parsing, plain-text titles, Pillow with its decompression-bomb limit, first
  frame of animated previews, format detected from content rather than the extension, paths constrained to the
  Wallpaper Engine and Steam library folders; previews of items not rated "Everyone" hidden by default.
- **Rationale**: Workshop content is written by third parties (one preview already has a misleading extension).
- **Alternatives considered**: trusting the files (rejected by the constitution).

## Probes on the real service or device

| Date | Command or request (read-only) | Device / account | Result |
|---|---|---|---|
| 2026-12-22 | `Get-Process` / `Win32_Process` for `wallpaper*`, `steam*` | Windows 11, Wallpaper Engine 2.8.42 | `wallpaper64.exe` as the user, not elevated, started by the service; Steam running |
| 2026-12-22 | Read `config.json` (only the keys above), `version.json`, `log.txt` | same | current wallpaper per monitor, playback rules, no playlists or profiles; no state in the log |
| 2026-12-22 | Read `workshop\content\431960\*\project.json`, preview headers, `libraryfolders.vdf` | same | 20 items, previews as listed |
| 2026-12-22 | `System.Windows.Forms.Screen.AllScreens`, `WmiMonitorID` | 3 displays | 3 x 1920x1080 |
| 2026-12-22 | `strings` on `wallpaper64.exe` (static, not run) | 2.8.42 | command table above; no state query |

No `-control` command was sent, not even `getWallpaper`.

## Verified and unverified

- Verified on the real PC (read-only): install path, version, processes and elevation, `config.json` and
  `project.json` contents and formats, preview formats, displays, the MiraBox Stream Dock version.
- Verified with fakes, fixtures and the simulator (2026-12-23, 455 tests, branch coverage 98.9 %): every control,
  the write gate, the running check, the command queue, the watcher, the volume model, the Pillow pictures, the
  Stream Dock runtime, the property inspector protocol, the plugin process against a fake Stream Dock
  (`tests/e2e`, `scripts/exe_smoke.py --source`, the skill's `fake-streamdock.mjs`), `check-plugin.mjs`. A knob step
  through 500 wallpapers takes about 12 ms on the development machine (SC-005).
- Verified in a local Windows build (2026-12-23, Windows clone, uv's CPython 3.12.16, PyInstaller 6.22.3), with the
  simulator only (no real Wallpaper Engine data read): the test suite passes on Windows (457 passed, 2 skipped:
  the opt-in live audio test and a symbolic-link test); `WallpaperControls.exe` passes `scripts/exe_smoke.py`
  with the simulator only (then `--simulator-only`, now the default) and its log holds no user name; `wallpaper-controls.exe --simulator doctor / status / pause`
  work and the comtypes binding loads in the frozen binary; `scripts/licenses.py` lists 9 components;
  `scripts/package.py` builds both archives.
- To be verified in CI after the first push: the same on a clean windows-latest runner, plus the read-only parts of
  the smoke tests.
- Verified only from documentation: every `-control` command and its parameters.
- Not verified (needs the user present): delay per command; no console window flashing; capturing
  `getWallpaper` stdout from Python; how `-monitor` indexes map to the displays; whether `-location Monitor0` is
  accepted; when `config.json` is written after `openWallpaper`; what `nextWallpaper` does without a playlist;
  behaviour when Wallpaper Engine is not running; whether `play` overrides an automatic pause; the Wallpaper
  Engine audio session; animated `setImage` load.

## Risks and safety rules

- Commands only on explicit presses, only after the running check, only from the allow-list (goes into
  `contracts/wallpaper-engine.md`): pause, play, stop, mute, unmute, openWallpaper, nextWallpaper (plus
  getWallpaper if D5 shows it is needed). Never: revealWallpaper, closeWallpaper, applyProperties, playlists,
  profiles and icons in 001 (later features, each with its own spec).
- `config.json` and every Wallpaper Engine file are read-only; never log the pairing GUID, the Steam account
  name or the profile path.
- Undocumented file formats can change: command keys keep working when parsing fails; display controls show
  "unknown".
- Remember the previous wallpaper per monitor in memory, so a later undo key is possible.
- Windows-only plugin: no macOS build or release asset.

## Open questions

To verify with the user present (after D5), in this order:

1. `getWallpaper -monitor 0/1/2` from the Windows Python with stdout captured (read-only but a `-control`
   call): monitor index mapping and stdout capture.
2. Pause, play, mute, unmute while watching: delay, no console window, `config.json` unchanged.
3. Open a wallpaper on one monitor, then restore the previous one: does `selectedwallpapers` update, and when?
4. Does `nextWallpaper` do anything without a playlist?
5. Does `play` override the automatic pause while a window is maximised? Which behaviour does the user want?
6. List the audio sessions (read-only): does `wallpaper64.exe` have one, and does Wallpaper Engine's mute
   change it? (D4)
7. With Wallpaper Engine quit by the user: confirm the plugin sends nothing (fake-tested first).

## Plan decisions

Added in step 5 (2026-12-23), each as Decision / Rationale / Alternatives considered.

### Names

- **Decision**: plugin id `com.unotakashi.wallpaperengine`, executable `WallpaperControls.exe`, package
  `wallpaper_controls`, command line `wallpaper-controls`, manifest name "Wallpaper Engine Controls".
- **Rationale**: the sibling plugins' `com.unotakashi.` prefix; an executable name that cannot be mistaken for
  Wallpaper Engine's own `wallpaper32.exe` / `wallpaper64.exe` in a process list.
- **Alternatives considered**: `WallpaperEngine.exe` (confusable with Wallpaper Engine itself).

### Finding Wallpaper Engine's process

- **Decision**: psutil: a process named `wallpaper32.exe` or `wallpaper64.exe` whose user is the signed-in user
  and whose executable path can be read; the command runs that executable.
- **Rationale**: the same check before each command and in the watcher; psutil is the System Monitor plugin's
  dependency already and testable with fake process objects.
- **Alternatives considered**: `tasklist` output (a process start per check, localised text);
  ctypes Toolhelp (more code for the same result).

### Running commands

- **Decision**: `subprocess.run([exe, "-control", ...], shell=False, creationflags=CREATE_NO_WINDOW,
  capture_output=True, timeout=10)` on one worker thread; at most one command runs and one waits, a newer press
  replacing the waiting one.
- **Rationale**: constitution III (no shell, no window) and spec "presses never queue up".
- **Alternatives considered**: a thread per press (commands could overtake each other).

### Polling

- **Decision**: one watcher, every 1.5 s while any control is visible: the process list and `config.json`'s
  modification time (re-read when it changed, retried on a parse error); the library rescanned every 60 s.
- **Rationale**: SC-002 (2 s) and SC-004 (5 s) without reading files every tick.
- **Alternatives considered**: watching the folder for changes (more platform code); upstream
  `ApplicationsToMonitor` (unverified; may come later).

### Config parsing

- **Decision**: `json.load` with an `object_pairs_hook` that drops every key named `browser`, so
  `browser.pairingguid` never reaches a Python object the plugin keeps; the section is the first top-level
  object with `general.wallpaperconfig.selectedwallpapers`.
- **Rationale**: constitution II; research found `WsiAccount` before the account section.
- **Alternatives considered**: a streaming parser (no standard one).

### Per-app volume

- **Decision**: comtypes with static interface definitions (`IAudioSessionManager2`, `IAudioSessionEnumerator`,
  `IAudioSessionControl2`, `ISimpleAudioVolume`) on one COM worker thread, as the Corsair plugin does for the
  endpoint volume; sessions matched by the process's executable inside Wallpaper Engine's folder.
- **Rationale**: no generated type libraries in the frozen binary; tested with fake COM objects.
- **Alternatives considered**: pycaw (another dependency for four interfaces).

### Pictures and fonts

- **Decision**: Pillow, drawn at 4x and scaled down; previews decoded once per file and modification time
  (first frame, refused above 16 megapixels on the header before decoding, Pillow's decompression-bomb error kept;
  no process-wide warnings filter, since previews decode on several threads); text in a
  Windows font with Japanese glyphs when one exists (Yu Gothic UI, Meiryo, Segoe UI), else Pillow's built-in
  font, which tests and screenshots always use.
- **Rationale**: Workshop titles are often Japanese; reproducible images in CI.
- **Alternatives considered**: the built-in font only (Japanese titles would show as boxes).

### Icons

- **Decision**: `scripts/export_icons.py` renders `design/final/*.svg` into the plugin folder with headless
  Chrome (the System Monitor plugin's script), since the optional resvg renderer is not installed.
- **Rationale**: same pictures as the sheets the user chose from.
- **Alternatives considered**: installing `@resvg/resvg-js` (an outside install the user was not asked about).

### Simulator and command line

- **Decision**: a simulated Wallpaper Engine (`WALLPAPER_CONTROLS_SIMULATOR=1`, `--simulator`) for the smoke
  tests and the command line; the command line's read-only commands (`status`, `list`, `sound`) prepare the live
  session.
- **Rationale**: the frozen binary can be tested in CI without Wallpaper Engine; the user's first checks are
  read-only.
- **Alternatives considered**: no command line (the live checks would need ad-hoc scripts).

### Dependency versions (checked 2026-12-23)

- **Decision**: the latest release of everything, within the 1-day cooldown that stays in place:
  - Python **3.12.16** (the newest 3.12 patch uv offers). Newer minors exist (3.13.18, 3.14.11, 3.15.3) but the
    constitution's stack and the sibling plugins are on 3.12, and the licence listings of CI's interpreter
    (`tests/data/python-files-*-3.12.16.txt`) are recorded for it; moving to a newer minor is a maintenance item once
    Pillow, psutil, comtypes and PyInstaller are confirmed on it in CI.
  - uv **0.14.0** (latest release); lower bounds raised to the resolved versions: Pillow 13.0.0, psutil 7.2.2,
    comtypes 1.5.0, websocket-client 1.9.2; PyInstaller 6.22.3, pytest 9.2.0, pytest-cov 7.1.0, ruff 0.17.8,
    websockets 17.4 (`uv.lock`).
  - GitHub Actions pinned to the commit of their latest release (`gh api repos/<o>/<a>/releases/latest`, the tag
    resolved to a commit): actions/checkout v7.0.1, astral-sh/setup-uv v10.4.2, actions/upload-artifact v7.0.2,
    actions/download-artifact v8.0.2, actions/attest-build-provenance v4.2.2,
    py-cov-action/python-coverage-comment-action v4.7.
  - Dev Container: `mcr.microsoft.com/devcontainers/base:ubuntu26.04` (the newest Ubuntu tag) and the newest feature
    versions on ghcr.io (common-utils 2.7.2, git 1.3.8, github-cli 1.1.3, node 2.1.2, claude-code 1.0.5, uv 1.1.4,
    rtk 1.0.0).
  - GitHub Spec Kit: specify-cli 1.5.1 (the version the building-streamdock-integrations skill is based on).
- **Rationale**: the user asked for the latest dependencies; the cooldown guards against hijacked releases.
- **Alternatives considered**: copying the sibling plugins' pins (older Python packages).
- **Update 2027-01-02 (maintenance)**: Python moved to **3.14.11**. Pillow 13.0.0, comtypes 1.5.1, PyInstaller 6.22.3
  and psutil 7.2.2 (stable-ABI wheel) work on it in CI's Windows build. uv's Windows Python 3.14 links two more
  libraries, zlib-ng (in place of zlib) and Zstandard; `scripts/licenses.py` lists both. 3.15 waits for a later
  maintenance.

### Builds

- **Decision**: CI builds the plugin and the command line on Windows only; the tests run on Linux (and on
  Windows in the build job).
- **Rationale**: Wallpaper Engine is Windows-only.
- **Alternatives considered**: macOS and Linux builds (nothing to control there).
