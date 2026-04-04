"""JSON → canonical model."""

from __future__ import annotations

import json
from pathlib import Path

from convert.text_normalize import normalize_parse_text


def parse(text: str, path: Path | None = None) -> object:
    return json.loads(normalize_parse_text(text))
