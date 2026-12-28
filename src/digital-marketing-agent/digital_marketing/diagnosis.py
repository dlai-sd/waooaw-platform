# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.1 (WC229-R004: diagnosis ranks the bottleneck from capacity, funnel and evidence gaps and rejects acquisition when capacity is exhausted)
# Constitutional basis: C-049, C-059
"""Where a business is held back, ranked from what is known, and whether more customers could be served.

Only figures the owner stated (or the platform observed) are read: what the business can serve in a period, how much of that is already booked, the enquiries it
received and the bookings those became. The ranking has three kinds of cause. CAPACITY: nothing is left to serve. FUNNEL: enquiries are lost between asking and
booking. EVIDENCE_GAP: a figure that decides the question is missing. A missing capacity figure is an explicit unknown: no ranking is invented around it, and
acquisition work is held, never recommended. When capacity is exhausted acquisition work is rejected and the reason is stated, whatever the funnel or past
results say. Every ranked cause cites the facts it rests on.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

RULES_PATH = Path(__file__).resolve().parents[1] / "contracts" / "diagnosis-rules.v1.json"
ACQUISITION = ("ALLOWED", "REJECTED_CAPACITY_EXHAUSTED", "HELD_CAPACITY_UNKNOWN")


def load_rules(path: Path = RULES_PATH) -> dict[str, Any]:
    return dict(json.loads(path.read_text(encoding="utf-8")))


# A fact that is no longer the owner's current word, or was never the owner's or the platform's, is not a figure to rank on.
NOT_CURRENT_STATES = frozenset({"SUPERSEDED", "RETRACTED", "WITHDRAWN", "EXPIRED"})
NOT_STATED_PROVENANCE = frozenset({"INFERRED", "DOMAIN_LAYER", "GUESSED"})
CONFLICT = "CONFLICT"


def _number(entry: Mapping[str, Any]) -> float | None:
    value = entry.get("value")
    raw = value.get("value") if isinstance(value, Mapping) else value
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    if isinstance(raw, str):
        try:
            return float(raw.strip())
        except ValueError:
            return None
    return None


def _candidates(facts: Sequence[Mapping[str, Any]], key: str) -> list[tuple[float, str]]:
    return [
        (number, str(entry.get("id")))
        for entry in facts
        if entry.get("key") == key
        and entry.get("state") not in NOT_CURRENT_STATES
        and entry.get("provenance") not in NOT_STATED_PROVENANCE
        and (number := _number(entry)) is not None
    ]


def figure_state(facts: Sequence[Mapping[str, Any]], key: str) -> tuple[float | None, str | None, bool]:
    """The owner's figure under `key`, the fact it rests on, and whether current facts disagree. A superseded, retracted or inferred fact is not read. Two current facts
    with different values are a conflict: no value is chosen between them (the owner is asked), and the figure is unknown."""
    found = _candidates(facts, key)
    if len({value for value, _ref in found}) > 1:
        return None, None, True
    return (found[0][0], found[0][1], False) if found else (None, None, False)


def stated_figure(facts: Sequence[Mapping[str, Any]], key: str) -> tuple[float | None, str | None]:
    """The owner's figure under `key` (a plain number or a typed figure with a value) and the fact it rests on; None when not stated, not a number, not current or in conflict."""
    value, ref, _conflict = figure_state(facts, key)
    return value, ref


def diagnose(facts: Sequence[Mapping[str, Any]], rules: Mapping[str, Any] | None = None) -> dict[str, Any]:
    rules = rules or load_rules()
    names = rules["figures"]
    exhausted_at, tight_at = float(rules["thresholds"]["exhaustedAt"]), float(rules["thresholds"]["tightAt"])
    capacity, capacity_ref, capacity_conflict = figure_state(facts, names["capacity"])
    booked, booked_ref, booked_conflict = figure_state(facts, names["booked"])
    enquiries, enquiries_ref, enquiries_conflict = figure_state(facts, names["enquiries"])
    bookings, bookings_ref, bookings_conflict = figure_state(facts, names["bookings"])
    conflicts = [
        code
        for code, disagrees in (
            ("CAPACITY_CONFLICTING", capacity_conflict),
            ("BOOKED_CONFLICTING", booked_conflict),
            ("ENQUIRIES_CONFLICTING", enquiries_conflict),
            ("BOOKINGS_CONFLICTING", bookings_conflict),
        )
        if disagrees
    ]
    if capacity is not None and capacity <= 0:
        capacity = None  # a capacity of nothing or less is not a figure to divide by; it is a gap to ask about
    ranking: list[dict[str, Any]] = []
    unknown: list[str] = []
    limitations: list[str] = []

    if capacity is None:
        unknown.append("CAPACITY_UNKNOWN")
        ranking.append({"cause": "EVIDENCE_GAP", "code": "CAPACITY_UNKNOWN", "figures": {}, "evidence": []})
        verdict, reason = "HELD_CAPACITY_UNKNOWN", "CAPACITY_UNKNOWN"
    elif booked is None:
        unknown.append("BOOKED_UNKNOWN")
        ranking.append(
            {"cause": "EVIDENCE_GAP", "code": "BOOKED_UNKNOWN", "figures": {"capacity": capacity}, "evidence": [capacity_ref]}
        )
        verdict, reason = "HELD_CAPACITY_UNKNOWN", "BOOKED_UNKNOWN"
    else:
        used = booked / capacity
        refs = [ref for ref in (capacity_ref, booked_ref) if ref]
        if used >= exhausted_at:
            ranking.append(
                {
                    "cause": "CAPACITY",
                    "code": "CAPACITY_EXHAUSTED",
                    "figures": {"capacity": capacity, "booked": booked},
                    "evidence": refs,
                }
            )
            verdict, reason = "REJECTED_CAPACITY_EXHAUSTED", "CAPACITY_EXHAUSTED"
        else:
            verdict, reason = "ALLOWED", "CAPACITY_AVAILABLE"
            if used >= tight_at:
                limitations.append("capacity_nearly_full")
        if enquiries is None or bookings is None:
            unknown.extend(
                code for code, value in (("ENQUIRIES_UNKNOWN", enquiries), ("BOOKINGS_UNKNOWN", bookings)) if value is None
            )
            ranking.append(
                {
                    "cause": "EVIDENCE_GAP",
                    "code": "FUNNEL_UNKNOWN",
                    "figures": {},
                    "evidence": [ref for ref in (enquiries_ref, bookings_ref) if ref],
                }
            )
        elif enquiries > 0 and bookings < enquiries:
            lost = enquiries - bookings
            ranking.append(
                {
                    "cause": "FUNNEL",
                    "code": "ENQUIRIES_LOST_BEFORE_BOOKING",
                    "figures": {"enquiries": enquiries, "bookings": bookings, "lost": lost},
                    "evidence": [ref for ref in (enquiries_ref, bookings_ref) if ref],
                }
            )
    # Enquiries that fell to nothing and bookings above enquiries are stated, not repaired: the first is a quiet period (not a funnel gap), the second cannot both be true.
    if enquiries is not None and bookings is not None:
        if bookings > enquiries:
            unknown.append("FUNNEL_FIGURES_INCONSISTENT")
        elif enquiries == 0:
            limitations.append("no_enquiries_in_period")
    unknown.extend(conflicts)
    for position, entry in enumerate(ranking, start=1):
        entry["rank"] = position
    return {
        "type": "DIAGNOSIS_FINDING",
        "ranking": ranking,
        "acquisition": {"verdict": verdict, "reason": reason},
        "unknown": unknown,
        "limitations": limitations,
    }
