"""Shared CSV sniffing and row parsing for detection and csv_parser."""

from __future__ import annotations

import csv
import io

from convert.text_normalize import normalize_parse_text


def sniff_dialect(sample: str) -> csv.Dialect:
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        return csv.excel


def read_csv_rows(text: str) -> list[list[str]]:
    """Return all rows using the same sniff + reader rules as convert."""
    t = normalize_parse_text(text)
    if not t:
        return []
    sample = t[:8192] if len(t) > 8192 else t
    dialect = sniff_dialect(sample)
    return list(csv.reader(io.StringIO(t), dialect))
