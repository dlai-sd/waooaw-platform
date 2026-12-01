#!/usr/bin/env python3
"""Prints the canonical admission content digest of an agent admission JSON file.

The Business Platform records `AgentAdmissionCanonicalizer.Digest(content)` for an admitted package and the agent adapter
must expect exactly that value (WC188-R011). This mirrors that canonical form for the value types an admission package
uses (objects, arrays, strings, integers, booleans, null): keys sorted by UTF-16 code unit, no whitespace, strings
escaped as the platform escapes them. Floats are refused so a package can never silently disagree with the platform.

    python3 scripts/dma_admission_digest.py src/digital-marketing-agent/tests/fixtures/agent-admission/digital-marketing-local-service-v1.0.0.json
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any


def _sort_key(name: str) -> bytes:
    return name.encode("utf-16-be")


def canonicalize(value: Any) -> str:
    if isinstance(value, dict):
        members = ",".join(
            f"{json.dumps(name, ensure_ascii=False)}:{canonicalize(value[name])}" for name in sorted(value, key=_sort_key)
        )
        return "{" + members + "}"
    if isinstance(value, list):
        return "[" + ",".join(canonicalize(item) for item in value) + "]"
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    raise ValueError("Admission content may only hold strings, integers, booleans, null, arrays and objects")


def digest(path: Path) -> str:
    content = json.loads(path.read_text(encoding="utf-8"))
    return "sha256:" + hashlib.sha256(canonicalize(content).encode("utf-8")).hexdigest()


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: dma_admission_digest.py <admission-json-file>", file=sys.stderr)
        return 2
    print(digest(Path(argv[1])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
