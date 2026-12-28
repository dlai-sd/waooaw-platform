# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P2.4, P2.6 (WC229-R013, R044)
# Constitutional basis: C-058, C-060, C-062
"""Media targets as data, and the honest state of each.

The declaration lists each target with its lifecycle, formats, admission requirement, phase and costing basis. Whether a target *exists* is decided only by an executor being
registered for it: a target with none is DORMANT, whatever the declaration says, and is disclosed as such in plain words, with what exists today. A declaration that lacks a required
field fails its check, and a caller that reports a target as implemented without an executor is refused. Nothing here names a vendor or a price."""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping
from pathlib import Path
from typing import Any

DECLARATION = Path(__file__).with_name("media-targets.v1.json")
REQUIRED = ("kind", "phase", "lifecycle", "formats", "admissionRequirement", "executor", "costing")
IMPLEMENTED = "IMPLEMENTED"
DORMANT = "DORMANT"


class MediaTargetError(ValueError):
    """The declaration is incomplete, or an implemented state was claimed without an executor."""


def load(path: Path = DECLARATION) -> list[dict[str, Any]]:
    document = json.loads(path.read_text(encoding="utf-8"))
    targets = document.get("targets")
    if not isinstance(targets, list) or not targets:
        raise MediaTargetError("MEDIA_TARGETS_EMPTY")
    seen: set[str] = set()
    for target in targets:
        missing = [
            field for field in REQUIRED if field not in target or (target[field] in ("", [], None) and field != "executor")
        ]
        if missing:
            raise MediaTargetError(f"MEDIA_TARGET_INCOMPLETE:{target.get('kind')}:{','.join(missing)}")
        if target["kind"] in seen:
            raise MediaTargetError(f"MEDIA_TARGET_DUPLICATE:{target['kind']}")
        seen.add(str(target["kind"]))
    return list(targets)


def state_of(target: Mapping[str, Any], executors: Collection[str]) -> str:
    """IMPLEMENTED only when the target's declared executor is registered; DORMANT otherwise (including when it declares none)."""
    executor = target.get("executor")
    return IMPLEMENTED if executor and executor in executors else DORMANT


def refuse_unfounded_claim(target: Mapping[str, Any], claimed: str, executors: Collection[str]) -> None:
    """A report that a target is implemented when it has no registered executor is refused (EM1-P2.6-2)."""
    if claimed == IMPLEMENTED and state_of(target, executors) != IMPLEMENTED:
        raise MediaTargetError(f"MEDIA_TARGET_NOT_IMPLEMENTED:{target['kind']}")


def disclosure(kind: str, executors: Collection[str], targets: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """What the customer is told before hire about one target: its state, what it needs, and what exists today in its place. Never a price or a date."""
    rows = {str(row["kind"]): row for row in (targets or load())}
    target = rows.get(kind)
    if target is None:
        return {"kind": kind, "state": "UNKNOWN", "available": [], "needs": None}
    state = state_of(target, executors)
    alternatives = sorted(str(row["kind"]) for row in rows.values() if state_of(row, executors) == IMPLEMENTED)
    return {
        "kind": kind,
        "state": state,
        "phase": target["phase"],
        "needs": None if state == IMPLEMENTED else target["admissionRequirement"],
        "available": alternatives,
        "costing": target["costing"],
    }
