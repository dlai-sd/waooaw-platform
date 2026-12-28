# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.4 (WC229-R007)
# Constitutional basis: C-059
"""WC229-R007 (P1.4): the fee is inside the budget, the owner's contribution is only from stated figures, no return is promised. Synthetic restaurant (B03) and dental (B02) cases."""

import json
from typing import Any
from pathlib import Path

from digital_marketing.economics_envelope import UNKNOWNS, build_envelope

SCHEMA = json.loads(
    (Path(__file__).resolve().parents[1] / "contracts/proposal-payloads/ECONOMICS_ENVELOPE.schema.json").read_text(
        encoding="utf-8"
    )
)


def test_the_fee_is_counted_inside_the_budget_and_never_added_to_it() -> None:
    envelope = build_envelope(10000, 4000, 500, 200, 30, ["f1"])
    assert envelope["budget"] == 10000 and envelope["fee"] == 4000 and envelope["spendable"] == 6000


def test_restaurant_contribution_is_price_less_cost_and_break_even_covers_the_whole_budget_including_the_fee() -> None:
    envelope = build_envelope(10000, 4000, 500, 200, 30, ["f1"])
    assert (
        envelope["contributionMarginPercent"] == 60.0
        and envelope["contributionPerSale"] == 300
        and envelope["breakEvenSales"] == 34
        and envelope["baselineScenario"] == "DOES_NOT_COVER_BUDGET"
    )
    assert build_envelope(10000, 4000, 500, 200, 40, [])["baselineScenario"] == "COVERS_BUDGET"


def test_dental_with_an_unknown_cost_or_baseline_keeps_it_unknown_and_never_estimates() -> None:
    envelope = build_envelope(30000, 5000, 6000, None, None, [])
    assert (
        envelope["contributionPerSale"] is None
        and envelope["contributionMarginPercent"] is None
        and envelope["breakEvenSales"] is None
        and envelope["baselineScenario"] == "UNKNOWN"
    )
    assert {"COST_UNKNOWN", "BASELINE_UNKNOWN"} <= set(envelope["unknown"])
    unknown_fee = build_envelope(30000, None, 6000, 1000, 10, [])
    assert unknown_fee["spendable"] is None and "FEE_UNKNOWN" in unknown_fee["unknown"]


def test_a_budget_below_the_fee_or_a_contribution_that_is_not_positive_is_said_and_no_return_is_ever_promised() -> None:
    assert "BUDGET_BELOW_FEE" in build_envelope(3000, 5000, 500, 200, 10, [])["unknown"]
    flat = build_envelope(10000, 4000, 500, 500, 10, [])
    assert "CONTRIBUTION_NOT_POSITIVE" in flat["unknown"] and flat["breakEvenSales"] is None
    for envelope in (flat, build_envelope(10000, 4000, 500, 200, 30, []), build_envelope(None, None, None, None, None, [])):
        assert (
            envelope["returnPromise"] == "NONE"
            and set(envelope) == set(SCHEMA["properties"])
            and set(envelope["unknown"]) <= set(UNKNOWNS)
        )
    assert not any(
        "waooaw" in name.lower() or "employment" in name.lower() for name in SCHEMA["properties"]
    )  # the internal margin is never shown


def test_the_deterministic_operation_builds_the_envelope_from_stated_figures_with_no_model_and_the_fee_as_the_customers_expense(
    wave3: Any,
) -> None:
    from wave3_replay import load

    from digital_marketing.skill_offer_pricing import ENVELOPE, SKILL_ID

    fixture = load("skill-ofr-three-offers.json")
    facts = [
        {
            "id": "f_cap",
            "key": "figure.customer_spend_cap",
            "value": {"value": 10000, "unit": "INR"},
            "provenance": "SAID",
            "observedAt": "2026-12-20",
        },
        {"id": "f_price", "key": "price", "value": 1000, "provenance": "OWNER_SAID", "observedAt": "2026-12-20"},
        {
            "id": "f_cost",
            "key": "figure.variable_cost",
            "value": {"value": 400, "unit": "INR"},
            "provenance": "SAID",
            "observedAt": "2026-12-20",
        },
    ]
    answers = {"context.read": {"status": "OK", "data": {"facts": facts, "approved_offers": [], "profile": [], "goals": []}}}
    payload = {**fixture["payload"], "operation": ENVELOPE, "hireFee": 4000, "asOf": "2026-12-28"}
    output = wave3.run_payload(SKILL_ID, payload, answers)
    envelope = output["proposals"][0]["payload"]
    assert [r["tool"] for r in wave3.requests] == ["context.read"]  # no model, no credit, no ledger
    assert (
        envelope["spendable"] == 6000 and envelope["contributionPerSale"] == 600 and envelope["contributionMarginPercent"] == 60.0
    )
    assert envelope["breakEvenSales"] == 17 and envelope["baselineScenario"] == "UNKNOWN" and envelope["returnPromise"] == "NONE"
    assert set(envelope["evidence"]) == {"f_cap", "f_price", "f_cost"}
    assert output["status"] == "PARTIAL"  # the baseline is unknown, and the output says so
