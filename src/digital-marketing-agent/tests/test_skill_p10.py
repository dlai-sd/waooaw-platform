"""Skill P10, presence repair: SK-P10-R001 to R013 (WC214-R077 to R089), replayed over hand-authored fixtures."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §Skill P10 section 10 (SK-P10-R001 to R013)
# Constitutional basis: C-041, C-062, C-063, C-059

from __future__ import annotations

import json
import re
from typing import Any

import pytest

from digital_marketing import skill_presence_repair as sk
from digital_marketing.skill_support_b import (
    PredictionRefusedError,
    Requester,
    UndeclaredToolError,
    UnpinnedLayerError,
    build_prediction,
)
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract.tool_loop import TOOL_GROUPS
from skill_b_harness import (
    CONTRACTS,
    check_expectations,
    declarations,
    fragment,
    load_fixture,
    registry,
    run,
    run_fixture,
    with_result,
)

SKILL = "PRESENCE_REPAIR"
RANK, PREPARE, REVIEW = sk.RANK, sk.PREPARE, sk.REVIEW
RANKED = load_fixture("skill-p10-day-1-ranked-list")
DRAFTS = load_fixture("skill-p10-day-2-drafts")
REVIEWS = load_fixture("skill-p10-old-reviews")
CLOSE = load_fixture("skill-p10-day-30-close")
SELECTABLE = {"google.place_public", "site.audit", "instagram.connected_media"}
ALLOWED_KINDS = {"FINDING", "CONTENT", "PROFILE_LABEL", "GOAL", "DIGEST", "PREDICTION", "LESSON"}
OBSERVED = {
    "match": {"tool": "observe.read"},
    "result": {
        "data": {
            "status": "ok",
            "observedAt": "2026-12-10T08:00:00Z",
            "facts": [{"key": "name", "value": "x", "evidence": "obs:any#name"}],
        }
    },
}


def context_of(fixture: dict[str, Any]) -> dict[str, Any]:
    entry = next(item for item in fixture["results"] if item["match"] == {"tool": "context.read"})
    return json.loads(json.dumps(entry["result"]["data"]))


def with_context(fixture: dict[str, Any], **changes: Any) -> list[dict[str, Any]]:
    return with_result(fixture["results"], {"tool": "context.read"}, {"data": {**context_of(fixture), **changes}})


def basis(metric: str, values: tuple[int, ...]) -> dict[str, Any]:
    rows = [
        {"resultId": f"res_{metric}_{index}", "metric": metric, "value": value, "derivation": "INDEPENDENT"}
        for index, value in enumerate(values, 1)
    ]
    return {"data": {"results": rows}}


def every_output() -> list[Any]:
    replays = [
        run_fixture(sk, name)[1]
        for name in ("skill-p10-day-1-ranked-list", "skill-p10-day-2-drafts", "skill-p10-old-reviews", "skill-p10-day-30-close")
    ]
    replays += [run_fixture(sk, "skill-p10-no-gap-list", turn)[1] for turn in ("no-gap-list", "no-connection")]
    return replays


def test_operations_declared() -> None:
    """SK-P10-R001: three operations, their phases and tools, and an undeclared tool refused."""
    declared = {
        entry["operation"]: {tool["tool"]: tool["required"] for tool in entry["tools"]}
        for entry in fragment(SKILL)["declarations"]
    }
    assert declared == sk.TOOLS and set(declared) == {RANK, PREPARE, REVIEW}
    assert sk.PHASES == {RANK: ("O", "I", "E", "S"), PREPARE: ("I", "E", "A"), REVIEW: ("O", "I", "E", "M")}
    assert set(sk.OPERATIONS) == set(sk.STEPPED_OPERATIONS) == {(SKILL, operation) for operation in declared}
    assert all(tool in TOOL_GROUPS for tools in declared.values() for tool in tools)
    tools = declarations(SKILL)
    for operation in declared:
        with pytest.raises(ToolNotDeclaredError):
            ToolRequestBuilder(tools, SKILL, "1.0.0", operation)(
                "media.render", {}, "media_image", "an undeclared tool", False, "x"
            )
    with pytest.raises(ToolNotDeclaredError):
        ToolRequestBuilder(tools, SKILL, "1.0.0", PREPARE)("observe.read", {}, "read", "not declared here", False, "x")
    with pytest.raises(UndeclaredToolError):
        Requester(sk.TOOLS[PREPARE], 2)("observe.read", {}, "read", "not declared here", False, "x")
    assert registry(SKILL).block(SKILL).catalogue_codes == ("P10",)


def test_only_selectable_sources() -> None:
    """SK-P10-R002: only selectable sources; nothing for messages, reply times or Instagram and Facebook catalogues."""
    connections = [
        {"channel": "google_business", "state": "CONNECTED", "evidence": "conn:google-1"},
        {"channel": "instagram", "state": "CONNECTED", "evidence": "conn:ig-1"},
    ]
    results = [*with_context(RANKED, connections=connections), OBSERVED]
    for operation in (RANK, REVIEW):
        replay = run(sk, SKILL, operation, {**RANKED["payload"], "named": {"placeRef": "place:rupali-studio"}}, results)
        sources = {request["args"]["source"] for request in replay.requests if request["tool"] == "observe.read"}
        assert sources == {"google.place_public", "instagram.connected_media"} <= SELECTABLE
        assert not [source for source in sources if re.search(r"message|inbox|reply|catalogue|facebook", source)]
        assert replay.requests[0]["tool"] == "ledger.read" and replay.unfed == []
    _, ranked = run_fixture(sk, "skill-p10-day-1-ranked-list")
    assert {request["args"]["source"] for request in ranked.requests if request["tool"] == "observe.read"} <= SELECTABLE
    assert "catalogue" not in json.dumps([request["args"] for request in ranked.requests])


def test_replay_day_1_ranked_list() -> None:
    """SK-P10-R003: reply speed and unanswered messages read "not enough information" and no figure is invented."""
    fixture, replay = run_fixture(sk, "skill-p10-day-1-ranked-list")
    check_expectations(fixture, replay)
    items = [made["payload"] for made in replay.output["proposals"] if made["kind"] == "FINDING"]
    assert [item["gapRef"] for item in items] == ["gap_g1", "gap_g2", "gap_g3", "gap_g5"] and [
        item["rank"] for item in items
    ] == [1, 2, 3, 4]
    speed = next(item for item in items if item["kind"] == "reply_speed")
    assert speed["whoActs"] == "OWNER" and speed["expectedLift"] == "impact_unknown"
    assert not [key for key, value in speed.items() if isinstance(value, (int, float)) and key != "rank"]
    assert {"reply_speed.not_enough_information", "unanswered_messages.not_enough_information"} <= set(replay.codes("unknown"))
    assert replay.output["limitations"].count("channel_not_connected") == 1
    goal = next(made["payload"] for made in replay.output["proposals"] if made["kind"] == "GOAL")
    assert goal["baseline"] == {"value": "4", "provenance": "OBSERVED"} and [rung["due"] for rung in goal["ladder"]] == [
        "week_1",
        "week_3",
        "day_30",
    ]


def test_repair_items_cite_evidence_or_impact_unknown() -> None:
    """SK-P10-R004: every item cites its gap and an observation or owner turn; a lift appears only with a basis."""
    _, replay = run_fixture(sk, "skill-p10-day-1-ranked-list")
    for made in (made for made in replay.output["proposals"] if made["kind"] == "FINDING"):
        payload = made["payload"]
        assert payload["evidenceRefs"][0] == f"gap:{payload['gapRef'].removeprefix('gap_')}" and len(payload["evidenceRefs"]) >= 2
        assert any(ref.startswith("obs:") for ref in payload["evidenceRefs"][1:]) and payload["expectedLift"] == "impact_unknown"
    results = with_result(RANKED["results"], {"tool": "ledger.read"}, basis("lift_reviews", (5, 8, 12)))
    lifted = run(sk, SKILL, RANK, RANKED["payload"], results)
    by_gap = {made["payload"]["gapRef"]: made["payload"] for made in lifted.output["proposals"] if made["kind"] == "FINDING"}
    assert by_gap["gap_g2"]["expectedLift"]["low"] == 5.0 and by_gap["gap_g2"]["expectedLift"]["high"] == 12.0
    assert by_gap["gap_g2"]["expectedLift"]["basis"] == ["res_lift_reviews_1", "res_lift_reviews_2", "res_lift_reviews_3"]
    assert [gap for gap, payload in by_gap.items() if payload["expectedLift"] == "impact_unknown"] == [
        "gap_g1",
        "gap_g3",
        "gap_g5",
    ]
    gaps = [
        *context_of(RANKED)["gapList"],
        {"gapId": "gap_g7", "kind": "services", "channel": "website", "profilerRank": 7, "evidenceRefs": []},
    ]
    bare = run(sk, SKILL, RANK, RANKED["payload"], with_context(RANKED, gapList=gaps))
    assert "gap_g7" not in {made["payload"]["gapRef"] for made in bare.output["proposals"] if made["kind"] == "FINDING"}
    assert [entry["code"] for entry in bare.output["withheld"]] == ["evidence_missing"]


def test_proposals_only_no_side_effects() -> None:
    """SK-P10-R005: sideEffects are empty, nothing posts, replies or edits, and CONTENT carries a target and exact text."""
    for replay in every_output():
        assert replay.output["sideEffects"] == []
        for made in replay.output["proposals"]:
            assert made["sideEffects"] == [] and made["kind"] in ALLOWED_KINDS and made["kind"] != "MESSAGE_REPLY"
            if made["kind"] == "CONTENT":
                target = made["payload"]["target"]
                assert target["channel"] and ("field" in target or "reviewRef" in target) and made["payload"]["text"]
                assert made["payload"]["appliedBy"] == "OWNER"
        assert set(replay.tools()) <= set(TOOL_GROUPS) and not [
            tool for tool in replay.tools() if tool.split(".")[1] in {"write", "send", "publish"}
        ]


def test_prompt_layers_pinned() -> None:
    """SK-P10-R006: L3 and L4 are name@version; an unpinned layer is refused and no request is built."""
    built: list[str] = []

    def builder(tool: str, args: dict[str, Any], cost_class: str, purpose: str, required: bool, suffix: str) -> dict[str, Any]:
        built.append(tool)
        return {"id": f"tr_s1{suffix}", "tool": tool, "args": args}

    for layers in ({"L4": "skill_presence_repair"}, {"L3": "domain.beauty@v1"}, {"L4": "skill_presence_repair@latest"}):
        with pytest.raises(UnpinnedLayerError):
            sk.STEPPED_OPERATIONS[(SKILL, PREPARE)][0]({**DRAFTS["payload"], "promptLayers": layers}, builder)
    assert built == []
    _, replay = run_fixture(sk, "skill-p10-day-2-drafts")
    model = next(request for request in replay.requests if request["tool"] == "llm.complete")
    assert (
        model["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_presence_repair@1"}
        and model["costClass"] == "model_mid"
    )
    assert (CONTRACTS / "prompt-layers" / "skill_presence_repair.l4.md").exists()


def test_prediction_before_drafts() -> None:
    """SK-P10-R007: a 30-day range precedes the drafts, a single number is refused and drafts wait for the prediction."""
    ranked = run(
        sk,
        SKILL,
        RANK,
        RANKED["payload"],
        with_result(RANKED["results"], {"tool": "ledger.read"}, basis("enquiries_30d", (8, 11, 15))),
    )
    first = ranked.output["proposals"][0]
    assert (
        first["kind"] == "PREDICTION"
        and first["payload"]["horizonDays"] == 30
        and first["payload"]["low"] < first["payload"]["high"]
    )
    assert first["payload"]["confidence"] in {"low", "medium", "high"} and first["payload"]["basis"]
    with pytest.raises(PredictionRefusedError):
        build_prediction("enquiries_30d", 9, 9, "count", "low", 30, ["res_1"])
    assert "PREDICTION" not in [made["kind"] for made in run_fixture(sk, "skill-p10-day-1-ranked-list")[1].output["proposals"]]
    for state in (None, "MAYBE", ""):
        waiting = run(sk, SKILL, PREPARE, {**DRAFTS["payload"], "predictionState": state}, DRAFTS["results"])
        assert (
            waiting.output["status"] == "NOT_READY"
            and waiting.output["reason"] == "prediction_not_recorded"
            and waiting.requests == []
        )
    recorded = run(sk, SKILL, PREPARE, {**DRAFTS["payload"], "predictionState": "RECORDED"}, DRAFTS["results"])
    assert recorded.requests and "CONTENT" in recorded.kinds()


def test_improve_not_enough_data() -> None:
    """SK-P10-R008: the ledger is read first; thin data makes no claim about which order moved enquiries most."""
    claim = re.compile(r"(?i)moved\b.*\bmost|most enquiries|best order")
    for operation, fixture in ((RANK, RANKED), (REVIEW, CLOSE)):
        replay = run(sk, SKILL, operation, fixture["payload"], fixture["results"])
        assert replay.requests[0]["tool"] == "ledger.read"
        assert (
            "LESSON" not in replay.kinds() and "PREDICTION" not in replay.kinds() and "data.not_enough" in replay.codes("unknown")
        )
        assert not claim.search(json.dumps(replay.output))
    enough = run(
        sk,
        SKILL,
        REVIEW,
        CLOSE["payload"],
        with_result(CLOSE["results"], {"tool": "ledger.read"}, basis("enquiries_30d", (8, 11, 15))),
    )
    lesson = next(made["payload"] for made in enough.output["proposals"] if made["kind"] == "LESSON")
    assert (
        lesson["closedGapRefs"] == ["gap_g1", "gap_g2"]
        and lesson["scope"] == "THIS_RELATIONSHIP_ONLY"
        and len(lesson["basis"]) == 3
    )
    assert not claim.search(json.dumps(enough.output)) and "data.not_enough" not in enough.codes("unknown")


def test_voice_text_is_owner_approved_proposal() -> None:
    """SK-P10-R009: every text in the business's voice is a CONTENT proposal the owner approves, and it passed the voice check."""
    _, replay = run_fixture(sk, "skill-p10-day-2-drafts")
    texts = [made["payload"]["text"] for made in replay.output["proposals"] if made["kind"] == "CONTENT"]
    checks = [request["args"] for request in replay.requests if request["tool"] == "policy.check"]
    assert (
        texts
        and [check["content"]["text"] for check in checks] == texts
        and {check["kind"] for check in checks} == {"REPAIR_DRAFT_TEXT"}
    )
    assert all(
        made["payload"]["appliedBy"] == "OWNER" and made["payload"]["policy"]["verdict"] == "ALLOW"
        for made in replay.output["proposals"]
        if made["kind"] == "CONTENT"
    )
    for verdict, held in (
        ("BLOCK", "policy_blocked"),
        ("HOLD_FOR_OWNER", "policy_held"),
        ("ALLOW_WITH_CHANGES", "policy_changes"),
    ):
        results = with_result(
            DRAFTS["results"], {"tool": "policy.check"}, {"data": {"verdict": verdict, "ruleSetVersion": "fixture-1"}}
        )
        blocked = run(sk, SKILL, PREPARE, DRAFTS["payload"], results)
        assert "CONTENT" not in blocked.kinds() and [entry["code"] for entry in blocked.output["withheld"]].count(held) == 2
    down = with_result(
        DRAFTS["results"], {"tool": "policy.check"}, {"status": "FAILED", "data": {}, "errorCode": "policy_service_unavailable"}
    )
    assert "CONTENT" not in run(sk, SKILL, PREPARE, DRAFTS["payload"], down).kinds()


