"""Transform: drop one row by 0-based index."""

from __future__ import annotations

from .helpers import require_non_empty_row_list


def remove_row(data: object, arg: str) -> object:
    rows = require_non_empty_row_list(data, "remove_row")
    try:
        idx = int(arg)
    except ValueError as e:
        raise ValueError(
            f"remove_row: expected integer row index, got {arg!r}",
        ) from e
    if idx < 0 or idx >= len(rows):
        raise ValueError(
            f"remove_row: row index {idx} out of range for {len(rows)} row(s)",
        )
    return [r for i, r in enumerate(rows) if i != idx]
