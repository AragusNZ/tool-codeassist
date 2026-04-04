"""Canonical model → text formats."""

from . import (
    csv_serializer,
    javascript_serializer,
    json_serializer,
    php_export_serializer,
    php_serialize_serializer,
)

FORMAT_JSON = "json"
FORMAT_CSV = "csv"
FORMAT_JAVASCRIPT = "javascript"
FORMAT_PHP_SERIALIZE = "php_serialize"
FORMAT_PHP_EXPORT = "php_export"

SERIALIZERS = {
    FORMAT_JSON: json_serializer.serialize,
    FORMAT_CSV: csv_serializer.serialize,
    FORMAT_JAVASCRIPT: javascript_serializer.serialize,
    FORMAT_PHP_SERIALIZE: php_serialize_serializer.serialize,
    FORMAT_PHP_EXPORT: php_export_serializer.serialize,
}

OUTPUT_FORMATS: tuple[str, ...] = tuple(SERIALIZERS.keys())

__all__ = ["SERIALIZERS", "OUTPUT_FORMATS"]
