"""Ruby literal subset (our serializer: nil/true/false, strings, lists, hashes) → canonical model."""

from __future__ import annotations

from pathlib import Path

from convert.text_normalize import normalize_parse_text


class RubyParseError(ValueError):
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
            raise RubyParseError(f"expected {ch!r} at {self.i}")
        self.i += 1

    def try_take(self, ch: str) -> bool:
        self.skip_ws()
        if self.i < self.n and self.s[self.i] == ch:
            self.i += 1
            return True
        return False

    def try_consume(self, word: str) -> bool:
        self.skip_ws()
        if self.s[self.i :].startswith(word):
            self.i += len(word)
            return True
        return False

    def read_string(self) -> str:
        self.skip_ws()
        if self.i >= self.n or self.s[self.i] != '"':
            raise RubyParseError("expected double-quoted string")
        self.i += 1
        out: list[str] = []
        while self.i < self.n:
            c = self.s[self.i]
            if c == "\\":
                self.i += 1
                if self.i >= self.n:
                    raise RubyParseError("escape at end of string")
                e = self.s[self.i]
                self.i += 1
                if e == "n":
                    out.append("\n")
                elif e == "r":
                    out.append("\r")
                elif e == "t":
                    out.append("\t")
                elif e == "\\":
                    out.append("\\")
                elif e == '"':
                    out.append('"')
                else:
                    out.append(e)
            elif c == '"':
                self.i += 1
                return "".join(out)
            else:
                out.append(c)
                self.i += 1
        raise RubyParseError("unterminated string")

    def read_single_quoted(self) -> str:
        self.skip_ws()
        if self.i >= self.n or self.s[self.i] != "'":
            raise RubyParseError("expected single-quoted string")
        self.i += 1
        out: list[str] = []
        while self.i < self.n:
            c = self.s[self.i]
            if c == "\\":
                self.i += 1
                if self.i >= self.n:
                    raise RubyParseError("escape at end of string")
                e = self.s[self.i]
                self.i += 1
                if e == "\\":
                    out.append("\\")
                elif e == "'":
                    out.append("'")
                else:
                    out.append("\\")
                    out.append(e)
            elif c == "'":
                self.i += 1
                return "".join(out)
            else:
                out.append(c)
                self.i += 1
        raise RubyParseError("unterminated string")

    def read_identifier(self) -> str:
        self.skip_ws()
        if self.i >= self.n or not (self.s[self.i].isalpha() or self.s[self.i] == "_"):
            raise RubyParseError("expected identifier")
        start = self.i
        self.i += 1
        while self.i < self.n and (self.s[self.i].isalnum() or self.s[self.i] == "_"):
            self.i += 1
        return self.s[start : self.i]

    def read_hash_key(self) -> str:
        self.skip_ws()
        if self.i >= self.n:
            raise RubyParseError("expected hash key")
        if self.s[self.i] == ":":
            self.i += 1
            if self.peek() == '"':
                return self.read_string()
            if self.peek() == "'":
                return self.read_single_quoted()
            return self.read_identifier()
        if self.peek() == '"':
            return self.read_string()
        if self.peek() == "'":
            return self.read_single_quoted()
        raise RubyParseError("expected hash key")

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
            raise RubyParseError("expected number")
        chunk = self.s[start : self.i]
        return float(chunk) if "." in chunk else int(chunk)


def _kw(rest: str, kw: str) -> bool:
    if not rest.startswith(kw):
        return False
    if len(rest) == len(kw):
        return True
    nxt = rest[len(kw)]
    return nxt in ",}] \t\n\r" or not (nxt.isalnum() or nxt == "_")


def _parse_value(sc: _Scanner) -> object:
    sc.skip_ws()
    if sc.i >= sc.n:
        raise RubyParseError("unexpected end")
    rest = sc.s[sc.i :]
    if _kw(rest, "nil"):
        sc.i += 3
        return None
    if _kw(rest, "true"):
        sc.i += 4
        return True
    if _kw(rest, "false"):
        sc.i += 5
        return False
    if sc.peek() == '"':
        return sc.read_string()
    if sc.peek() == "'":
        return sc.read_single_quoted()
    if sc.peek() in "[{":
        if sc.peek() == "[":
            return _parse_list(sc)
        return _parse_hash(sc)
    if sc.peek().isdigit() or (
        sc.peek() in "+-" and sc.i + 1 < sc.n and sc.s[sc.i + 1].isdigit()
    ):
        return sc.read_number()
    raise RubyParseError(f"unexpected at {sc.i}: {rest[:30]!r}")


def _parse_list(sc: _Scanner) -> list[object]:
    sc.take("[")
    sc.skip_ws()
    if sc.try_take("]"):
        return []
    out: list[object] = []
    while True:
        out.append(_parse_value(sc))
        sc.skip_ws()
        if sc.try_take(","):
            sc.skip_ws()
            if sc.try_take("]"):
                return out
            continue
        sc.take("]")
        return out


def _parse_hash(sc: _Scanner) -> dict[str, object]:
    sc.take("{")
    sc.skip_ws()
    if sc.try_take("}"):
        return {}
    out: dict[str, object] = {}
    while True:
        k = sc.read_hash_key()
        sc.skip_ws()
        if not sc.try_consume("=>"):
            raise RubyParseError("expected =>")
        out[k] = _parse_value(sc)
        sc.skip_ws()
        if sc.try_take(","):
            sc.skip_ws()
            if sc.try_take("}"):
                return out
            continue
        sc.take("}")
        return out


def parse(text: str, path: Path | None = None) -> object:
    t = normalize_parse_text(text)
    if not t:
        raise ValueError("empty ruby input")
    sc = _Scanner(t)
    val = _parse_value(sc)
    sc.skip_ws()
    if sc.i < sc.n:
        raise RubyParseError(f"trailing junk at {sc.i}")
    return val
