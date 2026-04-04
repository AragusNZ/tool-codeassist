"""Canonical model → CSV."""

from __future__ import annotations

import csv
import io
from collections.abc import Mapping
from typing import cast


def serialize(data: object) -> str:
    buf = io.StringIO()
    if isinstance(data, list) and data and all(isinstance(r, dict) for r in data):
        rows = cast(list[Mapping[str, object]], data)
        keys = list(rows[0].keys())
        w = csv.DictWriter(buf, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        return buf.getvalue()
    if isinstance(data, list) and data and all(isinstance(r, list) for r in data):
        w = csv.writer(buf, lineterminator="\n")
        w.writerows(data)
        return buf.getvalue()
    if (
        isinstance(data, list)
        and data
        and all(not isinstance(r, (dict, list)) for r in data)
    ):
        w = csv.writer(buf, lineterminator="\n")
        for x in data:
            w.writerow([x])
        return buf.getvalue()
    if isinstance(data, list) and not data:
        return ""
    if isinstance(data, dict):
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(["key", "value"])
        for k, v in data.items():
            w.writerow([k, v])
        return buf.getvalue()
    raise TypeError("CSV export needs list of dicts, list of rows, empty list, or dict")
