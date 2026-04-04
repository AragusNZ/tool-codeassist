"""Transform: reverse row order."""

from __future__ import annotations

from .helpers import require_list_of_lists


def reverse_rows(data: object) -> object:
    rows = require_list_of_lists(data, "reverse_rows")
    return list(reversed(rows))
