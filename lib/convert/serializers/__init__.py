"""Canonical model → text formats."""

from . import (
    csv_serializer,
    javascript_serializer,
    json_serializer,
    php_export_serializer,
    php_serialize_serializer,
    python_serializer,
    ruby_serializer,
    typescript_serializer,
    yaml_serializer,
)

FORMAT_JSON = "json"
FORMAT_CSV = "csv"
FORMAT_JAVASCRIPT = "javascript"
FORMAT_PHP_SERIALIZE = "php_serialize"
FORMAT_PHP_EXPORT = "php_export"
FORMAT_PYTHON = "python"
FORMAT_RUBY = "ruby"
FORMAT_YAML = "yaml"
FORMAT_TYPESCRIPT = "typescript"

SERIALIZERS = {
    FORMAT_JSON: json_serializer.serialize,
    FORMAT_CSV: csv_serializer.serialize,
    FORMAT_JAVASCRIPT: javascript_serializer.serialize,
    FORMAT_PHP_SERIALIZE: php_serialize_serializer.serialize,
    FORMAT_PHP_EXPORT: php_export_serializer.serialize,
    FORMAT_PYTHON: python_serializer.serialize,
    FORMAT_RUBY: ruby_serializer.serialize,
    FORMAT_YAML: yaml_serializer.serialize,
    FORMAT_TYPESCRIPT: typescript_serializer.serialize,
}

OUTPUT_FORMATS: tuple[str, ...] = tuple(SERIALIZERS.keys())

__all__ = [
    "FORMAT_TYPESCRIPT",
    "OUTPUT_FORMATS",
    "SERIALIZERS",
]
