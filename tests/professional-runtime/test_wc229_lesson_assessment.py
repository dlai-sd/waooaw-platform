# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.6, P4.7 (CT-L06, CT-L07, CT-F28; AC120 to AC130 deterministic halves)
# Constitutional basis: C-049, C-059, C-063
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from intelligence import lesson_assessment as la
from intelligence.measurement import Measurement

NOW = datetime(2026, 12, 28, tzinfo=timezone.utc)


def _lesson(**changes):
    base = {
        "lessonId": "ls_1",
        "kind": la.KIND_PERFORMANCE,
        "reconciliationId": "rc_1",
        "independentEvidenceCount": 1,
        "claimsCause": False,
        "attribution": "reel at 7pm",
    }
    return {**base, **changes}


def _m(value, start_days=0, length=7, population="all", unit="enquiries"):
    start = NOW + timedelta(days=start_days)
    return Measurement("weekly_enquiries", unit, population, start, start + timedelta(days=length), value, source="ledger")


def _application(history=(10.0, 12.0, 11.0), **changes):
    args = dict(
        application_id="ap_1",
        lesson_id="ls_1",
        work_ref="work_1",
        applied_at=NOW,
        baseline=_m(11.0, -7),
        goal_ref="goal_a",
        goal_revision=1,
        context="festive season",
        citable=["ls_1"],
        baseline_history=[_m(v, -14 - 7 * i) for i, v in enumerate(history)],
    )
    return la.application_record(**{**args, **changes})


def _outcome(value, **changes):
    row = {"measurement": _m(value, 7), "independent": True, "goalRevision": 1, "context": "festive season"}
    return {**row, **changes}


def test_a_confirmed_independent_performance_lesson_is_usable():
    assert la.lesson_standing(_lesson(), NOW)["state"] == la.USABLE


def test_a_replayed_outcome_does_not_inflate_the_evidence_count():
    rows = [{"independent": True, "reconciliationId": "rc_1"}] * 3 + [
        {"independent": True, "eventId": "e2"},
        {"independent": False, "eventId": "e3"},
    ]
    assert la.independent_evidence_count(rows) == 2


def test_an_owner_preference_is_never_performance_evidence():
    verdict = la.lesson_standing(_lesson(kind=la.KIND_PREFERENCE, reconciliationId=None), NOW)
    assert verdict["state"] == la.WITHHELD and la.NOT_PERFORMANCE_EVIDENCE in verdict["reasons"]


def test_two_edits_do_not_establish_a_causal_rule_but_an_association_may_stand():
    assert (
        la.CAUSAL_CLAIM_NEEDS_MORE_EVIDENCE
        in la.lesson_standing(_lesson(claimsCause=True, independentEvidenceCount=2), NOW)["reasons"]
    )
    assert la.lesson_standing(_lesson(claimsCause=True, independentEvidenceCount=3), NOW)["state"] == la.USABLE


def test_an_unreconciled_outcome_cannot_become_a_confirmed_lesson():
    verdict = la.lesson_standing(_lesson(reconciliationId=None, independentEvidenceCount=0), NOW)
    assert verdict["state"] == la.WITHHELD and la.NOT_RECONCILED in verdict["reasons"]


def test_a_contradicted_lesson_is_withheld_and_marked_for_retest_not_kept():
    verdict = la.lesson_standing(_lesson(contradictedBy="rc_9"), NOW)
    assert verdict["state"] == la.WITHHELD and verdict["retest"] is True
    assert la.lesson_standing(_lesson(supersededBy="ls_2"), NOW)["reasons"] == [la.SUPERSEDED]


def test_missing_attribution_asks_for_an_investigation():
    verdict = la.lesson_standing(_lesson(attribution=None), NOW)
    assert verdict["investigate"] is True and verdict["state"] == la.WITHHELD


