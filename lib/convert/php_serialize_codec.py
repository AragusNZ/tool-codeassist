"""
Minimal PHP serialize / unserialize for scalars, lists, and string-keyed dicts.

Supports: None, bool, int, float, str, list, dict (str keys for associative).
Parse path is byte-accurate for ``s:N:"..."`` lengths (N = byte length of UTF-8).

Parsing applies limits (payload size, nesting depth, array pair count) so hostile
inputs cannot exhaust memory or CPU; adjust via ``ParseLimits`` when calling
``loads_bytes`` / ``loads``.
"""

from __future__ import annotations

import dataclasses
import re
from typing import Any

JsonLike = None | bool | int | float | str | list | dict


class PhpSerializeError(ValueError):
    pass


@dataclasses.dataclass(frozen=True)
class ParseLimits:
    """Bounds for ``loads`` / ``loads_bytes`` (untrusted-input hardening)."""

    max_bytes: int = 4 * 1024 * 1024
    max_nesting_depth: int = 64
    max_pairs_per_array: int = 100_000


def _read_int(data: bytes, pos: int) -> tuple[int, int]:
    m = re.match(rb"(-?\d+);", data[pos:])
    if not m:
        raise PhpSerializeError(f"expected integer at {pos}")
    return int(m.group(1)), pos + m.end()


def _read_string(data: bytes, pos: int, limits: ParseLimits) -> tuple[str, int]:
    m = re.match(rb"(\d+):\"", data[pos:])
    if not m:
        raise PhpSerializeError(f"expected string length at {pos}")
    n = int(m.group(1))
    if n > limits.max_bytes:
        raise PhpSerializeError("string length exceeds parse limit")
    start = pos + m.end()
    end = start + n
    if end + 2 > len(data) or data[end : end + 2] != b'";':
        raise PhpSerializeError("unterminated string in serialize payload")
    raw = data[start:end]
    try:
        return raw.decode("utf-8"), end + 2
    except UnicodeDecodeError as exc:
        raise PhpSerializeError("string is not valid UTF-8") from exc


def _read_value(
    data: bytes, pos: int, depth: int, limits: ParseLimits
) -> tuple[Any, int]:
    if depth > limits.max_nesting_depth:
        raise PhpSerializeError("nesting too deep")
    if pos >= len(data):
        raise PhpSerializeError("unexpected end of data")
    tag = data[pos : pos + 1]
    if tag == b"N":
        if data[pos : pos + 2] != b"N;":
            raise PhpSerializeError("expected N;")
        return None, pos + 2
    if tag == b"b":
        m = re.match(rb"b:([01]);", data[pos:])
        if not m:
            raise PhpSerializeError("expected b:0; or b:1;")
        return m.group(1) == b"1", pos + m.end()
    if tag == b"i":
        m = re.match(rb"i:(-?\d+);", data[pos:])
        if not m:
            raise PhpSerializeError("expected i:…;")
        return int(m.group(1)), pos + m.end()
    if tag == b"d":
        m = re.match(rb"d:(-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?);", data[pos:])
        if not m:
            raise PhpSerializeError("expected d:…;")
        return float(m.group(1)), pos + m.end()
    if tag == b"s":
        return _read_string(data, pos + 2, limits)
    if tag == b"a":
        m = re.match(rb"a:(\d+):\{", data[pos:])
        if not m:
            raise PhpSerializeError("expected a:…:{")
        count = int(m.group(1))
        if count > limits.max_pairs_per_array:
            raise PhpSerializeError("array too large")
        inner = depth + 1
        if inner > limits.max_nesting_depth:
            raise PhpSerializeError("nesting too deep")
        cur = pos + m.end()
        pairs: list[tuple[Any, Any]] = []
        for _ in range(count):
            k, cur = _read_value(data, cur, inner, limits)
            v, cur = _read_value(data, cur, inner, limits)
            pairs.append((k, v))
        if cur >= len(data) or data[cur : cur + 1] != b"}":
            raise PhpSerializeError("expected } after array")
        cur += 1
        if pairs and all(isinstance(k, int) for k, _ in pairs):
            keys = [k for k, _ in pairs]
            if keys == list(range(len(keys))):
                return [v for _, v in pairs], cur
        out: dict[str, Any] = {}
        for k, v in pairs:
            if isinstance(k, int):
                out[str(k)] = v
            elif isinstance(k, str):
                out[k] = v
            else:
                raise PhpSerializeError("array keys must be int or string")
        return out, cur
    raise PhpSerializeError(f"unsupported type tag {tag!r} at {pos}")


def loads_bytes(data: bytes, *, limits: ParseLimits | None = None) -> JsonLike:
    lim = limits or ParseLimits()
    text = data.strip()
    if not text:
        raise PhpSerializeError("empty input")
    if len(text) > lim.max_bytes:
        raise PhpSerializeError("serialize payload too large")
    val, pos = _read_value(text, 0, 0, lim)
    rest = text[pos:].strip()
    if rest:
        raise PhpSerializeError("trailing data after serialized value")
    return val


def loads(data: str, *, limits: ParseLimits | None = None) -> JsonLike:
    """Parse PHP serialize from a string (latin-1 safe byte mapping)."""
    return loads_bytes(data.encode("latin-1"), limits=limits)


def dumps(obj: Any) -> str:
    """Emit PHP serialize as a string (UTF-8 file safe; binary segments as latin-1 chars)."""
    b = _dumps_bytes(obj)
    return b.decode("latin-1")


def _dumps_bytes(obj: Any) -> bytes:
    if obj is None:
        return b"N;"
    if obj is True:
        return b"b:1;"
    if obj is False:
        return b"b:0;"
    if isinstance(obj, int) and not isinstance(obj, bool):
        return f"i:{int(obj)};".encode("ascii")
    if isinstance(obj, float):
        if obj != obj or obj in (float("inf"), float("-inf")):
            raise PhpSerializeError("cannot serialize NaN/inf")
        s = repr(obj)
        return f"d:{s};".encode("ascii")
    if isinstance(obj, str):
        body = obj.encode("utf-8")
        return b's:%d:"' % len(body) + body + b'";'
    if isinstance(obj, list):
        parts = []
        for i, v in enumerate(obj):
            parts.append(f"i:{i};".encode("ascii"))
            parts.append(_dumps_bytes(v))
        inner = b"".join(parts)
        return b"a:%d:{" % len(obj) + inner + b"}"
    if isinstance(obj, dict):
        parts = []
        for k, v in obj.items():
            if not isinstance(k, str):
                raise PhpSerializeError(
                    "dict keys must be str for PHP serialize export"
                )
            parts.append(_dumps_bytes(k))
            parts.append(_dumps_bytes(v))
        inner = b"".join(parts)
        return b"a:%d:{" % len(obj) + inner + b"}"
    raise PhpSerializeError(f"unsupported type {type(obj).__name__}")
