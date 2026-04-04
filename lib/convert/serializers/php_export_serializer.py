"""Canonical model → PHP array() / scalar literals (var_export-like, not arbitrary PHP)."""

from __future__ import annotations


def _esc_single(s: str) -> str:
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _emit(val: object, indent: int) -> str:
    pad = "  " * indent
    if val is None:
        return "NULL"
    if val is True:
        return "true"
    if val is False:
        return "false"
    if isinstance(val, int) and not isinstance(val, bool):
        return str(int(val))
    if isinstance(val, float):
        if val != val or val in (float("inf"), float("-inf")):
            raise ValueError("cannot export NaN/inf to PHP")
        return repr(val)
    if isinstance(val, str):
        return _esc_single(val)
    if isinstance(val, list):
        if not val:
            return "array (\n" + pad + ")"
        lines = ["array ("]
        for item in val:
            lines.append(pad + "  " + _emit(item, indent + 1) + ",")
        lines.append(pad + ")")
        return "\n".join(lines)
    if isinstance(val, dict):
        if not val:
            return "array (\n" + pad + ")"
        lines = ["array ("]
        for k, v in val.items():
            if not isinstance(k, str):
                raise ValueError("php_export requires string keys")
            lines.append(
                pad + "  " + _esc_single(k) + " => " + _emit(v, indent + 1) + ","
            )
        lines.append(pad + ")")
        return "\n".join(lines)
    raise TypeError(f"unsupported type {type(val).__name__}")


def serialize(data: object) -> str:
    return "<?php\nreturn " + _emit(data, 0) + ";\n"
