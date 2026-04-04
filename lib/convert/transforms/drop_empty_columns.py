"""Transform: remove columns that are empty for every row."""

from __future__ import annotations

from .helpers import is_empty_cell, require_list_of_lists


def drop_empty_columns(data: object) -> object:
    rows = require_list_of_lists(data, "drop_empty_columns")
    max_w = max((len(r) for r in rows), default=0)
    keep: list[int] = []
    for ci in range(max_w):
        col_empty = True
        for row in rows:
            c = row[ci] if ci < len(row) else ""
            if not is_empty_cell(c):
                col_empty = False
                break
        if not col_empty:
            keep.append(ci)
    return [[row[i] if i < len(row) else "" for i in keep] for row in rows]
