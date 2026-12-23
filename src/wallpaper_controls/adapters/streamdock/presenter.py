"""From the application's views and an action's settings to the pictures' view models.

The states and their captions follow specs/001-wallpaper-engine/data-model.md: set up, missing, hidden, no preview,
not running (dimmed), unknown, current (a check), pending (a dashed ring).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ...application.volume import NO_SOUND, NOT_RUNNING, OK, UNAVAILABLE, SoundView
from ...application.watcher import EngineView
from ...domain import browse, monitors
from ...domain.wallpapers import Wallpaper
from ..render import CommandPicture, VolumePicture, WallpaperPicture, load_image
from .previews import LOADING
from .settings import ActionSettings

Preview = tuple[str, Any]  # (status, image) from the PreviewStore


def command_picture(kind: str, config: ActionSettings, images: Path, running: bool | None, sent: bool,
                    pending: bool, refused: bool) -> CommandPicture:  # fmt: skip
    name = f"key-{kind}.png" if config.theme == "gradient" else f"key-{kind}-mono.png"
    return CommandPicture(
        load_image(images / name),
        config.theme,
        sent=sent,
        pending=pending,
        not_running=running is False or refused,
    )


def _face(view: EngineView, wallpaper: Wallpaper | None, chosen: bool, config: ActionSettings,
          preview: Preview) -> dict[str, Any]:  # fmt: skip
    """The preview or placeholder, caption and tone of one wallpaper (shared by keys and knobs)."""
    if not view.installed or not chosen:
        return {"placeholder": "none", "caption": "SET UP", "tone": "warn"}
    if wallpaper is None:
        if not view.scanned:
            return {"placeholder": "none", "caption": "", "tone": "normal"}
        return {"placeholder": "missing", "caption": "MISSING", "tone": "warn"}
    if not wallpaper.everyone and not config.previews_all:
        face = {"placeholder": "hidden", "caption": "HIDDEN", "tone": "unknown"}
    else:
        status, image = preview
        if image is not None:
            face = {"preview": image, "caption": "", "tone": "normal"}
        elif status == LOADING:
            face = {"placeholder": "none", "caption": "", "tone": "normal"}
        else:
            face = {"placeholder": "none", "caption": "NO PREVIEW", "tone": "unknown"}
    if view.running is False:
        face.update(dim=True, caption="NOT RUNNING", tone="warn")
    return face


def _target(view: EngineView, config: ActionSettings, face: dict[str, Any]) -> dict[str, Any]:
    """A chosen monitor that Wallpaper Engine no longer lists: "NO MONITOR" (and a release sends nothing)."""
    if view.installed and not face.get("dim") and not view.has_monitor(config.monitor):
        face.update(caption="NO MONITOR", tone="warn")
    return face


def favourite_picture(view: EngineView, config: ActionSettings, preview: Preview, pending: bool) -> WallpaperPicture:
    wallpaper = view.find(config.wallpaper)
    face = _face(view, wallpaper, bool(config.wallpaper), config, preview)
    if wallpaper is not None:
        _target(view, config, face)
    current = (
        wallpaper is not None
        and view.running is not False  # nothing is shown while Wallpaper Engine is not running
        and view.current is not None
        and view.current.shows(wallpaper.folder_id, config.monitor)
    )
    return WallpaperPicture(
        badge=monitors.badge(config.monitor), current=current, pending=pending, theme=config.theme, **face
    )


def browser_index(view: EngineView, config: ActionSettings) -> int:
    return browse.index_of([w.key for w in view.library], config.selected)


def browser_picture(view: EngineView, config: ActionSettings, preview: Preview, pending: bool) -> WallpaperPicture:
    library = view.library
    badge = monitors.badge(config.monitor)
    if view.installed and view.scanned and not library:
        return WallpaperPicture(placeholder="none", title="--", caption="NO WALLPAPERS", tone="unknown", badge=badge,
                                position=browse.position(0, 0), faded=view.running is False, dim=view.running is False,
                                theme=config.theme)  # fmt: skip
    index = browser_index(view, config)
    wallpaper = library[index] if library else None
    face = _face(view, wallpaper, True, config, preview)
    current = False
    if wallpaper is not None and not face.get("dim"):
        current = view.current is not None and view.current.shows(wallpaper.folder_id, config.monitor)
        if pending:
            face.update(caption="OPENING...", tone="pending")
        elif current:
            face.update(caption="CURRENT", tone="current")
        elif not face["caption"]:
            face.update(caption=wallpaper.kind.upper(), tone="normal")
        _target(view, config, face)
    title = wallpaper.title if wallpaper is not None else ("Not found" if not view.installed else "--")
    return WallpaperPicture(
        title=title,
        badge=badge if view.installed else "--",
        position=browse.position(index, len(library)) if library else "",
        current=current,
        pending=pending,
        faded=view.running is False or not view.installed,
        theme=config.theme,
        **face,
    )


def _current_face(
    view: EngineView, config: ActionSettings, preview: Preview
) -> tuple[Wallpaper | None, dict[str, Any]]:
    monitor = config.monitor if config.monitor is not None else 0
    if not view.installed:
        return None, _face(view, None, True, config, preview)
    wallpaper = view.on_monitor(monitor)
    if wallpaper is None:
        face: dict[str, Any] = {"placeholder": "unknown", "caption": "UNKNOWN", "tone": "unknown"}
        if view.running is False:
            face.update(dim=True, caption="NOT RUNNING", tone="warn")
        return None, face
    return wallpaper, _face(view, wallpaper, True, config, preview)


def current_key_picture(view: EngineView, config: ActionSettings, preview: Preview) -> WallpaperPicture:
    _, face = _current_face(view, config, preview)
    return WallpaperPicture(badge=monitors.badge(config.monitor if config.monitor is not None else 0),
                            theme=config.theme, **face)  # fmt: skip


def current_knob_picture(view: EngineView, config: ActionSettings, preview: Preview) -> WallpaperPicture:
    wallpaper, face = _current_face(view, config, preview)
    if wallpaper is not None and not face["caption"]:
        face.update(caption="NOW", tone="normal")
    title = wallpaper.title if wallpaper is not None else ("Not found" if not view.installed else "--")
    return WallpaperPicture(
        title=title,
        badge=monitors.badge(config.monitor if config.monitor is not None else 0) if view.installed else "--",
        faded=view.running is False or not view.installed,
        theme=config.theme,
        **face,
    )


def wallpaper_on(view: EngineView, config: ActionSettings) -> Wallpaper | None:
    """The current wallpaper control's wallpaper."""
    return view.on_monitor(config.monitor if config.monitor is not None else 0)


def volume_picture(sound: SoundView, config: ActionSettings) -> VolumePicture:
    theme = config.theme
    if sound.status == OK and sound.shown_level is not None:
        level = sound.shown_level
        return VolumePicture(
            str(level),
            "%",
            level / 100,
            "MUTED" if sound.muted else "",
            "warn" if sound.muted else "normal",
            pending=sound.pending is not None,
            faded=sound.muted,
            theme=theme,
        )
    captions = {
        NO_SOUND: ("NO SOUND", "unknown"),
        NOT_RUNNING: ("NOT RUNNING", "warn"),
        UNAVAILABLE: ("NO AUDIO", "unknown"),
    }
    caption, tone = captions.get(sound.status, ("", "normal"))
    return VolumePicture("--", "", 0.0, caption, tone, faded=True, theme=theme)
