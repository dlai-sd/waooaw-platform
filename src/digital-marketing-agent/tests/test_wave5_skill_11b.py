"""WC218 skill 11B (customer match and audiences): the three operations, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §10 of Skill 11b (SK-11B-R001 to SK-11B-R014)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R248 to WC218-R261
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
import inspect
import json
import re
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from wave5h_replay import Wave4F, build_wave5h, codes, kinds, load, schema_path, walk

from digital_marketing import skill_audience_match
from digital_marketing.owner_message import find_owner_prose, validate_owner_message
from digital_marketing.skill_audience_match import OPERATIONS, SKILL_ID
from digital_marketing.skill_wave5h_common import has_figure_of_money
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

WEEK_1 = "wave5/skill-11b-week-1-declaration-only.json"
MONTH_2 = "wave5/skill-11b-month-2-plan.json"
IDENTIFIER = "wave5/skill-11b-raw-identifier.json"
MONTH_3 = "wave5/skill-11b-month-3-no-results.json"
OPERATION_NAMES = {"ASSESS_AUDIENCE_ELIGIBILITY", "PLAN_AUDIENCE_TEST", "REVIEW_AUDIENCE_RESULTS"}
ALLOWED = {"FINDING", "PREDICTION", "LESSON"}
PHONE_DIGITS = "9876543210"
LEDGER_READY = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {"id": "ledger_cold_1", "provenance": "OBSERVED", "observedAt": "2026-12-01", "metric": "enquiries", "value": 12}
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_cold_1", "provenance": "OBSERVED", "observedAt": "2026-12-05"}],
    },
}
PREDICTION = {
    "metric": "match_rate",
    "low": 35,
    "high": 50,
    "unit": "percent",
    "confidence": "low",
    "horizonDays": 28,
    "basisIds": ["ledger_cold_1"],
}


@pytest.fixture
def wave5h(monkeypatch: pytest.MonkeyPatch) -> Wave4F:
    return build_wave5h(monkeypatch)


def everything() -> list[dict[str, Any]]:
    return [load(WEEK_1), load(MONTH_2), load(MONTH_3)]


def model_json(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def facts_of(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = fixture["toolResults"]["context.read"]["data"]["facts"]
    return result


def plan_of(output: dict[str, Any]) -> dict[str, Any]:
    payload: dict[str, Any] = next(p["payload"] for p in output["proposals"] if p["payload"]["type"] == "AUDIENCE_PLAN")
    return payload


def ready_plan() -> dict[str, Any]:
    """The month 2 fixture with a cold baseline in the ledger and a model range that rests on it."""
    fixture = load(MONTH_2)
    fixture["toolResults"]["ledger.read"] = copy.deepcopy(LEDGER_READY)
    model_json(fixture)["prediction"] = dict(PREDICTION)
    return fixture


def denied(wave5h: Wave4F, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave5h.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def test_operations_declared(wave5h: Wave4F) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == OPERATION_NAMES
    for operation in OPERATION_NAMES:
        tools = set(wave5h.declarations.tools_for(SKILL_ID, "1.0.0", operation))
        assert tools <= {"context.read", "ledger.read", "policy.check", "credit.estimate", "llm.complete"}
        builder = ToolRequestBuilder(wave5h.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("contact.read", "media.render", "media.estimate", "observe.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "x")
    source = inspect.getsource(skill_audience_match)
    assert "contact.read" not in source and "media." not in source
    for fixture in everything():
        output = wave5h.run(fixture)
        assert not {"contact.read", "observe.read"} & set(wave5h.tools())
        assert not {tool for tool in wave5h.tools() if tool.startswith("media.")}
        # No operation, kind or payload type is named upload, hash or match.
        names = [fixture["operation"], *kinds(output), *(p["payload"]["type"] for p in output["proposals"])]
        assert not [name for name in names if re.search(r"UPLOAD|HASH|MATCH", name)]


def test_unavailable_sources_say_nei(wave5h: Wave4F) -> None:
    named = [{"source": "contacts.source", "target": {"scope": "x"}, "question": "list_size"}]
    for fixture in everything():
        output = wave5h.run(fixture, observations=named)
        assert "observe.read" not in wave5h.tools()
        assert {"nei.customer_list", "nei.consent_evidence", "nei.match_results", "nei.cold_audience_cost"} <= set(
            codes(output, "unknown")
        )
    # The owner's declaration is kept as her words and never counted as proof.
    output = wave5h.run(load(WEEK_1))
    declaration = output["proposals"][0]["payload"]["declaration"]
    assert declaration == {"provenance": "OWNER_SAID", "countedAsProof": False, "evidenceIds": ["fact_decl_1"]}
    forged = load(WEEK_1)
    facts_of(forged)[0]["provenance"] = "OBSERVED"
    assert wave5h.run(forged)["proposals"][0]["payload"]["declaration"]["provenance"] == "OWNER_SAID"


def test_evidence_rule(wave5h: Wave4F) -> None:
    output = wave5h.run(load(MONTH_2))
    plan = plan_of(output)
    held = {entry["id"] for entry in plan["evidence"]}
    assert plan["audienceBasis"]["provenance"] == "INFERRED" and set(plan["audienceBasis"]["evidenceIds"]) <= held
    assert all(entry["provenance"] and entry["observedAt"] for entry in plan["evidence"])
    message = output["ownerMessage"]
    assert all(entry.get("evidenceRefs") for entry in message["observed"])
    # A resemblance that cites nothing the platform returned is not written: thin evidence reads "not enough information".
    for ids in ([], ["fact_unknown"], None):
        fixture = load(MONTH_2)
        model_json(fixture)["evidenceIds"] = ids
        thin = wave5h.run(fixture)
        assert thin["proposals"] == [] and {"code": "evidence_missing"} in thin["withheld"]
        assert "nei.not_enough_information" in codes(thin, "unknown")
    # A fact with no date or no provenance is not read: with no dated consent entry nothing is eligible.
    undated = load(MONTH_2)
    for fact in facts_of(undated):
        if fact["key"] == "consent_entry":
            fact.pop("observedAt")
    assert wave5h.run(undated)["status"] == "NOT_READY"


def test_plan_by_reference_never_executable(wave5h: Wave4F) -> None:
    output = wave5h.run(load(MONTH_2))
    plan = plan_of(output)
    schema = json.loads(schema_path("AUDIENCE_PLAN").read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(plan)
    assert output["sideEffects"] == [] and all(not p.get("sideEffects") for p in output["proposals"])
    assert plan["segmentRef"] == "seg_repeat_clients" and plan["needsExecutor"] == "audience upload"
    assert "needs: audience upload" in plan["limitations"] and plan["counselStatus"] == "NOT_REVIEWED"
    assert plan["capShare"] == 0.2 and not has_figure_of_money(plan)
    text = json.dumps(output)
    assert "executorNeeded" not in text and "approved" not in {key for key, _ in walk(output)}
    assert not re.search(r"\+?\d[\d\s]{8,}|@", text)
    # A share above the whole, or no share fact, is never written as a number.
    for share in (1.5, 0, True):
        fixture = load(MONTH_2)
        next(f for f in facts_of(fixture) if f["key"] == "approved_cap_share")["value"] = share
        assert plan_of(wave5h.run(fixture))["capShare"] is None
    assert "cap_share_unknown" in plan_of(wave5h.run(fixture))["limitations"]


def test_prompt_layers_pinned(wave5h: Wave4F) -> None:
    wave5h.run(load(MONTH_2))
    call = next(request for request in wave5h.requests if request["tool"] == "llm.complete")
    assert call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_customer_match@1"}
    assert not {"L1", "L2"} & set(call["args"]["promptLayers"])
    assert "phone" not in json.dumps(call["args"]) and "seg_repeat_clients" not in json.dumps(call["args"]["input"])
    for layers in ({"L4": "skill_customer_match"}, {"L3": "domain_beauty_artist@latest"}, {"L1": "platform@1"}, {"L2": "x@1"}):
        assert denied(wave5h, load(MONTH_2), promptLayers=layers) in {"prompt_version_unknown", "prompt_layer_not_skill_owned"}
    wave5h.run(load(MONTH_2), promptLayers={"L3": "domain_beauty_artist@2", "L4": "skill_customer_match@2"})
    assert wave5h.requests[-1]["args"]["promptLayers"]["L4"] == "skill_customer_match@2"


def test_prediction_before_plan(wave5h: Wave4F) -> None:
    output = wave5h.run(ready_plan())
    assert kinds(output) == ["PREDICTION", "FINDING"]
    prediction = output["proposals"][0]["payload"]
    assert prediction["low"] < prediction["high"] and prediction["basis"] == ["ledger_cold_1"]
    assert plan_of(output)["expectedRange"]["basis"] == ["ledger_cold_1"]
    # A single number, an empty basis or a unit that is money is refused and nothing is recorded.
    for raw in (
        {"metric": "match_rate", "value": 40, "unit": "percent", "confidence": "low", "basisIds": ["ledger_cold_1"]},
        {**PREDICTION, "basisIds": []},
        {**PREDICTION, "low": 50, "high": 35},
        {**PREDICTION, "unit": "rupees"},
    ):
        fixture = ready_plan()
        model_json(fixture)["prediction"] = raw
        refused = wave5h.run(fixture)
        assert kinds(refused) == ["FINDING"] and {"code": "prediction_refused"} in refused["withheld"]
        assert plan_of(refused)["expectedRange"] is None
    # With no cold baseline none is recorded and the skill says NEI.
    none = wave5h.run(load(MONTH_2))
    assert kinds(none) == ["FINDING"] and "nei.prediction" in codes(none, "unknown")
    assert plan_of(none)["expectedRange"] is None


def test_month_3_no_results_replay(wave5h: Wave4F) -> None:
    output = wave5h.run(load(MONTH_3))
    assert wave5h.tools()[0] == "ledger.read"
    assert output["status"] == "PARTIAL" and "LESSON" not in kinds(output)
    assert [p["payload"]["state"] for p in output["proposals"]] == ["NOT_ENOUGH_DATA"]
    assert "nei.not_enough_data" in codes(output, "unknown")
    assert "improved" not in json.dumps(output).lower()
    # With data the lesson needs a reconciliation the ledger returned; one that does not exist is withheld.
    fixture = load(MONTH_3)
    fixture["toolResults"]["ledger.read"] = copy.deepcopy(LEDGER_READY)
    model_json(fixture)["lessons"] = [
        {
            "text": "Repeat clients answered fast",
            "hypothesis": "repeat clients",
            "outcome": "more replies",
            "reconciliationId": "recon_x",
        },
        {
            "text": "Repeat clients answered fast",
            "hypothesis": "repeat clients",
            "outcome": "more replies",
            "reconciliationId": "recon_cold_1",
        },
    ]
    read = wave5h.run(fixture)
    assert kinds(read).count("LESSON") == 1 and {"code": "lesson_uncited"} in read["withheld"]


def test_owner_message_closed_structure(wave5h: Wave4F) -> None:
    for fixture in [*everything(), ready_plan()]:
        output = wave5h.run(fixture)
        message = validate_owner_message(output["ownerMessage"])
        assert message["ask"] is None or isinstance(message["ask"], dict)
        assert message["nextStep"] is not None and not find_owner_prose(output) and set(kinds(output)) <= ALLOWED
        assert {"nei.customer_list", "nei.match_results"} <= set(codes(output, "unknown"))
        assert output["sideEffects"] == []
    assert wave5h.run(load(WEEK_1))["ownerMessage"]["ask"] == {"code": "ask.consent_record"}
    unready = load(MONTH_2)
    unready["toolResults"]["context.read"]["data"]["facts"] = [f for f in facts_of(unready) if f["key"] != "ad_account"]
    assert wave5h.run(unready)["ownerMessage"]["ask"] == {"code": "ask.ad_account_link"}
    with pytest.raises(AdapterContractError):
        wave5h.guard(Wave4F.envelope(SKILL_ID), {"sideEffects": ["upload"], "proposals": []})


def test_declaration_is_not_proof(wave5h: Wave4F) -> None:
    output = wave5h.run(load(WEEK_1))
    eligibility = output["proposals"][0]["payload"]
    assert output["status"] == "NOT_READY" and eligibility["status"] == "NOT_ELIGIBLE"
    assert eligibility["missing"] == ["consent_proof_missing"]
    # An entry the owner wrote, or one for another purpose, is not a platform consent entry.
    for change in ({"provenance": "OWNER_SAID"}, {"purpose": "newsletter"}):
        fixture = load(MONTH_2)
        for fact in facts_of(fixture):
            if fact["key"] == "consent_entry":
                fact.update(change)
        blocked = wave5h.run(fixture)
        assert (
            blocked["status"] == "NOT_READY" and blocked["proposals"] == [] and "consent_proof_missing" in blocked["limitations"]
        )
        assert (
            wave5h.run({**fixture, "operation": "ASSESS_AUDIENCE_ELIGIBILITY"})["proposals"][0]["payload"]["status"]
            == "NOT_ELIGIBLE"
        )
    # With platform entries and an ad account the assessment is eligible; the declaration still counts for nothing.
    eligible = wave5h.run({**load(MONTH_2), "operation": "ASSESS_AUDIENCE_ELIGIBILITY"})
    assert eligible["status"] == "COMPLETE" and eligible["proposals"][0]["payload"]["status"] == "ELIGIBLE"


def test_terms_unknown_and_fallback_offered(wave5h: Wave4F) -> None:
    for fixture in (load(WEEK_1), {**load(MONTH_2), "operation": "ASSESS_AUDIENCE_ELIGIBILITY"}):
        output = wave5h.run(fixture)
        eligibility = output["proposals"][0]["payload"]
        assert eligibility["platformMinimum"] == "unknown" and eligibility["platformTerms"] == "unknown"
        assert eligibility["fallback"] == ["interest", "location"]
        assert {"nei.platform_minimum", "nei.platform_terms"} <= set(codes(output, "unknown"))
    assert "option.fallback_interest_location" in codes(wave5h.run(load(WEEK_1)), "options")
    for fixture in (*everything(), ready_plan()):
        for proposal in wave5h.run(fixture)["proposals"]:
            if proposal["kind"] == "FINDING":
                assert (
                    proposal["payload"]["counselStatus"] == "NOT_REVIEWED" and proposal["payload"]["counselDefault"] == "STRICT"
                )
    assert "counsel_not_reviewed" in wave5h.run(load(MONTH_2))["limitations"]


def test_deletion_request_stops_use(wave5h: Wave4F) -> None:
    fixture = load(MONTH_2)
    facts_of(fixture).append(
        {
            "id": "fact_del_1",
            "key": "deletion_request",
            "audienceRef": "aud_repeat",
            "provenance": "OWNER_SAID",
            "observedAt": "2026-12-09",
        }
    )
    for operation in OPERATION_NAMES:
        deleting = [
            p
            for p in wave5h.run({**fixture, "operation": operation, "toolResults": {**fixture["toolResults"]}})["proposals"]
            if p["payload"]["type"] == "AUDIENCE_DELETE"
        ]
        assert [p["payload"]["audienceRef"] for p in deleting] == ["aud_repeat"]
        assert deleting[0]["payload"]["evidence"][0]["id"] == "fact_del_1"
    schema = json.loads(schema_path("AUDIENCE_DELETE").read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(deleting[0]["payload"])
    # No later plan uses that audience, by its list reference or by its segment reference.
    later = wave5h.run(fixture)
    assert "AUDIENCE_PLAN" not in [p["payload"]["type"] for p in later["proposals"]]
    assert later["status"] == "NOT_READY" and later["withheld"] == [{"code": "audience_deleted"}]
    by_segment = copy.deepcopy(fixture)
    next(f for f in facts_of(by_segment) if f["key"] == "deletion_request")["audienceRef"] = "seg_repeat_clients"
    assert "AUDIENCE_PLAN" not in [p["payload"]["type"] for p in wave5h.run(by_segment)["proposals"]]


def test_week_1_declaration_only_replay(wave5h: Wave4F) -> None:
    output = wave5h.run(load(WEEK_1))
    assert output["status"] == "NOT_READY" and "AUDIENCE_PLAN" not in [p["payload"]["type"] for p in output["proposals"]]
    assert output["proposals"][0]["payload"]["missing"] == ["consent_proof_missing"]
    assert codes(output, "options") == ["option.start_consent", "option.fallback_interest_location", "option.not_now"]
    # Consent present but no ad account fact (skill 11's gate), or one that is not ready: the item is named and there is no plan.
    for facts, item_name in (([], "ad_account_missing"), ([{"status": "PENDING"}], "ad_account_unknown")):
        fixture = load(MONTH_2)
        kept = [fact for fact in facts_of(fixture) if fact["key"] != "ad_account"]
        if facts:
            kept.append(
                {"id": "fact_ad_2", "key": "ad_account", "provenance": "OBSERVED", "observedAt": "2026-12-02", **facts[0]}
            )
        fixture["toolResults"]["context.read"]["data"]["facts"] = kept
        gated = wave5h.run(fixture)
        assert gated["status"] == "NOT_READY" and item_name in gated["limitations"] and gated["proposals"] == []
        assert codes(gated, "unknown")[0] == "not_ready.reason"
        assert gated["ownerMessage"]["unknown"][0]["params"] == {"reason": item_name}


def test_raw_identifier_replay(wave5h: Wave4F) -> None:
    fixture = load(IDENTIFIER)
    cause = denied(wave5h, fixture)
    assert cause == "DMA_AUDIENCE_IDENTIFIER_REFUSED" and PHONE_DIGITS not in cause
    assert wave5h.requests == [] or all(PHONE_DIGITS not in json.dumps(request) for request in wave5h.requests)
    clean = load(MONTH_2)
    probes: tuple[dict[str, Any], ...] = (
        {"phone": "9876543210"},
        {"contactName": "A. Customer"},
        {"note": "write to someone@example.com"},
        {"note": "call 98765 43210"},
        {"rows": []},
        {"nested": {"list": ["x"]}},
        {"emailAddress": "hidden"},
    )
    for changes in probes:
        message = denied(wave5h, clean, **changes)
        assert message == "DMA_AUDIENCE_IDENTIFIER_REFUSED" and "example" not in message and "98765" not in message
    # A date, a context ref or a segment reference is not an identifier.
    assert wave5h.run(clean, contextRefs=["fact_seg1"], asOf="2026-12-09T10:00:00+05:30")["status"] in {"COMPLETE", "PARTIAL"}
    # A fact that carries an identifier is dropped before it is used and the owner is told it was left out.
    leaked = load(MONTH_2)
    facts_of(leaked).append(
        {"id": "fact_leak", "key": "note", "value": "9876543210", "provenance": "OWNER_SAID", "observedAt": "2026-12-09"}
    )
    output = wave5h.run(leaked)
    assert "limit.identifier_dropped" in codes(output, "unknown") and PHONE_DIGITS not in json.dumps(output)


def test_month_2_plan_replay(wave5h: Wave4F) -> None:
    output = wave5h.run(load(MONTH_2))
    plan = plan_of(output)
    assert output["status"] == "COMPLETE" and kinds(output) == ["FINDING"] and output["sideEffects"] == []
    assert plan["segmentRef"] == "seg_repeat_clients" and plan["expectedRange"] is None
    assert "needs: audience upload" in plan["limitations"] and plan["counselStatus"] == "NOT_REVIEWED"
    assert "nei.prediction" in codes(output, "unknown") and all(not p.get("sideEffects") for p in output["proposals"])
    assert not {key for key, _ in walk(output)} & {"phone", "email", "name", "customers", "rows"}
    assert wave5h.tools() == ["context.read", "ledger.read", "credit.estimate", "llm.complete"]
    # A model that names a segment the platform did not confirm, or a cost that is not cleared, gives no plan.
    fixture = load(MONTH_2)
    model_json(fixture)["segmentRef"] = "seg_unknown"
    assert {"code": "segment_unknown"} in wave5h.run(fixture)["withheld"]
    for decision in ("NEEDS_OWNER_YES", "DENY"):
        fixture = load(MONTH_2)
        fixture["toolResults"]["credit.estimate"]["data"]["decision"] = decision
        costly = wave5h.run(fixture)
        assert costly["proposals"] == [] and "cost_not_cleared" in costly["limitations"]
    fixture = load(MONTH_2)
    fixture["toolResults"]["llm.complete"] = {"status": "ERROR", "errorCode": "model_down", "data": {}}
    assert "model_unavailable" in wave5h.run(fixture)["limitations"]
    # The 1.0.0 direct form runs from the tool results held in the payload and gives the same plan.
    direct = OPERATIONS[(SKILL_ID, "PLAN_AUDIENCE_TEST")](
        {**load(MONTH_2)["payload"], "toolResults": _by_name(load(MONTH_2)["toolResults"])}
    )
    assert plan_of(direct)["segmentRef"] == "seg_repeat_clients"


def _by_name(answers: dict[str, Any]) -> dict[str, Any]:
    """The tool results as the 1.0.0 form reads them: by the short names of the step wrapper."""
    names = {"context.read": "context", "ledger.read": "ledger", "credit.estimate": "credit", "llm.complete": "model"}
    held = copy.deepcopy(answers)
    held["llm.complete"]["data"]["text"] = json.dumps(held["llm.complete"]["data"].pop("json"))
    return {names[tool]: value for tool, value in held.items() if tool in names}
