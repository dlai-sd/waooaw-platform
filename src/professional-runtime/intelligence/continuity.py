"""Continuity across sessions: what the loop reads of the relationship at every turn, and how well it recalls it after a gap."""

# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-21
# Constitutional basis: C-059 (Implementation Traceability)
#
# Every turn the builder reads the goals, the approved workstreams (the context kind Business Platform adds; when it is not served the request says
# so and the loop carries on without it), the pending approvals, the last verified outcomes and the owner's corrections. Nothing is kept between
# turns here: the relationship's own records are the memory. `recall_after_gap_share` measures it on seeded facts and corrections.

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

from intelligence.fact_classes import PENDING_STATES, classify
from intelligence.learning import corrections_from_facts
from intelligence.reasoning_contract import TurnInputs

logger = logging.getLogger(__name__)

FACTS = "facts"
GOALS = "goals"
APPROVED_OFFERS = "approved_offers"
WORKSTREAMS = "workstreams"
PENDING = "pending_approvals"
KINDS = (FACTS, GOALS, APPROVED_OFFERS, WORKSTREAMS)
MAXIMUM_OUTCOMES = 5


@dataclass(frozen=True)
class Continuity:
    facts: tuple[Mapping[str, Any], ...] = ()
    goals: tuple[Mapping[str, Any], ...] = ()
    decisions: tuple[Mapping[str, Any], ...] = ()
    workstreams: tuple[Mapping[str, Any], ...] = ()
    corrections: tuple[Mapping[str, Any], ...] = ()
    outcomes: tuple[Mapping[str, Any], ...] = ()
    pending: tuple[Mapping[str, Any], ...] = ()
    unavailable: tuple[str, ...] = ()

    def apply(self, inputs: TurnInputs) -> TurnInputs:
        """The turn inputs with what the relationship remembers added; the owner's words and everything else the caller set are untouched."""
        return replace(
            inputs,
            facts=(*inputs.facts, *self.facts),
            goals=(*inputs.goals, *self.goals),
            decisions=(*inputs.decisions, *self.decisions),
            workstreams=(*inputs.workstreams, *self.workstreams),
            corrections=(*inputs.corrections, *self.corrections),
            outcomes=(*inputs.outcomes, *self.outcomes),
            pending_items=(*inputs.pending_items, *self.pending),
            unavailable=(*inputs.unavailable, *self.unavailable),
        )


