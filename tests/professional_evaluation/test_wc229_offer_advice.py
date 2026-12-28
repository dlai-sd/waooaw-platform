"""WC-229 P5.3 (WC229-R025): an offer is judged against contribution after discount, from the owner's own figures only.
CS-P53-01 an offer with a discount and an owner-supplied price is judged on contribution after the discount; EM1-P5.3-1 a discount that makes contribution negative leaves
the offer unviable and not recommended; a figure that is missing or in an unknown unit is a disclosure or a hold, never a guess."""

from pathlib import Path
from typing import Any

from intelligence.work_product_checks import WorkProductChecks

CONTRACTS = Path(__file__).resolve().parents[2] / "src" / "digital-marketing-agent" / "contracts"
CHECKS = WorkProductChecks.from_file(CONTRACTS / "work-product-checks.v1.json")


def offer(price: float | None, **extra: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "type": "OFFER_STRUCTURE",
        "heldForOwner": False,
        "ready": True,
        "limitations": [],
        "evidence": [{"id": "e1"}],
    }
    if price is not None:
        payload["priceRef"] = {"ref": "f1", "value": price}
    payload.update(extra)
    return {"kind": "OFFER", "title": "Festival offer", "payload": payload}


def figures(
    cost: float | None = None, discount: tuple[float, str] | None = None, capacity: float | None = None
) -> list[dict[str, Any]]:
    def said(key: str, value: float, unit: str) -> dict[str, Any]:
        return {
            "key": f"figure.{key}",
            "kind": "SAID",
            "observedAt": "2026-12-27T10:00:00Z",
            "value": {"value": value, "unit": unit},
        }

    found = []
    if cost is not None:
        found.append(said("variable_cost", cost, "INR"))
    if discount is not None:
        found.append(said("approved_discount", discount[0], discount[1]))
    if capacity is not None:
        found.append(said("capacity_per_period", capacity, "COUNT"))
    return found


def judged(proposal: dict[str, Any], facts: list[dict[str, Any]]) -> tuple[dict[str, Any], list[str]]:
    assert CHECKS is not None
    kept, notes = CHECKS.review(proposal, facts)
    assert kept is not None
    return kept, notes


def test_cs_p53_01_the_offer_is_judged_on_contribution_after_the_discount_not_on_the_list_price() -> None:
    # 500 list price, 20 percent off leaves 400; the sale costs 300 to deliver: still positive after the discount, so the offer stands.
    standing, _ = judged(offer(500.0, discountValue=20), figures(300, (20, "PERCENT")))
    assert standing["payload"]["heldForOwner"] is False and "contribution_not_positive" not in standing["payload"]["limitations"]
    # The same list price and cost with a 50 percent discount leaves 250 against a cost of 300: the list price alone would have passed.
    unviable, _ = judged(offer(500.0, discountValue=50), figures(300, (50, "PERCENT")))
    assert unviable["payload"]["heldForOwner"] is True and "contribution_not_positive" in unviable["payload"]["limitations"]


def test_em1_p53_1_a_discount_that_makes_contribution_negative_is_unviable_and_not_recommended() -> None:
    held, notes = judged(offer(500.0, discountValue=250), figures(300, (250, "INR")))
    assert held["payload"]["heldForOwner"] is True and held["payload"]["ready"] is False and notes
    assert held["payload"]["priceRef"] == {"ref": "f1", "value": 500.0}  # nothing is edited: the owner decides


def test_a_discount_without_the_owners_unit_or_cost_waits_for_them_and_no_price_is_supplied_by_the_check() -> None:
    no_unit, _ = judged(offer(500.0, discountValue=20), figures(300))
    assert no_unit["payload"]["heldForOwner"] is True
    no_cost, _ = judged(offer(500.0, discountValue=20), figures(None, (20, "PERCENT")))
    assert no_cost["payload"]["heldForOwner"] is True and "priceRef" in no_cost["payload"]
    no_price, _ = judged(offer(None), figures(300))
    assert "priceRef" not in no_price["payload"] and no_price["payload"]["heldForOwner"] is False


def test_an_offer_larger_than_the_capacity_the_owner_stated_is_held() -> None:
    held, _ = judged(offer(500.0, limit=80), figures(300, None, 60))
    assert held["payload"]["heldForOwner"] is True and "offer_limit_exceeds_capacity" in held["payload"]["limitations"]
