"""WC217 skill P8 (booking, payment and catalogue): the three operations, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §10 of Skill P8 (SK-P8-R001 to SK-P8-R013)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R174 to WC217-R186
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
import json
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from wave4f_replay import Wave4F, build_wave4f, codes, kinds, load, schema_path, walk

from digital_marketing.owner_message import OwnerMessageInvalidError, find_owner_prose, item, validate_owner_message
from digital_marketing.skill_booking_payment import OPERATIONS, SKILL_ID, _no_payment_args, price_stands, refuse_payment_detail
from digital_marketing.skills import SkillInputDenied
from digital_marketing.skill_wave4f_common import checked_message
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

CATALOGUE = "skill-p8-bk-catalogue-from-owner-prices.json"
NOT_READY = "skill-p8-bk-payment-not-ready.json"
DEPOSIT = "skill-p8-bk-deposit-owner-figures.json"
ALLOWED = {"PROFILE_LABEL", "FINDING", "PREDICTION", "LESSON"}
OPERATION_NAMES = {"BUILD_SERVICE_CATALOGUE", "PLAN_BOOKING_FLOW", "REVIEW_BOOKING_FUNNEL"}
THIN = {"status": "OK", "data": {"status": "not_enough_data"}}
LEDGER_READY = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {
                "id": "ledger_bk_1",
                "provenance": "OBSERVED",
                "observedAt": "2026-11-30",
                "metric": "booking_completion",
                "value": 40,
            }
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_bk_1", "provenance": "OBSERVED", "observedAt": "2026-12-01"}],
    },
}
PREDICTION = {
    "metric": "booking_completion",
    "low": 45,
    "high": 55,
    "unit": "percent",
    "confidence": "low",
    "horizonDays": 30,
    "basisIds": ["ledger_bk_1"],
}


@pytest.fixture
def wave4f(monkeypatch: pytest.MonkeyPatch) -> Wave4F:
    return build_wave4f(monkeypatch)


def funnel_fixture(ledger: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "skillId": SKILL_ID,
        "operation": "REVIEW_BOOKING_FUNNEL",
        "payload": {"language": "en-IN", "domain": "beauty artist"},
        "toolResults": {
            "ledger.read": ledger or THIN,
            "context.read": {
                "status": "OK",
                "data": {
                    "goals": [
                        {
                            "id": "goal_book",
                            "key": "goal",
                            "value": "more paid bookings",
                            "provenance": "OWNER_SAID",
                            "observedAt": "2026-12-01",
                        }
                    ],
                    "facts": [
                        {
                            "id": "fact_svc",
                            "key": "service",
                            "value": "Bridal makeup",
                            "provenance": "OWNER_SAID",
                            "observedAt": "2026-12-01",
                        }
                    ],
                },
            },
            "credit.estimate": {"status": "OK", "data": {"decision": "PROCEED"}},
            "llm.complete": {
                "status": "OK",
                "data": {
                    "modelUsed": "mid-1",
                    "json": {
                        "finding": {"title": "Bookings held", "body": "Bookings held steady.", "evidenceIds": ["ledger_bk_1"]},
                        "lessons": [],
                    },
                },
            },
        },
    }


def everything() -> list[dict[str, Any]]:
    return [load(CATALOGUE), load(DEPOSIT), funnel_fixture()]


def model_json(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def facts_of(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = fixture["toolResults"]["context.read"]["data"]["facts"]
    return result


def denied(wave4f: Wave4F, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave4f.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def flow_payload(output: dict[str, Any]) -> dict[str, Any]:
    payload: dict[str, Any] = next(
        proposal["payload"] for proposal in output["proposals"] if proposal["payload"]["type"] == "BOOKING_FLOW"
    )
    return payload


def test_operations_declared(wave4f: Wave4F) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == OPERATION_NAMES
    for operation in OPERATION_NAMES:
        tools = set(wave4f.declarations.tools_for(SKILL_ID, "1.0.0", operation))
        assert "context.read" in tools and not {"observe.read", "contact.read"} & tools
        assert not {tool for tool in tools if tool.startswith("media.")}
        builder = ToolRequestBuilder(wave4f.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("observe.read", "media.render", "contact.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "x")
    for fixture in everything():
        wave4f.run(fixture)
        assert "observe.read" not in wave4f.tools()


def test_unobservable_booking_facts_say_nei(wave4f: Wave4F) -> None:
    named = [{"source": "google.business_profile", "target": {"placeId": "x"}, "question": "calls"}]
    for fixture in everything():
        output = wave4f.run(fixture, observations=named)
        assert not [tool for tool in wave4f.tools() if tool == "observe.read"]
        assert {"nei.funnel_drop_offs", "nei.payment_account"} <= set(codes(output, "unknown"))
        assert not {key for key, _ in walk(output)} & {"score", "defaultScore", "dropOffs", "funnel"}


def test_catalogue_from_owner_prices_replay(wave4f: Wave4F) -> None:
    output = wave4f.run(load(CATALOGUE))
    assert output["status"] == "COMPLETE" and set(kinds(output)) == {"PROFILE_LABEL"} and output["sideEffects"] == []
    entries = {proposal["payload"]["serviceId"]: proposal for proposal in output["proposals"]}
    assert {"fact_svc_bridal", "fact_svc_party"} == set(entries)
    prices = {"fact_svc_bridal": 12000.0, "fact_svc_party": 3500.0}
    for service, proposal in entries.items():
        payload = proposal["payload"]
        assert payload["price"] == prices[service] and payload["provenance"] == "OWNER_SAID" and payload["observedAt"]
        assert payload["evidenceRefs"] == [service] and payload["needsReconfirmation"] is False
        assert "nothing_published" in payload["limitations"]
    assert (
        entries["fact_svc_bridal"]["title"] == "Bridal makeup, full morning"
        and entries["fact_svc_party"]["title"] == "Party makeup"
    )
    assert "nothing_published" in output["limitations"] and "catalogue.confirm" == output["ownerMessage"]["nextStep"]["code"]
    changed = load(CATALOGUE)
    facts_of(changed)[1].pop("price")
    output = wave4f.run(changed)
    assert output["status"] == "PARTIAL" and kinds(output) == ["PROFILE_LABEL", "FINDING"]
    assert output["proposals"][1]["payload"]["missing"] == [{"serviceId": "fact_svc_party", "field": "price"}]
    assert codes(output, "ask") == ["ask.service_price"] and output["ownerMessage"]["ask"]["params"] == {
        "serviceId": "fact_svc_party"
    }
    changed = load(CATALOGUE)
    model_json(changed)["entries"] = [{"serviceId": "fact_svc_bridal", "wording": "Bridal makeup for ₹9,999"}]
    assert wave4f.run(changed)["proposals"][0]["title"] == "Bridal makeup"
    empty = load(CATALOGUE)
    facts_of(empty).clear()
    assert wave4f.run(empty)["limitations"] == ["services_missing"]


def test_prompt_layers_pinned_no_payment_data(wave4f: Wave4F) -> None:
    fixture = load(DEPOSIT)
    wave4f.run(fixture)
    model = next(request for request in wave4f.requests if request["tool"] == "llm.complete")
    assert model["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_booking_payment@1"}
    assert denied(wave4f, fixture, promptLayers={"L4": "skill_booking_payment"}) == "prompt_version_unknown"
    assert denied(wave4f, fixture, promptLayers={"L1": "platform@1"}) == "prompt_layer_not_skill_owned"
    assert denied(wave4f, fixture, promptLayers={"L2": "platform@1"}) == "prompt_layer_not_skill_owned"
    for request in wave4f.requests:
        text = json.dumps(request["args"])
        assert "payment_account" not in text and "kyc" not in text.lower() and "deposit_rule" not in text
    assert model["args"]["input"]["text"] == "operation=PLAN_BOOKING_FLOW"


def test_prediction_only_with_baseline(wave4f: Wave4F) -> None:
    def flow(raw: dict[str, Any] | None, ledger: bool = True) -> dict[str, Any]:
        fixture = load(DEPOSIT)
        if ledger:
            fixture["toolResults"]["ledger.read"] = LEDGER_READY
        model_json(fixture)["prediction"] = raw
        return wave4f.run(fixture)

    output = flow(PREDICTION)
    assert kinds(output) == ["PREDICTION", "FINDING"]
    prediction = output["proposals"][0]["payload"]
    assert (prediction["low"], prediction["high"], prediction["confidence"], prediction["horizonDays"], prediction["basis"]) == (
        45, 55, "low", 30, ["ledger_bk_1"],
    )  # fmt: skip
    for refused in ({**PREDICTION, "high": 45}, {**PREDICTION, "basisIds": []}, {**PREDICTION, "basisIds": ["fact_nobody_said"]}):
        output = flow(refused)
        assert "PREDICTION" not in kinds(output) and {"code": "prediction_refused"} in output["withheld"]
    output = flow(PREDICTION, ledger=False)
    assert "PREDICTION" not in kinds(output)
    assert {"code": "nei.prediction", "params": {"reason": "no_baseline"}} in output["ownerMessage"]["unknown"]


def test_owner_message_closed_structure(wave4f: Wave4F) -> None:
    for fixture in everything():
        output = wave4f.run(fixture)
        message = output["ownerMessage"]
        assert validate_owner_message(message) == message
        assert message["nextStep"] is not None and (message["ask"] is None or isinstance(message["ask"], dict))
        assert find_owner_prose(output) == []
        said = [entry["code"] for group in ("observed", "unknown", "options") for entry in message[group]] + [
            message["nextStep"]["code"]
        ]
        assert not [
            code for code in said if "live" in code and code != "limit.nothing_live" and code != "flow.review_nothing_live"
        ]
    flow = wave4f.run(load(DEPOSIT))
    assert flow_payload(flow)["live"] is False and "limit.nothing_live" in codes(flow, "unknown")
    assert codes(flow, "ask") == ["ask.refund_terms"] and codes(flow, "nextStep") == ["flow.review_nothing_live"]
    with pytest.raises(OwnerMessageInvalidError, match="already in context"):
        checked_message({"refund_terms"}, ask=item("ask.refund_terms"), next_step=item("flow.review_nothing_live"))
    fixture = load(DEPOSIT)
    facts_of(fixture).append(
        {
            "id": "fact_refund",
            "key": "refund_terms",
            "value": "Deposit refundable until the day before",
            "provenance": "OWNER_SAID",
            "observedAt": "2026-12-08T09:13:00Z",
        }
    )
    assert wave4f.run(fixture)["ownerMessage"]["ask"] is None
    funnel = funnel_fixture()
    assert codes(wave4f.run(funnel), "ask") == ["ask.bookings_this_week"]
    facts_of(funnel).append(
        {"id": "fact_week", "key": "bookings_this_week", "value": 4, "provenance": "OWNER_SAID", "observedAt": "2026-12-01"}
    )
    assert wave4f.run(funnel)["ownerMessage"]["ask"] is None


def test_review_not_enough_data(wave4f: Wave4F) -> None:
    output = wave4f.run(funnel_fixture())
    assert wave4f.steps[0][0]["tool"] == "ledger.read"
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"
    assert "LESSON" not in kinds(output) and "nei.not_enough_data" in codes(output, "unknown")
    assert {"improved", "movement", "improvement"}.isdisjoint({key for key, _ in walk(output)})
    ready = funnel_fixture(LEDGER_READY)
    output = wave4f.run(ready)
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "RESULTS"


def test_no_money_and_no_account_detail(wave4f: Wave4F) -> None:
    fixture = load(DEPOSIT)
    gateway_key = "rzp_" + "live_" + "abc123XYZ"
    credential = "api_" + "key=" + "abcdef123456"
    card = " ".join(["4111"] * 3 + ["1111"])
    for detail in ("123456789012", "HDFC0001234", "rupali@okaxis", card, gateway_key, credential):
        assert denied(wave4f, fixture, ownerTurn={"note": f"pay to {detail}"}) in {
            "DMA_PAYMENT_DETAIL_REFUSED",
            "DMA_CREDENTIAL_REFUSED",
        }
    with pytest.raises(SkillInputDenied):
        refuse_payment_detail({"nested": [{"value": "account 123456789012"}]})
    refuse_payment_detail({"price": 12000, "asOf": "2026-12-09T10:00:00Z", "note": "deposit 2000"})

    def echo(tool: str, args: dict[str, Any], cost_class: str, purpose: str, required: bool, suffix: str) -> dict[str, Any]:
        return {"args": args}

    with pytest.raises(SkillInputDenied):
        _no_payment_args(echo)("llm.complete", {"input": {"text": "pay 123456789012"}}, "model_mid", "x", True, "m")
    held = load(DEPOSIT)
    next(entry for entry in facts_of(held) if entry["key"] == "payment_account")["value"] = "123456789012"
    output = wave4f.run(held)
    assert "123456789012" not in json.dumps(output) and "123456789012" not in json.dumps(wave4f.requests)
    assert output["status"] == "COMPLETE"
    risky = load(DEPOSIT)
    for text, code in (
        ("We collect the money and pay out weekly.", "money_handling_refused"),
        ("We hold the deposit until the day.", "money_handling_refused"),
        ("A GST invoice will be sent.", "tax_text_refused"),
    ):
        model_json(risky)["summary"] = text
        output = wave4f.run(risky)
        assert {"code": code} in output["withheld"] and flow_payload(output)["summary"] is None
    keys = {key for output_ in (wave4f.run(load(DEPOSIT)), wave4f.run(load(CATALOGUE))) for key, _ in walk(output_)}
    assert not keys & {"amount", "payout", "collect", "escrow", "accountNumber", "ifsc", "upi", "gst", "tax"}


def test_refund_terms_from_owner_only(wave4f: Wave4F) -> None:
    output = wave4f.run(load(DEPOSIT))
    payload = flow_payload(output)
    assert payload["refundTerms"] == "asked" and "nei.refund_terms" in codes(output, "unknown")
    assert payload["counselStatus"] == "NOT_REVIEWED" and payload["counselDefault"] == "STRICT"
    assert codes(output, "ask") == ["ask.refund_terms"]
    fixture = load(DEPOSIT)
    facts_of(fixture).append(
        {
            "id": "fact_refund",
            "key": "refund_terms",
            "value": "Deposit refundable until the day before",
            "provenance": "OWNER_SAID",
            "observedAt": "2026-12-08T09:13:00Z",
        }
    )
    output = wave4f.run(fixture)
    payload = flow_payload(output)
    assert payload["refundTerms"] == {"ref": "fact_refund", "text": "Deposit refundable until the day before"}
    assert "nei.refund_terms" not in codes(output, "unknown") and payload["counselStatus"] == "NOT_REVIEWED"


def test_deposit_owner_figures_replay(wave4f: Wave4F) -> None:
    output = wave4f.run(load(DEPOSIT))
    payload = flow_payload(output)
    assert output["status"] == "COMPLETE" and output["sideEffects"] == []
    assert payload["depositOptions"] == [{"ref": "fact_deposit", "value": 2000.0, "unit": "amount"}]
    assert payload["steps"] == ["choose_service", "pick_day", "owner_confirms", "request_deposit", "confirm_booking"]
    assert (
        payload["moneyStays"] == "OWNER_ACCOUNT"
        and payload["live"] is False
        and payload["executorNeeded"]["operation"] == "payment.link.create"
    )
    assert payload["policyVerdict"] == "PASS" and "policy.check" in wave4f.tools()
    assert {"fact_deposit", "fact_svc_bridal"} == {entry["id"] for entry in payload["evidence"]}
    other = load(DEPOSIT)
    model_json(other)["depositOptions"] = [
        {"kind": "FIXED", "valueRef": "fact_svc_bridal"},
        {"kind": "FIXED", "valueRef": "fact_made_up"},
    ]
    output = wave4f.run(other)
    assert flow_payload(output)["depositOptions"] == [] and output["withheld"].count({"code": "figure_not_owner"}) == 2
    figures = load(DEPOSIT)
    model_json(figures)["summary"] = "Pay ₹5,000 to confirm the booking."
    output = wave4f.run(figures)
    assert {"code": "figure_not_owner"} in output["withheld"] and flow_payload(output)["summary"] is None


def test_stale_price_needs_reconfirmation(wave4f: Wave4F) -> None:
    assert price_stands("2026-12-08T09:00:00Z", "2026-12-09T10:00:00Z", 72)
    assert not price_stands("2026-12-08T09:00:00Z", "2026-12-12T10:00:00Z", 72)
    assert not price_stands("not a date", "2026-12-09T10:00:00Z") and not price_stands("2026-12-08T09:00:00Z", None)
    assert not price_stands("2026-12-10T09:00:00Z", "2026-12-09T10:00:00Z")
    output = wave4f.run(load(CATALOGUE), asOf="2026-12-20T10:00:00Z")
    assert output["status"] == "PARTIAL"
    assert all(proposal["payload"]["needsReconfirmation"] is True for proposal in output["proposals"])
    assert codes(output, "ask") == ["ask.reconfirm_price"] and "price.reconfirm" in codes(output, "unknown")
    assert codes(output, "nextStep") == ["catalogue.reconfirm"]
    assert all(proposal["payload"]["price"] in (12000.0, 3500.0) for proposal in output["proposals"])
    fresh = wave4f.run(load(CATALOGUE), asOf="2026-12-20T10:00:00Z", approvalWindowHours=720)
    assert all(proposal["payload"]["needsReconfirmation"] is False for proposal in fresh["proposals"])
    fixture = load(CATALOGUE)
    del fixture["payload"]["asOf"]
    assert all(proposal["payload"]["needsReconfirmation"] is True for proposal in wave4f.run(fixture)["proposals"])


def test_payment_not_ready_replay(wave4f: Wave4F) -> None:
    output = wave4f.run(load(NOT_READY))
    assert output["status"] == "NOT_READY" and output["proposals"] == [] and output["limitations"] == ["payment_account_missing"]
    assert codes(output, "ask") == ["ask.payment_account_ready"] and len(output["ownerMessage"]["unknown"]) == 1
    fixture = load(DEPOSIT)
    facts_of(fixture)[:] = [entry for entry in facts_of(fixture) if entry["key"] != "kyc_status"]
    output = wave4f.run(fixture)
    assert output["status"] == "NOT_READY" and codes(output, "ask") == ["ask.kyc_status"]
    pending = load(DEPOSIT)
    next(entry for entry in facts_of(pending) if entry["key"] == "payment_account")["value"] = "no"
    assert wave4f.run(pending)["limitations"] == ["payment_account_missing"]
    catalogue = copy.deepcopy(load(NOT_READY))
    catalogue["operation"] = "BUILD_SERVICE_CATALOGUE"
    output = wave4f.run(catalogue)
    assert output["status"] in {"COMPLETE", "PARTIAL"} and kinds(output) == ["PROFILE_LABEL"]


def test_payloads_validate_against_schemas(wave4f: Wave4F) -> None:
    fixtures = [*everything(), funnel_fixture(LEDGER_READY)]
    stale = load(CATALOGUE)
    facts_of(stale)[1].pop("price")
    fixtures.append(stale)
    predicted = load(DEPOSIT)
    predicted["toolResults"]["ledger.read"] = LEDGER_READY
    model_json(predicted)["prediction"] = PREDICTION
    fixtures.append(predicted)
    for fixture in fixtures:
        for proposal in wave4f.run(fixture)["proposals"]:
            schema = json.loads(schema_path(proposal["payload"]["type"]).read_text(encoding="utf-8"))
            Draft202012Validator(schema).validate(proposal["payload"])
