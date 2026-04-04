"""convert.array_cli: help epilog and transform validation."""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from convert.array_cli import main, resolve_output_path
from convert.transforms import TRANSFORM_CHOICES, TRANSFORM_PARAM_BASES


class TestArrayCliHelp(unittest.TestCase):
    def test_help_lists_zero_arg_transforms(self) -> None:
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            with self.assertRaises(SystemExit) as ctx:
                main(["--help"])
        self.assertEqual(ctx.exception.code, 0)
        text = out.getvalue() + err.getvalue()
        for name in TRANSFORM_CHOICES:
            with self.subTest(name=name):
                self.assertIn(name, text)
        for base in TRANSFORM_PARAM_BASES:
            with self.subTest(base=base):
                self.assertIn(base, text)
        self.assertIn("remove_rows_where", text)

    def test_invalid_transform_argparse_error(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            td = Path(d)
            inp = td / "in.json"
            inp.write_text("[]", encoding="utf-8")
            out_p = td / "out.json"
            out = io.StringIO()
            err = io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                with self.assertRaises(SystemExit) as ctx:
                    main(
                        [
                            "--input",
                            str(inp),
                            "--output",
                            str(out_p),
                            "--to-format",
                            "json",
                            "-T",
                            "not_a_real_transform_zz",
                        ],
                    )
        self.assertEqual(ctx.exception.code, 2)
        combined = out.getvalue() + err.getvalue()
        self.assertIn("transform", combined.lower())

    def test_rejects_dotdot_in_output_spec(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            td = Path(d)
            inp = td / "in.json"
            inp.write_text("[]", encoding="utf-8")
            out = io.StringIO()
            err = io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                rc = main(
                    [
                        "--input",
                        str(inp),
                        "--output",
                        "../nope.json",
                        "--to-format",
                        "json",
                    ],
                )
        self.assertEqual(rc, 1)
        self.assertIn("..", err.getvalue())

    def test_resolve_output_path_rejects_dotdot(self) -> None:
        inp = Path("/tmp/in.json")
        with self.assertRaises(SystemExit):
            resolve_output_path(inp, "a/../out.json")


if __name__ == "__main__":
    unittest.main()
