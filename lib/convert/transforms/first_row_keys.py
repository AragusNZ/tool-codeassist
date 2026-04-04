"""Transform: first row becomes dict keys for subsequent rows."""

from __future__ import annotations

from .helpers import cell_as_str_key, require_list_of_lists


def first_row_keys(data: object) -> object:
    """Use row 0 as dict keys; remaining rows become a list of dicts."""
    rows = require_list_of_lists(data, "first_row_keys")
    header = rows[0]
    keys = [cell_as_str_key(c) for c in header]
    if len(keys) != len(set(keys)):
        raise ValueError("first_row_keys: duplicate column names in header row")
    if len(rows) == 1:
        return []
    out: list[dict[str, object]] = []
    for r in rows[1:]:
        row_dict: dict[str, object] = {}
        for i, k in enumerate(keys):
            row_dict[k] = r[i] if i < len(r) else ""
        out.append(row_dict)
    return out
