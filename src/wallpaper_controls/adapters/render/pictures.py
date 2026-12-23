"""The pictures the plugin shows, drawn to match the designs the user chose (specs/001-wallpaper-engine/design.md):

- command keys (Pause, Play, Mute, Unmute), 144 x 144: the exported framed icon (sky / violet gradient, or the
  white mono version), with a small check after a command was sent, a dashed ring while it runs, and the icon
  dimmed with "NOT RUNNING" when Wallpaper Engine is not running;
- wallpaper keys (favourite, current), 144 x 144: key face A, the preview full-bleed, the monitor badge bottom
  right, the current check top right, a caption pill for states;
- wallpaper knobs (browser, current), one N4 Pro control-bar segment, 176 x 112: layout B, the preview full-bleed
  with a shade at the bottom holding the caption and the title, the monitor badge top left, the position pill top
  right;
- the volume knob, 176 x 112: "SOUND", the level in large type and a level bar (the proposal in design.md).

Themes: "mono" (white on black, the default, like MiraBox Stream Dock's own knobs), "gradient" (badges, the level
bar and a glowing bottom edge or key border in sky to violet; the check in sky, the pending ring in violet,
warnings in amber) and "grey" (as mono, with greyscale previews).

The preview layer is composed at the real size; marks and text are drawn at 4x on a transparent layer and scaled
down (premultiplied) for smooth edges. Text uses a Windows font with Japanese glyphs when one is installed (Yu
Gothic, Meiryo, then Segoe UI), else Pillow's built-in font, which `use_builtin_font()` (tests, screenshots) and
WALLPAPER_CONTROLS_FONT=builtin force. Previews are untrusted: decoded from their content (JPEG, PNG, GIF, WebP,
BMP), first frame only, refused above MAX_PIXELS (checked on the header, before decoding; no process-wide warning
filter, since previews decode on several threads) and with Pillow's own decompression-bomb error kept.

The inputs are plain view models: images, strings, numbers and flags; no domain objects.
"""

from __future__ import annotations

import base64
import io
import os
import sys
import threading
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

S = 4  # supersampling of marks and text
KEY_SIZE = (144, 144)
KNOB_SIZE = (176, 112)
THEMES = ("mono", "gradient", "grey")
DEFAULT_THEME = "mono"
PREVIEW_MAX = 352  # decoded previews are kept at most this large (twice the knob's width)
MAX_PIXELS = 16_000_000  # a preview larger than 4000 x 4000 is refused before it is decoded
FORMATS = ("JPEG", "PNG", "GIF", "WEBP", "BMP")
FONT_ENV = "WALLPAPER_CONTROLS_FONT"
PLACEHOLDERS = ("none", "unknown", "hidden", "missing")

Colour = tuple[int, int, int]


def _hex(value: str) -> Colour:
    return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)


WHITE: Colour = (255, 255, 255)
BLACK: Colour = (0, 0, 0)
SKY = _hex("#38bdf8")
VIOLET = _hex("#a78bfa")
AMBER = _hex("#f5a623")
GREY = _hex("#8a8a8a")
FADED = _hex("#6b6b6b")
PLACEHOLDER_BG = _hex("#262626")
GLYPH = _hex("#5a5a5a")


@dataclass(frozen=True)
class Palette:
    badge: tuple[Colour, Colour]  # left and right ends (the same twice: a flat badge)
    badge_text: Colour
    tones: dict[str, Colour]  # normal, current, pending, warn, unknown
    track: Colour
    edge: tuple[Colour, Colour] | None
    grey_previews: bool


_MONO_TONES = {"normal": _hex("#a3a3a3"), "current": WHITE, "pending": WHITE, "warn": WHITE, "unknown": GREY}
PALETTES: dict[str, Palette] = {
    "mono": Palette((WHITE, WHITE), BLACK, _MONO_TONES, _hex("#333333"), None, False),
    "gradient": Palette(
        (SKY, VIOLET),
        _hex("#00131c"),
        {"normal": SKY, "current": SKY, "pending": VIOLET, "warn": AMBER, "unknown": GREY},
        _hex("#1e2a3a"),
        (SKY, VIOLET),
        False,
    ),
    "grey": Palette((WHITE, WHITE), BLACK, _MONO_TONES, _hex("#333333"), None, True),
}


