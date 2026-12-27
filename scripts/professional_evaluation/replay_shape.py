# Implements: work-contracts/WC-228-dma-intelligence-engineering.md (Direction 22858 B: replay of recorded decisions through the bounded normaliser)
# Constitutional basis: C-059 (Implementation Traceability)
"""Replays the recorded reasoner decisions that the closed schema refused (PROPOSAL_SHAPE) through the production parser, with and without the bounded
normalisation, as the port does (the optional `ownerPoints` and `needsExpertise` keys are removed first). Offline; no model is called, nothing is changed.

Usage: replay_shape.py OUTPUT.json LOG.jsonl [LOG.jsonl ...]"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT / "src/professional-runtime", ROOT / "src/shared"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

import trial_planner as planner  # noqa: E402


def decode(raw: str) -> dict[str, Any] | None:
    text = re.sub(r"^```(?:json)?", "", raw.strip()).strip().rstrip("`").strip()
    try:
        value = json.loads(text)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def main(argv: list[str]) -> int:
    out, paths = Path(argv[0]), [Path(item) for item in argv[1:]]
    report: dict[str, Any] = {"files": {}, "decisions": []}
    for path in paths:
        counts = {"decisionsReplayed": 0, "refusedBefore": 0, "refusedAfter": 0, "nowAccepted": 0, "stillRefused": 0}
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            for turn in row.get("turnLog", ()):
                for call in turn.get("calls", ()):
                    if call.get("kind") != "reasoning":
                        continue
                    decision = decode(call.get("rawFull") or call.get("raw") or "")
                    if decision is None:
                        continue
                    decision.pop("ownerPoints", None)
                    decision.pop("needsExpertise", None)
                    counts["decisionsReplayed"] += 1
                    fixed, notes = planner.normalise_v2(decision)
                    after = planner.parse_proposal(fixed, schema=2)[1]
                    # what the refusal was before Direction 22858: the same normalisation without the two new transformations
                    earlier = dict(fixed)
                    if "SCHEMA_VERSION_ASSUMED" in notes:
                        earlier.pop("schemaVersion", None)
                    if "CANDIDATE_SKILLS_NORMALISED" in notes:
                        earlier["candidateSkills"] = decision["candidateSkills"]
                    before = planner.parse_proposal(earlier, schema=2)[1]
                    counts["refusedBefore"] += bool(before)
                    counts["refusedAfter"] += bool(after)
                    if before and not after:
                        counts["nowAccepted"] += 1
                        report["decisions"].append(
                            {
                                "file": path.name,
                                "scenario": row.get("scenarioId"),
                                "seed": row.get("seed"),
                                "turn": turn.get("turn"),
                                "notes": notes,
                            }
                        )
                    elif before and after:
                        counts["stillRefused"] += 1
        report["files"][path.name] = counts
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["files"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
