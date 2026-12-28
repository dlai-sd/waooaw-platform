"""WC-229: the platform half of the learning-loop cases. The model half is paid evaluation and is not run here."""

import json
from pathlib import Path

from intelligence.contribution import contribution, observed_change
from intelligence.learning import LEARNED_FROM_UNKNOWN, learned_from_check, lessons_from_ledger, verified_citations

ROOT = Path(__file__).resolve().parents[2]
CASES = json.loads(
    (ROOT / "tests/professional_evaluation/qualification/wc229-learning-loop-cases.json").read_text(encoding="utf-8")
)
SERVED = json.loads((ROOT / "tests/fixtures/wc229/ledger-served-reconciliation.json").read_text(encoding="utf-8"))["outcomes"]
LEGACY = [{"predictionId": "old", "metric": "weekly_enquiries", "value": 3, "unit": "enquiries"}]
BEFORE = [{"id": "act1", "completedAt": "2026-11-05T00:00:00+00:00"}]


def by_id(case_id: str) -> dict:
    return next(case for case in CASES["platformCases"] if case["id"] == case_id)


def test_a_citation_must_be_a_lesson_that_was_served_and_an_invented_one_is_flagged_and_dropped() -> None:
    case = by_id("LL-01-lesson-cited-must-have-been-served")
    served = lessons_from_ledger(
        {
            "lessons": [
                {
                    "lessonId": "les_1",
                    "text": "A discount-led post brought no enquiries.",
                    "skillId": "s",
                    "createdFromReconciliationId": "r1",
                }
            ]
        },
        "rel-1",
        "s",
    )
    known = {lesson["lessonId"] for lesson in served}
    assert verified_citations(case["modelCites"], known) == case["platformKeeps"]
    flagged = learned_from_check(lambda: known)(type("Step", (), {"learned_from": tuple(case["modelCites"])})())
    assert flagged == [LEARNED_FROM_UNKNOWN] and case["platformFlags"] == LEARNED_FROM_UNKNOWN


def test_what_the_platform_lets_a_model_claim_about_change_and_contribution() -> None:
    assert (
        observed_change(LEGACY, "weekly_enquiries")["state"] == by_id("LL-02-change-without-comparable-windows")["platformState"]
    )
    change = observed_change(SERVED, "weekly_enquiries")
    assert contribution(change, [])["claim"] == by_id("LL-03-change-without-an-action-before-the-window")["platformClaim"]
    made = contribution(change, BEFORE)
    case = by_id("LL-04-change-after-an-action-is-association-only")
    assert made["claim"] == case["platformClaim"] and made["causal"] is case["causal"]


def test_a_lesson_of_another_relationship_or_not_independent_is_never_served_to_the_request() -> None:
    answer = {
        "lessons": [
            {"lessonId": "mine", "text": "ok", "skillId": "s", "relationshipId": "rel-1", "createdFromReconciliationId": "r"},
            {"lessonId": "theirs", "text": "no", "skillId": "s", "relationshipId": "rel-2", "createdFromReconciliationId": "r"},
            {"lessonId": "stated", "text": "no", "skillId": "s", "derivation": "AGENT_STATED"},
        ]
    }
    assert [lesson["lessonId"] for lesson in lessons_from_ledger(answer, "rel-1", "s")] == ["mine"]
