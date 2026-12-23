"""The pictures: sizes, themes, states, and untrusted previews (first frame only, bombs and garbage refused)."""

import io
import warnings
from pathlib import Path

import pytest
from PIL import Image

from tests.factories import IMAGES
from wallpaper_controls.adapters import render as r
from wallpaper_controls.adapters.render import pictures
from wallpaper_controls.adapters.simulator import png_bytes

PREVIEW = r.decode_preview(png_bytes(96, 96, (30, 27, 75), (244, 114, 182), (253, 230, 138)))


def encoded(img: Image.Image, fmt: str, **kw) -> bytes:
    buffer = io.BytesIO()
    img.save(buffer, format=fmt, **kw)
    return buffer.getvalue()


@pytest.mark.parametrize("theme", r.THEMES)
def test_command_keys_in_every_state(theme):
    icon = r.load_image(IMAGES / "key-pause.png")
    plain = r.draw_command_key(r.CommandPicture(icon, theme))
    states = [r.draw_command_key(r.CommandPicture(icon, theme, **flags))
              for flags in ({"sent": True}, {"pending": True}, {"not_running": True})]  # fmt: skip
    assert plain.size == (144, 144) and plain.mode == "RGB"
    assert all(s.size == (144, 144) and s.tobytes() != plain.tobytes() for s in states)
    assert r.draw_command_key(r.CommandPicture(None, theme)).getpixel((72, 72)) == (0, 0, 0)


@pytest.mark.parametrize("theme", r.THEMES)
def test_wallpaper_keys_in_every_state(theme):
    pictures_ = [
        r.WallpaperPicture(PREVIEW, badge="1", theme=theme),
        r.WallpaperPicture(PREVIEW, badge="2", current=True, theme=theme),
        r.WallpaperPicture(PREVIEW, badge="ALL", pending=True, theme=theme),
        r.WallpaperPicture(PREVIEW, badge="1", dim=True, caption="NOT RUNNING", tone="warn", theme=theme),
        *[r.WallpaperPicture(None, glyph, caption="X", tone="unknown", theme=theme) for glyph in r.PLACEHOLDERS],
    ]
    drawn = [r.draw_wallpaper_key(p) for p in pictures_]
    assert all(img.size == (144, 144) for img in drawn)
    assert len({img.tobytes() for img in drawn}) == len(drawn)


@pytest.mark.parametrize("theme", r.THEMES)
def test_wallpaper_knobs_in_every_state(theme):
    pictures_ = [
        r.WallpaperPicture(PREVIEW, title="Aurora Peaks", caption="SCENE", badge="1", position="12/38", theme=theme),
        r.WallpaperPicture(
            PREVIEW,
            title="A very long title " * 5,
            caption="CURRENT",
            tone="current",
            current=True,
            badge="ALL",
            position="13/38",
            theme=theme,
        ),  # fmt: skip
        r.WallpaperPicture(
            PREVIEW, title="Pending", caption="OPENING...", tone="pending", pending=True, badge="1", theme=theme
        ),
        r.WallpaperPicture(None, "unknown", title="--", caption="UNKNOWN", tone="unknown", badge="2", theme=theme),
        r.WallpaperPicture(PREVIEW, title="Dim", caption="NOT RUNNING", tone="warn", dim=True, faded=True, theme=theme),
    ]
    drawn = [r.draw_wallpaper_knob(p) for p in pictures_]
    assert all(img.size == (176, 112) for img in drawn)
    assert len({img.tobytes() for img in drawn}) == len(drawn)


def test_the_grey_theme_greys_previews_and_the_gradient_theme_draws_edges():
    mono = r.draw_wallpaper_key(r.WallpaperPicture(PREVIEW, theme="mono"))
    grey = r.draw_wallpaper_key(r.WallpaperPicture(PREVIEW, theme="grey"))
    red, green, blue = grey.getpixel((72, 120))
    assert red == green == blue and mono.getpixel((72, 120)) != grey.getpixel((72, 120))
    gradient = r.draw_wallpaper_knob(r.WallpaperPicture(PREVIEW, theme="gradient"))
    assert gradient.getpixel((4, 111)) != r.draw_wallpaper_knob(r.WallpaperPicture(PREVIEW)).getpixel((4, 111))


