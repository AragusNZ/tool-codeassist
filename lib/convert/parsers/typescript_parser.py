"""TypeScript ``export const x = … as const`` (JSON body) → canonical model."""

from __future__ import annotations

import json
import re
from pathlib import Path

_PREFIX = re.compile(r"\A\s*export\s+const\s+[A-Za-z_$][\w$]*\s*=", re.DOTALL)


def parse(text: str, path: Path | None = None) -> object:
    t = text.strip()
    if not t:
        raise ValueError("empty typescript input")
    m = _PREFIX.match(t)
    if not m:
        raise ValueError("expected export const <name> = …")
    rest = t[m.end() :].strip()
    rest = rest.removesuffix(";").strip()
    if rest.endswith("as const"):
        rest = rest[: -len("as const")].strip()
    return json.loads(rest)