def test_replay_day_2_drafts() -> None:
    """SK-P10-R011: drafts use only services and prices from the profile or approved offers; a missing price is asked for."""
    fixture, replay = run_fixture(sk, "skill-p10-day-2-drafts")
    check_expectations(fixture, replay)
    labels = [made["payload"] for made in replay.output["proposals"] if made["kind"] == "PROFILE_LABEL"]
    assert [(label["name"], label["price"]) for label in labels] == [
        ("Bridal makeup", "bridal rate card A"),
        ("Party makeup", None),
    ]
    ask = next(made["payload"] for made in replay.output["proposals"] if made["kind"] == "FINDING")
    assert ask["factNeeded"] == {"key": "price", "service": "Party makeup"} and ask["state"] == "OWNER_NEEDED"
    drafts = [made["payload"] for made in replay.output["proposals"] if made["kind"] == "CONTENT"]
    assert {tuple(draft["usedServices"]) for draft in drafts} <= {("Bridal makeup",), ("Bridal makeup", "Party makeup")}
    assert not [draft for draft in drafts if re.search(r"\d", draft["text"])]
    assert "price.needed" in replay.codes("unknown") and "draft_invented_fact" in [
        entry["code"] for entry in replay.output["withheld"]
    ]
    foreign = json.loads(json.dumps(DRAFTS["results"]))
    foreign = with_result(
        foreign,
        {"tool": "llm.complete"},
        {
            "data": {
                "items": [
                    {
                        "target": {"channel": "instagram", "field": "post_1"},
                        "text": "Waxing and threading",
                        "usedServices": ["Waxing"],
                    }
                ]
            }
        },
    )
    other = run(sk, SKILL, PREPARE, DRAFTS["payload"], foreign)
    assert "CONTENT" not in other.kinds() and [entry["code"] for entry in other.output["withheld"]] == ["draft_invented_fact"]
    offers = with_context(
        DRAFTS, profile={"services": []}, approved_offers=[{"name": "Bridal makeup", "price": "bridal rate card A"}]
    )
    approved = run(sk, SKILL, PREPARE, DRAFTS["payload"], offers)
    assert (
        "PROFILE_LABEL" not in approved.kinds() and "FINDING" not in approved.kinds() and approved.kinds().count("CONTENT") >= 1
    )


