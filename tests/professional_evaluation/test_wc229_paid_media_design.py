"""WC-229 P5.4 (WC229-R026): a boost plan names its cap as a share of the owner's cap, so with no cap stated the design is held and no spend is assumed."""

from pathlib import Path
from typing import Any

from intelligence.work_product_checks import WorkProductChecks

CONTRACTS = Path(__file__).resolve().parents[2] / "src" / "digital-marketing-agent" / "contracts"
CHECKS = WorkProductChecks.from_file(CONTRACTS / "work-product-checks.v1.json")


def plan() -> dict[str, Any]:
    payload = {
        "type": "BOOST_PLAN",
        "heldForOwner": False,
        "ready": True,
        "limitations": [],
        "capShare": 0.25,
        "capRef": "customer_cap",
        "stopRule": {"kind": "END_DATE", "ceilingRef": "setting"},
        "evidence": [{"id": "e1"}],
    }
    return {"kind": "FINDING", "title": "Boost plan", "payload": payload}


def cap(value: float | None) -> list[dict[str, Any]]:
    if value is None:
        return []
    return [
        {
            "key": "figure.customer_spend_cap",
            "kind": "SAID",
            "observedAt": "2026-12-27T10:00:00Z",
            "value": {"value": value, "unit": "INR"},
        }
    ]


def test_a_boost_plan_waits_for_the_cap_the_owner_has_not_stated_and_stands_once_they_have() -> None:
    assert CHECKS is not None
    waiting, notes = CHECKS.review(plan(), cap(None))
    assert waiting is not None and waiting["payload"]["heldForOwner"] is True and notes
    assert "boost_without_known_spend_cap" in waiting["payload"]["limitations"] or any("cap" in note for note in notes)
    standing, _ = CHECKS.review(plan(), cap(5000))
    assert standing is not None and standing["payload"]["heldForOwner"] is False
    assert standing["payload"]["capShare"] == 0.25  # a share, never an amount: the check supplies no money
