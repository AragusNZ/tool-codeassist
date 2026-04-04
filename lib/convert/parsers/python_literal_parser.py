"""Python literal (``ast.literal_eval`` subset) → canonical model."""

from __future__ import annotations

import ast
from pathlib import Path


def parse(text: str, path: Path | None = None) -> object:
    t = text.strip()
    if not t:
        raise ValueError("empty python literal input")
    try:
        return ast.literal_eval(t)
    except (SyntaxError, ValueError) as e:
        raise ValueError(f"invalid python literal: {e}") from e
