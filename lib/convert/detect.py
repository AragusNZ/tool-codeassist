"""Infer input format from file path and content."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Final

from convert.php_serialize_codec import PhpSerializeError, loads_bytes

FORMAT_JSON: Final = "json"
FORMAT_CSV: Final = "csv"
FORMAT_PHP_SERIALIZE: Final = "php_serialize"

ALL_INPUT_FORMATS: Final[tuple[str, ...]] = (FORMAT_JSON, FORMAT_CSV, FORMAT_PHP_SERIALIZE)


def read_input(path: Path) -> tuple[bytes, str]:
    """Return ``(raw_without_bom, text_decoded)`` for parsing and detection."""
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    return raw, text


def _try_json(text: str) -> bool:
    t = text.strip("\ufeff").strip()
    if not t or t[0] not in "{[":
        return False
    try:
        json.loads(t)
        return True
    except json.JSONDecodeError:
        return False


def _try_csv(text: str) -> bool:
    t = text.strip("\ufeff").strip()
    if not t or _try_json(t):
        return False
    sample = t[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        return False
    f = io.StringIO(t)
    try:
        rows = list(csv.reader(f, dialect))
    except csv.Error:
        return False
    if len(rows) < 1:
        return False
    if len(rows) == 1:
        return len(rows[0]) >= 2
    widths = {len(r) for r in rows[:20]}
    return len(widths) == 1 and next(iter(widths)) >= 1


def _try_php_serialize(raw: bytes) -> bool:
    s = raw.strip()
    if not s:
        return False
    if s[:1] not in (b"a", b"s", b"i", b"b", b"d", b"N", b"O"):
        return False
    if s.startswith(b"N") and not s.startswith(b"N;"):
        return False
    try:
        loads_bytes(s)
        return True
    except PhpSerializeError:
        return False


def infer_format(raw: bytes, text: str, suffix: str) -> str:
    """Classify content; ``suffix`` should be ``path.suffix.lower()``."""
    t = text.strip("\ufeff").strip()

    if _try_json(t):
        return FORMAT_JSON
    if _try_php_serialize(raw.strip()):
        return FORMAT_PHP_SERIALIZE
    if _try_csv(t):
        return FORMAT_CSV

    if suffix == ".json":
        try:
            json.loads(t)
            return FORMAT_JSON
        except json.JSONDecodeError:
            pass
    if suffix in (".csv", ".tsv"):
        if _try_csv(t):
            return FORMAT_CSV
    if suffix == ".php" and _try_php_serialize(raw.strip()):
        return FORMAT_PHP_SERIALIZE

    raise ValueError(
        "Could not detect format (try JSON, CSV, or PHP serialize). "
        "Arbitrary PHP source (array(), var_export) is not supported as input."
    )


def guess_format(path: Path) -> str:
    raw, text = read_input(path)
    return infer_format(raw, text, path.suffix.lower())
