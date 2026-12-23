# Data model: Wallpaper Engine controls

Names here are the names in the code (`src/wallpaper_controls/`), the property inspector
(`com.unotakashi.wallpaperengine.sdPlugin/propertyInspector/`) and the design state files (`design/*.json`).

## Action instance

One placed key or knob, identified by Stream Dock's `context`.

| Field | Type | Source | Notes |
|---|---|---|---|
| context | string | `willAppear` | unique per placed control |
| action | string | `willAppear` | `com.unotakashi.wallpaperengine.<suffix>`; never renamed after a release |
| controller | `Keypad` / `Knob` | `willAppear` `payload.controller` | selects the picture: key 144x144, knob segment 176x112 |
| settings | object | `willAppear`, `didReceiveSettings`, `keyUp` | see Settings |
| visible | bool | `willAppear` / `willDisappear` | the watcher and the volume reader run only while a control is visible |

| Suffix | Controllers | User story |
|---|---|---|
| `pause`, `play` | Keypad | US1 |
| `mute`, `unmute` | Keypad | US5 |
| `favourite` | Keypad | US2 |
| `current` | Keypad, Knob | US4 |
| `browse` | Knob | US3 |
| `volume` | Knob | US8 |

## Settings (per action)

| Key | Actions | Type | Default | Property inspector | Validation (`adapters/streamdock/settings.py`) |
|---|---|---|---|---|---|
| `theme` | all | `mono` / `gradient` / `grey` | `mono` | select | anything else is `mono` |
| `wallpaper` | favourite | string: a wallpaper key `<source>/<folder name>` | "" (not set up) | select filled from the plugin's list | a key not in the library shows "missing" |
| `monitor` | favourite, browse, current | "" (All) or "0" to "15" | favourite and browse: ""; current: "0" | select: All, Monitor 1, 2 ... (Wallpaper Engine's monitors) | not a number in range: the default; current has no All |
| `previews` | favourite, browse, current | `everyone` / `all` | `everyone` | select | anything else is `everyone` |
| `folder` | all | string: Wallpaper Engine's folder | "" (found automatically) | text field (advanced) | used only when it holds `wallpaper32.exe` or `wallpaper64.exe`; shared by every control: a non-empty value applies when the control appears, and a control changes it only when its own `folder` changes (another control's theme change keeps it) |
| `selected` | browse | string: the selected wallpaper key | "" (the first) | none (the knob saves it) | a key not in the library: the first wallpaper |

No credentials and no secrets exist.

## Wallpaper Engine state (application `EngineView`)

| Field | Type | Read by | Freshness |
|---|---|---|---|
| installed | `Installation` or None | `adapters/wallpaper_engine/install.py` (Steam registry key, `libraryfolders.vdf`, or the `folder` setting) | at start, when the `folder` setting changes, and when not found yet (every poll) |
| running | bool | `adapters/wallpaper_engine/processes.py` (`wallpaper32.exe` / `wallpaper64.exe` of the signed-in user) | every 1.5 s while visible; again before every command |
| current | `CurrentWallpapers` or None | `config.json` → `domain/current.py` (`parse_config`) | when `config.json`'s modification time changes (polled every 1.5 s); a read that fails (Wallpaper Engine writing) keeps the last selection for two more polls, then None |
| library | tuple of `Wallpaper` | Workshop, `projects/defaultprojects`, `projects/myprojects` → `domain/wallpapers.py` (`parse_project`) | at start, then every 60 s |
| monitors | tuple of int | the monitor numbers in `current` | with `current` |

`Wallpaper`: `key` (`workshop/<id>`, `bundled/<folder>`, `own/<folder>`), `title` (plain text, at most 120
characters, "Untitled" when empty), `kind` (scene, video, web, application, preset or unknown), `source`,
`folder`, `project_file`, `preview_file` ("" when none), `rating` ("" when unset), `workshop_id` ("" when not a
Workshop item). `everyone` is true only when `rating` is `Everyone`.

`CurrentWallpapers`: per monitor number the folder of the wallpaper shown (lower case, forward slashes), or
`None` for that monitor when it cannot be known (a playlist, an entry of an unknown shape).

## Windows sound state (application `SoundView`)

