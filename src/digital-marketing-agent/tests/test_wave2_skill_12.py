"""WC218 skill 12 (conversion optimisation): ASSESS_CONVERSION_PATH and PROPOSE_CONVERSION_TEST, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §4 Skill 12 (SK-12-R001 to SK-12-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R084 to WC218-R098
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
from typing import Any

import pytest
from wave5d_replay import Wave5D, build_wave5d, codes, kinds, load, walk

from digital_marketing.skill_conversion import (
    ASSESS,
    DECLARED,
    NO_TEST,
    OPERATIONS,
    PHASES,
    SKILL_ID,
    TEST,
    traffic_state,
)
from digital_marketing.skill_wave3_common import Results
from digital_marketing.skill_wave5d_common import FRONTIER_CEILING, choose_tier, required_sample_per_variant
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

MONTH_1 = "wave2/skill-12-month-1-clicks.json"
TEST_FIXTURE = "wave2/skill-12-month-2-test.json"
NO_TRAFFIC = "wave2/skill-12-month-2-no-traffic.json"
CALL_BUTTON = "site:rupali.example#call_button"
HEADLINE = "site:rupali.example#headline"
LEDGER_READY = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {"id": "ledger_r1", "provenance": "OBSERVED", "observedAt": "2026-12-01", "metric": "enquiries_reported", "value": 6}
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_1", "provenance": "OBSERVED", "observedAt": "2026-12-05"}],
    },
}


@pytest.fixture
def wave5d(monkeypatch: pytest.MonkeyPatch) -> Wave5D:
    return build_wave5d(monkeypatch)


def model(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def change(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = model(fixture)["changes"][0]
    return result


def with_change(**changes: Any) -> dict[str, Any]:
    fixture = load(MONTH_1)
    change(fixture).update(changes)
    return fixture


def with_test(**changes: Any) -> dict[str, Any]:
    fixture = load(TEST_FIXTURE)
    model(fixture)["test"].update(changes)
    return fixture


def facts(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = fixture["toolResults"]["context.read"]["data"]["facts"]
    return result


def set_fact(fixture: dict[str, Any], key: str, value: Any) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    for fact in facts(changed):
        if fact["key"] == key:
            fact["value"] = value
    return changed


def without_fact(fixture: dict[str, Any], key: str) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    changed["toolResults"]["context.read"]["data"]["facts"] = [fact for fact in facts(fixture) if fact["key"] != key]
    return changed


def withheld(output: dict[str, Any]) -> list[str]:
    return [entry["code"] for entry in output["withheld"]]


def findings(output: dict[str, Any], state: str) -> list[dict[str, Any]]:
    return [p for p in output["proposals"] if p["kind"] == "FINDING" and p["payload"]["state"] == state]


def denied(wave5d: Wave5D, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave5d.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def test_operations_declared(wave5d: Wave5D) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == {ASSESS, TEST}
    assert PHASES == {ASSESS: ("O", "I", "E", "S", "A", "M"), TEST: ("I", "E", "S", "A")}
    six = {"context.read", "ledger.read", "observe.read", "llm.complete", "credit.estimate", "policy.check"}
    for operation in (ASSESS, TEST):
        tools = wave5d.declarations.tools_for(SKILL_ID, "1.0.0", operation)
        assert set(tools) == six and tools == DECLARED[operation]
    for tool in ("media.render", "contact.read", "web.analytics", "ads.write"):
        builder = ToolRequestBuilder(wave5d.declarations, SKILL_ID, "1.0.0", TEST)
        with pytest.raises(ToolNotDeclaredError):
            builder(tool, {}, "read", "not declared", False, "x")


def test_only_site_audit_requested(wave5d: Wave5D) -> None:
    named = ["web.analytics", "search_console", {"source": "competitor.public"}]
    output = wave5d.run(load(MONTH_1), observations=named)
    sources = [request["args"]["source"] for request in wave5d.requests if request["tool"] == "observe.read"]
    assert sources == ["site.audit"]
    assert "source.not_observable_yet" in codes(output, "unknown")
    wave5d.run(load(MONTH_1), siteRef=None)
    assert "observe.read" not in wave5d.tools()


def test_no_funnel_claim_without_source(wave5d: Wave5D) -> None:
    for name in (MONTH_1, TEST_FIXTURE):
        output = wave5d.run(load(name))
        assert {"nei.visitor_paths_not_observable", "nei.conversion_rate_not_observable"} <= set(codes(output, "unknown"))
        assert "visitor_paths_unobserved" in output["limitations"]
        names = {key.lower() for key, _ in walk(output["proposals"])}
        assert not names & {"droprate", "dropoff", "drop_off", "funnel", "bouncerate", "conversionrate"}
    failed = load(MONTH_1)
    failed["toolResults"]["observe.read:site.audit"] = {"status": "FAILED", "errorCode": "source_unavailable"}
    output = wave5d.run(failed)
    assert "source.unavailable" in codes(output, "unknown") and not findings(output, "CHANGE")


def test_evidence_rule(wave5d: Wave5D) -> None:
    output = wave5d.run(load(MONTH_1))
    changed = findings(output, "CHANGE")[0]["payload"]
    assert changed["before"]["evidenceId"] == CALL_BUTTON and changed["evidence"][0]["provenance"] == "OBSERVED"
    assert all(
        proposal["payload"]["evidence"]
        for proposal in output["proposals"]
        if proposal["kind"] == "FINDING" and "evidence" in proposal["payload"]
    )
    uncited = wave5d.run(with_change(evidenceIds=["fact_invented"]))
    assert "evidence_missing" in withheld(uncited) and not findings(uncited, "CHANGE")
    not_audit = wave5d.run(with_change(before={"text": "Home", "evidenceId": "fact_weekly"}))
    assert "not_reversible" in withheld(not_audit)
    bare = load(TEST_FIXTURE)
    model(bare)["test"]["variantSentences"][0]["factIds"] = []
    assert "evidence_missing" in withheld(wave5d.run(bare))


def test_proposals_have_empty_side_effects(wave5d: Wave5D) -> None:
    for name in (MONTH_1, TEST_FIXTURE, NO_TRAFFIC):
        output = wave5d.run(load(name))
        assert output["sideEffects"] == []
        assert all(not proposal.get("sideEffects") for proposal in output["proposals"])
    for proposal in wave5d.run(load(TEST_FIXTURE))["proposals"]:
        payload = proposal["payload"]
        if proposal["kind"] == "FINDING":
            assert payload["applyBy"] == "OWNER_BY_HAND" and payload["approval"] == "OWNER_APPROVAL_REQUIRED"
        if proposal["kind"] == "CONTENT":
            assert payload["planOnly"] is True and payload["applyBy"] == "OWNER_BY_HAND"
    assert not {"write", "send", "publish", "edit"} & {tool.split(".")[1] for tool in DECLARED[ASSESS] | DECLARED[TEST]}


def test_prompt_layers_pinned(wave5d: Wave5D) -> None:
    wave5d.run(load(MONTH_1))
    call = next(request for request in wave5d.requests if request["tool"] == "llm.complete")
    assert call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_conversion_optimisation@1"}
    wave5d.run(load(MONTH_1), promptLayers={"L3": "domain_beauty_artist@2", "L4": "skill_conversion_optimisation@3"})
    call = next(request for request in wave5d.requests if request["tool"] == "llm.complete")
    assert call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@2", "L4": "skill_conversion_optimisation@3"}
    assert denied(wave5d, load(MONTH_1), promptLayers={"L4": "skill_conversion_optimisation"}) == "prompt_version_unknown"
    assert denied(wave5d, load(MONTH_1), promptLayers={"L2": "base@1"}) == "prompt_layer_not_skill_owned"
    assert not [request for request in wave5d.requests if {"L1", "L2"} & set(request["args"].get("promptLayers", {}))]


def test_prediction_precedes_recommendation(wave5d: Wave5D) -> None:
    for name in (MONTH_1, TEST_FIXTURE):
        proposals = wave5d.run(load(name))["proposals"]
        for number, proposal in enumerate(proposals):
            if proposal["kind"] == "FINDING" and proposal["payload"]["state"] == "CHANGE":
                before = proposals[number - 1]
                assert before["kind"] == "PREDICTION" and before["payload"]["low"] < before["payload"]["high"]
                assert proposal["payload"]["expectedRange"]["low"] == before["payload"]["low"]
    prediction = change(load(MONTH_1))["prediction"]
    bad_ranges: list[dict[str, Any]] = [{"low": 2, "high": 2}, {"basisIds": []}, {"metric": "visitors"}, {"unit": "rupees"}]
    for bad in bad_ranges:
        output = wave5d.run(with_change(prediction={**prediction, **bad}))
        assert "prediction_missing" in withheld(output) and not findings(output, "CHANGE")


def test_thin_ledger_says_not_enough_data(wave5d: Wave5D) -> None:
    output = wave5d.run(load(MONTH_1))
    assert wave5d.requests[0]["tool"] == "ledger.read" and wave5d.requests[0]["required"] is True
    assert "nei.not_enough_data" in codes(output, "unknown") and "nei.no_winner_called" in codes(output, "unknown")
    assert findings(output, "NOT_ENOUGH_DATA") and "LESSON" not in kinds(output)
    assert not {"winner", "winnerCalled"} & {key for key, _ in walk(output["proposals"])}
    lesson = {
        "text": "A top call button helps",
        "hypothesis": "Calls rise",
        "outcome": "Calls rose",
        "reconciliationId": "recon_1",
    }
    thin = load(MONTH_1)
    model(thin)["lessons"] = [lesson]
    assert "LESSON" not in kinds(wave5d.run(thin))
    thin["toolResults"]["ledger.read"] = LEDGER_READY
    output = wave5d.run(thin)
    assert "LESSON" in kinds(output) and not findings(output, "NOT_ENOUGH_DATA")
    assert "nei.not_enough_data" not in codes(output, "unknown")


def test_no_test_without_enough_traffic(wave5d: Wave5D) -> None:
    output = wave5d.run(load(TEST_FIXTURE))
    assert output["status"] == "COMPLETE" and not findings(output, "NO_TEST") and "CONTENT" in kinds(output)
    for key, reason in (("baseline_conversion_rate", "baseline_unknown"), ("smallest_worthwhile_lift", "lift_unknown")):
        fixture = without_fact(load(TEST_FIXTURE), key)
        output = wave5d.run(fixture)
        refusal = findings(output, "NO_TEST")[0]["payload"]
        assert refusal["code"] == NO_TEST and refusal["reason"] == reason
        assert "CONTENT" not in kinds(output) and "no_test" in output["limitations"]
        assert "no_test_not_enough_traffic" in codes(output, "unknown")
    short = set_fact(load(TEST_FIXTURE), "visits_forecast_28d", 300)
    output = wave5d.run(short)
    refusal = findings(output, "NO_TEST")[0]["payload"]
    assert refusal["reason"] == "forecast_short" and refusal["forecastVisits"] == 300 and refusal["requiredPerVariant"] > 150
    assert "CONTENT" not in kinds(output) and "llm.complete" in wave5d.tools()
    directional = load(MONTH_1)
    directional["operation"] = TEST
    facts(directional).extend(
        copy.deepcopy(
            [
                fact
                for fact in facts(short)
                if fact["key"] in {"baseline_conversion_rate", "smallest_worthwhile_lift", "visits_forecast_28d"}
            ]
        )
    )
    output = wave5d.run(directional)
    assert {p["payload"]["evidenceLevel"] for p in findings(output, "CHANGE")} == {"DIRECTIONAL_NOT_TESTED"}
    assert "NO_TEST" in {p["payload"]["state"] for p in output["proposals"] if p["kind"] == "FINDING"}
    absurd = set_fact(load(TEST_FIXTURE), "baseline_conversion_rate", 100)
    assert findings(wave5d.run(absurd), "NO_TEST")[0]["payload"]["reason"] == "figures_invalid"
    # An unknown traffic figure is also an unmet gate: the readiness gate names it and the refusal is stated.
    unknown = wave5d.run(without_fact(load(TEST_FIXTURE), "visits_forecast_28d"))
    assert unknown["status"] == "NOT_READY" and unknown["limitations"] == ["traffic_fact_missing"] and unknown["proposals"] == []
    assert "no_test_not_enough_traffic" in codes(unknown, "unknown") and "llm.complete" not in wave5d.tools()


def test_changes_reversible_one_at_a_time(wave5d: Wave5D) -> None:
    output = wave5d.run(load(MONTH_1))
    assert findings(output, "CHANGE")[0]["payload"]["reversible"] is True
    assert findings(output, "CHANGE")[0]["payload"]["rollback"]
    bad_changes: list[dict[str, Any]] = [{"rollback": ""}, {"before": {"text": "", "evidenceId": CALL_BUTTON}}, {"before": {}}]
    for bad in bad_changes:
        output = wave5d.run(with_change(**bad))
        assert "not_reversible" in withheld(output) and not findings(output, "CHANGE")
    assert "change_invalid" in withheld(wave5d.run(with_change(element="payment_page")))
    no_rollback = with_test(rollback="")
    output = wave5d.run(no_rollback)
    assert "not_reversible" in withheld(output) and "CONTENT" not in kinds(output)
    output = wave5d.run(load(TEST_FIXTURE))
    assert findings(output, "CHANGE")[0]["payload"]["changeCount"] == 1
    assert len([proposal for proposal in output["proposals"] if proposal["kind"] == "CONTENT"]) == 1
    two = load(TEST_FIXTURE)
    model(two)["tests"] = [
        model(two).pop("test"),
        {**with_test()["toolResults"]["llm.complete"]["data"]["json"]["test"], "element": "layout"},
    ]
    output = wave5d.run(two)
    assert "one_change_only" in withheld(output) and len([p for p in output["proposals"] if p["kind"] == "CONTENT"]) == 1
    assert "test_invalid" in withheld(wave5d.run(with_test(element="payment_page")))


def test_claims_checked_fail_closed(wave5d: Wave5D) -> None:
    output = wave5d.run(load(TEST_FIXTURE))
    content = next(p for p in output["proposals"] if p["kind"] == "CONTENT")["payload"]
    assert content["policy"]["verdict"] == "ALLOW" and content["policyVerdictId"] and wave5d.tools()[-1] == "policy.check"
    for verdict, code in (
        ("BLOCK", "policy_blocked"),
        ("HOLD_FOR_OWNER", "policy_held"),
        ("ALLOW_WITH_CHANGES", "policy_changes"),
    ):
        held = load(TEST_FIXTURE)
        held["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": verdict, "ruleSetVersion": "rules-1"}}
        output = wave5d.run(held)
        assert "CONTENT" not in kinds(output) and code in withheld(output)
    down = load(TEST_FIXTURE)
    down["toolResults"]["policy.check"] = {"status": "FAILED", "errorCode": "policy_service_unavailable"}
    output = wave5d.run(down)
    assert "CONTENT" not in kinds(output) and findings(output, "POLICY_UNAVAILABLE") and "policy_unavailable" in withheld(output)
    assert output["ownerMessage"]["nextStep"]["code"] == "policy.try_again_later"
    for text in ("We guarantee the number one spot", "Buy reviews for the home page"):
        bad = with_test(variantSentences=[{"text": text, "factIds": ["fact_services"]}])
        assert "CONTENT" not in kinds(wave5d.run(bad))
    for request in ("please buy reviews for my site", "we guarantee ten times more enquiries"):
        refused = wave5d.run(load(MONTH_1), ownerRequest=request)
        assert refused["proposals"] == [] and "limit.request_declined" in codes(refused, "unknown")


def test_gate_refusal(wave5d: Wave5D) -> None:
    for name in (MONTH_1, TEST_FIXTURE):
        output = wave5d.run(without_fact(load(name), "website_edit_access"))
        assert output["status"] == "NOT_READY" and output["proposals"] == [] and output["limitations"] == ["website_edit_access"]
        assert "llm.complete" not in wave5d.tools()
    unmet = wave5d.run(set_fact(load(MONTH_1), "website_edit_access", "no"))
    assert unmet["status"] == "NOT_READY"
    no_traffic = wave5d.run(load(NO_TRAFFIC))
    assert no_traffic["status"] == "NOT_READY" and no_traffic["limitations"] == ["traffic_fact_missing"]
    assert codes(no_traffic, "ask") == ["ask.visits_forecast_28d"]
    assert wave5d.run(load(MONTH_1))["status"] == "COMPLETE"


def test_replay_month_1_clicks(wave5d: Wave5D) -> None:
    output = wave5d.run(load(MONTH_1))
    assert output["status"] == "COMPLETE" and kinds(output)[:2] == ["PREDICTION", "FINDING"]
    assert [request["tool"] for request in wave5d.steps[0]][:3] == ["ledger.read", "context.read", "credit.estimate"]
    assert {"visitor_paths_unobserved", "ledger_thin"} <= set(output["limitations"])
    assert findings(output, "CHANGE")[0]["payload"]["evidenceLevel"] == "DIRECTIONAL_NOT_TESTED"
    assert codes(output, "options") == ["option.approve", "option.change", "option.skip"]


def test_replay_month_2_test(wave5d: Wave5D) -> None:
    output = wave5d.run(load(TEST_FIXTURE))
    assert kinds(output)[:3] == ["PREDICTION", "FINDING", "CONTENT"]
    test = findings(output, "CHANGE")[0]["payload"]
    assert test["evidenceLevel"] == "TEST_CANDIDATE" and test["requiredPerVariant"] == 6_745
    assert test["forecastVisits"] == 20_000


def test_replay_month_2_no_traffic(wave5d: Wave5D) -> None:
    output = wave5d.run(load(NO_TRAFFIC))
    assert output["proposals"] == [] and "CONTENT" not in kinds(output)
    assert "no_test_not_enough_traffic" in codes(output, "unknown")
    assert output["ownerMessage"]["nextStep"]["code"] == "gate.answer_one_question"


def test_required_sample_calculator_and_28_day_forecast(wave5d: Wave5D) -> None:
    # Known two-proportion results at 80 percent power and 5 percent significance.
    assert required_sample_per_variant(0.04, 0.25) == 6_745
    assert required_sample_per_variant(0.10, 0.20) == 3_841
    sizes = [required_sample_per_variant(0.04, lift) for lift in (0.50, 0.25, 0.10)]
    assert all(size is not None for size in sizes) and sizes == sorted(sizes, key=lambda size: size or 0)
    lower_baseline, higher_baseline = required_sample_per_variant(0.02, 0.25), required_sample_per_variant(0.04, 0.25)
    assert lower_baseline is not None and higher_baseline is not None and lower_baseline > higher_baseline
    for rate, lift in ((0, 0.2), (1, 0.2), (-0.1, 0.2), (0.04, 0), (0.04, -1), (0.9, 0.2)):
        assert required_sample_per_variant(rate, lift) is None

    def results(rate: Any, lift: Any, visits: Any) -> Results:
        owned = {"baseline_conversion_rate": rate, "smallest_worthwhile_lift": lift, "visits_forecast_28d": visits}
        entries = [
            {"id": f"fact_{key}", "key": key, "value": value, "provenance": "OWNER_SAID", "observedAt": "2026-12-08"}
            for key, value in owned.items()
            if value is not None
        ]
        return {"context": {"status": "OK", "data": {"facts": entries}}}

    needed = 6_745
    assert traffic_state(results(4, 25, 2 * needed))["canTest"] is True
    short = traffic_state(results(4, 25, 2 * needed - 1))
    assert short["canTest"] is False and short["reason"] == "forecast_short" and short["requiredPerVariant"] == needed
    assert traffic_state(results(None, 25, 99_999))["reason"] == "baseline_unknown"
    assert traffic_state(results(4, None, 99_999))["reason"] == "lift_unknown"
    assert traffic_state(results(4, 25, None))["reason"] == "forecast_short"
    assert traffic_state(results(100, 25, 99_999))["reason"] == "figures_invalid"
    # The same visits settle a test for a high baseline and not for a low one: the sample follows her own figures.
    assert traffic_state(results(10, 20, 8_000))["canTest"] is True and traffic_state(results(1, 20, 8_000))["canTest"] is False
    loaded = wave5d.run(set_fact(load(TEST_FIXTURE), "visits_forecast_28d", 2 * needed))
    assert not findings(loaded, "NO_TEST")
    assert "visits_forecast_28d" in {fact["key"] for fact in facts(load(TEST_FIXTURE))}


def test_frontier_only_for_recommendation_steps(wave5d: Wave5D) -> None:
    grants = [(step, used) for step in ("infer", "explain", "simulate", "improve") for used in range(FRONTIER_CEILING)]
    assert all(choose_tier(step, True, {"requested": True, "usedThisMonth": used}) == "frontier" for step, used in grants)
    refused = [("read", True, 0), ("draft", True, 0), ("format", True, 0), ("infer", False, 0), ("infer", True, FRONTIER_CEILING)]
    assert all(choose_tier(step, ranked, {"requested": True, "usedThisMonth": used}) == "mid" for step, ranked, used in refused)
    assert (
        choose_tier("infer", True, None) == "mid"
        and choose_tier("infer", True, {"requested": True, "usedThisMonth": None}) == "mid"
    )
    wave5d.run(load(MONTH_1), frontier={"requested": True, "usedThisMonth": 1})
    call = next(r for r in wave5d.requests if r["tool"] == "llm.complete")
    credit = next(r for r in wave5d.requests if r["tool"] == "credit.estimate")
    assert call["args"]["tier"] == "frontier" and call["costClass"] == "model_frontier"
    assert {"componentId": "model.frontier", "units": 1} in credit["args"]["items"]
    output = wave5d.run(load(MONTH_1), frontier={"requested": True, "usedThisMonth": FRONTIER_CEILING})
    assert next(r for r in wave5d.requests if r["tool"] == "llm.complete")["args"]["tier"] == "mid"
    assert "frontier_declined" in output["limitations"]
    wave5d.run(load(TEST_FIXTURE), frontier={"requested": True, "usedThisMonth": 0})
    assert next(r for r in wave5d.requests if r["tool"] == "llm.complete")["args"]["tier"] == "mid"
    assert denied(wave5d, load(MONTH_1), frontier="yes") == "DMA_FRONTIER_INVALID"
