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

    def test_first_column_keys_transform(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            inp = Path(d) / "i.json"
            out = Path(d) / "o.json"
            inp.write_text(
                '[["id","name","x"],["1","a","10"],["2","b","20"]]',
                encoding="utf-8",
            )
            convert_file(inp, out, "json", transforms=["first_column_keys"])
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(
                data,
                {"1": {"name": "a", "x": "10"}, "2": {"name": "b", "x": "20"}},
            )

    def test_dicts_to_rows_then_csv(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            inp = Path(d) / "i.json"
            out = Path(d) / "o.csv"
            inp.write_text('[{"a":1,"b":2},{"a":3}]', encoding="utf-8")
            convert_file(inp, out, "csv", transforms=["dicts_to_rows"])
            text = out.read_text(encoding="utf-8")
            self.assertIn("a", text)
            self.assertIn("b", text)

    def test_remove_column_transform(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            inp = Path(d) / "i.json"
            out = Path(d) / "o.json"
            inp.write_text('[["a","b"],["1","2"]]', encoding="utf-8")
            convert_file(inp, out, "json", transforms=["remove_column:0"])
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data, [["b"], ["2"]])

    def test_remove_rows_where_transform(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            inp = Path(d) / "i.json"
            out = Path(d) / "o.json"
            inp.write_text('[["x","keep"],["y","drop"],["z","keep"]]', encoding="utf-8")
            convert_file(inp, out, "json", transforms=["remove_rows_where:1=drop"])
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data, [["x", "keep"], ["z", "keep"]])


if __name__ == "__main__":
    unittest.main()