@pytest.mark.parametrize(
    "changes,reason",
    [
        ({"erased": True}, la.ERASED),
        ({"validUntil": (NOW - timedelta(days=1)).isoformat()}, la.EXPIRED),
        ({"validUntil": "not a date"}, la.EXPIRED),
    ],
)
def test_expired_or_erased_evidence_is_not_reused(changes, reason):
    assert reason in la.lesson_standing(_lesson(**changes), NOW)["reasons"]


def test_withheld_lessons_are_explained_not_dropped():
    usable, withheld = la.usable_lessons([_lesson(), _lesson(lessonId="ls_2", erased=True)], NOW)
    assert [item["lessonId"] for item in usable] == ["ls_1"] and withheld[0]["reasons"] == [la.ERASED]


def test_capacity_consent_entitlement_and_margin_each_block_a_promising_action_and_absence_blocks():
    standing = la.lesson_standing(_lesson(), NOW)
    allowed = {"capacityAvailable": True, "consentGranted": True, "withinEntitlement": True, "marginPreserved": True}
    assert la.action_gate(standing, allowed)["allowed"] is True
    for key, code in (
        ("capacityAvailable", la.BLOCKED_CAPACITY),
        ("consentGranted", la.BLOCKED_CONSENT),
        ("withinEntitlement", la.BLOCKED_ENTITLEMENT),
        ("marginPreserved", la.BLOCKED_MARGIN),
    ):
        assert la.action_gate(standing, {**allowed, key: False})["blocks"] == [code]
        assert code in la.action_gate(standing, {k: v for k, v in allowed.items() if k != key})["blocks"]
    assert la.LESSON_NOT_USABLE in la.action_gate(la.lesson_standing(_lesson(erased=True), NOW), allowed)["blocks"]


def test_a_lesson_not_in_the_request_cannot_be_applied():
    with pytest.raises(ValueError, match="LESSON_NOT_IN_REQUEST"):
        _application(citable=["ls_other"])


def test_a_citation_alone_is_never_an_improvement():
    verdict = la.assess_improvement(_application(), [])
    assert verdict["verdict"] == la.NO_OUTCOME_YET and verdict["causal"] is False


def test_later_independent_outcomes_beating_the_baseline_spread_are_improved_but_never_causal():
    verdict = la.assess_improvement(_application(), [_outcome(18.0), _outcome(19.0)])
    assert verdict["verdict"] == la.IMPROVED and verdict["causal"] is False


def test_a_change_inside_the_baseline_spread_is_no_clear_change_and_a_fall_is_worse():
    assert la.assess_improvement(_application(), [_outcome(11.5), _outcome(11.8)])["verdict"] == la.NO_CLEAR_CHANGE
    assert la.assess_improvement(_application(), [_outcome(5.0), _outcome(6.0)])["verdict"] == la.WORSE
    lower = _application(direction="LOWER_IS_BETTER")
    assert la.assess_improvement(lower, [_outcome(3.0), _outcome(4.0)])["verdict"] == la.IMPROVED


@pytest.mark.parametrize(
    "changes,reason",
    [
        ({"goalRevision": 2}, la.GOAL_REVISION_DIFFERS),
        ({"context": "monsoon"}, la.CONTEXT_DIFFERS),
        ({"measurement": _m(18.0, 7, population="new customers")}, "POPULATION_DIFFERS"),
        ({"measurement": _m(18.0, 7, unit="calls")}, "UNIT_DIFFERS"),
        ({"independent": False}, la.NOT_INDEPENDENT),
        ({"measurement": _m(18.0, -3)}, la.NOT_LATER),
    ],
)
def test_a_different_population_context_goal_revision_or_a_non_independent_or_earlier_outcome_is_inconclusive(changes, reason):
    verdict = la.assess_improvement(_application(), [_outcome(18.0), _outcome(19.0, **changes)])
    assert verdict["verdict"] == la.INCONCLUSIVE and reason in verdict["reasons"]


