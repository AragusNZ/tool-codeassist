"""Transform: swap rows and columns (tabular list of lists)."""

from __future__ import annotations

from .helpers import require_list_of_lists


def transpose(data: object) -> object:
    """Ragged rows are treated as padded with empty strings on the right."""
    rows = require_list_of_lists(data, "transpose")
    max_w = max(len(r) for r in rows)
    return [
        [rows[ri][ci] if ci < len(rows[ri]) else "" for ri in range(len(rows))]
        for ci in range(max_w)
    ]
