"""Transform: list of dicts to table (header row + value rows)."""

from __future__ import annotations

from .helpers import require_list_of_dicts


def dicts_to_rows(data: object) -> object:
    """Keys are sorted for a stable header; missing values become \"\"."""
    dicts = require_list_of_dicts(data, "dicts_to_rows")
    if not dicts:
        return []
    keys = sorted({k for d in dicts for k in d})
    return [keys] + [[d.get(k, "") for k in keys] for d in dicts]
