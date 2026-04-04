"""PHP serialize (byte-accurate) → canonical model."""

from __future__ import annotations

from pathlib import Path

from convert.php_serialize_codec import loads_bytes


def parse(text: str, path: Path | None = None) -> object:
    if path is not None:
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            raw = raw[3:]
        return loads_bytes(raw.strip())
    return loads_bytes(text.encode("latin-1"))
