"""Logging to <plugin folder>/logs/plugin.log (next to the exe when packaged) and the console.

The log never holds the user's name or profile path: a filter replaces them (and anything registered with
`Logger.redact`) in every line (constitution II). PLUGIN_LOG_DIR moves the log folder (tests).

Derived from the MiraboxSpace StreamDock-Plugin-SDK (SDPythonSDK, MIT). See THIRD_PARTY_NOTICES.md.
"""

from __future__ import annotations

import getpass
import logging
import os
import sys
from logging.handlers import RotatingFileHandler

from ....domain.redact import redact

_FORMAT = "%(asctime)s - %(levelname)s - %(message)s"
LOG_DIR_ENV = "PLUGIN_LOG_DIR"


def log_dir() -> str:
    if os.environ.get(LOG_DIR_ENV):
        return os.environ[LOG_DIR_ENV]
    if getattr(sys, "frozen", False):
        return os.path.join(os.path.dirname(sys.executable), "logs")
    root = os.path.abspath(__file__)
    for _ in range(6):  # runtime, streamdock, adapters, wallpaper_controls, src: the repository root
        root = os.path.dirname(root)
    return os.path.join(root, "logs")


def _private_values() -> list[str]:
    values = [os.environ.get("USERPROFILE", ""), os.path.expanduser("~")]
    try:
        values.append(getpass.getuser())
    except Exception:  # no user name in this environment
        pass
    return [v for v in values if v and len(v) > 1 and v not in ("/", "\\")]


class RedactingFilter(logging.Filter):
    def __init__(self) -> None:
        super().__init__()
        self.secrets: list[str] = _private_values()

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact(record.getMessage(), self.secrets)
        record.args = None
        return True


def _build() -> tuple[logging.Logger, RedactingFilter]:
    logger = logging.getLogger("WallpaperControls")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    redacting = RedactingFilter()
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
    logger.addFilter(redacting)
    if sys.stderr is not None:  # the windowed exe has no console
        console = logging.StreamHandler()
        console.setFormatter(logging.Formatter(_FORMAT))
        logger.addHandler(console)
    try:
        os.makedirs(log_dir(), exist_ok=True)
        file = RotatingFileHandler(
            os.path.join(log_dir(), "plugin.log"), maxBytes=1_000_000, backupCount=2, encoding="utf-8"
        )
        file.setFormatter(logging.Formatter(_FORMAT))
        logger.addHandler(file)
    except OSError as e:
        logger.warning(f"no log file: {e}")
    return logger, redacting


class Logger:
    _logger: logging.Logger | None = None
    _filter: RedactingFilter | None = None

    @classmethod
    def get(cls) -> logging.Logger:
        if cls._logger is None:
            cls._logger, cls._filter = _build()
        return cls._logger

    @classmethod
    def reset(cls) -> None:
        """Close the handlers and build them again at the next line (tests, or a new PLUGIN_LOG_DIR)."""
        if cls._logger is not None:
            for handler in list(cls._logger.handlers):
                handler.close()
                cls._logger.removeHandler(handler)
            if cls._filter is not None:
                cls._logger.removeFilter(cls._filter)
        cls._logger = cls._filter = None

    @classmethod
    def redact(cls, value: str) -> None:
        """Keep `value` out of every later log line."""
        cls.get()
        if cls._filter is not None and value and value not in cls._filter.secrets:
            cls._filter.secrets.append(value)

    @classmethod
    def info(cls, message: str) -> None:
        cls.get().info(message)

    @classmethod
    def warning(cls, message: str) -> None:
        cls.get().warning(message)

    @classmethod
    def error(cls, message: str) -> None:
        cls.get().error(message)
