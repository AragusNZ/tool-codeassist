"""Detect → parse → serialize."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from convert.detect import infer_format, read_input
from convert.parsers import PARSERS
from convert.serializers import FORMAT_TYPESCRIPT, OUTPUT_FORMATS, SERIALIZERS
from convert.serializers.typescript_serializer import serialize as serialize_typescript
from convert.text_normalize import normalize_parse_text
from convert.transforms import apply_transforms


def convert_file(
    input_path: Path,
    output_path: Path,
    to_format: str,
    from_format: str | None = None,
    typescript_export_name: str | None = None,
    transforms: Sequence[str] | None = None,
) -> tuple[str, str]:
    """
    Read ``input_path``, convert to ``to_format``, write ``output_path``.

    ``transforms`` are applied in order to the parsed value before serialization
    (see ``convert.transforms``). Each entry is either a zero-argument name or a
    parameterized token such as ``remove_column:0`` (see ``validate_transform_spec``).

    Returns ``(detected_or_used_input_format, to_format)`` for messaging.
    """
    raw, text = read_input(input_path)
    text = normalize_parse_text(text)
    src_fmt = from_format or infer_format(raw, text, input_path.suffix.lower())
    if src_fmt not in PARSERS:
        raise ValueError(f"unknown input format: {src_fmt}")
    if to_format not in SERIALIZERS:
        raise ValueError(
            f"unknown output format: {to_format}; choose one of {OUTPUT_FORMATS}"
        )

    parsed = PARSERS[src_fmt](text, input_path)
    if transforms:
        parsed = apply_transforms(parsed, transforms)
    if to_format == FORMAT_TYPESCRIPT:
        body = serialize_typescript(
            parsed,
            export_name=typescript_export_name or "data",
        )
    else:
        body = SERIALIZERS[to_format](parsed)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(body, encoding="utf-8", newline="\n")
    return src_fmt, to_format
