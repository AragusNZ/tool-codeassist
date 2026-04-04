"""End-to-end convert_file."""

import json
import tempfile
import unittest
from pathlib import Path

from convert.pipeline import convert_file


class TestPipeline(unittest.TestCase):
    def test_json_to_json_pretty(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            inp = Path(d) / "i.json"
            out = Path(d) / "o.json"
            inp.write_text('{"z":1,"a":2}', encoding="utf-8")
            convert_file(inp, out, "json")
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data, {"z": 1, "a": 2})

    def test_output_beside_input_relative_name(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            inp = Path(d) / "i.json"
            inp.write_text("[1,2]", encoding="utf-8")
            from convert.array_cli import resolve_output_path

            out = resolve_output_path(inp, "x.csv")
            convert_file(inp, out, "csv")
            self.assertTrue(out.exists())
            self.assertEqual(out.parent, inp.parent)


if __name__ == "__main__":
    unittest.main()
