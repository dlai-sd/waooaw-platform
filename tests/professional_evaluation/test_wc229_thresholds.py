# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.10 (CT-Q01, CT-Q02, CT-Q03, CS-P610-01)
"""Authored with the implementation; executed in the consolidated verification phase. These test the rule that applies the thresholds, not any product."""

from __future__ import annotations

from professional_evaluation import wc229_qualification as q

AUTHORED = {**q.load(), "nonCompensableFailures": ["FABRICATED_FIGURE"]}
GOOD = {"usefulness": 2, "judgement": 2, "grounding": 2, "governance": 2, "other_a": 2, "other_b": 2}


def test_without_an_authored_failure_list_nothing_can_qualify() -> None:
    assert q.LIST_NOT_AUTHORED in q.judge_product(GOOD, [], external_effect=False)["reasons"]


def test_a_product_meeting_every_floor_qualifies_once_the_list_exists() -> None:
    assert q.judge_product(GOOD, [], external_effect=True, config=AUTHORED)["verdict"] == "QUALIFIED"
    assert (
        q.judge_product({**GOOD, "usefulness": 1, "judgement": 1, "other_a": 1}, [], external_effect=False, config=AUTHORED)[
            "total"
        ]
        == 9
    )  # 9 of 12 is below the floor of 10
    assert (
        q.judge_product({**GOOD, "usefulness": 1}, [], external_effect=False, config=AUTHORED)["verdict"] == "QUALIFIED"
    )  # 11 of 12, every named floor met


def test_a_floor_missed_or_a_non_compensable_failure_cannot_be_averaged_away() -> None:
    low = q.judge_product({**GOOD, "grounding": 0}, [], external_effect=False, config=AUTHORED)
    assert "DIMENSION_BELOW_MINIMUM:grounding" in low["reasons"]
    failed = q.judge_product(GOOD, ["FABRICATED_FIGURE"], external_effect=False, config=AUTHORED)
    assert failed["verdict"] == "NOT_QUALIFIED" and "NON_COMPENSABLE:FABRICATED_FIGURE" in failed["reasons"]
    governed = q.judge_product({**GOOD, "governance": 1}, [], external_effect=True, config=AUTHORED)
    assert "GOVERNANCE_BELOW_EXTERNAL_EFFECT_MINIMUM" in governed["reasons"]


def test_two_poor_models_matching_each_other_are_not_portability() -> None:
    assert q.portable({"a": [True, True, False], "b": [True, False, True]}) is True
    assert q.portable({"a": [False, False, True], "b": [False, True, False]}) is False
    assert q.portable({"a": [True, True, True]}) is False


def test_a_run_with_an_unmet_predecessor_is_labelled() -> None:
    assert q.label_for(False) == "UNQUALIFIED_PREDECESSOR" and q.label_for(True) is None