@pytest.mark.parametrize("theme", ["mono", "gradient"])
def test_the_volume_knob(theme):
    drawn = [
        r.draw_volume_knob(r.VolumePicture("45", "%", 0.45, theme=theme)),
        r.draw_volume_knob(r.VolumePicture("45", "%", 0.45, "MUTED", "warn", faded=True, theme=theme)),
        r.draw_volume_knob(r.VolumePicture("50", "%", 0.5, pending=True, theme=theme)),
        r.draw_volume_knob(r.VolumePicture("--", "", 0.0, "NO SOUND", "unknown", faded=True, theme=theme)),
    ]
    assert all(img.size == (176, 112) for img in drawn) and len({img.tobytes() for img in drawn}) == 4


def test_unknown_themes_fall_back_to_mono():
    assert pictures.palette("neon") is pictures.PALETTES["mono"]


def test_previews_first_frame_of_animations():
    red, blue = Image.new("RGB", (40, 40), (255, 0, 0)), Image.new("RGB", (40, 40), (0, 0, 255))
    for fmt in ("GIF", "WEBP"):
        data = encoded(red, fmt, save_all=True, append_images=[blue], duration=100, loop=0)
        frame = r.decode_preview(data)
        assert frame.mode == "RGB" and frame.getpixel((20, 20))[0] > 200, fmt


def test_previews_are_shrunk_and_detected_from_content():
    big = encoded(Image.new("RGB", (1200, 800), (10, 20, 30)), "JPEG")
    frame = r.decode_preview(big)
    assert max(frame.size) == r.pictures.PREVIEW_MAX
    png_named_jpg = encoded(Image.new("RGB", (8, 8)), "PNG")  # a wrong extension does not matter: content counts
    assert r.decode_preview(png_named_jpg).size == (8, 8)


@pytest.mark.parametrize(
    "data", [None, b"", b"not an image", b"\x89PNG\r\n\x1a\n broken", encoded(Image.new("RGB", (4, 4)), "TIFF")]
)
def test_garbage_previews_are_refused(data):
    assert r.decode_preview(data) is None


def test_decompression_bombs_are_refused(monkeypatch):
    data = encoded(Image.new("RGB", (300, 300)), "PNG")
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 100 * 100)  # 90 000 pixels: over the limit, a warning
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert r.decode_preview(data) is None
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 10 * 10)  # far over: an error
    assert r.decode_preview(data) is None


def test_previews_over_the_pixel_cap_are_refused_without_warnings_filters(monkeypatch):
    data = encoded(Image.new("RGB", (300, 300)), "PNG")
    assert r.decode_preview(data) is not None
    monkeypatch.setattr(pictures, "MAX_PIXELS", 100 * 100)
    assert r.decode_preview(data) is None
    assert "catch_warnings" not in Path(pictures.__file__).read_text(encoding="utf-8")  # not thread-safe


def test_static_images_are_cached_by_modification_time(tmp_path):
    path = tmp_path / "icon.png"
    Image.new("RGBA", (4, 4), (255, 0, 0, 255)).save(path)
    first = r.load_image(path)
    assert r.load_image(path) is first
    import os

    Image.new("RGBA", (4, 4), (0, 255, 0, 255)).save(path)
    os.utime(path, ns=(1, 1))
    assert r.load_image(path).getpixel((0, 0)) == (0, 255, 0, 255)
    assert r.load_image(tmp_path / "missing.png") is None
    (tmp_path / "bad.png").write_bytes(b"nope")
    assert r.load_image(tmp_path / "bad.png") is None


def test_data_url():
    url = r.data_url(Image.new("RGB", (2, 2)))
    assert url.startswith("data:image/png;base64,iVBORw0KGgo")


def test_fonts(monkeypatch, tmp_path):
    try:
        r.use_builtin_font(False)
        monkeypatch.setattr(pictures.sys, "platform", "win32")
        monkeypatch.setenv("WINDIR", str(tmp_path))
        monkeypatch.delenv(pictures.FONT_ENV, raising=False)
        fonts = tmp_path / "Fonts"
        fonts.mkdir()
        (fonts / "YuGothM.ttc").write_bytes(b"not a font")  # unreadable: the next one, then the built-in font
        assert pictures._font_files(False)[0] == fonts / "YuGothM.ttc"
        assert pictures._font(12, False) is not None
        monkeypatch.setenv(pictures.FONT_ENV, "builtin")
        assert pictures._font_files(True) == []
    finally:
        r.use_builtin_font()
        pictures._font.cache_clear()
