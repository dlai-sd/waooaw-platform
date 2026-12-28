# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.6, P4.7 (CT-L06, CT-L07, CT-F28; AC120 to AC130 deterministic halves)
# Constitutional basis: C-049, C-059, C-063
from __future__ import annotations

import json
from dataclasses import replace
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
        executed=True,
    )
    return la.application_record(**{**args, **changes})


def _outcome(value, **changes):
    row = {"measurement": _m(value, 7), "independent": True, "goalRevision": 1, "context": "festive season"}
    return {**row, **changes}


def test_a_confirmed_independent_performance_lesson_is_usable():
    assert la.lesson_standing(_lesson(), NOW)["state"] == la.USABLE


def _row(reconciliation, start_day, end_day, **changes):
    row = {
        "reconciliationId": reconciliation,
        "independent": True,
        "goalRef": "goal_a",
        "goalRevision": 1,
        "metric": "weekly_enquiries",
        "unit": "enquiries",
        "population": "all",
        "windowStart": (NOW + timedelta(days=start_day)).isoformat(),
        "windowEnd": (NOW + timedelta(days=end_day)).isoformat(),
    }
    return {**row, **changes}


def test_independence_comes_from_structured_records_replays_and_overlapping_windows_count_once():
    rows = [_row("rc_1", 0, 7), _row("rc_1", 0, 7), _row("rc_2", 3, 10), _row("rc_3", 14, 21)]
    assert la.independent_evidence(rows) == {"independent": 2, "unknown": 0}
    assert la.independent_evidence([_row("rc_1", 0, 7), _row("rc_4", 0, 7, population="new")])["independent"] == 2


def test_an_outcome_whose_independence_cannot_be_established_is_unknown_never_counted():
    rows = [
        _row("rc_1", 0, 7),
        _row(None, 14, 21),
        _row("rc_3", 14, 21, windowStart=None),
        _row("rc_4", 14, 21, independent=False),
        _row("rc_5", 14, 21, unit=None),
    ]
    assert la.independent_evidence(rows) == {"independent": 1, "unknown": 4}


def test_wording_never_decides_identity_or_independence():
    same_words = [_row("rc_1", 0, 7, text="Reels at 7pm work"), _row("rc_2", 3, 10, text="Reels at 7pm work")]
    different_words = [_row("rc_1", 0, 7, text="Reels at 7pm work"), _row("rc_2", 14, 21, text="An unrelated thing")]
    assert (
        la.independent_evidence(same_words)["independent"] == 1 and la.independent_evidence(different_words)["independent"] == 2
    )


def test_a_lesson_whose_kind_the_ledger_does_not_record_is_usable_but_not_called_a_performance_finding():
    verdict = la.lesson_standing({k: v for k, v in _lesson().items() if k != "kind"}, NOW)
    assert verdict["state"] == la.USABLE and verdict["notes"] == [la.KIND_NOT_RECORDED]


def test_a_causal_claim_with_no_established_independence_is_unknown_not_counted():
    verdict = la.lesson_standing(
        _lesson(claimsCause=True, independentEvidenceCount=None, causalBasis="CONTROLLED_COMPARISON"), NOW
    )
    assert verdict["state"] == la.WITHHELD and verdict["reasons"] == [la.EVIDENCE_INDEPENDENCE_UNKNOWN]


def test_an_owner_preference_is_never_performance_evidence():
    verdict = la.lesson_standing(_lesson(kind=la.KIND_PREFERENCE, reconciliationId=None), NOW)
    assert verdict["state"] == la.WITHHELD and la.NOT_PERFORMANCE_EVIDENCE in verdict["reasons"]


