"""Canonical model → Ruby hash/array literal syntax."""

from __future__ import annotations


def _esc_double(s: str) -> str:
    return (
        '"'
        + s.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        + '"'
    )


def _emit(val: object, indent: int) -> str:
    pad = "  " * indent
    if val is None:
        return "nil"
    if val is True:
        return "true"
    if val is False:
        return "false"
    if isinstance(val, int) and not isinstance(val, bool):
        return str(int(val))
    if isinstance(val, float):
        if val != val or val in (float("inf"), float("-inf")):
            raise ValueError("cannot export NaN/inf to Ruby literal")
        return repr(val)
    if isinstance(val, str):
        return _esc_double(val)
    if isinstance(val, list):
        if not val:
            return "[]"
        lines = ["["]
        for item in val:
            lines.append(pad + "  " + _emit(item, indent + 1) + ",")
        lines.append(pad + "]")
        return "\n".join(lines)
    if isinstance(val, dict):
        if not val:
            return "{}"
        lines = ["{"]
        for k, v in val.items():
            if not isinstance(k, str):
                raise ValueError("ruby literal export requires string keys")
            lines.append(
                pad + "  " + _esc_double(k) + " => " + _emit(v, indent + 1) + ","
            )
        lines.append(pad + "}")
        return "\n".join(lines)
    raise TypeError(f"unsupported type {type(val).__name__}")


def serialize(data: object) -> str:
    return _emit(data, 0) + "\n"
