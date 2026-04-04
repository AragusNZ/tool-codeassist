"""Smoke tests for ``lib/codeassist`` (dispatch, help, version)."""

from __future__ import annotations

import unittest
from pathlib import Path

from codeassist.cli import main


def _repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


class TestCodeassistCli(unittest.TestCase):
    def test_version_flags(self) -> None:
        root = _repo_root()
        self.assertEqual(main(root, ["--version"]), 0)
        self.assertEqual(main(root, ["-v"]), 0)

    def test_help_exits_zero(self) -> None:
        root = _repo_root()
        self.assertEqual(main(root, []), 0)
        for argv in (["help"], ["-h"], ["--help"]):
            with self.subTest(argv=argv):
                self.assertEqual(main(root, list(argv)), 0)

    def test_unknown_subcommand(self) -> None:
        self.assertEqual(main(_repo_root(), ["not_a_real_sub_zz"]), 1)

    def test_convert_dispatch(self) -> None:
        root = _repo_root()
        self.assertEqual(main(root, ["convert"]), 1)
        self.assertEqual(main(root, ["convert", "help"]), 0)
        self.assertEqual(main(root, ["convert", "not_a_convert_sub"]), 1)

    def test_update_help(self) -> None:
        self.assertEqual(main(_repo_root(), ["update", "--help"]), 0)
