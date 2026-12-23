"""Regenerate docs/images: the pictures the plugin draws, through the real presenter and renderer, from fixed states.

    uv run python scripts/screenshots.py

Writes command-keys.png, key-states.png, knob-states.png and volume-states.png. Previews are the simulator's
placeholder art (no Workshop image). The output is the same on every run (no clock, no randomness, Pillow's
built-in font), so CI regenerates them and fails when the committed files differ.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from wallpaper_controls.adapters import render  # noqa: E402
from wallpaper_controls.adapters.simulator import Simulation  # noqa: E402
from wallpaper_controls.adapters.streamdock import presenter  # noqa: E402
from wallpaper_controls.adapters.streamdock.previews import LOADING, NONE, READY  # noqa: E402
from wallpaper_controls.adapters.streamdock.settings import ActionSettings  # noqa: E402
from wallpaper_controls.application.volume import SoundView  # noqa: E402
from wallpaper_controls.application.watcher import EngineView  # noqa: E402
from wallpaper_controls.domain.current import CurrentWallpapers  # noqa: E402

OUT = ROOT / "docs" / "images"
IMAGES = ROOT / "com.unotakashi.wallpaperengine.sdPlugin" / "static" / "img"
BG = (32, 33, 36)
TEXT = (200, 200, 205)
PAD = 12
LABEL = 18


def sheet(rows: list[tuple[str, list[tuple[str, Image.Image]]]]) -> Image.Image:
    """Rows of labelled pictures, each row titled on the left."""
    font = ImageFont.load_default(size=13)
    title_width = 120
    cell_w = max(img.width for _, cells in rows for _, img in cells) + PAD
    cell_h = max(img.height for _, cells in rows for _, img in cells) + LABEL + PAD
    columns = max(len(cells) for _, cells in rows)
    out = Image.new("RGB", (title_width + columns * cell_w + PAD, len(rows) * cell_h + PAD), BG)
    draw = ImageDraw.Draw(out)
    for r, (title, cells) in enumerate(rows):
        y = PAD + r * cell_h
        draw.text((PAD, y + LABEL), title, font=font, fill=TEXT)
        for c, (label, img) in enumerate(cells):
            x = title_width + c * cell_w
            draw.text((x, y), label, font=font, fill=TEXT)
            out.paste(img, (x, y + LABEL))
    return out


def main() -> int:
    render.use_builtin_font()
    sim = Simulation()
    papers = {w.title: w for w in sim.wallpapers}
    aurora, tidal, bloom, untitled = (
        papers["Aurora Peaks"],
        papers["Tidal Glow"],
        papers["Midnight Bloom"],
        papers["Untitled web wallpaper"],
    )
    preview = {
        w.key: (READY, render.decode_preview(sim.files.read_preview(w))) for w in sim.wallpapers if w.preview_file
    }
    current = CurrentWallpapers({0: aurora.folder_id, 1: tidal.folder_id})
    view = EngineView(True, True, current, tuple(sim.wallpapers), True, "C:\\Simulated")
    off = EngineView(True, False, current, tuple(sim.wallpapers), True, "C:\\Simulated")
    missing = EngineView(False, None)
    themes = render.THEMES
    OUT.mkdir(parents=True, exist_ok=True)

    rows = []
    for kind in ("pause", "play", "mute", "unmute"):
        for theme in themes:
            config = ActionSettings(theme=theme)
            cells = [
                (state, render.draw_command_key(presenter.command_picture(kind, config, IMAGES, *flags)))
                for state, flags in (
                    ("normal", (True, False, False, False)),
                    ("running", (True, False, True, False)),
                    ("sent", (True, True, False, False)),
                    ("not running", (False, False, False, True)),
                )
            ]
            rows.append((f"{kind} ({theme})", cells))
    sheet(rows).save(OUT / "command-keys.png", optimize=True)

    def favourite(theme: str, v: EngineView, wallpaper: str, monitor: int | None, pending: bool = False):
        config = ActionSettings(theme=theme, wallpaper=wallpaper, monitor=monitor)
        found = v.find(wallpaper)
        shown = preview.get(found.key, (NONE, None)) if found else (NONE, None)
        return render.draw_wallpaper_key(presenter.favourite_picture(v, config, shown, pending))

    rows = []
    for theme in themes:
        rows.append(
            (
                f"favourite ({theme})",
                [
                    ("normal", favourite(theme, view, tidal.key, 0)),
                    ("current", favourite(theme, view, aurora.key, 0)),
                    ("pending", favourite(theme, view, tidal.key, None, pending=True)),
                    ("not running", favourite(theme, off, aurora.key, 0)),
                    ("hidden", favourite(theme, view, bloom.key, 0)),
                    ("no preview", favourite(theme, view, untitled.key, 0)),
                    ("missing", favourite(theme, view, "workshop/1", 0)),
                    ("set up", favourite(theme, missing, aurora.key, 0)),
                ],
            )
        )
    sheet(rows).save(OUT / "key-states.png", optimize=True)

    def browser(theme: str, v: EngineView, selected: str, pending: bool = False, loading: bool = False):
        config = ActionSettings(theme=theme, selected=selected)
        found = v.find(selected)
        shown = (LOADING, None) if loading else (preview.get(found.key, (NONE, None)) if found else (NONE, None))
        return render.draw_wallpaper_knob(presenter.browser_picture(v, config, shown, pending))

    def now(theme: str, v: EngineView, monitor: int):
        config = ActionSettings(theme=theme, monitor=monitor)
        found = presenter.wallpaper_on(v, config)
        shown = preview.get(found.key, (NONE, None)) if found else (NONE, None)
        return render.draw_wallpaper_knob(presenter.current_knob_picture(v, config, shown))

    unknown = EngineView(True, True, CurrentWallpapers({0: None}), tuple(sim.wallpapers), True, "C:\\Simulated")
    rows = []
    for theme in themes:
        rows.append(
            (
                f"knobs ({theme})",
                [
                    ("browse", browser(theme, view, tidal.key)),
                    ("browse: current", browser(theme, view, aurora.key)),
                    ("browse: opening", browser(theme, view, tidal.key, pending=True)),
                    ("browse: hidden", browser(theme, view, bloom.key)),
                    ("not running", browser(theme, off, tidal.key)),
                    ("current wallpaper", now(theme, view, 1)),
                    ("current: unknown", now(theme, unknown, 0)),
                    ("set up", browser(theme, missing, "")),
                ],
            )
        )
    sheet(rows).save(OUT / "knob-states.png", optimize=True)

    rows = []
    for theme in themes:
        config = ActionSettings(theme=theme)
        sounds = [
            ("normal", SoundView("ok", 45, False)),
            ("pending", SoundView("ok", 45, False, pending=50)),
            ("muted", SoundView("ok", 45, True)),
            ("no sound", SoundView("no-sound")),
            ("not running", SoundView("not-running")),
        ]
        cells = [(label, render.draw_volume_knob(presenter.volume_picture(s, config))) for label, s in sounds]
        rows.append((f"volume ({theme})", cells))
    sheet(rows).save(OUT / "volume-states.png", optimize=True)
    for name in ("command-keys", "key-states", "knob-states", "volume-states"):
        print(f"wrote {(OUT / name).with_suffix('.png').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
