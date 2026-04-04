"""ANSI terminal styling; respects NO_COLOR."""

from __future__ import annotations

import os


def _enabled() -> bool:
    return not os.environ.get("NO_COLOR", "").strip()


if _enabled():
    RED = "\033[0;31m"
    GREEN = "\033[0;32m"
    YELLOW = "\033[1;33m"
    WHITE = "\033[0;37m"
    GRAY = "\033[0;90m"
    BOLD = "\033[1m"
    NC = "\033[0m"
else:
    RED = GREEN = YELLOW = WHITE = GRAY = BOLD = NC = ""
