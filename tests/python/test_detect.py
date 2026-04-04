"""Format detection."""

import json
import tempfile
import unittest
from pathlib import Path

from convert.detect import (
    FORMAT_CSV,
    FORMAT_JSON,
    FORMAT_PHP_SERIALIZE,
    infer_format,
    read_input,
)
from convert.php_serialize_codec import dumps


class TestDetect(unittest.TestCase):
    def test_json_file(self) -> None:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump({"x": 1}, f)
            p = Path(f.name)
        try:
            raw, text = read_input(p)
            self.assertEqual(infer_format(raw, text, ".json"), FORMAT_JSON)
        finally:
            p.unlink(missing_ok=True)

    def test_csv_file(self) -> None:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8") as f:
            f.write("a,b\n1,2\n")
            p = Path(f.name)
        try:
            raw, text = read_input(p)
            self.assertEqual(infer_format(raw, text, ".csv"), FORMAT_CSV)
        finally:
            p.unlink(missing_ok=True)

    def test_php_serialize_file(self) -> None:
        with tempfile.NamedTemporaryFile(mode="wb", suffix=".txt", delete=False) as f:
            f.write(dumps({"k": "v"}).encode("utf-8"))
            p = Path(f.name)
        try:
            raw, text = read_input(p)
            self.assertEqual(infer_format(raw, text, ".txt"), FORMAT_PHP_SERIALIZE)
        finally:
            p.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
