"""Resolve package root (directory containing ``share/`` and ``lib/``)."""

from __future__ import annotations

from pathlib import Path


def package_root_from_binary(binary_path: Path) -> Path:
    """``binary_path`` is the resolved path to ``bin/codeassist``."""
    return binary_path.resolve().parent.parent


def package_root_from_main_module(main_file: Path) -> Path:
    """``main_file`` is ``…/lib/codeassist/__main__.py`` (``python -m codeassist``)."""
    return main_file.resolve().parent.parent.parent


def lib_dir(pkg_root: Path) -> Path:
    return pkg_root / "lib"
