# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-21
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-21: every turn reads goals, approved workstreams, pending approvals, last verified outcomes and corrections; recall after a gap is
measured; a context kind the platform does not serve yet is said to be unavailable."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import OTHER_RELATIONSHIP, request_for
from wc225_support import NOW, RELATIONSHIP

from intelligence.continuity import read_continuity, recall_after_gap_share
from intelligence.reasoning_contract import TurnInputs

SNAPSHOT: dict[str, list[dict[str, Any]]] = {
    "facts": [
        {
            "title": "preferred_channel",
            "provenance": "SAID",
            "value": "email",
            "observedAt": "2026-12-01T09:00:00Z",
            "sourceRef": "turn:1",
        },
        {
            "title": "preferred_channel",
            "provenance": "OWNER",
            "value": "whatsapp",
            "observedAt": "2026-12-10T09:00:00Z",
            "sourceRef": "turn:9",
        },
        {"title": "weekly_budget", "provenance": "OBSERVED", "value": 5000, "observedAt": "2026-12-20T09:00:00Z"},
        {
            "title": "offer_idea",
            "provenance": "INFERRED",
            "value": "festive",
            "observedAt": "2026-12-21T09:00:00Z",
            "state": "PENDING",
        },
    ],
    "goals": [
        {
            "id": "g-1",
            "title": "More enquiries from Pune",
            "state": "ACTIVE",
            "provenance": "OWNER",
            "observedAt": "2026-12-02T09:00:00Z",
        }
    ],
    "approved_offers": [{"id": "o-1", "title": "Festive combo", "provenance": "OWNER", "observedAt": "2026-12-05T09:00:00Z"}],
    "workstreams": [
        {"id": "w-1", "title": "Festive push", "state": "ACTIVE", "provenance": "OWNER", "observedAt": "2026-12-06T09:00:00Z"},
        {"id": "w-2", "title": "Review week", "state": "PENDING", "provenance": "OWNER", "observedAt": "2026-12-21T09:00:00Z"},
    ],
}
OUTCOMES = [
    {
        "predictionId": "p-1",
        "metric": "enquiries",
        "actual": 12,
        "unit": "count",
        "inRange": True,
        "computedAt": "2026-12-19T09:00:00Z",
    }
]


def test_each_turn_reads_goals_workstreams_pending_outcomes_and_corrections() -> None:
    memory = read_continuity(SNAPSHOT, now=NOW, outcomes=OUTCOMES, relationship_id=RELATIONSHIP)
    assert [goal["id"] for goal in memory.goals] == ["g-1"] and [offer["id"] for offer in memory.decisions] == ["o-1"]
    assert [stream["id"] for stream in memory.workstreams] == ["w-1"]
    kinds = {fact["key"]: fact["kind"] for fact in memory.facts}
    assert kinds["offer_idea"] == "PROPOSED" and kinds["Review week"] == "PROPOSED" and kinds["outcome.enquiries"] == "OBSERVED"
    assert [(item["key"], item["was"], item["now"]) for item in memory.corrections] == [
        ("preferred_channel", "email", "whatsapp")
    ]
    assert memory.unavailable == ()


def test_a_kind_the_platform_does_not_serve_is_said_to_be_unavailable() -> None:
    served = {name: rows for name, rows in SNAPSHOT.items() if name != "workstreams"}
    memory = read_continuity(served, now=NOW)
    assert memory.unavailable == ("WORKSTREAMS",) and memory.workstreams == ()
    request = request_for(memory.apply(TurnInputs(owner_said="hello")))
    assert "UNAVAILABLE:WORKSTREAMS" in request["policyContext"]["notes"] and request["workstreams"] == []


def test_apply_keeps_the_owners_words_and_adds_what_is_remembered() -> None:
    inputs = read_continuity(SNAPSHOT, now=NOW).apply(TurnInputs(owner_said="what next?"))
    request = request_for(inputs)
    assert request["ownerSaid"] == "what next?" and request["goals"][0]["line"] == "More enquiries from Pune"
    assert request["corrections"][0]["now"] == "whatsapp" and request["workstreams"][0]["state"] == "ACTIVE"


def test_recall_after_a_gap_is_measured_on_seeded_facts_and_corrections() -> None:
    seeded = ["weekly_budget", "g-1", "w-1", "preferred_channel"]
    # A new builder and a new read stand for the next session: nothing was carried in memory.
    request = request_for(read_continuity(SNAPSHOT, now=NOW).apply(TurnInputs(owner_said="back again")))
    assert recall_after_gap_share(seeded, request) == 1.0
    blind = request_for(TurnInputs(owner_said="back again"))
    assert recall_after_gap_share(seeded, blind) == 0.0
    without = read_continuity({name: rows for name, rows in SNAPSHOT.items() if name != "workstreams"}, now=NOW)
    assert recall_after_gap_share(seeded, request_for(without.apply(TurnInputs()))) == pytest.approx(0.75)
    with pytest.raises(ValueError):
        recall_after_gap_share([], request)


def test_another_relationships_entries_are_not_read() -> None:
    snapshot = {name: [{**row, "relationshipId": OTHER_RELATIONSHIP} for row in rows] for name, rows in SNAPSHOT.items()}
    memory = read_continuity(snapshot, now=NOW, relationship_id=RELATIONSHIP)
    assert memory.goals == () and memory.workstreams == () and memory.corrections == () and memory.facts == ()
