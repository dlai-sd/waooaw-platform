"""WC-236 independent competency cases (R011, R012, R013): scored on synthetic model outputs only, with every failure classified."""

# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md §WC236-R011, WC236-R012, WC236-R015 (work-product integrity)
# Constitutional basis: C-059 (Implementation Traceability)

from __future__ import annotations

import pytest
from competency_runner import ACTIVATION, EXPERTISE, load_cases, score

from conversation_layer.expression import ExpressionStage

DATA = load_cases()
CASES = DATA["cases"]
BAD = [(case, bad) for case in CASES for bad in case["bad"]]
WORK_PRODUCTS = [case for case in CASES if "workProduct" in case]


def _ids(pairs: list) -> list[str]:
    return [f"{case['id']}::{bad['name']}" for case, bad in pairs]


def test_every_required_competency_and_language_is_covered() -> None:
    assert {case["competency"] for case in CASES} == set(DATA["requiredCompetencies"])
    assert {case["language"] for case in CASES} >= set(DATA["requiredLanguages"]) == {"en", "hi", "mr"}


def test_every_criterion_is_classified_and_every_case_has_a_failing_example() -> None:
    assert set(DATA["defectClasses"]) == {ACTIVATION, EXPERTISE}
    for case in CASES:
        assert case["bad"], case["id"]
        assert all(criterion["defectClass"] in DATA["defectClasses"] for criterion in case["criteria"]), case["id"]
    assert {bad["expectedDefect"] for _, bad in BAD} == {ACTIVATION, EXPERTISE}


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_a_good_synthetic_output_meets_every_acceptance_criterion(case: dict) -> None:
    result = score(case, case["good"])
    assert result.passed and result.score == 1.0 and result.defect is None, result.failures


@pytest.mark.parametrize(("case", "bad"), BAD, ids=_ids(BAD))
def test_a_bad_synthetic_output_fails_exactly_the_declared_criteria_and_is_classified(case: dict, bad: dict) -> None:
    result = score(case, bad["text"])
    assert sorted(result.failed_ids) == sorted(bad["expectedFailures"])
    assert result.defect == bad["expectedDefect"]
    assert result.score < 1.0


def test_diagnosis_and_priorities_precede_the_package_fit_statement() -> None:
    case = next(case for case in CASES if case["competency"] == "package_fit_after_diagnosis")
    good, package_first = case["good"].lower(), case["bad"][0]["text"].lower()
    assert good.index("what i see") < good.index("your current package")
    assert package_first.index("upgrade") < package_first.index("what i see")
    assert "diagnosis-before-package" in score(case, case["bad"][0]["text"]).failed_ids


def test_the_whatsapp_wording_comparison_and_real_model_assessment_stay_separate_pending_items() -> None:
    pending = {item["id"]: item for item in DATA["pendingItems"]}
    whatsapp = pending["WC235-R011-F5-WHATSAPP-WORDING-COMPARISON"]
    assert (whatsapp["status"], whatsapp["budget"], whatsapp["scoredByRunner"]) == ("PENDING", "FOUNDER_RESERVED", False)
    assert pending["WC236-R012-REAL-MODEL-ASSESSMENT"]["status"] == "PENDING"
    assert not any("whatsapp" in case["id"].lower() for case in CASES)


@pytest.mark.parametrize("case", WORK_PRODUCTS, ids=[case["id"] for case in WORK_PRODUCTS])
def test_the_one_expression_stage_returns_a_work_product_exactly_as_written(case: dict) -> None:
    work_product = case["workProduct"]
    expressed = ExpressionStage().work_product(work_product["kind"], work_product["text"])
    assert expressed.text == work_product["text"] and expressed.kind == work_product["kind"]
    assert expressed.lint_rules == ()
    assert score(case, expressed.text).passed
