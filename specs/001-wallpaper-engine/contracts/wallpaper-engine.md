# Contract: Wallpaper Engine Controls -> Wallpaper Engine

Everything the plugin and the command line send to Wallpaper Engine or read from its files, how, and what was
verified. Every command in the code is listed here; add new ones in the same change. Sources and reasoning:
`../research.md`.

## Sources

| Source | What it covers | License / terms | Checked |
|---|---|---|---|
| [Command Line Controls](https://help.wallpaperengine.io/en/functionality/cli.html) | the `-control` commands and their parameters | Wallpaper Engine's help pages | 2026-12-22 |
| [Raycast Wallpaper Engine extension](https://github.com/raycast/extensions/tree/main/extensions/wallpaperengine) | `config.json` and `project.json` fields, Steam library discovery (read, not copied) | MIT | 2026-12-22 |
| [linux-wallpaperengine](https://github.com/Almamu/linux-wallpaperengine) | `project.json` fields (read, not copied) | GPL-3.0 | 2026-12-22 |
| Local installation, read-only (research.md) | folders, file shapes, processes | - | 2026-12-22 |

## Connection

No network and no credentials. Commands start the executable of the running Wallpaper Engine process
(`wallpaper32.exe` or `wallpaper64.exe`, owned by the signed-in user, found with psutil) with an argument list:
`[<exe>, "-control", <command>, ...]`, `shell=False`, `CREATE_NO_WINDOW`, stdout captured, a 10 s timeout. When
no such process runs, nothing is started. Right before spawning, the found process is checked again (still
running, same pid and same start time, so a reused pid does not count).

Remaining gap: between that last check and the start of the command line (microseconds), Wallpaper Engine could
quit; `wallpaper64.exe -control ...` would then run without a Wallpaper Engine to talk to, and might start it or
show its "second instance" dialog (unverified). It cannot be closed from outside Wallpaper Engine; the window is
as short as the process start allows.

## Commands used (the allow-list in `src/wallpaper_controls/domain/commands.py`)

| Name | Arguments after the executable | Used by | Verified |
|---|---|---|---|
| pause | `-control pause` | Pause key | upstream (official documentation) |
| play | `-control play` | Play key | upstream |
| mute | `-control mute` | Mute key | upstream |
| unmute | `-control unmute` | Unmute key | upstream |
| openWallpaper | `-control openWallpaper -file <project.json> [-monitor <N>]` (no `-monitor`: every monitor) | Favourite key, browser knob | upstream; that omitting `-monitor` means every monitor is unverified |
| getWallpaper | `-control getWallpaper [-monitor <N>]` (read-only; prints a path) | the command line's `get-wallpaper`, only when the user runs it | upstream; stdout capture unverified |

The gate refuses any other command, a monitor outside 0 to 15, and a file that is not an absolute Windows path to
a `project.json`, or that contains a control character or starts with `-`. Never sent: `stop`, `nextWallpaper`
(until User Stories 6 and 7), `closeWallpaper`, `applyProperties`, `openPlaylist`, `openProfile`, `hideIcons`,
`showIcons`, `revealWallpaper` and any other command.

## Files read (read-only)

| File | Fields used | Limits | Verified |
|---|---|---|---|
| `HKCU\Software\Valve\Steam\SteamPath` (registry), `<Steam>\steamapps\libraryfolders.vdf` | the Steam folder; library `path`s whose `apps` list `431960` | vdf: 1 MiB | read on the user's PC (research); parsing tested with fixtures |
| `<library>\steamapps\common\wallpaper_engine\config.json` | of the first top-level object that has `general.wallpaperconfig.selectedwallpapers`: `Monitor<N>.file` (a path inside the wallpaper's folder) and a truthy `Monitor<N>.playlist`, if any, which makes that monitor unknown | 32 MiB; parsed with a hook that drops every `browser` object (and so `pairingguid`) | the section choice and `selectedwallpapers` were seen on the user's PC; the entry's exact shape (`file`, `playlist`) is unverified: checked in the live session |
| `<library>\steamapps\workshop\content\431960\<id>\project.json`, `<install>\projects\defaultprojects\<name>\project.json`, `<install>\projects\myprojects\<name>\project.json` | `title`, `type`, `preview`, `contentrating`, `file` | 1 MiB | fields seen on the user's PC (research) |
| the preview named by `preview` | the image (JPEG, PNG, GIF, WebP; format from the content) | 20 MiB, the bare file name inside the item folder | formats seen on the user's PC |

Never written: any of them. Never read: `browser.pairingguid`, `log.txt`, anything outside these paths. The command line's `status`, `list`, `sound`
and `doctor` read the same files and the process list; `doctor` also loads the Windows audio binding without
listing sessions.

## Errors and limits

| Condition | What the plugin does |
|---|---|
| no Wallpaper Engine process | sends nothing; "not running"; `showAlert` on a release |
| the command exits non-zero or times out | `showAlert`; the picture goes back; logged without paths under the user profile |
| Wallpaper Engine's folder not found | "set up" on every control; the `folder` setting or auto-discovery on the next poll |
| `config.json` missing, too large, unreadable or of another shape | current wallpaper "unknown"; command keys keep working |
| a `project.json` unreadable or too large | that wallpaper is skipped |
| a preview missing, too large, undecodable or a decompression bomb | placeholder |

Polling: the process list and `config.json`'s modification time every 1.5 s while a control is visible; the
library every 60 s. Command delay: unmeasured.

## Safety rules

- Commands only on a key release or a knob release, only after the running check, only from the allow-list
  (constitution principle I).
- Every file is opened read-only; the `browser` object of `config.json` never reaches the plugin's data.
- The real Wallpaper Engine receives commands only with the user present and agreeing.

## Untested

- Every command on the real Wallpaper Engine; the delay; no console window; `-monitor` indexing against the
  three displays; omitting `-monitor`; when `config.json` is written after `openWallpaper`; `getWallpaper`'s
  output; behaviour inside a playlist.
