"""PHP export subset (``<?php return array (...);`` or short ``[...]``) → canonical model."""

from __future__ import annotations

from pathlib import Path


class PhpExportParseError(ValueError):
    pass


class _Scanner:
    def __init__(self, s: str) -> None:
        self.s = s
        self.i = 0
        self.n = len(s)

    def skip_ws(self) -> None:
        while self.i < self.n and self.s[self.i] in " \t\n\r":
            self.i += 1

    def peek(self) -> str:
        self.skip_ws()
        return self.s[self.i] if self.i < self.n else ""

    def take(self, ch: str) -> None:
        self.skip_ws()
        if self.i >= self.n or self.s[self.i] != ch:
            raise PhpExportParseError(f"expected {ch!r} at {self.i}")
        self.i += 1

    def try_take(self, ch: str) -> bool:
        self.skip_ws()
        if self.i < self.n and self.s[self.i] == ch:
            self.i += 1
            return True
        return False

    def read_string(self) -> str:
        self.skip_ws()
        if self.i >= self.n or self.s[self.i] != "'":
            raise PhpExportParseError("expected single-quoted string")
        self.i += 1
        out: list[str] = []
        while self.i < self.n:
            c = self.s[self.i]
            if c == "\\":
                self.i += 1
                if self.i >= self.n:
                    raise PhpExportParseError("escape at end of string")
                out.append(self.s[self.i])
                self.i += 1
            elif c == "'":
                self.i += 1
                return "".join(out)
            else:
                out.append(c)
                self.i += 1
        raise PhpExportParseError("unterminated string")

    def read_number(self) -> int | float:
        self.skip_ws()
        start = self.i
        if self.i < self.n and self.s[self.i] in "+-":
            self.i += 1
        saw_digit = False
        while self.i < self.n and self.s[self.i].isdigit():
            saw_digit = True
            self.i += 1
        if self.i < self.n and self.s[self.i] == ".":
            self.i += 1
            while self.i < self.n and self.s[self.i].isdigit():
                saw_digit = True
                self.i += 1
        if not saw_digit:
            raise PhpExportParseError("expected number")
        chunk = self.s[start : self.i]
        return float(chunk) if "." in chunk else int(chunk)


def _kw(rest: str, kw: str) -> bool:
    if not rest.startswith(kw):
        return False
    if len(rest) == len(kw):
        return True
    nxt = rest[len(kw) : len(kw) + 1]
    return nxt in ",) \t\n\r" or not nxt.isalnum()


def _parse_value(sc: _Scanner) -> object:
    sc.skip_ws()
    if sc.i >= sc.n:
        raise PhpExportParseError("unexpected end")
    rest = sc.s[sc.i :]
    if sc.peek() == "[":
        return _parse_short_array(sc)
    if rest.startswith("array"):
        return _parse_array(sc)
    if _kw(rest, "NULL"):
        sc.i += 4
        return None
    if _kw(rest, "true"):
        sc.i += 4
        return True
    if _kw(rest, "false"):
        sc.i += 5
        return False
    if sc.peek() == "'":
        return sc.read_string()
    if sc.peek().isdigit() or (sc.peek() in "+-" and sc.i + 1 < sc.n and sc.s[sc.i + 1].isdigit()):
        return sc.read_number()
    raise PhpExportParseError(f"unexpected at {sc.i}: {rest[:30]!r}")


def _parse_list_after_open(sc: _Scanner, close: str) -> list[object]:
    out: list[object] = []
    while True:
        out.append(_parse_value(sc))
        sc.skip_ws()
        if sc.try_take(","):
            sc.skip_ws()
            if sc.try_take(close):
                return out
            continue
        sc.take(close)
        return out


def _parse_dict_after_first_key(sc: _Scanner, first_key: str, close: str) -> dict[str, object]:
    out: dict[str, object] = {first_key: _parse_value(sc)}
    while True:
        sc.skip_ws()
        if sc.try_take(","):
            sc.skip_ws()
            if sc.try_take(close):
                return out
            k = sc.read_string()
            sc.skip_ws()
            if not sc.s[sc.i :].startswith("=>"):
                raise PhpExportParseError("expected =>")
            sc.i += 2
            out[k] = _parse_value(sc)
            continue
        sc.take(close)
        return out


def _parse_short_array(sc: _Scanner) -> list[object] | dict[str, object]:
    sc.take("[")
    sc.skip_ws()
    if sc.try_take("]"):
        return []
    if sc.peek() == "'":
        saved = sc.i
        k = sc.read_string()
        sc.skip_ws()
        if sc.s[sc.i :].startswith("=>"):
            sc.i += 2
            return _parse_dict_after_first_key(sc, k, "]")
        sc.i = saved
    return _parse_list_after_open(sc, "]")


def _parse_array(sc: _Scanner) -> list[object] | dict[str, object]:
    sc.skip_ws()
    if not sc.s[sc.i :].startswith("array"):
        raise PhpExportParseError("expected array")
    sc.i += 5
    sc.take("(")
    sc.skip_ws()
    if sc.try_take(")"):
        return []
    if sc.peek() == "'":
        saved = sc.i
        k = sc.read_string()
        sc.skip_ws()
        if sc.s[sc.i :].startswith("=>"):
            sc.i += 2
            return _parse_dict_after_first_key(sc, k, ")")
        sc.i = saved
    return _parse_list_after_open(sc, ")")


def parse(text: str, path: Path | None = None) -> object:
    t = text.strip()
    if not t:
        raise ValueError("empty php export input")
    low = t.lower()
    if "<?php" in low:
        idx = low.index("<?php")
        t = t[idx + 5 :]
    t = t.strip()
    if t.lower().startswith("return"):
        t = t[6:].lstrip()
    t = t.rstrip().rstrip(";").strip()
    sc = _Scanner(t)
    val = _parse_value(sc)
    sc.skip_ws()
    if sc.i < sc.n:
        raise PhpExportParseError(f"trailing junk at {sc.i}")
    return val
