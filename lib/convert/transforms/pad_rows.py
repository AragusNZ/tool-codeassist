"""Transform: pad ragged rows to a common width."""

from __future__ import annotations

from .helpers import require_list_of_lists


def pad_rows(data: object) -> object:
    rows = require_list_of_lists(data, "pad_rows")
    max_w = max((len(r) for r in rows), default=0)
    return [r + [""] * (max_w - len(r)) for r in rows]
