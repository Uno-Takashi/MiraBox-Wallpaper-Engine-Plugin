# Contract: MiraBox Stream Dock <-> Wallpaper Engine Controls

Plugin id `com.unotakashi.wallpaperengine`; MiraBox Stream Dock 3.10.206 or later on Windows. The plugin
(`WallpaperControls.exe`) connects to `ws://127.0.0.1:<port>` and registers with `registerEvent` and the plugin
UUID it was started with (`-port -pluginUUID -registerEvent -info`). The protocol itself, with what is verified
and what is upstream only, is in the building-streamdock-integrations skill's `references/protocol.md`.

## Events handled

| Event | Actions | Fields used | What the plugin does |
|---|---|---|---|
| willAppear | all | context, action, payload.controller, payload.settings | create the controller, draw, subscribe to the watcher (and the volume reader) |
| willDisappear | all | context | unsubscribe and drop the controller |
| deleteAction | all | context | the same |
| didReceiveSettings | all | payload.settings | apply (theme, wallpaper, monitor, previews, folder), redraw |
| keyUp | pause, play, mute, unmute, favourite, current (key) | payload.settings | command keys and favourite: queue the command; current: open the Workshop page |
| keyDown | - | - | ignored (the plugin acts on release) |
| dialRotate | browse, current (knob), volume | payload.ticks | browse: move the selection; current: switch the monitor shown; volume: change the level (coalesced) |
| dialUp | browse, current (knob), volume | - | browse: open the selection; current: open the Workshop page; volume: toggle mute |
| dialDown | - | - | ignored |
| touchTap (upstream) | browse | - | switch the target monitor (unverified on the device; nothing depends on it alone) |
| sendToPlugin | all | payload.request | answer the property inspector (below) |

## Commands sent

| Command | When | Payload |
|---|---|---|
| setImage | after any change of the picture, never twice the same | target 0, a PNG data URL of 144x144 (key) or 176x112 (knob) |
| setTitle | on willAppear | `""` (the pictures carry all text) |
| setSettings | the browse knob saves `selected` (turns) and `monitor` (taps), the current knob saves `monitor` | the whole settings object |
| showAlert | a command failed, Wallpaper Engine is not running at a release, or nothing can be done (not set up, missing) | none |
| openUrl (upstream) | the current wallpaper is pressed and it is a Workshop item | `{"url": "https://steamcommunity.com/sharedfiles/filedetails/?id=<digits>"}` |
| sendToPropertyInspector | answers | below |

## Property inspector messages

| Direction | Message | Fields |
|---|---|---|
| inspector -> plugin | `{"request": "describe"}` (`sendToPlugin`) | |
| inspector -> plugin | `{"request": "refresh"}` (`sendToPlugin`) | read Wallpaper Engine's files again; answered like describe, once now and once when the new view arrives |
| plugin -> inspector | `{"describe": {"action", "installed", "running", "folder", "monitors": [0, 1], "wallpapers": [{"key", "title", "kind", "source"}]}}` (`sendToPropertyInspector`) | `pi.js` fills the wallpaper and monitor selects; titles are inserted as text, never as HTML |

## Manifest

`com.unotakashi.wallpaperengine.sdPlugin/manifest.json`: `OS` Windows 10 or later only; actions `pause`,
`play`, `mute`, `unmute`, `favourite` (Keypad), `current` (Keypad, Knob), `browse`, `volume` (Knob). Stream Dock
reads the manifest only at start-up.
