"""Transform: drop one column by 0-based index or field name from every row."""

from __future__ import annotations

from typing import cast

from .helpers import (
    classify_uniform_row_shape,
    require_list_of_lists,
    resolve_dict_column_key,
)


def remove_column(data: object, arg: str) -> object:
    shape = classify_uniform_row_shape(data, "remove_column")
    if shape == "lists":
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

    rows_typed = cast(list[dict[str, object]], data)
    key, _ = resolve_dict_column_key(rows_typed, arg, "remove_column")
    return [{k: v for k, v in row.items() if k != key} for row in rows_typed]
