# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.7 (WC229-R040: the 26 target capabilities of specification T6 declared in phases)
# Constitutional basis: C-059 (Implementation Traceability)
"""The target employed capability inventory (specification T6) as data, generated from the specification's own table.

The specification is the only source of the 26 rows (EC-01 to EC-26); nothing is added or reworded here. Each row becomes a record with its trigger, eligible actions,
output payload types, maximum autonomy, today's state and target phase, and a status: DECLARED when the row is in `employed-capabilities.v1.json` (the declaration
that joins the planner behind `intelligence.employedCapabilities`), PHASE_1_PENDING_DECLARATION when it is a phase 1 row whose skills exist and which enters the
declaration with its tests, and TARGET for a row that waits on a build or a decision, with the reason the specification itself gives. Autonomy A3 is never granted.

Run (Docker runner): PYTHONPATH=scripts python -m professional_evaluation.wc229_capability_inventory [--write|--check]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "architecture/reference/components/dma-professional-competency-wc229-specification.md"
DECLARED = ROOT / "src/digital-marketing-agent/contracts/employed-capabilities.v1.json"
OUTPUT = ROOT / "src/digital-marketing-agent/contracts/capability-inventory.v1.json"
# The specification names the capability by its competency; the declaration names it by an id. One mapping, checked by the test, for rows already declared.
DECLARED_AS = {
    "EC-01": ("DIAGNOSE", "CAPACITY_DIAGNOSIS"), "EC-17": ("LEADS", "LEAD_QUALIFICATION"), "EC-02": "AUDIENCE", "EC-03": "MARKET_VIEW", "EC-04": "ECONOMICS", "EC-05": "PRESENCE", "EC-06": "BRAND", "EC-07": "CONTENT_CALENDAR",
    "EC-08": "COPY", "EC-13": "CAMPAIGN", "EC-15": "SEARCH_AND_ANSWERS", "EC-16": "WEBSITE", "EC-18": "CONVERSION", "EC-19": "LIFECYCLE",
    "EC-20": "REPUTATION", "EC-21": "REFERRAL", "EC-24": "REVIEW_AND_IMPROVE", "EC-25": "OFFER", "EC-26": "BOOKING",
}  # fmt: skip


# The specification names two outputs of EC-17 that the delivered lead skill emits under other payload type names; the equivalence is an authoring judgement, recorded
# on the row so a reader can see it, never hidden.
PRODUCED_AS = {"EC-17": {"LEAD_REPLY_DRAFT": "CUSTOMER_MESSAGE_DRAFT", "LEAD_TRANSITION_PROPOSAL": "LEAD_STATE_MOVE"}}


def rows() -> list[list[str]]:
    found = []
    for line in SPEC.read_text(encoding="utf-8").splitlines():
        if re.match(r"^\| EC-\d{2} ", line):
            found.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return found


def _split(text: str) -> list[str]:
    return [part.strip() for part in re.split(r",\s*", text) if part.strip()]


def _clean(text: str) -> str:
    return text.replace("**", "").strip()


def record(cells: list[str], declared: set[str]) -> dict[str, Any]:
    ident, capability, trigger, actions, output, autonomy, today, phase = (_clean(cell) for cell in cells)
    first_phase = re.search(r"\d", phase)
    mapped = DECLARED_AS.get(ident)
    ids = [mapped] if isinstance(mapped, str) else list(mapped or ())
    present = [value for value in ids if value in declared]
    capability_id = present[0] if present else None
    if capability_id is not None:
        status, blocking = "DECLARED", None
    elif first_phase is not None and first_phase.group() == "1" and "gap" not in today.lower():
        status, blocking = "PHASE_1_PENDING_DECLARATION", None
    else:
        status, blocking = "TARGET", today
    return {
        "id": ident,
        "capability": capability,
        "trigger": trigger,
        "actions": _split(actions),
        "output": output,
        "outputPayloadTypes": sorted(
            set(re.findall(r"\b[A-Z][A-Z_]{5,}\b", output))
            | {m.upper().replace(" ", "_") for m in re.findall(r"([a-z][a-z ]+?) \(new payload type\)", output)}
        ),
        "newPayloadType": "new payload type" in output,
        "maxAutonomy": autonomy,
        "today": today,
        "phase": phase,
        "status": status,
        "blocking": blocking,
        "producedAs": PRODUCED_AS.get(ident, {}),
        "declarationId": capability_id if status == "DECLARED" else None,
        "declarationIds": present if status == "DECLARED" else [],
    }


def build() -> str:
    declared = {entry["capabilityId"] for entry in json.loads(DECLARED.read_text(encoding="utf-8"))["capabilities"]}
    document = {
        "schema": "waooaw.capability-inventory/v1",
        "description": "The 26 target employed capabilities of specification T6, generated from its table by scripts/professional_evaluation/wc229_capability_inventory.py. A3 (standing rule) is never granted. A capability enters employed-capabilities.v1.json only with its tests, behind intelligence.employedCapabilities; this file is the inventory, not the declaration.",
        "capabilities": [record(cells, declared) for cells in rows()],
    }
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    text = build()
    if args.write:
        OUTPUT.write_text(text, encoding="utf-8")
        print(f"wrote {OUTPUT.relative_to(ROOT)}")
        return 0
    if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != text:
        print("capability inventory is stale: run --write", file=sys.stderr)
        return 1
    print("capability inventory: current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