def test_two_edits_do_not_establish_a_causal_rule_and_three_outcomes_still_do_not_without_a_causal_basis():
    two = la.lesson_standing(_lesson(claimsCause=True, independentEvidenceCount=2, causalBasis="CONTROLLED_COMPARISON"), NOW)
    assert la.CAUSAL_CLAIM_NEEDS_MORE_EVIDENCE in two["reasons"]
    three = la.lesson_standing(_lesson(claimsCause=True, independentEvidenceCount=3), NOW)
    assert three["state"] == la.WITHHELD and three["reasons"] == [la.CAUSAL_BASIS_MISSING]
    grounded = _lesson(claimsCause=True, independentEvidenceCount=3, causalBasis="CONTROLLED_COMPARISON")
    assert la.lesson_standing(grounded, NOW)["state"] == la.USABLE
    assert la.lesson_standing(_lesson(independentEvidenceCount=1), NOW)["state"] == la.USABLE  # an association may stand


def test_the_thresholds_are_data_and_the_proposed_ones_are_marked_unapproved():
    rules = la.load_rules()
    assert rules.status == "UNAPPROVED_ASSUMPTION_PENDING_QUALIFICATION"
    stricter = replace(rules, min_association=2)
    assert la.lesson_standing(_lesson(), NOW, stricter)["state"] == la.WITHHELD
    assert la.lesson_standing(_lesson(), NOW, rules)["state"] == la.USABLE


def test_a_rule_that_is_missing_or_out_of_range_is_an_error_not_a_quiet_default(tmp_path):
    bad = tmp_path / "rules.json"
    raw = json.loads(la.RULES_PATH.read_text())
    raw["improvement"]["minLaterOutcomes"] = 0
    bad.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match="RULE_OUT_OF_RANGE"):
        la.load_rules(bad)
    with pytest.raises(FileNotFoundError):
        la.load_rules(tmp_path / "absent.json")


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


def test_a_missing_context_is_never_assumed_equal_and_an_unexecuted_application_demonstrates_nothing():
    unknown = la.assess_improvement(_application(context=None), [_outcome(18.0), _outcome(19.0)])
    assert unknown["verdict"] == la.INCONCLUSIVE and la.CONTEXT_UNKNOWN in unknown["reasons"]
    outcome_unknown = la.assess_improvement(_application(), [_outcome(18.0, context=None), _outcome(19.0, context=None)])
    assert la.CONTEXT_UNKNOWN in outcome_unknown["reasons"]
    relaxed = replace(la.load_rules(), context_required=False)
    assert (
        la.assess_improvement(_application(context=None), [_outcome(18.0, context=None), _outcome(19.0, context=None)], relaxed)[
            "verdict"
        ]
        == la.IMPROVED
    )
    never_run = la.assess_improvement(_application(executed=None), [_outcome(18.0), _outcome(19.0)])
    assert never_run["verdict"] == la.INCONCLUSIVE and never_run["reasons"] == [la.NOT_EXECUTED]


def test_the_method_is_named_by_the_rules_and_an_unknown_one_is_inconclusive_not_guessed():
    unknown = replace(la.load_rules(), method="SOMETHING_ELSE")
    assert la.assess_improvement(_application(), [_outcome(18.0), _outcome(19.0)], unknown)["reasons"] == [la.METHOD_UNKNOWN]
    la.METHODS["ALWAYS_NO_CHANGE"] = lambda application, later, rules: {"verdict": la.NO_CLEAR_CHANGE, "reasons": []}
    try:
        swapped = replace(la.load_rules(), method="ALWAYS_NO_CHANGE")
        assert la.assess_improvement(_application(), [_outcome(18.0), _outcome(19.0)], swapped)["verdict"] == la.NO_CLEAR_CHANGE
    finally:
        del la.METHODS["ALWAYS_NO_CHANGE"]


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


