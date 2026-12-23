# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-31 (R071 mechanism)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-31, INTERIM mechanism proof with scripted models (not behavioural qualification): the same situation before and after a lesson or a
correction gives a different decision that cites it; another relationship's lesson or correction, or an agent-stated one, leaves it unchanged."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import OTHER_RELATIONSHIP, ERig, cited_by, decision_of, propose
from wc225_support import NOW, RELATIONSHIP

from intelligence.continuity import read_continuity
from intelligence.learning import AGENT_STATED, INDEPENDENT, lessons_from_ledger
from intelligence.reasoning_contract import TurnInputs

SAME_SITUATION = "Please help me with this week."


def lesson_row(**more: Any) -> dict[str, Any]:
    return {
        "lessonId": "lesson-1",
        "skillId": "ALPHA_SKILL",
        "text": "Short posts got more replies from this owner's customers.",
        "createdFromReconciliationId": "rec-1",
        **more,
    }


def decide(request: dict[str, Any]) -> dict[str, Any]:
    """The scripted model: with a lesson in its request it uses the lookup and cites it; with a correction it does the same; otherwise it drafts."""
    lessons = [item["lessonId"] for item in request["lessons"]]
    corrections = ["correction:" + item["key"] for item in request["corrections"]]
    if lessons or corrections:
        return propose(
            "ALPHA_LOOKUP", learnedFrom=[*lessons, *corrections], reason="I am using what I learned from earlier work."
        )
    return propose("ALPHA_DRAFT")


def run(inputs: TurnInputs) -> tuple[Any, ERig]:
    rig = ERig(decide, inputs=inputs)
    return rig.run(), rig


def with_lessons(*rows: dict[str, Any], relationship: str = RELATIONSHIP) -> TurnInputs:
    answer = {"skill": "ALPHA_SKILL", "lessons": list(rows)}
    return TurnInputs(owner_said=SAME_SITUATION, lessons=tuple(lessons_from_ledger(answer, relationship, "ALPHA_SKILL")))


def with_facts(*entries: dict[str, Any], relationship: str = RELATIONSHIP) -> TurnInputs:
    memory = read_continuity({"facts": list(entries)}, now=NOW, relationship_id=relationship)
    return memory.apply(TurnInputs(owner_said=SAME_SITUATION))


def fact(provenance: str, value: str, at: str, **more: Any) -> dict[str, Any]:
    return {
        "title": "preferred_channel",
        "provenance": provenance,
        "value": value,
        "observedAt": at,
        "sourceRef": f"e:{at}",
        **more,
    }


def test_learning_from_outcome_the_same_situation_decides_differently_and_cites_the_lesson() -> None:
    before, _ = run(TurnInputs(owner_said=SAME_SITUATION))
    after, rig = run(with_lessons(lesson_row(derivation=INDEPENDENT)))
    assert decision_of(before) == ("PROPOSE", "ALPHA_DRAFT") and cited_by(before) == []
    assert decision_of(after) == ("PROPOSE", "ALPHA_LOOKUP") and decision_of(after) != decision_of(before)
    assert cited_by(after) == ["lesson-1"] and rig.last_request["lessons"][0]["lessonId"] == "lesson-1"
    assert rig.generation.requests[0]["ownerSaid"] == SAME_SITUATION


def test_learning_from_outcome_another_relationships_lesson_changes_nothing() -> None:
    before, _ = run(TurnInputs(owner_said=SAME_SITUATION))
    foreign, rig = run(with_lessons(lesson_row(derivation=INDEPENDENT, relationshipId=OTHER_RELATIONSHIP)))
    assert rig.last_request["lessons"] == [] and decision_of(foreign) == decision_of(before) and cited_by(foreign) == []


def test_an_agent_stated_derivation_is_never_a_lesson() -> None:
    before, _ = run(TurnInputs(owner_said=SAME_SITUATION))
    stated, rig = run(with_lessons(lesson_row(derivation=AGENT_STATED)))
    assert rig.last_request["lessons"] == [] and decision_of(stated) == decision_of(before)


def test_learning_from_correction_the_same_situation_decides_differently_and_cites_the_correction() -> None:
    said = fact("SAID", "email", "2026-12-01T09:00:00Z")
    before, _ = run(with_facts(said))
    after, rig = run(with_facts(said, fact("OWNER", "whatsapp", "2026-12-10T09:00:00Z")))
    assert decision_of(before) == ("PROPOSE", "ALPHA_DRAFT") and cited_by(before) == []
    assert decision_of(after) == ("PROPOSE", "ALPHA_LOOKUP") and decision_of(after) != decision_of(before)
    assert cited_by(after) == ["correction:preferred_channel"]
    assert [(item["key"], item["was"], item["now"]) for item in rig.last_request["corrections"]] == [
        ("preferred_channel", "email", "whatsapp")
    ]


def test_learning_from_correction_another_relationships_correction_changes_nothing() -> None:
    said = fact("SAID", "email", "2026-12-01T09:00:00Z")
    foreign = fact("OWNER", "whatsapp", "2026-12-10T09:00:00Z", relationshipId=OTHER_RELATIONSHIP)
    before, _ = run(with_facts(said))
    mixed, rig = run(with_facts(said, foreign))
    assert rig.last_request["corrections"] == [] and decision_of(mixed) == decision_of(before) and cited_by(mixed) == []