| Field | Type | Unit | Read by | Freshness |
|---|---|---|---|---|
| level | int or None | % (0 to 100) | `adapters/audio/windows.py`: the first Wallpaper Engine session's `GetMasterVolume` | every 0.5 s while a volume knob is visible |
| muted | bool | | `GetMute` | same |
| status | `ok` / `no-sound` / `not-running` / `unavailable` | | no session found / Wallpaper Engine not running / Core Audio failed | same |
| pending | int or None | % | the last requested level not yet confirmed | until the read agrees or 2 s pass |

A Wallpaper Engine session is any audio session of a process whose executable lies inside Wallpaper Engine's
folder; a change is applied to all of them.

## View models (what a picture shows)

| Control | Fields (`adapters/render/pictures.py`) | Text drawn | Notes |
|---|---|---|---|
| Pause / Play / Mute / Unmute key | `CommandPicture(icon, theme, sent, not_running)` | "NOT RUNNING" | the exported icon (`key-<action>.png` for `gradient`, `key-<action>-mono.png` for `mono` and `grey`) |
| Favourite key, Current key | `WallpaperKeyPicture(preview, monitor_badge, current, pending, caption, theme, dim)` | badge "1", "2", "ALL"; caption | key face A |
| Browser knob, Current knob | `WallpaperKnobPicture(preview, title, caption, monitor_badge, position, current, pending, theme, dim)` | title, caption, badge, "12/38" | control bar B |
| Volume knob | `VolumePicture(value, level, caption, pending, theme, faded)` | "SOUND", "45", "%", caption | the proposal in design.md |

Text is drawn with a Windows font that has Japanese glyphs when one is installed (Yu Gothic UI, Meiryo, then
Segoe UI), else Pillow's built-in font (screenshots and tests always use the built-in font, so they are
reproducible). Previews: the first frame, cropped to fill, greyscale in the `grey` theme, a placeholder glyph when
missing, hidden, or unreadable.

## States and transitions

Command keys (US1, US5):

| State | Entered when | Left when | Picture |
|---|---|---|---|
| normal | appeared | - | the icon |
| sent | the command ran | 1.5 s later | the icon with a small check |
| not-running | Wallpaper Engine is not running (watcher or a release) | it runs again | the icon dimmed, "NOT RUNNING" |
| failed | the command failed | at once (`showAlert`) | back to normal |

Favourite key and current wallpaper (US2, US4), the state names of `design/key-states*.json` and
`design/states*.json`:

| State | Entered when | Picture |
|---|---|---|
| normal | the wallpaper is known and has a preview | preview, badge |
| current | (favourite, browse) the wallpaper is the current one on its target, and Wallpaper Engine runs | check mark |
| pending | released, until `config.json` shows it or 5 s pass | dashed ring |
| not-running | Wallpaper Engine is not running | preview dimmed, "NOT RUNNING" |
| no-preview | no readable preview | placeholder, "NO PREVIEW" |
| hidden | not rated "Everyone" and `previews` is `everyone` | eye placeholder, "HIDDEN" |
| missing | (favourite) the chosen wallpaper is not installed | cross placeholder, "MISSING" |
| setup | no wallpaper chosen, or Wallpaper Engine's folder not found | placeholder, "SET UP" |
| no-monitor | (favourite, browse) the chosen monitor is no longer in config.json; a release sends nothing | "NO MONITOR" |
| unknown | (current) the files cannot tell | "?" placeholder, "UNKNOWN" |

Browser knob (US3): `browse`, `browse-current`, `browse-pending`, `browse-long-title`, `browse-no-preview`,
`browse-hidden`, `not-running`, `setup`, plus "NO WALLPAPERS" when the library is empty. A turn moves the
selection by `ticks`, stops at the first and the last wallpaper, sends nothing and saves `selected`.

Volume knob (US8), the states of `design/volume-states.json`:

| State | Entered when | Picture |
|---|---|---|
| normal | a session was read | level and bar |
| pending | a turn asked for a level not yet confirmed | dashed ring |
| muted | the session is muted | value dimmed, "MUTED" |
| no-sound | Wallpaper Engine runs but has no audio session | `--`, "NO SOUND" |
| not-running | Wallpaper Engine is not running | `--`, "NOT RUNNING" |

Knob turns change the level by 5 per tick and stop at 0 and 100; while a change is in flight only the last
requested level is kept. A press toggles the sessions' mute.
