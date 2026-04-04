"""Transform: first column becomes outer dict keys (with header row)."""

from __future__ import annotations

from .helpers import cell_as_str_key, require_list_of_lists


def first_column_keys(data: object) -> object:
    """Row 0 is column headers; first column is outer dict key, rest map to inner dicts."""
    rows = require_list_of_lists(data, "first_column_keys")
    if len(rows) < 2:
        raise ValueError(
            "first_column_keys: need at least a header row and one data row",
        )
    header = rows[0]
    if len(header) < 2:
        raise ValueError("first_column_keys: header row needs at least two columns")
    inner_keys = [cell_as_str_key(h) for h in header[1:]]
    if len(inner_keys) != len(set(inner_keys)):
        raise ValueError("first_column_keys: duplicate inner column names")
    out: dict[str, dict[str, object]] = {}
    for row in rows[1:]:
        k = cell_as_str_key(row[0]) if row else ""
        if k in out:
            raise ValueError(f"first_column_keys: duplicate key {k!r} in first column")
        inner: dict[str, object] = {}
        for i, ik in enumerate(inner_keys):
            inner[ik] = row[i + 1] if i + 1 < len(row) else ""
        out[k] = inner
    return out
