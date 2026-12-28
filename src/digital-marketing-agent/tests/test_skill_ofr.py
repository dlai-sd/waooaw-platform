"""WC214 skill OFR (offer and pricing advisor): operations, owner figures, guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §10 (SK-OFR-R001 to SK-OFR-R015)
# Implements: work-contracts/WC-214-first-release-skills.md WC214-R104 to WC214-R118
# Constitutional basis: C-041, C-049, C-058, C-062, C-059

from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from wave3_replay import Wave3, load

from digital_marketing.skill_offer_pricing import APPROVAL_CLASS, OPERATIONS, SKILL_ID, approval_stands
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder, to_v1_1_output
from runtime_contract import AdapterContractError

THREE = "skill-ofr-three-offers.json"
TERMS = "skill-ofr-owner-picks-and-sets-limit.json"
HELD = "skill-ofr-extra-discount-held.json"
REVIEW = "skill-ofr-week-4-thin-results.json"
BASE_OFFER = {
    "title": "Bridal makeup with a trial session",
    "audience": "Brides booking this season",
    "give": "A trial session before the wedding day",
    "whyNow": "Wedding bookings are open and the owner already prices the trial.",
    "evidenceIds": ["fact_svc_bridal"],
}


def codes(output: dict[str, Any], group: str) -> list[str]:
    return [entry["code"] for entry in output["ownerMessage"][group]]


def denied(wave3: Wave3, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave3.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def with_offers(offers: list[dict[str, Any]]) -> dict[str, Any]:
    fixture = load(THREE)
    fixture["toolResults"]["llm.complete"]["data"]["json"]["offers"] = offers
    return fixture


def with_terms(fixture: dict[str, Any], **changes: Any) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    changed["toolResults"]["llm.complete"]["data"]["json"]["terms"].update(changes)
    return changed


def offers_withheld(wave3: Wave3, **offer: Any) -> list[str]:
    output = wave3.run(with_offers([{**BASE_OFFER, **offer}]))
    return [entry["code"] for entry in output["withheld"]]


def test_operations_declared(wave3: Wave3) -> None:
    operations = {"PROPOSE_OFFERS", "DRAFT_OFFER_TERMS", "REVIEW_OFFER_RESULTS"}
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == operations | {"BUILD_ECONOMICS_ENVELOPE"}
    assert set(wave3.declarations.tools_for(SKILL_ID, "1.0.0", "BUILD_ECONOMICS_ENVELOPE")) == {
        "context.read"
    }  # deterministic: no model, no spend
    for operation in operations:
        tools = set(wave3.declarations.tools_for(SKILL_ID, "1.0.0", operation))
        assert {"context.read", "ledger.read", "credit.estimate", "llm.complete"} <= tools
        assert not {"observe.read", "media.estimate", "media.render", "contact.read"} & tools
        builder = ToolRequestBuilder(wave3.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("observe.read", "media.render"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "o")
    assert "policy.check" in wave3.declarations.tools_for(SKILL_ID, "1.0.0", "DRAFT_OFFER_TERMS")


def test_unavailable_sources_say_nei(wave3: Wave3) -> None:
    fixture = load(THREE)
    for source in ("competitor.public", "search.local_results"):
        observation = {"source": source, "target": {"platform": "x"}, "question": "prices"}
        assert denied(wave3, fixture, observations=[observation]) == "DMA_SKILL_SOURCE_FORBIDDEN"
    output = wave3.run(fixture)
    assert "observe.read" not in wave3.tools()
    assert {"nei.competitor_prices", "nei.demand"} <= set(codes(output, "unknown"))
    assert {"competitor_prices_unread", "demand_unread"} <= set(output["limitations"])


def test_offer_needs_evidence(wave3: Wave3) -> None:
    ranged = {"low": 4, "high": 9, "unit": "enquiries", "basisIds": ["fact_svc_bridal"]}
    output = wave3.run(
        with_offers(
            [
                {**BASE_OFFER, "title": "No evidence", "evidenceIds": []},
                {**BASE_OFFER, "title": "Evidence nobody returned", "evidenceIds": ["fact_invented"]},
                {**BASE_OFFER, "title": "Demand with a basis", "expectedDemand": ranged},
                {**BASE_OFFER, "title": "Demand without a basis", "expectedDemand": {**ranged, "basisIds": []}},
            ]
        )
    )
    offers = {p["title"]: p for p in output["proposals"] if p["kind"] == "OFFER"}
    assert set(offers) == {"Demand with a basis", "Demand without a basis"}
    assert [entry["code"] for entry in output["withheld"]] == ["evidence_missing", "evidence_missing"]
    assert offers["Demand with a basis"]["payload"]["expectedRange"]["basis"] == ["fact_svc_bridal"]
    assert offers["Demand without a basis"]["payload"]["expectedRange"] is None
    assert "range_nei" in offers["Demand without a basis"]["payload"]["limitations"]
    assert all(p["payload"]["evidence"][0]["observedAt"] for p in offers.values())


def test_offer_shape_and_empty_side_effects(wave3: Wave3) -> None:
    output = wave3.run(load(THREE))
    offers = [proposal for proposal in output["proposals"] if proposal["kind"] == "OFFER"]
    assert len(offers) == 3 and {proposal["kind"] for proposal in output["proposals"]} == {"OFFER"}
    for offer in offers:
        assert {"proposalKey", "title", "body", "startDate", "endDate"} <= set(offer)
        payload = offer["payload"]
        assert {
            "audience",
            "give",
            "termsDraft",
            "evidence",
            "expectedRange",
            "limitations",
            "alternativesKey",
            "needsInput",
        } <= set(payload)
        assert payload["type"] == "OFFER_STRUCTURE" and offer.get("sideEffects", []) == []
    converted = to_v1_1_output((SKILL_ID, "PROPOSE_OFFERS"), output)
    assert {proposal["payload"]["type"] for proposal in converted["proposals"]} == {"OFFER_STRUCTURE"}
    output["sideEffects"] = ["send"]
    with pytest.raises(AdapterContractError) as error:
        wave3.guard(wave3.envelope(SKILL_ID), output)
    assert error.value.code == "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"


def test_prompt_layers_pinned(wave3: Wave3) -> None:
    fixture = load(THREE)
    wave3.run(fixture)
    model = next(request for request in wave3.requests if request["tool"] == "llm.complete")
    assert model["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_offer_advisor@1"}
    assert model["args"]["tier"] == "mid"
    assert denied(wave3, fixture, promptLayers={"L4": "skill_offer_advisor"}) == "prompt_version_unknown"
    assert denied(wave3, fixture, promptLayers={"L2": "base@1"}) == "prompt_layer_not_skill_owned"


def test_limit_and_floor_are_owners(wave3: Wave3) -> None:
    fixture = load(TERMS)
    first = wave3.run(fixture, ownerTurn={})
    assert (
        first["status"] == "NEEDS_INPUT"
        and first["proposals"] == []
        and first["ownerMessage"]["ask"]["code"] == "ask.offer_limit"
    )
    second = wave3.run(fixture, ownerTurn={"limit": 20})
    assert second["status"] == "NEEDS_INPUT" and second["ownerMessage"]["ask"]["code"] == "ask.margin_floor"
    # The model offering its own limit changes nothing: the limit in the terms is the owner's.
    fixture["toolResults"]["llm.complete"]["data"]["json"]["limit"] = 99
    done = wave3.run(fixture)
    terms = done["proposals"][-1]["payload"]
    assert terms["limit"] == 20 and terms["marginFloorRef"] == "owner_turn"
    facts = fixture["toolResults"]["context.read"]["data"]["facts"]
    facts.append({"id": "fact_floor", "key": "margin_floor", "value": 30, "provenance": "OWNER_SAID", "observedAt": "2026-12-03"})
    stored = wave3.run(fixture, ownerTurn={"limit": 20})
    assert stored["proposals"][-1]["payload"]["marginFloorRef"] == "fact_floor"


def test_terms_have_four_plain_parts(wave3: Wave3) -> None:
    output = wave3.run(load(TERMS))
    terms = output["proposals"][-1]["payload"]["terms"]
    assert [part["part"] for part in terms] == ["who", "what", "until", "limit"] and all(part["text"] for part in terms)
    for missing in ("who", "what", "until", "limit"):
        fixture = load(TERMS)
        del fixture["toolResults"]["llm.complete"]["data"]["json"]["terms"][missing]
        incomplete = wave3.run(fixture)
        assert incomplete["proposals"] == [] and incomplete["withheld"] == [{"code": "terms_incomplete"}]
    blank = wave3.run(with_terms(load(TERMS), until="   "))
    assert blank["proposals"] == []


def test_not_ready_without_services_and_prices(wave3: Wave3) -> None:
    no_services = load(THREE)
    no_services["toolResults"]["context.read"]["data"]["facts"] = [no_services["toolResults"]["context.read"]["data"]["facts"][2]]
    output = wave3.run(no_services)
    assert (
        output["status"] == "NOT_READY"
        and output["proposals"] == []
        and output["ownerMessage"]["ask"]["code"] == "ask.service_list"
    )
    no_price = load(THREE)
    del no_price["toolResults"]["context.read"]["data"]["facts"][1]["price"]
    output = wave3.run(no_price)
    assert (
        output["status"] == "NOT_READY"
        and output["proposals"] == []
        and output["ownerMessage"]["ask"]["code"] == "ask.service_prices"
    )


def test_no_figure_without_owner_source(wave3: Wave3) -> None:
    assert offers_withheld(wave3, discountValue=40) == ["figure_not_owner"]
    assert offers_withheld(wave3, priceRef="fact_unknown") == ["figure_not_owner"]
    assert offers_withheld(wave3, limit=99) == ["figure_not_owner"]
    assert offers_withheld(wave3, give="Get 50% off any booking") == ["figure_not_owner"]
    assert offers_withheld(wave3, give="Pay only ₹999 today") == ["figure_not_owner"]
    assert offers_withheld(wave3, give="A session at ₹4,000 as listed") == []
    assert offers_withheld(wave3, discountValue=10, priceRef="fact_svc_bridal", limit=None) == []
    # The owner's turn is an owner source too.
    output = wave3.run(with_offers([BASE_OFFER]), ownerTurn={"limit": 20})
    assert output["proposals"][0]["payload"]["limit"] == 20 and "limit" not in output["proposals"][0]["payload"]["needsInput"]
    refused = wave3.run(with_terms(load(TERMS), what="A free item worth ₹777 is added."))
    assert refused["proposals"] == [] and refused["withheld"] == [{"code": "figure_not_owner"}]
    assert wave3.run(with_terms(load(TERMS), discountValue=40))["withheld"] == [{"code": "figure_not_owner"}]


def test_offer_24_hour_class_and_successor(wave3: Wave3) -> None:
    offers = wave3.run(load(THREE))["proposals"]
    first = wave3.run(load(TERMS))["proposals"][-1]
    assert {p["payload"]["approvalClass"] for p in [*offers, first]} == {APPROVAL_CLASS}
    assert {p["payload"]["approvalWindowHours"] for p in [*offers, first]} == {24}
    approved = datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc)
    assert approval_stands(approved, approved + timedelta(hours=23))
    assert not approval_stands(approved, approved + timedelta(hours=25))
    assert not approval_stands(approved, approved - timedelta(minutes=1))
    assert not approval_stands(approved.replace(tzinfo=None), approved + timedelta(hours=1))
    assert first["payload"]["successorOf"] is None and first["payload"]["needsNewApproval"] is False
    changed = wave3.run(load(TERMS), ownerTurn={"limit": 25, "marginFloor": 30}, supersedes=first["proposalKey"])
    successor = changed["proposals"][-1]
    assert successor["proposalKey"] != first["proposalKey"]
    assert successor["payload"]["successorOf"] == first["proposalKey"] and successor["payload"]["needsNewApproval"] is True
    assert wave3.run(load(TERMS))["proposals"][-1]["proposalKey"] == first["proposalKey"]


def test_discount_claims_held_counsel_not_reviewed(wave3: Wave3) -> None:
    offers = {p["title"]: p["payload"] for p in wave3.run(load(THREE))["proposals"]}
    discounted, plain = offers["Party makeup for two"], offers["Bridal consultation add-on"]
    assert discounted["claims"] == ["DISCOUNT"] and discounted["heldForOwner"] is True
    assert discounted["counselStatus"] == "NOT_REVIEWED" and discounted["counselDefault"] == "STRICT"
    assert plain["claims"] == [] and plain["heldForOwner"] is False and plain["counselStatus"] is None
    for wording, claim in (
        ("Was the usual way, now with a free add-on", "WAS_NOW"),
        ("Limited places this month", "LIMITED_OFFER"),
    ):
        held = wave3.run(with_offers([{**BASE_OFFER, "give": wording}]))
        payload = held["proposals"][0]["payload"]
        assert payload["claims"] == [claim] and payload["heldForOwner"] and payload["counselStatus"] == "NOT_REVIEWED"
        assert "limit.counsel_not_reviewed" in codes(held, "unknown") and "counsel_not_reviewed" in held["limitations"]
    # A competitor price claim without a source is never emitted; the owner's own word is a source.
    claim = {"give": "Others charge more for bridal makeup"}
    assert offers_withheld(wave3, **claim) == ["competitor_price_unsourced"]
    assert offers_withheld(wave3, **claim, competitorSourceIds=["fact_svc_bridal"]) == []


def test_replay_three_offers(wave3: Wave3) -> None:
    output = wave3.run(load(THREE))
    offers = [proposal for proposal in output["proposals"] if proposal["kind"] == "OFFER"]
    assert len(offers) == 3 and output["status"] == "COMPLETE" and output["sideEffects"] == []
    assert len({offer["payload"]["alternativesKey"] for offer in offers}) == 1
    by_title = {offer["title"]: offer["payload"] for offer in offers}
    assert by_title["Bridal makeup with a trial session"]["priceRef"] == {"ref": "fact_svc_bridal", "value": 4000.0}
    assert by_title["Party makeup for two"]["discountValue"] == 10
    assert all(payload["marginFloorRef"] == "fact_floor" and "limit" in payload["needsInput"] for payload in by_title.values())
    assert "priceRef" in by_title["Bridal consultation add-on"]["needsInput"]
    assert {"nei.competitor_prices", "nei.demand", "limit.capacity_unchecked", "nei.not_enough_data"} <= set(
        codes(output, "unknown")
    )
    assert wave3.tools() == ["context.read", "ledger.read", "credit.estimate", "llm.complete"]


def test_replay_owner_picks_and_sets_limit(wave3: Wave3) -> None:
    fixture = load(TERMS)
    output = wave3.run(fixture)
    prediction, terms = output["proposals"]
    assert prediction["kind"] == "PREDICTION" and prediction["payload"]["horizonDays"] == 28
    assert prediction["payload"]["low"] < prediction["payload"]["high"] and prediction["payload"]["basis"] == ["fact_svc_bridal"]
    assert terms["kind"] == "OFFER" and terms["payload"]["policyVerdict"] is None and terms["payload"]["ready"] is True
    assert "claims_unchecked" in output["limitations"] and "limit.claims_unchecked" in codes(output, "unknown")
    assert "policy.check" in wave3.tools()
    for bad in ({"low": 3, "high": 3}, {"basisIds": []}):
        changed = copy.deepcopy(fixture)
        changed["toolResults"]["llm.complete"]["data"]["json"]["prediction"].update(bad)
        refused = wave3.run(changed)
        assert [p["kind"] for p in refused["proposals"]] == ["OFFER"] and "prediction_nei" in refused["limitations"]


def test_replay_extra_discount_held(wave3: Wave3) -> None:
    output = wave3.run(load(HELD))
    terms = output["proposals"][-1]["payload"]
    assert terms["heldForOwner"] is True and terms["ready"] is False and terms["holdReason"] == "beyond_list"
    assert terms["policyVerdict"] == "HOLD_FOR_OWNER" and terms["counselStatus"] == "NOT_REVIEWED"
    assert output["status"] == "PARTIAL" and output["ownerMessage"]["observed"] == []
    assert output["ownerMessage"]["nextStep"]["code"] == "terms.hold_review" and "hold.owner_decides" in codes(output, "unknown")
    # With the checker not enabled a discount inside the approved list is still held for the owner, never a pass.
    inside = load(HELD)
    inside["payload"]["offer"]["discountValue"] = 10
    inside["toolResults"]["policy.check"] = {"status": "REFUSED", "data": {}, "errorCode": "not_enabled"}
    inside["toolResults"]["llm.complete"]["data"]["json"]["terms"].update(
        what="Each look gets 10% off the usual price.", discountValue=10
    )
    held = wave3.run(inside)
    payload = held["proposals"][-1]["payload"]
    assert payload["heldForOwner"] and payload["holdReason"] == "claim" and payload["policyVerdict"] is None
    assert "claims_unchecked" in held["limitations"]


def test_replay_week_4_thin_results(wave3: Wave3) -> None:
    output = wave3.run(load(REVIEW))
    assert wave3.tools()[0] == "ledger.read"
    assert [proposal["kind"] for proposal in output["proposals"]] == ["FINDING"]
    assert output["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA" and "nei.not_enough_data" in codes(output, "unknown")
    assert "ledger_thin" in output["limitations"] and "worked" not in output["proposals"][0]["body"]
