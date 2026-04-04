"""CSV / TSV → list of dicts (header row) or list of lists."""

from __future__ import annotations

from pathlib import Path

from convert.csv_read import read_csv_rows


def parse(text: str, path: Path | None = None) -> object:
    rows = read_csv_rows(text)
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
