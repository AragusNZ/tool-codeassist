"""Transform: remove rows where every cell is empty."""

from __future__ import annotations

from .helpers import is_empty_row, require_list_of_lists


def drop_empty_rows(data: object) -> object:
    rows = require_list_of_lists(data, "drop_empty_rows")
    return [row for row in rows if not is_empty_row(row)]
