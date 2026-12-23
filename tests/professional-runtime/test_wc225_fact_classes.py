# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-17
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-17: fact classes derived at read time; authority Owner > Said > Observed > Inferred then time; stale; superseded shown as earlier."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import request_for
from wc225_support import NOW

from intelligence.fact_classes import (
    CONFIRMED,
    DECIDED,
    EARLIER_VALUE,
    INFERRED,
    LABELS,
    OBSERVED,
    PROPOSED,
    SAID,
    STALE,
    SUPERSEDED,
    classify,
    parse_window,
)
from intelligence.reasoning_contract import FACT_KINDS, TurnInputs


def entry(key: str, provenance: str, value: Any, at: str, **more: Any) -> dict[str, Any]:
    return {"key": key, "provenance": provenance, "value": value, "observedAt": at, "evidenceRef": f"e:{key}:{at}", **more}


def by(classified: list[dict[str, Any]], at: str) -> dict[str, Any]:
    return next(item for item in classified if item["observedAt"].startswith(at))


def test_the_eight_labels_are_the_request_fact_kinds() -> None:
    assert LABELS == (CONFIRMED, SAID, OBSERVED, INFERRED, PROPOSED, DECIDED, SUPERSEDED, STALE)
    assert set(LABELS) <= set(FACT_KINDS)


def test_each_provenance_gets_its_label() -> None:
    entries = [
        entry("a", "OWNER", 1, "2026-12-21T09:00:00Z"),
        entry("b", "SAID", 2, "2026-12-21T09:00:00Z"),
        entry("c", "OBSERVED", 3, "2026-12-21T09:00:00Z"),
        entry("d", "INFERRED", 4, "2026-12-21T09:00:00Z"),
        entry("e", "SAID", 5, "2026-12-21T09:00:00Z", ownerConfirmed=True),
        entry("f", "OBSERVED", 6, "2026-12-21T09:00:00Z", state="PENDING"),
        entry("g", "OWNER", 7, "2026-12-21T09:00:00Z", kind="goals"),
    ]
    kinds = {item["key"]: item["kind"] for item in classify(entries, now=NOW)}
    assert kinds == {"a": CONFIRMED, "b": SAID, "c": OBSERVED, "d": INFERRED, "e": CONFIRMED, "f": PROPOSED, "g": DECIDED}


def test_a_later_record_of_equal_or_higher_authority_supersedes_the_earlier_one() -> None:
    said_then_owner = classify(
        [entry("k", "SAID", "email", "2026-12-10T09:00:00Z"), entry("k", "OWNER", "whatsapp", "2026-12-15T09:00:00Z")], now=NOW
    )
    old, new = by(said_then_owner, "2026-12-10"), by(said_then_owner, "2026-12-15")
    assert old["kind"] == SUPERSEDED and old["freshness"] == SUPERSEDED and old["key"] == EARLIER_VALUE + "k"
    assert new["kind"] == CONFIRMED and new["key"] == "k" and new["freshness"] == "CURRENT"
    twice = classify(
        [entry("k", "OBSERVED", 1, "2026-12-10T09:00:00Z"), entry("k", "OBSERVED", 2, "2026-12-11T09:00:00Z")], now=NOW
    )
    assert by(twice, "2026-12-10")["kind"] == SUPERSEDED and by(twice, "2026-12-11")["kind"] == OBSERVED


def test_a_later_record_of_lower_authority_does_not_supersede_the_owner() -> None:
    kept = classify(
        [entry("k", "OWNER", "whatsapp", "2026-12-10T09:00:00Z"), entry("k", "OBSERVED", "email", "2026-12-15T09:00:00Z")],
        now=NOW,
    )
    assert by(kept, "2026-12-10")["kind"] == CONFIRMED and by(kept, "2026-12-15")["kind"] == OBSERVED
    assert [item["kind"] for item in kept] == [CONFIRMED, OBSERVED]


def test_a_fact_is_stale_by_its_declared_window_or_by_expires_at() -> None:
    entries = [
        entry("price", "OBSERVED", 10, "2026-12-01T09:00:00Z"),
        entry("hours", "OBSERVED", "9-6", "2026-12-21T09:00:00Z", expiresAt="2026-12-22T08:00:00Z"),
        entry("name", "SAID", "x", "2026-06-01T09:00:00Z"),
    ]
    kinds = {item["key"]: item["kind"] for item in classify(entries, now=NOW, windows={"price": "7d"})}
    assert kinds == {"price": STALE, "hours": STALE, "name": SAID}
    assert parse_window(604800).days == 7 and parse_window("12h").seconds == 43200 and parse_window("soon") is None


def test_the_model_sees_a_superseded_value_only_as_an_earlier_value() -> None:
    classified = classify(
        [entry("k", "SAID", "email", "2026-12-10T09:00:00Z"), entry("k", "OWNER", "whatsapp", "2026-12-15T09:00:00Z")], now=NOW
    )
    request = request_for(TurnInputs(owner_said="hello", facts=classified))
    facts = {fact["key"]: fact for fact in request["facts"]}
    assert facts["k"]["kind"] == CONFIRMED and facts["k"]["value"] == "whatsapp"
    assert facts[EARLIER_VALUE + "k"]["kind"] == SUPERSEDED and facts[EARLIER_VALUE + "k"]["freshness"] == SUPERSEDED
    assert all(fact["evidenceRef"] for fact in request["facts"])
