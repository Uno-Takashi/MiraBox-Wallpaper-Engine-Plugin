# Contributing

Thanks for helping! Issues and pull requests are welcome.

## Reporting a problem

Open an issue with the Windows, MiraBox Stream Dock and Wallpaper Engine versions, the action (on a key or a knob),
what you expected and what you saw, the end of `logs\plugin.log` in the plugin's folder
(`%APPDATA%\HotSpot\StreamDock\plugins\com.unotakashi.wallpaperengine.sdPlugin\logs\plugin.log`; it hides your user
name) and the output of `wallpaper-controls doctor` (and `status` if it helps; remove anything you would rather not
share). A report that an untested setup works is just as useful as a bug report.

## Pull requests

1. `uv sync`, then make your change with tests (no Wallpaper Engine needed: the simulator,
   `WALLPAPER_CONTROLS_SIMULATOR=1`, and the fakes in `tests/`). Keep the dependency rule of the layers.
2. A change of behaviour goes into the Spec Kit documents too (`specs/`; a new feature gets a new folder).
3. `uv run pytest -q`, `uv run ruff check .` and `uv run ruff format --check .` must pass.
4. If you changed the drawing, run `scripts/screenshots.py` and commit the new `docs/images`.
5. Add a line to `CHANGELOG.md` under *Unreleased* for user-visible changes. Write in English.

Changes that would send Wallpaper Engine a command outside the allow-list, send a command without a user's press or
while Wallpaper Engine is not running, start or reconfigure Wallpaper Engine, write its files, read the pairing
secret, or use a shell are not accepted.
