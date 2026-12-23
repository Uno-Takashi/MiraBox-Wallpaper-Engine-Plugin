# Feature Specification: Wallpaper Engine controls for MiraBox Stream Dock

**Feature Branch**: `001-wallpaper-engine` (git branch `feat/initial`)

**Created**: 2026-12-22

**Status**: Clarified (2026-12-23); feasibility approved as go with limits

**Input**: User description: "MiraBox Wallpaper Engine Plugin: a MiraBox Stream Dock plugin that controls
Wallpaper Engine (Steam, 2.8.42) and shows its wallpapers on keys and knobs. Device: N4 Pro (keys and knobs
with a control bar), MiraBox Stream Dock 3.10.206.1211, Windows 11, three displays. Actions: Pause and Play
keys (pause or resume every wallpaper); Stop key; Mute key; Favourite wallpaper key (face: the wallpaper's
preview with a small badge; press opens it on the chosen monitor); Current wallpaper (key or knob: shows the
preview and title on a monitor); Wallpaper browser knob (turn scrolls the installed wallpapers, the segment
shows the preview, title and target monitor; press opens the selected one); Next wallpaper and Random
wallpaper keys; Wallpaper volume knob (the Windows per-app volume of Wallpaper Engine). Never: start
Wallpaper Engine or a second instance, write its configuration, read the mobile pairing secret, send
undocumented commands, subscribe to or remove Workshop items. Tests must never touch the real Wallpaper
Engine."

## Clarifications

### Session 2026-12-23

- Q: Pause/Play and Mute/Unmute: two stateless keys each, a toggle that shows the last command sent, or both?
  → A: Separate stateless keys: Pause, Play, Mute and Unmute, each always showing its own icon; no toggle.
- Q: Which user stories does the first release contain? → A: User Stories 1, 2, 3, 4, 5 and 8 (pause and play,
  favourite key, browser knob, current wallpaper, mute and unmute, wallpaper volume knob); Stop, Next and
  Random (User Stories 6 and 7) come in a later feature.
- Q: How are animated previews (GIF, WebP) shown? → A: The first frame only.
- Q: Build the wallpaper volume knob through the Windows per-app volume? → A: Yes; the read-only listing of the
  Windows audio sessions is done later with the user present.
- Q: Icon colours and themes? → A: Icons in the sky / violet gradient (framed family); controls in `mono` by
  default, with the `gradient` theme (sky / violet, warnings in amber) and the `grey` theme (greyscale
  previews) as settings.

## User Scenarios & Testing *(mandatory)*

The first release contains User Stories 1 to 5 and 8 (FR-030); User Stories 6 and 7 stay here for a later
feature and are not built now.
"Sent" always means sent to the running Wallpaper Engine; "Wallpaper Engine not running" means no Wallpaper
Engine process runs for the signed-in user.

### User Story 1 - Pause and resume every wallpaper (Priority: P1)

The user presses a key to pause all wallpapers (for a game, a video call or to save power) and a key to
resume them. Wallpaper Engine cannot report whether it is paused, and it pauses itself while a window is
maximised or fullscreen, so the keys never claim to know the current state: Pause and Play are two separate
keys, each always showing its own icon (FR-010).

**Why this priority**: the most frequent manual action today (tray menu), and it needs no wallpaper data.

**Independent Test**: start the plugin between a fake Stream Dock and a fake Wallpaper Engine (a fake process
list and a recording command runner); place the key(s), release them, and check the commands recorded and
the pictures sent.

**Acceptance Scenarios**:

1. **Given** Wallpaper Engine is running, **When** the Pause key is released, **Then** exactly one "pause
   everything" command is sent and the key shows that it was sent within 0.2 s.
2. **Given** Wallpaper Engine is running, **When** the Play key is released, **Then** exactly one "resume
   everything" command is sent.
3. **Given** Wallpaper Engine is not running, **When** either key is released, **Then** nothing is sent,
   Wallpaper Engine is not started, and the key shows "not running".
4. **Given** the key is pressed and held, **When** it has not been released yet, **Then** nothing is sent.
5. **Given** a command is still running, **When** the key is released again, **Then** at most one further
   command waits; a newer press replaces a waiting one.

---

### User Story 2 - Favourite wallpaper key (Priority: P1)

