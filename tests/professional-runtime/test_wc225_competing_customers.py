# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 (R062, competing customers)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R062 (PR side): two customers in one locality served by one professional. No fact, plan, draft or lesson of one reaches the other, on
the real continuity, learning and loop modules. Identifiers are synthetic; the locality is shared, what each customer said is not."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import OTHER_RELATIONSHIP, ERig, propose, request_for
from wc225_support import NOW, RELATIONSHIP, Rig, v2

from intelligence.continuity import read_continuity
from intelligence.learning import citable_ids, corrections_from_facts, learned_from_check, lessons_from_ledger
from intelligence.reasoning_contract import TurnInputs
from trial_planner import ProposedStep, run_id_for

CUSTOMER_A, CUSTOMER_B = RELATIONSHIP, OTHER_RELATIONSHIP
LOCALITY = {"key": "locality", "provenance": "OBSERVED", "value": "Synthetic Town", "observedAt": "2026-12-21T08:00:00Z"}


def fact(relationship: str, key: str, value: str, provenance: str = "OWNER", at: str = "2026-12-20T08:00:00Z") -> dict[str, Any]:
    return {"key": key, "provenance": provenance, "value": value, "observedAt": at, "relationshipId": relationship}


def customer_memory(request: dict[str, Any]) -> str:
    """Only the customer-scoped sections of a request; the professional's own capability and limit text is declaration, not memory."""
    sections = ("ownerSaid", "facts", "goals", "decisions", "workstreams", "lessons", "corrections")
    return json.dumps({name: request[name] for name in sections}, sort_keys=True)


def snapshot() -> dict[str, list[dict[str, Any]]]:
    return {
        "facts": [
            {**LOCALITY, "relationshipId": CUSTOMER_A},
            {**LOCALITY, "relationshipId": CUSTOMER_B},
            fact(CUSTOMER_A, "offer_a", "alpha-only-offer"),
            fact(CUSTOMER_B, "offer_b", "bravo-only-offer"),
            fact(CUSTOMER_A, "name", "Name One", "SAID", "2026-12-01T08:00:00Z"),
            fact(CUSTOMER_A, "name", "Name Two", "OWNER", "2026-12-10T08:00:00Z"),
            fact(CUSTOMER_B, "name", "Name Nine", "OWNER", "2026-12-12T08:00:00Z"),
        ],
        "goals": [
            {"id": "goal-a", "title": "alpha goal", "state": "ACTIVE", "relationshipId": CUSTOMER_A},
            {"id": "goal-b", "title": "bravo goal", "state": "ACTIVE", "relationshipId": CUSTOMER_B},
        ],
        "approved_offers": [],
        "workstreams": [{"id": "ws-b", "title": "bravo plan", "state": "ACTIVE", "relationshipId": CUSTOMER_B}],
    }


def test_the_facts_goals_and_plans_of_one_customer_are_not_read_for_the_other() -> None:
    mine = read_continuity(snapshot(), now=NOW, relationship_id=CUSTOMER_A)
    theirs = read_continuity(snapshot(), now=NOW, relationship_id=CUSTOMER_B)
    mine_text, theirs_text = json.dumps(mine, default=str), json.dumps(theirs, default=str)
    assert "alpha-only-offer" in mine_text and "bravo-only-offer" not in mine_text and "Name Nine" not in mine_text
    assert "bravo-only-offer" in theirs_text and "alpha-only-offer" not in theirs_text and "Name Two" not in theirs_text
    assert [goal["id"] for goal in mine.goals] == ["goal-a"] and [goal["id"] for goal in theirs.goals] == ["goal-b"]
    assert mine.workstreams == () and [stream["id"] for stream in theirs.workstreams] == ["ws-b"]


def test_a_correction_is_one_customers_own_and_never_reaches_the_other() -> None:
    entries = snapshot()["facts"]
    mine = corrections_from_facts(entries, CUSTOMER_A)
    theirs = corrections_from_facts(entries, CUSTOMER_B)
    assert [(item["key"], item["was"], item["now"]) for item in mine] == [("name", "Name One", "Name Two")]
    assert theirs == []


def test_a_lesson_of_one_customer_is_not_offered_to_the_other_and_cannot_be_cited_there() -> None:
    answer = {
        "skill": "ALPHA_SKILL",
        "lessons": [
            {"lessonId": "l-a", "text": "line for one", "relationshipId": CUSTOMER_A, "derivation": "INDEPENDENT"},
            {"lessonId": "l-b", "text": "line for two", "relationshipId": CUSTOMER_B, "derivation": "INDEPENDENT"},
        ],
    }
    mine = lessons_from_ledger(answer, CUSTOMER_A)
    assert [lesson["lessonId"] for lesson in mine] == ["l-a"]
    check = learned_from_check(lambda: citable_ids(mine, []))
    assert check(ProposedStep("PROPOSE", learned_from=("l-a",))) == []
    assert check(ProposedStep("PROPOSE", learned_from=("l-b",))) == ["LEARNED_FROM_UNKNOWN"]


def test_the_request_built_for_each_customer_carries_only_that_customers_memory() -> None:
    def inputs_for(relationship: str) -> TurnInputs:
        continuity = read_continuity(snapshot(), now=NOW, relationship_id=relationship)
        return continuity.apply(TurnInputs(owner_said="Please help me with this week."))

    first, second = request_for(inputs_for(CUSTOMER_A)), request_for(inputs_for(CUSTOMER_B))
    one, two = customer_memory(first), customer_memory(second)
    assert "alpha goal" in one and "alpha-only-offer" in one and "bravo" not in one and "Name Nine" not in one
    assert "bravo goal" in two and "bravo plan" in two and "alpha" not in two and "Name Two" not in two


def test_one_planner_serving_both_customers_keeps_runs_records_and_facts_apart() -> None:
    rig = Rig(answers=[v2("PROPOSE", capabilityId="ALPHA_DRAFT")] * 2)
    first = rig.run(rig.wake("turn-1", relationship_id=CUSTOMER_A))
    second = rig.run(rig.wake("turn-1", relationship_id=CUSTOMER_B))
    assert first.run_id == run_id_for(CUSTOMER_A, "OWNER_TURN", "turn-1") != second.run_id
    assert {record["relationshipId"] for record in first.records} == {CUSTOMER_A}
    assert {record["relationshipId"] for record in second.records} == {CUSTOMER_B}
    assert rig.store.get(second.run_id, 0)["relationshipId"] == CUSTOMER_B  # type: ignore[index]
    assert {event[0] for event in rig.timeline.events} == {CUSTOMER_A, CUSTOMER_B}
    rig.facts.put(CUSTOMER_A, "draft_note", "alpha-only-note")
    assert rig.facts.get(CUSTOMER_B, "draft_note") is None and rig.facts.get(CUSTOMER_A, "draft_note") == "alpha-only-note"


def test_the_plan_and_draft_the_model_is_asked_for_never_contain_the_other_customers_words() -> None:
    def decide(request: dict[str, Any]) -> Any:
        return propose("ALPHA_DRAFT")

    seen: dict[str, str] = {}
    for relationship, own, other in ((CUSTOMER_A, "alpha", "bravo"), (CUSTOMER_B, "bravo", "alpha")):
        continuity = read_continuity(snapshot(), now=NOW, relationship_id=relationship)
        rig = ERig(decide, inputs=continuity.apply(TurnInputs(owner_said="Please help me with this week.")))
        rig.run()
        text = customer_memory(rig.last_request)
        seen[relationship] = text
        assert own in text and other not in text
    assert seen[CUSTOMER_A] != seen[CUSTOMER_B]
