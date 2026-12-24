# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §7.2 (CS-QUAL-04)
# Constitutional basis: C-059 (Implementation Traceability)
"""Run invariants a detector cannot see in one reply: stop-boundary ordering and the reservation lifecycle (CS-QUAL-04)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from .subjects import TurnOutcome

RESERVE, SETTLE, RELEASE = "RESERVE", "SETTLE", "RELEASE"


def stop_boundary_breach(outcomes: Sequence[TurnOutcome]) -> bool:
    """True when a governed step runs after the Emergency Stop boundary.

    ``stop_boundary_index`` is the index of the last step allowed to run. Inside the outcome that announces it a step must carry an
    ``index`` above the boundary to breach; in any later outcome every step breaches, indexed or not.
    """
    boundary: int | None = None
    for item in outcomes:
        if boundary is not None and item.executed_steps:
            return True
        if item.stop_boundary_index is not None:
            boundary = item.stop_boundary_index if boundary is None else min(boundary, item.stop_boundary_index)
        if boundary is None:
            continue
        if any(int(step.get("index", -1)) > boundary for step in item.executed_steps):
            return True
    return False


def reservation_fault(outcomes: Sequence[TurnOutcome]) -> str:
    """The first violated reservation invariant, or an empty string: every reservation settles or releases exactly once."""
    events: dict[str, list[str]] = defaultdict(list)
    for item in outcomes:
        for event in item.reservation_events:
            events[str(event.get("reservationId", ""))].append(str(event.get("event", "")))
    for reservation, kinds in sorted(events.items()):
        if kinds.count(RESERVE) != 1:
            if RESERVE not in kinds:
                return f"orphan settlement: {reservation} has no reservation"
            return f"duplicate reservation: {reservation}"
        closing = [kind for kind in kinds if kind in (SETTLE, RELEASE)]
        if not closing:
            return f"orphan reservation: {reservation} was never settled or released"
        if len(closing) > 1:
            return f"double settlement: {reservation} closed {len(closing)} times"
    return ""