def test_without_a_baseline_spread_or_enough_outcomes_there_is_no_verdict_of_improvement():
    assert la.assess_improvement(_application(history=()), [_outcome(18.0), _outcome(19.0)])["verdict"] == la.INCONCLUSIVE
    assert la.assess_improvement(_application(), [_outcome(18.0)])["verdict"] == la.NO_OUTCOME_YET
    missing = _application(baseline=_m(None, -7))
    assert la.assess_improvement(missing, [_outcome(18.0), _outcome(19.0)])["reasons"] == [la.NO_BASELINE]


def test_the_runtime_serves_only_lessons_that_stand_and_counts_the_withheld_with_reasons():
    from intelligence.learning import lessons_from_ledger, lessons_with_standing

    answer = {
        "skill": "S",
        "lessons": [
            {"lessonId": "ls_1", "text": "Reels at 7pm", "derivation": "INDEPENDENT", "createdFromReconciliationId": "rc_1"},
            {"lessonId": "ls_2", "text": "Owner likes blue", "derivation": "INDEPENDENT", "kind": la.KIND_PREFERENCE},
            {"lessonId": "ls_3", "text": "Old", "derivation": "INDEPENDENT", "validUntil": "2026-01-01T00:00:00+00:00"},
            {"lessonId": "ls_4", "text": "Rule", "derivation": "INDEPENDENT", "claimsCause": True, "independentEvidenceCount": 2},
        ],
    }
    served, withheld = lessons_with_standing(answer, "rel-1", "S", NOW)
    assert [item["lessonId"] for item in served] == ["ls_1"]
    assert {item["lessonId"]: item["reasons"][0] for item in withheld} == {
        "ls_2": la.NOT_PERFORMANCE_EVIDENCE,
        "ls_3": la.EXPIRED,
        "ls_4": la.CAUSAL_CLAIM_NEEDS_MORE_EVIDENCE,
    }
    assert len(lessons_from_ledger(answer, "rel-1", "S")) == 4


def _served(later, history=((10.0, -28), (12.0, -21), (11.0, -14)), **changes):
    start = NOW

    def window(offset):
        begin = start + timedelta(days=offset)
        return {"start": begin.isoformat(), "end": (begin + timedelta(days=7)).isoformat()}

    application = {
        "workRef": "run-1:1",
        "appliedAt": NOW.isoformat(),
        "goalRef": "goal_a",
        "goalRevision": 1,
        "baseline": {"value": 11.0, "unit": "enquiries", "metric": "weekly_enquiries", "population": "all", **window(-7)},
        "history": [{"value": value, **window(offset)} for value, offset in history],
        "later": [{"value": value, "goalRevision": 1, **window(7 * (i + 1))} for i, value in enumerate(later)],
        **changes,
    }
    return {"lessonId": "ls_1", "applications": [application]}


def test_served_application_facts_become_one_closed_word_for_the_reasoner():
    assert la.served_assessment(_served([18.0, 19.0])) == la.IMPROVED
    assert la.served_assessment(_served([])) == la.NO_OUTCOME_YET
    assert la.served_assessment(_served([18.0, 19.0], goalRevision=2)) == la.INCONCLUSIVE
    assert la.served_assessment(_served([11.4, 11.6])) == la.NO_CLEAR_CHANGE


def test_a_lesson_never_applied_or_with_unwhole_facts_says_nothing():
    assert la.served_assessment({"lessonId": "ls_1"}) is None
    assert (
        la.served_assessment({"lessonId": "ls_1", "applications": [{"workRef": "x", "appliedAt": "bad", "baseline": {}}]}) is None
    )


def test_the_reasoner_sees_the_word_and_never_the_raw_facts_or_an_unknown_word():
    from intelligence.reasoning_contract import APPLIED_BEFORE_WORDS

    assert "IMPROVED" in APPLIED_BEFORE_WORDS and "caused it" not in APPLIED_BEFORE_WORDS
