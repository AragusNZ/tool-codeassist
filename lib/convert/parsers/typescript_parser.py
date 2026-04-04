"""TypeScript ``export const x = … as const`` / ``export default …`` (JSON body) → canonical model."""

from __future__ import annotations

import json
import re
from pathlib import Path

from convert.text_normalize import normalize_parse_text

# Body must be JSON (not unquoted TS object literal keys).
_TS_PREFIX = re.compile(
    r"\A\s*export\s+(?:const\s+[A-Za-z_$][\w$]*\s*=|default\s+)",
    re.IGNORECASE | re.DOTALL,
)
_AS_CONST_SUFFIX = re.compile(r"\s+as\s+const\s*\Z", re.IGNORECASE)


def parse(text: str, path: Path | None = None) -> object:
    t = normalize_parse_text(text)
    if not t:
        raise ValueError("empty typescript input")
    m = _TS_PREFIX.match(t)
    if not m:
        raise ValueError(
            "expected export const <name> = … or export default … (JSON value)"
        )
    rest = t[m.end() :].strip()
    rest = rest.removesuffix(";").strip()
    while rest.endswith(";"):
        rest = rest.removesuffix(";").strip()
    rest = _AS_CONST_SUFFIX.sub("", rest).strip()
    return json.loads(rest)
