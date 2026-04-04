"""Parse file contents into JSON-like Python structures."""

from convert.detect import FORMAT_CSV, FORMAT_JSON, FORMAT_PHP_SERIALIZE

from . import csv_parser, json_parser, php_serialize_parser

PARSERS = {
    FORMAT_JSON: json_parser.parse,
    FORMAT_CSV: csv_parser.parse,
    FORMAT_PHP_SERIALIZE: php_serialize_parser.parse,
}

__all__ = ["PARSERS", "FORMAT_JSON", "FORMAT_CSV", "FORMAT_PHP_SERIALIZE"]
