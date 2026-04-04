"""Python literal (``ast.literal_eval`` subset) → canonical model."""

from __future__ import annotations

import ast
from pathlib import Path

from convert.text_normalize import normalize_parse_text


def parse(text: str, path: Path | None = None) -> object:
    t = normalize_parse_text(text)
    if not t:
        raise ValueError("empty python literal input")
    try:
        return ast.literal_eval(t)
    except (SyntaxError, ValueError) as e:
        raise ValueError(
            "invalid python literal (expect dict/list with string keys only): "
            f"{e}"
        ) from e
