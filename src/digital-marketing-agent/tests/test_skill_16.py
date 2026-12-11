"""WC219 skill 16 (customer lifecycle): the four operations, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-7-pack.md §10 of Skill 16 (SK-16-R001 to SK-16-R014)
# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R084 to WC219-R097
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from wave7s2_replay import (
    ALLOW,
    CREDIT,
    Wave6F,
    build_wave7,
    codes,
    context,
    kinds,
    ledger,
    load,
    load_fragment,
    model,
    ok,
    schema_path,
    types,
    walk,
)

from digital_marketing import skill_lifecycle
from digital_marketing.owner_message import find_owner_prose, validate_owner_message
from digital_marketing.skill_lifecycle import OPERATIONS, SKILL_ID
from digital_marketing.skill_wave7s2_common import DraftInvalidError, validate_draft
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

NO_VISIT = "skill-16-no-visit-record-not-ready.json"
FIRST_BATCH = "skill-16-first-batch-consented.json"
REACTIVATION = "skill-16-reactivation-batch-approval.json"
MONTH_3 = "skill-16-month-3-thin-ledger.json"
OPERATION_NAMES = {"PLAN_LIFECYCLE", "PROPOSE_DUE_MESSAGES", "PROPOSE_REACTIVATION", "REVIEW_LIFECYCLE_RESULTS"}
PHASES = {
    "PLAN_LIFECYCLE": ["O", "I", "E", "S", "A"],
    "PROPOSE_DUE_MESSAGES": ["O", "I", "E", "A"],
    "PROPOSE_REACTIVATION": ["O", "I", "E", "S", "A"],
    "REVIEW_LIFECYCLE_RESULTS": ["O", "I", "E", "S", "M"],
}
READY = ["WHATSAPP_BUSINESS_ENGAGEMENT"]
TEXT = "Hello, a gentle note that your next visit is coming up. Reply here to pick a time."


@pytest.fixture
def wave7(monkeypatch: pytest.MonkeyPatch) -> Wave6F:
    return build_wave7(monkeypatch)


def model_of(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def plan_fixture(**changes: Any) -> dict[str, Any]:
    fixture: dict[str, Any] = {
        "skillId": SKILL_ID,
        "operation": "PLAN_LIFECYCLE",
        "payload": {
            "language": "en-IN",
            "domain": "beauty artist",
            "channel": "whatsapp",
            "asOf": "2026-12-10",
            "readySkills": READY,
        },
        "toolResults": {
            "context.read": context(
                ("c1",),
                facts=(
                    {
                        "id": "fact_src",
                        "key": "contact_source",
                        "value": "owner_said",
                        "provenance": "OWNER_SAID",
                        "observedAt": "2026-12-01",
                    },
                ),
            ),
            "ledger.read": ok({"status": "not_enough_data"}),
            "credit.estimate": CREDIT,
            "llm.complete": model(
                purpose="reminder", audienceRule="visit_gap_over_cycle", templateText=TEXT, evidenceIds=["fact_visit_c1"]
            ),
            "policy.check": ALLOW,
        },
    }
    fixture["payload"].update(changes)
    return fixture


def everything() -> list[dict[str, Any]]:
    return [plan_fixture(), load(NO_VISIT), load(FIRST_BATCH), load(REACTIVATION), load(MONTH_3)]


def denied(wave7: Wave6F, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave7.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def drafts(output: dict[str, Any]) -> list[dict[str, Any]]:
    return [proposal for proposal in output["proposals"] if proposal["kind"] == "MESSAGE_OUTBOUND"]


def withheld_codes(output: dict[str, Any]) -> list[str]:
    return [entry["code"] for entry in output["withheld"]]


def test_operations_declared(wave7: Wave6F) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == OPERATION_NAMES
    declared = {entry["operation"]: entry for entry in load_fragment(SKILL_ID)["declarations"]}
    assert set(declared) == OPERATION_NAMES
    for operation in OPERATION_NAMES:
        assert declared[operation]["phases"] == PHASES[operation]
        tools = set(wave7.declarations.tools_for(SKILL_ID, "1.0.0", operation))
        assert "observe.read" not in tools and not {tool for tool in tools if tool.startswith("media.")}
        builder = ToolRequestBuilder(wave7.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("observe.read", "media.render", "media.estimate"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "x")
    for operation in ("PROPOSE_DUE_MESSAGES", "PROPOSE_REACTIVATION"):
        assert "contact.read" in wave7.declarations.tools_for(SKILL_ID, "1.0.0", operation)
    for fixture in everything():
        wave7.run(fixture)
        assert not {"observe.read", "media.render", "media.estimate"} & set(wave7.tools())


def test_payloads_match_their_schemas(wave7: Wave6F) -> None:
    ready = load(MONTH_3)
    ready["toolResults"]["ledger.read"] = ledger(
        {"id": "ledger_1", "provenance": "OBSERVED", "observedAt": "2026-12-05", "metric": "x", "value": 1}
    )
    outputs = [wave7.run(fixture) for fixture in [*everything(), ready]]
    seen: set[str] = set()
    for output in outputs:
        for proposal in output["proposals"]:
            payload = proposal["payload"]
            schema = json.loads(schema_path(payload["type"]).read_text(encoding="utf-8"))
            Draft202012Validator(schema).validate(payload)
            seen.add(payload["type"])
    assert {
        "LIFECYCLE_SEQUENCE",
        "SKILL_GOAL",
        "LIFECYCLE_FINDING",
        "LIFECYCLE_MESSAGE_DRAFT",
        "LIFECYCLE_HANDOVER",
        "PREDICTION_RANGE",
    } <= seen
    block = load_fragment(SKILL_ID)["block"]
    for proposal_type in block["proposalTypes"]:
        assert schema_path(proposal_type["payloadType"]).exists()


def test_no_visit_record_says_nei(wave7: Wave6F) -> None:
    for operation in ("PLAN_LIFECYCLE", "PROPOSE_DUE_MESSAGES", "PROPOSE_REACTIVATION"):
        fixture = load(NO_VISIT)
        fixture["operation"] = operation
        if operation == "PLAN_LIFECYCLE":
            fixture["payload"].pop("contactIds")
        output = wave7.run(fixture)
        assert output["status"] == "NOT_READY" and output["proposals"] == [] and output["sideEffects"] == []
        assert {"not_ready.reason", "nei.visit_record"} <= set(codes(output, "unknown"))
        assert codes(output, "ask") == ["ask.visit_record_method"] and codes(output, "nextStep") == ["gate.share_visit_list"]
        assert not {"llm.complete", "policy.check", "observe.read"} & set(wave7.tools())
    # A source outside the inbox events and `context.read` is named, never built.
    output = wave7.run(load(FIRST_BATCH), observations=["call.tracking", "instagram.public_profile"])
    assert "observe.read" not in wave7.tools()
    assert codes(output, "unknown").count("source.not_observable_yet") == 2 and "source_not_observable" in output["limitations"]
    # The question is asked once: when the owner already said how she records visits it is not asked again.
    said = load(NO_VISIT)
    said["toolResults"]["context.read"]["data"]["facts"] = [
        {
            "id": "fact_method",
            "key": "visit_record_method",
            "value": "paper book",
            "provenance": "OWNER_SAID",
            "observedAt": "2026-12-01",
        }
    ]
    assert wave7.run(said)["ownerMessage"]["ask"] is None


def test_due_needs_evidence(wave7: Wave6F) -> None:
    output = wave7.run(load(FIRST_BATCH))
    for proposal in drafts(output):
        payload = proposal["payload"]
        ids = {fact["id"] for fact in payload["factsUsed"]}
        assert any(fact["id"].startswith("fact_visit_") for fact in payload["factsUsed"])
        assert all(fact["provenance"] and fact["observedAt"] for fact in payload["factsUsed"]) and len(ids) == 2
        assert payload["consent"]["ref"] and payload["consent"]["recordedAt"] and payload["consent"]["purpose"] == "reminder"
    # A claim that does not cite the customer's own visit fact is not emitted, nor one citing something the platform did not return.
    for cited in ([], ["fact_visit_c2"], ["fact_unknown"]):
        fixture = load(FIRST_BATCH)
        model_of(fixture)["due"][0]["evidenceIds"] = cited
        refused = wave7.run(fixture)
        assert [p["payload"]["contactRef"] for p in drafts(refused)] == ["c2"] and "evidence_missing" in withheld_codes(refused)
    # A customer with no visit fact is never called due, even when the model names her.
    fixture = load(FIRST_BATCH)
    fixture["toolResults"]["context.read"]["data"]["facts"] = [
        fact for fact in fixture["toolResults"]["context.read"]["data"]["facts"] if fact["id"] != "fact_visit_c2"
    ]
    model_of(fixture)["prediction"]["basisIds"] = ["fact_visit_c1"]
    output = wave7.run(fixture)
    assert [p["payload"]["contactRef"] for p in drafts(output)] == ["c1"]
    assert {"contactRef": "c2", "reason": "no_visit"} in next(p for p in output["proposals"] if p["kind"] == "FINDING")[
        "payload"
    ]["entries"]
    # A visit that was not completed is not a visit the customer made.
    fixture = load(FIRST_BATCH)
    fixture["toolResults"]["context.read"]["data"]["facts"][0]["status"] = "cancelled"
    assert [p["payload"]["contactRef"] for p in drafts(wave7.run(fixture))] == ["c2"]


def test_shape_and_contact_source_refused(wave7: Wave6F) -> None:
    output = wave7.run(plan_fixture())
    assert kinds(output) == ["GOAL", "FINDING", "CONTENT"] and types(output) == [
        "SKILL_GOAL",
        "LIFECYCLE_FINDING",
        "LIFECYCLE_SEQUENCE",
    ]
    assert output["sideEffects"] == [] and all(
        "sideEffects" not in proposal or not proposal["sideEffects"] for proposal in output["proposals"]
    )
    sequence = output["proposals"][2]["payload"]
    assert sequence["state"] == "DRAFT" and sequence["contactSource"] == "OWNER_SAID" and sequence["exceptionOnly"] is False
    assert sequence["approval"] == "OWNER_APPROVES_FIRST_SEQUENCE" and sequence["policyVerdict"] == "ALLOW"
    assert sequence["cadence"] == {"source": "RULE_SET"} and sequence["frequencyCap"]["source"] == "RULE_SET"
    assert sequence["counsel_status"] == "NOT_REVIEWED" and sequence["lawfulBasis"] == "CONSENT_PER_CONTACT"
    # No number is held in the sequence: a cadence or a cap in a payload changes nothing.
    changed = wave7.run(plan_fixture(), cadenceDays=7, weeklyCap=3)
    assert changed["proposals"][2]["payload"]["cadence"] == {"source": "RULE_SET"}
    numbers = [
        value
        for _, value in walk(changed["proposals"][2]["payload"])
        if isinstance(value, (int, float)) and not isinstance(value, bool)
    ]
    assert numbers == []
    for source in ("PURCHASED", "SCRAPED", "UNSUBSTANTIATED", "CROSS_PURPOSE", "PARTNER_LIST"):
        refused = wave7.run(plan_fixture(), contactSource=source)
        assert refused["proposals"] == [] and refused["limitations"] == ["contact_source_refused"]
        assert "limit.contact_source_refused" in codes(refused, "unknown")
    for source in ("OWNER_SAID", "OBSERVED"):
        assert types(wave7.run(plan_fixture(), contactSource=source))[-1] == "LIFECYCLE_SEQUENCE"
    missing = plan_fixture()
    missing["toolResults"]["context.read"]["data"]["facts"].pop()
    stopped = wave7.run(missing)
    assert stopped["status"] == "NOT_READY" and codes(stopped, "ask") == ["ask.contact_source"]
    assert denied(wave7, plan_fixture(), contactSource="purchased list") == "DMA_16_SOURCE_INVALID"
    # The plan asks for evidence, a known purpose and a screened template.
    for changes in (
        {"evidenceIds": []},
        {"evidenceIds": ["fact_unknown"]},
        {"purpose": "weekly_spam"},
        {"audienceRule": "everyone"},
    ):
        fixture = plan_fixture()
        model_of(fixture).update(changes)
        assert wave7.run(fixture)["proposals"] == []
    for text in ("You are cured, guaranteed.", "Call 9812345678 now", "A free gift for you"):
        fixture = plan_fixture()
        model_of(fixture)["templateText"] = text
        assert wave7.run(fixture)["proposals"] == [], text
    held = plan_fixture()
    held["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": "HOLD_FOR_OWNER"}}
    assert wave7.run(held)["proposals"] == []


def test_layers_pinned(wave7: Wave6F) -> None:
    for fixture in everything():
        wave7.run(fixture)
        for request in wave7.of("llm.complete"):
            assert request["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_customer_lifecycle@1"}
            assert re.fullmatch(r"operation=[A-Z_]+", request["args"]["input"]["text"])
    fixture = load(FIRST_BATCH)
    assert denied(wave7, fixture, promptLayers={"L4": "skill_customer_lifecycle"}) == "prompt_version_unknown"
    assert denied(wave7, fixture, promptLayers={"L3": "domain"}) == "prompt_version_unknown"
    assert denied(wave7, fixture, promptLayers={"L1": "platform@1"}) == "prompt_layer_not_skill_owned"
    assert denied(wave7, fixture, promptLayers={"L2": "platform@1"}) == "prompt_layer_not_skill_owned"
    # A fallback to another tier is recorded on every draft.
    fallback = load(FIRST_BATCH)
    fallback["toolResults"]["llm.complete"]["data"]["fallbackFrom"] = "frontier-1"
    for proposal in drafts(wave7.run(fallback)):
        assert proposal["payload"]["modelUsed"] == {"modelUsed": "mid-1", "fallbackFrom": "frontier-1"}


def test_prediction_before_act(wave7: Wave6F) -> None:
    output = wave7.run(load(FIRST_BATCH))
    assert kinds(output)[0] == "PREDICTION" and output["proposals"][0]["payload"]["metric"] == "repeat_booking_rate"
    prediction = output["proposals"][0]["payload"]
    assert (prediction["low"], prediction["high"], prediction["unit"], prediction["horizonDays"]) == (10, 20, "percent", 90)
    assert prediction["confidence"] == "low" and prediction["basis"] == ["fact_visit_c1", "fact_visit_c2"]
    # The first batch is not proposed without a range that cites its basis: a single number and an empty basis are refused.
    for bad in (
        {"metric": "repeat_booking_rate", "low": 12, "unit": "percent", "confidence": "low", "basisIds": ["fact_visit_c1"]},
        {"metric": "repeat_booking_rate", "low": 10, "high": 20, "unit": "percent", "confidence": "low", "basisIds": []},
        {
            "metric": "repeat_booking_rate",
            "low": 10,
            "high": 20,
            "unit": "percent",
            "confidence": "low",
            "basisIds": ["fact_unknown"],
        },
        None,
    ):
        fixture = load(FIRST_BATCH)
        model_of(fixture)["prediction"] = bad
        refused = wave7.run(fixture)
        assert drafts(refused) == [] and "prediction_first" in withheld_codes(refused)
    # Once the ledger holds an earlier repeat-booking result, a missing prediction does not stop the batch.
    later = load(FIRST_BATCH)
    later["toolResults"]["ledger.read"] = ledger(
        {"id": "ledger_1", "provenance": "OBSERVED", "observedAt": "2026-11-30", "metric": "repeat_booking_rate", "value": 12}
    )
    model_of(later)["prediction"] = None
    output = wave7.run(later)
    assert len(drafts(output)) == 2 and "PREDICTION" not in kinds(output)


def test_month_3_thin_ledger_replay(wave7: Wave6F) -> None:
    output = wave7.run(load(MONTH_3))
    assert wave7.first_step_tools()[0] == "ledger.read"
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"
    assert "LESSON" not in kinds(output) and "nei.not_enough_data" in codes(output, "unknown")
    assert {"nei.best_reminder_week", "nei.repeat_effect"} <= set(codes(output, "unknown"))
    assert "llm.complete" not in wave7.tools() and not re.search(
        r"best (?:reminder )?week", json.dumps(output["proposals"]), re.I
    )
    ready = load(MONTH_3)
    ready["toolResults"]["ledger.read"] = ledger(
        {"id": "ledger_1", "provenance": "OBSERVED", "observedAt": "2026-12-05", "metric": "repeat_booking_rate", "value": 12}
    )
    model_of(ready)["prediction"] = {
        "metric": "repeat_booking_rate", "low": 8, "high": 14, "unit": "percent", "confidence": "low", "horizonDays": 90, "basisIds": ["ledger_1"],
    }  # fmt: skip
    output = wave7.run(ready)
    assert "LESSON" in kinds(output) and "PREDICTION" in kinds(output)
    # Even with data, a finding that names a best reminder week is not passed on.
    assert not [p for p in output["proposals"] if re.search(r"best week", str(p.get("body", "")), re.I)]


def test_owner_message_closed_and_customer_draft_distinct(wave7: Wave6F) -> None:
    for fixture in everything():
        output = wave7.run(fixture)
        validate_owner_message(output["ownerMessage"])
        assert find_owner_prose(output) == []
        assert len(codes(output, "ask")) <= 1
    output = wave7.run(load(FIRST_BATCH))
    owner_fields = {"observed", "unknown", "ask", "nextStep", "options", "evidenceRefs"}
    for proposal in drafts(output):
        payload = proposal["payload"]
        assert not owner_fields & set(payload) and payload["commitments"] == [] and payload["audience"] == "CUSTOMER"
        assert payload["text"] == proposal["body"] and payload["contactRef"] in {"c1", "c2"}
    # One gentle message per contact: the same customer named twice gets one draft.
    twice = load(FIRST_BATCH)
    model_of(twice)["due"].append(copy.deepcopy(model_of(twice)["due"][0]))
    output = wave7.run(twice)
    assert [p["payload"]["contactRef"] for p in drafts(output)] == ["c1", "c2"] and "one_per_contact" in withheld_codes(output)
    # The owner's words are structure; free prose anywhere else in the output is refused at the adapter boundary.
    envelope = wave7.envelope(SKILL_ID)
    with pytest.raises(AdapterContractError):
        wave7.guard(envelope, {**output, "note": "this is a sentence of owner prose"})
    # The draft validator refuses what the shape forbids.
    good = drafts(output)[0]["payload"]
    for broken in (
        {"commitments": ["we promise"]},
        {"observed": []},
        {"contactRef": "+919812345678"},
        {"contactRef": "a@b.in"},
        {"contactRef": "9198123456"},
        {"audience": "OWNER"},
        {"text": " "},
    ):
        with pytest.raises(DraftInvalidError):
            validate_draft({**good, **broken})


def test_first_batch_consented_replay(wave7: Wave6F) -> None:
    output = wave7.run(load(FIRST_BATCH))
    assert kinds(output) == ["PREDICTION", "FINDING", "MESSAGE_OUTBOUND", "MESSAGE_OUTBOUND"] and output["sideEffects"] == []
    assert [p["payload"]["purpose"] for p in drafts(output)] == ["REMINDER", "REMINDER"]
    finding = output["proposals"][1]["payload"]
    assert finding["state"] == "CANNOT_CONTACT" and finding["entries"] == [{"contactRef": "c3", "reason": "no_consent"}]
    assert "limit.cannot_contact" in codes(output, "unknown") and output["ownerMessage"]["unknown"][0]["params"] == {"count": 1}
    assert codes(output, "nextStep") == ["batch.approve"] and codes(output, "ask") == []
    for proposal in drafts(output):
        payload = proposal["payload"]
        assert (
            payload["counsel_status"] == "NOT_REVIEWED" and payload["policyVerdict"] == "ALLOW" and payload["automatic"] is False
        )
        assert payload["approvalMode"] == "OWNER_APPROVES_BATCH" and payload["batchSize"] == 2
    assert {request["args"]["contactId"] for request in wave7.of("policy.check")} == {"c1", "c2"}
    assert "consent.optin" in wave7.of("policy.check")[0]["args"]["context"]["checks"]
    # STOP, suppression, a revoked entry and a purpose that is not this one each remove a contact; nothing is drafted for them.
    for change in ({"suppressed": True}, {"stopped": True}):
        fixture = load(FIRST_BATCH)
        fixture["toolResults"]["contact.read:c1"]["data"].update(change)
        output = wave7.run(fixture)
        assert [p["payload"]["contactRef"] for p in drafts(output)] == ["c2"]
        assert {"contactRef": "c1", "reason": "stopped"} in next(p for p in output["proposals"] if p["kind"] == "FINDING")[
            "payload"
        ]["entries"]
    fixture = load(FIRST_BATCH)
    fixture["toolResults"]["contact.read:c1"]["data"]["consent"][0]["revoked"] = True
    assert [p["payload"]["contactRef"] for p in drafts(wave7.run(fixture))] == ["c2"]
    fixture = load(FIRST_BATCH)
    fixture["toolResults"]["contact.read:c1"]["data"]["consent"] = [
        {
            "ref": "consent_x",
            "channel": "whatsapp",
            "purpose": "reminder",
            "recordedAt": "2026-11-01",
            "reason": "STOP",
            "revoked": True,
        }
    ]
    assert [p["payload"]["contactRef"] for p in drafts(wave7.run(fixture))] == ["c2"]
    # A customer who started a chat consented to a reply, not to a reminder: the model cannot name a purpose she did not give.
    fixture = load(FIRST_BATCH)
    model_of(fixture)["due"][0]["kind"] = "thank_you"
    output = wave7.run(fixture)
    assert [p["payload"]["contactRef"] for p in drafts(output)] == ["c2"]
    assert {"contactRef": "c1", "reason": "no_consent_for_purpose"} in next(
        p for p in output["proposals"] if p["kind"] == "FINDING"
    )["payload"]["entries"]
    # Policy not enabled, held, changed or unanswered gives no draft: an unavailable check is never a pass.
    for verdict in (
        {"status": "ERROR", "errorCode": "not_enabled", "data": {}},
        {"status": "OK", "data": {"verdict": "HOLD_FOR_OWNER"}},
        {"status": "OK", "data": {"verdict": "ALLOW_WITH_CHANGES"}},
        {"status": "OK", "data": {"verdict": "BLOCK"}},
        {"status": "ERROR", "errorCode": "unreachable", "data": {}},
    ):
        fixture = load(FIRST_BATCH)
        fixture["toolResults"]["policy.check"] = verdict
        refused = wave7.run(fixture)
        assert drafts(refused) == [] and refused["status"] == "PARTIAL" and len(refused["withheld"]) == 2
    # Contact answers that are final, unreadable or undated name nobody.
    for answer, reason in (
        ({"status": "ERROR", "errorCode": "contact_not_found", "data": {}}, "not_found"),
        ({"status": "ERROR", "errorCode": "not_enabled", "data": {}}, "not_enabled"),
        ({"status": "ERROR", "errorCode": "thread_muted", "data": {}}, "in_handover"),
        ({"status": "ERROR", "errorCode": "window_closed", "data": {}}, "window_closed"),
        ({"status": "ERROR", "data": {}}, "unreadable"),
        ({"status": "OK", "data": {"contactId": "c_other", "observedAt": "2026-12-09"}}, "unreadable"),
        ({"status": "OK", "data": {"contactId": "c1"}}, "unreadable"),
    ):
        fixture = load(FIRST_BATCH)
        fixture["toolResults"]["contact.read:c1"] = answer
        output = wave7.run(fixture)
        assert [p["payload"]["contactRef"] for p in drafts(output)] == ["c2"]
        assert {"contactRef": "c1", "reason": reason} in next(p for p in output["proposals"] if p["kind"] == "FINDING")[
            "payload"
        ]["entries"]
    held = load(FIRST_BATCH)
    held["toolResults"]["contact.read:c1"]["data"]["thread"]["state"] = "MUTED_BY_OWNER"
    assert [p["payload"]["contactRef"] for p in drafts(wave7.run(held))] == ["c2"]


def test_reactivation_batch_approval_replay(wave7: Wave6F) -> None:
    output = wave7.run(load(REACTIVATION))
    assert kinds(output) == ["PREDICTION", "HANDOVER", "MESSAGE_OUTBOUND", "MESSAGE_OUTBOUND"]
    batch = drafts(output)
    assert [p["payload"]["contactRef"] for p in batch] == ["c1", "c3"]
    for proposal in batch:
        payload = proposal["payload"]
        assert (
            payload["purpose"] == "REACTIVATION"
            and payload["messageClass"] == "MARKETING"
            and payload["offerRef"] == "offer_welcome_back"
        )
        assert (
            payload["approvalMode"] == "OWNER_APPROVES_BATCH" and payload["exceptionOnly"] is False and payload["batchSize"] == 2
        )
        assert payload["requiresExecutor"]["operation"] == "whatsapp.template.send"
    handover = next(p for p in output["proposals"] if p["kind"] == "HANDOVER")["payload"]
    assert handover["contactRef"] == "c2" and handover["class"] == "SENSITIVE" and handover["reason"] == "health_mention"
    assert handover["quoted"]["untrusted"] is True and handover["calledBy"] == "platform"
    assert codes(output, "nextStep") == ["batch.approve"] and codes(output, "options") == [
        "option.approve",
        "option.edit",
        "option.decline",
    ]
    assert "reactivation.list" in codes(output, "observed") and "limit.sent_to_owner" in codes(output, "unknown")
    items = wave7.of("credit.estimate")[0]["args"]["items"]
    assert {"componentId": "whatsapp.template_marketing", "units": 2} in items and {
        "componentId": "model.mid",
        "units": 1,
    } in items
    # At most one message per contact, the cadence and the cap are not the skill's: nothing in a draft holds a number of days or messages.
    twice = load(REACTIVATION)
    model_of(twice)["due"].append(copy.deepcopy(model_of(twice)["due"][0]))
    output = wave7.run(twice)
    assert len(drafts(output)) == 2 and "one_per_contact" in withheld_codes(output)
    for proposal in drafts(output):
        assert not [key for key, _ in walk(proposal["payload"]) if re.search(r"cap|cadence|days|frequency", key, re.I)]
    # A single lapsed customer is still a batch for the owner, never an exception-only item.
    single = load(REACTIVATION)
    single["payload"]["contactIds"] = ["c1"]
    only = drafts(wave7.run(single))
    assert (
        len(only) == 1 and only[0]["payload"]["approvalMode"] == "OWNER_APPROVES_BATCH" and only[0]["payload"]["batchSize"] == 1
    )
    # Source for the source file: the skill holds no cadence or cap number.
    source = Path(skill_lifecycle.__file__).read_text(encoding="utf-8")
    assert not re.search(r"(?:cadence|cap|days)\w*\s*=\s*\d", source.replace("HORIZON_DAYS", ""))


def test_health_and_offer_rules(wave7: Wave6F) -> None:
    for text in (
        "Your skin rash should be treated soon.",
        "We guarantee a lovely result.",
        "A full refund is ours to give.",
        "Please write to me at hello@example.com for details.",
        "Call 9812345678 to book your next visit.",
        "See our page at https://example.com today.",
        "Your before and after photos are ready.",
        "Our best customers say we are the best.",
    ):
        fixture = load(FIRST_BATCH)
        model_of(fixture)["due"][0]["text"] = text
        output = wave7.run(fixture)
        assert [p["payload"]["contactRef"] for p in drafts(output)] == ["c2"], text
        assert len(output["withheld"]) == 1
    # An offer, price or term only from `approved_offers`; an unapproved or expired one is refused.
    fixture = load(REACTIVATION)
    model_of(fixture)["due"][0]["offerRef"] = "offer_unknown"
    assert [p["payload"]["contactRef"] for p in drafts(wave7.run(fixture))] == ["c3"]
    fixture = load(REACTIVATION)
    model_of(fixture)["due"][0]["offerRef"] = None
    assert [p["payload"]["contactRef"] for p in drafts(wave7.run(fixture))] == ["c3"] and "offer_not_approved" in withheld_codes(
        wave7.run(fixture)
    )
    fixture = load(REACTIVATION)
    fixture["toolResults"]["context.read"]["data"]["approved_offers"][0]["validUntil"] = "2026-11-30"
    assert drafts(wave7.run(fixture)) == [] and withheld_codes(wave7.run(fixture)).count("offer_expired") == 2
    fixture = load(REACTIVATION)
    for entry in model_of(fixture)["due"]:
        entry["text"] = "Hello, it has been a while. Come back for a trial look at 40% off."
        entry["offerRef"] = "offer_welcome_back"
    assert drafts(wave7.run(fixture)) == []
    # A figure only when the owner gave it in an approved offer.
    fixture = load(REACTIVATION)
    fixture["toolResults"]["context.read"]["data"]["approved_offers"][0]["value"] = (
        "a free trial look, 40% off for returning customers"
    )
    for entry in model_of(fixture)["due"]:
        entry["text"] = "Hello, it has been a while. Come back for a free trial look, 40% off."
    assert len(drafts(wave7.run(fixture))) == 2
    # A model may raise a customer to the owner and never lower one the platform already raised.
    raised = load(FIRST_BATCH)
    model_of(raised)["handoverContacts"] = ["c1"]
    output = wave7.run(raised)
    assert [p["payload"]["contactRef"] for p in drafts(output)] == ["c2"]
    assert next(p for p in output["proposals"] if p["kind"] == "HANDOVER")["payload"]["class"] == "OUTSIDE_AUTHORITY"
    health = load(FIRST_BATCH)
    health["toolResults"]["contact.read:c1"]["data"]["thread"]["summary"] = "had a bad rash and a call 9812345678"
    output = wave7.run(health)
    handover = next(p for p in output["proposals"] if p["kind"] == "HANDOVER")["payload"]
    assert handover["class"] == "SENSITIVE" and "9812345678" not in json.dumps(output)
    health["toolResults"]["llm.complete"]["data"]["json"]["handoverContacts"] = []
    assert [p["payload"]["contactRef"] for p in drafts(wave7.run(health))] == ["c2"]
    for extra, klass in (
        ({"mayBeMinor": True}, "APPARENT_MINOR"),
        ({"takeoverClass": "disputed"}, "DISPUTED"),
        ({"ageBand": "under_18"}, "APPARENT_MINOR"),
    ):
        fixture = load(FIRST_BATCH)
        fixture["toolResults"]["contact.read:c1"]["data"].update(extra)
        assert next(p for p in wave7.run(fixture)["proposals"] if p["kind"] == "HANDOVER")["payload"]["class"] == klass


def test_readiness_gate_before_any_draft(wave7: Wave6F) -> None:
    # Skill 7 not ready, no messaging channel, no batch and no live consent each stop the batch with a plain reason.
    cases: list[tuple[dict[str, Any], str]] = [({"readySkills": []}, "skill_7_not_ready"), ({"contactIds": []}, "no_batch")]
    for changes, reason in cases:
        output = wave7.run(load(FIRST_BATCH), **changes)
        assert output["status"] == "NOT_READY" and output["limitations"] == [reason] and output["proposals"] == []
        assert len(codes(output, "ask")) <= 1
    fixture = load(FIRST_BATCH)
    fixture["toolResults"]["context.read"]["data"]["connections"] = []
    output = wave7.run(fixture)
    assert output["limitations"] == ["channel_missing"] and codes(output, "ask") == ["ask.messaging_channel"]
    fixture = load(FIRST_BATCH)
    for name in ("c1", "c2"):
        fixture["toolResults"][f"contact.read:{name}"]["data"]["consent"] = []
    output = wave7.run(fixture)
    assert output["status"] == "NOT_READY" and output["limitations"] == ["consent_missing"] and output["proposals"] == []
    assert codes(output, "ask") == ["ask.consent_capture_method"] and "llm.complete" not in wave7.tools()
    # Everyone stopped: nothing to approve and the list says why, with no question.
    fixture = load(FIRST_BATCH)
    for name in ("c1", "c2", "c3"):
        fixture["toolResults"][f"contact.read:{name}"]["data"]["stopped"] = True
    output = wave7.run(fixture)
    assert (
        output["status"] == "PARTIAL"
        and kinds(output) == ["FINDING"]
        and codes(output, "nextStep") == ["batch.nothing_to_approve"]
    )
    # A channel that is not a customer channel is refused before any call.
    assert denied(wave7, load(FIRST_BATCH), channel="instagram") == "DMA_16_CHANNEL_INVALID"
    assert denied(wave7, load(FIRST_BATCH), readySkills="all") == "DMA_16_READY_INVALID"
    assert denied(wave7, load(FIRST_BATCH), contactIds=["c1", "c2", "c3", "c4", "c5", "c6", "c7"]) == "DMA_16_CONTACTS_INVALID"
    assert denied(wave7, load(FIRST_BATCH), contactIds=["a b"]) == "DMA_16_CONTACTS_INVALID"
    assert denied(wave7, load(FIRST_BATCH), domain="") == "DMA_16_DOMAIN_INVALID"
    assert denied(wave7, load(FIRST_BATCH), reviewAsk={"text": ""}) == "DMA_16_REVIEW_ASK_INVALID"
    assert denied(wave7, load(FIRST_BATCH), token="Bearer abcdefghijklmnopqrstuvwxyz0123") == "DMA_CREDENTIAL_REFUSED"
    # Cost not cleared or a model that did not answer stops the batch with a plain limitation.
    fixture = load(FIRST_BATCH)
    fixture["toolResults"]["credit.estimate"] = {"status": "OK", "data": {"decision": "DENY"}}
    assert wave7.run(fixture)["limitations"] == ["cost_not_cleared"]
    fixture = load(FIRST_BATCH)
    fixture["toolResults"]["llm.complete"] = {"status": "ERROR", "errorCode": "model_unavailable", "data": {}}
    assert wave7.run(fixture)["limitations"] == ["model_unavailable"]


def test_send_names_missing_executor(wave7: Wave6F) -> None:
    for fixture in (load(FIRST_BATCH), load(REACTIVATION)):
        output = wave7.run(fixture)
        assert output["sideEffects"] == []
        for proposal in drafts(output):
            executor = proposal["payload"]["requiresExecutor"]
            assert (
                executor["operation"] == "whatsapp.template.send"
                and executor["state"] == "NO_PACK"
                and "sideEffects" not in proposal
            )
        assert "limit.nothing_sent_yet" in codes(output, "unknown") and "no_message_executor" in output["limitations"]
    # An email batch names the email operation, treats the send as marketing-class cost with no catalogue entry, and sends nothing.
    email = load(FIRST_BATCH)
    email["payload"]["channel"] = "email"
    email["toolResults"]["context.read"]["data"]["connections"][0]["channel"] = "email"
    for name in ("c1", "c2", "c3"):
        for entry in email["toolResults"][f"contact.read:{name}"]["data"]["consent"]:
            entry["channel"] = "email"
    output = wave7.run(email)
    assert {p["payload"]["requiresExecutor"]["operation"] for p in drafts(output)} == {"email.send"}
    assert {"componentId": "email.send", "units": 2} in wave7.of("credit.estimate")[0]["args"]["items"]
    email["toolResults"]["credit.estimate"] = {"status": "ERROR", "errorCode": "price_unknown", "data": {}}
    refused = wave7.run(email)
    assert drafts(refused) == [] and refused["limitations"] == ["cost_not_cleared"]
    # A review ask, a reminder or a sequence are never sent by a tool the skill declares.
    for tool in ("whatsapp.template.send", "email.send", "gbp.review.reply"):
        assert tool not in {
            name for operation in OPERATION_NAMES for name in wave7.declarations.tools_for(SKILL_ID, "1.0.0", operation)
        }


def test_review_ask_uses_p5_builder_only(wave7: Wave6F, monkeypatch: pytest.MonkeyPatch) -> None:
    ask = {
        "text": "Thank you for visiting. Whenever you have a minute, we would value your honest review: https://g.page/r/demo/review",
        "link": "https://g.page/r/demo/review",
    }

    def with_ask(**changes: Any) -> dict[str, Any]:
        fixture = load(FIRST_BATCH)
        for name in ("c1", "c2"):
            fixture["toolResults"][f"contact.read:{name}"]["data"]["consent"].append(
                {
                    "ref": f"consent_{name}_ask",
                    "channel": "whatsapp",
                    "purpose": "review_request",
                    "recordedAt": "2026-11-05",
                    "revoked": False,
                }
            )
        due = model_of(fixture)["due"]
        due[0]["kind"], due[1]["kind"] = "review_request", "review_request"
        fixture["payload"].update({"reviewAsk": ask, **changes})
        return fixture

    output = wave7.run(with_ask())
    asked = drafts(output)
    assert [p["payload"]["type"] for p in asked] == ["REVIEW_REQUEST_DRAFT", "REVIEW_REQUEST_DRAFT"]
    assert {p["payload"]["text"] for p in asked} == {ask["text"]} and {p["payload"]["link"] for p in asked} == {ask["link"]}
    assert all(p["payload"]["sameForEveryone"] and p["payload"]["messageClass"] == "MARKETING" for p in asked)
    assert all(p["payload"]["consent"]["purpose"] == "review_request" and p["payload"]["state"] == "READY" for p in asked)
    # Without the wording the owner approved through P5 the skill writes none of its own.
    bare = wave7.run(with_ask(reviewAsk=None))
    assert drafts(bare) == [] and "ask_needs_p5" in withheld_codes(bare)
    assert not any(request["args"]["input"]["text"].lower().count("review") for request in wave7.of("llm.complete"))
    # The wording is checked by the one builder: a reward, a filter or a rating asked is refused for everyone.
    for text in (
        "Leave us five stars and get a free gift.",
        "If you were happy, please review us.",
        "Rate us right now at the counter.",
    ):
        refused = wave7.run(with_ask(reviewAsk={"text": text}))
        assert drafts(refused) == []
    # The builder, not this module, builds the proposals.
    calls: list[str] = []
    real = skill_lifecycle.build_review_requests

    def spy(*args: Any, **kwargs: Any) -> Any:
        calls.append("built")
        return real(*args, **kwargs)

    monkeypatch.setattr(skill_lifecycle, "build_review_requests", spy)
    wave7.run(with_ask())
    assert calls == ["built"]
    source = Path(skill_lifecycle.__file__).read_text(encoding="utf-8")
    assert "from .skill_reputation import ask_state, build_review_requests" in source
    assert not re.search(r"_REWARD|_FILTER|_RATING|_PRESSURE|_STAFF|REVIEW_REQUEST_DRAFT", source.replace("PAYLOAD_TYPES", ""))
    # Eligibility is P5's rule: a customer without a review-request entry, or already asked within the rule, is left out.
    fixture = with_ask()
    fixture["toolResults"]["contact.read:c1"]["data"]["consent"].pop()
    output = wave7.run(fixture)
    assert [p["payload"]["contactRef"] for p in drafts(output)] == ["c2"]
    fixture = with_ask()
    fixture["toolResults"]["contact.read:c1"]["data"]["frequency"] = {"reviewAskWithinRule": True}
    output = wave7.run(fixture)
    assert [p["payload"]["contactRef"] for p in drafts(output)] == ["c2"]
    # A thread the owner holds is not written into; the customer is listed as in a hand-over, never dropped silently.
    fixture = with_ask()
    fixture["toolResults"]["contact.read:c1"]["data"]["thread"]["state"] = "MUTED_BY_OWNER"
    output = wave7.run(fixture)
    assert {p["payload"]["contactRef"]: p["payload"]["state"] for p in drafts(output)} == {"c2": "READY"}
    assert {"contactRef": "c1", "reason": "in_handover"} in next(p for p in output["proposals"] if p["kind"] == "FINDING")[
        "payload"
    ]["entries"]
    assert [request["args"]["contactId"] for request in wave7.of("policy.check")] == ["c2"]


def test_direct_form_never_calls_a_tool(wave7: Wave6F) -> None:
    """The 1.0.0 form of an operation runs on the payload alone: no tool results mean no channel, so the gate answers."""
    for operation in OPERATION_NAMES - {"REVIEW_LIFECYCLE_RESULTS"}:
        payload = {"language": "en-IN", "domain": "beauty artist", "operation": operation, "contactIds": [], "toolResults": {}}
        output = OPERATIONS[(SKILL_ID, operation)](payload)
        assert output["status"] == "NOT_READY" and output["proposals"] == [] and output["sideEffects"] == []
    thin = OPERATIONS[(SKILL_ID, "REVIEW_LIFECYCLE_RESULTS")](
        {"language": "en-IN", "domain": "beauty artist", "toolResults": {"ledger": THIN_LEDGER, "credit": CREDIT}}
    )
    assert thin["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"


THIN_LEDGER = ok({"status": "not_enough_data"})
