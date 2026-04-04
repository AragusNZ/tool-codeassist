"""Transform: drop duplicate rows (stable, first row kept)."""

from __future__ import annotations

import json

from .helpers import require_list_of_lists


def _cell_dedupe_key(cell: object) -> object:
    if isinstance(cell, (str, int, float, bool)) or cell is None:
        return cell
    try:
        hash(cell)
    except TypeError:
        return json.dumps(cell, sort_keys=True, default=str)
    else:
        return cell


def dedupe_rows(data: object) -> object:
    rows = require_list_of_lists(data, "dedupe_rows")
    seen: set[tuple[object, ...]] = set()
    out: list[list[object]] = []
    for row in rows:
        key = tuple(_cell_dedupe_key(c) for c in row)
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out
