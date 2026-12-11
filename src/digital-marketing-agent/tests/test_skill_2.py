"""WC217 skill 2 (content calendar and production plan): the two new operations, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §10 of Skill 2 (SK-2-R001 to SK-2-R015)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R145 to WC217-R159
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import json
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from wave4f_replay import Wave4F, build_wave4f, codes, kinds, load, schema_path, walk

from digital_marketing.adapter import OPERATIONS as ADAPTER_OPERATIONS
from digital_marketing.operation import build_plan_level, induction_turn, research_calendar_events
from digital_marketing.owner_message import OwnerMessageInvalidError, find_owner_prose, item, validate_owner_message
from digital_marketing.skill_calendar import NEVER_BUILT, OPERATIONS, SKILL_ID, SOURCE
from digital_marketing.skill_wave4f_common import checked_message
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

FIRST = "skill-2-cal-first-calendar-after-theme.json"
NO_EXECUTOR = "skill-2-cal-channel-without-executor.json"
REVIEW = "skill-2-cal-review-thin-ledger.json"
ALLOWED = {"EVENT", "PLAN_NODE", "CONTENT", "FINDING", "PREDICTION", "LESSON"}
LEDGER_READY = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {
                "id": "ledger_res_1",
                "provenance": "OBSERVED",
                "observedAt": "2026-11-30",
                "metric": "engagement_per_post",
                "value": 12,
            }
        ],
        "lessons": [],
        "reconciliations": [],
    },
}
PREDICTION = {
    "metric": "engagement_per_post",
    "low": 10,
    "high": 15,
    "unit": "percent",
    "confidence": "low",
    "horizonDays": 30,
    "basisIds": ["ledger_res_1"],
}


@pytest.fixture
def wave4f(monkeypatch: pytest.MonkeyPatch) -> Wave4F:
    return build_wave4f(monkeypatch)


def model_json(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def with_item(**fields: Any) -> dict[str, Any]:
    fixture = load(FIRST)
    model_json(fixture)["items"][0].update(fields)
    return fixture


def with_prediction(raw: dict[str, Any] | None, ledger: bool = True) -> dict[str, Any]:
    fixture = load(FIRST)
    if ledger:
        fixture["toolResults"]["ledger.read"] = LEDGER_READY
    model_json(fixture)["prediction"] = raw
    return fixture


def denied(wave4f: Wave4F, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave4f.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def contents(output: dict[str, Any]) -> list[dict[str, Any]]:
    return [proposal for proposal in output["proposals"] if proposal["kind"] == "CONTENT"]


def test_operations_declared_and_existing_unchanged(wave4f: Wave4F) -> None:
    operations = {"PROPOSE_CONTENT_CALENDAR", "REVIEW_CALENDAR_RESULTS"}
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == operations
    for operation in operations:
        tools = set(wave4f.declarations.tools_for(SKILL_ID, "1.0.0", operation))
        assert {"context.read", "ledger.read", "observe.read", "llm.complete", "credit.estimate"} <= tools
        assert not {tool for tool in tools if tool.startswith("media.")}
        builder = ToolRequestBuilder(wave4f.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("media.render", "media.estimate", "contact.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "x")
    wave4f.run(load(FIRST))
    assert {request["args"]["source"] for request in wave4f.requests if request["tool"] == "observe.read"} == {SOURCE}
    for name, handler in (
        ("RESEARCH_CALENDAR_EVENTS", research_calendar_events),
        ("BUILD_PLAN_LEVEL", build_plan_level),
        ("INDUCTION_TURN", induction_turn),
    ):
        assert ADAPTER_OPERATIONS[(SKILL_ID, name)] is handler
        assert (SKILL_ID, name) not in OPERATIONS


@pytest.mark.parametrize("status", ["needs_connection", "scope_missing", "source_unavailable"])
def test_unavailable_sources_say_nei(wave4f: Wave4F, status: str) -> None:
    fixture = load(FIRST)
    fixture["toolResults"]["observe.read"] = {"status": "OK", "data": {"status": status}}
    named = [{"source": source, "target": {"platform": "x"}, "question": "posting_rhythm"} for source in NEVER_BUILT]
    output = wave4f.run(fixture, observations=named)
    assert {request["args"]["source"] for request in wave4f.requests if request["tool"] == "observe.read"} == {SOURCE}
    unknown = output["ownerMessage"]["unknown"]
    assert {"code": "source.unavailable", "params": {"source": SOURCE, "status": status}} in unknown
    skipped = [entry["params"]["source"] for entry in unknown if entry["code"] == "source.not_observable_yet"]
    assert skipped and set(skipped) <= set(NEVER_BUILT)
    assert {"source_unavailable", "source_not_observable"} <= set(output["limitations"])
    assert "rhythm.read" not in codes(output, "observed")
    assert "nei.per_post_results" in codes(output, "unknown") and "nei.competitor_posts" in codes(output, "unknown")


def test_evidence_and_proposal_shape(wave4f: Wave4F) -> None:
    output = wave4f.run(load(FIRST))
    assert output["sideEffects"] == []
    assert set(kinds(output)) <= ALLOWED
    for proposal in output["proposals"]:
        assert not proposal.get("sideEffects")
        if proposal["kind"] in {"PLAN_NODE", "CONTENT"}:
            assert proposal["payload"]["evidence"]
            for reference in proposal["payload"]["evidence"]:
                assert reference["id"] and reference["provenance"] and reference["observedAt"]
    fixture = load(FIRST)
    model_json(fixture)["items"][0]["evidenceIds"] = ["fact_nobody_said"]
    changed = wave4f.run(fixture)
    assert {"code": "evidence_missing"} in changed["withheld"]
    assert len(contents(changed)) == len(contents(output)) - 1
    with pytest.raises(AdapterContractError) as error:
        wave4f.guard(Wave4F.envelope(SKILL_ID), {**output, "proposals": [{**output["proposals"][0], "sideEffects": ["publish"]}]})
    assert error.value.code == "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"


def test_prompt_layers_pinned(wave4f: Wave4F) -> None:
    fixture = load(FIRST)
    wave4f.run(fixture)
    model = next(request for request in wave4f.requests if request["tool"] == "llm.complete")
    assert model["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_content_calendar@1"}
    assert denied(wave4f, fixture, promptLayers={"L4": "skill_content_calendar"}) == "prompt_version_unknown"
    assert (
        denied(wave4f, fixture, promptLayers={"L3": "domain_beauty_artist", "L4": "skill_content_calendar@1"})
        == "prompt_version_unknown"
    )
    assert denied(wave4f, fixture, promptLayers={"L1": "platform@1"}) == "prompt_layer_not_skill_owned"
    assert denied(wave4f, fixture, promptLayers={"L2": "platform@1"}) == "prompt_layer_not_skill_owned"
    fixture["toolResults"]["llm.complete"]["data"].update({"modelUsed": "mid-2", "fallbackFrom": "frontier-1"})
    for proposal in contents(wave4f.run(fixture)):
        assert proposal["payload"]["modelUsed"] == "mid-2" and proposal["payload"]["fallbackFrom"] == "frontier-1"


def test_prediction_before_items(wave4f: Wave4F) -> None:
    output = wave4f.run(with_prediction(PREDICTION))
    assert kinds(output)[0] == "PREDICTION"
    prediction = output["proposals"][0]["payload"]
    assert (prediction["low"], prediction["high"], prediction["confidence"], prediction["horizonDays"]) == (10, 15, "low", 30)
    assert prediction["basis"] == ["ledger_res_1"]
    assert kinds(output).index("PREDICTION") < min(
        index for index, kind in enumerate(kinds(output)) if kind in {"PLAN_NODE", "CONTENT"}
    )
    for refused in ({**PREDICTION, "high": 10}, {**PREDICTION, "basisIds": []}, {**PREDICTION, "unit": "rupees"}):
        output = wave4f.run(with_prediction(refused))
        assert "PREDICTION" not in kinds(output)
        assert {"code": "prediction_refused"} in output["withheld"]
        assert {"code": "nei.prediction", "params": {"reason": "prediction_refused"}} in output["ownerMessage"]["unknown"]
    output = wave4f.run(with_prediction(PREDICTION, ledger=False))
    assert "PREDICTION" not in kinds(output)
    assert {"code": "nei.prediction", "params": {"reason": "no_baseline"}} in output["ownerMessage"]["unknown"]


def test_owner_message_closed_structure(wave4f: Wave4F) -> None:
    for fixture in (load(FIRST), load(REVIEW)):
        output = wave4f.run(fixture)
        message = output["ownerMessage"]
        assert validate_owner_message(message) == message
        assert set(message) == {"observed", "unknown", "ask", "nextStep", "options", "evidenceRefs"}
        assert message["ask"] is None or isinstance(message["ask"], dict)
        assert message["nextStep"] is not None
        assert find_owner_prose(output) == []
    with pytest.raises(OwnerMessageInvalidError):
        validate_owner_message({**message, "ask": [item("ask.one_thing"), item("ask.another_thing")]})
    with pytest.raises(OwnerMessageInvalidError):
        checked_message({"photo_library"}, ask=item("ask.photo_library"), next_step=item("calendar.add_evidence"))
    for fixture, question, key in (
        (load(FIRST), "ask.photo_library", "photo_library"),
        (load(REVIEW), "ask.weekly_enquiry_count", "weekly_enquiry_count"),
    ):
        assert codes(wave4f.run(fixture), "ask") == [question]
        fixture["toolResults"]["context.read"]["data"]["facts"].append(
            {"id": f"fact_{key}", "key": key, "value": "yes", "provenance": "OWNER_SAID", "observedAt": "2026-12-01"}
        )
        assert wave4f.run(fixture)["ownerMessage"]["ask"] is None


def test_review_thin_ledger_replay(wave4f: Wave4F) -> None:
    output = wave4f.run(load(REVIEW))
    assert wave4f.steps[0][0]["tool"] == "ledger.read"
    assert output["status"] == "PARTIAL" and output["limitations"] == ["ledger_thin"]
    assert kinds(output) == ["FINDING"]
    assert output["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"
    assert "LESSON" not in kinds(output)
    assert "nei.not_enough_data" in codes(output, "unknown")
    assert codes(output, "observed") == []
    assert {"improved", "movement", "improvement"}.isdisjoint({key for key, _ in walk(output)})


def test_no_slot_no_approval_in_output(wave4f: Wave4F) -> None:
    output = wave4f.run(load(FIRST))
    assert "SLOT" not in kinds(output)
    assert not {key for key, _ in walk(output)} & {
        "approved",
        "approvedAt",
        "SLOT",
        "slot",
        "publishAt",
        "publishTime",
        "publishedAt",
    }
    schedules = [value for key, value in walk(output) if key == "schedule"]
    assert schedules and all(schedule["hint"] is True for schedule in schedules)


def test_generated_media_declared(wave4f: Wave4F) -> None:
    output = wave4f.run(load(FIRST))
    generated = [proposal for proposal in contents(output) if proposal["payload"]["aiGenerated"]]
    assert len(generated) == 1
    assert generated[0]["payload"]["media"] == [{"assetRef": "asset_kit_photo", "aiGenerated": True}]
    fixture = load(FIRST)
    model_json(fixture)["items"][1]["media"] = [{"assetRef": "asset_trial_clip"}]
    assert {"code": "media_unlabelled"} in wave4f.run(fixture)["withheld"]
    for operation in ("PROPOSE_CONTENT_CALENDAR", "REVIEW_CALENDAR_RESULTS"):
        assert not [tool for tool in wave4f.declarations.tools_for(SKILL_ID, "1.0.0", operation) if tool.startswith("media.")]


def test_claims_withheld_and_policy_never_assumed(wave4f: Wave4F) -> None:
    withheld = (
        ({"body": "Guaranteed glow for every bride."}, "claim_banned"),
        ({"body": "This serum cures acne scars."}, "claim_banned"),
        ({"imageBrief": "Before and after of a facial"}, "before_after_withheld"),
        ({"media": [{"assetRef": "asset_one", "aiGenerated": False, "kind": "before_after"}]}, "before_after_withheld"),
    )
    baseline = len(contents(wave4f.run(load(FIRST))))
    for fields, code in withheld:
        output = wave4f.run(with_item(**fields))
        assert {"code": code} in output["withheld"]
        assert len(contents(output)) == baseline - 1
    wave4f.run(load(FIRST))
    assert wave4f.steps[1] and {request["tool"] for request in wave4f.steps[1]} == {"policy.check"}
    fixture = load(FIRST)
    fixture["toolResults"]["policy.check"] = {"status": "FAILED", "errorCode": "not_enabled", "data": {}}
    output = wave4f.run(fixture)
    assert all(proposal["payload"]["policyVerdict"] is None for proposal in contents(output))
    assert "claims_unchecked" in output["limitations"]
    assert {"code": "limit.claims_unchecked"} in output["ownerMessage"]["unknown"]
    fixture["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": "FAIL"}}
    output = wave4f.run(fixture)
    assert contents(output) == [] and {"code": "policy_failed"} in output["withheld"]
    fixture["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": "HOLD_FOR_OWNER"}}
    assert all(proposal["payload"]["heldForOwner"] for proposal in contents(wave4f.run(fixture)))


def test_brand_voice_language_and_sensitive_layer(wave4f: Wave4F) -> None:
    baseline = len(contents(wave4f.run(load(FIRST))))
    output = wave4f.run(with_item(body="Cheap bridal makeup this week."))
    assert {"code": "brand_voice"} in output["withheld"] and len(contents(output)) == baseline - 1
    assert {"code": "language_mismatch"} in wave4f.run(with_item(language="hi-IN"))["withheld"]
    assert {"code": "layer_off"} in wave4f.run(with_item(layer="RELIGION"))["withheld"]
    output = wave4f.run(with_item(layer="POLITICS"), enabledLayers=["POLITICS"])
    assert {"code": "layer_off"} not in output["withheld"]
    assert [proposal["layer"] for proposal in contents(output)].count("POLITICS") == 1


def test_channel_without_executor_replay(wave4f: Wave4F) -> None:
    output = wave4f.run(load(NO_EXECUTOR))
    by_channel = {proposal["payload"]["channel"]: proposal["payload"] for proposal in contents(output)}
    assert set(by_channel) == {"facebook", "google", "instagram", "email"}
    assert by_channel["facebook"]["planOnly"] is False and by_channel["facebook"]["publishable"] == "EXISTING_PATH"
    assert "executorNeeded" not in by_channel["facebook"]
    for channel, operation in (("google", "gbp.post.create"), ("email", "email.send"), ("instagram", "none")):
        assert by_channel[channel]["planOnly"] is True
        assert by_channel[channel]["executorNeeded"]["operation"] == operation
        assert "executor_not_built" in by_channel[channel]["limitations"]
    assert "executor_not_built" in output["limitations"]
    assert {"code": "limit.nothing_posted_yet"} in output["ownerMessage"]["unknown"]
    assert "SLOT" not in kinds(output)


def test_not_ready_without_profile_score_theme(wave4f: Wave4F) -> None:
    def gated(fixture: dict[str, Any], reason: str, question: str) -> None:
        output = wave4f.run(fixture)
        assert output["status"] == "NOT_READY" and output["proposals"] == []
        assert output["limitations"] == [reason]
        assert codes(output, "ask") == [question] and len(output["ownerMessage"]["unknown"]) == 1

    fixture = load(FIRST)
    del fixture["payload"]["parent"]
    gated(fixture, "parent_theme_missing", "ask.approved_theme")
    assert wave4f.steps == []
    fixture = load(FIRST)
    fixture["payload"]["parent"]["approved"] = False
    gated(fixture, "parent_unapproved", "ask.approved_theme")
    fixture = load(FIRST)
    fixture["toolResults"]["context.read"]["data"]["profile"] = []
    gated(fixture, "profile_unconfirmed", "ask.confirm_profile")
    fixture = load(FIRST)
    fixture["toolResults"]["context.read"]["data"]["facts"] = [
        entry for entry in fixture["toolResults"]["context.read"]["data"]["facts"] if entry["key"] != "maturity_score"
    ]
    gated(fixture, "maturity_score_missing", "ask.maturity_score")


def test_first_calendar_after_theme_replay(wave4f: Wave4F) -> None:
    output = wave4f.run(load(FIRST))
    nodes = [proposal for proposal in output["proposals"] if proposal["kind"] == "PLAN_NODE"]
    weekly = [node for node in nodes if node["levelId"] == "WEEKLY_THEME"]
    individual = [node for node in nodes if node["levelId"] == "INDIVIDUAL_THEME"]
    assert weekly and len(individual) == 4
    assert all(node["parentProposalKey"] == "theme_master_dec" for node in weekly)
    assert all(node["parentProposalKey"] in {week["proposalKey"] for week in weekly} for node in individual)
    assert all(node["startDate"].startswith("2026-12") for node in nodes)
    parent = {"level": "MASTER_THEME", "approved": True, "key": "theme_master_dec", "title": "December"}
    assert build_plan_level({"level": "WEEKLY_THEME", "month": "2026-12", "parent": parent})["proposals"]
    week = {"level": "WEEKLY_THEME", "approved": True, "key": weekly[0]["proposalKey"], "title": "Week"}
    built = build_plan_level(
        {
            "level": "INDIVIDUAL_THEME",
            "month": "2026-12",
            "weekStart": weekly[0]["startDate"],
            "platforms": ["facebook"],
            "parent": week,
        }
    )
    assert built["proposals"]
    assert {"nei.per_post_results", "nei.competitor_posts", "nei.prediction"} <= set(codes(output, "unknown"))
    assert output["sideEffects"] == [] and not any(proposal.get("sideEffects") for proposal in output["proposals"])


def test_each_post_is_its_own_item_no_exception_only(wave4f: Wave4F) -> None:
    output = wave4f.run(load(FIRST))
    drafts = contents(output)
    individual = [proposal for proposal in output["proposals"] if proposal.get("levelId") == "INDIVIDUAL_THEME"]
    assert len(drafts) == len(individual) == 4
    assert len({proposal["proposalKey"] for proposal in drafts}) == 4
    for proposal in drafts:
        assert proposal["payload"]["itemScope"] == "THIS_ITEM"
        assert proposal["payload"]["ownerActs"] == ["APPROVAL", "SCOPE_CONFIRMATION"]
        assert proposal["payload"]["approvalClass"] == "WINDOW_24H"
    assert all(node["payload"]["approvalClass"] == "WINDOW_72H" for node in output["proposals"] if node["kind"] == "PLAN_NODE")
    assert not {key for key, _ in walk(output)} & {
        "exceptionOnly",
        "standingRule",
        "batchApproved",
        "approvedByCalendar",
        "autoApprove",
    }


def test_payloads_validate_against_schemas(wave4f: Wave4F) -> None:
    for name in (FIRST, NO_EXECUTOR, REVIEW):
        output = wave4f.run(load(name))
        for proposal in output["proposals"]:
            schema = json.loads(schema_path(proposal["payload"]["type"]).read_text(encoding="utf-8"))
            Draft202012Validator(schema).validate(proposal["payload"])
    output = wave4f.run(with_prediction(PREDICTION))
    schema = json.loads(schema_path("PREDICTION_RANGE").read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(output["proposals"][0]["payload"])
