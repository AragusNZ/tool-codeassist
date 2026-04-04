"""Canonical model → PHP serialize string."""

from __future__ import annotations

from convert.php_serialize_codec import dumps


def serialize(data: object) -> str:
    return dumps(data) + "\n"
