"""``codeassist convert …`` (array conversion + interactive prompts)."""

from __future__ import annotations

import sys
from pathlib import Path

from codeassist.term import BOLD, NC, RED

CONVERT_USAGE = """Usage: codeassist convert array [--help | options]
       codeassist convert array   # interactive prompts
See: codeassist convert array --help (optional -T/--transform; man codeassist)
"""


def _usage_stderr() -> None:
    print(CONVERT_USAGE.strip(), file=sys.stderr)


def run_convert_array(argv: list[str]) -> int:
    from convert.array_cli import main as array_main

    if not argv:
        return _interactive_convert_array()
    return array_main(argv)


def _interactive_convert_array() -> int:
    print(f"{BOLD}Convert array{NC} — input format is detected automatically.", file=sys.stderr)
    print(file=sys.stderr)

    try:
        try:
            in_raw = input("Input file = ").strip()
        except EOFError:
            print(f"{RED}Input file is required.{NC}", file=sys.stderr)
            return 1

        if not in_raw:
            print(f"{RED}Input file is required.{NC}", file=sys.stderr)
            return 1

        in_path = Path(in_raw).expanduser()
        if not in_path.is_file():
            print(f"{RED}Not a file: {in_raw}{NC}", file=sys.stderr)
            return 1

        in_abs = in_path.resolve()

        from convert.serializers import OUTPUT_FORMATS

        options = OUTPUT_FORMATS
        print(file=sys.stderr)
        print("Convert to:", file=sys.stderr)
        for i, name in enumerate(options, start=1):
            print(f"  {i}) {name}", file=sys.stderr)
        while True:
            try:
                choice = input("Select format (number): ").strip()
            except EOFError:
                choice = ""
            if not choice.isdigit():
                print(f"{RED}Invalid choice.{NC}", file=sys.stderr)
                continue
            idx = int(choice)
            if 1 <= idx <= len(options):
                to_fmt = options[idx - 1]
                break
            print(f"{RED}Invalid choice.{NC}", file=sys.stderr)

        print(file=sys.stderr)
        try:
            out_raw = input("Output file = ").strip()
        except EOFError:
            out_raw = ""

        if not out_raw:
            print(f"{RED}Output file is required.{NC}", file=sys.stderr)
            return 1

        return run_convert_array(
            ["--input", str(in_abs), "--to-format", to_fmt, "--output", out_raw],
        )
    except KeyboardInterrupt:
        print(file=sys.stderr)
        print(f"{RED}Cancelled.{NC}", file=sys.stderr)
        return 130


def run_convert(argv: list[str]) -> int:
    if not argv:
        _usage_stderr()
        return 1

    sub = argv[0]
    rest = argv[1:]

    if sub in ("-h", "--help", "help"):
        _usage_stderr()
        return 0

    if sub == "array":
        return run_convert_array(rest)

    print(f"codeassist convert: unknown subcommand: {sub}", file=sys.stderr)
    _usage_stderr()
    return 1
