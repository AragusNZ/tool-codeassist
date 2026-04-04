"""Canonical model → JSON text."""

from __future__ import annotations

import json


def serialize(data: object) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
