# Implements: architecture/reference/components/dma-group-m-credit-guard-build-pack.md §9 (GM-R002, R008, R010, R011, R020 to R022, R024, R025)
# Constitutional basis: C-051, C-088, C-089, C-091
"""WC-212 credit guard, pure logic: the estimate decision, the top-up derivation and the funding guards."""

from __future__ import annotations

from fractions import Fraction
from types import SimpleNamespace

import pytest

from meter.credit_guard import (
    AD_SPEND,
    CREDIT_TOPUP,
    DENY,
    GRANT_INCLUDED,
    NEEDS_OWNER_YES,
    PROCEED,
    TOPUP_PRICE_FRACTION,
    ComponentFacts,
    EstimateItem,
    FundingDeniedError,
    TopUpInfeasibleError,
    TopUpPack,
    allowance_reached_choices,
    assert_margin_floor,
    check_funding,
    decide,
    derive_topup,
    require_dormant_funding_enabled,
)


def facts(
    component: str,
    *,
    granted: int | None = 50,
    reserved: int = 0,
    settled: int = 0,
    status: str = "ACTIVE",
    authorized: bool = True,
    fenced: bool = False,
) -> ComponentFacts:
    return ComponentFacts(component, status, authorized, 140, 100, f"{component}:v1", granted, reserved, settled, fenced)


def test_an_estimate_inside_the_allowance_proceeds_with_a_range_and_the_units_left() -> None:
    result = decide([EstimateItem("media.image", 3)], {"media.image": facts("media.image", settled=3)})
    assert result.decision == PROCEED and result.reason == "NONE"
    assert (result.low_units, result.high_units, result.low_paise, result.high_paise, result.remaining_units) == (
        3,
        3,
        420,
        420,
        44 + 3,
    )
    wire = result.wire({"rung": "preview"})
    assert (
        wire["estimate"]["lowPaise"] == 420
        and wire["allowance"]["remainingUnits"] == 47
        and wire["ladder"]["required"] == "preview"
    )


def test_the_same_request_always_gets_the_same_answer_because_an_estimate_holds_nothing() -> None:
    items, known = [EstimateItem("media.image", 2)], {"media.image": facts("media.image")}
    assert decide(items, known) == decide(items, known)


def test_more_than_the_allowance_needs_the_owner_and_a_fenced_allocation_does_too() -> None:
    over = decide([EstimateItem("media.image", 9)], {"media.image": facts("media.image", granted=10, settled=5)})
    assert (over.decision, over.reason) == (NEEDS_OWNER_YES, "ALLOWANCE_REACHED")
    fenced = decide([EstimateItem("media.image", 1)], {"media.image": facts("media.image", fenced=True)})
    assert fenced.decision == NEEDS_OWNER_YES


@pytest.mark.parametrize(
    "known",
    [
        {},
        {"media.image": facts("media.image", status="PENDING_FOUNDER_AUTH", authorized=False)},
        {"media.image": facts("media.image", authorized=False)},
    ],
)
def test_a_component_without_a_valued_catalogue_entry_is_price_unknown_and_nothing_runs(known: dict[str, ComponentFacts]) -> None:
    """GM-R008."""
    result = decide([EstimateItem("media.image", 1)], known)
    assert (result.decision, result.reason, result.wire(None)["estimate"]) == (DENY, "PRICE_UNKNOWN", None)


def test_allowance_reached_offers_the_two_choices_and_never_charges() -> None:
    """GM-R011."""
    assert allowance_reached_choices() == {
        "decision": NEEDS_OWNER_YES,
        "reason": "ALLOWANCE_REACHED",
        "choices": ["WAIT_FOR_NEXT_PERIOD", "BUY_TOP_UP"],
        "charged": False,
    }


def test_an_estimate_request_is_closed() -> None:
    for bad in ([], [EstimateItem("media.image", 0)], [EstimateItem("media.image", 1)] * 11):
        with pytest.raises(ValueError, match="ESTIMATE_REQUEST_INVALID"):
            decide(bad, {"media.image": facts("media.image")})


RATION = {"model.mid": 60, "media.image": 40}
RAW = {"model.mid": 20, "media.image": 100}


def test_the_top_up_price_is_a_quarter_of_the_hire_price_and_the_contents_are_derived_to_hold_the_floor() -> None:
    """GM-R021: the contents recompute from the plan price."""
    floor = Fraction(55, 100)
    pack = derive_topup(monthly_hire_price_paise=100_000, floor_fraction=floor, ration_percent=RATION, unit_raw_paise=RAW)
    assert pack.price_paise == 25_000 == int(100_000 * TOPUP_PRICE_FRACTION)
    assert pack.margin() >= floor and sum(pack.units.values()) > 0
    bigger = derive_topup(monthly_hire_price_paise=200_000, floor_fraction=floor, ration_percent=RATION, unit_raw_paise=RAW)
    assert bigger.units["media.image"] > pack.units["media.image"]
    one_more = TopUpPack(
        pack.price_paise, {**pack.units, "media.image": pack.units["media.image"] + 40}, pack.raw_cost_paise + 4000
    )
    with pytest.raises(TopUpInfeasibleError, match="TOPUP_MARGIN_BELOW_FLOOR"):
        assert_margin_floor(one_more, floor)


@pytest.mark.parametrize(
    ("price", "ration", "raw"),
    [
        (0, RATION, RAW),
        (100_000, {"model.mid": 50}, RAW),
        (100_000, RATION, {"model.mid": 20}),
        (100, RATION, {"model.mid": 10**9, "media.image": 10**9}),
    ],
)
def test_a_configuration_that_cannot_hold_the_floor_is_refused(price: int, ration: dict[str, int], raw: dict[str, int]) -> None:
    with pytest.raises(TopUpInfeasibleError):
        derive_topup(monthly_hire_price_paise=price, floor_fraction=Fraction(55, 100), ration_percent=ration, unit_raw_paise=raw)


def test_a_credit_top_up_never_funds_ad_spend_and_ad_spend_never_buys_credit_units() -> None:
    """GM-R022 and GM-R025."""
    with pytest.raises(FundingDeniedError, match="TOPUP_CANNOT_FUND_BOOST"):
        check_funding(CREDIT_TOPUP, "boost.included_spend")
    for source in (AD_SPEND, GRANT_INCLUDED):
        with pytest.raises(FundingDeniedError, match="AD_SPEND_CANNOT_BUY_UNITS"):
            check_funding(source, "media.image")
        check_funding(source, "boost.included_spend")
    check_funding(CREDIT_TOPUP, "media.image")


@pytest.mark.parametrize("kind", ["CUSTOMER_FUNDED_TOPUP", "INVOICE_2_LINE", "TOPUP_FEE"])
def test_customer_funded_top_up_invoice_2_and_the_fee_stay_dormant_until_the_founder_enables_them(kind: str) -> None:
    """GM-R024."""
    for settings in (
        None,
        SimpleNamespace(),
        SimpleNamespace(DMA_CUSTOMER_FUNDED_TOPUP_ENABLED=False),
        SimpleNamespace(DMA_CUSTOMER_FUNDED_TOPUP_ENABLED="true"),
    ):
        with pytest.raises(FundingDeniedError, match="DORMANT_UNTIL_FOUNDER_ENABLES"):
            require_dormant_funding_enabled(kind, settings)
    require_dormant_funding_enabled(kind, SimpleNamespace(DMA_CUSTOMER_FUNDED_TOPUP_ENABLED=True))
    require_dormant_funding_enabled("OTHER", None)
