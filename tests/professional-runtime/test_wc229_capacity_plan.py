"""WC229-R040 (P1.7), CT-P01 to CT-P04 and the stated conditions of CT-P05 on synthetic plans: validation before the owner sees a plan, delegated reallocation, veto,
corrected evidence as a new version, and the approval that binds one exact version."""

import json
from pathlib import Path

from intelligence.capacity_plan import (
    APPLIED_AT_NEXT_CHECK_IN,
    APPROVED,
    CAPABILITY_UNAVAILABLE,
    DRAFT,
    EXCEEDS_POOL,
    EXPERIMENT_OVER_CAP,
    ILLEGAL_TRANSITION,
    NEEDS_APPROVAL,
    PROPOSED,
    RESERVE_BELOW_MINIMUM,
    SUPERSEDED,
    VALIDATED,
    VETOED_ACTIVITY_PRESENT,
    Item,
    Limits,
    Plan,
    advance,
    approval_binding,
    approval_stands,
    next_version,
    reallocate,
    validate,
    veto,
)

ROOT = Path(__file__).resolve().parents[2]
RULES = json.loads((ROOT / "src/digital-marketing-agent/contracts/capacity-plan-rules.v1.json").read_text(encoding="utf-8"))
FIXTURE = json.loads((ROOT / "tests/fixtures/professional-runtime/wc229/capacity-plans.json").read_text(encoding="utf-8"))
LIMITS = Limits(RULES["reservePercent"], RULES["experimentPercent"], RULES["reallocationPercent"])
AVAILABLE = set(FIXTURE["available"])


def plan_of(name: str) -> Plan:
    raw = FIXTURE[name]
    items = tuple(
        Item(i["activity"], i["units"], i.get("capability"), i.get("external", False), i.get("experiment", False))
        for i in raw["items"]
    )
    return Plan(raw["planId"], raw["version"], FIXTURE["pool"], raw["reserve"], items)


def test_ct_p01_a_plan_over_the_pool_below_the_reserve_or_using_an_unavailable_capability_is_refused_with_a_closed_reason_and_stays_a_draft() -> (
    None
):
    base = plan_of("manufacturer")
    assert validate(base, AVAILABLE, LIMITS) == []
    over = Plan(base.plan_id, 1, base.pool_units, base.reserve_units, (*base.items, Item("S99", 50)))
    assert validate(over, AVAILABLE, LIMITS) == [EXCEEDS_POOL]
    thin = Plan(base.plan_id, 1, base.pool_units, 100, base.items)
    assert RESERVE_BELOW_MINIMUM in validate(thin, AVAILABLE, LIMITS)
    unavailable = Plan(base.plan_id, 1, base.pool_units, base.reserve_units, (Item("S08", 100, "EC-11"),))
    assert validate(unavailable, AVAILABLE, LIMITS) == [CAPABILITY_UNAVAILABLE]
    experiments = Plan(base.plan_id, 1, base.pool_units, base.reserve_units, (Item("S20", 200, experiment=True),))
    assert validate(experiments, AVAILABLE, LIMITS) == [EXPERIMENT_OVER_CAP]
    shown, reasons = advance(over, VALIDATED, AVAILABLE, LIMITS)
    assert shown.state == DRAFT and reasons == [EXCEEDS_POOL]


def test_a_valid_plan_moves_through_the_legal_states_only() -> None:
    plan = plan_of("manufacturer")
    plan, reasons = advance(plan, VALIDATED, AVAILABLE, LIMITS)
    assert plan.state == VALIDATED and reasons == []
    skipped, why = advance(plan, APPROVED, AVAILABLE, LIMITS)
    assert skipped.state == VALIDATED and why == [ILLEGAL_TRANSITION]
    plan, _ = advance(plan, PROPOSED, AVAILABLE, LIMITS)
    plan, _ = advance(plan, APPROVED, AVAILABLE, LIMITS)
    assert plan.state == APPROVED


def test_ct_p02_a_reallocation_of_25_percent_is_applied_and_of_30_percent_needs_approval_and_an_external_effect_always_does() -> (
    None
):
    plan = plan_of("manufacturer")
    inside, verdict, why = reallocate(plan, {"S08": 22, "S19": -22}, LIMITS, AVAILABLE)
    assert verdict == APPLIED_AT_NEXT_CHECK_IN and why == [] and {i.activity: i.units for i in inside.items}["S08"] == 148
    at_limit, verdict, _ = reallocate(plan, {"S08": 250, "S03": -100, "S13": -100, "S19": -50}, LIMITS, AVAILABLE)
    assert verdict == APPLIED_AT_NEXT_CHECK_IN and sum(i.units for i in at_limit.items) == sum(i.units for i in plan.items)
    over, verdict, why_over = reallocate(plan, {"S08": 300, "S03": -100, "S13": -100, "S14": -100}, LIMITS, AVAILABLE)
    assert verdict == NEEDS_APPROVAL and over == plan and why_over == []
    external = Plan(
        plan.plan_id, 1, plan.pool_units, plan.reserve_units, (Item("PUBLISH", 100, external_effect=True), Item("S19", 100))
    )
    held, verdict, _ = reallocate(external, {"PUBLISH": 10, "S19": -10}, LIMITS, AVAILABLE)
    assert verdict == NEEDS_APPROVAL and held == external


def test_ct_p03_a_vetoed_activity_does_not_come_back_and_the_reserve_and_experiment_cap_hold() -> None:
    plan = veto(plan_of("manufacturer"), "S20")
    assert "S20" in plan.vetoed and all(i.activity != "S20" for i in plan.items) and plan.reserve_units == 200
    successor_items = (*plan.items, Item("S20", 80, experiment=True))
    _, successor = next_version(plan, successor_items)
    assert validate(successor, AVAILABLE, LIMITS) == [VETOED_ACTIVITY_PRESENT]


def test_ct_p04_corrected_evidence_is_a_new_version_the_old_one_stays_and_an_approval_binds_the_exact_version() -> None:
    plan = plan_of("manufacturer")
    approved = approval_binding(plan)
    prior, successor = next_version(
        plan, tuple(Item(i.activity, i.units + (5 if i.activity == "S19" else 0), i.capability) for i in plan.items[:-1])
    )
    assert prior.state == SUPERSEDED and prior.items == plan.items and successor.version == 2 and successor.state == DRAFT
    assert approval_stands(approved, plan) and not approval_stands(approved, successor) and successor.digest != plan.digest


def test_ct_p05_stated_conditions_on_the_synthetic_fixtures_and_a_full_business_buys_no_acquisition_work() -> None:
    manufacturer = plan_of("manufacturer")
    shares = {i.activity: i.units * 100 / FIXTURE["pool"] for i in manufacturer.items}
    assert shares["S08"] <= 20 and shares["S03"] + shares["S13"] + shares["S14"] >= 40
    assert validate(manufacturer, AVAILABLE, LIMITS) == []
    exhausted = plan_of("exhausted")
    assert FIXTURE["exhausted"]["capacityExhausted"] and FIXTURE["exhausted"]["reason"]
    assert not any(i.activity in FIXTURE["acquisition"] for i in exhausted.items) and validate(exhausted, AVAILABLE, LIMITS) == []
    assert manufacturer.digest != exhausted.digest
