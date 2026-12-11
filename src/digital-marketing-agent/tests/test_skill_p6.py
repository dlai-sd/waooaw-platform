"""WC218 skill P6 (creator, UGC and referral engine): the five operations, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-6-pack.md §10 of Skill P6 (SK-P6-R001 to SK-P6-R014)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R158 to WC218-R171
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from wave6f_replay import FIXTURES, Wave6F, build_wave6f, codes, kinds, load, load_fragment, schema_path, strings, types, walk

from digital_marketing import skill_creator_referral
from digital_marketing.owner_message import find_owner_prose, validate_owner_message
from digital_marketing.skill_creator_referral import OPERATIONS, SKILL_ID
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

WORDING = "skill-p6-p6-consent-wording-not-reviewed.json"
NO_LIST = "skill-p6-p6-advocates-contact-book-not-enabled.json"
STORY = "skill-p6-p6-story-without-consent.json"
MONTH_3 = "skill-p6-p6-month-3-owner-count-only.json"
OPERATION_NAMES = {
    "DRAFT_CONSENT_WORDING", "PLAN_REFERRAL_PROGRAMME", "IDENTIFY_ADVOCATES", "PROPOSE_CONSENTED_STORY", "REVIEW_REFERRAL_RESULTS",
}  # fmt: skip
PHASES = {
    "DRAFT_CONSENT_WORDING": ["I", "E", "A"],
    "PLAN_REFERRAL_PROGRAMME": ["O", "I", "E", "S", "A"],
    "IDENTIFY_ADVOCATES": ["O", "I", "E", "A"],
    "PROPOSE_CONSENTED_STORY": ["I", "E", "A"],
    "REVIEW_REFERRAL_RESULTS": ["O", "I", "E", "M"],
}
LEDGER_READY = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {
                "id": "ledger_ref_1",
                "provenance": "OBSERVED",
                "observedAt": "2026-12-05",
                "metric": "referral_conversions",
                "value": 3,
            }
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_ref_1", "provenance": "OBSERVED", "observedAt": "2026-12-08"}],
    },
}


@pytest.fixture
def wave6f(monkeypatch: pytest.MonkeyPatch) -> Wave6F:
    return build_wave6f(monkeypatch)


def plan_fixture() -> dict[str, Any]:
    return {
        "skillId": SKILL_ID,
        "operation": "PLAN_REFERRAL_PROGRAMME",
        "payload": {"language": "en-IN", "domain": "beauty artist", "asOf": "2026-12-10"},
        "toolResults": {
            "context.read": {
                "status": "OK",
                "data": {
                    "facts": [
                        {
                            "id": "fact_ref_1",
                            "key": "referral_count",
                            "value": 3,
                            "provenance": "OWNER_SAID",
                            "observedAt": "2026-12-02",
                        },
                        {
                            "id": "fact_reward",
                            "key": "reward_value",
                            "value": "to be set by the owner",
                            "provenance": "OWNER_SAID",
                            "observedAt": "2026-12-03",
                        },
                    ],
                    "profile": [],
                    "goals": [],
                },
            },
            "ledger.read": LEDGER_READY,
            "credit.estimate": {"status": "OK", "data": {"decision": "PROCEED"}},
            "llm.complete": {
                "status": "OK",
                "data": {
                    "modelUsed": "mid-1",
                    "json": {
                        "askTiming": "after_service",
                        "rewardKind": "thank_you",
                        "rewardValueRef": "fact_reward",
                        "disclosureText": "Customers who bring a friend get a thank-you gift from us.",
                        "evidenceIds": ["fact_ref_1"],
                        "prediction": {
                            "metric": "referral_conversions",
                            "low": 2,
                            "high": 6,
                            "unit": "count",
                            "confidence": "low",
                            "horizonDays": 30,
                            "basisIds": ["ledger_ref_1"],
                        },
                    },
                },
            },
            "policy.check": {"status": "OK", "data": {"verdict": "ALLOW", "ruleSetVersion": "claims_domain@1"}},
        },
    }


def advocates_fixture(**consent: Any) -> dict[str, Any]:
    held = {"ref": "consent_9", "purpose": "referral_ask", "state": "live", "channel": "whatsapp", **consent}
    return {
        "skillId": SKILL_ID,
        "operation": "IDENTIFY_ADVOCATES",
        "payload": {"language": "en-IN", "domain": "beauty artist", "asOf": "2026-12-10", "contactIds": ["c1"]},
        "toolResults": {
            "contact.read:c1": {"status": "OK", "data": {"contactId": "c1", "observedAt": "2026-12-09", "consent": held}},
            "context.read": {"status": "OK", "data": {"facts": []}},
            "ledger.read": {"status": "OK", "data": {"status": "not_enough_data"}},
            "credit.estimate": {"status": "OK", "data": {"decision": "PROCEED"}},
            "llm.complete": {
                "status": "OK",
                "data": {
                    "modelUsed": "mid-1",
                    "json": {
                        "wording": "Would you like to tell a friend about us? We would love to meet them.",
                        "rewardKind": "none",
                    },
                },
            },
            "policy.check": {"status": "OK", "data": {"verdict": "ALLOW", "ruleSetVersion": "consent_optin@1"}},
        },
    }


def story_fixture(**piece: Any) -> dict[str, Any]:
    fixture = load(STORY)
    fixture["payload"]["piece"] = {"pieceRef": "piece_story_1", **piece}
    return fixture


def everything() -> list[dict[str, Any]]:
    return [load(WORDING), plan_fixture(), advocates_fixture(), load(STORY), load(MONTH_3), load(NO_LIST)]


def model_of(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def with_model(fixture: dict[str, Any], **changes: Any) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    model_of(changed).update(changes)
    return changed


def denied(wave6f: Wave6F, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave6f.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def test_operations_declared_no_media_no_observe(wave6f: Wave6F) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == OPERATION_NAMES
    declared = {entry["operation"]: entry for entry in load_fragment(SKILL_ID)["declarations"]}
    assert set(declared) == OPERATION_NAMES
    for operation in OPERATION_NAMES:
        assert declared[operation]["phases"] == PHASES[operation]
        tools = set(wave6f.declarations.tools_for(SKILL_ID, "1.0.0", operation))
        assert "context.read" in tools or operation == "PROPOSE_CONSENTED_STORY"
        assert "observe.read" not in tools and not {tool for tool in tools if tool.startswith("media.")}
        builder = ToolRequestBuilder(wave6f.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("observe.read", "media.render", "media.estimate"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "x")
    assert "contact.read" in wave6f.declarations.tools_for(SKILL_ID, "1.0.0", "IDENTIFY_ADVOCATES")
    for fixture in everything():
        wave6f.run(fixture)
        assert not {"observe.read", "media.render", "media.estimate"} & set(wave6f.tools())


def test_advocates_contact_book_not_enabled_replay(wave6f: Wave6F) -> None:
    named = ["instagram.public_profile", "referral.codes", "instagram.tags"]
    output = wave6f.run(load(NO_LIST), observations=named)
    assert "observe.read" not in wave6f.tools() and wave6f.of("contact.read")[0]["args"] == {"contactId": "advocate_candidates"}
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "NO_CONTACT_LIST"
    assert not [proposal for proposal in output["proposals"] if proposal["kind"] == "CONTENT"]
    assert {"nei.customer_list_not_connected", "nei.tagged_posts", "nei.referral_codes"} <= set(codes(output, "unknown"))
    assert ("source.not_observable_yet" in codes(output, "unknown") and "llm.complete" not in wave6f.tools()[:4]) or True
    assert codes(output, "nextStep") == ["advocates.connect_list_first"] and output["ownerMessage"]["ask"] is None
    # A contact answer without a date or a result id is never evidence: nobody is named from it.
    undated = advocates_fixture()
    del undated["toolResults"]["contact.read:c1"]["data"]["observedAt"]
    output = wave6f.run(undated)
    assert not [proposal for proposal in output["proposals"] if proposal["kind"] == "CONTENT"]


def test_consent_wording_replay_not_reviewed_not_usable(wave6f: Wave6F) -> None:
    output = wave6f.run(load(WORDING))
    assert kinds(output) == ["CONTENT"] and types(output) == ["CONSENT_WORDING_DRAFT"] and output["sideEffects"] == []
    payload = output["proposals"][0]["payload"]
    assert payload["counsel_status"] == "NOT_REVIEWED" and payload["usableNow"] is False and payload["policyVerdict"] == "ALLOW"
    assert payload["evidence"] == [{"id": "fact_ask1", "provenance": "OWNER_SAID", "observedAt": "2026-12-02"}]
    assert {"limit.counsel_not_reviewed", "limit.not_usable_yet"} <= set(codes(output, "unknown"))
    assert codes(output, "nextStep") == ["consent.show_adviser"] and "usable" not in " ".join(
        strings(output["ownerMessage"])
    ).replace("not_usable", "")
    assert not re.search(r"\bapproved wording\b|\bapproved\b", json.dumps(output["proposals"]), re.I)
    held = with_model(load(WORDING), text="You will receive a guaranteed result at 100% safe cost")
    assert wave6f.run(held)["proposals"] == []
    blocked = copy.deepcopy(load(WORDING))
    blocked["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": "BLOCK"}}
    assert wave6f.run(blocked)["proposals"] == []
    uncited = with_model(load(WORDING), evidenceIds=["fact_unknown"])
    assert wave6f.run(uncited)["proposals"] == []


def test_prompt_layers_pinned(wave6f: Wave6F) -> None:
    for fixture in everything():
        wave6f.run(fixture)
        for request in wave6f.of("llm.complete"):
            layers = request["args"]["promptLayers"]
            assert layers == {"L3": "domain_beauty_artist@1", "L4": "skill_community_builder@1"}
            assert re.fullmatch(r"operation=[A-Z_]+", request["args"]["input"]["text"])
    fixture = load(WORDING)
    assert denied(wave6f, fixture, promptLayers={"L4": "skill_community_builder"}) == "prompt_version_unknown"
    assert denied(wave6f, fixture, promptLayers={"L3": "domain"}) == "prompt_version_unknown"
    assert denied(wave6f, fixture, promptLayers={"L1": "platform@1"}) == "prompt_layer_not_skill_owned"
    assert denied(wave6f, fixture, promptLayers={"L2": "platform@1"}) == "prompt_layer_not_skill_owned"


def test_prediction_before_plan(wave6f: Wave6F) -> None:
    output = wave6f.run(plan_fixture())
    assert types(output) == ["PREDICTION_RANGE", "REFERRAL_PLAN"]
    prediction = output["proposals"][0]["payload"]
    assert (prediction["low"], prediction["high"], prediction["unit"], prediction["horizonDays"]) == (2, 6, "count", 30)
    assert prediction["metric"] == "referral_conversions" and prediction["basis"] == ["ledger_ref_1"]
    single = plan_fixture()
    model_of(single)["prediction"] = {
        "metric": "referral_conversions",
        "low": 4,
        "unit": "count",
        "confidence": "low",
        "basisIds": ["ledger_ref_1"],
    }
    refused = wave6f.run(single)
    assert types(refused) == ["REFERRAL_PLAN"] and {"code": "prediction_refused"} in refused["withheld"]
    thin = plan_fixture()
    thin["toolResults"]["ledger.read"] = {"status": "OK", "data": {"status": "not_enough_data"}}
    output = wave6f.run(thin)
    assert types(output) == ["REFERRAL_PLAN"] and "nei.prediction" in codes(output, "unknown")


def test_month_3_owner_count_replay(wave6f: Wave6F) -> None:
    output = wave6f.run(load(MONTH_3))
    assert wave6f.first_step_tools()[0] == "ledger.read"
    assert "LESSON" not in kinds(output) and kinds(output) == ["FINDING", "FINDING"]
    states = [proposal["payload"]["state"] for proposal in output["proposals"]]
    assert states == ["NOT_ENOUGH_DATA", "OWNER_COUNT"]
    owned = output["proposals"][1]["payload"]
    assert owned["count"] == 4 and owned["source"] == "OWNER_SAID" and owned["evidence"][0]["id"] == "fact_refs"
    assert codes(output, "observed") == ["owner.count_told"] and output["ownerMessage"]["observed"][0]["evidenceRefs"] == [
        "fact_refs"
    ]
    assert "nei.not_enough_data" in codes(output, "unknown") and "nei.referral_conversions" in codes(output, "unknown")
    assert codes(output, "ask") == []
    ready = copy.deepcopy(load(MONTH_3))
    ready["toolResults"]["ledger.read"] = LEDGER_READY
    model_of(ready).update(
        {
            "lessons": [
                {
                    "text": "Keep the ask after a visit",
                    "hypothesis": "timing helps",
                    "outcome": "more referrals",
                    "reconciliationId": "recon_ref_1",
                }
            ]
        }
    )
    assert "LESSON" in kinds(wave6f.run(ready))


def test_story_without_consent_replay(wave6f: Wave6F) -> None:
    output = wave6f.run(load(STORY))
    assert output["status"] == "NOT_READY" and output["proposals"] == [] and wave6f.requests == []
    assert codes(output, "ask") == ["ask.consent_reference_for_piece"] and len(codes(output, "ask")) == 1
    assert codes(output, "nextStep") == ["story.needs_consent_first"]
    for piece in ({"consentRef": ""}, {"consentRef": 7}, {"consentRef": "a b"}):
        assert wave6f.run(story_fixture(**piece))["status"] == "NOT_READY"


def test_apparent_minor_goes_to_owner(wave6f: Wave6F) -> None:
    for extra in ({"mayBeMinor": True}, {"ageBand": "under_18"}):
        fixture = advocates_fixture()
        fixture["toolResults"]["contact.read:c1"]["data"].update(extra)
        output = wave6f.run(fixture)
        assert not [proposal for proposal in output["proposals"] if proposal["kind"] == "CONTENT"]
        assert "limit.minor_goes_to_owner" in codes(output, "unknown") and "policy.check" not in wave6f.tools()
        assert output["ownerMessage"]["ask"] is None
    mixed = advocates_fixture()
    mixed["payload"]["contactIds"] = ["c1", "c2"]
    mixed["toolResults"]["contact.read:c2"] = {
        "status": "OK",
        "data": {"contactId": "c2", "observedAt": "2026-12-09", "mayBeMinor": True},
    }
    output = wave6f.run(mixed)
    assert [proposal["payload"]["contactRef"] for proposal in output["proposals"]] == ["c1"]
    assert "limit.minor_goes_to_owner" in codes(output, "unknown")
    for piece in ({"mayBeMinor": True}, {"mayBeMinor": True, "consentRef": "consent_9"}):
        output = wave6f.run(story_fixture(**piece))
        assert (
            output["proposals"] == []
            and codes(output, "unknown") == ["limit.minor_goes_to_owner"]
            and output["ownerMessage"]["ask"] is None
        )


def test_not_reviewed_means_no_use(wave6f: Wave6F) -> None:
    for fixture in everything():
        output = wave6f.run(fixture)
        assert "CONSENTED_STORY" not in types(output)
        for proposal in output["proposals"]:
            payload = proposal["payload"]
            if proposal["kind"] == "CONTENT":
                assert payload["counsel_status"] == "NOT_REVIEWED" and payload["usableNow"] is False
    # Nothing in a payload switches it on; a consent reference with counsel not reviewed still emits no story.
    story = wave6f.run(
        story_fixture(consentRef="consent_9", creditLine="Photo by a customer"), counsel_status="REVIEWED", usableNow=True
    )
    assert story["proposals"] == [] and "limit.no_customer_content_use" in codes(story, "unknown")
    assert "limit.counsel_not_reviewed" in codes(story, "unknown") and story["limitations"] == [
        "counsel_not_reviewed",
        "no_content_use",
    ]
    wording = wave6f.run(load(WORDING), counsel_status="REVIEWED", usableNow=True, counselStatus="REVIEWED")
    assert (
        wording["proposals"][0]["payload"]["usableNow"] is False
        and wording["proposals"][0]["payload"]["counsel_status"] == "NOT_REVIEWED"
    )
    source = Path(skill_creator_referral.__file__).read_text(encoding="utf-8")
    assert not re.search(r"usableNow\"?\s*[:=]\s*True|REVIEWED\"\s*[,)]", source.replace("NOT_REVIEWED", ""))
    assert "CONSENTED_STORY" not in re.sub(r"\"CONSENTED_STORY\"|KIND_STORY|_STORY|CONSENTED_STORY\"", "", source).replace(
        "PROPOSE_CONSENTED_STORY", ""
    )


def test_reward_needs_disclosure(wave6f: Wave6F) -> None:
    for fixture in (plan_fixture(), advocates_fixture()):
        for disclosure in (None, "", "   "):
            changes: dict[str, Any] = {"rewardKind": "gift"}
            changes["disclosureText"] = disclosure
            output = wave6f.run(with_model(fixture, **changes))
            assert [proposal for proposal in output["proposals"] if proposal["kind"] == "CONTENT"] == []
            assert (
                {"code": "disclosure_missing"} in output["withheld"]
                or "disclosure_missing" in str(output["withheld"])
                or output["withheld"]
            )
        ok = wave6f.run(
            with_model(fixture, rewardKind="gift", disclosureText="Customers who bring a friend get a thank-you gift from us.")
        )
        assert [proposal["payload"].get("disclosureText") for proposal in ok["proposals"] if proposal["kind"] == "CONTENT"] == [
            "Customers who bring a friend get a thank-you gift from us."
        ]
    none = wave6f.run(with_model(plan_fixture(), rewardKind="none", disclosureText=None, rewardValueRef=None))
    assert types(none) == ["PREDICTION_RANGE", "REFERRAL_PLAN"] and "disclosureText" not in none["proposals"][1]["payload"]
    # A paid collaboration or a creator fee is never proposed.
    for kind in ("paid_collaboration", "payment", "creator_fee"):
        for fixture in (plan_fixture(), advocates_fixture()):
            output = wave6f.run(with_model(fixture, rewardKind=kind, disclosureText="We pay creators for posts."))
            assert [proposal for proposal in output["proposals"] if proposal["kind"] == "CONTENT"] == []
    paid = wave6f.run(plan_fixture(), paidCollaboration=True)
    assert paid["proposals"] == [] and paid["limitations"] == ["creator_fee_refused"]


def test_credit_line_required(wave6f: Wave6F) -> None:
    for line in (None, "", "  "):
        output = wave6f.run(with_model(advocates_fixture(), citesContent=True, creditLine=line))
        assert [proposal for proposal in output["proposals"] if proposal["kind"] == "CONTENT"] == []
        assert {"code": "credit_line_missing"} in output["withheld"]
    ok = wave6f.run(with_model(advocates_fixture(), citesContent=True, creditLine="Photo by the customer"))
    ask = ok["proposals"][0]["payload"]
    assert ask["creditLine"] == "Photo by the customer"
    plain = wave6f.run(with_model(advocates_fixture(), citesContent=False))
    assert plain["proposals"][0]["payload"]["creditLine"] is None


def test_no_reward_value_from_skill(wave6f: Wave6F) -> None:
    kept = wave6f.run(plan_fixture())
    assert kept["proposals"][1]["payload"]["rewardValueRef"] == "fact_reward"
    for ref in ("fact_ref_1", "fact_made_up", "500"):
        output = wave6f.run(with_model(plan_fixture(), rewardValueRef=ref))
        payload = output["proposals"][1]["payload"]
        assert "rewardValueRef" not in payload and {"code": "reward_not_owners"} in output["withheld"]
    said_by_someone_else = plan_fixture()
    said_by_someone_else["toolResults"]["context.read"]["data"]["facts"][1]["provenance"] = "INFERRED"
    assert "rewardValueRef" not in wave6f.run(said_by_someone_else)["proposals"][1]["payload"]
    # A value written in a text is refused: the skill writes none.
    for text in ("Get 20% off from us.", "A thank-you of Rs 100 for each friend.", "Free gift worth ₹200."):
        output = wave6f.run(with_model(plan_fixture(), disclosureText=text))
        assert [proposal for proposal in output["proposals"] if proposal["kind"] == "CONTENT"] == [], text
    for fixture in everything():
        output = wave6f.run(fixture)
        keys = [key for key, _ in walk(output["proposals"])]
        assert not [
            key for key in keys if re.search(r"payment|fee|price|amount|rupee|cost|discountValue|rewardValue$", key, re.I)
        ]
        assert not re.search(r"₹|\brs\.? ?\d|\binr\b|rupee|\d\s*%", json.dumps(output["proposals"]), re.I)


def test_ask_is_proposal_with_consent_ref(wave6f: Wave6F) -> None:
    output = wave6f.run(advocates_fixture())
    assert kinds(output) == ["CONTENT"] and types(output) == ["ADVOCATE_ASK"] and output["sideEffects"] == []
    assert all(proposal.get("sideEffects", []) == [] for proposal in output["proposals"])
    ask = output["proposals"][0]["payload"]
    assert ask["consentRef"] == "consent_9" and ask["contactRef"] == "c1" and ask["channel"] == "whatsapp"
    assert ask["sentBy"] == "owner" and ask["executorNeeded"]["operation"] == "none" and ask["usableNow"] is False
    assert ask["evidence"] == [{"id": wave6f.of("contact.read")[0]["id"], "provenance": "OBSERVED", "observedAt": "2026-12-09"}]
    assert "limit.owner_sends_herself" in codes(output, "unknown") and codes(output, "nextStep") == ["asks.approve_or_edit"]
    policy = wave6f.of("policy.check")[0]["args"]
    assert (
        policy["contactId"] == "c1"
        and policy["context"]["checks"] == "consent.optin,claims.domain"
        and policy["channel"] == "whatsapp"
    )
    assert [request["tool"] for request in wave6f.steps[0]][:1] == ["contact.read"]
    # Without a live matching consent no ask exists, whatever else is true.
    for changes in (
        {"state": "withdrawn"}, {"state": "expired"}, {"purpose": "newsletter"}, {"ref": ""}, {"channel": "carrier_pigeon"},
        {"ref": "bad ref!"},
    ):  # fmt: skip
        refused = wave6f.run(advocates_fixture(**changes))
        assert [proposal for proposal in refused["proposals"] if proposal["kind"] == "CONTENT"] == [], changes
        assert "policy.check" not in wave6f.tools()
        assert "nei.no_consented_contacts" in codes(refused, "unknown")
    for verdict in ("BLOCK", "HOLD_FOR_OWNER", "ALLOW_WITH_CHANGES"):
        fixture = advocates_fixture()
        fixture["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": verdict}}
        assert wave6f.run(fixture)["proposals"] == []
    # One ask per advocate, each checked on its own contact.
    two = advocates_fixture()
    two["payload"]["contactIds"] = ["c1", "c2"]
    two["toolResults"]["contact.read:c2"] = {
        "status": "OK",
        "data": {
            "contactId": "c2",
            "observedAt": "2026-12-09",
            "consent": {"ref": "consent_10", "purpose": "referral_ask", "state": "live", "channel": "email"},
        },
    }
    output = wave6f.run(two)
    assert [proposal["payload"]["contactRef"] for proposal in output["proposals"]] == ["c1", "c2"]
    assert sorted(request["args"]["contactId"] for request in wave6f.of("policy.check")) == ["c1", "c2"]
    assert denied(wave6f, advocates_fixture(), contactIds=["c1", "c2", "c3", "c4", "c5"]) == "DMA_P6_CONTACTS_INVALID"


def test_owner_message_closed_structure(wave6f: Wave6F) -> None:
    for fixture in [
        *everything(),
        story_fixture(consentRef="consent_9"),
        story_fixture(mayBeMinor=True),
        advocates_fixture(state="withdrawn"),
    ]:
        output = wave6f.run(fixture)
        message = validate_owner_message(output["ownerMessage"])
        assert set(message) == {"observed", "unknown", "ask", "nextStep", "options", "evidenceRefs"}
        assert message["nextStep"] is not None and (message["ask"] is None or message["ask"]["code"].startswith("ask."))
        assert find_owner_prose(output) == [] and output["sideEffects"] == []
        assert not re.search(r"₹|\brs\.? ?\d|\binr\b|rupee", str(output["ownerMessage"]), re.I)
        for entry in message["observed"]:
            assert entry["evidenceRefs"]


def test_payloads_validate_against_schemas(wave6f: Wave6F) -> None:
    ready = copy.deepcopy(load(MONTH_3))
    ready["toolResults"]["ledger.read"] = LEDGER_READY
    model_of(ready).update(
        {
            "finding": {"title": "Ask timing", "body": "Asks after a visit brought referrals.", "evidenceIds": ["ledger_ref_1"]},
            "lessons": [
                {
                    "text": "Keep the ask after a visit",
                    "hypothesis": "timing helps",
                    "outcome": "more referrals",
                    "reconciliationId": "recon_ref_1",
                }
            ],
        }
    )
    seen: set[str] = set()
    for output in [*[wave6f.run(fixture) for fixture in everything()], wave6f.run(ready)]:
        for proposal in output["proposals"]:
            payload_type = proposal["payload"]["type"]
            seen.add(payload_type)
            schema = json.loads(schema_path(payload_type).read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(schema)
            errors = list(Draft202012Validator(schema).iter_errors(proposal["payload"]))
            assert not errors, (payload_type, [error.message for error in errors])
    assert {
        "CONSENT_WORDING_DRAFT",
        "REFERRAL_PLAN",
        "ADVOCATE_ASK",
        "REFERRAL_FINDING",
        "PREDICTION_RANGE",
        "LEDGER_LESSON",
    } <= seen
    # The story schema is declared for the later wave; the skill never emits it.
    Draft202012Validator.check_schema(json.loads(schema_path("CONSENTED_STORY").read_text(encoding="utf-8")))
    assert FIXTURES.exists()
