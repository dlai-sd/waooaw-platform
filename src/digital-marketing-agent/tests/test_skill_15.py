"""WC219 skill 15 (email marketing): the three operations, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §10 of Skill 15 (SK-15-R001 to SK-15-R015)
# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R126 to WC219-R140
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
import json
import re
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from skill_replay_s3 import S3, build_s3, codes, kinds, load, load_fragment, schema_path, strings, types, walk

from digital_marketing.owner_message import OwnerMessageInvalidError, find_owner_prose, item, validate_owner_message
from digital_marketing.skill_email_marketing import OPERATIONS, SKILL_ID
from digital_marketing.skill_wave4f_common import checked_message
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

NO_SOURCE = "skill-15-em-readiness-no-consent-source.json"
NEWSLETTER = "skill-15-em-first-newsletter-plan.json"
REACTIVATION = "skill-15-em-reactivation-needs-consent.json"
OPERATION_NAMES = {"CHECK_EMAIL_READINESS", "PROPOSE_EMAIL_PLAN", "REVIEW_EMAIL_RESULTS"}
PHASES = {
    "CHECK_EMAIL_READINESS": ["O", "I", "E"],
    "PROPOSE_EMAIL_PLAN": ["E", "S", "A"],
    "REVIEW_EMAIL_RESULTS": ["O", "I", "E", "M"],
}
ALLOWED = {"FINDING", "CONTENT", "PLAN_NODE", "PROFILE_LABEL", "PREDICTION", "LESSON"}
STANDING = {"nei.list_size", "nei.opens", "nei.clicks", "nei.dns_records", "nei.recipient_consent"}
THIN = {"status": "OK", "data": {"status": "not_enough_data"}}
LEDGER_READY = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {
                "id": "ledger_em_1",
                "provenance": "OBSERVED",
                "observedAt": "2026-12-01",
                "metric": "email_attributed_bookings",
                "value": 2,
            }
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_em_1", "provenance": "OBSERVED", "observedAt": "2026-12-05"}],
    },
}
PREDICTION = {
    "metric": "email_attributed_bookings",
    "low": 2,
    "high": 4,
    "unit": "bookings",
    "confidence": "low",
    "horizonDays": 30,
    "basisIds": ["ledger_em_1"],
}
ADDRESS = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


@pytest.fixture
def s3(monkeypatch: pytest.MonkeyPatch) -> S3:
    return build_s3(monkeypatch)


def fact(ident: str, key: str, value: Any, **extra: Any) -> dict[str, Any]:
    return {"id": ident, "key": key, "value": value, "provenance": "OWNER_SAID", "observedAt": "2026-12-04", **extra}


DOMAIN = fact("fact_dom", "sending_domain", "owner-studio.in")
CONSENT = fact("fact_consent", "consent_source", "sign_up")
RECORDS = fact("fact_records", "sender_records_confirmed", True)


def readiness(*facts: dict[str, Any]) -> dict[str, Any]:
    return {
        "skillId": SKILL_ID,
        "operation": "CHECK_EMAIL_READINESS",
        "payload": {"language": "en-IN", "domain": "beauty artist"},
        "toolResults": {"context.read": {"status": "OK", "data": {"facts": list(facts), "profile": [], "connections": []}}},
    }


def review(ledger: dict[str, Any] | None = None, *facts: dict[str, Any]) -> dict[str, Any]:
    return {
        "skillId": SKILL_ID,
        "operation": "REVIEW_EMAIL_RESULTS",
        "payload": {"language": "en-IN", "domain": "beauty artist"},
        "toolResults": {
            "ledger.read": ledger or THIN,
            "context.read": {"status": "OK", "data": {"goals": [], "facts": list(facts)}},
            "credit.estimate": {"status": "OK", "data": {"decision": "PROCEED"}},
            "llm.complete": {
                "status": "OK",
                "data": {
                    "modelUsed": "mid-1",
                    "json": {
                        "finding": {
                            "title": "Bookings from email",
                            "body": "Two came from email.",
                            "evidenceIds": ["ledger_em_1"],
                        },
                        "lessons": [],
                    },
                },
            },
        },
    }


def everything() -> list[dict[str, Any]]:
    return [readiness(DOMAIN, CONSENT), load(NEWSLETTER), review(), load(REACTIVATION), load(NO_SOURCE)]


def model_json(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def facts_of(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = fixture["toolResults"]["context.read"]["data"]["facts"]
    return result


def emails_of(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = model_json(fixture)["emails"]
    return result


def drafts(output: dict[str, Any]) -> list[dict[str, Any]]:
    return [proposal["payload"] for proposal in output["proposals"] if proposal["kind"] == "CONTENT"]


def denied(s3: S3, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        s3.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def test_operations_declared(s3: S3) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == OPERATION_NAMES
    declared = {entry["operation"]: entry for entry in load_fragment(SKILL_ID)["declarations"]}
    for operation in OPERATION_NAMES:
        assert declared[operation]["phases"] == PHASES[operation]
        tools = set(s3.declarations.tools_for(SKILL_ID, "1.0.0", operation))
        assert "context.read" in tools and not {"observe.read", "contact.read"} & tools
        assert not {tool for tool in tools if tool.startswith("media.")}
        builder = ToolRequestBuilder(s3.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("observe.read", "media.render", "contact.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "x")
    for fixture in everything():
        s3.run(fixture)
        assert not {"observe.read", "contact.read"} & set(s3.tools())


def test_unobservable_email_facts_say_nei(s3: S3) -> None:
    named = [{"source": "email.provider_stats", "target": {"account": "x"}, "question": "opens"}]
    for fixture in (readiness(DOMAIN, CONSENT), load(NEWSLETTER), review()):
        output = s3.run(fixture, observations=named)
        assert "observe.read" not in s3.tools()
        assert STANDING <= set(codes(output, "unknown")), fixture["operation"]
        assert "source_not_observable" in output["limitations"]
        assert not {"score", "openRate", "clickRate", "listSize", "recipientCount"} & {key for key, _ in walk(output)}
    output = s3.run(readiness())
    assert STANDING <= set(codes(output, "unknown")) and "limit.sender_not_verified" in codes(output, "unknown")


def test_evidence_shape_and_no_recipient_data(s3: S3) -> None:
    for fixture in everything():
        output = s3.run(fixture)
        assert output["sideEffects"] == [] and set(kinds(output)) <= ALLOWED
        assert not any(proposal.get("sideEffects") for proposal in output["proposals"])
        assert not ADDRESS.search(json.dumps(output)) and not ADDRESS.search(json.dumps(s3.requests))
    output = s3.run(load(NEWSLETTER))
    known = {"fact_dom", "fact_consent", "fact_freq", "offer_welcome_1"}
    for draft in drafts(output):
        assert draft["evidence"] and {entry["id"] for entry in draft["evidence"]} <= known
        assert all(entry["provenance"] and entry["observedAt"] for entry in draft["evidence"])
        assert "offer_welcome_1" in {entry["id"] for entry in draft["evidence"]}
    # Only the sending domain ever appears, never the local part of the address the owner gave.
    address = readiness(fact("fact_addr", "sending_address", "hello.studio@owner-studio.in"), CONSENT)
    output = s3.run(address)
    labels = [p["payload"] for p in output["proposals"] if p["kind"] == "PROFILE_LABEL"]
    assert labels[0]["value"] == "owner-studio.in" and "hello.studio" not in json.dumps(output)
    with pytest.raises(AdapterContractError):
        s3.guard(S3.envelope(SKILL_ID), {**output, "proposals": [{"kind": "FINDING", "sideEffects": ["send"]}]})
    recipient_data: list[dict[str, Any]] = [
        {"recipients": ["x"]},
        {"contactIds": ["c_1"]},
        {"note": "write to someone@example.com"},
        {"nested": {"emails": []}},
    ]
    for change in recipient_data:
        assert denied(s3, load(NEWSLETTER), **change) == "DMA_EM_RECIPIENT_DATA", change
    assert denied(s3, load(NEWSLETTER), themeRef="bad ref!") == "DMA_EM_THEME_INVALID"
    assert denied(s3, load(NEWSLETTER), domain="") == "DMA_EM_DOMAIN_INVALID"
    assert denied(s3, load(NEWSLETTER), apiKey="abcdefghi") == "DMA_CREDENTIAL_REFUSED"


def test_prompt_layers_pinned(s3: S3) -> None:
    fixture = load(NEWSLETTER)
    s3.run(fixture)
    model = next(request for request in s3.requests if request["tool"] == "llm.complete")
    assert model["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_email_marketing@1"}
    assert not ADDRESS.search(json.dumps(model["args"])) and "recipients" not in json.dumps(model["args"])
    assert denied(s3, fixture, promptLayers={"L4": "skill_email_marketing"}) == "prompt_version_unknown"
    assert denied(s3, fixture, promptLayers={"L1": "platform@1"}) == "prompt_layer_not_skill_owned"
    assert denied(s3, fixture, promptLayers={"L2": "platform@1"}) == "prompt_layer_not_skill_owned"
    fallback = load(NEWSLETTER)
    fallback["toolResults"]["llm.complete"]["data"]["fallbackFrom"] = "frontier-1"
    assert drafts(s3.run(fallback))[0]["modelUsed"] == {"modelUsed": "mid-1", "fallbackFrom": "frontier-1"}


def test_prediction_only_with_baseline(s3: S3) -> None:
    def plan(raw: dict[str, Any] | None, *, ledger: bool = True) -> dict[str, Any]:
        fixture = load(NEWSLETTER)
        if ledger:
            fixture["toolResults"]["ledger.read"] = LEDGER_READY
        model_json(fixture)["prediction"] = raw
        return s3.run(fixture)

    output = plan(PREDICTION)
    assert kinds(output) == ["PREDICTION", "CONTENT", "CONTENT", "PLAN_NODE"]
    payload = output["proposals"][0]["payload"]
    assert (payload["low"], payload["high"], payload["confidence"], payload["horizonDays"], payload["basis"]) == (
        2, 4, "low", 30, ["ledger_em_1"],
    )  # fmt: skip
    for refused in (
        {**PREDICTION, "high": 2},
        {**PREDICTION, "basisIds": []},
        {**PREDICTION, "high": None},
        {**PREDICTION, "basisIds": ["nobody"]},
    ):
        output = plan(refused)
        assert "PREDICTION" not in kinds(output) and {"code": "prediction_refused"} in output["withheld"]
    output = plan(PREDICTION, ledger=False)
    assert "PREDICTION" not in kinds(output)
    assert {"code": "nei.prediction", "params": {"reason": "no_baseline"}} in output["ownerMessage"]["unknown"]


def test_owner_message_closed_structure(s3: S3) -> None:
    for fixture in everything():
        output = s3.run(fixture)
        message = output["ownerMessage"]
        assert validate_owner_message(message) == message
        assert message["nextStep"] is not None and (message["ask"] is None or isinstance(message["ask"], dict))
        assert find_owner_prose(output) == []
        said = [entry["code"] for group in ("observed", "unknown", "options") for entry in message[group]] + [
            message["nextStep"]["code"]
        ]
        assert not [code for code in said if re.search(r"\bsent\b|_sent\b|was_sent|went_out", code)]
    plan = s3.run(load(NEWSLETTER))
    assert codes(plan, "nextStep") == ["email.approve_first_draft"] and codes(plan, "ask") == []
    assert codes(s3.run(readiness()), "ask") == ["ask.sending_domain"]
    assert codes(s3.run(readiness(DOMAIN)), "ask") == ["ask.consent_source"]
    assert codes(s3.run(readiness(DOMAIN, CONSENT)), "ask") == ["ask.sender_records"]
    assert codes(s3.run(review()), "ask") == ["ask.email_bookings_count"]
    with pytest.raises(OwnerMessageInvalidError):
        validate_owner_message({**plan["ownerMessage"], "ask": [item("ask.one_thing"), item("ask.another_thing")]})
    with pytest.raises(OwnerMessageInvalidError):
        checked_message({"sending_domain"}, ask=item("ask.sending_domain"), next_step=item("email.do_one_step"))
    with pytest.raises(AdapterContractError) as error:
        s3.guard(S3.envelope(SKILL_ID), {**plan, "limitations": ["this email was sent today"]})
    assert error.value.code == "ADAPTER_OWNER_PROSE_REFUSED"


def test_review_not_enough_data(s3: S3) -> None:
    output = s3.run(review())
    assert s3.steps[0][0]["tool"] == "ledger.read"
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"
    assert "LESSON" not in kinds(output) and "nei.not_enough_data" in codes(output, "unknown")
    assert {"improved", "movement", "improvement"}.isdisjoint({key for key, _ in walk(output)})
    output = s3.run(review(LEDGER_READY, fact("fact_cnt", "email_bookings_count", 2)))
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "RESULTS"
    assert "owner.count_told" in codes(output, "observed") and codes(output, "ask") == []


def test_reactivation_needs_consent_replay(s3: S3) -> None:
    output = s3.run(load(REACTIVATION))
    [draft] = drafts(output)
    assert draft["purpose"] == "REACTIVATION" and draft["themeRef"] == "theme_spring_1"
    assert draft["policyVerdict"] == "HOLD_FOR_OWNER" and draft["heldForOwner"] is True
    assert draft["consent"] == {"state": "not checked", "source": "contact book not built"}
    assert draft["counselStatus"] == "NOT_REVIEWED" and draft["counselDefault"] == "STRICT"
    assert output["status"] == "PARTIAL" and "limit.held_for_owner" in codes(output, "unknown")
    assert not ADDRESS.search(json.dumps(output)) and {"recipients", "recipient", "to", "contactRef"}.isdisjoint(
        {k for k, _ in walk(output)}
    )
    assert draft["executorNeeded"]["operation"] == "email.send" and "sideEffects" not in output["proposals"][0]
    # Without a campaign theme a reactivation draft is not emitted at all; an unavailable policy service holds every text back.
    no_theme = load(REACTIVATION)
    no_theme["payload"] = {key: value for key, value in no_theme["payload"].items() if key != "themeRef"}
    output = s3.run(no_theme)
    assert output["proposals"] == [] and {"code": "theme_missing"} in output["withheld"]
    system = load(REACTIVATION)
    system["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": "HOLD_SYSTEM", "systemHold": True}}
    output = s3.run(system)
    assert output["proposals"] == [] and {"code": "policy_unavailable"} in output["withheld"]
    off = load(REACTIVATION)
    off["toolResults"]["policy.check"] = {"status": "ERROR", "errorCode": "not_enabled", "data": {}}
    assert drafts(s3.run(off))[0]["heldForOwner"] is True


def test_policy_verdicts_decide_which_drafts_stay(s3: S3) -> None:
    for verdict, code in (("ALLOW_WITH_CHANGES", "policy_changes"), ("BLOCK", "policy_blocked")):
        fixture = load(NEWSLETTER)
        fixture["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": verdict}}
        output = s3.run(fixture)
        assert output["proposals"] == [] and {"code": code} in output["withheld"] and "drafts_withheld" in output["limitations"]
    mixed = load(NEWSLETTER)
    mixed["toolResults"]["policy.check"] = [
        {"status": "OK", "data": {"verdict": "ALLOW", "ruleSetVersion": "claims_domain@1"}},
        {"status": "OK", "data": {"verdict": "BLOCK"}},
    ]
    output = s3.run(mixed)
    assert len(drafts(output)) == 1 and output["status"] == "PARTIAL" and {"code": "policy_blocked"} in output["withheld"]
    assert drafts(output)[0]["policyVerdict"] == "ALLOW" and drafts(output)[0]["heldForOwner"] is False
    assert len(s3.of("policy.check")) == 2 and all(r["args"]["channel"] == "email" for r in s3.of("policy.check"))
    assert "consent.optin" in s3.of("policy.check")[0]["args"]["context"]["checks"]


def test_unsubscribe_line_required(s3: S3) -> None:
    for line in (None, "", "Thank you for reading.", "   "):
        fixture = load(NEWSLETTER)
        emails_of(fixture)[0]["unsubscribeLine"] = line
        output = s3.run(fixture)
        assert len(drafts(output)) == 1 and {"code": "unsubscribe_missing"} in output["withheld"], line
        assert all("unsubscribe" in draft["unsubscribeLine"].lower() for draft in drafts(output))
    fixture = load(NEWSLETTER)
    for email in emails_of(fixture):
        email.pop("unsubscribeLine")
    output = s3.run(fixture)
    assert output["proposals"] == [] and output["withheld"] == [{"code": "unsubscribe_missing"}] * 2


def test_no_send_time_and_owner_frequency(s3: S3) -> None:
    output = s3.run(load(NEWSLETTER))
    assert not {"sendAt", "sendTime", "sendOn", "scheduledFor", "scheduledAt", "time", "when"} & {
        key for key, _ in walk(output["proposals"])
    }
    assert not re.search(r"\d\s*(?:am|pm)\b|\b\d{1,2}:\d{2}\b", " ".join(strings(output["proposals"])), re.IGNORECASE)
    node = output["proposals"][-1]["payload"]
    assert node["frequencyPerMonth"] == 1 and node["steps"] == ["WELCOME", "NEWSLETTER"]
    for change in (
        {"sendAt": "2026-12-20T09:00:00+05:30"},
        {"time": "morning"},
        {"body": "Join us at 9am on Sunday."},
        {"subjectVariants": ["Open at 10:30 today"]},
    ):
        fixture = load(NEWSLETTER)
        emails_of(fixture)[0].update(change)
        output = s3.run(fixture)
        assert len(drafts(output)) == 1 and {"code": "send_time_refused"} in output["withheld"], change
    above = load(NEWSLETTER)
    model_json(above)["sequence"]["frequencyPerMonth"] = 4
    output = s3.run(above)
    assert output["proposals"] == [] and output["withheld"] == [{"code": "frequency_above_owner"}]
    assert not s3.of("policy.check")
    unstated = load(NEWSLETTER)
    unstated["toolResults"]["context.read"]["data"]["facts"] = [
        f for f in facts_of(unstated) if f["key"] != "email_frequency_per_month"
    ]
    output = s3.run(unstated)
    assert output["proposals"] == [] and output["withheld"] == [{"code": "frequency_not_owners"}]
    assert codes(output, "ask") == ["ask.email_frequency_per_month"]
    for claimed in ("weekly", True):
        odd = load(NEWSLETTER)
        model_json(odd)["sequence"]["frequencyPerMonth"] = claimed
        assert s3.run(odd)["withheld"] == [{"code": "frequency_not_owners"}]
    equal = load(NEWSLETTER)
    model_json(equal)["sequence"]["frequencyPerMonth"] = 1
    assert s3.run(equal)["proposals"][-1]["payload"]["frequencyPerMonth"] == 1
    no_sequence = load(NEWSLETTER)
    del model_json(no_sequence)["sequence"]
    assert kinds(s3.run(no_sequence)) == ["CONTENT", "CONTENT"]


def test_sender_authentication_not_claimed(s3: S3) -> None:
    ready = re.compile(r"ready[ _-]?to[ _-]?send", re.IGNORECASE)
    for fixture in (readiness(DOMAIN, CONSENT), load(NEWSLETTER), readiness()):
        output = s3.run(fixture)
        assert "limit.sender_not_verified" in codes(output, "unknown")
        assert not ready.search(json.dumps(output)) and "limit.sender_owner_said" not in codes(output, "unknown")
    assert {draft["senderAuthentication"] for draft in drafts(s3.run(load(NEWSLETTER)))} == {"NOT_VERIFIED"}
    # The owner's word that the records are added is kept as hers; the skill still never says it is ready.
    confirmed = load(NEWSLETTER)
    facts_of(confirmed).append(RECORDS)
    output = s3.run(confirmed)
    assert {draft["senderAuthentication"] for draft in drafts(output)} == {"OWNER_SAID"}
    assert "limit.sender_owner_said" in codes(output, "unknown") and not ready.search(json.dumps(output))
    done = s3.run(readiness(DOMAIN, CONSENT, RECORDS))
    assert (
        done["status"] == "COMPLETE"
        and codes(done, "nextStep") == ["email.plan_when_ready"]
        and done["ownerMessage"]["ask"] is None
    )
    assert "limit.sender_owner_said" in codes(done, "unknown") and not ready.search(json.dumps(done))


def test_not_ready_without_domain_or_consent(s3: S3) -> None:
    output = s3.run(load(NO_SOURCE))
    assert output["status"] == "NOT_READY" and output["proposals"] == [] and output["limitations"] == ["sending_domain_missing"]
    assert codes(output, "ask") == ["ask.sending_domain"] and "limit.no_send_yet" in codes(output, "unknown")
    assert s3.tools() == ["context.read", "ledger.read"]
    no_consent = load(NO_SOURCE)
    facts_of(no_consent).append(DOMAIN)
    output = s3.run(no_consent)
    assert output["limitations"] == ["consent_source_missing"] and codes(output, "ask") == ["ask.consent_source"]
    odd = load(NO_SOURCE)
    facts_of(odd).extend([DOMAIN, fact("fact_consent", "consent_source", "bought_list")])
    odd_output = s3.run(odd)
    assert odd_output["limitations"] == ["consent_source_missing"] and codes(odd_output, "ask") == ["ask.consent_source_again"]
    assert s3.run(readiness())["status"] == "PARTIAL" and kinds(s3.run(readiness())) == ["FINDING"]
    missing = s3.run(readiness())["proposals"][0]["payload"]
    assert (
        missing["missing"] == ["sending_domain", "consent_source", "sender_records"]
        and missing["ownerStep"] == "tell_sending_domain"
    )
    assert s3.run(readiness(DOMAIN))["proposals"][1]["payload"]["field"] == "sendingDomain"
    assert s3.run(readiness(DOMAIN, CONSENT))["proposals"][0]["payload"]["ownerStep"] == "add_records"


def test_first_newsletter_plan_replay(s3: S3) -> None:
    output = s3.run(load(NEWSLETTER))
    assert kinds(output) == ["CONTENT", "CONTENT", "PLAN_NODE"] and types(output) == [
        "EMAIL_DRAFT",
        "EMAIL_DRAFT",
        "EMAIL_SEQUENCE_NODE",
    ]
    assert output["status"] == "COMPLETE" and output["sideEffects"] == []
    for draft in drafts(output):
        assert (
            draft["unsubscribeLine"] and draft["consent"]["state"] == "not checked" and draft["counselStatus"] == "NOT_REVIEWED"
        )
        assert 1 <= len(draft["subjectVariants"]) <= 3 and draft["policyVerdict"] == "ALLOW" and draft["channel"] == "EMAIL"
    assert {"nei.prediction"} <= set(codes(output, "unknown")) and "PREDICTION" not in kinds(output)
    assert [request["tool"] for request in s3.requests] == [
        "context.read", "ledger.read", "credit.estimate", "llm.complete", "policy.check", "policy.check",
    ]  # fmt: skip
    assert (
        output["proposals"][-1]["payload"]["limitations"] == ["no_email_scheduler"]
        and "parentProposalKey" not in output["proposals"][-1]
    )
    themed = load(NEWSLETTER)
    themed["payload"]["themeRef"] = "theme_spring_1"
    assert s3.run(themed)["proposals"][-1]["parentProposalKey"] == "theme_spring_1"


def test_each_send_own_24h_approval_and_offer_cited(s3: S3) -> None:
    output = s3.run(load(NEWSLETTER))
    for draft in drafts(output):
        assert draft["approvalWindowHours"] == 24 and draft["itemScope"] == "THIS_ITEM" and draft["ownerActs"] == ["APPROVAL"]
        assert draft["offerRef"] == "offer_welcome_1"
    node = output["proposals"][-1]["payload"]
    assert node["approvalWindowHours"] == 72 and node["approvalClass"] == "PLAN_72H" and node["sendsInheritApproval"] is False
    for change in ({"offerId": None}, {"offerId": "offer_nobody"}):
        fixture = load(NEWSLETTER)
        emails_of(fixture)[0].update(change)
        assert {"code": "offer_not_cited"} in s3.run(fixture)["withheld"], change
    plain = load(NEWSLETTER)
    plain["toolResults"]["context.read"]["data"]["approved_offers"] = []
    for email in emails_of(plain):
        email["offerId"] = None
    assert [draft["offerRef"] for draft in drafts(s3.run(plain))] == [None, None]
    emails_of(plain)[0]["offerId"] = "offer_welcome_1"
    assert {"code": "offer_not_cited"} in s3.run(plain)["withheld"]


def test_drafts_are_screened_and_the_plan_can_fail(s3: S3) -> None:
    cases: list[tuple[dict[str, Any], str]] = [
        ({"purpose": "COLD_OUTREACH"}, "purpose_invalid"),
        ({"subjectVariants": []}, "email_invalid"),
        ({"body": "We are the best studio in town."}, "claim_banned"),
        ({"body": "Write to us at hello@owner-studio.in anytime."}, "recipient_data"),
        ({"body": "Call 9876543210 for a first consultation."}, "recipient_data"),
        ({"evidenceIds": ["fact_nobody"]}, "evidence_missing"),
        ({"body": ""}, "text_missing"),
    ]
    for change, code in cases:
        fixture = load(NEWSLETTER)
        emails_of(fixture)[0].update(change)
        output = s3.run(fixture)
        assert len(drafts(output)) == 1 and {"code": code} in output["withheld"], change
    fixture = load(NEWSLETTER)
    model_json(fixture)["emails"] = ["not an email", None]
    output = s3.run(fixture)
    assert (
        output["proposals"] == []
        and "drafts_withheld" in output["limitations"]
        and output["withheld"] == [{"code": "email_invalid"}] * 2
    )
    fixture = load(NEWSLETTER)
    model_json(fixture)["emails"] = "none"
    assert s3.run(fixture)["proposals"] == []
    costly = load(NEWSLETTER)
    costly["toolResults"]["credit.estimate"] = {"status": "OK", "data": {"decision": "NEEDS_OWNER_YES"}}
    assert s3.run(costly)["proposals"] == [] and "cost_not_cleared" in s3.run(costly)["limitations"]
    down = load(NEWSLETTER)
    down["toolResults"]["llm.complete"] = {"status": "FAILED", "errorCode": "model_down", "data": {}}
    assert s3.run(down)["proposals"] == [] and "model_unavailable" in s3.run(down)["limitations"]


def test_payloads_validate_against_schemas(s3: S3) -> None:
    predicted = load(NEWSLETTER)
    predicted["toolResults"]["ledger.read"] = LEDGER_READY
    model_json(predicted)["prediction"] = PREDICTION
    fixtures = [*everything(), predicted, readiness(), readiness(DOMAIN, CONSENT, RECORDS), review(LEDGER_READY)]
    experiment = review(LEDGER_READY)
    model_json(experiment)["experiment"] = {
        "title": "Try one subject",
        "body": "Test one subject line.",
        "evidenceIds": ["ledger_em_1"],
    }
    fixtures.append(experiment)
    seen: set[str] = set()
    for fixture in fixtures:
        for proposal in s3.run(copy.deepcopy(fixture))["proposals"]:
            seen.add(proposal["payload"]["type"])
            schema = json.loads(schema_path(proposal["payload"]["type"]).read_text(encoding="utf-8"))
            Draft202012Validator(schema).validate(proposal["payload"])
    assert {
        "EMAIL_FINDING", "EMAIL_FACT_LABEL", "EMAIL_DRAFT", "EMAIL_SEQUENCE_NODE", "PREDICTION_RANGE",
    } <= seen  # fmt: skip
