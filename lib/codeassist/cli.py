"""Top-level argument routing for ``codeassist``."""

from __future__ import annotations

import sys
from pathlib import Path

from codeassist.convert_cmd import run_convert
from codeassist.help_text import format_main_help
from codeassist.term import NC, RED
from codeassist.update_cmd import run_update


def _read_version(pkg_root: Path) -> str:
    p = pkg_root / "share" / "VERSION"
    if p.is_file():
        return p.read_text(encoding="utf-8").strip().replace("\r", "")
    return "unknown"


def main(pkg_root: Path, argv: list[str]) -> int:
    if len(argv) == 1 and argv[0] in ("-v", "--version"):
        print(f"codeassist {_read_version(pkg_root)}")
        return 0

    if len(argv) == 0:
        print(format_main_help())
        return 0

    sub = argv[0]
    rest = argv[1:]

    if sub in ("help", "-h", "--help"):
        print(format_main_help())
        return 0

    if sub == "convert":
        return run_convert(rest)

    if sub == "update":
        return run_update(pkg_root, rest)

    print(f"{RED}Unknown subcommand: {sub}{NC}", file=sys.stderr)
    print(format_main_help(), file=sys.stderr)
    return 1


def cli_main(pkg_root: Path, argv: list[str]) -> int:
    """Run ``main``; map user interrupt and broken stdout pipe to clean exits."""
    try:
        return main(pkg_root, argv)
    except KeyboardInterrupt:
        print(file=sys.stderr)
        print(f"{RED}Cancelled.{NC}", file=sys.stderr)
        return 130
    except BrokenPipeError:
        return 0
