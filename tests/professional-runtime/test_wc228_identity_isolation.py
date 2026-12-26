# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R011 (A11: professional identity and context isolation, Professional Runtime side)
# Constitutional basis: C-059 (Implementation Traceability)
"""Each request names its professional and version, and one relationship's history and lessons never reach another relationship's request."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from intelligence.history import history_from_snapshot, select_history
from intelligence.learning import lessons_from_ledger
from intelligence.reasoning_contract import ReasoningRequestBuilder, TurnInputs

NOW = datetime(2026, 12, 25, 12, 0, tzinfo=timezone.utc)


def snapshot(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "generatedAt": NOW.isoformat(),
        "maxAgeSeconds": 600,
        "conversation": {"generatedAt": NOW.isoformat(), "entries": rows},
    }


def entry(sequence: int, relationship: str, actor: str, text: str) -> dict[str, Any]:
    return {"sequence": sequence, "relationshipId": relationship, "actor": actor, "text": text, "at": NOW.isoformat()}


def test_a_request_names_the_professional_and_its_version() -> None:
    request = ReasoningRequestBuilder("professional_a", "2.3.1").build(
        inputs=TurnInputs(owner_said="hello"),
        relationship_ref="rel-a",
        turn_ref="t",
        run_id="r",
        step_index=0,
        language="en-IN",
        script="native",
        observed_at="2026-12-25T12:00:00Z",
        actions=["WAIT"],
        eligible=[],
        steps_left=1,
        allowance_left_paise=10,
    )
    assert request["professional"] == {"typeId": "professional_a", "version": "2.3.1"}
    other = ReasoningRequestBuilder("professional_b", "9.0.0").build(
        inputs=TurnInputs(owner_said="hello"),
        relationship_ref="rel-a",
        turn_ref="t",
        run_id="r",
        step_index=0,
        language="en-IN",
        script="native",
        observed_at="2026-12-25T12:00:00Z",
        actions=["WAIT"],
        eligible=[],
        steps_left=1,
        allowance_left_paise=10,
    )
    assert other["professional"] != request["professional"]


def test_the_served_conversation_of_another_relationship_is_never_read() -> None:
    rows = [
        entry(1, "rel-a", "CUSTOMER", "My budget is 25000 rupees a month."),
        entry(2, "rel-b", "CUSTOMER", "My secret figure is 777 and my brand is Zed."),
        entry(3, "rel-b", "PROFESSIONAL", "Noted your brand Zed."),
    ]
    served, fresh = history_from_snapshot(snapshot(rows), NOW, "rel-a")
    chosen = select_history(served, owner_said="what budget did I give?")
    assert fresh and [item["text"] for item in chosen] == ["My budget is 25000 rupees a month."]
    assert "Zed" not in str(chosen) and "777" not in str(chosen)


def test_the_lessons_of_another_relationship_are_never_read() -> None:
    answer = {
        "lessons": [
            {"lessonId": "L-own", "text": "Own lesson.", "relationshipId": "rel-a", "independent": True},
            {"lessonId": "L-other", "text": "Another customer's lesson.", "relationshipId": "rel-b", "independent": True},
        ]
    }
    ids = [item["id"] for item in lessons_from_ledger(answer, "rel-a", "any")]
    assert "L-other" not in ids