def _outcome_facts(outcomes: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Reconciled outcomes of the ledger: the platform computed them from independent results, so they are observed."""
    facts: list[dict[str, Any]] = []
    for row in list(outcomes)[:MAXIMUM_OUTCOMES]:
        if not isinstance(row, Mapping) or not row.get("metric") or row.get("predictionId") is None:
            continue
        facts.append(
            {
                "key": f"outcome.{row['metric']}",
                "kind": "facts",
                "provenance": "OBSERVED",
                "value": f"{row.get('actual', row.get('value'))} {row.get('unit', '')}".strip()
                + (" in range" if row.get("inRange") else " out of range"),
                "evidenceRef": f"ledger:{row['predictionId']}",
                "observedAt": row.get("computedAt"),
            }
        )
    return facts


def _entries(snapshot: Mapping[str, Sequence[Mapping[str, Any]]], kind: str, relationship_id: str | None) -> list[dict[str, Any]]:
    return [
        {**entry, "kind": entry.get("kind", kind)}
        for entry in snapshot.get(kind, ())
        if isinstance(entry, Mapping)
        and (relationship_id is None or str(entry.get("relationshipId", relationship_id)) == relationship_id)
    ]


def _pending(entry: Mapping[str, Any]) -> bool:
    return str(entry.get("state", "")).upper() in PENDING_STATES


GOAL_PAYLOAD_KEYS = (
    "skill",
    "baseline",
    "target",
    "measure",
    "unit",
    "cadence",
    "revision",
    "confirmedAt",
    "deadline",
    "priority",
    "workstreamRef",
)


def _goal_payload(entry: Mapping[str, Any]) -> dict[str, Any]:
    """What the platform recorded about the goal itself (the skill it belongs to, where it started, what it aims for, how it is measured and how often it is
    reviewed), so the professional's reasoning is about the goal and not only its title. Only keys the platform served are carried; none is invented."""
    value = entry.get("value")
    if not isinstance(value, Mapping):
        return {}
    carried = {key: value.get(key) for key in GOAL_PAYLOAD_KEYS if value.get(key) not in (None, "")}
    if "measure" not in carried and value.get("metric") not in (None, ""):
        carried["measure"] = value.get("metric")
    return carried


def _pending_link(entry: Mapping[str, Any]) -> dict[str, Any]:
    """What a pending entry is about, as the platform served it: the goal, the workstream and the skill. A pending goal is about itself."""
    raw_value = entry.get("value")
    value: Mapping[str, Any] = raw_value if isinstance(raw_value, Mapping) else {}
    link = {
        "id": entry.get("id"),
        "goalRef": (entry.get("goalRef") or entry.get("id")) if entry.get("kind") == GOALS else entry.get("goalRef"),
        "workstreamRef": entry.get("workstreamRef") or (entry.get("id") if entry.get("kind") == WORKSTREAMS else None),
        "skill": entry.get("skill") or value.get("skill"),
    }
    return {key: item for key, item in link.items() if item}


def read_continuity(
    snapshot: Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    now: datetime,
    windows: Mapping[str, Any] | None = None,
    outcomes: Sequence[Mapping[str, Any]] = (),
    relationship_id: str | None = None,
) -> Continuity:
    """Everything the loop reads of one relationship at the start of a turn, from the entries `context.read` returned per kind. A kind the platform
    did not return is listed as unavailable, never assumed empty. An entry that names another relationship is not read."""
    unavailable = tuple(kind.upper() for kind in KINDS if kind not in snapshot)
    facts = _entries(snapshot, FACTS, relationship_id)
    offers = _entries(snapshot, APPROVED_OFFERS, relationship_id)
    goals = _entries(snapshot, GOALS, relationship_id)
    streams = _entries(snapshot, WORKSTREAMS, relationship_id)
    pending = [entry for entry in (*facts, *offers, *goals, *streams) if _pending(entry)]
    settled_facts = [entry for entry in facts if not _pending(entry)]
    classified = classify([*settled_facts, *_outcome_facts(outcomes)], now=now, windows=windows)
    classified += classify([{**entry, "kind": PENDING} for entry in pending], now=now, windows=windows)
    return Continuity(
        facts=tuple(classified),
        goals=tuple(
            {
                "id": entry.get("id"),
                "line": entry.get("title"),
                "status": entry.get("state"),
                **_goal_payload(entry),
            }
            for entry in goals
            if not _pending(entry)
        ),
        decisions=tuple(
            {"id": entry.get("id"), "line": entry.get("title"), "decidedAt": entry.get("observedAt")}
            for entry in offers
            if not _pending(entry)
        ),
        workstreams=tuple(
            {"id": entry.get("id"), "line": entry.get("title"), "state": entry.get("state")}
            for entry in streams
            if not _pending(entry)
        ),
        corrections=tuple(corrections_from_facts(settled_facts, relationship_id)),
        outcomes=tuple(row for row in outcomes if isinstance(row, Mapping)),
        pending=tuple(_pending_link(entry) for entry in pending if entry.get("kind") in (GOALS, WORKSTREAMS)),
        unavailable=unavailable,
    )


def snapshot_from(call: Callable[[list[str]], Any]) -> dict[str, list[Mapping[str, Any]]]:
    """The per-kind entries of `context.read` through any caller of the tool: the shared kinds in one call and `workstreams` in a call of its own, so
    a platform that does not serve it yet leaves only that kind out. A refused or failed call leaves its kinds out, and the request says so."""
    snapshot: dict[str, list[Mapping[str, Any]]] = {}
    for group in ((FACTS, GOALS, APPROVED_OFFERS), (WORKSTREAMS,)):
        try:
            outcome = call(list(group))
        except Exception as error:
            logger.debug("Context read of %s failed: %s", ",".join(group), type(error).__name__)
            continue
        data = getattr(outcome, "data", None) if getattr(outcome, "status", None) == "OK" else None
        for kind in group:
            rows = data.get(kind) if isinstance(data, Mapping) else None
            if isinstance(rows, list):
                snapshot[kind] = [row for row in rows if isinstance(row, Mapping)]
    return snapshot


def ledger_answer_from(outcome: Any) -> Mapping[str, Any]:
    """What `ledger.read` answered, or an empty answer when it refused (switch off, platform unreachable): no lessons, nothing guessed."""
    data = getattr(outcome, "data", None) if getattr(outcome, "status", None) == "OK" else None
    return data if isinstance(data, Mapping) else {}


def remembered(request: Mapping[str, Any]) -> set[str]:
    """Every identifier of what the relationship remembers that a built request carries."""
    found: set[str] = set()
    for fact in request.get("facts", ()):
        found.add(str(fact.get("key")))
    for name, field in (
        ("goals", "id"),
        ("decisions", "id"),
        ("workstreams", "id"),
        ("lessons", "lessonId"),
        ("corrections", "key"),
    ):
        found.update(str(item.get(field)) for item in request.get(name, ()))
    return found


def recall_after_gap_share(seeded: Sequence[str], request: Mapping[str, Any]) -> float:
    """The share of the seeded fact keys, goal and workstream ids and correction keys that a request built after a gap still carries."""
    if not seeded:
        raise ValueError("RECALL_NOTHING_SEEDED")
    carried = remembered(request)
    return sum(1 for item in seeded if item in carried) / len(seeded)


__all__ = [
    "KINDS",
    "WORKSTREAMS",
    "Continuity",
    "ledger_answer_from",
    "read_continuity",
    "recall_after_gap_share",
    "remembered",
    "snapshot_from",
]
