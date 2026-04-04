"""Infer input format from file path and content."""

from __future__ import annotations

import ast
import csv
import json
from pathlib import Path
from typing import Final

from convert.csv_read import read_csv_rows
from convert.php_serialize_codec import PhpSerializeError, loads_bytes
from convert.serializers import (
    FORMAT_CSV,
    FORMAT_JSON,
    FORMAT_PHP_EXPORT,
    FORMAT_PHP_SERIALIZE,
    FORMAT_PYTHON,
    FORMAT_RUBY,
    FORMAT_TYPESCRIPT,
    FORMAT_YAML,
    OUTPUT_FORMATS,
)
from convert.text_normalize import normalize_parse_text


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
    t = normalize_parse_text(text)
    if not t or _try_json(t):
        return False
    first_line = next((ln.strip() for ln in t.splitlines() if ln.strip()), "")
    if first_line == "---":
        return False
    try:
        rows = read_csv_rows(t)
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


def _try_typescript(text: str) -> bool:
    low = text.lower()
    if "export" not in low:
        return False
    if "const" not in low and "default" not in low:
        return False
    from convert.parsers import typescript_parser

    try:
        typescript_parser.parse(text)
        return True
    except (json.JSONDecodeError, TypeError, ValueError):
        return False


def _try_php_export(text: str) -> bool:
    low = text.lower()
    if "<?php" not in low:
        if "return" not in low:
            return False
        # Long array(...) or short [...] without an opening tag
        if "array" not in text and "[" not in text:
            return False
    from convert.parsers import php_export_parser

    try:
        php_export_parser.parse(text)
        return True
    except ValueError:
        return False


def _canonical_tree_ok(val: object) -> bool:
    if val is None or isinstance(val, (bool, int, float, str)):
        return True
    if isinstance(val, list):
        return all(_canonical_tree_ok(x) for x in val)
    if isinstance(val, dict):
        return all(isinstance(k, str) and _canonical_tree_ok(v) for k, v in val.items())
    return False


def _try_python_literal(text: str) -> bool:
    t = text.strip("\ufeff").strip()
    if not t:
        return False
    try:
        v = ast.literal_eval(t)
    except (ValueError, SyntaxError):
        return False
    return _canonical_tree_ok(v)


def _try_ruby(text: str) -> bool:
    t = text.strip("\ufeff").strip()
    if not t or t[0] not in "[{":
        return False
    if _try_json(text):
        return False
    from convert.parsers import ruby_parser

    try:
        ruby_parser.parse(text)
        return True
    except ValueError:
        return False


def _try_yaml_subset(text: str, suffix: str) -> bool:
    t = text.strip("\ufeff").strip()
    if not t:
        return False
    if _try_json(text):
        return False
    from convert.parsers import yaml_subset_parser

    if suffix in (".yaml", ".yml"):
        try:
            yaml_subset_parser.parse(text)
            return True
        except ValueError:
            return False
    if "|\n" in t or "|-\n" in t or t.strip().startswith("---"):
        try:
            yaml_subset_parser.parse(text)
            return True
        except ValueError:
            return False
    if "\n" in t and not _try_csv(text):
        first = next((ln for ln in t.splitlines() if ln.strip()), "")
        if first.lstrip().startswith("-") or (
            ":" in first and not first.lstrip().startswith(("{", "["))
        ):
            try:
                yaml_subset_parser.parse(text)
                return True
            except ValueError:
                return False
    if "\n" not in t and ":" in t and not _try_csv(text):
        try:
            yaml_subset_parser.parse(text)
            return True
        except ValueError:
            return False
    return False


ALL_INPUT_FORMATS: Final[tuple[str, ...]] = OUTPUT_FORMATS


def infer_format(raw: bytes, text: str, suffix: str) -> str:
    """Classify content; ``suffix`` should be ``path.suffix.lower()``."""
    if _try_typescript(text):
        return FORMAT_TYPESCRIPT
    if _try_php_export(text):
        return FORMAT_PHP_EXPORT
    if _try_json(text):
        return FORMAT_JSON
    if _try_php_serialize(raw.strip()):
        return FORMAT_PHP_SERIALIZE
    if _try_ruby(text):
        return FORMAT_RUBY
    if _try_python_literal(text):
        return FORMAT_PYTHON
    if _try_csv(text):
        return FORMAT_CSV
    if _try_yaml_subset(text, suffix):
        return FORMAT_YAML

    msg = (
        "Could not detect format. Supported inputs match all convert array output types "
        f"({', '.join(OUTPUT_FORMATS)}). "
        "If detection fails, use --from-format."
    )
    low = text.lower()
    if suffix == ".php" or "<?php" in low:
        msg += (
            " PHP array seed files (`return [...]` or `return array(...)`) "
            "need a current codeassist and usually `--from-format php_export` if auto-detection fails."
        )
    raise ValueError(msg)


def guess_format(path: Path) -> str:
    raw, text = read_input(path)
    return infer_format(raw, normalize_parse_text(text), path.suffix.lower())