def palette(theme: str) -> Palette:
    return PALETTES.get(theme, PALETTES[DEFAULT_THEME])


# --- fonts ---------------------------------------------------------------------------------------------------------

_forced_builtin = False
WINDOWS_FONTS = {
    False: ("YuGothM.ttc", "meiryo.ttc", "segoeui.ttf"),
    True: ("YuGothB.ttc", "meiryob.ttc", "segoeuib.ttf"),
}


def use_builtin_font(on: bool = True) -> None:
    """Always use Pillow's built-in font (reproducible pictures for tests and screenshots)."""
    global _forced_builtin
    _forced_builtin = on
    _font.cache_clear()


def _font_files(bold: bool) -> list[Path]:
    if _forced_builtin or os.environ.get(FONT_ENV, "").strip().lower() == "builtin" or sys.platform != "win32":
        return []
    fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    return [fonts / name for name in WINDOWS_FONTS[bold]]


@lru_cache(maxsize=64)
def _font(size: int, bold: bool) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    for path in _font_files(bold):
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


# --- previews and static images ----------------------------------------------------------------------------------


def decode_preview(data: bytes | None) -> Image.Image | None:
    """A preview's first frame as RGB, at most PREVIEW_MAX wide or high; None when it cannot be decoded safely."""
    if not data:
        return None
    try:
        with Image.open(io.BytesIO(data), formats=FORMATS) as img:
            if img.width * img.height > MAX_PIXELS:  # checked on the header, before any pixel is decoded
                return None
            img.seek(0)  # the first frame of an animated GIF or WebP
            img.draft("RGB", (PREVIEW_MAX, PREVIEW_MAX))  # JPEG: decode at a smaller scale when possible
            frame = img.convert("RGB")
        frame.thumbnail((PREVIEW_MAX, PREVIEW_MAX), Image.Resampling.LANCZOS)
        return frame
    except (OSError, ValueError, SyntaxError, EOFError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        return None


_images: dict[str, tuple[int, Image.Image | None]] = {}
_images_lock = threading.Lock()


def load_image(path: Path) -> Image.Image | None:
    """A static picture (the exported icons), cached by path and modification time; None when it is missing."""
    try:
        stamp = path.stat().st_mtime_ns
    except OSError:
        return None
    key = str(path)
    with _images_lock:
        cached = _images.get(key)
        if cached is not None and cached[0] == stamp:
            return cached[1]
    try:
        with Image.open(path) as img:
            image: Image.Image | None = img.convert("RGBA")
    except OSError:
        image = None
    with _images_lock:
        _images[key] = (stamp, image)
    return image


def data_url(img: Image.Image) -> str:
    buffer = io.BytesIO()
    img.save(buffer, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


# --- drawing helpers ---------------------------------------------------------------------------------------------


def _gradient(size: tuple[int, int], colours: tuple[Colour, Colour]) -> Image.Image:
    """A left-to-right gradient, RGBA."""
    width, height = size
    left, right = colours
    strip = Image.new("RGBA", (max(1, width), 1))
    for x in range(max(1, width)):
        t = x / max(1, width - 1)
        strip.putpixel((x, 0), (*(round(a + (b - a) * t) for a, b in zip(left, right, strict=True)), 255))
    return strip.resize((max(1, width), max(1, height)))


class _Overlay:
    """Marks and text at 4x on a transparent layer."""

    def __init__(self, size: tuple[int, int]):
        self.size = size
        self.img = Image.new("RGBA", (size[0] * S, size[1] * S), (0, 0, 0, 0))
        self.draw = ImageDraw.Draw(self.img)

    @staticmethod
    def _box(box: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
        return tuple(round(v * S) for v in box)  # type: ignore[return-value]

    def rect(self, box, fill, radius: float = 0) -> None:
        if radius:
            self.draw.rounded_rectangle(self._box(box), round(radius * S), fill=fill)
        else:
            self.draw.rectangle(self._box(box), fill=fill)

    def gradient_rect(self, box, colours: tuple[Colour, Colour], radius: float, alpha: float = 1.0) -> None:
        x0, y0, x1, y1 = self._box(box)
        mask = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            (0, 0, x1 - x0 - 1, y1 - y0 - 1), round(radius * S), fill=round(255 * alpha)
        )
        layer = _gradient((x1 - x0, y1 - y0), colours)
        layer.putalpha(mask)
        self.img.alpha_composite(layer, (x0, y0))

    def width(self, text: str, size: float, bold: bool = False) -> float:
        return self.draw.textlength(text, font=_font(round(size * S), bold)) / S

    def fitted(self, text: str, size: float, max_width: float, bold: bool = False) -> str:
        if self.width(text, size, bold) <= max_width:
            return text
        while text and self.width(text + "...", size, bold) > max_width:
            text = text[:-1]
        return text.rstrip() + "..."

    def text(self, x: float, y: float, text: str, size: float, fill, anchor: str = "ls", bold: bool = False) -> None:
        if text:
            self.draw.text((x * S, y * S), text, font=_font(round(size * S), bold), fill=fill, anchor=anchor)

    def check(self, cx: float, cy: float, r: float, colour: Colour) -> None:
        self.draw.ellipse(self._box((cx - r, cy - r, cx + r, cy + r)), fill=colour)
        k = r / 9
        points = [(cx - 4.5 * k, cy), (cx - 1.5 * k, cy + 3 * k), (cx + 4.5 * k, cy - 3 * k)]
        self.draw.line([(x * S, y * S) for x, y in points], fill=BLACK, width=max(1, round(2.4 * k * S)), joint="curve")

    def ring(self, cx: float, cy: float, r: float, colour: Colour) -> None:
        """A dashed ring on a dark disc: the pending mark."""
        self.draw.ellipse(self._box((cx - r - 1.5, cy - r - 1.5, cx + r + 1.5, cy + r + 1.5)), fill=(0, 0, 0, 140))
        box = self._box((cx - r, cy - r, cx + r, cy + r))
        for start in range(0, 360, 90):
            self.draw.arc(box, start + 15, start + 75, fill=colour, width=3 * S)

    def badge(self, box, text: str, size: float, pal: Palette, radius: float = 4) -> None:
        if pal.badge[0] == pal.badge[1]:
            self.rect(box, pal.badge[0], radius)
        else:
            self.gradient_rect(box, pal.badge, radius)
        x0, y0, x1, y1 = box
        self.text((x0 + x1) / 2, (y0 + y1) / 2, text, size, pal.badge_text, anchor="mm", bold=True)

    def pill(self, right: float, top: float, text: str, size: float, colour: Colour, height: float = 20) -> None:
        width = self.width(text, size, bold=True) + 14
        self.rect((right - width, top, right, top + height), (0, 0, 0, 191), radius=5)
        self.text(right - width / 2, top + height / 2, text, size, colour, anchor="mm", bold=True)

    def dim(self) -> None:
        self.rect((0, 0, *self.size), (0, 0, 0, 158))

    def shade(self, top: float) -> None:
        """Black, from transparent at `top` to 88 % at the bottom."""
        width, height = self.img.size
        start = round(top * S)
        ramp = Image.linear_gradient("L").resize((width, height - start))
        ramp = ramp.point(lambda v: round(v * 0.88))
        layer = Image.new("RGBA", (width, height - start), (0, 0, 0, 255))
        layer.putalpha(ramp)
        self.img.alpha_composite(layer, (0, start))

    def glyph(self, kind: str, box) -> None:
        """A placeholder glyph in a 160-unit square, fitted into `box` and moved up a little."""
        x, y, w, h = box[0], box[1], box[2] - box[0], box[3] - box[1]
        scale = min(w, h) / 160
        ox, oy = x + (w - 160 * scale) / 2, y + (h - 160 * scale) / 2 - 12 * scale

        def p(px: float, py: float) -> tuple[float, float]:
            return ((ox + px * scale) * S, (oy + py * scale) * S)

        width = max(1, round(7 * scale * S))
        line = self.draw.line
        if kind == "hidden":
            self.draw.ellipse((*p(40, 60), *p(120, 100)), outline=GLYPH, width=width)
            self.draw.ellipse((*p(70, 70), *p(90, 90)), fill=GLYPH)
            line([p(48, 52), p(112, 108)], fill=GLYPH, width=width)
        elif kind == "unknown":
            self.draw.arc((*p(62, 46), *p(98, 82)), 180, 30, fill=GLYPH, width=width)
            line([p(94, 76), p(80, 86), p(80, 94)], fill=GLYPH, width=width, joint="curve")
            self.draw.ellipse((*p(74, 104), *p(86, 116)), fill=GLYPH)
        else:
            self.draw.rounded_rectangle((*p(44, 50), *p(116, 110)), round(6 * scale * S), outline=GLYPH, width=width)
            if kind == "missing":
                line([p(62, 62), p(98, 98)], fill=GLYPH, width=width)
                line([p(98, 62), p(62, 98)], fill=GLYPH, width=width)
            else:
                line([p(52, 100), p(70, 80), p(82, 92), p(92, 84), p(108, 100)], fill=GLYPH, width=width, joint="curve")
                self.draw.ellipse((*p(90, 62), *p(102, 74)), fill=GLYPH)

    def edge_line(self, pal: Palette, dim: bool) -> None:
        """The gradient theme's glowing line along the bottom of a knob segment."""
        if pal.edge is None:
            return
        alpha = 0.3 if dim else 1.0
        width, height = self.size
        glow = Image.new("RGBA", (width * S, 14 * S), (0, 0, 0, 0))
        stripe = _gradient((width * S, 7 * S), pal.edge)
        stripe.putalpha(round(255 * alpha * 0.8))
        glow.alpha_composite(stripe, (0, 7 * S))
        glow = glow.filter(ImageFilter.GaussianBlur(2.5 * S))
        self.img.alpha_composite(glow, (0, (height - 14) * S))
        line = _gradient((width * S, 3 * S), pal.edge)
        line.putalpha(round(255 * alpha))
        self.img.alpha_composite(line, (0, (height - 3) * S))

    def edge_ring(self, pal: Palette, dim: bool) -> None:
        """The gradient theme's glowing border just inside a key."""
        if pal.edge is None:
            return
        alpha = 0.3 if dim else 1.0
        width, height = self.img.size
        mask = Image.new("L", (width, height), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            (3 * S, 3 * S, width - 3 * S, height - 3 * S), 12 * S, outline=255, width=6 * S
        )
        glow_mask = mask.filter(ImageFilter.GaussianBlur(2.5 * S)).point(lambda v: round(v * 0.8 * alpha))
        sharp = Image.new("L", (width, height), 0)
        ImageDraw.Draw(sharp).rounded_rectangle(
            (round(3.25 * S), round(3.25 * S), width - round(3.25 * S), height - round(3.25 * S)), 12 * S,
            outline=round(255 * alpha), width=round(3.5 * S),
        )  # fmt: skip
        for m in (glow_mask, sharp):
            layer = _gradient((width, height), pal.edge)
            layer.putalpha(m)
            self.img.alpha_composite(layer)

    def done(self) -> Image.Image:
        """The layer at the real size (scaled premultiplied, so edges do not darken)."""
        return self.img.convert("RGBa").resize(self.size, Image.Resampling.LANCZOS).convert("RGBA")


def _base(size: tuple[int, int], preview: Image.Image | None, pal: Palette) -> Image.Image:
    if preview is None:
        return Image.new("RGBA", size, (*PLACEHOLDER_BG, 255))
    image = ImageOps.fit(preview.convert("RGB"), size, Image.Resampling.LANCZOS)
    if pal.grey_previews:
        image = ImageOps.grayscale(image).convert("RGB")
    return image.convert("RGBA")


def _compose(base: Image.Image, overlay: _Overlay) -> Image.Image:
    picture = base.convert("RGBA")
    picture.alpha_composite(overlay.done())
    return picture.convert("RGB")


# --- the pictures ------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class CommandPicture:
    icon: Image.Image | None  # the exported key picture, 144 x 144 (None: not found, drawn black)
    theme: str = DEFAULT_THEME
    sent: bool = False
    pending: bool = False
    not_running: bool = False


def draw_command_key(p: CommandPicture) -> Image.Image:
    pal = palette(p.theme)
    base = Image.new("RGBA", KEY_SIZE, (*BLACK, 255))
    if p.icon is not None:
        base.alpha_composite(p.icon.convert("RGBA").resize(KEY_SIZE, Image.Resampling.LANCZOS))
    o = _Overlay(KEY_SIZE)
    if p.not_running:
        o.dim()
        caption = "NOT RUNNING"
        width = o.width(caption, 11, bold=True) + 14
        o.pill(72 + width / 2, 114, caption, 11, pal.tones["warn"])
    if p.sent:
        o.check(124, 20, 11, pal.tones["current"])
    if p.pending:
        o.ring(20, 20, 9, pal.tones["pending"])
    return _compose(base, o)


@dataclass(frozen=True)
class WallpaperPicture:
    preview: Image.Image | None = None
    placeholder: str = "none"  # the glyph when there is no preview: none, unknown, hidden, missing
    title: str = ""  # knobs only
    caption: str = ""
    tone: str = "normal"
    badge: str = ""
    position: str = ""  # knobs only, "12/38"
    current: bool = False
    pending: bool = False
    dim: bool = False
    faded: bool = False  # the title in grey (Wallpaper Engine not running, not found)
    theme: str = DEFAULT_THEME


def draw_wallpaper_key(p: WallpaperPicture) -> Image.Image:
    """Key face A."""
    pal = palette(p.theme)
    o = _Overlay(KEY_SIZE)
    if p.preview is None:
        o.glyph(p.placeholder, (0, 0, *KEY_SIZE))
    if p.dim:
        o.dim()
    o.edge_ring(pal, p.dim)
    if p.current:
        o.check(124, 20, 11, pal.tones["current"])
    if p.pending:
        o.ring(20, 20, 9, pal.tones["pending"])
    if p.badge:
        o.badge((102, 116, 136, 136), p.badge, 13, pal, radius=5)
    if p.caption:
        o.pill(98 if p.badge else 136, 116, o.fitted(p.caption, 11, 76 if p.badge else 112, bold=True), 11,
               pal.tones.get(p.tone, WHITE))  # fmt: skip
    return _compose(_base(KEY_SIZE, p.preview, pal), o)


def draw_wallpaper_knob(p: WallpaperPicture) -> Image.Image:
    """Control bar layout B."""
    pal = palette(p.theme)
    o = _Overlay(KNOB_SIZE)
    if p.preview is None:
        o.glyph(p.placeholder, (0, 0, *KNOB_SIZE))
    if p.dim:
        o.dim()
    o.shade(44)
    if p.badge:
        o.badge((8, 8, 40, 26), p.badge, 12, pal)
    if p.position:
        width = max(44, o.width(p.position, 12) + 14)
        o.rect((168 - width, 8, 168, 26), (0, 0, 0, 153), radius=9)
        o.text(168 - width / 2, 17, p.position, 12, WHITE, anchor="mm")
    if p.current:
        o.check(53, 17, 9, pal.tones["current"])
    o.text(10, 80, o.fitted(p.caption, 12, 140, bold=True), 12, pal.tones.get(p.tone, WHITE), bold=True)
    title_width = 140 if p.pending else 158
    o.text(10, 100, o.fitted(p.title, 15, title_width), 15, FADED if p.faded else WHITE)
    if p.pending:
        o.ring(160, 76, 7, pal.tones["pending"])
    o.edge_line(pal, p.dim)
    return _compose(_base(KNOB_SIZE, p.preview, pal), o)


@dataclass(frozen=True)
class VolumePicture:
    value: str = "--"
    unit: str = ""
    level: float = 0.0  # 0 to 1: the bar
    caption: str = ""
    tone: str = "normal"
    pending: bool = False
    faded: bool = False
    theme: str = DEFAULT_THEME


def draw_volume_knob(p: VolumePicture) -> Image.Image:
    pal = palette(p.theme)
    o = _Overlay(KNOB_SIZE)
    o.text(12, 27, "SOUND", 14, WHITE)
    o.text(164, 27, o.fitted(p.caption, 12, 100, bold=True), 12, pal.tones.get(p.tone, WHITE), anchor="rs", bold=True)
    colour = FADED if p.faded else WHITE
    o.text(12, 72, p.value, 32, colour)
    if p.unit:
        o.text(12 + o.width(p.value, 32) + 4, 72, p.unit, 14, colour)
    if p.pending:
        o.ring(158, 58, 7, pal.tones["pending"])
    o.rect((12, 88, 164, 94), pal.track, radius=3)
    level = max(0.0, min(1.0, p.level))
    if level > 0:
        box = (12, 88, 12 + max(6.0, 152 * level), 94)
        if pal.edge is not None:
            o.gradient_rect(box, pal.edge, 3)
        else:
            o.rect(box, WHITE, radius=3)
    o.edge_line(pal, dim=p.faded)
    return _compose(Image.new("RGBA", KNOB_SIZE, (*BLACK, 255)), o)