The user puts a favourite wallpaper on a key. The key face is the wallpaper's preview with a small badge (the
target monitor, and a mark when this wallpaper is the one showing there). Pressing the key opens the
wallpaper on the chosen monitor or on all monitors. The wallpaper and the monitor are chosen in the key's
settings from the installed wallpapers (Workshop, bundled and the user's own) with their titles and previews.

**Why this priority**: the most visible use of a key with a picture; works without playlists.

**Independent Test**: fake Wallpaper Engine folders with fixture wallpapers (placeholder previews); configure
the key through the fake Stream Dock, check the face, release the key, check the recorded "open wallpaper"
command and its monitor.

**Acceptance Scenarios**:

1. **Given** a key set to wallpaper W on monitor 1 and Wallpaper Engine running, **When** the key is released,
   **Then** exactly one command opens W on monitor 1, and the key shows a pending mark at once.
2. **Given** W is shown on monitor 1 according to Wallpaper Engine's files, **When** the key appears or the
   files change, **Then** the face carries the "current" mark; otherwise it does not.
3. **Given** W has no readable preview, **When** the key is drawn, **Then** the face shows a placeholder
   picture and W's title instead of failing.
4. **Given** W was removed or unsubscribed, **When** the key is drawn or released, **Then** the face shows
   "missing" and nothing is sent.
5. **Given** no wallpaper is chosen yet, **When** the key is drawn, **Then** it shows "set up" and a release
   sends nothing.
6. **Given** Wallpaper Engine is not running, **When** the key is released, **Then** nothing is sent and the
   face is dimmed with a "not running" badge.

---

### User Story 3 - Wallpaper browser knob (Priority: P2)

The user turns a knob to scroll through the installed wallpapers; the control-bar segment shows the selected
wallpaper's preview, its title, the target monitor and its position in the list. Pressing the knob opens the
selected wallpaper on the target monitor. Turning never sends anything (loading a wallpaper costs GPU time);
touching the segment switches the target monitor (upstream behaviour, unverified on the device).

**Why this priority**: browses every wallpaper without one key per wallpaper; needs the N4 Pro's knobs.

**Independent Test**: fixture folders with a known list; send dial-rotate events through the fake Stream Dock
and check the segment pictures and that no command is recorded; send a dial release and check one "open
wallpaper" command.

**Acceptance Scenarios**:

1. **Given** the list holds 38 wallpapers and number 12 is selected, **When** the knob turns one step right,
   **Then** number 13 is shown within 0.2 s and nothing is sent.
2. **Given** the last wallpaper is selected, **When** the knob turns right, **Then** the selection stays (the
   knob stops at its ends) and nothing is sent.
3. **Given** a wallpaper is selected and Wallpaper Engine runs, **When** the knob is released after a press,
   **Then** exactly one command opens it on the target monitor and the segment shows a pending mark until
   Wallpaper Engine's files confirm it or a timeout passes.
4. **Given** the selected wallpaper is already the current one on the target monitor, **When** it is shown,
   **Then** the segment marks it as current.
5. **Given** fast turns of many steps, **When** they arrive, **Then** only the final selection is drawn and no
   command is sent.
6. **Given** no wallpapers are found, **When** the segment is drawn, **Then** it shows "no wallpapers" and a
   press sends nothing.
7. **Given** Wallpaper Engine is not running, **When** the knob is pressed, **Then** nothing is sent and the
   segment shows "not running" (browsing still works).

---

### User Story 4 - Current wallpaper display (Priority: P2)

A key or a knob segment shows the preview and title of the wallpaper currently on a chosen monitor. On a knob,
turning switches which monitor is shown (display only). Pressing opens the wallpaper's Workshop page in the
browser (Workshop items only); it sends nothing to Wallpaper Engine.

**Why this priority**: shows what runs on each monitor at a glance; read-only, so no risk.

**Independent Test**: fixture configuration files naming a current wallpaper per monitor; change the fixture
and check the picture is resent; press and check that only an "open URL" request reaches the fake Stream Dock.

**Acceptance Scenarios**:

1. **Given** monitor 2 shows wallpaper W, **When** the control appears, **Then** it shows W's preview, title
   and "2".
2. **Given** the wallpaper on monitor 2 changes (from the plugin or from Wallpaper Engine itself), **When** the
   change is written to Wallpaper Engine's files, **Then** the control shows the new wallpaper within 5 s.
3. **Given** the current wallpaper cannot be known (a playlist runs, or the files cannot be read), **When** the
   control is drawn, **Then** it shows "unknown" and keeps working.
4. **Given** a knob shows monitor 1, **When** it turns one step, **Then** it shows monitor 2 and nothing is
   sent.
5. **Given** a Workshop wallpaper is shown, **When** the control is pressed, **Then** its Workshop page opens
   in the browser and nothing is sent to Wallpaper Engine.

---

### User Story 5 - Mute and unmute wallpaper sound (Priority: P2)

The user mutes or unmutes the sound of every wallpaper. As with pause, Wallpaper Engine cannot report whether
it is muted, so Mute and Unmute are two separate keys, each always showing its own icon (FR-010).

**Why this priority**: common with audio-reactive or video wallpapers; one command each way.

**Independent Test**: as User Story 1, with the mute and unmute commands.

**Acceptance Scenarios**:

1. **Given** Wallpaper Engine is running, **When** the Mute key is released, **Then** exactly one "mute
   everything" command is sent; when the Unmute key is released, exactly one "unmute everything" command
   is sent.
2. **Given** Wallpaper Engine is not running, **When** the key is released, **Then** nothing is sent and the
   key shows "not running".

---

### User Story 6 - Stop every wallpaper (Priority: P3, later feature)

The user stops all wallpapers to free the graphics card and memory; Play (User Story 1) resumes them.

**Why this priority**: useful before games, but Pause covers most of the need.

**Independent Test**: as User Story 1, with the stop command.

**Acceptance Scenarios**:

1. **Given** Wallpaper Engine is running, **When** the Stop key is released, **Then** exactly one "stop
   everything" command is sent.
2. **Given** Wallpaper Engine is not running, **When** the key is released, **Then** nothing is sent.

---

### User Story 7 - Next and random wallpaper (Priority: P3, later feature)

A Next key moves the playlist on the chosen monitor (or all monitors) to its next wallpaper. A Random key opens
a random installed wallpaper on the chosen monitor, picked by the plugin from the wallpapers that pass the
content filter, never the one already shown there.

**Why this priority**: Next needs a saved playlist (none is saved today); Random works without one.

**Independent Test**: fixture folders and a seeded random source; release the keys and check the recorded
commands.

**Acceptance Scenarios**:

1. **Given** Wallpaper Engine is running, **When** the Next key is released, **Then** exactly one "next
   wallpaper" command for the chosen monitor is sent.
2. **Given** 20 wallpapers pass the filter and W is current on monitor 1, **When** the Random key is released,
   **Then** exactly one command opens a wallpaper other than W on monitor 1.
3. **Given** no wallpaper passes the filter, **When** the Random key is released, **Then** nothing is sent and
   the key shows "no wallpapers".

---

### User Story 8 - Wallpaper volume knob (Priority: P2)

A knob changes the volume of Wallpaper Engine's own sound in Windows (its per-app volume), not the system
volume. The segment shows the volume; pressing mutes or unmutes Wallpaper Engine's sound in Windows. Unlike
the Mute key, this state can be read back.

**Why this priority**: the user wants it in the first release; whether Wallpaper Engine has its own audio
session is checked read-only with the user present (unverified until then).

**Independent Test**: a fake audio-session port with a recorded volume; turn and press through the fake Stream
Dock and check the requested volumes.

**Acceptance Scenarios**:

1. **Given** Wallpaper Engine's volume is 40, **When** the knob turns one step right, **Then** the segment
   shows 45 at once and the volume becomes 45.
2. **Given** the volume is 100, **When** the knob turns right, **Then** nothing changes (it stops at the ends).
3. **Given** fast turns, **When** a change is still being applied, **Then** only the last requested value is
   applied next.
4. **Given** Wallpaper Engine has no sound session (silent wallpapers, or not running), **When** the segment
   is drawn, **Then** it shows "no sound" and turns change nothing.

---

### Edge Cases

- Wallpaper Engine is not running, quits while the plugin runs, or starts later: every control shows "not
  running" within 2 s and recovers on its own when it starts; the plugin never starts it.
- Wallpaper Engine is not installed in the default Steam folder, or not found at all: a folder setting, and
  "set up" on the controls until it is found.
- Wallpaper Engine's files are being written, unreadable or in an unknown format: display controls show
  "unknown", command keys keep working.
- Wallpaper Engine pauses or stops itself (a maximised or fullscreen window, sleep): no control claims a
  paused, playing or muted state it cannot read.
- A wallpaper's preview is missing, corrupt, very large, animated, or has the wrong file extension: a
  placeholder (or the first frame) is shown; nothing crashes.
- Titles that are long, empty, in Japanese or other scripts, or contain control characters: shortened with
  "..." or shown as "Untitled"; drawn as plain text.
- A wallpaper is not rated "Everyone": its preview is hidden behind a placeholder unless the user allows it.
- Windows reports three displays and Wallpaper Engine lists two monitors: targets are Wallpaper Engine's
  monitors plus "All"; a chosen monitor that disappears shows "monitor missing" and sends nothing.
- Several controls show the same data: one reader serves them all.
- Presses while a command runs: at most one command runs and at most one waits.
- MiraBox Stream Dock restarts: every control keeps its settings and redraws.

## Requirements *(mandatory)*

### Functional Requirements

Safety (from the constitution):

- **FR-001**: The plugin MUST send a command to Wallpaper Engine only when the user releases a key or a knob;
  knob turns, timers, start-up, controls appearing, settings changes and file changes MUST NOT send one.
- **FR-002**: Before each command the plugin MUST confirm that Wallpaper Engine runs for the signed-in user
  and send the command to that running program; otherwise it MUST send nothing and show "not running".
- **FR-003**: The plugin MUST NOT start, quit, restart or reconfigure Wallpaper Engine or its service.
- **FR-004**: The plugin MUST send only these requests: pause everything, resume everything, mute everything,
  unmute everything, open a wallpaper on one monitor or on all monitors. Stop everything and next wallpaper
  join the list only with User Stories 6 and 7. The command line MAY also ask, when the user runs it, which
  wallpaper a monitor shows (a read-only request). Undocumented commands and anything that changes Workshop
  subscriptions MUST NOT be sent.
- **FR-005**: The plugin MUST NOT write, move or delete any file of Wallpaper Engine or Steam.
- **FR-006**: The plugin MUST NOT read, log or show the mobile pairing secret in Wallpaper Engine's
  configuration, and MUST keep the Steam account name and the user's profile path out of logs and pictures.
- **FR-007**: The plugin MUST treat Workshop titles, descriptions, item files and previews as untrusted: plain
  text only, size limits, unreadable items skipped, files accepted only inside the Wallpaper Engine and Steam
  library folders.
- **FR-008**: Commands MUST be passed to Wallpaper Engine as separate arguments, never through a command
  interpreter, so no title or path can inject a command; no console window may appear.

Keys and knobs:

- **FR-010**: Pause, Play, Mute and Unmute MUST be four separate stateless keys. Each always shows its own
  icon (with a brief "sent" mark after a release, and "not running" when Wallpaper Engine is not running) and
  never claims that Wallpaper Engine is paused, playing, muted or unmuted.
- **FR-011**: The Favourite wallpaper key MUST let the user choose one installed wallpaper (Workshop, bundled
  or own) and a target (one Wallpaper Engine monitor, or All) and MUST show the wallpaper's preview with a
  badge for the target and a "current" mark.
- **FR-012**: The Wallpaper browser knob MUST list the installed wallpapers in a stable order, show the
  selection's preview, title, target and position, stop at the ends, and open the selection only on a press.
- **FR-013**: The Current wallpaper control MUST show the preview and title of the wallpaper on its monitor,
  update within 5 s of a change, show "unknown" when it cannot know, and on press open the Workshop page (for
  Workshop items) without sending anything to Wallpaper Engine.
- **FR-014**: (Later feature) The Stop, Next and Random keys MUST behave as in User Stories 6 and 7; Random
  MUST pick only wallpapers that pass the content filter and differ from the current one.
- **FR-015**: The Wallpaper volume knob MUST change only Wallpaper Engine's per-app volume in Windows, in steps
  of 5 between 0 and 100, coalesce fast turns, mute on press, and show "no sound" without an audio session.
- **FR-016**: Every control MUST show a change at once (pending), then confirm it from Wallpaper Engine's files
  where they can tell, and fall back to the real state (or "unknown") after a timeout.
- **FR-017**: Monitor targets MUST be Wallpaper Engine's monitors (plus All), labelled by Wallpaper Engine's
  monitor number; Windows display names and sizes are added only once the mapping is verified with the user.
- **FR-018**: Previews of wallpapers not rated "Everyone" MUST be hidden unless the user turns on a setting.
- **FR-019**: Animated previews (GIF, WebP) MUST be shown as their first frame only.
- **FR-020**: When Wallpaper Engine's files cannot be read, command keys MUST keep working and display
  controls MUST show "unknown".
- **FR-021**: Every key and knob MUST offer three themes: `mono` (the default, white on black), `gradient`
  (sky / violet, warnings in amber) and `grey` (as mono, with previews in greyscale).

Product and quality:

- **FR-030**: The first release MUST contain User Stories 1, 2, 3, 4, 5 and 8; User Stories 6 and 7 come in a
  later feature.
- **FR-031**: The plugin MUST run on Windows only and say so in its manifest and documents.
- **FR-032**: The plugin MUST be labelled unofficial, not affiliated with or endorsed by Wallpaper Engine or
  its developers, Valve or Steam, or MiraBox.
- **FR-033**: Tests MUST run without Wallpaper Engine, Windows, the network or a device, and MUST be written
  before the code they cover.
- **FR-034**: The plugin MUST write its log to a file next to its executable, without secrets (FR-006).

### Key Entities

- **Action instance**: one placed key or knob (its context), its kind, its settings and its last picture.
- **Wallpaper**: an installed wallpaper: id, title, type (scene, video, web, application, preset), source
  (Workshop, bundled, own), preview, content rating.
- **Monitor target**: one of Wallpaper Engine's monitors, or All; optionally matched to a Windows display
  name and size.
- **Wallpaper Engine status**: running or not running, the installation folder, the current wallpaper per
  monitor (or unknown).
- **Last command**: what a key last sent and when; used only for the brief "sent" or pending mark, never
  shown as Wallpaper Engine's state.
- **Wallpaper Engine sound**: its per-app volume and mute in Windows, when it has an audio session.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After a key or knob is released, its picture changes within 0.2 s.
- **SC-002**: With Wallpaper Engine not running, pressing any control sends nothing and starts nothing (0
  commands in the tests; checked once on the PC with the user), and every control shows "not running" within
  2 s.
- **SC-003**: A wallpaper opened from a key or the knob shows on the target monitor within 3 s (to measure with
  the user; the command delay is unmeasured today).
- **SC-004**: The current wallpaper shown updates within 5 s of a change made in Wallpaper Engine itself.
- **SC-005**: With 500 installed wallpapers, each knob step redraws the segment within 0.2 s.
- **SC-006**: In 8 hours of use the log holds no errors, no pairing secret, no account name and no profile
  path.
- **SC-007**: No console window appears when a command is sent.
- **SC-008**: Every state of every control in the first release has a picture the user approved.

## Assumptions

- Device: N4 Pro (keys 144x144, knob segments 176x112) with MiraBox Stream Dock 3.10.206.1211 on Windows 11;
  Wallpaper Engine 2.8.42 from Steam at the default Steam folder; three displays, of which Wallpaper Engine
  lists two monitors.
- Behaviour defaults the user can change: act on key release and knob release, not on press; knobs stop at
  their ends; show a change at once, then confirm it.
- Wallpaper Engine's own playback rules (pause while a window is maximised or fullscreen, stop on sleep) stay
  in charge; the plugin does not override them. Whether "resume" overrides an automatic pause is unknown.
- The plugin reads Wallpaper Engine's local files (current wallpaper, installed wallpapers, previews), which
  Wallpaper Engine does not document; when they change, the plugin degrades to "unknown" rather than failing.
- No playlists, profiles or Wallpaper Engine favourites are saved today; the favourite key keeps its own
  choice.
- Touch above a knob is an upstream feature not yet tried on the device; nothing depends on it alone.

### Out of Scope

- Showing whether Wallpaper Engine is really paused, stopped or muted, and its own volume level (Wallpaper
  Engine cannot report them).
- Pausing or muting one monitor only (Wallpaper Engine applies those to every monitor).
- In this feature: the Stop, Next and Random keys (User Stories 6 and 7), animated key faces, and Windows
  display names on the monitor targets.
- Playlist and profile keys, the desktop-icons toggle, clearing a monitor, property presets, the property and
  scheme-colour knobs, pop-out windows and an undo key (candidates for later features; see research.md).
- Subscribing to, downloading or removing Workshop items; editing Wallpaper Engine's settings.
- macOS and Linux (Wallpaper Engine runs only on Windows).
