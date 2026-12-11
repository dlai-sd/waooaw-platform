"""WC217 skill 6 (Google Business Profile): the five operations, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §10 of Skill 6 (SK-6-R001 to SK-6-R014)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R160 to WC217-R173
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
import json
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from wave4f_replay import Wave4F, build_wave4f, codes, kinds, load, schema_path, walk

from digital_marketing.owner_message import OwnerMessageInvalidError, find_owner_prose, item, validate_owner_message
from digital_marketing.skill_google_profile import NEVER_BUILT, OPERATIONS, SKILL_ID, SOURCE
from digital_marketing.skill_wave4f_common import checked_message
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

DAY1 = "skill-6-gbp-day-1-profile-gaps.json"
NO_PLACE = "skill-6-gbp-day-1-no-place.json"
REPLIES = "skill-6-gbp-reviews-latest-five.json"
MONTH = "skill-6-gbp-month-1-calls-not-observable.json"
ALLOWED = {"FINDING", "CONTENT", "PROFILE_LABEL", "PREDICTION", "LESSON"}
OPERATION_NAMES = {
    "READ_PROFILE_GAPS",
    "DRAFT_PROFILE_UPDATES",
    "DRAFT_REVIEW_REPLIES",
    "DRAFT_REVIEW_REQUEST",
    "REVIEW_PROFILE_RESULTS",
}
LINK = "https://g.page/r/rupali-demo/review"
PROCEED = {"status": "OK", "data": {"decision": "PROCEED"}}
PASS = {"status": "OK", "data": {"verdict": "PASS"}}
PROFILE = {
    "id": "profile_business",
    "key": "business",
    "state": "CONFIRMED",
    "provenance": "OWNER_SAID",
    "observedAt": "2026-12-08",
}
REVIEW_REQUEST = {
    "text": "Thank you for choosing us. Our review page is linked below for anyone who wants to share their experience.",
    "privateFeedbackText": "You can also message us directly with private feedback.",
    "evidenceIds": ["brand_tone"],
}
THIN = {"status": "OK", "data": {"status": "not_enough_data"}}
PREDICTION = {
    "metric": "review_count",
    "low": 16,
    "high": 20,
    "unit": "reviews",
    "confidence": "low",
    "horizonDays": 30,
    "basisIds": ["places:ChIJ_rupali_demo#review_count"],
}


@pytest.fixture
def wave4f(monkeypatch: pytest.MonkeyPatch) -> Wave4F:
    return build_wave4f(monkeypatch)


def fact(ident: str, key: str, value: Any, **more: Any) -> dict[str, Any]:
    return {"id": ident, "key": key, "value": value, "provenance": "OWNER_SAID", "observedAt": "2026-12-08", **more}


def updates_fixture() -> dict[str, Any]:
    return {
        "skillId": SKILL_ID,
        "operation": "DRAFT_PROFILE_UPDATES",
        "payload": {"language": "en-IN", "domain": "beauty artist"},
        "toolResults": {
            "context.read": {
                "status": "OK",
                "data": {
                    "profile": [PROFILE],
                    "facts": [fact("fact_hours", "hours", "Monday to Saturday"), fact("fact_bridal", "service", "Bridal makeup")],
                    "brand": [fact("brand_ban_cheap", "banned_word", "cheap")],
                    "approved_offers": [],
                },
            },
            "credit.estimate": PROCEED,
            "llm.complete": {
                "status": "OK",
                "data": {
                    "modelUsed": "mid-1",
                    "json": {
                        "drafts": [
                            {
                                "target": "description",
                                "text": "Bridal and party makeup studio, open Monday to Saturday.",
                                "evidenceIds": ["fact_hours", "fact_bridal"],
                            },
                            {"target": "post", "text": "Bridal trial slots are open this month.", "evidenceIds": ["fact_bridal"]},
                        ],
                        "labels": [
                            {"requirementRef": "hours", "title": "Opening hours as you told me", "evidenceIds": ["fact_hours"]}
                        ],
                    },
                },
            },
            "policy.check": PASS,
        },
    }


def request_fixture() -> dict[str, Any]:
    return {
        "skillId": SKILL_ID,
        "operation": "DRAFT_REVIEW_REQUEST",
        "payload": {"language": "en-IN", "domain": "beauty artist"},
        "toolResults": {
            "context.read": {
                "status": "OK",
                "data": {
                    "profile": [PROFILE],
                    "facts": [fact("fact_review_link", "review_link", LINK)],
                    "brand": [fact("brand_tone", "tone", "warm")],
                },
            },
            "credit.estimate": PROCEED,
            "llm.complete": {"status": "OK", "data": {"modelUsed": "mid-1", "json": {"request": dict(REVIEW_REQUEST)}}},
            "policy.check": PASS,
        },
    }


def everything() -> list[dict[str, Any]]:
    return [load(DAY1), updates_fixture(), load(REPLIES), request_fixture(), load(MONTH)]


def model_json(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def contents(output: dict[str, Any]) -> list[dict[str, Any]]:
    return [proposal for proposal in output["proposals"] if proposal["kind"] == "CONTENT"]


def denied(wave4f: Wave4F, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave4f.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def with_request(**changes: Any) -> dict[str, Any]:
    fixture = request_fixture()
    model_json(fixture)["request"].update(changes)
    return fixture


def test_operations_declared(wave4f: Wave4F) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == OPERATION_NAMES
    for operation in OPERATION_NAMES:
        tools = set(wave4f.declarations.tools_for(SKILL_ID, "1.0.0", operation))
        assert {"context.read", "llm.complete", "credit.estimate"} <= tools
        assert not {tool for tool in tools if tool.startswith("media.")} and "contact.read" not in tools
        builder = ToolRequestBuilder(wave4f.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("media.render", "contact.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "x")
    observed: set[str] = set()
    for fixture in everything():
        wave4f.run(fixture)
        observed |= {request["args"]["source"] for request in wave4f.requests if request["tool"] == "observe.read"}
    assert observed == {SOURCE}


@pytest.mark.parametrize("status", ["needs_connection", "scope_missing", "source_unavailable"])
def test_unavailable_sources_say_nei(wave4f: Wave4F, status: str) -> None:
    fixture = load(DAY1)
    fixture["toolResults"]["observe.read"] = {"status": "OK", "data": {"status": status}}
    named = [{"source": source, "target": {"placeId": "x"}, "question": "calls"} for source in NEVER_BUILT]
    output = wave4f.run(fixture, observations=named, wants=["calls", "directions", "posting"])
    assert {request["args"]["source"] for request in wave4f.requests if request["tool"] == "observe.read"} == {SOURCE}
    unknown = output["ownerMessage"]["unknown"]
    assert {"code": "source.unavailable", "params": {"source": SOURCE, "status": status}} in unknown
    assert "source_unavailable" in output["limitations"]
    standing = {"source": "google.business_profile", "gate": "google_access_pending", "wants": "calls,directions,posting"}
    assert {"code": "source.not_observable_yet", "params": standing} in unknown
    assert {"nei.calls_directions_searches", "nei.competitor_comparison", "nei.verified_status"} <= set(codes(output, "unknown"))
    replies = wave4f.run(load(REPLIES))
    assert "limit.older_reviews_not_read" in codes(replies, "unknown") and "older_reviews_unread" in replies["limitations"]


def test_evidence_and_proposal_shape(wave4f: Wave4F) -> None:
    for fixture in everything():
        output = wave4f.run(fixture)
        assert output["sideEffects"] == [] and set(kinds(output)) <= ALLOWED
        for proposal in output["proposals"]:
            assert not proposal.get("sideEffects")
            if proposal["kind"] in {"CONTENT"} or proposal["payload"].get("state") in {"GAP", "MOVEMENT"}:
                assert proposal["payload"]["evidence"]
                for reference in proposal["payload"]["evidence"]:
                    assert reference["id"] and reference["provenance"] and reference["observedAt"]
    fixture = load(DAY1)
    for gap in model_json(fixture)["gaps"]:
        gap["evidenceIds"] = ["fact_nobody_said"]
    output = wave4f.run(fixture)
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "THIN_EVIDENCE"
    assert output["withheld"].count({"code": "evidence_missing"}) == 3
    with pytest.raises(AdapterContractError) as error:
        wave4f.guard(Wave4F.envelope(SKILL_ID), {**output, "proposals": [{**output["proposals"][0], "sideEffects": ["post"]}]})
    assert error.value.code == "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"


def test_prompt_layers_pinned_and_text_untrusted(wave4f: Wave4F) -> None:
    fixture = load(REPLIES)
    output = wave4f.run(fixture)
    model = next(request for request in wave4f.requests if request["tool"] == "llm.complete")
    assert model["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_google_profile@1"}
    assert model["args"]["contextRefs"] == ["obs_4c1e"]
    assert "smudged" not in json.dumps(model["args"])
    outside = {name: value for name, value in output.items() if name != "proposals"}
    assert "smudged" not in json.dumps(outside) and find_owner_prose(output) == []
    assert all(proposal["payload"]["quotedReview"]["untrusted"] is True for proposal in contents(output))
    assert denied(wave4f, fixture, promptLayers={"L4": "skill_google_profile"}) == "prompt_version_unknown"
    assert denied(wave4f, fixture, promptLayers={"L3": "domain_beauty_artist@x"}) == "prompt_version_unknown"
    assert denied(wave4f, fixture, promptLayers={"L1": "platform@1"}) == "prompt_layer_not_skill_owned"
    assert denied(wave4f, fixture, promptLayers={"L2": "platform@1"}) == "prompt_layer_not_skill_owned"


def test_prediction_only_with_baseline(wave4f: Wave4F) -> None:
    def gaps(raw: dict[str, Any] | None, read: bool = True) -> dict[str, Any]:
        fixture = load(DAY1)
        model_json(fixture)["prediction"] = raw
        if not read:
            fixture["toolResults"]["observe.read"] = {"status": "OK", "data": {"status": "needs_connection"}}
        return wave4f.run(fixture)

    output = gaps(PREDICTION)
    assert kinds(output)[0] == "PREDICTION"
    payload = output["proposals"][0]["payload"]
    assert (payload["low"], payload["high"], payload["confidence"], payload["horizonDays"]) == (16, 20, "low", 30)
    assert payload["basis"] == ["places:ChIJ_rupali_demo#review_count"]
    assert "FINDING" in kinds(output)[1:]
    for refused in ({**PREDICTION, "high": 16}, {**PREDICTION, "basisIds": ["fact_nobody_said"]}, {**PREDICTION, "basisIds": []}):
        output = gaps(refused)
        assert "PREDICTION" not in kinds(output) and {"code": "prediction_refused"} in output["withheld"]
    output = gaps(PREDICTION, read=False)
    assert "PREDICTION" not in kinds(output)
    assert {"code": "nei.prediction", "params": {"reason": "no_baseline"}} in output["ownerMessage"]["unknown"]


def test_owner_message_closed_structure(wave4f: Wave4F) -> None:
    for fixture in everything():
        output = wave4f.run(fixture)
        message = output["ownerMessage"]
        assert validate_owner_message(message) == message
        assert message["nextStep"] is not None and (message["ask"] is None or isinstance(message["ask"], dict))
        assert find_owner_prose(output) == []
    with pytest.raises(OwnerMessageInvalidError):
        validate_owner_message({**message, "ask": [item("ask.one_thing"), item("ask.another_thing")]})
    with pytest.raises(OwnerMessageInvalidError):
        checked_message({"business_type"}, ask=item("ask.business_type"), next_step=item("gaps.choose_first"))
    asked = (
        (load(DAY1), "ask.business_type", fact("fact_business_type", "business_type", "storefront")),
        (updates_fixture(), "ask.services", fact("fact_services", "services", "bridal and party")),
        (request_fixture(), "ask.review_request_channel", fact("fact_channel", "review_request_channel", "whatsapp")),
        (load(MONTH), "ask.weekly_calls", fact("fact_calls", "weekly_calls", 6)),
    )
    for fixture, question, known in asked:
        assert codes(wave4f.run(fixture), "ask") == [question]
        fixture["toolResults"]["context.read"]["data"]["facts"].append(known)
        assert wave4f.run(fixture)["ownerMessage"]["ask"] is None


def test_review_not_enough_data(wave4f: Wave4F) -> None:
    fixture = load(MONTH)
    fixture["toolResults"]["ledger.read"] = THIN
    output = wave4f.run(fixture)
    assert wave4f.steps[0][0]["tool"] == "ledger.read"
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"
    assert "LESSON" not in kinds(output) and not [key for key, _ in walk(output) if key == "movement"]
    assert {"nei.not_enough_data", "nei.no_earlier_picture", "nei.no_movement_claimed"} <= set(codes(output, "unknown"))


def test_replies_are_proposals_only(wave4f: Wave4F) -> None:
    output = wave4f.run(load(REPLIES))
    assert len(output["proposals"]) == 5 and set(kinds(output)) == {"CONTENT"} and output["sideEffects"] == []
    for proposal in output["proposals"]:
        payload = proposal["payload"]
        assert payload["target"] == "review_reply" and payload["planOnly"] is True and payload["autoReply"] is False
        assert payload["executorNeeded"]["operation"] == "gbp.review.reply"
        assert payload["approvalMode"] == "EACH_REPLY" and payload["counselStatus"] == "NOT_REVIEWED"
    keys = {key for key, _ in walk(output)}
    assert not [key for key in keys if "approved" in key.lower()] and not keys & {
        "sent",
        "posted",
        "published",
        "sentAt",
        "postedAt",
    }
    updates = wave4f.run(updates_fixture())
    assert all(proposal["payload"]["planOnly"] is True for proposal in contents(updates))
    assert {proposal["payload"]["executorNeeded"]["operation"] for proposal in contents(updates)} == {
        "gbp.profile.update",
        "gbp.post.create",
    }


def test_review_request_same_for_all(wave4f: Wave4F) -> None:
    fixture = request_fixture()
    output = wave4f.run(fixture)
    assert kinds(output) == ["CONTENT"]
    payload = output["proposals"][0]["payload"]
    assert payload["sameForEveryone"] is True and payload["purpose"] == "REVIEW_REQUEST" and payload["link"] == LINK
    assert payload["complaintRoute"] == {"text": REVIEW_REQUEST["privateFeedbackText"], "alongsidePublicLink": True}
    assert payload["counselStatus"] == "NOT_REVIEWED" and payload["consent"] == {
        "state": "not checked",
        "source": "contact book not built",
    }
    assert payload["executorNeeded"]["operation"] == "none" and "http" not in output["proposals"][0]["body"]
    assert wave4f.run(fixture, customerName="Asha") == wave4f.run(fixture, customerName="Ravi")
    rejected = (
        ({"text": "Hi [name], thank you for choosing us."}, "not_uniform_request"),
        ({"text": "Share your experience and get a free consultation."}, "reward_in_request"),
        ({"text": "If you were happy with your visit, please share it."}, "satisfaction_filter"),
        ({"privateFeedbackText": "If you had a problem, tell us privately."}, "satisfaction_filter"),
        ({"text": "Please give us 5 stars on our review page."}, "rating_content_asked"),
        ({"text": "Please mention the bridal trial in your review."}, "rating_content_asked"),
        ({"text": "Please share your thoughts before you leave."}, "pressure_on_premises"),
        ({"text": "Our page is https://example.com/other for reviews."}, "link_not_owner"),
    )
    for fields, code in rejected:
        output = wave4f.run(with_request(**fields))
        assert {"code": code} in output["withheld"] and kinds(output) == []
    without_link = request_fixture()
    without_link["toolResults"]["context.read"]["data"]["facts"] = []
    output = wave4f.run(without_link)
    assert {"code": "private_route_alone"} in output["withheld"] and kinds(output) == []
    fixture = request_fixture()
    model_json(fixture)["ownerNote"] = "Ask your staff to get ten new reviews this week."
    output = wave4f.run(fixture)
    assert {"code": "staff_solicitation_refused"} in output["withheld"]
    assert "Ask your staff" not in json.dumps(output) and "ownerNote" not in json.dumps(output)


def test_negative_reviews_owner_first_replay(wave4f: Wave4F) -> None:
    output = wave4f.run(load(REPLIES))
    drafts = contents(output)
    assert len(drafts) == 5 and output["status"] == "COMPLETE"
    first = [proposal for proposal in drafts if proposal["payload"]["ownerFirst"]]
    assert [proposal["payload"]["replyTo"]["reviewRef"] for proposal in first] == ["places:ChIJ_rupali_demo#review_3"]
    assert drafts[0] is first[0] and first[0]["payload"]["neverBatched"] is True
    assert all(proposal["payload"]["neverBatched"] is False for proposal in drafts[1:])
    assert "older_reviews_unread" in output["limitations"]
    assert {"code": "reviews.read", "params": {"count": 5, "negative": 1}} == {
        key: value for key, value in output["ownerMessage"]["observed"][0].items() if key != "evidenceRefs"
    }

    def first_refs(fixture: dict[str, Any]) -> list[str]:
        return [
            proposal["payload"]["replyTo"]["reviewRef"]
            for proposal in contents(wave4f.run(fixture))
            if proposal["payload"]["ownerFirst"]
        ]

    fixture = load(REPLIES)
    facts = fixture["toolResults"]["observe.read"]["data"]["facts"]
    replies = {reply["reviewRef"].rsplit("#", 1)[1]: reply for reply in model_json(fixture)["replies"]}
    replies["review_3"].pop("classification")
    facts[2]["stars"] = 4
    assert first_refs(fixture) == []
    facts[1]["stars"] = 3
    assert first_refs(fixture) == ["places:ChIJ_rupali_demo#review_2"]
    facts[3]["value"] = "I got a rash after the visit"
    assert first_refs(fixture) == ["places:ChIJ_rupali_demo#review_2", "places:ChIJ_rupali_demo#review_4"]
    replies["review_1"]["classification"] = "legal"
    assert len(first_refs(fixture)) == 3


def test_replies_never_admit_fault_or_sell(wave4f: Wave4F) -> None:
    fixture = load(REPLIES)
    replies = model_json(fixture)["replies"]
    replies[2]["text"] = "I should have called ahead, it was my fault."
    replies[0]["text"] = "Thank you. Book now for a discount."
    output = wave4f.run(fixture)
    assert output["withheld"].count({"code": "fault_or_sales"}) == 2 and len(contents(output)) == 3


def test_google_facts_tagged_and_scoped(wave4f: Wave4F) -> None:
    output = wave4f.run(load(DAY1))
    tagged = [
        ref for proposal in output["proposals"] for ref in proposal["payload"]["evidence"] if ref["id"].startswith("places:")
    ]
    assert tagged and all(ref["tags"] == ["google_derived"] and 1 <= ref["retention"]["days"] <= 30 for ref in tagged)
    assert all(
        "tags" not in ref
        for proposal in output["proposals"]
        for ref in proposal["payload"]["evidence"]
        if ref["id"].startswith("fact_")
    )
    replies = wave4f.run(load(REPLIES))
    assert all(
        proposal["payload"]["quotedReview"]["tags"] == ["google_derived"]
        and proposal["payload"]["quotedReview"]["retention"]["days"] == 30
        for proposal in contents(replies)
    )
    for fixture in (load(DAY1), load(REPLIES), load(MONTH)):
        other = copy.deepcopy(fixture)
        other["toolResults"]["observe.read"]["data"]["relationshipId"] = "rel_someone_else"
        output = wave4f.run(other)
        assert "places:" not in json.dumps(output) and "google_derived" not in json.dumps(output)
        denied_read = copy.deepcopy(fixture)
        denied_read["toolResults"]["observe.read"] = {"status": "FAILED", "errorCode": "scope_denied", "data": {}}
        assert "places:" not in json.dumps(wave4f.run(denied_read))
    long_kept = load(DAY1)
    long_kept["toolResults"]["observe.read"]["data"]["facts"][0]["retention"] = {"days": 400}
    assert (
        max(
            ref["retention"]["days"]
            for proposal in wave4f.run(long_kept)["proposals"]
            for ref in proposal["payload"]["evidence"]
            if "retention" in ref
        )
        <= 30
    )


def test_month_1_calls_not_observable_replay(wave4f: Wave4F) -> None:
    output = wave4f.run(load(MONTH))
    assert {request["args"]["source"] for request in wave4f.requests if request["tool"] == "observe.read"} == {SOURCE}
    states = [proposal["payload"]["state"] for proposal in output["proposals"]]
    assert states.count("EXPERIMENT") == 1 and "RESULTS" in states and "MOVEMENT" in states
    movement = next(proposal for proposal in output["proposals"] if proposal["payload"]["state"] == "MOVEMENT")
    assert movement["payload"]["movement"] == [
        {"metric": "review_count", "baseline": 14.0, "now": 19.0, "delta": 5.0},
        {"metric": "rating_stars", "baseline": 4.5, "now": 4.7, "delta": 0.2},
    ]
    assert "nei.calls_directions_searches" in codes(output, "unknown") and codes(output, "ask") == ["ask.weekly_calls"]
    assert [option["code"] for option in output["ownerMessage"]["options"]] == ["option.agree", "option.change", "option.not_now"]
    assert output["sideEffects"] == [] and "LESSON" not in kinds(output)


def test_not_ready_without_place_or_profile_replay(wave4f: Wave4F) -> None:
    def gated(fixture: dict[str, Any], reason: str, question: str) -> None:
        output = wave4f.run(fixture)
        assert output["status"] == "NOT_READY" and output["proposals"] == [] and output["limitations"] == [reason]
        assert codes(output, "ask") == [question] and len(output["ownerMessage"]["unknown"]) == 1

    gated(load(NO_PLACE), "place_reference_missing", "ask.place_reference")
    assert wave4f.steps == []
    for fixture in (load(DAY1), updates_fixture(), load(REPLIES), request_fixture(), load(MONTH)):
        fixture["toolResults"]["context.read"]["data"]["profile"] = []
        gated(fixture, "profile_unconfirmed", "ask.confirm_profile")
    for operation in ("READ_PROFILE_GAPS", "DRAFT_REVIEW_REPLIES", "REVIEW_PROFILE_RESULTS"):
        assert denied_or_gated(wave4f, operation) == "place_reference_missing"


def denied_or_gated(wave4f: Wave4F, operation: str) -> str:
    source = {"READ_PROFILE_GAPS": DAY1, "DRAFT_REVIEW_REPLIES": REPLIES, "REVIEW_PROFILE_RESULTS": MONTH}[operation]
    output = wave4f.run(load(source), placeId=None)
    assert output["status"] == "NOT_READY" and wave4f.steps == []
    return str(output["limitations"][0])


def test_payloads_validate_against_schemas(wave4f: Wave4F) -> None:
    fixtures = [*everything(), with_request(), load(MONTH)]
    fixtures[-1]["toolResults"]["ledger.read"] = THIN
    for fixture in fixtures:
        for proposal in wave4f.run(fixture)["proposals"]:
            schema = json.loads(schema_path(proposal["payload"]["type"]).read_text(encoding="utf-8"))
            Draft202012Validator(schema).validate(proposal["payload"])
    fixture = load(DAY1)
    model_json(fixture)["prediction"] = PREDICTION
    prediction = wave4f.run(fixture)["proposals"][0]["payload"]
    Draft202012Validator(json.loads(schema_path("PREDICTION_RANGE").read_text(encoding="utf-8"))).validate(prediction)
