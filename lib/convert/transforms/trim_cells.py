"""Transform: strip whitespace from string cells."""

from __future__ import annotations

from .helpers import require_list_of_lists


def trim_cells(data: object) -> object:
    rows = require_list_of_lists(data, "trim_cells")
    return [
        [c.strip() if isinstance(c, str) else c for c in row] for row in rows
    ]
