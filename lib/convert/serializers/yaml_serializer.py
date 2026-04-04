"""Canonical model → YAML subset (scalars, sequences, mappings; no tags, anchors, or dates).

Plain scalars are used when unambiguous; ambiguous strings are quoted.
Multiline strings use the `|-` block style.
"""

from __future__ import annotations

import re

_PLAIN_UNSAFE = re.compile(
    r"^(~|null|Null|NULL|true|True|TRUE|false|False|FALSE|yes|Yes|YES|no|No|NO|on|On|ON|off|Off|OFF)$"
)


def _scalar_needs_quote(s: str) -> bool:
    if not s:
        return True
    if _PLAIN_UNSAFE.match(s):
        return True
    if s.startswith(" ") or s.endswith(" "):
        return True
    if any(c in s for c in "#:@`[]{},*&!|>'\"%\\"):
        return True
    if "\n" in s or "\r" in s:
        return True
    try:
        float(s)
        return True
    except ValueError:
        pass
    return bool(re.match(r"^-?\d+$", s))


def _emit_string(s: str, base_indent: int) -> str:
    pad = "  " * base_indent
    if "\n" in s or "\r" in s:
        body = s.replace("\r\n", "\n").replace("\r", "\n")
        lines = ["|-"]
        for line in body.split("\n"):
            lines.append(pad + "  " + line)
        return "\n".join(lines)
    if _scalar_needs_quote(s):
        esc = s.replace("\\", "\\\\").replace('"', '\\"')
        return '"' + esc + '"'
    return s


def _emit_scalar(val: object, base_indent: int) -> str:
    if val is None:
        return "null"
    if val is True:
        return "true"
    if val is False:
        return "false"
    if isinstance(val, int) and not isinstance(val, bool):
        return str(int(val))
    if isinstance(val, float):
        if val != val or val in (float("inf"), float("-inf")):
            raise ValueError("cannot export NaN/inf to YAML subset")
        return repr(val)
    if isinstance(val, str):
        return _emit_string(val, base_indent)
    raise TypeError(f"expected scalar, got {type(val).__name__}")


def _is_scalar(val: object) -> bool:
    return (
        val is None
        or val is True
        or val is False
        or (isinstance(val, int) and not isinstance(val, bool))
        or isinstance(val, float)
        or isinstance(val, str)
    )


def _mapping_key(k: str) -> str:
    if not isinstance(k, str):
        raise ValueError("yaml subset export requires string keys")
    if _scalar_needs_quote(k) or "\n" in k:
        esc = k.replace("\\", "\\\\").replace('"', '\\"')
        return '"' + esc + '"'
    return k


def _emit_mapping_lines(d: dict[str, object], indent: int) -> list[str]:
    pad = "  " * indent
    lines: list[str] = []
    for k, v in d.items():
        ks = _mapping_key(k)
        if _is_scalar(v):
            lines.append(pad + ks + ": " + _emit_scalar(v, indent + 1))
        else:
            lines.append(pad + ks + ":")
            lines.extend(_emit_nested_lines(v, indent + 1).split("\n"))
    return lines


def _emit_nested_lines(val: object, indent: int) -> str:
    return _emit(val, indent)


def _emit(val: object, indent: int) -> str:
    pad = "  " * indent
    if _is_scalar(val):
        return pad + _emit_scalar(val, indent)
    if isinstance(val, list):
        if not val:
            return pad + "[]"
        lines: list[str] = []
        for item in val:
            if _is_scalar(item):
                lines.append(pad + "- " + _emit_scalar(item, indent + 1))
            elif isinstance(item, dict):
                if not item:
                    lines.append(pad + "- {}")
                else:
                    (k0, v0), *rest = list(item.items())
                    k0s = _mapping_key(k0)
                    if _is_scalar(v0):
                        lines.append(
                            pad + "- " + k0s + ": " + _emit_scalar(v0, indent + 2)
                        )
                    else:
                        lines.append(pad + "- " + k0s + ":")
                        for nl in _emit_nested_lines(v0, indent + 2).split("\n"):
                            if nl:
                                lines.append(nl)
                    for k2, v2 in rest:
                        ks2 = _mapping_key(k2)
                        if _is_scalar(v2):
                            lines.append(
                                pad + "  " + ks2 + ": " + _emit_scalar(v2, indent + 2)
                            )
                        else:
                            lines.append(pad + "  " + ks2 + ":")
                            for nl in _emit_nested_lines(v2, indent + 3).split("\n"):
                                if nl:
                                    lines.append(nl)
            elif isinstance(item, list):
                lines.append(pad + "-")
                for nl in _emit_nested_lines(item, indent + 2).split("\n"):
                    if nl:
                        lines.append(nl)
            else:
                raise TypeError(f"unsupported type {type(item).__name__}")
        return "\n".join(lines)
    if isinstance(val, dict):
        if not val:
            return pad + "{}"
        return "\n".join(_emit_mapping_lines(val, indent))
    raise TypeError(f"unsupported type {type(val).__name__}")


def serialize(data: object) -> str:
    return _emit(data, 0) + "\n"
