"""CSV / TSV → list of dicts (header row) or list of lists."""

from __future__ import annotations

import csv
import io
from pathlib import Path


def parse(text: str, path: Path | None = None) -> object:
    sample = text[:8192] if len(text) > 8192 else text
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    f = io.StringIO(text)
    reader = csv.reader(f, dialect)
    rows = list(reader)
    if not rows:
        return []
    header = rows[0]
    if not header:
        return rows
    # Heuristic: first row is header if all cells are non-empty strings and row count > 1
    if len(rows) >= 2 and all(isinstance(c, str) and c.strip() != "" for c in header):
        keys = [c.strip() for c in header]
        out = []
        for r in rows[1:]:
            row_dict = {}
            for i, k in enumerate(keys):
                row_dict[k] = r[i] if i < len(r) else ""
            out.append(row_dict)
        return out
    return rows
