## What and why

## Checks

- [ ] `uv run pytest -q`
- [ ] `uv run ruff check .` and `uv run ruff format --check .`
- [ ] Pictures regenerated (`scripts/screenshots.py`) if the drawing changed; icons re-exported from `design/final` if they changed
- [ ] `CHANGELOG.md` updated for user-visible changes; the Spec Kit documents in `specs/` match the change
- [ ] Still safe: commands only on a key or knob release, only from the allow-list in `domain/commands.py`, only while Wallpaper Engine runs; Wallpaper Engine's files read-only; `browser.pairingguid` never read; no shell
- [ ] Nothing was sent to the real Wallpaper Engine, and no real audio session was changed, without the owner present
