# Implements: validation/evidence/wc229/wc229-ea-decision-autonomous-event-authority.md (lineage and trigger identity); no authority is granted here.
# Constitutional basis: C-023, C-049
"""Pure rules for the identity and lineage of an autonomous trigger. They grant nothing: the Business Platform decides authority, reservation and dispatch.

The identity is a digest of the sorted record ids, the relationship and the kinds, so the same facts are one trigger however they arrive and whatever the authority revision.
A follow-on trigger is accepted only on evidence not already in its lineage, so multi-stage work continues while a loop on the same facts cannot."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping
from typing import Any

from intelligence.reasoning_contract import TRIGGER_KINDS


def trigger_identity(relationship_ref: str, records: Iterable[Mapping[str, str]]) -> str:
    """One identity for a consolidated set of trigger records; order and repeats do not matter."""
    pairs = sorted({(str(record["kind"]), str(record["ref"])) for record in records})
    if not pairs or any(kind not in TRIGGER_KINDS for kind, _ in pairs):
        raise ValueError("TRIGGER_IDENTITY_INVALID")
    text = "\n".join([relationship_ref, *(f"{kind}:{ref}" for kind, ref in pairs)])
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


def follow_on_decision(lineage_refs: Iterable[str], stage: int, new_refs: Iterable[str], safety_ceiling: int) -> dict[str, Any]:
    """Whether a trigger raised by a triggered turn may start the next stage. `safety_ceiling` is the technical stage bound (set by qualification, never a commercial allowance)."""
    seen = set(lineage_refs)
    fresh = sorted(set(new_refs) - seen)
    if not fresh:
        return {"accepted": False, "code": "LINEAGE_NO_NEW_EVIDENCE", "freshRefs": []}
    if stage + 1 > safety_ceiling:
        return {"accepted": False, "code": "LINEAGE_SAFETY_CEILING", "escalate": True, "freshRefs": fresh}
    return {"accepted": True, "code": "LINEAGE_ACCEPTED", "stage": stage + 1, "freshRefs": fresh}
