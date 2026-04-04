"""JSON → canonical model."""

from __future__ import annotations

import json
from pathlib import Path


def parse(text: str, path: Path | None = None) -> object:
    return json.loads(text)
