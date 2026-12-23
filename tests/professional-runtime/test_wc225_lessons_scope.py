# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-31
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-31: lessons come only from independent derivations, stay inside one relationship, and are never pooled."""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import OTHER_RELATIONSHIP
from wc225_support import RELATIONSHIP, synthetic_declaration

from intelligence.employed_runtime import EmployedLoopRuntime
from intelligence.learning import AGENT_STATED, INDEPENDENT, corrections_from_facts, lessons_from_ledger

NOW = datetime(2026, 12, 22, 9, 0, tzinfo=timezone.utc)


def row(lesson_id: str, **more: Any) -> dict[str, Any]:
    return {"lessonId": lesson_id, "skillId": "ALPHA_SKILL", "text": f"Lesson {lesson_id}.", **more}


def test_only_independent_derivations_become_lessons() -> None:
    answer = {
        "skill": "ALPHA_SKILL",
        "lessons": [
            row("a", derivation=INDEPENDENT),
            row("b", derivation=AGENT_STATED, createdFromReconciliationId="rec-b"),
            row("c", createdFromReconciliationId="rec-c"),
            row("d"),
        ],
    }
    lessons = lessons_from_ledger(answer, RELATIONSHIP, "ALPHA_SKILL")
    assert [item["lessonId"] for item in lessons] == ["a", "c"]
    assert lessons[1]["evidenceRef"] == "ledger:rec-c" and set(lessons[0]) == {"lessonId", "line", "skill", "evidenceRef"}


def test_a_row_of_another_relationship_or_skill_is_dropped() -> None:
    answer = {
        "skill": "ALPHA_SKILL",
        "lessons": [
            row("own", derivation=INDEPENDENT, relationshipId=RELATIONSHIP),
            row("foreign", derivation=INDEPENDENT, relationshipId=OTHER_RELATIONSHIP),
            row("elsewhere", derivation=INDEPENDENT, skillId="BRAVO_SKILL"),
        ],
    }
    assert [item["lessonId"] for item in lessons_from_ledger(answer, RELATIONSHIP, "ALPHA_SKILL")] == ["own"]
    assert lessons_from_ledger({"lessons": "not a list"}, RELATIONSHIP) == []


def test_an_owner_correction_of_another_relationship_is_not_read() -> None:
    entries = [
        {"key": "k", "provenance": "SAID", "value": "a", "observedAt": "2026-12-01T09:00:00Z"},
        {
            "key": "k",
            "provenance": "OWNER",
            "value": "b",
            "observedAt": "2026-12-02T09:00:00Z",
            "relationshipId": OTHER_RELATIONSHIP,
        },
    ]
    assert corrections_from_facts(entries, RELATIONSHIP) == []
    assert [item["now"] for item in corrections_from_facts(entries)] == ["b"]


def runtime(ledger: Any, calls: list[tuple[str, str]]) -> EmployedLoopRuntime:
    def read(relationship_id: str, skill: str) -> dict[str, Any]:
        calls.append((relationship_id, skill))
        return ledger[relationship_id]

    return EmployedLoopRuntime(
        declaration=synthetic_declaration("ALPHA"),
        scope=None,
        client=None,
        facts=None,
        timeline=None,
        store=None,
        chase=None,
        observation=None,
        contexts=None,
        mint=lambda relationship_id, body: {},
        generation=None,
        policy_port=None,
        estimator=lambda text: 1,
        enabled=lambda: True,
        environment="test",
        ledger_answer=read,
        context_entries=lambda relationship_id, now: {},
    )


def test_each_relationship_reads_only_its_own_ledger_and_nothing_is_pooled() -> None:
    ledger = {
        RELATIONSHIP: {"lessons": [row("mine", derivation=INDEPENDENT)]},
        OTHER_RELATIONSHIP: {"lessons": [row("theirs", derivation=INDEPENDENT)]},
    }
    calls: list[tuple[str, str]] = []
    handler = runtime(ledger, calls)
    mine = handler._remembered(RELATIONSHIP, NOW, "hello")
    theirs = handler._remembered(OTHER_RELATIONSHIP, NOW, "hello")
    assert [item["lessonId"] for item in mine.lessons] == ["mine"] and [item["lessonId"] for item in theirs.lessons] == ["theirs"]
    assert {relationship for relationship, _skill in calls} == {RELATIONSHIP, OTHER_RELATIONSHIP}
    assert len(calls) == 2 * len({"ALPHA_SKILL"})


def test_with_no_reader_wired_the_turn_has_only_the_owners_words() -> None:
    plain = runtime({}, [])
    plain._ledger_answer = None
    plain._context_entries = None
    inputs = plain._remembered(RELATIONSHIP, NOW, "hello")
    assert inputs.owner_said == "hello" and inputs.lessons == () and inputs.facts == () and inputs.unavailable == ()
