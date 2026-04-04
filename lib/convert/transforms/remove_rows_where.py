"""Transform: drop rows where a column equals a string (after strip on both sides)."""

from __future__ import annotations

from .helpers import require_list_of_lists


def remove_rows_where(data: object, arg: str) -> object:
    rows = require_list_of_lists(data, "remove_rows_where")
    if "=" not in arg:
        raise ValueError(
            "remove_rows_where: expected COL=VALUE after ':' (0-based COL), e.g. "
            "remove_rows_where:0=skip",
        )
    col_s, wanted = arg.split("=", 1)
    try:
        col = int(col_s)
    except ValueError as e:
        raise ValueError(
            f"remove_rows_where: column index must be integer, got {col_s!r}",
        ) from e
    if col < 0:
        raise ValueError("remove_rows_where: column index must be non-negative")
    ws = wanted.strip()
    out: list[list[object]] = []
    for row in rows:
        if col < len(row) and str(row[col]).strip() == ws:
            continue
        out.append(row)
    return out
