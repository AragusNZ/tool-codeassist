"""Shared helpers for tabular list-of-lists transforms."""

from __future__ import annotations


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
