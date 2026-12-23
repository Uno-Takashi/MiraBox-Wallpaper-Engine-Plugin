"""The `AppVolume` port where Windows' audio sessions do not exist (the command line and tests on Linux)."""

from __future__ import annotations

from ...domain.errors import AudioUnavailable
from ...domain.volume import Volume


class UnsupportedAppVolume:
    def _refuse(self) -> AudioUnavailable:
        return AudioUnavailable("per-app volume needs Windows")

    def read(self, folder: str) -> Volume | None:
        raise self._refuse()

    def set_level(self, folder: str, level: int) -> None:
        raise self._refuse()

    def set_muted(self, folder: str, muted: bool) -> None:
        raise self._refuse()