def _served(later, history=((10.0, -28), (12.0, -21), (11.0, -14)), later_context="festive season", **changes):
    start = NOW

    def window(offset):
        begin = start + timedelta(days=offset)
        return {"start": begin.isoformat(), "end": (begin + timedelta(days=7)).isoformat()}

    application = {
        "workRef": "run-1:1",
        "appliedAt": NOW.isoformat(),
        "goalRef": "goal_a",
        "goalRevision": 1,
        "context": "festive season",
        "executed": True,
        "baseline": {"value": 11.0, "unit": "enquiries", "metric": "weekly_enquiries", "population": "all", **window(-7)},
        "history": [{"value": value, **window(offset)} for value, offset in history],
        "later": [
            {"value": value, "goalRevision": 1, "context": later_context, **window(7 * (i + 1))} for i, value in enumerate(later)
        ],
        **changes,
    }
    return {"lessonId": "ls_1", "applications": [application]}


def test_served_application_facts_become_one_closed_word_for_the_reasoner():
    assert la.served_assessment(_served([18.0, 19.0])) == la.IMPROVED
    assert la.served_assessment(_served([])) == la.NO_OUTCOME_YET
    assert la.served_assessment(_served([18.0, 19.0], goalRevision=2)) == la.INCONCLUSIVE
    assert la.served_assessment(_served([11.4, 11.6])) == la.NO_CLEAR_CHANGE


def test_the_platform_today_serves_no_context_or_execution_so_nothing_is_demonstrated_from_it():
    served = _served([18.0, 19.0], later_context=None, context=None, executed=None)
    served["applications"][0].pop("context")
    served["applications"][0].pop("executed")
    learning = la.served_learning(served)
    assert learning["verdict"] == la.INCONCLUSIVE and la.IMPROVEMENT_DEMONSTRATED not in learning["stages"]
    assert learning["stage"] == la.OUTCOME_OBSERVED


def test_retrieval_application_execution_outcome_and_improvement_are_separate_stages_from_separate_facts():
    assert la.served_learning({"lessonId": "ls_1"})["stages"] == [la.RETRIEVED]
    proposed = _served([], executed=None)
    proposed["applications"][0].pop("executed")
    assert la.served_learning(proposed)["stages"] == [la.RETRIEVED, la.APPLIED_TO_PROPOSAL]
    executed = la.served_learning(_served([]))
    assert executed["stages"] == [la.RETRIEVED, la.APPLIED_TO_PROPOSAL, la.EXECUTED] and executed["verdict"] == la.NO_OUTCOME_YET
    observed = la.served_learning(_served([11.2, 11.3]))
    assert observed["stages"] == [la.RETRIEVED, la.APPLIED_TO_PROPOSAL, la.EXECUTED, la.OUTCOME_OBSERVED]
    assert la.served_learning(_served([18.0, 19.0]))["stages"] == list(la.STAGES)


def test_the_stages_are_not_a_prescribed_sequence_an_outcome_without_execution_is_observed_not_demonstrated():
    unexecuted = _served([18.0, 19.0], executed=False)
    learning = la.served_learning(unexecuted)
    assert la.OUTCOME_OBSERVED in learning["stages"] and la.EXECUTED not in learning["stages"]
    assert la.IMPROVEMENT_DEMONSTRATED not in learning["stages"] and learning["verdict"] == la.INCONCLUSIVE


def test_a_lesson_never_applied_or_with_unwhole_facts_says_nothing():
    assert la.served_assessment({"lessonId": "ls_1"}) is None
    assert (
        la.served_assessment({"lessonId": "ls_1", "applications": [{"workRef": "x", "appliedAt": "bad", "baseline": {}}]}) is None
    )


def test_the_reasoner_sees_the_word_and_never_the_raw_facts_or_an_unknown_word():
    from intelligence.reasoning_contract import APPLIED_BEFORE_WORDS

    from intelligence.reasoning_contract import LEARNING_STAGE_WORDS

    assert "IMPROVED" in APPLIED_BEFORE_WORDS and "caused it" not in APPLIED_BEFORE_WORDS
    assert set(la.STAGES) == LEARNING_STAGE_WORDS
