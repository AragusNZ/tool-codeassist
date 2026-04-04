"""Parse file contents into JSON-like Python structures."""

from convert.serializers import (
    FORMAT_CSV,
    FORMAT_JAVASCRIPT,
    FORMAT_JSON,
    FORMAT_PHP_EXPORT,
    FORMAT_PHP_SERIALIZE,
    FORMAT_PYTHON,
    FORMAT_RUBY,
    FORMAT_TYPESCRIPT,
    FORMAT_YAML,
)

from . import (
    csv_parser,
    javascript_parser,
    json_parser,
    php_export_parser,
    php_serialize_parser,
    python_literal_parser,
    ruby_parser,
    typescript_parser,
    yaml_subset_parser,
)

PARSERS = {
    FORMAT_JSON: json_parser.parse,
    FORMAT_JAVASCRIPT: javascript_parser.parse,
    FORMAT_CSV: csv_parser.parse,
    FORMAT_PHP_SERIALIZE: php_serialize_parser.parse,
    FORMAT_PHP_EXPORT: php_export_parser.parse,
    FORMAT_PYTHON: python_literal_parser.parse,
    FORMAT_RUBY: ruby_parser.parse,
    FORMAT_YAML: yaml_subset_parser.parse,
    FORMAT_TYPESCRIPT: typescript_parser.parse,
}

INPUT_FORMAT_CHOICES: tuple[str, ...] = tuple(PARSERS.keys())

__all__ = [
    "INPUT_FORMAT_CHOICES",
    "PARSERS",
    "FORMAT_CSV",
    "FORMAT_JSON",
    "FORMAT_JAVASCRIPT",
    "FORMAT_PHP_EXPORT",
    "FORMAT_PHP_SERIALIZE",
    "FORMAT_PYTHON",
    "FORMAT_RUBY",
    "FORMAT_TYPESCRIPT",
    "FORMAT_YAML",
]
