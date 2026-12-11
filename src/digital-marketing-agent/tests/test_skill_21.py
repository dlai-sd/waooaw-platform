"""WC217 skill 21 (quarterly strategy review): operations, guard rails, readiness gate and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §10 Skill 21 (SK-21-R001 to SK-21-R013)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R061 to WC217-R073
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
import json
from typing import Any

import pytest
from skill_harness_d import Harness, load, load_fragment

from digital_marketing.skill_quarterly_review import OPERATIONS, PHASES, PREPARE, PROPOSE, SKILL_ID, TOOLS
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

WEEK_12 = "skill-21-week-12-prepare.json"
WEEK_13 = "skill-21-week-13-goals.json"
TOO_LITTLE = "skill-21-too-little-data.json"
ALLOWED_KINDS = {"DIGEST", "FINDING", "GOAL", "PREDICTION", "LESSON"}
ALLOW = {"status": "OK", "data": {"verdict": "ALLOW", "ruleSetVersion": "rules-1"}}
UPGRADE = {
    "trigger": "GOAL_CEILING_REACHED",
    "text": "Your goals now fill the plan, so a larger plan could carry more of them if you ever want that.",
    "evidenceIds": ["goal_enq", "res_enq_2"],
    "priceRef": "price_larger",
}
# A synthetic Pricing Console answer for the test; the skill copies it and invents nothing.
PRICING = {"entries": [{"id": "price_larger", "plan": "Larger", "price": 100, "unit": "plan_units"}]}


def codes(output: dict[str, Any], group: str) -> list[str]:
    return [entry["code"] for entry in output["ownerMessage"][group]]


def denied(harness: Harness, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        harness.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def model_json(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def digest_of(output: dict[str, Any]) -> dict[str, Any]:
    return next(proposal for proposal in output["proposals"] if proposal["kind"] == "DIGEST")["payload"]


def with_upgrade(**changes: Any) -> dict[str, Any]:
    fixture = load(WEEK_12)
    model_json(fixture)["upgrade"] = {**UPGRADE, **changes}
    fixture["toolResults"]["policy.check"] = ALLOW
    return fixture


def test_operations_declared_no_observe(harness_d: Harness) -> None:
    operations = {PREPARE, PROPOSE}
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == operations
    fragment = load_fragment(SKILL_ID)
    for operation in operations:
        tools = harness_d.declarations.tools_for(SKILL_ID, "1.0.0", operation)
        assert tools == TOOLS[operation]
        assert "observe.read" not in tools
        entry = next(entry for entry in fragment["declarations"] if entry["operation"] == operation)
        assert tuple(entry["phases"]) == PHASES[operation]
        builder = ToolRequestBuilder(harness_d.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("observe.read", "contact.read", "media.render"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "o")


def test_unobservable_items_are_nei(harness_d: Harness) -> None:
    fixture = load(WEEK_12)
    for source in ("competitor.public", "search.local_results", "google.place_public"):
        observation = {"source": source, "target": {"place": "place:x"}, "question": "market_change"}
        assert denied(harness_d, fixture, observations=[observation]) == "DMA_SKILL_SOURCE_FORBIDDEN"
    output = harness_d.run(fixture)
    assert set(harness_d.tools()) <= {"context.read", "ledger.read", "credit.estimate", "llm.complete", "policy.check"}
    reads = next(request for request in harness_d.requests if request["tool"] == "context.read")
    assert set(reads["args"]["kinds"]) <= {"goals", "profile"}
    assert digest_of(output)["notEnoughInfo"] == ["market_change", "owner_effort", "open_actions"]
    assert {"nei.market_change", "nei.owner_effort", "limit.open_actions_unreadable"} <= set(codes(output, "unknown"))


def test_review_lines_cite_ledger_ids(harness_d: Harness) -> None:
    known = {
        "goal_enq",
        "goal_reviews",
        "goal_posts",
        "pred_enq",
        "pred_rev",
        "res_enq_1",
        "res_enq_2",
        "res_rev_1",
        "rec_enq",
        "rec_rev",
    }
    output = harness_d.run(load(WEEK_12))
    lines = digest_of(output)["lines"]
    assert lines and all(line["citations"] and set(line["citations"]) <= known for line in lines)
    fixture = load(WEEK_12)
    model_json(fixture)["lines"] = [
        {"text": "Posting is up.", "evidenceIds": []},
        {"text": "Posting rose to three a week.", "evidenceIds": ["res_posts_stated"]},
        {"text": "Enquiries rose.", "evidenceIds": ["res_enq_2"]},
    ]
    output = harness_d.run(fixture)
    notes = [line["text"] for line in digest_of(output)["lines"] if line["state"] == "NOTE"]
    assert notes == ["Enquiries rose."]
    assert [entry["code"] for entry in output["withheld"]].count("line_uncited") == 2
    assert "agent_stated_excluded" in output["limitations"]
    assert "res_posts_stated" not in json.dumps(output["proposals"])


def test_proposals_only_no_side_effects(harness_d: Harness) -> None:
    for name in (WEEK_12, WEEK_13):
        output = harness_d.run(load(name))
        assert output["sideEffects"] == []
        assert output["proposals"] and {proposal["kind"] for proposal in output["proposals"]} <= ALLOWED_KINDS
        assert all(proposal["sideEffects"] == [] for proposal in output["proposals"])


def test_prompt_layers_pinned(harness_d: Harness) -> None:
    fixture = load(WEEK_12)
    for layers in (
        {"L4": "skill_quarterly_strategy_review"},
        {"L3": "domain_beauty_artist"},
        {"L4": "skill_quarterly_strategy_review@latest"},
    ):
        assert denied(harness_d, fixture, promptLayers=layers) == "prompt_version_unknown"
        assert harness_d.requests == []
    assert denied(harness_d, fixture, promptLayers={"L1": "platform@1"}) == "prompt_layer_not_skill_owned"
    harness_d.run(fixture)
    call = next(request for request in harness_d.requests if request["tool"] == "llm.complete")
    assert call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_quarterly_strategy_review@1"}


def test_goal_has_prediction_range(harness_d: Harness) -> None:
    output = harness_d.run(load(WEEK_13))
    proposals = output["proposals"]
    positions = {proposal["proposalKey"]: index for index, proposal in enumerate(proposals) if proposal["kind"] == "PREDICTION"}
    goals = [
        (index, p) for index, p in enumerate(proposals) if p["kind"] == "GOAL" and p["payload"]["carry"] in {"NEW", "CARRIED"}
    ]
    assert len(goals) == 3
    for index, goal in goals:
        assert positions[goal["payload"]["predictionKey"]] < index
        prediction = proposals[positions[goal["payload"]["predictionKey"]]]["payload"]
        assert prediction["low"] < prediction["high"] and prediction["confidence"] in {"low", "medium", "high"}
        assert prediction["horizonDays"] == 90 and prediction["basis"] and prediction["skillId"] == SKILL_ID
        assert goal["payload"]["ownerEffort"]["low"] < goal["payload"]["ownerEffort"]["high"]
    fixture = load(WEEK_13)
    proposed = model_json(fixture)["goals"]
    proposed[0]["expectedRange"] = {**proposed[0]["expectedRange"], "low": 33, "high": 33}
    del proposed[1]["expectedRange"]["high"]
    proposed[2]["ownerEffort"] = {"low": 2, "high": 2}
    output = harness_d.run(fixture)
    assert [entry["code"] for entry in output["withheld"]] == ["range_missing"] * 3
    assert not [p for p in output["proposals"] if p["kind"] == "GOAL" and p["payload"]["carry"] in {"NEW", "CARRIED"}]
    assert not [p for p in output["proposals"] if p["kind"] == "PREDICTION"]


def test_no_baseline_no_goal(harness_d: Harness) -> None:
    fixture = load(WEEK_13)
    model_json(fixture)["goals"][2]["baseline"]["ref"] = "said_nobody"
    output = harness_d.run(fixture)
    assert [entry["code"] for entry in output["withheld"]] == ["baseline_missing"]
    assert len([p for p in output["proposals"] if p["kind"] == "GOAL" and p["payload"]["carry"] in {"NEW", "CARRIED"}]) == 2


def test_unpredicted_result_no_learning_claim(harness_d: Harness) -> None:
    fixture = load(WEEK_12)
    data = fixture["toolResults"]["ledger.read"]["data"]
    data["predictions"] = [p for p in data["predictions"] if p["id"] != "pred_enq"]
    data["reconciliations"] = [r for r in data["reconciliations"] if r["id"] != "rec_enq"]
    output = harness_d.run(fixture)
    line = next(line for line in digest_of(output)["lines"] if line["goalId"] == "goal_enq")
    assert line["state"] == "UNPREDICTED" and line["learning"] is False
    assert not [proposal for proposal in output["proposals"] if proposal["kind"] == "LESSON"]
    # A result outside its range with no reconciliation to cite gives no lesson either.
    fixture = load(WEEK_12)
    data = fixture["toolResults"]["ledger.read"]["data"]
    data["reconciliations"] = [r for r in data["reconciliations"] if r["id"] != "rec_enq"]
    output = harness_d.run(fixture)
    assert not [proposal for proposal in output["proposals"] if proposal["kind"] == "LESSON"]
    assert {"code": "lesson_uncited"} in output["withheld"]


def test_upgrade_offered_never_pushed(harness_d: Harness) -> None:
    output = harness_d.run(with_upgrade(), pricingConsole=PRICING)
    assert [[request["tool"] for request in step] for step in harness_d.steps][1] == ["policy.check"]
    check = harness_d.steps[1][0]["args"]
    assert check["kind"] == "OWNER_TEXT" and "voice.conduct" in check["context"]["checks"]
    digests = [proposal for proposal in output["proposals"] if proposal["payload"].get("closing")]
    assert len(digests) == 1 and digests[0]["kind"] == "DIGEST"
    closing = digests[0]["payload"]["closing"]
    assert closing["trigger"] == "GOAL_CEILING_REACHED" and closing["evidenceIds"] == ["goal_enq", "res_enq_2"]
    assert closing["price"] == {"ref": "price_larger", "plan": "Larger", "price": 100, "unit": "plan_units"}
    assert closing["voiceCheck"] == "ALLOW" and closing["action"] is None
    assert {proposal["kind"] for proposal in output["proposals"]} <= ALLOWED_KINDS
    # Wording the voice check changes, holds or could not run is dropped; the review still stands.
    for answer in (
        {"status": "OK", "data": {"verdict": "ALLOW_WITH_CHANGES"}},
        {"status": "OK", "data": {"verdict": "HOLD_FOR_OWNER"}},
        {"status": "REFUSED", "data": {}, "errorCode": "not_enabled"},
    ):
        fixture = with_upgrade()
        fixture["toolResults"]["policy.check"] = answer
        output = harness_d.run(fixture, pricingConsole=PRICING)
        assert digest_of(output)["closing"] is None and {"code": "upgrade_unchecked"} in output["withheld"]
        assert digest_of(output)["lines"]
    # A price that is not an entry of the Pricing Console, an amount in the wording, an unknown trigger, a second mention: no closing.
    refusals = (
        ({"priceRef": "price_invented"}, "price_unsourced"),
        ({"text": "A larger plan is available for ₹500 a month if you want more goals."}, "upgrade_invalid"),
        ({"trigger": "BECAUSE_WE_SAID_SO"}, "upgrade_invalid"),
    )
    for changes, code in refusals:
        output = harness_d.run(with_upgrade(**changes), pricingConsole=PRICING)
        assert digest_of(output)["closing"] is None and {"code": code} in output["withheld"]
        assert len(harness_d.steps) == 1
    fixture = with_upgrade()
    model_json(fixture)["upgrade"] = [UPGRADE, UPGRADE]
    output = harness_d.run(fixture, pricingConsole=PRICING)
    assert digest_of(output)["closing"] is None and {"code": "upgrade_invalid"} in output["withheld"]


def test_plan_setting_review_when_under_half_scorable(harness_d: Harness) -> None:
    fixture = with_upgrade()
    data = fixture["toolResults"]["ledger.read"]["data"]
    data["results"] = [r for r in data["results"] if r["goalId"] == "goal_reviews"]
    output = harness_d.run(fixture, pricingConsole=PRICING)
    assert [proposal["kind"] for proposal in output["proposals"]] == ["DIGEST"]
    digest = digest_of(output)
    assert digest["part"] == "PLAN_SETTING_REVIEW" and digest["closing"] is None and digest["alternatives"] == []
    assert {line["state"] for line in digest["lines"]} == {"RECONFIRM"}
    assert {line["goalId"] for line in digest["lines"]} == {"goal_enq", "goal_reviews", "goal_posts"}
    assert output["ownerMessage"]["ask"]["code"] == "ask.reconfirm_goals"
    assert len(harness_d.steps) == 1


def test_week_12_replay_reads_no_result_as_not_enough_data_and_learns_from_the_miss(harness_d: Harness) -> None:
    output = harness_d.run(load(WEEK_12))
    assert harness_d.tools()[0] == "ledger.read"
    states = {line["goalId"]: line["state"] for line in digest_of(output)["lines"] if line["goalId"]}
    assert states == {"goal_enq": "OUT_OF_RANGE", "goal_reviews": "IN_RANGE", "goal_posts": "NOT_ENOUGH_DATA"}
    assert "no movement" not in json.dumps(output).lower()
    assert [proposal["kind"] for proposal in output["proposals"]] == ["PREDICTION", "DIGEST", "FINDING", "FINDING", "LESSON"]
    lesson = output["proposals"][-1]["payload"]
    assert lesson["gotWrong"] == "too_low" and lesson["reconciliationId"] == "rec_enq"
    assert lesson["confidence"] == {"before": "medium", "after": "low"}
    assert "18 to 26" in lesson["text"] and "31" in lesson["text"]


def test_week_12_model_cannot_say_no_movement_about_a_goal_without_a_result(harness_d: Harness) -> None:
    fixture = load(WEEK_12)
    model_json(fixture)["lines"] = [{"text": "There was no movement on posting.", "evidenceIds": ["goal_posts"]}]
    output = harness_d.run(fixture)
    assert {"code": "movement_unproven"} in output["withheld"]
    assert "no movement" not in json.dumps(output["proposals"]).lower()


def test_week_13_replay_lists_the_dropped_goal_with_its_reason(harness_d: Harness) -> None:
    output = harness_d.run(load(WEEK_13))
    goals = [proposal for proposal in output["proposals"] if proposal["kind"] == "GOAL"]
    assert len(goals) == 4
    dropped = [goal["payload"] for goal in goals if goal["payload"]["carry"] == "DROP_PROPOSED"]
    assert len(dropped) == 1 and dropped[0]["goalId"] == "goal_flyers" and dropped[0]["reason"].startswith("Flyers brought")
    assert {goal["payload"]["goalId"] for goal in goals if goal["payload"]["goalId"]} == {
        "goal_enq",
        "goal_reviews",
        "goal_flyers",
    }
    assert all(
        goal["payload"]["needsOwnerApproval"] is True and goal["payload"]["authorityState"] == "PROPOSED" for goal in goals
    )
    assert digest_of(output)["part"] == "PLAN"
    # A goal never silently omitted: with no reason from the model the drop still carries one.
    fixture = load(WEEK_13)
    del model_json(fixture)["drop"]
    output = harness_d.run(fixture)
    dropped = [p["payload"] for p in output["proposals"] if p["kind"] == "GOAL" and p["payload"]["carry"] == "DROP_PROPOSED"]
    assert [goal["reason"] for goal in dropped] == ["not_carried_forward"]


def test_week_13_goal_with_too_little_data_is_carried_forward(harness_d: Harness) -> None:
    fixture = load(WEEK_13)
    fixture["toolResults"]["context.read"]["data"]["goals"].append(
        {"id": "goal_posts", "title": "Post every week", "metric": "posts_per_week", "state": "ACTIVE", "startedAt": "2026-09-01"}
    )
    output = harness_d.run(fixture)
    carried = [p["payload"] for p in output["proposals"] if p["kind"] == "GOAL" and p["payload"]["carry"] == "CARRY_FORWARD"]
    assert [(goal["goalId"], goal["reason"]) for goal in carried] == [("goal_posts", "not_enough_data")]


def test_too_little_data_replay_is_not_ready(harness_d: Harness) -> None:
    fixture = load(TOO_LITTLE)
    output = harness_d.run(fixture)
    assert output["status"] == "NOT_READY" and output["proposals"] == [] and harness_d.requests == []
    assert output["ownerMessage"]["unknown"][0] == {"code": "not_ready.reason", "params": {"reason": "quarter_not_complete"}}
    output = harness_d.run_payload(
        SKILL_ID, {**fixture["payload"], "operation": PROPOSE, "reviewAccepted": True}, fixture["toolResults"]
    )
    assert output["status"] == "NOT_READY" and output["proposals"] == [] and harness_d.requests == []
    # The score route saying not enough data after a full quarter is not ready either.
    full = load(WEEK_12)
    full["toolResults"]["ledger.read"] = copy.deepcopy(fixture["toolResults"]["ledger.read"])
    output = harness_d.run(full)
    assert output["status"] == "NOT_READY" and output["proposals"] == []
    assert output["ownerMessage"]["unknown"][0]["params"] == {"reason": "ledger_thin"}


def test_review_not_accepted_is_not_ready(harness_d: Harness) -> None:
    output = harness_d.run(load(WEEK_13), reviewAccepted=False)
    assert output["status"] == "NOT_READY" and output["proposals"] == [] and harness_d.requests == []
    assert output["ownerMessage"]["ask"]["code"] == "ask.accept_review"


def test_ninety_day_quarter_and_sixty_day_result_gates(harness_d: Harness) -> None:
    assert harness_d.run(load(WEEK_12), baselineDate="2026-09-07")["status"] == "NOT_READY"
    assert harness_d.run(load(WEEK_12), baselineDate="2026-09-06")["status"] == "COMPLETE"
    fixture = load(WEEK_12)
    next(r for r in fixture["toolResults"]["ledger.read"]["data"]["results"] if r["id"] == "res_rev_1")["observedAt"] = (
        "2026-10-06"
    )
    assert digest_of(harness_d.run(fixture))["part"] == "REVIEW"
    next(r for r in fixture["toolResults"]["ledger.read"]["data"]["results"] if r["id"] == "res_rev_1")["observedAt"] = (
        "2026-10-07"
    )
    assert digest_of(harness_d.run(fixture))["part"] == "PLAN_SETTING_REVIEW"
