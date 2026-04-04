"""codeassist.convert_cmd: interactive convert behavior."""

from __future__ import annotations

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

from codeassist.convert_cmd import run_convert_array
from convert.serializers import OUTPUT_FORMATS
from convert.transforms import TRANSFORM_CHOICES, TRANSFORM_PARAM_BASES


class TestInteractiveConvertArray(unittest.TestCase):
    def test_ctrl_c_exits_cleanly(self) -> None:
        err = io.StringIO()
        with (
            patch("builtins.input", side_effect=KeyboardInterrupt),
            redirect_stderr(err),
        ):
            rc = run_convert_array([])
        self.assertEqual(rc, 130)
        self.assertIn("Cancelled", err.getvalue())

    def test_interactive_typescript_export_and_skips_flag_when_default_name(self) -> None:
        captured: list[list[str]] = []

        def fake_main(argv: list[str]) -> int:
            captured.append(list(argv))
            return 0

        ts_num = str(OUTPUT_FORMATS.index("typescript") + 1)
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("[]")
            in_path = f.name
        try:
            seq = [in_path, ts_num, "", "out.ts", "n"]
            with (
                patch.dict(os.environ, {"CODEASSIST_SIMPLE_MENUS": "1"}),
                patch("builtins.input", side_effect=seq),
                patch("convert.array_cli.main", fake_main),
            ):
                rc = run_convert_array([])
        finally:
            Path(in_path).unlink(missing_ok=True)

        self.assertEqual(rc, 0)
        self.assertEqual(len(captured), 1)
        self.assertNotIn("--ts-export-name", captured[0])

    def test_interactive_passes_ts_export_name_and_transforms(self) -> None:
        captured: list[list[str]] = []

        def fake_main(argv: list[str]) -> int:
            captured.append(list(argv))
            return 0

        ts_num = str(OUTPUT_FORMATS.index("typescript") + 1)
        transpose_num = str(TRANSFORM_CHOICES.index("transpose") + 1)
        remove_col_num = str(len(TRANSFORM_CHOICES) + TRANSFORM_PARAM_BASES.index("remove_column") + 1)
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("[]")
            in_path = f.name
        try:
            seq = [
                in_path,
                ts_num,
                "myRows",
                "out.ts",
                "y",
                transpose_num,
                "y",
                remove_col_num,
                "0",
                "n",
            ]
            with (
                patch.dict(os.environ, {"CODEASSIST_SIMPLE_MENUS": "1"}),
                patch("builtins.input", side_effect=seq),
                patch("convert.array_cli.main", fake_main),
            ):
                rc = run_convert_array([])
        finally:
            Path(in_path).unlink(missing_ok=True)

        self.assertEqual(rc, 0)
        argv = captured[0]
        self.assertIn("--ts-export-name", argv)
        self.assertEqual(
            argv[argv.index("--ts-export-name") + 1],
            "myRows",
        )
        self.assertEqual(argv.count("--transform"), 2)
        self.assertIn("transpose", argv)
        self.assertIn("remove_column:0", argv)


if __name__ == "__main__":
    unittest.main()
