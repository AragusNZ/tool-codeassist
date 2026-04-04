"""Canonical model → TypeScript `export const … = … as const` (JSON data, typed as const)."""

from __future__ import annotations

import json
import re

_TS_IDENT = re.compile(r"^[A-Za-z_$][\w$]*$")


def serialize(data: object, *, export_name: str = "data") -> str:
    if not _TS_IDENT.match(export_name):
        raise ValueError("typescript export name must match [A-Za-z_$][\\w$]*")
    j = json.dumps(data, indent=2, ensure_ascii=False)
    return f"export const {export_name} = {j} as const;\n"
