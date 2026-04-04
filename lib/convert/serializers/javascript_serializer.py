"""Canonical model → JSON text (valid as JavaScript object/array literal in modern engines)."""

from __future__ import annotations

import json


def serialize(data: object) -> str:
    # JSON is a subset of JS for data; document in man page.
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
