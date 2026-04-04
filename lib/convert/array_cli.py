"""CLI entry: ``python3 -m convert.array_cli``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from convert.parsers import INPUT_FORMAT_CHOICES
from convert.pipeline import convert_file
from convert.serializers import OUTPUT_FORMATS
from convert.transforms import (
    TRANSFORM_CHOICES,
    TRANSFORM_PARAM_BASES,
    validate_transform_spec,
)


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


def _transform_spec_type(s: str) -> str:
    try:
        validate_transform_spec(s)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e)) from e
    return s


def _epilog() -> str:
    """Help footer listing transform names (kept in sync with convert.transforms)."""
    names = ", ".join(TRANSFORM_CHOICES)
    param = ", ".join(TRANSFORM_PARAM_BASES)
    return (
        "Transforms (-T/--transform, repeatable; order matters):\n"
        f"  {names}\n"
        f"  parameterized ({param}): remove_column:N, remove_row:N, "
        "remove_rows_where:COL=VALUE\n"
        "  (table rows: 0-based COL; object rows: COL = index or field name; "
        "VALUE matches str(cell).strip()). Full detail: man codeassist."
    )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description=(
            "Convert structured data between JSON, CSV, Python literals, JavaScript (JSON subset), "
            "Ruby, YAML subset, TypeScript (export const/default; JSON value body), and PHP serialize/export."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=_epilog(),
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
        choices=INPUT_FORMAT_CHOICES,
        help="Override automatic input format detection",
    )
    p.add_argument(
        "--ts-export-name",
        default=None,
        metavar="NAME",
        help="For --to-format typescript: exported const name (default: data)",
    )
    p.add_argument(
        "--transform",
        "-T",
        action="append",
        default=None,
        metavar="SPEC",
        type=_transform_spec_type,
        help=(
            "Transform parsed data before output (repeat for order). "
            "Use a name from the list below, or a parameterized form; see epilog and man codeassist(1)."
        ),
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
        src, dst = convert_file(
            input_path,
            out_path,
            args.to_format,
            args.from_format,
            typescript_export_name=args.ts_export_name,
            transforms=args.transform if args.transform else None,
        )
    except (OSError, ValueError, TypeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    print(
        f"Detected input format: {src}"
        if not args.from_format
        else f"Input format: {src}"
    )
    print(f"Wrote {out_path} ({dst})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
