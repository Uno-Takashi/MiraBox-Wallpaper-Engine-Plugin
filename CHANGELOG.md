# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - Unreleased

The first version. The release replaces "Unreleased" with the date. Not yet tried with the real Wallpaper Engine or
on a device (docs/testing-windows.md).

### Added

- Eight actions for MiraBox Stream Dock on Windows: Pause, Play, Mute and Unmute keys (stateless: each sends its
  command and briefly shows a check), the Favourite wallpaper key (its preview as the face, the target monitor,
  a check when it is current; press opens it), the Current wallpaper key or knob (what a monitor shows; press opens
  its Workshop page; the knob switches monitors), the Wallpaper browser knob (turn through the installed wallpapers,
  press opens the one shown, tap switches the target monitor) and the Wallpaper volume knob (Wallpaper Engine's
  per-app volume in Windows; press mutes).
- Commands through Wallpaper Engine's documented command line, only on a key or knob release, only while Wallpaper
  Engine runs (never starting it), only from an allow-list (pause, play, mute, unmute, openWallpaper).
- Wallpaper Engine found through Steam or a folder setting; installed wallpapers and the current wallpaper per
  monitor read from its files, read-only, with the mobile pairing secret dropped while reading.
- Themes: white (the default), sky to violet, and white with greyscale previews; previews not rated "Everyone"
  hidden unless allowed; animated previews as their first frame.
- The `wallpaper-controls` command line (`status`, `list`, `sound`, `doctor`, `pause`, `play`, `mute`, `unmute`,
  `open`, `get-wallpaper`; `--json`, `--simulator`).
- A simulated Wallpaper Engine for tests, the command line and the smoke tests of the binaries.

[Unreleased]: https://github.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/releases/tag/v0.1.0
