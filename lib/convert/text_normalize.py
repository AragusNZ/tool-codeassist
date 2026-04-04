"""Shared normalization for text passed to format parsers."""

from __future__ import annotations


def normalize_parse_text(text: str) -> str:
    """Strip UTF-8 BOM and leading/trailing whitespace (including newlines)."""
    if text.startswith("\ufeff"):
        text = text[1:]
    return text.strip()
