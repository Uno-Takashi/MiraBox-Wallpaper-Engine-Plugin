"""The errors the layers raise and the controls report."""

from __future__ import annotations


class WallpaperControlsError(Exception):
    """Base class of every error this package raises on purpose."""


class UnsafeCommand(WallpaperControlsError):
    """The write gate refused a command (not on the allow-list, or malformed)."""


class NotRunning(WallpaperControlsError):
    """No Wallpaper Engine process of the signed-in user runs: nothing was sent and nothing was started."""


class NotInstalled(WallpaperControlsError):
    """Wallpaper Engine's folder was not found."""


class CommandFailed(WallpaperControlsError):
    """Wallpaper Engine's command line did not finish, or exited with an error."""


class Superseded(WallpaperControlsError):
    """A waiting command was replaced by a newer press before it ran."""


class NoSound(WallpaperControlsError):
    """Wallpaper Engine has no audio session in Windows."""


class AudioUnavailable(WallpaperControlsError):
    """Windows' audio sessions cannot be reached (not Windows, or Core Audio failed)."""
