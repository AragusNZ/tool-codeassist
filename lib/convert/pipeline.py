"""Detect → parse → serialize."""

from __future__ import annotations

from pathlib import Path

from convert.detect import infer_format, read_input
from convert.parsers import PARSERS
from convert.serializers import OUTPUT_FORMATS, SERIALIZERS


def convert_file(
    input_path: Path,
    output_path: Path,
    to_format: str,
    from_format: str | None = None,
) -> tuple[str, str]:
    """
    Read ``input_path``, convert to ``to_format``, write ``output_path``.

    Returns ``(detected_or_used_input_format, to_format)`` for messaging.
    """
    raw, text = read_input(input_path)
    src_fmt = from_format or infer_format(raw, text, input_path.suffix.lower())
    if src_fmt not in PARSERS:
        raise ValueError(f"unknown input format: {src_fmt}")
    if to_format not in SERIALIZERS:
        raise ValueError(f"unknown output format: {to_format}; choose one of {OUTPUT_FORMATS}")

    parsed = PARSERS[src_fmt](text, input_path)
    body = SERIALIZERS[to_format](parsed)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(body, encoding="utf-8", newline="\n")
    return src_fmt, to_format
