"""WC218 skill P7 (website development): the four operations, their guard rails, the site health score and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §6 Skill P7 (SK-P7-R001 to SK-P7-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R218 to WC218-R232
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
import json
from typing import Any

import pytest
from wave5d_replay import Wave5D, build_wave5d, codes, kinds, load, walk

from digital_marketing.owner_message import find_owner_prose, validate_owner_message
from digital_marketing.skill_website import (
    AUDIT,
    DECLARED,
    LANDING,
    OPERATIONS,
    PHASES,
    PREPARE,
    REVIEW,
    SKILL_ID,
    site_health,
)
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

WEEK_1 = "wave5/skill-p7-week-1-audit.json"
NO_SITE = "wave5/skill-p7-week-1-no-site.json"
WEEK_4 = "wave5/skill-p7-week-4-change-package.json"
POLICY_DOWN = "wave5/skill-p7-month-2-policy-down.json"
CONTACT = "site:rupali.example#contact_path"
LEDGER_READY = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {"id": "ledger_r1", "provenance": "OBSERVED", "observedAt": "2026-12-01", "metric": "basics_open", "value": 4}
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_1", "provenance": "OBSERVED", "observedAt": "2026-12-05"}],
    },
}
FORBIDDEN_OPERATION_WORDS = ("build", "host", "deploy", "publish")


@pytest.fixture
def wave5d(monkeypatch: pytest.MonkeyPatch) -> Wave5D:
    return build_wave5d(monkeypatch)


def model(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def facts(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = fixture["toolResults"]["context.read"]["data"]["facts"]
    return result


def site_facts(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = fixture["toolResults"]["observe.read:site.audit"]["data"]["facts"]
    return result


def without_fact(fixture: dict[str, Any], key: str) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    changed["toolResults"]["context.read"]["data"]["facts"] = [fact for fact in facts(fixture) if fact["key"] != key]
    return changed


def audit_with(**changes: Any) -> dict[str, Any]:
    fixture = load(WEEK_1)
    model(fixture)["items"][0].update(changes)
    return fixture


def package_with(**changes: Any) -> dict[str, Any]:
    fixture = load(WEEK_4)
    model(fixture)["changes"][0].update(changes)
    return fixture


def review_fixture(ledger: dict[str, Any] | None = None) -> dict[str, Any]:
    fixture = load(WEEK_1)
    fixture["operation"] = REVIEW
    fixture["toolResults"]["context.read"]["data"]["facts"] = [
        {"id": "fact_count", "key": "site_enquiry_count", "value": 3, "provenance": "OWNER_SAID", "observedAt": "2026-12-08"}
    ]
    fixture["toolResults"]["llm.complete"]["data"]["json"] = {}
    if ledger is not None:
        fixture["toolResults"]["ledger.read"] = ledger
    return fixture


def withheld(output: dict[str, Any]) -> list[str]:
    return [entry["code"] for entry in output["withheld"]]


def plan_items(output: dict[str, Any]) -> list[dict[str, Any]]:
    return [p for p in output["proposals"] if p["kind"] == "FINDING" and p["payload"]["state"] == "PLAN_ITEM"]


def finding(output: dict[str, Any], state: str) -> dict[str, Any]:
    return next(p["payload"] for p in output["proposals"] if p["kind"] == "FINDING" and p["payload"]["state"] == state)


def denied(wave5d: Wave5D, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave5d.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def test_operations_declared(wave5d: Wave5D) -> None:
    names = {AUDIT, PREPARE, LANDING, REVIEW}
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == names
    assert PHASES == {
        AUDIT: ("O", "I", "E", "S", "A"),
        PREPARE: ("E", "A"),
        LANDING: ("I", "E", "S", "A"),
        REVIEW: ("O", "I", "E", "M"),
    }
    for operation in names:
        assert wave5d.declarations.tools_for(SKILL_ID, "1.0.0", operation) == DECLARED[operation]
    assert set(DECLARED[AUDIT]) == {"context.read", "ledger.read", "observe.read", "llm.complete", "credit.estimate"}
    assert set(DECLARED[PREPARE]) == {
        "context.read",
        "ledger.read",
        "llm.complete",
        "media.estimate",
        "policy.check",
        "credit.estimate",
    }
    assert set(DECLARED[LANDING]) == set(DECLARED[PREPARE]) | {"media.render"}
    assert set(DECLARED[REVIEW]) == set(DECLARED[AUDIT])
    assert not [word for word in FORBIDDEN_OPERATION_WORDS for name in names if word in name.lower()]
    for tool in ("website.publish", "website.build", "host.deploy", "contact.read", "web.analytics"):
        builder = ToolRequestBuilder(wave5d.declarations, SKILL_ID, "1.0.0", PREPARE)
        with pytest.raises(ToolNotDeclaredError):
            builder(tool, {}, "read", "not declared", False, "x")
    for name in (WEEK_1, WEEK_4, POLICY_DOWN):
        output = wave5d.run(load(name))
        text = json.dumps([wave5d.requests, output["proposals"]]).lower()
        assert not [word for word in ("deploy", "publish_site", "host_site", "website.publish") if word in text]


def test_only_site_audit_and_nei(wave5d: Wave5D) -> None:
    named = ["competitor.public", "web.analytics", {"source": "search_console"}]
    output = wave5d.run(load(WEEK_1), observations=named)
    sources = [request["args"]["source"] for request in wave5d.requests if request["tool"] == "observe.read"]
    assert sources == ["site.audit"]
    assert [r["args"]["target"] for r in wave5d.requests if r["tool"] == "observe.read"] == [{"url": "https://rupali.example"}]
    assert "source.not_observable_yet" in codes(output, "unknown")
    assert {"nei.policy_pages_unknown", "nei.tracking_unknown"} <= set(codes(output, "unknown"))
    owned = load(WEEK_1)
    facts(owned).append(
        {
            "id": "fact_policy",
            "key": "policy_pages",
            "value": "present",
            "band": "pass",
            "provenance": "OWNER_SAID",
            "observedAt": "2026-12-09",
        }
    )
    assert "nei.policy_pages_unknown" not in codes(wave5d.run(owned), "unknown")
    failed = load(WEEK_1)
    failed["toolResults"]["observe.read:site.audit"] = {"status": "FAILED", "errorCode": "source_unavailable"}
    output = wave5d.run(failed)
    health = finding(output, "HEALTH")["health"]
    assert (
        health["value"] is None
        and "source.unavailable" in codes(output, "unknown")
        and "source_unavailable" in output["limitations"]
    )
    assert output["status"] == "PARTIAL" and not any(isinstance(value, float) for _, value in walk(output["proposals"]))
    assert denied(wave5d, load(WEEK_1), siteRef="not an address").startswith("DMA_")


def test_evidence_rule(wave5d: Wave5D) -> None:
    output = wave5d.run(load(WEEK_1))
    for proposal in plan_items(output):
        payload = proposal["payload"]
        assert payload["evidence"][0]["provenance"] == "OBSERVED" and payload["evidence"][0]["observedAt"]
        assert payload["decision"] == "FIX" and payload["decisionProvenance"] == "INFERRED" and payload["decisionEvidence"]
    unknown = wave5d.run(audit_with(evidenceIds=["site:rupali.example#invented"]))
    assert "evidence_missing" in withheld(unknown) and len(plan_items(unknown)) == 1
    assert "decision_invalid" in withheld(wave5d.run(_with_decision("INVENT")))
    package = wave5d.run(load(WEEK_4))
    packaged = finding(package, "PACKAGE")
    assert packaged["evidence"][0]["id"] == CONTACT and packaged["afterProvenance"] == "INFERRED"
    assert "evidence_missing" in withheld(wave5d.run(package_with(evidenceIds=["fact_invented"])))
    page = load(POLICY_DOWN)
    model(page)["page"]["sentences"][0]["factIds"] = []
    assert "evidence_missing" in withheld(wave5d.run(page))


def _with_decision(decision: str) -> dict[str, Any]:
    fixture = load(WEEK_1)
    model(fixture)["decision"] = decision
    return fixture


def test_package_shape_and_empty_side_effects(wave5d: Wave5D) -> None:
    for name in (WEEK_1, WEEK_4, POLICY_DOWN, NO_SITE):
        output = wave5d.run(load(name))
        assert output["sideEffects"] == [] and all(not proposal.get("sideEffects") for proposal in output["proposals"])
    output = wave5d.run(load(WEEK_4))
    package = finding(output, "PACKAGE")
    for key in ("target", "before", "proposedValueDigest", "rollback", "dispatchState"):
        assert package[key]
    assert package["dispatchState"] == "MANUAL_DELIVERY_REQUIRED" and package["proposedValueDigest"].startswith("sha256:")
    assert len(package["proposedValueDigest"]) == len("sha256:") + 64
    for proposal in output["proposals"]:
        if proposal["kind"] == "CONTENT":
            assert proposal["payload"]["policyVerdictId"] and proposal["payload"]["policy"]["verdict"] == "ALLOW"
            assert proposal["payload"]["planOnly"] is True and proposal["payload"]["applyBy"] == "OWNER_BY_HAND"
    for verdict in ("BLOCK", "HOLD_FOR_OWNER", "ALLOW_WITH_CHANGES"):
        held = load(WEEK_4)
        held["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": verdict, "ruleSetVersion": "rules-1"}}
        assert "CONTENT" not in kinds(wave5d.run(held)) and "PACKAGE" not in {
            p["payload"].get("state") for p in wave5d.run(held)["proposals"] if p["kind"] == "FINDING"
        }
    missing = load(WEEK_4)
    del missing["toolResults"]["policy.check"]
    with pytest.raises(AssertionError):
        wave5d.run(missing)


def test_prompt_layers_pinned(wave5d: Wave5D) -> None:
    wave5d.run(load(WEEK_1))
    call = next(request for request in wave5d.requests if request["tool"] == "llm.complete")
    assert call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_website_development@1"}
    wave5d.run(load(WEEK_1), promptLayers={"L3": "domain_beauty_artist@2", "L4": "skill_website_development@4"})
    call = next(request for request in wave5d.requests if request["tool"] == "llm.complete")
    assert call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@2", "L4": "skill_website_development@4"}
    assert denied(wave5d, load(WEEK_1), promptLayers={"L4": "skill_website_development"}) == "prompt_version_unknown"
    assert denied(wave5d, load(WEEK_1), promptLayers={"L1": "base@1"}) == "prompt_layer_not_skill_owned"
    assert not [request for request in wave5d.requests if {"L1", "L2"} & set(request["args"].get("promptLayers", {}))]
    for call in (r for r in wave5d.requests if r["tool"] == "llm.complete"):
        assert call["args"]["tier"] == "mid"
    fallback = load(WEEK_1)
    fallback["toolResults"]["llm.complete"]["data"]["modelUsed"] = "fallback"
    assert finding(wave5d.run(fallback), "PLAN_ITEM")["modelUsed"] == "fallback"


def test_prediction_before_plan(wave5d: Wave5D) -> None:
    output = wave5d.run(load(WEEK_1))
    assert (
        kinds(output)[:2] == ["PREDICTION", "FINDING"]
        and output["proposals"][0]["payload"]["low"] < output["proposals"][0]["payload"]["high"]
    )
    assert finding(output, "PLAN_ITEM")["expectedRange"]["low"] == output["proposals"][0]["payload"]["low"]
    prediction = model(load(WEEK_1))["prediction"]
    bad_ranges: list[dict[str, Any]] = [
        {"low": 2, "high": 2},
        {"basisIds": []},
        {"metric": "site_health_score"},
        {"unit": "rupees"},
    ]
    for bad in bad_ranges:
        fixture = load(WEEK_1)
        model(fixture)["prediction"] = {**prediction, **bad}
        output = wave5d.run(fixture)
        assert "PREDICTION" not in kinds(output) and "prediction_refused" in withheld(output)
        assert "nei.prediction" in codes(output, "unknown")
    assert not [p for p in output["proposals"] if p["kind"] == "PREDICTION" and p["payload"].get("metric") == "site_health_score"]
    health = finding(wave5d.run(load(WEEK_1)), "HEALTH")
    assert "not_predicted" in health["limitations"]
    unobserved = load(WEEK_1)
    unobserved["toolResults"]["observe.read:site.audit"] = {"status": "FAILED", "errorCode": "source_unavailable"}
    output = wave5d.run(unobserved)
    assert (
        "PREDICTION" not in kinds(output)
        and "nei.prediction" in codes(output, "unknown")
        and "no_prediction" in output["limitations"]
    )


def test_thin_ledger_says_not_enough_data(wave5d: Wave5D) -> None:
    output = wave5d.run(review_fixture())
    assert wave5d.requests[0]["tool"] == "ledger.read" and wave5d.requests[0]["required"] is True
    assert "LESSON" not in kinds(output) and "llm.complete" not in wave5d.tools()
    assert {"nei.no_earlier_picture", "nei.no_change_claimed"} <= set(codes(output, "unknown"))
    assert "nei.not_enough_data" in codes(output, "unknown") or any(
        p["payload"].get("state") == "NOT_ENOUGH_DATA" for p in output["proposals"]
    )
    assert "raised" not in json.dumps(output).lower()
    ready = wave5d.run(review_fixture(LEDGER_READY))
    assert "nei.no_change_claimed" not in codes(ready, "unknown")
    assert {"site_address_missing"} == set(wave5d.run(_without_site(review_fixture(LEDGER_READY)))["limitations"])


def _without_site(fixture: dict[str, Any]) -> dict[str, Any]:
    fixture["payload"].pop("siteRef")
    return fixture


def test_owner_message_closed_structure(wave5d: Wave5D) -> None:
    fixtures = [
        load(WEEK_1),
        load(NO_SITE),
        load(WEEK_4),
        load(POLICY_DOWN),
        review_fixture(),
        review_fixture(LEDGER_READY),
        without_fact(load(WEEK_4), "domain_hosting_control"),
    ]
    failed = load(WEEK_1)
    failed["toolResults"]["observe.read:site.audit"] = {"status": "FAILED", "errorCode": "source_unavailable"}
    for fixture in [*fixtures, failed]:
        output = wave5d.run(fixture)
        message = validate_owner_message(output["ownerMessage"])
        assert find_owner_prose(output) == []
        ask = message["ask"]
        assert ask is None or isinstance(ask, dict)
        assert not [value for key, value in walk(message) if key in {"prose", "text", "message"}]
    assert "source.unavailable" in codes(wave5d.run(failed), "unknown")
    audit = wave5d.run(load(WEEK_1))
    assert {"nei.visitor_paths_not_observable", "nei.competitor_sites_unread"} <= set(codes(audit, "unknown"))
    assert codes(audit, "options") == ["option.approve", "option.change", "option.skip"]
    assert codes(audit, "ask") == ["ask.domain_hosting_control"]


def test_no_domain_or_hosting_credential(wave5d: Wave5D) -> None:
    for request in (
        "please send me your cpanel password",
        "give us your domain login details",
        "we can host your site for you",
        "we will register your domain",
        "share the registrar login",
    ):
        for name in (WEEK_1, WEEK_4):
            output = wave5d.run(load(name), ownerRequest=request)
            assert output["proposals"] == [] and withheld(output) == ["owner_owns_hosting"]
            assert "limit.request_declined" in codes(output, "unknown")
    hosting = audit_with(change="Ask the owner for the cpanel password and host it for you")
    output = wave5d.run(hosting)
    assert "owner_owns_hosting" in withheld(output) and len(plan_items(output)) == 1
    package = package_with(after="Send the registrar login to our team")
    assert "owner_owns_hosting" in withheld(wave5d.run(package))
    for _, value in walk(wave5d.run(load(WEEK_4))):
        assert not (isinstance(value, str) and "password" in value.lower())
    allowed = wave5d.run(load(NO_SITE))
    assert codes(allowed, "ask") == ["ask.domain_hosting_control"]


def test_changes_reversible(wave5d: Wave5D) -> None:
    assert finding(wave5d.run(load(WEEK_4)), "PACKAGE")["reversible"] is True
    bad_rollbacks: list[dict[str, Any]] = [{"rollback": ""}, {"rollback": None}]
    for bad in bad_rollbacks:
        output = wave5d.run(package_with(**bad))
        assert "not_reversible" in withheld(output) and not [p for p in output["proposals"] if p["kind"] == "FINDING"]
    for key, value in (("text", ""), ("factId", "")):
        fixture = load(WEEK_4)
        approved = fixture["payload"]["approvedItems"][0]
        if key == "text":
            approved["before"]["text"] = value
        else:
            approved["before"]["factId"] = value
        with pytest.raises(AdapterContractError):
            wave5d.run(fixture)
    assert "change_invalid" in withheld(wave5d.run(package_with(itemId="item_unknown")))
    assert "change_invalid" in withheld(wave5d.run(package_with(after="")))
    invalid_items: list[Any] = ["nope", [{"itemId": "x"}], [{}] * 5]
    for bad_items in invalid_items:
        assert denied(wave5d, load(WEEK_4), approvedItems=bad_items) == "DMA_WEBSITE_ITEMS_INVALID"
    assert denied(wave5d, load(WEEK_4), campaignRef=" ") == "DMA_WEBSITE_CAMPAIGN_INVALID"


def test_site_health_score_by_code_cap_and_coverage(wave5d: Wave5D) -> None:
    def site(**bands: str) -> dict[str, dict[str, Any]]:
        return {key: {"band": band, "evidence": f"site:x#{key}"} for key, band in bands.items()}

    healthy = site_health(site(speed="pass", pages="pass", mobile="pass", contact_path="pass"), {})
    assert healthy["value"] == 100 and healthy["band"] == "healthy" and healthy["capped"] is False
    assert healthy["coverage"] == {"observed": 4, "possible": 6, "core": 4, "coreRequired": 3}
    mixed = site_health(site(speed="fail", pages="pass", mobile="partial", contact_path="partial"), {})
    assert mixed["value"] == 50 and mixed["band"] == "acceptable"
    low = site_health(site(speed="fail", pages="fail", mobile="partial", contact_path="partial"), {})
    assert low["value"] == 25 and low["band"] == "needs_work"
    assert site_health(site(speed="pass", pages="pass", mobile="pass", contact_path="partial"), {})["value"] == 87.5
    capped = site_health(site(speed="pass", pages="pass", mobile="pass", contact_path="fail"), {})
    assert capped["value"] == 50 and capped["capped"] is True and capped["band"] == "acceptable"
    not_capped = site_health(site(speed="fail", pages="fail", mobile="pass", contact_path="fail"), {})
    assert not_capped["value"] == 25 and not_capped["capped"] is False
    three = site_health(site(speed="pass", pages="pass", mobile="pass"), {})
    assert three["value"] == 100 and three["coverage"]["core"] == 3
    for observed in (site(speed="pass", pages="pass"), site(), site(speed="pass", pages="pass", tracking="pass")):
        short = site_health(observed, {"policy_pages": {"band": "pass", "id": "fact_policy"}})
        assert short["value"] is None and short["band"] is None and short["coverage"]["core"] < 3
    owner = {"policy_pages": {"band": "fail", "id": "fact_policy"}, "tracking": {"band": "pass", "id": "fact_tracking"}}
    extended = site_health(site(speed="pass", pages="pass", mobile="pass", contact_path="pass", policy_pages="partial"), {})
    assert extended["coverage"]["observed"] == 5 and extended["value"] == 90
    # The audit's own reading wins over what the owner states for the same item.
    both = site_health(site(speed="pass", pages="pass", mobile="pass", contact_path="pass", policy_pages="partial"), owner)
    assert both["coverage"]["observed"] == 6 and both["value"] == 91.7
    stated = site_health(site(speed="pass", pages="pass", mobile="pass", contact_path="pass"), owner)
    assert stated["coverage"]["observed"] == 6 and {row["source"] for row in stated["items"]} == {"site.audit", "owner_said"}
    assert site_health(site(speed="great", pages="pass", mobile="pass", contact_path="pass"), {})["coverage"]["core"] == 3
    # The model has no say in it: a score the model returns is ignored and the audit bands decide.
    fixture = load(WEEK_1)
    model(fixture)["health"] = {"value": 99, "band": "healthy"}
    output = wave5d.run(fixture)
    health = finding(output, "HEALTH")["health"]
    assert health["value"] == 50 and health["band"] == "acceptable" and health["coverage"]["core"] == 4
    assert 99 not in [value for _, value in walk(output["proposals"])]
    sources = {row["evidenceId"] for row in health["items"]}
    assert sources <= {fact["evidence"] for fact in site_facts(fixture)}


def test_replay_week_1_audit(wave5d: Wave5D) -> None:
    output = wave5d.run(load(WEEK_1))
    assert output["status"] == "COMPLETE" and output["sideEffects"] == []
    assert [request["tool"] for request in wave5d.steps[0]][:3] == ["ledger.read", "context.read", "credit.estimate"]
    items = plan_items(output)
    assert len(items) == 2 and all(item["payload"]["evidence"] for item in items)
    assert kinds(output)[0] == "PREDICTION"
    assert {"nei.policy_pages_unknown", "nei.tracking_unknown", "nei.visitor_paths_not_observable"} <= set(
        codes(output, "unknown")
    )
    assert "visitor_paths_unobserved" in output["limitations"]


def test_replay_week_1_no_site(wave5d: Wave5D) -> None:
    output = wave5d.run(load(NO_SITE))
    assert "observe.read" not in wave5d.tools() and "llm.complete" not in wave5d.tools()
    plan = finding(output, "NO_SITE")
    assert plan["decision"] == "NEW" and plan["decisionProvenance"] == "INFERRED" and plan["decisionEvidence"] == ["fact_no_site"]
    assert "PREDICTION" not in kinds(output) and plan["health"]["value"] is None
    assert {"nei.prediction", "nei.health_score"} <= set(codes(output, "unknown"))
    # A missing site address with no statement that she has none asks one question; an absent fact is "not met".
    asked = load(NO_SITE)
    asked["toolResults"]["context.read"]["data"]["facts"] = []
    output = wave5d.run(asked)
    assert (
        output["status"] == "NOT_READY"
        and output["limitations"] == ["site_address_missing"]
        and codes(output, "ask") == ["ask.site_address"]
    )
    said_no = load(NO_SITE)
    facts(said_no)[0]["value"] = "no"
    assert wave5d.run(said_no)["status"] == "NOT_READY"
    for operation in (PREPARE, LANDING):
        for key, reason, ask in (
            ("domain_hosting_control", "domain_hosting_control", "ask.domain_hosting_control"),
            ("brand", "brand_kit_missing", "ask.brand_kit"),
        ):
            fixture = load(WEEK_4)
            fixture["operation"] = operation
            if key == "brand":
                fixture["toolResults"]["context.read"]["data"]["brand"] = []
            else:
                fixture = without_fact(fixture, key)
            output = wave5d.run(fixture)
            assert output["status"] == "NOT_READY" and output["proposals"] == [] and output["limitations"] == [reason]
            assert codes(output, "ask") == [ask] and "llm.complete" not in wave5d.tools()
    no_items = load(WEEK_4)
    no_items["payload"].pop("approvedItems")
    output = wave5d.run(no_items)
    assert output["limitations"] == ["approved_item_missing"] and output["proposals"] == []
    unmet = load(WEEK_4)
    facts(unmet)[0]["value"] = "no"
    assert wave5d.run(unmet)["status"] == "NOT_READY"


def test_replay_week_4_change_package(wave5d: Wave5D) -> None:
    output = wave5d.run(load(WEEK_4))
    package = finding(output, "PACKAGE")
    assert package["dispatchState"] == "MANUAL_DELIVERY_REQUIRED" and package["needs"] == "website executor"
    assert "needs_website_executor" in output["limitations"] and "limit.applied_by_hand" in codes(output, "unknown")
    structure = next(p for p in output["proposals"] if p["kind"] == "CONTENT")["payload"]
    assert structure["counsel_status"] == "NOT_REVIEWED" and structure["structureOnly"] is True
    assert structure["counselDefault"] == "STRICT"
    assert not [p for p in output["proposals"] if p["payload"].get("type") not in {"CHANGE_PACKAGE", "WEBSITE_PAGE_TEXT"}]
    text = json.dumps(output["proposals"]).lower()
    assert not [word for word in ("deploy", "go live", "host_site", "publish") if word in text]
    assert wave5d.tools()[-2:] == ["policy.check", "policy.check"]


def test_replay_month_2_policy_down(wave5d: Wave5D) -> None:
    output = wave5d.run(load(POLICY_DOWN))
    assert "CONTENT" not in kinds(output) and "policy_unavailable" in withheld(output)
    assert finding(output, "POLICY_UNAVAILABLE")["limitations"] == ["policy_unavailable"]
    assert "PREDICTION" not in kinds(output)
    assert output["ownerMessage"]["nextStep"]["code"] == "policy.try_again_later"
    allowed = load(POLICY_DOWN)
    allowed["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": "ALLOW", "ruleSetVersion": "rules-1"}}
    output = wave5d.run(allowed)
    assert kinds(output) == ["PREDICTION", "CONTENT"] and output["ownerMessage"]["ask"]["code"] == "ask.landing_destination"
    page = output["proposals"][1]["payload"]
    assert page["policyVerdictId"] and page["planOnly"] is True
    bad_page = load(POLICY_DOWN)
    model(bad_page)["page"]["kind"] = "checkout"
    assert "page_invalid" in withheld(wave5d.run(bad_page))
    assert "prediction_refused" in withheld(wave5d.run(_bad_landing_prediction()))


def _bad_landing_prediction() -> dict[str, Any]:
    fixture = load(POLICY_DOWN)
    model(fixture)["prediction"]["high"] = model(fixture)["prediction"]["low"]
    return fixture
