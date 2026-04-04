"""New output serializers, YAML subset, TypeScript, Python literal input."""

from __future__ import annotations

import ast
import tempfile
import unittest
from pathlib import Path

from convert.parsers import python_literal_parser
from convert.pipeline import convert_file
from convert.serializers import python_serializer, ruby_serializer, yaml_serializer
from convert.serializers.typescript_serializer import serialize as serialize_typescript


class TestPythonSerializer(unittest.TestCase):
    def test_round_trip_literal_eval(self) -> None:
        data = {"ok": True, "n": None, "items": [1, "a\"b"], "x": 3.5}
        text = python_serializer.serialize(data)
        back = ast.literal_eval(text)
        self.assertEqual(back, data)

    def test_non_string_dict_key_rejected(self) -> None:
        with self.assertRaises(ValueError):
            python_serializer.serialize({1: "x"})


class TestRubySerializer(unittest.TestCase):
    def test_scalar_structure(self) -> None:
        text = ruby_serializer.serialize({"a": 1, "b": "x"})
        self.assertIn('"a" => 1', text)
        self.assertIn('"b" => "x"', text)

    def test_non_string_dict_key_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ruby_serializer.serialize({1: "x"})


class TestYamlSerializer(unittest.TestCase):
    def test_nested_mapping_and_list(self) -> None:
        data = {"items": [{"id": 1, "name": "x"}], "flag": True}
        text = yaml_serializer.serialize(data)
        self.assertIn("items:", text)
        self.assertIn("id:", text)
        self.assertIn("name:", text)
        self.assertIn("flag: true", text)

    def test_ambiguous_string_quoted(self) -> None:
        text = yaml_serializer.serialize(["true", "1", "null"])
        self.assertIn('"true"', text)
        self.assertIn('"1"', text)
        self.assertIn('"null"', text)

    def test_multiline_block(self) -> None:
        text = yaml_serializer.serialize({"body": "line1\nline2"})
        self.assertIn("|-", text)
        self.assertIn("line1", text)


class TestTypescriptSerializer(unittest.TestCase):
    def test_default_name(self) -> None:
        out = serialize_typescript({"a": 1})
        self.assertTrue(out.startswith("export const data = "))
        self.assertIn("as const", out)

    def test_custom_name(self) -> None:
        out = serialize_typescript([1], export_name="items")
        self.assertIn("export const items = ", out)

    def test_invalid_name(self) -> None:
        with self.assertRaises(ValueError):
            serialize_typescript({}, export_name="bad-name")


class TestPythonLiteralParser(unittest.TestCase):
    def test_parse_list(self) -> None:
        self.assertEqual(python_literal_parser.parse("  [1, 2]  "), [1, 2])

    def test_empty_raises(self) -> None:
        with self.assertRaises(ValueError):
            python_literal_parser.parse("   ")


class TestBidirectionalRoundTrip(unittest.TestCase):
    """Every serializer output should parse back to the same tree (subset parsers)."""

    def test_ruby_round_trip(self) -> None:
        data = {"a": 1, "items": [True, None]}
        text = ruby_serializer.serialize(data)
        from convert.parsers import ruby_parser

        self.assertEqual(ruby_parser.parse(text), data)

    def test_yaml_round_trip(self) -> None:
        data = {"items": [{"id": 1, "name": "x"}], "flag": True}
        text = yaml_serializer.serialize(data)
        from convert.parsers import yaml_subset_parser

        self.assertEqual(yaml_subset_parser.parse(text), data)

    def test_php_export_round_trip(self) -> None:
        from convert.parsers import php_export_parser
        from convert.serializers import php_export_serializer

        data = {"id": 1, "tags": ["a", "b"]}
        text = php_export_serializer.serialize(data)
        self.assertEqual(php_export_parser.parse(text), data)

    def test_yaml_document_markers_and_pipe(self) -> None:
        from convert.parsers import yaml_subset_parser

        doc = "---\nbody: |\n  line1\n  line2\n...\n"
        self.assertEqual(
            yaml_subset_parser.parse(doc),
            {"body": "line1\nline2"},
        )

    def test_json_and_javascript_bom(self) -> None:
        from convert.parsers import javascript_parser, json_parser

        blob = "\ufeff{\"a\": 1}\n"
        self.assertEqual(json_parser.parse(blob), {"a": 1})
        self.assertEqual(javascript_parser.parse(blob), {"a": 1})

    def test_php_export_double_quote_comments(self) -> None:
        from convert.parsers import php_export_parser

        src = """<?php
// top
return [ "x" => "a\\nb", 'y' => 1 ];
"""
        self.assertEqual(
            php_export_parser.parse(src),
            {"x": "a\nb", "y": 1},
        )

    def test_ruby_symbol_keys_and_single_quoted(self) -> None:
        from convert.parsers import ruby_parser

        self.assertEqual(
            ruby_parser.parse('{ :a => 1, "b" => \'x\' }'),
            {"a": 1, "b": "x"},
        )
        self.assertEqual(
            ruby_parser.parse("{ 'k' => 'single' }"),
            {"k": "single"},
        )

    def test_typescript_export_default_and_spaced_as_const(self) -> None:
        from convert.parsers import typescript_parser

        self.assertEqual(
            typescript_parser.parse("export default [3] ; "),
            [3],
        )
        self.assertEqual(
            typescript_parser.parse('export const data = {"z":true}  as  const  ;;'),
            {"z": True},
        )

    def test_php_export_short_array_seeder(self) -> None:
        from convert.detect import infer_format
        from convert.parsers import php_export_parser
        from convert.serializers import FORMAT_PHP_EXPORT

        src = """<?php

return [
    ['code' => 'AF', 'name' => 'Africa'],
    ['code' => 'AS', 'name' => 'Asia'],
];
"""
        data = php_export_parser.parse(src)
        self.assertEqual(
            data,
            [
                {"code": "AF", "name": "Africa"},
                {"code": "AS", "name": "Asia"},
            ],
        )
        raw = src.encode("utf-8")
        self.assertEqual(infer_format(raw, src, ".php"), FORMAT_PHP_EXPORT)

    def test_typescript_round_trip(self) -> None:
        data = {"n": 42, "ok": True}
        text = serialize_typescript(data, export_name="cfg")
        from convert.parsers import typescript_parser

        self.assertEqual(typescript_parser.parse(text), data)

    def test_javascript_parser_matches_json(self) -> None:
        from convert.parsers import javascript_parser, json_parser

        t = '[1, {"a": "b"}]'
        self.assertEqual(javascript_parser.parse(t), json_parser.parse(t))


class TestPipelineNewFormats(unittest.TestCase):
    def test_python_input_to_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            inp = Path(d) / "x.txt"
            out = Path(d) / "y.yaml"
            inp.write_text("{'a': 1}", encoding="utf-8")
            convert_file(inp, out, "yaml", from_format="python")
            body = out.read_text(encoding="utf-8")
            self.assertIn("a:", body)

    def test_typescript_export_name(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            inp = Path(d) / "x.json"
            out = Path(d) / "t.ts"
            inp.write_text("[1]", encoding="utf-8")
            convert_file(
                inp,
                out,
                "typescript",
                typescript_export_name="rows",
            )
            self.assertIn("export const rows = ", out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
