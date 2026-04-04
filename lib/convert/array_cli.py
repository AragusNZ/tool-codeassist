"""CLI entry: ``python3 -m convert.array_cli``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from convert.pipeline import convert_file
from convert.serializers import OUTPUT_FORMATS


def _reject_dotdot(p: Path) -> None:
    for part in p.parts:
        if part == "..":
            raise SystemExit("error: paths must not contain '..'.")


def resolve_output_path(input_path: Path, output_spec: str) -> Path:
    raw = Path(output_spec)
    _reject_dotdot(raw)
    if raw.is_absolute():
        return raw
    joined = (input_path.parent / raw).resolve()
    _reject_dotdot(joined)
    return joined


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Convert structured data between JSON, CSV, JavaScript (JSON subset), and PHP serialize/export.",
    )
    p.add_argument("--input", "-i", required=True, help="Input file path")
    p.add_argument(
        "--output",
        "-o",
        required=True,
        help="Output file name or path (bare name is placed next to the input file)",
    )
    p.add_argument(
        "--to-format",
        "-t",
        required=True,
        choices=OUTPUT_FORMATS,
        help="Target format",
    )
    p.add_argument(
        "--from-format",
        "-f",
        default=None,
        choices=["json", "csv", "php_serialize"],
        help="Override automatic input format detection",
    )
    args = p.parse_args(argv)

    input_path = Path(args.input).expanduser().resolve()
    if not input_path.is_file():
        print(f"error: not a file: {input_path}", file=sys.stderr)
        return 1

    try:
        out_path = resolve_output_path(input_path, args.output)
    except SystemExit as e:
        print(str(e), file=sys.stderr)
        return 1

    try:
        src, dst = convert_file(input_path, out_path, args.to_format, args.from_format)
    except (OSError, ValueError, TypeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    print(f"Detected input format: {src}" if not args.from_format else f"Input format: {src}")
    print(f"Wrote {out_path} ({dst})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
