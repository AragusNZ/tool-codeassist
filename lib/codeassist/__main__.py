"""``python3 -m codeassist`` (expects ``PYTHONPATH`` to include the package root ``lib/``)."""

from __future__ import annotations

import sys
from pathlib import Path

from codeassist.cli import cli_main
from codeassist.paths import lib_dir, package_root_from_main_module

if __name__ == "__main__":
    here = Path(__file__)
    pkg_root = package_root_from_main_module(here)
    lib = lib_dir(pkg_root)
    lib_s = str(lib)
    if lib_s not in sys.path:
        sys.path.insert(0, lib_s)
    raise SystemExit(cli_main(pkg_root, sys.argv[1:]))
