"""WC214 skill 18 (agency operations): the status of one client relationship; no skill reads across relationships."""

# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §10 (SK-18-R001 to SK-18-R007, R011 to R014)
# Implements: work-contracts/WC-214-first-release-skills.md WC214-R119 to WC214-R125, R129 to R132
# Constitutional basis: C-034, C-041, C-049, C-062, C-059

from __future__ import annotations

import copy
import json
from typing import Any

import pytest
from wave3_replay import Wave3, load, load_fragment

from digital_marketing.skill_agency_operations import OPERATIONS, PAYLOAD_TYPES, SKILL_ID, STEPPED_OPERATIONS, delivery_shares
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

STATUS = "skill-ag-client-status-single-relationship.json"
REFUSED = "skill-ag-portfolio-read-refused.json"
NOT_AGENCY = "skill-ag-not-an-agency.json"
BLOCKED = ("BUILD_PORTFOLIO_VIEW", "ESTIMATE_CAPACITY", "REVIEW_AGENCY_RHYTHM")


def codes(output: dict[str, Any], group: str) -> list[str]:
    return [entry["code"] for entry in output["ownerMessage"][group]]


def denied(wave3: Wave3, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave3.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def finding(output: dict[str, Any]) -> dict[str, Any]:
    return next(proposal for proposal in output["proposals"] if proposal["kind"] == "FINDING")


def test_operations_declared(wave3: Wave3) -> None:
    assert [operation for skill, operation in OPERATIONS if skill == SKILL_ID] == ["BUILD_CLIENT_STATUS"]
    tools = set(wave3.declarations.tools_for(SKILL_ID, "1.0.0", "BUILD_CLIENT_STATUS"))
    assert tools == {"context.read", "ledger.read", "llm.complete", "credit.estimate"}
    builder = ToolRequestBuilder(wave3.declarations, SKILL_ID, "1.0.0", "BUILD_CLIENT_STATUS")
    for undeclared in ("observe.read", "media.estimate", "media.render", "contact.read", "policy.check"):
        with pytest.raises(ToolNotDeclaredError):
            builder(undeclared, {}, "read", "not declared", False, "o")


def test_status_rows_need_evidence(wave3: Wave3) -> None:
    fixture = load(STATUS)
    output = wave3.run(fixture)
    rows = {row["item"]: row for row in finding(output)["payload"]["rows"]}
    assert list(rows) == ["profile", "goal.reach", "goal.enquiries", "connection.instagram", "approvals_pending"]
    entries = {entry["id"]: entry for kind in fixture["toolResults"]["context.read"]["data"].values() for entry in kind}
    for row in rows.values():
        if row["sourceId"] is not None:
            source = entries[row["sourceId"]]
            assert (row["provenance"], row["observedAt"]) == (source["provenance"], source["observedAt"])
        else:
            assert row["value"] == "not measured" and row["provenance"] is None and row["observedAt"] is None
    assert rows["goal.reach"]["value"] == "1200" and rows["connection.instagram"]["value"] == "ready"
    assert rows["goal.enquiries"]["value"] == rows["approvals_pending"]["value"] == "not measured"
    # An entry with no date is not evidence: its row reads "not measured" instead of being filled in.
    del fixture["toolResults"]["context.read"]["data"]["goals"][0]["observedAt"]
    undated = {row["item"]: row for row in finding(wave3.run(fixture))["payload"]["rows"]}
    assert undated["goal.reach"]["value"] == "not measured" and undated["goal.reach"]["sourceId"] is None


def test_finding_shape_and_empty_side_effects(wave3: Wave3) -> None:
    output = wave3.run(load(STATUS))
    assert [proposal["kind"] for proposal in output["proposals"]] == ["FINDING"]
    proposal = output["proposals"][0]
    assert proposal["payload"]["type"] == "CLIENT_STATUS_FINDING" and proposal["payload"]["relationshipRef"] == "rel_client_a"
    assert proposal.get("sideEffects", []) == [] and output["sideEffects"] == []
    output["sideEffects"] = ["send"]
    with pytest.raises(AdapterContractError) as error:
        wave3.guard(wave3.envelope(SKILL_ID), output)
    assert error.value.code == "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"
    assert denied(wave3, load(STATUS), relationshipRef=None) == "DMA_AGENCY_RELATIONSHIP_REQUIRED"


def test_prompt_layers_pinned(wave3: Wave3) -> None:
    fixture = load(STATUS)
    wave3.run(fixture)
    model = next(request for request in wave3.requests if request["tool"] == "llm.complete")
    assert model["args"]["promptLayers"] == {"L3": "domain_digital_marketing_agency@1", "L4": "skill_agency_operations@1"}
    assert denied(wave3, fixture, promptLayers={"L4": "skill_agency_operations"}) == "prompt_version_unknown"
    assert (
        denied(wave3, fixture, promptLayers={"L1": "base@1", "L4": "skill_agency_operations@1"}) == "prompt_layer_not_skill_owned"
    )


def test_prediction_only_with_baseline(wave3: Wave3) -> None:
    prediction = {
        "metric": "delivery_score", "low": 0.5, "high": 0.8, "unit": "share", "confidence": "low", "horizonDays": 30,
        "basisIds": ["goal_reach"],
    }  # fmt: skip
    fixture = load(STATUS)
    fixture["toolResults"]["llm.complete"]["data"]["json"]["prediction"] = prediction
    with_baseline = wave3.run(fixture)
    assert [p["kind"] for p in with_baseline["proposals"]] == ["PREDICTION", "FINDING"]
    payload = with_baseline["proposals"][0]["payload"]
    assert (payload["low"], payload["high"], payload["horizonDays"], payload["basis"]) == (0.5, 0.8, 30, ["goal_reach"])
    assert payload["confidence"] == "low"
    # No delivered or due items and no delivery-score goal: no baseline, so NEI and nothing recorded.
    bare = wave3.run(fixture, deliveryItems=[])
    assert [p["kind"] for p in bare["proposals"]] == ["FINDING"] and "nei.delivery_score_prediction" in codes(bare, "unknown")
    # A goal that carries a baseline for the delivery score is a baseline too.
    fixture["toolResults"]["context.read"]["data"]["goals"].append(
        {"id": "goal_delivery", "key": "delivery_score", "baseline": "0.6", "provenance": "OBSERVED", "observedAt": "2026-12-02"}
    )
    assert wave3.run(fixture, deliveryItems=[])["proposals"][0]["kind"] == "PREDICTION"
    for bad in ({"low": 0.7, "high": 0.7}, {"basisIds": []}):
        changed = copy.deepcopy(fixture)
        changed["toolResults"]["llm.complete"]["data"]["json"]["prediction"].update(bad)
        assert [p["kind"] for p in wave3.run(changed)["proposals"]] == ["FINDING"]


def test_ledger_thin_not_enough_data(wave3: Wave3) -> None:
    fixture = load(STATUS)
    output = wave3.run(fixture)
    assert wave3.tools()[0] == "ledger.read"
    assert finding(output)["payload"]["ledger"] == {"state": "NOT_ENOUGH_DATA"} and "nei.not_enough_data" in codes(
        output, "unknown"
    )
    assert "LESSON" not in {proposal["kind"] for proposal in output["proposals"]}
    fixture["toolResults"]["ledger.read"]["data"] = {
        "status": "ok",
        "results": [{"id": "ledger_r1", "provenance": "OBSERVED", "observedAt": "2027-01-05"}],
    }
    read = wave3.run(fixture)
    assert finding(read)["payload"]["ledger"] == {"state": "RESULTS"} and "nei.not_enough_data" not in codes(read, "unknown")


def test_blocked_operations_not_exposed(wave3: Wave3) -> None:
    fragment = load_fragment(SKILL_ID)
    declared = {entry["operation"] for entry in fragment["declarations"]}
    for operation in BLOCKED:
        assert (SKILL_ID, operation) not in OPERATIONS and (SKILL_ID, operation) not in STEPPED_OPERATIONS
        assert (SKILL_ID, operation) not in PAYLOAD_TYPES and operation not in declared
        assert wave3.declarations.tools_for(SKILL_ID, "1.0.0", operation) == {}
        # The router passes it on, and the adapter's lookup in OPERATIONS then refuses it as domain input denied.
        assert wave3.router.start(wave3.envelope(SKILL_ID), {"operation": operation, "relationshipRef": "rel_client_a"}) is None
        with pytest.raises(KeyError):
            wave3.operations[(SKILL_ID, operation)]({})


def test_client_delivery_shares_counts_only_not_measured(wave3: Wave3) -> None:
    fixture = load(STATUS)
    output = wave3.run(fixture)
    shares = finding(output)["payload"]["deliveryShares"]
    assert shares == {
        "delivered": 2, "due": 3, "deliveredShare": 0.6667,
        "firstAnswered": 2, "enquiries": 4, "firstAnsweredShare": 0.5, "replyTargetMinutes": 60,
    }  # fmt: skip
    base = {"deliveryItems": [], "enquiryEvents": [], "replyTargetMinutes": None}
    assert delivery_shares(base)["deliveredShare"] == delivery_shares(base)["firstAnsweredShare"] == "not measured"
    events = [{"enquiryId": "enq_1", "firstReplyMinutes": 10}]
    assert delivery_shares({**base, "enquiryEvents": events})["firstAnsweredShare"] == "not measured"  # no target
    assert delivery_shares({**base, "enquiryEvents": events, "replyTargetMinutes": 60})["firstAnsweredShare"] == 1.0
    unanswered = [{"enquiryId": "enq_1", "firstReplyMinutes": None}]
    assert delivery_shares({**base, "enquiryEvents": unanswered, "replyTargetMinutes": 60})["firstAnsweredShare"] == 0.0
    assert "nei.delivery_share" in codes(wave3.run(fixture, deliveryItems=[]), "unknown")
    # Counts and shares for this one client only: no agency mean, no list of clients below target.
    text = json.dumps(output).lower()
    assert "mean" not in text and "belowtarget" not in text and "rel_client_b" not in text
    assert denied(wave3, fixture, replyTargetMinutes=0) == "DMA_AGENCY_TARGET_INVALID"


def test_replay_portfolio_read_refused(wave3: Wave3) -> None:
    fixture = load(REFUSED)
    output = wave3.run(fixture)
    assert wave3.requests == [] and output["status"] == "NOT_READY" and output["proposals"] == []
    assert output["limitations"] == ["scope_denied"]
    unknown = {entry["code"]: entry["params"] for entry in output["ownerMessage"]["unknown"]}
    assert unknown == {
        "nei.one_relationship": {"rule": "one_relationship_per_business"},
        "nei.portfolio_view": {"owner": "platform_composed_view"},
    }
    assert "rel_client_b" not in json.dumps(output)
    everyone = wave3.run(fixture, requestedRelationshipRefs=[], allClients=True)
    assert everyone["limitations"] == ["scope_denied"] and wave3.requests == []
    # The platform's own answer is the same refusal, and nothing of another relationship was ever requested.
    own = wave3.run(load(STATUS), requestedRelationshipRefs=["rel_client_a"])
    assert own["status"] != "NOT_READY"
    assert all("rel_client_b" not in json.dumps(request) for request in wave3.requests)
    platform_refused = load(STATUS)
    platform_refused["toolResults"]["context.read"] = fixture["toolResults"]["context.read"]
    assert wave3.run(platform_refused)["limitations"] == ["scope_denied"]


def test_replay_not_an_agency(wave3: Wave3) -> None:
    output = wave3.run(load(NOT_AGENCY))
    assert output["status"] == "NOT_READY" and output["proposals"] == []
    assert output["ownerMessage"]["unknown"][0]["params"] == {"reason": "agency_unconfirmed"}
    assert output["ownerMessage"]["ask"]["code"] == "ask.account_mode"
    unconfirmed = load(STATUS)
    unconfirmed["toolResults"]["context.read"]["data"]["profile"][0]["state"] = "PROPOSED"
    assert wave3.run(unconfirmed)["status"] == "NOT_READY"


def test_replay_client_status_single_relationship(wave3: Wave3) -> None:
    output = wave3.run(load(STATUS))
    assert [proposal["kind"] for proposal in output["proposals"]] == ["FINDING"] and output["status"] == "COMPLETE"
    payload = finding(output)["payload"]
    assert payload["relationshipRef"] == "rel_client_a" and "portfolio_unseen" in output["limitations"]
    assert "nei.other_clients" in codes(output, "unknown")
    assert {
        "item": "goal.enquiries",
        "value": "not measured",
        "provenance": None,
        "observedAt": None,
        "sourceId": None,
    } in payload["rows"]
    assert wave3.tools() == ["ledger.read", "context.read", "credit.estimate", "llm.complete"]
    assert output["ownerMessage"]["nextStep"]["code"] == "status.review"
