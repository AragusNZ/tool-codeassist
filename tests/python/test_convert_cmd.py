"""codeassist.convert_cmd: interactive convert behavior."""

from __future__ import annotations

import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

from codeassist.convert_cmd import run_convert_array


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


if __name__ == "__main__":
    unittest.main()
