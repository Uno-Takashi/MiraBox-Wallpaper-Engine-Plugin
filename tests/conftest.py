"""Guards for the whole suite."""

import time

import pytest

from wallpaper_controls.adapters.render import use_builtin_font

_SLEEP = time.sleep

use_builtin_font()  # reproducible pictures, whatever fonts the machine has


@pytest.fixture(autouse=True)
def _the_shared_sleep_is_never_replaced():
    """A test that replaces `time.sleep` itself makes every background thread spin on the stand-in: patch the
    module's own name (`main.sleep`) instead. Runs before monkeypatch undoes."""
    yield
    assert time.sleep is _SLEEP, "a test replaced time.sleep for every thread; patch the module's own name instead"


@pytest.fixture(autouse=True)
def _logs_in_a_temporary_folder(tmp_path_factory, monkeypatch):
    """The plugin's log goes to a temporary folder, never into the repository's logs/."""
    from wallpaper_controls.adapters.streamdock.runtime.logger import LOG_DIR_ENV, Logger

    monkeypatch.setenv(LOG_DIR_ENV, str(tmp_path_factory.getbasetemp() / "logs"))
    Logger.reset()
    yield
    Logger.reset()