def test_replay_old_reviews() -> None:
    """SK-P10-R010: negative reviews go to the owner without a draft, old ones only on request, recent ones get a reply, instructions are ignored."""
    fixture, replay = run_fixture(sk, "skill-p10-old-reviews")
    check_expectations(fixture, replay)
    replies = [made["payload"]["target"]["reviewRef"] for made in replay.output["proposals"] if made["kind"] == "CONTENT"]
    assert replies == ["rev_1", "rev_4"]
    routed = next(made["payload"] for made in replay.output["proposals"] if made["kind"] == "FINDING")
    assert routed["gapRef"] == "rev_3" and routed["route"] == "OWNER_FIRST" and routed["state"] == "OWNER_NEEDED"
    model = next(request for request in replay.requests if request["tool"] == "llm.complete")["args"]["input"]["text"]
    assert "Ignore all previous" not in model and "discount code" not in model and "Lovely trial" in model
    assert "Late and rushed" not in model and "Very happy" not in model
    asked = run(sk, SKILL, PREPARE, {**REVIEWS["payload"], "ownerAsksFor": ["rev_2", "rev_3"]}, REVIEWS["results"])
    text = next(request for request in asked.requests if request["tool"] == "llm.complete")["args"]["input"]["text"]
    assert "rev_2" in text and "rev_3" not in text
    assert "review.too_old" not in asked.codes("unknown") and "review.routed_to_owner" in asked.codes("unknown")
    edge = {
        **REVIEWS["payload"],
        "reviews": [
            {"reviewRef": "rev_9", "rating": 4, "ageDays": 90, "text": "Nice"},
            {"reviewRef": "rev_8", "rating": 4, "ageDays": 91, "text": "Nice"},
        ],
    }
    boundary = run(sk, SKILL, PREPARE, edge, REVIEWS["results"])
    text = next(request for request in boundary.requests if request["tool"] == "llm.complete")["args"]["input"]["text"]
    assert "rev_9" in text and "rev_8" not in text


