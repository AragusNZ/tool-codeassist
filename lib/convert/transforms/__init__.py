"""Optional transforms on parsed array data (between parse and serialize)."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from .dedupe_rows import dedupe_rows
from .dicts_to_rows import dicts_to_rows
from .drop_empty_columns import drop_empty_columns
from .drop_empty_rows import drop_empty_rows
from .first_column_keys import first_column_keys
from .first_row_keys import first_row_keys
from .pad_rows import pad_rows
from .remove_column import remove_column
from .remove_row import remove_row
from .remove_rows_where import remove_rows_where
from .reverse_rows import reverse_rows
from .transpose import transpose
from .trim_cells import trim_cells

TRANSFORMS: dict[str, Callable[[object], object]] = {
    "dedupe_rows": dedupe_rows,
    "dicts_to_rows": dicts_to_rows,
    "drop_empty_columns": drop_empty_columns,
    "drop_empty_rows": drop_empty_rows,
    "first_column_keys": first_column_keys,
    "first_row_keys": first_row_keys,
    "pad_rows": pad_rows,
    "reverse_rows": reverse_rows,
    "transpose": transpose,
    "trim_cells": trim_cells,
}

PARAM_TRANSFORMS: dict[str, Callable[[object, str], object]] = {
    "remove_column": remove_column,
    "remove_row": remove_row,
    "remove_rows_where": remove_rows_where,
}

TRANSFORM_CHOICES: tuple[str, ...] = tuple(sorted(TRANSFORMS))
TRANSFORM_PARAM_BASES: tuple[str, ...] = tuple(sorted(PARAM_TRANSFORMS))


def _allowed_transforms_hint() -> str:
    zero = ", ".join(TRANSFORM_CHOICES)
    param = ", ".join(TRANSFORM_PARAM_BASES)
    return f"zero-arg: {zero}; parameterized: {param} (use name:args, see man page)"


def validate_transform_spec(token: str) -> None:
    """Raise ``ValueError`` if *token* is not a valid transform specification."""
    if ":" in token:
        base, arg = token.split(":", 1)
        if not base or not arg.strip():
            raise ValueError(
                "transform with ':' must be non-empty name and argument, e.g. "
                "remove_column:0",
            )
        if base not in PARAM_TRANSFORMS:
            raise ValueError(
                f"unknown parameterized transform {base!r}; "
                f"choose one of: {', '.join(TRANSFORM_PARAM_BASES)}",
            )
        return
    if token not in TRANSFORMS:
        if token in PARAM_TRANSFORMS:
            raise ValueError(
                f"transform {token!r} requires an argument after ':' "
                f"(e.g. {token}:0 or {token}:0=value)",
            )
        raise ValueError(
            f"unknown transform {token!r}; {_allowed_transforms_hint()}",
        )


def apply_transforms(data: object, names: Sequence[str]) -> object:
    for token in names:
        validate_transform_spec(token)
        if ":" in token:
            base, arg = token.split(":", 1)
            data = PARAM_TRANSFORMS[base](data, arg)
        else:
            data = TRANSFORMS[token](data)
    return data


__all__ = [
    "PARAM_TRANSFORMS",
    "TRANSFORM_CHOICES",
    "TRANSFORM_PARAM_BASES",
    "TRANSFORMS",
    "apply_transforms",
    "dedupe_rows",
    "dicts_to_rows",
    "drop_empty_columns",
    "drop_empty_rows",
    "first_column_keys",
    "first_row_keys",
    "pad_rows",
    "remove_column",
    "remove_row",
    "remove_rows_where",
    "reverse_rows",
    "transpose",
    "trim_cells",
    "validate_transform_spec",
]
