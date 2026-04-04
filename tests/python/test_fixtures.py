"""Golden fixtures under tests/fixtures/array-convert/."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from convert.detect import (
    FORMAT_CSV,
    FORMAT_JSON,
    FORMAT_PHP_EXPORT,
    FORMAT_PHP_SERIALIZE,
    FORMAT_RUBY,
    FORMAT_TYPESCRIPT,
    FORMAT_YAML,
    infer_format,
    read_input,
)
from convert.parsers import (
    csv_parser,
    php_export_parser,
    ruby_parser,
    yaml_subset_parser,
)
from convert.pipeline import convert_file

_REPO = Path(__file__).resolve().parents[2]
_FIX = _REPO / "tests" / "fixtures" / "array-convert"


class TestArrayConvertFixtures(unittest.TestCase):
    def test_fixture_paths_exist(self) -> None:
        for name in (
            "sample.json",
            "sample.csv",
            "sample.php_serialize.txt",
            "doc.yaml",
            "bom.csv",
            "seed_double.php",
            "default_export.ts",
            "symbols.ruby",
        ):
            self.assertTrue((_FIX / name).is_file(), msg=name)

    def test_infer_format_per_fixture(self) -> None:
        cases = [
            ("sample.json", FORMAT_JSON),
            ("sample.csv", FORMAT_CSV),
            ("sample.php_serialize.txt", FORMAT_PHP_SERIALIZE),
            ("doc.yaml", FORMAT_YAML),
            ("bom.csv", FORMAT_CSV),
            ("seed_double.php", FORMAT_PHP_EXPORT),
            ("default_export.ts", FORMAT_TYPESCRIPT),
            ("symbols.ruby", FORMAT_RUBY),
        ]
        for fname, want in cases:
            with self.subTest(fname=fname):
                p = _FIX / fname
                raw, text = read_input(p)
                self.assertEqual(infer_format(raw, text, p.suffix.lower()), want)

    def test_robust_fixture_parse_samples(self) -> None:
        y = yaml_subset_parser.parse((_FIX / "doc.yaml").read_text(encoding="utf-8"))
        self.assertEqual(y, {"foo": 1, "bar": "two"})
        rows = csv_parser.parse((_FIX / "bom.csv").read_text(encoding="utf-8"))
        self.assertEqual(rows, [{"a": "1", "b": "2"}])
        php = php_export_parser.parse(
            (_FIX / "seed_double.php").read_text(encoding="utf-8")
        )
        self.assertEqual(php, {"a": 1, "b": "y"})
        rb = ruby_parser.parse((_FIX / "symbols.ruby").read_text(encoding="utf-8"))
        self.assertEqual(rb, {"code": "x", "y": 1, "z": "q"})

    def test_json_object_fixture_to_csv(self) -> None:
        """A JSON object serializes to CSV as key/value rows (see serializers/csv)."""
        src = _FIX / "sample.json"
        with tempfile.TemporaryDirectory() as d:
            mid = Path(d) / "mid.csv"
            convert_file(src, mid, "csv")
            body = mid.read_text(encoding="utf-8")
            self.assertIn("key", body)
            self.assertIn("value", body)
            self.assertIn("name", body)
            self.assertIn("test", body)

    def test_list_json_round_trip_via_csv(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "rows.json"
            p.write_text('[{"id":1,"name":"x"}]', encoding="utf-8")
            csvp = Path(d) / "rows.csv"
            out = Path(d) / "back.json"
            convert_file(p, csvp, "csv")
            convert_file(csvp, out, "json", from_format="csv")
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data, [{"id": "1", "name": "x"}])

    def test_php_serialize_fixture_to_json(self) -> None:
        src = _FIX / "sample.php_serialize.txt"
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "x.json"
            convert_file(src, out, "json")
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data, {"id": 1, "name": "test"})


if __name__ == "__main__":
    unittest.main()
