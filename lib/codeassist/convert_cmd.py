"""``codeassist convert …`` (array conversion + interactive prompts)."""

from __future__ import annotations

import re
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from codeassist.term import BOLD, NC, RED

_TS_EXPORT = re.compile(r"^[A-Za-z_$][\w$]*$")

CONVERT_USAGE = """Usage: codeassist convert array [--help | options]
       codeassist convert array   # interactive prompts
See: codeassist convert array --help (optional -T/--transform; man codeassist)
"""


def _usage_stderr() -> None:
    print(CONVERT_USAGE.strip(), file=sys.stderr)


def _pick_numbered(labels: Sequence[str], *, title: str, prompt: str) -> int | None:
    labs = list(labels)
    print(file=sys.stderr)
    print(title, file=sys.stderr)
    for i, name in enumerate(labs, start=1):
        print(f"  {i}) {name}", file=sys.stderr)
    while True:
        try:
            choice = input(prompt).strip()
        except EOFError:
            return None
        if not choice.isdigit():
            print(f"{RED}Invalid choice.{NC}", file=sys.stderr)
            continue
        idx = int(choice)
        if 1 <= idx <= len(labs):
            return idx - 1
        print(f"{RED}Invalid choice.{NC}", file=sys.stderr)


def run_convert_array(argv: list[str]) -> int:
    from convert.array_cli import main as array_main

    if not argv:
        return _interactive_convert_array()
    return array_main(argv)


def _prompt_yes_no(message: str) -> bool:
    while True:
        try:
            raw = input(message).strip().lower()
        except EOFError:
            return False
        if raw in ("y", "yes"):
            return True
        if raw in ("n", "no"):
            return False
        print(f"{RED}Please answer y or n.{NC}", file=sys.stderr)


def _prompt_typescript_export_name() -> str | None:
    """Return export name for ``--ts-export-name``, or ``None`` to use default ``data``."""
    while True:
        try:
            raw = input("TypeScript export const name [data]: ").strip()
        except EOFError:
            return None
        if not raw:
            return None
        if _TS_EXPORT.match(raw):
            return raw
        print(
            f"{RED}Invalid name: must match a TypeScript identifier "
            r"([A-Za-z_$][\w$]*)." f"{NC}",
            file=sys.stderr,
        )


def _param_transform_arg_prompt(base: str) -> str:
    if base == "remove_column":
        return (
            "Column: 0-based N for table rows, or N / field name for object rows (e.g. 1 or name): "
        )
    if base == "remove_row":
        return "Row index (0-based N): "
    if base == "remove_rows_where":
        return (
            "Column and value as COL=value (COL = 0-based index or field name for object rows): "
        )
    return f"Argument for {base}: "


def _prompt_one_transform(
    validate_transform_spec: Callable[[str], None],
    zero_arg: tuple[str, ...],
    param_bases: tuple[str, ...],
) -> str | None:
    names: list[str] = list(zero_arg) + list(param_bases)
    labels = [
        n + (" (requires argument)" if n in param_bases else "")
        for n in names
    ]
    idx = _pick_numbered(
        labels,
        title="Transforms (order is applied left to right):",
        prompt="Select transform (number): ",
    )
    if idx is None:
        return None
    name = names[idx]
    if name in param_bases:
        while True:
            try:
                arg_raw = input(_param_transform_arg_prompt(name)).strip()
            except EOFError:
                return None
            token = f"{name}:{arg_raw}"
            try:
                validate_transform_spec(token)
            except ValueError as e:
                print(f"{RED}{e}{NC}", file=sys.stderr)
                continue
            return token
    return name


def _interactive_collect_transforms() -> list[str]:
    from convert.transforms import (
        TRANSFORM_CHOICES,
        TRANSFORM_PARAM_BASES,
        validate_transform_spec,
    )

    out: list[str] = []
    while _prompt_yes_no("Add a data transform? (y/n): "):
        spec = _prompt_one_transform(
            validate_transform_spec,
            TRANSFORM_CHOICES,
            TRANSFORM_PARAM_BASES,
        )
        if not spec:
            break
        out.append(spec)
    return out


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
        while True:
            idx = _pick_numbered(
                options,
                title="Convert to:",
                prompt="Select format (number): ",
            )
            if idx is not None:
                to_fmt = options[idx]
                break
            print(f"{RED}Invalid choice.{NC}", file=sys.stderr)

        ts_export: str | None = None
        if to_fmt == "typescript":
            ts_export = _prompt_typescript_export_name()

        print(file=sys.stderr)
        try:
            out_raw = input("Output file = ").strip()
        except EOFError:
            out_raw = ""

        if not out_raw:
            print(f"{RED}Output file is required.{NC}", file=sys.stderr)
            return 1

        xfm = _interactive_collect_transforms()

        argv = ["--input", str(in_abs), "--to-format", to_fmt, "--output", out_raw]
        if ts_export is not None:
            argv.extend(["--ts-export-name", ts_export])
        for t in xfm:
            argv.extend(["--transform", t])

        return run_convert_array(argv)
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
