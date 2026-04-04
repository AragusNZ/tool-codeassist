"""Top-level usage summary (replaces commands/help.sh)."""

from __future__ import annotations

from codeassist.term import GRAY, NC

_W = 22


def _hcd(cmd: str, desc: str, args: str = "") -> str:
    lines = [f"  {cmd:<{_W}}  {desc}"]
    if args:
        pad = 2 + _W + 2
        lines.append(f"{' ' * pad}{GRAY}{args}{NC}")
    return "\n".join(lines)


def format_main_help() -> str:
    lines = [
        "Usage:",
        "   codeassist [-v | --version]",
        "   codeassist [help | -h | --help]",
        "   codeassist <command> [-h | --help]",
        "   codeassist <command> [arguments]",
        "   codeassist convert <name>    # e.g. array — data format conversion",
        "",
        "Code Assistant for tackling menial coding tasks — extend subcommands in lib/codeassist/.",
        "",
        _hcd(
            "convert array",
            "Convert structured data between matching input/output formats (interactive or flags)",
            "see codeassist convert array --help; optional -T/--transform (man codeassist)",
        ),
        _hcd(
            "update",
            "Compare this install to the latest GitHub release; prompt to install",
            "[-y|--yes]",
        ),
        "",
        _hcd(
            "help",
            "Print this usage summary.",
            "codeassist -h | codeassist --help | codeassist help",
        ),
    ]
    return "\n".join(lines)
