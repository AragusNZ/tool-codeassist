"""Transform: drop rows where a column equals a string (after strip on both sides)."""

from __future__ import annotations

from typing import cast

from .helpers import (
    classify_uniform_row_shape,
    require_list_of_lists,
    resolve_dict_column_key,
)


def remove_rows_where(data: object, arg: str) -> object:
    if "=" not in arg:
        raise ValueError(
            "remove_rows_where: expected COL=VALUE after ':' (0-based COL or field name), e.g. "
            "remove_rows_where:0=skip or remove_rows_where:name=Africa",
        )
    col_s, wanted = arg.split("=", 1)
    ws = wanted.strip()

    shape = classify_uniform_row_shape(data, "remove_rows_where")
    if shape == "lists":
        rows = require_list_of_lists(data, "remove_rows_where")
        try:
            col = int(col_s)
        except ValueError as e:
            raise ValueError(
                f"remove_rows_where: column index must be integer, got {col_s!r}",
            ) from e
        if col < 0:
            raise ValueError("remove_rows_where: column index must be non-negative")
        out: list[list[object]] = []
        for row in rows:
            if col < len(row) and str(row[col]).strip() == ws:
                continue
            out.append(row)
        return out

    rows_typed = cast(list[dict[str, object]], data)
    key, _ = resolve_dict_column_key(rows_typed, col_s, "remove_rows_where")
    out_d: list[dict[str, object]] = []
    for row in rows_typed:
        if key in row and str(row[key]).strip() == ws:
            continue
        out_d.append(row)
    return out_d
