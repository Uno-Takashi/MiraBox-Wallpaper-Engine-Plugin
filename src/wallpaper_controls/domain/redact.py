"""Log lines without the user's name or profile path (constitution II)."""

from __future__ import annotations

import re
from collections.abc import Iterable

MARK = "<redacted>"


def variants(secret: str) -> set[str]:
    """A path in both slash styles."""
    return {secret, secret.replace("\\", "/")}


def redact(text: str, secrets: Iterable[str]) -> str:
    """`text` with every secret (and its forward-slash form) replaced, ignoring case; longest first."""
    found: set[str] = set()
    for secret in secrets:
        if secret:
            found |= variants(secret)
    for secret in sorted(found, key=len, reverse=True):
        text = re.sub(re.escape(secret), MARK, text, flags=re.IGNORECASE)
    return text
