"""Shared helpers for tabular list-of-lists transforms."""

from __future__ import annotations

from typing import Literal

RowShape = Literal["lists", "dicts"]


def is_empty_cell(cell: object) -> bool:
    if cell is None:
        return True
    if isinstance(cell, str) and cell.strip() == "":
        return True
    return False


def is_empty_row(row: list[object]) -> bool:
    return all(is_empty_cell(c) for c in row)


def cell_as_str_key(cell: object) -> str:
    return str(cell).strip()


def require_list_of_lists(data: object, transform_name: str) -> list[list[object]]:
    if not isinstance(data, list):
        raise ValueError(
            f"{transform_name}: expected a list of rows, got {type(data).__name__}",
        )
    if not data:
        raise ValueError(f"{transform_name}: expected a non-empty list of rows")
    for i, row in enumerate(data):
        if not isinstance(row, list):
            raise ValueError(
                f"{transform_name}: row {i} must be a list, got {type(row).__name__}",
            )
    return data


def require_non_empty_row_list(data: object, transform_name: str) -> list[object]:
    """Top-level list of rows; inner rows may be lists or dicts."""
    if not isinstance(data, list):
        raise ValueError(
            f"{transform_name}: expected a list of rows, got {type(data).__name__}",
        )
    if not data:
        raise ValueError(f"{transform_name}: expected a non-empty list of rows")
    return data


def classify_uniform_row_shape(data: object, transform_name: str) -> RowShape:
    """Require a non-empty list whose rows are uniformly all lists or all string-key dicts."""
    rows = require_non_empty_row_list(data, transform_name)
    first = rows[0]
    if isinstance(first, list):
        for i, row in enumerate(rows):
            if not isinstance(row, list):
                raise ValueError(
                    f"{transform_name}: rows must be uniformly lists or uniformly dicts; "
                    f"row {i} is {type(row).__name__}, row 0 is list (try dicts_to_rows "
                    "for mixed table transforms)",
                )
        return "lists"
    if isinstance(first, dict):
        for i, row in enumerate(rows):
            if not isinstance(row, dict):
                raise ValueError(
                    f"{transform_name}: rows must be uniformly lists or uniformly dicts; "
                    f"row {i} is {type(row).__name__}, row 0 is dict (try dicts_to_rows "
                    "for mixed table transforms)",
                )
            for k in row:
                if not isinstance(k, str):
                    raise ValueError(
                        f"{transform_name}: row {i} has non-string key {type(k).__name__!r}",
                    )
        return "dicts"
    raise ValueError(
        f"{transform_name}: row 0 must be a list or dict, got {type(first).__name__}",
    )


def _column_spec_is_non_negative_int_index(spec: str) -> bool:
    t = spec.strip()
    return t != "" and t.isdigit()


def ensure_dict_rows_same_key_order(
    rows: list[dict[str, object]],
    transform_name: str,
) -> None:
    order = list(rows[0].keys())
    for i, row in enumerate(rows[1:], start=1):
        if list(row.keys()) != order:
            raise ValueError(
                f"{transform_name}: row {i} keys or key order differ from row 0; "
                "use a field name instead of a numeric column index, or normalize with dicts_to_rows",
            )


def resolve_dict_column_key(
    rows: list[dict[str, object]],
    col_spec: str,
    transform_name: str,
) -> tuple[str, bool]:
    """
    Map a user column spec to a dict key.

    Returns ``(key, used_index_mode)``. If *used_index_mode* is True, key order was
    validated across rows. If False, *key* is the literal field name (pop if present).
    """
    spec = col_spec.strip()
    if not spec:
        raise ValueError(
            f"{transform_name}: column spec must be non-empty (0-based index or field name)",
        )
    if _column_spec_is_non_negative_int_index(spec):
        idx = int(spec.strip())
        ensure_dict_rows_same_key_order(rows, transform_name)
        keys = list(rows[0].keys())
        if idx >= len(keys):
            raise ValueError(
                f"{transform_name}: column index {idx} out of range for {len(keys)} column(s)",
            )
        return (keys[idx], True)
    return (spec, False)


def require_list_of_dicts(data: object, transform_name: str) -> list[dict[str, object]]:
    if not isinstance(data, list):
        raise ValueError(
            f"{transform_name}: expected a list of objects, got {type(data).__name__}",
        )
    for i, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError(
                f"{transform_name}: item {i} must be a dict, got {type(item).__name__}",
            )
        for k in item:
            if not isinstance(k, str):
                raise ValueError(
                    f"{transform_name}: item {i} has non-string key {type(k).__name__!r}",
                )
    return data
