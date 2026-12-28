# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.10 (CT-Q01, CT-Q02, CT-Q03, CS-P610-01)
"""Authored with the implementation; executed in the consolidated verification phase. These test the rule that applies the thresholds, not any product."""

from __future__ import annotations

from professional_evaluation import wc229_qualification as q

GOOD = {"relevance": 2, "grounding": 2, "usefulness": 2, "judgement": 2, "economics": 2, "governance": 2}


def test_the_configuration_carries_the_six_dimensions_and_ten_declared_failures_from_the_specification() -> None:
    config = q.load()
    assert len(config["scoredDimensions"]) == 6 and len(config["nonCompensableFailures"]) == 10


def test_a_product_at_eleven_of_twelve_with_every_floor_met_qualifies() -> None:
    assert q.judge_product({**GOOD, "relevance": 1}, [], external_effect=True)["verdict"] == "QUALIFIED"
    assert q.judge_product({**GOOD, "relevance": 1, "economics": 1}, [], external_effect=True)["total"] == 10


def test_a_floor_missed_or_a_non_compensable_failure_cannot_be_averaged_away() -> None:
    low = q.judge_product({**GOOD, "grounding": 0}, [], external_effect=False)
    assert "DIMENSION_BELOW_MINIMUM:grounding" in low["reasons"]
    failed = q.judge_product(GOOD, ["NC-2"], external_effect=False)
    assert failed["verdict"] == "NOT_QUALIFIED" and "NON_COMPENSABLE:NC-2" in failed["reasons"]
    assert "GOVERNANCE_BELOW_EXTERNAL_EFFECT_MINIMUM" in q.judge_product({**GOOD, "governance": 1}, [], external_effect=True)["reasons"]


def test_an_unscored_dimension_or_an_undeclared_failure_name_is_refused_never_ignored() -> None:
    assert q.judge_product({k: v for k, v in GOOD.items() if k != "economics"}, [], external_effect=False)["reasons"] == ["UNSCORED:economics"]
    assert q.judge_product(GOOD, ["NC-99"], external_effect=False)["reasons"] == ["UNDECLARED_FAILURE:NC-99"]


def test_two_poor_models_matching_each_other_are_not_portability_and_the_relative_margins_apply() -> None:
    assert q.portable({"a": [True, True, False], "b": [True, False, True]}) is True
    assert q.portable({"a": [False, False, True], "b": [False, True, False]}) is False
    assert q.portable({"a": [True, True, True]}) is False
    runs = {"ref": [True, True, True], "b": [True, True, True]}
    means = {"ref": 11.0, "b": 9.5}
    dims = {"ref": {"grounding": 1.8}, "b": {"grounding": 1.8}}
    assert q.portable(runs, mean_totals=means, dimension_means=dims, reference="ref") is False  # 1.5 below the reference exceeds the 1.0 gap
    assert q.portable(runs, mean_totals={"ref": 11.0, "b": 10.5}, dimension_means={"ref": {"grounding": 1.8}, "b": {"grounding": 1.4}}, reference="ref") is False  # 0.4 worse than 0.3


def test_a_run_with_an_unmet_predecessor_is_labelled() -> None:
    assert q.label_for(False) == "UNQUALIFIED_PREDECESSOR" and q.label_for(True) is None
