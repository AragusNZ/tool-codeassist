"""Transform: drop one column by 0-based index from every row."""

from __future__ import annotations

from .helpers import require_list_of_lists


def remove_column(data: object, arg: str) -> object:
    rows = require_list_of_lists(data, "remove_column")
    try:
        idx = int(arg)
    except ValueError as e:
        raise ValueError(
            f"remove_column: expected integer column index, got {arg!r}",
        ) from e
    if idx < 0:
        raise ValueError("remove_column: column index must be non-negative")
    return [[c for j, c in enumerate(row) if j != idx] for row in rows]
