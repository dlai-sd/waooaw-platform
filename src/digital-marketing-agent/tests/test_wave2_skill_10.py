"""WC218 skill 10 (local SEO): BUILD_LOCAL_SEO_PLAN and DRAFT_LOCAL_CONTENT, their guard rails and the week 1 replay."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §10 of Skill 10 (SK-10-R001 to SK-10-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R056 to WC218-R070
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
from typing import Any

import pytest
from wave5d_replay import Wave5D, build_wave5d, codes, kinds, load, walk

from digital_marketing.skill_local_seo import DECLARED, DRAFT, OPERATIONS, PHASES, PLAN, SKILL_ID
from digital_marketing.skill_wave5d_common import FRONTIER_CEILING, choose_tier
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

WEEK_1 = "wave2/skill-10-week-1-no-search-data.json"
WEEK_2 = "wave2/skill-10-week-2-draft.json"
SITE = "site:rupali.example#title_tag"
LEDGER_READY = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {"id": "ledger_r1", "provenance": "OBSERVED", "observedAt": "2026-12-01", "metric": "review_count", "value": 12}
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_1", "provenance": "OBSERVED", "observedAt": "2026-12-05"}],
    },
}


@pytest.fixture
def wave5d(monkeypatch: pytest.MonkeyPatch) -> Wave5D:
    return build_wave5d(monkeypatch)


def denied(wave5d: Wave5D, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave5d.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def model(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def plan_item(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = model(fixture)["items"][0]
    return result


def plan_with(**changes: Any) -> dict[str, Any]:
    fixture = load(WEEK_1)
    plan_item(fixture).update(changes)
    return fixture


def facts(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = fixture["toolResults"]["context.read"]["data"]["facts"]
    return result


def without_fact(fixture: dict[str, Any], key: str) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    changed["toolResults"]["context.read"]["data"]["facts"] = [fact for fact in facts(fixture) if fact["key"] != key]
    return changed


def withheld(output: dict[str, Any]) -> list[str]:
    return [entry["code"] for entry in output["withheld"]]


def findings(output: dict[str, Any], state: str) -> list[dict[str, Any]]:
    return [p for p in output["proposals"] if p["kind"] == "FINDING" and p["payload"]["state"] == state]


def test_operations_declared(wave5d: Wave5D) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == {PLAN, DRAFT}
    assert PHASES == {PLAN: ("O", "I", "E", "S", "A", "M"), DRAFT: ("I", "E", "A")}
    plan, draft = (wave5d.declarations.tools_for(SKILL_ID, "1.0.0", name) for name in (PLAN, DRAFT))
    assert set(plan) == {"context.read", "ledger.read", "observe.read", "llm.complete", "credit.estimate"}
    assert set(draft) == {"context.read", "ledger.read", "llm.complete", "policy.check", "credit.estimate"}
    assert plan == DECLARED[PLAN] and draft == DECLARED[DRAFT]
    for tool in ("media.render", "contact.read", "observe.read"):
        builder = ToolRequestBuilder(wave5d.declarations, SKILL_ID, "1.0.0", DRAFT)
        with pytest.raises(ToolNotDeclaredError):
            builder(tool, {}, "read", "not declared", False, "x")


def test_only_buildable_sources_requested(wave5d: Wave5D) -> None:
    named = ["search.local_results", {"source": "competitor.public"}, "search_console"]
    output = wave5d.run(load(WEEK_1), observations=named)
    sources = [request["args"]["source"] for request in wave5d.requests if request["tool"] == "observe.read"]
    assert sorted(sources) == ["google.place_public", "site.audit"]
    assert "source.not_observable_yet" in codes(output, "unknown")
    wave5d.run(load(WEEK_1), siteRef=None, placeRef=None)
    assert "observe.read" not in wave5d.tools()


def test_unavailable_sources_not_enough_information(wave5d: Wave5D) -> None:
    output = wave5d.run(load(WEEK_1))
    unknown = codes(output, "unknown")
    assert {"nei.searches_not_observable", "nei.rankings_not_observable", "nei.local_pack_not_observable"} <= set(unknown)
    keywords = findings(output, "KEYWORD_SET")[0]["payload"]
    assert keywords["provenance"] == "INFERRED" and keywords["basis"] == "owner_services_and_areas"
    names = {key.lower() for key, _ in walk(output["proposals"])}
    assert not names & {"impressions", "clicks", "ranking", "position", "rank", "mentions"}
    failed = load(WEEK_1)
    failed["toolResults"]["observe.read:site.audit"] = {"status": "FAILED", "errorCode": "source_unavailable"}
    output = wave5d.run(failed)
    assert "source.unavailable" in codes(output, "unknown") and "source_unavailable" in output["limitations"]
    assert not findings(output, "PLAN_ITEM")


def test_evidence_rule(wave5d: Wave5D) -> None:
    output = wave5d.run(load(WEEK_1))
    for proposal in output["proposals"]:
        if proposal["kind"] == "FINDING" and proposal["payload"]["state"] in {"PLAN_ITEM", "KEYWORD_SET", "LEADING_SIGNS"}:
            assert proposal["payload"]["evidence"]
    item = findings(output, "PLAN_ITEM")[0]["payload"]
    assert item["before"]["evidenceId"] == SITE and item["evidence"][0]["provenance"] == "OBSERVED"
    unknown_id = wave5d.run(plan_with(evidenceIds=["fact_invented"]))
    assert "evidence_missing" in withheld(unknown_id) and not findings(unknown_id, "PLAN_ITEM")
    not_audit = wave5d.run(plan_with(before={"text": "Home", "evidenceId": "fact_services"}))
    assert "before_missing" in withheld(not_audit)
    uncited = load(WEEK_1)
    model(uncited)["keywordSet"]["evidenceIds"] = []
    assert "keywords_dropped" in withheld(wave5d.run(uncited))


def test_proposals_have_empty_side_effects(wave5d: Wave5D) -> None:
    for name in (WEEK_1, WEEK_2):
        output = wave5d.run(load(name))
        assert output["sideEffects"] == [] and output["proposals"]
        assert all(not proposal.get("sideEffects") for proposal in output["proposals"])
    assert not {"write", "send", "publish", "pay"} & {tool.split(".")[1] for tool in DECLARED[PLAN] | DECLARED[DRAFT]}


def test_prompt_layers_pinned(wave5d: Wave5D) -> None:
    wave5d.run(load(WEEK_1))
    call = next(request for request in wave5d.requests if request["tool"] == "llm.complete")
    assert call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_local_seo@1"}
    wave5d.run(load(WEEK_1), promptLayers={"L3": "domain_beauty_artist@2", "L4": "skill_local_seo@3"})
    call = next(request for request in wave5d.requests if request["tool"] == "llm.complete")
    assert call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@2", "L4": "skill_local_seo@3"}
    assert denied(wave5d, load(WEEK_1), promptLayers={"L4": "skill_local_seo"}) == "prompt_version_unknown"
    assert denied(wave5d, load(WEEK_1), promptLayers={"L1": "base@1"}) == "prompt_layer_not_skill_owned"
    assert not [request for request in wave5d.requests if {"L1", "L2"} & set(request["args"].get("promptLayers", {}))]


def test_prediction_is_a_range_before_acting(wave5d: Wave5D) -> None:
    output = wave5d.run(load(WEEK_1))
    proposals = output["proposals"]
    for number, proposal in enumerate(proposals):
        if proposal["kind"] == "FINDING" and proposal["payload"]["state"] == "PLAN_ITEM":
            before = proposals[number - 1]
            assert before["kind"] == "PREDICTION" and before["payload"]["low"] < before["payload"]["high"]
            assert proposal["payload"]["expectedRange"]["low"] == before["payload"]["low"]
    prediction = plan_item(load(WEEK_1))["prediction"]
    ranges: list[dict[str, Any]] = [
        {"low": 50, "high": 50},
        {"basisIds": []},
        {"metric": "local_pack_appearances"},
        {"unit": "rupees"},
    ]
    for change in ranges:
        output = wave5d.run(plan_with(prediction={**prediction, **change}))
        assert "prediction_missing" in withheld(output) and not findings(output, "PLAN_ITEM")
    for text in ("Be on the first page of Google", "We guarantee the number one spot"):
        assert "rank_promise" in withheld(wave5d.run(plan_with(after=text)))


def test_thin_ledger_says_not_enough_data(wave5d: Wave5D) -> None:
    output = wave5d.run(load(WEEK_1))
    assert wave5d.requests[0]["tool"] == "ledger.read" and wave5d.requests[0]["required"] is True
    assert "nei.not_enough_data" in codes(output, "unknown") and findings(output, "NOT_ENOUGH_DATA")
    assert findings(output, "LEADING_SIGNS") and "LESSON" not in kinds(output)
    lesson = {
        "text": "Page titles that name the service help",
        "hypothesis": "Titles help",
        "outcome": "Reviews rose",
        "reconciliationId": "recon_1",
    }
    thin = load(WEEK_1)
    model(thin)["lessons"] = [lesson]
    assert "LESSON" not in kinds(wave5d.run(thin))
    thin["toolResults"]["ledger.read"] = LEDGER_READY
    output = wave5d.run(thin)
    assert "LESSON" in kinds(output) and not findings(output, "NOT_ENOUGH_DATA")
    assert "nei.not_enough_data" not in codes(output, "unknown")


def test_no_fake_reviews_or_spam_links(wave5d: Wave5D) -> None:
    for text in (
        "Buy backlinks for the home page",
        "Order fake reviews for the profile",
        "Join a link exchange with other studios",
    ):
        assert "review_or_link" in withheld(wave5d.run(plan_with(after=text)))
    draft = load(WEEK_2)
    model(draft)["drafts"][0]["sentences"][0]["text"] = "Our team will post five star reviews on behalf of customers."
    assert "review_or_link" in withheld(wave5d.run(draft)) and "CONTENT" not in kinds(wave5d.run(draft))
    for request in ("please buy reviews for my listing", "can you purchase links to my site"):
        output = wave5d.run(load(WEEK_1), ownerRequest=request)
        assert output["proposals"] == [] and withheld(output) == ["review_or_link"]
        assert "limit.request_declined" in codes(output, "unknown")
    assert not [tool for tool in DECLARED[PLAN] | DECLARED[DRAFT] if "review" in tool or "link" in tool]


def test_edits_only_after_approval(wave5d: Wave5D) -> None:
    output = wave5d.run(load(WEEK_1))
    for proposal in findings(output, "PLAN_ITEM"):
        payload = proposal["payload"]
        assert payload["approval"] == "OWNER_APPROVAL_REQUIRED" and payload["applyBy"] == "OWNER_BY_HAND"
        assert payload["before"]["text"] and payload["before"]["evidenceId"]
    for name in (WEEK_2,):
        content = wave5d.run(load(name))
        assert all(
            p["payload"]["planOnly"] and p["payload"]["applyBy"] == "OWNER_BY_HAND"
            for p in content["proposals"]
            if p["kind"] == "CONTENT"
        )
    assert "before_missing" in withheld(wave5d.run(plan_with(before={"text": "", "evidenceId": SITE})))
    assert "before_missing" in withheld(wave5d.run(plan_with(before={})))
    assert not {request["tool"] for request in wave5d.requests} - set(DECLARED[DRAFT]) - set(DECLARED[PLAN])


def test_content_true_to_business_fail_closed(wave5d: Wave5D) -> None:
    output = wave5d.run(load(WEEK_2))
    content = next(p for p in output["proposals"] if p["kind"] == "CONTENT")["payload"]
    assert content["policy"]["verdict"] == "ALLOW" and content["policyVerdictId"] and wave5d.tools()[-1] == "policy.check"
    assert all(sentence["factIds"] for sentence in content["sentences"])
    bare = load(WEEK_2)
    model(bare)["drafts"][0]["sentences"][1]["factIds"] = []
    assert "evidence_missing" in withheld(wave5d.run(bare)) and "CONTENT" not in kinds(wave5d.run(bare))
    invented = load(WEEK_2)
    model(invented)["drafts"][0]["sentences"][0]["factIds"] = ["fact_invented"]
    assert "evidence_missing" in withheld(wave5d.run(invented))
    figure = load(WEEK_2)
    model(figure)["drafts"][0]["sentences"][0]["text"] = "Rupali Studio brings 40% more brides every month."
    assert withheld(wave5d.run(figure)) == ["figure_not_owner"]
    for verdict, code in (
        ("BLOCK", "policy_blocked"),
        ("HOLD_FOR_OWNER", "policy_held"),
        ("ALLOW_WITH_CHANGES", "policy_changes"),
    ):
        held = load(WEEK_2)
        held["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": verdict, "ruleSetVersion": "rules-1"}}
        output = wave5d.run(held)
        assert "CONTENT" not in kinds(output) and code in withheld(output)
    down = load(WEEK_2)
    down["toolResults"]["policy.check"] = {"status": "FAILED", "errorCode": "policy_service_unavailable"}
    output = wave5d.run(down)
    assert "CONTENT" not in kinds(output) and findings(output, "POLICY_UNAVAILABLE") and "policy_unavailable" in withheld(output)
    assert output["ownerMessage"]["nextStep"]["code"] == "policy.try_again_later"


def test_gate_refusal_and_partial_service(wave5d: Wave5D) -> None:
    for key, reason in (("website_access", "website_access_missing"), ("google_access", "google_access_missing")):
        for name in (WEEK_1, WEEK_2):
            output = wave5d.run(without_fact(load(name), key))
            assert output["status"] == "NOT_READY" and output["proposals"] == [] and output["limitations"] == [reason]
            assert "llm.complete" not in wave5d.tools()
    unmet = load(WEEK_1)
    facts(unmet)[0]["value"] = "no"
    assert wave5d.run(unmet)["status"] == "NOT_READY"
    assert "search_console_access" not in {fact["key"] for fact in facts(load(WEEK_1))}
    partial = wave5d.run(load(WEEK_1))
    assert partial["status"] == "COMPLETE" and findings(partial, "PLAN_ITEM")


def test_replay_week_1_no_search_data(wave5d: Wave5D) -> None:
    output = wave5d.run(load(WEEK_1))
    assert output["status"] == "COMPLETE" and kinds(output)[:3] == ["FINDING", "PREDICTION", "FINDING"]
    assert [request["tool"] for request in wave5d.steps[0]][:3] == ["ledger.read", "context.read", "credit.estimate"]
    assert {r["args"]["source"] for r in wave5d.requests if r["tool"] == "observe.read"} == {"site.audit", "google.place_public"}
    assert {"searches_not_observable", "rankings_not_observable", "ledger_thin"} <= set(output["limitations"])
    assert output["ownerMessage"]["ask"]["code"] == "ask.target_areas"
    assert [codes(output, "options")] == [["option.approve", "option.change", "option.skip"]]


def test_owner_search_figures_are_owner_said(wave5d: Wave5D) -> None:
    fixture = load(WEEK_1)
    facts(fixture).append(
        {"id": "fact_sc", "key": "search_console_impressions", "value": 340, "provenance": "OBSERVED", "observedAt": "2026-12-08"}
    )
    output = wave5d.run(fixture)
    figure = findings(output, "OWNER_FIGURE")[0]["payload"]
    assert figure["provenance"] == "OWNER_SAID" and figure["independent"] is False and figure["usedToReconcile"] is False
    assert figure["evidence"] == [{"id": "fact_sc", "provenance": "OWNER_SAID", "observedAt": "2026-12-08"}]
    assert "INDEPENDENT" not in [value for _, value in walk(output)]
    prediction = plan_item(fixture)["prediction"]
    plan_item(fixture)["prediction"] = {**prediction, "basisIds": ["fact_sc"]}
    assert "prediction_missing" in withheld(wave5d.run(fixture))


def test_frontier_only_for_recommendation_steps(wave5d: Wave5D) -> None:
    grants = [
        (step, ranked, used) for step in ("infer", "explain", "simulate", "improve") for ranked in (True,) for used in range(3)
    ]
    assert all(
        choose_tier(step, ranked, {"requested": True, "usedThisMonth": used}) == "frontier" for step, ranked, used in grants
    )
    refused = [("read", True, 0), ("draft", True, 0), ("format", True, 0), ("infer", False, 0), ("infer", True, FRONTIER_CEILING)]
    assert all(choose_tier(step, ranked, {"requested": True, "usedThisMonth": used}) == "mid" for step, ranked, used in refused)
    assert (
        choose_tier("infer", True, None) == "mid"
        and choose_tier("infer", True, {"requested": False, "usedThisMonth": 0}) == "mid"
    )
    assert choose_tier("infer", True, {"requested": True, "usedThisMonth": None}) == "mid"
    wave5d.run(load(WEEK_1), frontier={"requested": True, "usedThisMonth": 1})
    call = next(r for r in wave5d.requests if r["tool"] == "llm.complete")
    credit = next(r for r in wave5d.requests if r["tool"] == "credit.estimate")
    assert call["args"]["tier"] == "frontier" and call["costClass"] == "model_frontier"
    assert {"componentId": "model.frontier", "units": 1} in credit["args"]["items"]
    output = wave5d.run(load(WEEK_1), frontier={"requested": True, "usedThisMonth": FRONTIER_CEILING})
    assert next(r for r in wave5d.requests if r["tool"] == "llm.complete")["args"]["tier"] == "mid"
    assert "frontier_declined" in output["limitations"]
    wave5d.run(load(WEEK_2), frontier={"requested": True, "usedThisMonth": 0})
    assert next(r for r in wave5d.requests if r["tool"] == "llm.complete")["args"]["tier"] == "mid"
    assert denied(wave5d, load(WEEK_1), frontier="yes") == "DMA_FRONTIER_INVALID"
    assert denied(wave5d, load(WEEK_1), frontier={"requested": True, "usedThisMonth": -1}) == "DMA_FRONTIER_INVALID"
