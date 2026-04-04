"""YAML subset (output of ``yaml_serializer``) → canonical model."""

from __future__ import annotations

import json
from pathlib import Path


class YamlSubsetParseError(ValueError):
    pass


def _line_indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _parse_scalar(s: str) -> object:
    t = s.strip()
    if not t:
        raise YamlSubsetParseError("empty scalar")
    if t == "null":
        return None
    if t == "true":
        return True
    if t == "false":
        return False
    if (t.startswith('"') and t.endswith('"')) or (
        t.startswith("'") and t.endswith("'")
    ):
        return json.loads(t)
    try:
        if "." in t or "e" in t.lower():
            return float(t)
        return int(t)
    except ValueError:
        return t


def _parse_mapping_key(key: str) -> str:
    k = key.strip()
    if k.startswith('"') and k.endswith('"'):
        return str(json.loads(k))
    return k


def _is_doc_start_line(stripped: str) -> bool:
    return stripped == "---"


def _is_doc_end_line(stripped: str) -> bool:
    return stripped == "..."


class _Doc:
    def __init__(self, lines: list[str]) -> None:
        self.lines = lines
        self.n = len(lines)
        self.i = 0

    def skip_empty(self) -> None:
        while self.i < self.n and not self.lines[self.i].strip():
            self.i += 1

    def peek_indent(self) -> int | None:
        self.skip_empty()
        if self.i >= self.n:
            return None
        return _line_indent(self.lines[self.i])

    def parse_block_scalar(self, content_indent: int) -> str:
        parts: list[str] = []
        while self.i < self.n:
            ind = _line_indent(self.lines[self.i])
            if ind < content_indent:
                break
            seg = self.lines[self.i][content_indent:]
            parts.append(seg)
            self.i += 1
        return "\n".join(parts)

    def parse_block_mapping(self, min_indent: int) -> dict[str, object]:
        d: dict[str, object] = {}
        while True:
            self.skip_empty()
            if self.i >= self.n:
                return d
            ind = _line_indent(self.lines[self.i])
            if ind < min_indent:
                return d
            if ind != min_indent:
                raise YamlSubsetParseError(
                    f"mapping expects indent {min_indent}, got {ind}"
                )
            raw = self.lines[self.i][ind:]
            if _is_doc_end_line(raw.strip()):
                self.i += 1
                return d
            if raw.startswith("-"):
                return d
            if ":" not in raw:
                raise YamlSubsetParseError(f"expected key: in {raw!r}")
            key_part, _, tail = raw.partition(":")
            key = _parse_mapping_key(key_part)
            tail = tail.strip()
            self.i += 1
            if tail in ("|-", "|"):
                ci = self.peek_indent()
                if ci is None:
                    d[key] = ""
                    continue
                body = self.parse_block_scalar(ci)
                if tail == "|" and body.endswith("\n"):
                    body = body[:-1]
                d[key] = body
            elif tail == "":
                ci = self.peek_indent()
                if ci is None or ci <= ind:
                    d[key] = None
                    continue
                nxt = self.lines[self.i][_line_indent(self.lines[self.i]) :]
                if nxt.startswith("-"):
                    d[key] = self.parse_block_sequence(ci)
                elif ":" in nxt:
                    d[key] = self.parse_block_mapping(ci)
                else:
                    raise YamlSubsetParseError(f"unexpected nested {nxt!r}")
            else:
                d[key] = _parse_scalar(tail)

    def parse_block_sequence(self, min_indent: int) -> list[object]:
        items: list[object] = []
        while True:
            self.skip_empty()
            if self.i >= self.n:
                return items
            ind = _line_indent(self.lines[self.i])
            if ind < min_indent:
                return items
            if ind != min_indent:
                raise YamlSubsetParseError(
                    f"sequence expects indent {min_indent}, got {ind}"
                )
            raw = self.lines[self.i][ind:]
            if not raw.startswith("-"):
                if _is_doc_end_line(raw.strip()):
                    self.i += 1
                return items
            rest = raw[1:].strip()
            self.i += 1
            if rest == "":
                ci = self.peek_indent()
                if ci is None:
                    items.append(None)
                    continue
                nxt = self.lines[self.i][_line_indent(self.lines[self.i]) :]
                if nxt.startswith("-"):
                    items.append(self.parse_block_sequence(ci))
                elif ":" in nxt:
                    items.append(self.parse_block_mapping(ci))
                else:
                    items.append(_parse_scalar(nxt))
                continue
            if rest in ("[]", "{}"):
                items.append([] if rest == "[]" else {})
                continue
            if ":" in rest:
                colon = rest.index(":")
                k0 = rest[:colon].strip()
                v0 = rest[colon + 1 :].strip()
                merge_indent = ind + 2
                if v0 != "":
                    item: dict[str, object] = {
                        _parse_mapping_key(k0): _parse_scalar(v0)
                    }
                    while self.peek_indent() == merge_indent:
                        l2 = self.lines[self.i]
                        ind2 = _line_indent(l2)
                        raw2 = l2[ind2:]
                        if ":" not in raw2:
                            raise YamlSubsetParseError(f"expected key in {raw2!r}")
                        kp, _, t2 = raw2.partition(":")
                        k2 = _parse_mapping_key(kp)
                        t2 = t2.strip()
                        self.i += 1
                        if t2 in ("|-", "|"):
                            ci2 = self.peek_indent()
                            if ci2 is None:
                                item[k2] = ""
                            else:
                                b2 = self.parse_block_scalar(ci2)
                                if t2 == "|" and b2.endswith("\n"):
                                    b2 = b2[:-1]
                                item[k2] = b2
                        elif t2 == "":
                            ci2 = self.peek_indent()
                            if ci2 is None or ci2 <= ind2:
                                item[k2] = None
                            else:
                                n2 = self.lines[self.i][
                                    _line_indent(self.lines[self.i]) :
                                ]
                                if n2.startswith("-"):
                                    item[k2] = self.parse_block_sequence(ci2)
                                elif ":" in n2:
                                    item[k2] = self.parse_block_mapping(ci2)
                                else:
                                    raise YamlSubsetParseError(f"bad nested {n2!r}")
                        else:
                            item[k2] = _parse_scalar(t2)
                    items.append(item)
                    continue
                ci = self.peek_indent()
                if ci is None:
                    items.append({_parse_mapping_key(k0): None})
                    continue
                nxt = self.lines[self.i][_line_indent(self.lines[self.i]) :]
                if nxt.startswith("-"):
                    nested = self.parse_block_sequence(ci)
                    items.append({_parse_mapping_key(k0): nested})
                elif ":" in nxt:
                    nested = self.parse_block_mapping(ci)
                    items.append({_parse_mapping_key(k0): nested})
                else:
                    raise YamlSubsetParseError(f"expected nested after {rest!r}")
                continue
            items.append(_parse_scalar(rest))
        return items

    def _consume_trailing_markers(self) -> None:
        while True:
            self.skip_empty()
            if self.i >= self.n:
                break
            indt = _line_indent(self.lines[self.i])
            tail = self.lines[self.i][indt:].strip()
            if _is_doc_end_line(tail) or _is_doc_start_line(tail):
                self.i += 1
                continue
            raise YamlSubsetParseError(f"trailing content after document: {tail!r}")

    def parse_document(self) -> object:
        while True:
            self.skip_empty()
            if self.i >= self.n:
                raise ValueError("empty yaml subset input")
            ind0 = _line_indent(self.lines[self.i])
            raw0 = self.lines[self.i][ind0:].strip()
            if _is_doc_start_line(raw0) or _is_doc_end_line(raw0):
                self.i += 1
                continue
            break
        ind0 = _line_indent(self.lines[self.i])
        raw0 = self.lines[self.i][ind0:].strip()
        if raw0 in ("[]", "{}"):
            self.i += 1
            result: object = [] if raw0 == "[]" else {}
            self._consume_trailing_markers()
            return result
        if self.lines[self.i][ind0:].lstrip().startswith("-"):
            result = self.parse_block_sequence(ind0)
            self._consume_trailing_markers()
            return result
        if ":" in self.lines[self.i][ind0:]:
            result = self.parse_block_mapping(ind0)
            self._consume_trailing_markers()
            return result
        raise YamlSubsetParseError(f"cannot parse root {raw0!r}")


def parse(text: str, path: Path | None = None) -> object:
    t = text.strip("\ufeff").strip()
    if not t:
        raise ValueError("empty yaml subset input")
    return _Doc(t.splitlines()).parse_document()