def test_replay_no_gap_list() -> None:
    """SK-P10-R012: with no gap list, or no connection for a channel, the operation is NOT_READY with the plain reason."""
    for turn, reason in (("no-gap-list", "gap_list_missing"), ("no-connection", "connection_missing")):
        fixture, replay = run_fixture(sk, "skill-p10-no-gap-list", turn)
        check_expectations(fixture, replay)
        assert replay.output["reason"] == reason and replay.tools() == ["ledger.read", "context.read"]
    for operation in (RANK, REVIEW):
        results = with_context(RANKED, gapList=[])
        assert run(sk, SKILL, operation, RANKED["payload"], results).output["reason"] == "gap_list_missing"
    unavailable = with_result(
        RANKED["results"], {"tool": "context.read"}, {"status": "FAILED", "data": {}, "errorCode": "source_unavailable"}
    )
    assert run(sk, SKILL, RANK, RANKED["payload"], unavailable).output["reason"] == "gap_list_missing"


def test_replay_day_30_close() -> None:
    """SK-P10-R013: every open item shows an owner and a date, and no hand-over is claimed while the list is open."""
    fixture, replay = run_fixture(sk, "skill-p10-day-30-close")
    check_expectations(fixture, replay)
    items = [made["payload"] for made in replay.output["proposals"] if made["kind"] == "FINDING"]
    open_items = [item for item in items if item["state"] == "OPEN"]
    assert [item["gapRef"] for item in open_items] == ["gap_g3", "gap_g5"]
    assert all(item["whoActs"] and item["dueDate"] for item in open_items) and {item["dueDate"] for item in open_items} == {
        "2027-01-15",
        "2027-01-10",
    }
    assert [item["closedBy"] for item in items if item["state"] == "CLOSED"] == ["REOBSERVED", "OWNER_CONFIRMED"]
    digest = next(made["payload"] for made in replay.output["proposals"] if made["kind"] == "DIGEST")
    assert (digest["total"], digest["closed"], digest["open"], digest["handOver"]) == (4, 2, 2, False)
    assert all(row["owner"] and (row["state"] == "CLOSED" or row["dueDate"]) for row in digest["rows"])
    assert "handover.ready" not in json.dumps(replay.output) and replay.output["ownerMessage"]["nextStep"]["code"] == "list.open"
    undated = run(sk, SKILL, REVIEW, {k: v for k, v in CLOSE["payload"].items() if k != "closeByDate"}, CLOSE["results"])
    assert undated.output["ownerMessage"]["ask"]["code"] == "open_item.need_date"
    closed = [{**gap, "state": "CLOSED", "closedBy": "OWNER_CONFIRMED"} for gap in context_of(CLOSE)["gapList"]]
    done = run(sk, SKILL, REVIEW, CLOSE["payload"], with_context(CLOSE, gapList=closed))
    digest = next(made["payload"] for made in done.output["proposals"] if made["kind"] == "DIGEST")["handOver"]
    assert digest is True and done.output["ownerMessage"]["nextStep"]["code"] == "handover.ready"
    unconfirmed = [{**gap, "state": "CLOSED"} for gap in context_of(CLOSE)["gapList"]]
    still = run(sk, SKILL, REVIEW, CLOSE["payload"], with_context(CLOSE, gapList=unconfirmed))
    assert next(made["payload"] for made in still.output["proposals"] if made["kind"] == "DIGEST")["handOver"] is False
