# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P2.6 (WC229-R044): one authoritative source of media capability availability
# Constitutional basis: C-059 (Implementation Traceability)
"""Generates the pre-hire disclosure block of the Business Platform catalogue projection from the media targets declaration, so the two never disagree.

Authority: `src/ai-runtime/media/media-targets.v1.json`. Every target that declares a `disclosure` and has no executor appears in the projection's `capabilityAvailability`, keyed to the
executor it would need. The projection's block is derived: `--write` regenerates it, `--check` fails when it differs."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
TARGETS = ROOT / "src/ai-runtime/media/media-targets.v1.json"
PROJECTION = ROOT / "src/digital-marketing-agent/integration/business-platform/digital-marketing-local-service.v1.json"


def derived() -> list[dict[str, Any]]:
    targets = json.loads(TARGETS.read_text(encoding="utf-8"))["targets"]
    return [
        {
            "capability": target["disclosure"]["capability"],
            "label": target["disclosure"]["label"],
            "executor": target["kind"],
            "whatExistsToday": target["disclosure"]["whatExistsToday"],
        }
        for target in targets
        if target.get("disclosure") and not target.get("executor")
    ]


def main(mode: str) -> int:
    projection = json.loads(PROJECTION.read_text(encoding="utf-8"))
    wanted = derived()
    if projection.get("capabilityAvailability") == wanted:
        return 0
    if mode == "--write":
        rebuilt: dict[str, Any] = {}
        for key, value in projection.items():
            if key == "capabilityAvailability":
                continue
            if key == "limitations":
                rebuilt["capabilityAvailability"] = wanted
            rebuilt[key] = value
        rebuilt.setdefault("capabilityAvailability", wanted)
        PROJECTION.write_text(json.dumps(rebuilt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return 0
    print("capabilityAvailability differs from the media targets declaration; run --write", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "--check"))
