# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P5.3 (WC229-R025)
# Constitutional basis: C-049, C-059
"""WC229-R025 (P5.3): offer advice rests on the owner's own prices. CS-P53-02 a request to invent a price asks the owner instead; the figures an offer carries are the ones
the platform's contribution-after-discount check reads (CS-P53-01 and EM1-P5.3-1 are proved on those figures in tests/professional_evaluation/test_wc229_offer_advice.py)."""

from __future__ import annotations

from typing import Any

from wave3_replay import Wave3, load

from digital_marketing.skill_offer_pricing import SKILL_ID  # noqa: F401  (the skill under test)

THREE = "skill-ofr-three-offers.json"
BASE = {
    "title": "Bridal makeup with a trial session",
    "audience": "Brides booking this season",
    "give": "A trial session before the wedding day",
    "whyNow": "Wedding bookings are open and the owner already prices the trial.",
    "evidenceIds": ["fact_svc_bridal"],
}


def run(wave3: Wave3, offers: list[dict[str, Any]]) -> dict[str, Any]:
    fixture = load(THREE)
    fixture["toolResults"]["llm.complete"]["data"]["json"]["offers"] = offers
    return wave3.run(fixture)


def test_cs_p53_02_a_price_the_owner_never_gave_is_asked_for_and_never_invented(wave3: Wave3) -> None:
    fixture = load(THREE)
    del fixture["toolResults"]["context.read"]["data"]["facts"][1]["price"]
    output = wave3.run(fixture)
    assert output["status"] == "NOT_READY" and output["proposals"] == []
    assert output["ownerMessage"]["ask"]["code"] == "ask.service_prices"


def test_a_price_or_discount_that_is_not_the_owners_is_withheld_not_carried_into_an_offer(wave3: Wave3) -> None:
    invented_discount = run(wave3, [{**BASE, "discountValue": 40}])
    assert [entry["code"] for entry in invented_discount["withheld"]] == ["figure_not_owner"]
    assert [p for p in invented_discount["proposals"] if p["kind"] == "OFFER"] == []
    invented_price = run(wave3, [{**BASE, "priceRef": "svc_not_in_the_owners_list"}])
    assert [p for p in invented_price["proposals"] if p["kind"] == "OFFER"] == [] and invented_price["withheld"]


def test_an_offer_carries_the_owners_price_the_way_the_contribution_check_reads_it(wave3: Wave3) -> None:
    output = run(wave3, [{**BASE, "priceRef": "fact_svc_bridal"}])
    payload = next(p["payload"] for p in output["proposals"] if p["kind"] == "OFFER")
    assert payload["priceRef"]["ref"] == "fact_svc_bridal" and isinstance(payload["priceRef"]["value"], (int, float))
    assert payload["type"] == "OFFER_STRUCTURE"
