"""Skill P9, presence builder: SK-P9-R001 to R016 (WC214-R061 to R076), replayed over hand-authored fixtures."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §Skill P9 section 10 (SK-P9-R001 to R016)
# Constitutional basis: C-041, C-062, C-063, C-059

from __future__ import annotations

import json
import re
from typing import Any

import pytest

from digital_marketing import skill_presence_builder as sk
from digital_marketing.skills import SkillInputDenied
from digital_marketing.skill_support_b import CredentialInArgsError, Requester, UndeclaredToolError, UnpinnedLayerError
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

SKILL = "PRESENCE_BUILDER"
PLAN, KIT, GUIDE = sk.PLAN, sk.KIT, sk.GUIDE
DAY0 = load_fixture("skill-p9-day-0-no-accounts")
DAY1 = load_fixture("skill-p9-day-1-kit")
SIGNUP = load_fixture("skill-p9-guide-signup")
ALLOWED_KINDS = {"FINDING", "CONTENT", "PROFILE_LABEL", "GOAL", "PREDICTION", "LESSON"}
DECIDED_LINE = "I prepare everything and guide you; you create the account and press Allow"
PROMISE = re.compile(
    r"(?i)\b(i|we)\b[^.]{0,20}\b(will|can|'ll|have|already)\b[^.]{0,20}\b(create|created|open|opened|set up|register|hold)\b[^.]{0,30}\baccount"
    r"|done for you|automatic(ally)? (creat|open|set up)"
)
NAMED = {"placeRef": "place:rupali-studio", "siteRef": "site:rupali-studio", "youtubeRef": "channel:rupali-studio"}
OBSERVED = {
    "match": {"tool": "observe.read"},
    "result": {
        "data": {
            "status": "ok",
            "observedAt": "2026-12-10T08:00:00Z",
            "facts": [{"key": "name", "value": "x", "evidence": "obs:place#name"}],
        }
    },
}


def strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for child in [*value.keys(), *value.values()] for text in strings(child)]
    if isinstance(value, list):
        return [text for child in value for text in strings(child)]
    return []


def every_output() -> list[Any]:
    """The result of every scenario of this skill: each fixture and each turn."""
    replays = [run_fixture(sk, "skill-p9-day-0-no-accounts")[1], run_fixture(sk, "skill-p9-day-1-kit")[1]]
    replays += [run_fixture(sk, "skill-p9-guide-signup", turn["name"])[1] for turn in SIGNUP["turns"]]
    replays += [run_fixture(sk, "skill-p9-owner-asks-to-create", name)[1] for name in ("kit", "plan", "guide")]
    return replays


def kit_results(**changes: Any) -> list[dict[str, Any]]:
    results = json.loads(json.dumps(DAY1["results"]))
    for name, result in changes.items():
        results = with_result(results, {"tool": name.replace("_", ".")}, result)
    return results


def test_operations_declared() -> None:
    """SK-P9-R001: three operations, their phases and tools, and an undeclared tool refused."""
    declared = {
        entry["operation"]: {tool["tool"]: tool["required"] for tool in entry["tools"]}
        for entry in fragment(SKILL)["declarations"]
    }
    assert declared == sk.TOOLS and set(declared) == {PLAN, KIT, GUIDE}
    assert sk.PHASES == {PLAN: ("O", "I", "E", "S", "A"), KIT: ("I", "E", "A"), GUIDE: ("O", "I", "E", "A", "M")}
    assert set(sk.OPERATIONS) == set(sk.STEPPED_OPERATIONS) == {(SKILL, operation) for operation in declared}
    assert all(tool in TOOL_GROUPS for tools in declared.values() for tool in tools)
    tools = declarations(SKILL)
    for operation in declared:
        with pytest.raises(ToolNotDeclaredError):
            ToolRequestBuilder(tools, SKILL, "1.0.0", operation)(
                "media.render", {}, "media_image", "an undeclared tool", False, "x"
            )
    with pytest.raises(ToolNotDeclaredError):
        ToolRequestBuilder(tools, SKILL, "1.0.0", KIT)("observe.read", {}, "read", "not declared here", False, "x")
    with pytest.raises(UndeclaredToolError):
        Requester(sk.TOOLS[KIT], 2)("observe.read", {}, "read", "not declared here", False, "x")
    assert registry(SKILL).block(SKILL).catalogue_codes == ("P9",)


def test_replay_day_0_no_accounts() -> None:
    """SK-P9-R002: only selectable sources, only for a target the owner named; handle availability and competitors are never requested."""
    fixture, replay = run_fixture(sk, "skill-p9-day-0-no-accounts")
    check_expectations(fixture, replay)
    assert replay.tools() == ["ledger.read", "context.read", "llm.complete"]
    steps = [made["payload"]["step"] for made in replay.output["proposals"] if made["kind"] == "FINDING"]
    assert steps == ["create_account"] * 3
    goal = next(made["payload"] for made in replay.output["proposals"] if made["kind"] == "GOAL")
    assert (
        goal["baseline"] == {"value": "none", "provenance": "OWNER_SAID"}
        and goal["source"] == "OWNER_SAID"
        and [rung["due"] for rung in goal["ladder"]] == ["day_2", "day_5", "day_7"]
    )
    named = run(sk, SKILL, PLAN, {**DAY0["payload"], "named": NAMED}, [*DAY0["results"], OBSERVED])
    reads = [request["args"] for request in named.requests if request["tool"] == "observe.read"]
    assert {read["source"] for read in reads} == {"google.place_public", "site.audit", "youtube.public"}
    assert {read["purpose"] for read in reads} == {"set_up_health"} and len(reads) == 3
    assert not [read for read in reads if read["source"] in {"handle.availability", "competitor.public"}]
    adult = [
        {"key": "adult_account_holder", "value": True, "provenance": "CONFIRMED"},
        *DAY0["results"][1]["result"]["data"]["facts"],
    ]
    results = with_result(DAY0["results"], {"tool": "context.read"}, {"data": {"facts": adult, "connections": []}})
    agreed = run(sk, SKILL, PLAN, DAY0["payload"], results)
    assert agreed.output["ownerMessage"]["ask"]["code"] == "plan.agree"


def test_replay_guide_signup() -> None:
    """SK-P9-R003, R012 and R016: a taken handle goes back with three options and is never called free; a code request stays with the owner."""
    for turn in SIGNUP["turns"]:
        fixture, replay = run_fixture(sk, "skill-p9-guide-signup", turn["name"])
        check_expectations(fixture, replay)
    _, taken = run_fixture(sk, "skill-p9-guide-signup", "handle-taken")
    options = taken.output["ownerMessage"]["options"]
    assert [entry["params"]["handle"] for entry in options] == ["rupalibridalpune", "rupali.makeup.pune", "rupali.brides"]
    assert taken.output["ownerMessage"]["nextStep"]["params"] == {"handle": "rupalibridalpune"}
    assert not re.search(r"free|available|taken_ok", json.dumps(taken.output["ownerMessage"]).lower())
    lesson = next(made["payload"] for made in taken.output["proposals"] if made["kind"] == "LESSON")
    assert lesson["scope"] == "THIS_RELATIONSHIP_ONLY" and lesson["basis"] == ["turn:turn_t1"]
    short = json.loads(json.dumps(SIGNUP["turns"][0]["payload"]))
    short["ownerTurn"]["candidates"] = ["rupali.bridal", "rupalibridalpune"]
    fewer = run(sk, SKILL, GUIDE, short, SIGNUP["results"])
    assert (
        fewer.output["ownerMessage"]["ask"]["code"] == "handle.need_more_candidates"
        and fewer.output["ownerMessage"]["options"] == []
    )
    _, verification = run_fixture(sk, "skill-p9-guide-signup", "verification-code")
    assert verification.output["ownerMessage"]["ask"] is None
    assert verification.output["ownerMessage"]["nextStep"] == {
        "code": "setup.you_do_this_step",
        "params": {"channel": "instagram"},
    }
    for bad in ({"id": "", "event": "STUCK"}, {"id": "t9", "event": "SEND_ME_THE_CODE"}, "text"):
        with pytest.raises(SkillInputDenied):
            sk.STEPPED_OPERATIONS[(SKILL, GUIDE)][0](
                {"ownerTurn": bad}, lambda *args: {"id": "tr_s1x", "tool": args[0], "args": args[1]}
            )
    connected = with_result(
        SIGNUP["results"],
        {"tool": "context.read"},
        {"data": {"connections": [{"channel": "facebook", "state": "CONNECTED", "evidence": "conn:fb-1"}]}},
    )
    pressed = run(sk, SKILL, GUIDE, {"ownerTurn": {"id": "t5", "event": "PRESSED_ALLOW", "channel": "facebook"}}, connected)
    step = next(made["payload"] for made in pressed.output["proposals"])
    assert step["state"] == "DONE" and step["evidenceRefs"] == ["conn:fb-1"] and step["provenance"] == "OBSERVED"
    assert "channel.connected" in pressed.codes("observed") and "channel.not_connected" in pressed.codes("unknown")
    waiting = run(sk, SKILL, GUIDE, {"ownerTurn": {"id": "t6", "event": "PRESSED_ALLOW", "channel": "instagram"}}, connected)
    assert waiting.output["proposals"][0]["payload"]["state"] == "DOING" and "connection.waiting_for_allow" in waiting.codes(
        "unknown"
    )


def test_replay_owner_asks_to_create() -> None:
    """SK-P9-R013: a plain refusal that offers guidance; the kit is NOT_READY until the plan is agreed."""
    for name in ("kit", "plan", "guide"):
        fixture, replay = run_fixture(sk, "skill-p9-owner-asks-to-create", name)
        check_expectations(fixture, replay)
    waiting = run(sk, SKILL, KIT, {"planAgreed": False}, [])
    assert waiting.output["status"] == "NOT_READY" and waiting.output["reason"] == "plan_not_agreed" and waiting.requests == []
    agreed = run(sk, SKILL, KIT, DAY1["payload"], DAY1["results"])
    assert agreed.requests and agreed.output["status"] == "PARTIAL"


def test_replay_day_1_kit() -> None:
    """SK-P9-R014: the kit is policy checked text, pictures are a later step and an invented number is withheld."""
    fixture, replay = run_fixture(sk, "skill-p9-day-1-kit")
    check_expectations(fixture, replay)
    checks = [request["args"]["content"]["text"] for request in replay.requests if request["tool"] == "policy.check"]
    texts = [made["payload"]["text"] for made in replay.output["proposals"]]
    assert checks == texts and len(texts) == 3
    assert [entry["code"] for entry in replay.output["withheld"]] == ["draft_invented_fact"]
    assert "pictures.later_step" in replay.codes("unknown") and "pictures_later_step" in replay.output["limitations"]
    assert not [
        made
        for made in replay.output["proposals"]
        if "picture" in json.dumps(made).lower() or "image" in json.dumps(made).lower()
    ]


def test_statements_cite_evidence_and_no_invented_facts() -> None:
    """SK-P9-R004: a statement about an existing channel cites a connection fact, an observation or an owner turn; drafts use confirmed facts only."""
    facts = [{"key": "has_instagram", "value": True, "provenance": "OWNER_SAID"}]
    connections = [{"channel": "facebook", "state": "CONNECTED", "evidence": "conn:fb-1"}]
    results = [
        DAY0["results"][0],
        {"match": {"tool": "context.read"}, "result": {"data": {"facts": facts, "connections": connections}}},
        OBSERVED,
        {"match": {"tool": "llm.complete"}, "result": {"data": {"order": ["instagram", "google_business"]}}},
    ]
    replay = run(sk, SKILL, PLAN, {"asOf": "2026-12-10", "named": {"placeRef": "place:rupali-studio"}}, results)
    findings = {made["payload"]["channel"]: made["payload"] for made in replay.output["proposals"] if made["kind"] == "FINDING"}
    assert (
        findings["google_business"]["evidenceRefs"] == ["obs:place#name"]
        and findings["google_business"]["provenance"] == "OBSERVED"
    )
    assert findings["instagram"]["evidenceRefs"] == ["fact:has_instagram"] and findings["instagram"]["state"] == "OWNER_NEEDED"
    assert findings["facebook"]["evidenceRefs"] == ["conn:fb-1"] and findings["facebook"]["state"] == "DONE"
    assert [findings[name]["order"] for name in ("instagram", "google_business", "facebook")] == [1, 2, 3]
    assert all(made["payload"]["evidenceRefs"] for made in replay.output["proposals"] if made["kind"] == "FINDING")
    assert all(
        entry.get("evidenceRefs") for entry in replay.output["ownerMessage"]["observed"] if entry["code"] == "channel.status"
    )
    unconfirmed = [
        *DAY1["results"][0]["result"]["data"]["facts"],
        {"key": "studio_size", "value": "large", "provenance": "INFERRED"},
    ]
    items = [
        {"channel": "instagram", "field": "bio", "text": "Rupali Bridal Studio", "usedFacts": ["business_name", "studio_size"]},
        {
            "channel": "instagram",
            "field": "post_1",
            "text": "Meet Rupali Bridal Studio in Pune.",
            "usedFacts": ["business_name", "city"],
        },
    ]
    results = kit_results(context_read={"data": {"facts": unconfirmed}}, llm_complete={"data": {"items": items}})
    kit = run(sk, SKILL, KIT, DAY1["payload"], results)
    assert [made["payload"]["target"]["field"] for made in kit.output["proposals"]] == ["post_1"]
    assert [entry["code"] for entry in kit.output["withheld"]] == ["draft_invented_fact"]
    assert "studio_size" not in json.dumps(kit.output)


def test_proposals_only_no_side_effects() -> None:
    """SK-P9-R005: sideEffects are empty, CONTENT carries a target and exact text, and no proposal creates or connects an account."""
    for replay in every_output():
        assert replay.output["sideEffects"] == []
        for made in replay.output["proposals"]:
            assert made["sideEffects"] == [] and made["kind"] in ALLOWED_KINDS
            assert not {"createAccount", "connectAccount", "credentials", "password"} & set(made["payload"])
            if made["kind"] == "FINDING":
                assert made["payload"]["state"] in {"OWNER_NEEDED", "DOING", "DONE"}
            if made["kind"] == "CONTENT":
                assert set(made["payload"]["target"]) == {"channel", "field"} and made["payload"]["text"]
                assert made["payload"]["appliedBy"] == "OWNER"
        assert set(replay.tools()) <= set(TOOL_GROUPS) and "media.render" not in replay.tools()


def test_prompt_layers_pinned() -> None:
    """SK-P9-R006: L3 and L4 are name@version; an unpinned layer is refused and no request is built."""
    built: list[str] = []

    def builder(tool: str, args: dict[str, Any], cost_class: str, purpose: str, required: bool, suffix: str) -> dict[str, Any]:
        built.append(tool)
        return {"id": f"tr_s1{suffix}", "tool": tool, "args": args}

    for operation, payload in ((PLAN, DAY0["payload"]), (KIT, DAY1["payload"])):
        for layers in ({"L4": "skill_presence_builder"}, {"L3": "domain.beauty@v1"}, {"L4": "skill_presence_builder@latest"}):
            with pytest.raises(UnpinnedLayerError):
                sk.STEPPED_OPERATIONS[(SKILL, operation)][0]({**payload, "promptLayers": layers}, builder)
    assert built == []
    for name in ("skill-p9-day-0-no-accounts", "skill-p9-day-1-kit"):
        _, replay = run_fixture(sk, name)
        model = next(request for request in replay.requests if request["tool"] == "llm.complete")
        assert model["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_presence_builder@1"}
    assert (CONTRACTS / "prompt-layers" / "skill_presence_builder.l4.md").exists()


def test_prediction_only_with_basis() -> None:
    """SK-P9-R007: a 30-day reach range with confidence and horizon only when a basis exists; otherwise "not enough data" and no range."""
    rows = [
        {"resultId": f"res_r{index}", "metric": "reach_30d", "value": value, "derivation": "INDEPENDENT"}
        for index, value in enumerate((300, 420, 510), 1)
    ]
    with_basis = with_result(DAY0["results"], {"tool": "ledger.read"}, {"data": {"results": rows}})
    replay = run(sk, SKILL, PLAN, DAY0["payload"], with_basis)
    prediction = next(made["payload"] for made in replay.output["proposals"] if made["kind"] == "PREDICTION")
    assert (prediction["low"], prediction["high"], prediction["horizonDays"], prediction["confidence"]) == (
        300.0,
        510.0,
        30,
        "low",
    )
    assert prediction["basis"] == ["res_r1", "res_r2", "res_r3"] and "data.not_enough" not in replay.codes("unknown")
    stated = [*rows[:2], {**rows[2], "derivation": "AGENT_STATED"}]
    benchmark = {
        "benchmarkId": "bench_1",
        "metric": "reach_30d",
        "valueRange": {"low": 100, "high": 400},
        "source": "public",
        "sourceDate": "2026-11-01",
    }
    for ledger, expected in (
        ({"results": []}, None),
        ({"results": stated}, None),
        ({"results": [], "benchmarks": [benchmark]}, "bench_1"),
    ):
        replay = run(sk, SKILL, PLAN, DAY0["payload"], with_result(DAY0["results"], {"tool": "ledger.read"}, {"data": ledger}))
        made = [item["payload"] for item in replay.output["proposals"] if item["kind"] == "PREDICTION"]
        if expected is None:
            assert made == [] and "data.not_enough" in replay.codes("unknown")
        else:
            assert made[0]["basis"] == [expected] and made[0]["low"] < made[0]["high"] and made[0]["confidence"] == "low"


def test_improve_single_relationship_not_enough_data() -> None:
    """SK-P9-R008: the ledger is read first; a stall lesson is for this relationship only and nothing ranks checklist orders."""
    _, plan = run_fixture(sk, "skill-p9-day-0-no-accounts")
    _, stall = run_fixture(sk, "skill-p9-guide-signup", "handle-taken")
    assert plan.requests[0]["tool"] == "ledger.read" and stall.requests[0]["tool"] == "ledger.read"
    lesson = next(made["payload"] for made in stall.output["proposals"] if made["kind"] == "LESSON")
    assert lesson["scope"] == "THIS_RELATIONSHIP_ONLY" and lesson["lessonCode"] == "owner_stalled_at_step"
    rows = [
        {"resultId": f"res_s{index}", "metric": "reach_30d", "value": index * 100, "derivation": "INDEPENDENT"}
        for index in range(1, 7)
    ]
    rich = run(
        sk,
        SKILL,
        GUIDE,
        SIGNUP["turns"][0]["payload"],
        with_result(SIGNUP["results"], {"tool": "ledger.read"}, {"data": {"results": rows}}),
    )
    for replay in (stall, rich):
        assert "ranking.not_enough_data" in replay.codes("unknown")
        assert not re.search(r"fastest|best order|ranked order", json.dumps(replay.output).lower())


def test_never_creates_or_holds_accounts() -> None:
    """SK-P9-R009: no output says or implies that the agent created or holds an account, and no tool could."""
    for replay in every_output():
        for text in strings(replay.output):
            assert not PROMISE.search(text), text
        assert not [tool for tool in replay.tools() if re.search(r"create|open|register|connect", tool)]
        assert not [
            code
            for section in ("observed", "unknown")
            for code in replay.codes(section)
            if re.search(r"created|holds_account", code)
        ]
    assert PROMISE.search("I will create your account for you") and PROMISE.search("We have opened the accounts")


def test_no_credential_requested() -> None:
    """SK-P9-R010: no output asks for a password and a credential-looking value in tool arguments is refused."""
    for replay in every_output():
        ask = replay.output["ownerMessage"]["ask"]
        assert ask is None or not re.search(r"password|passcode|otp|verification|identity|document|phone_code", ask["code"])
        assert not re.search(r"password|passcode", json.dumps(replay.output["ownerMessage"]).lower())
    with pytest.raises(CredentialInArgsError):
        Requester(sk.TOOLS[PLAN], 2)("context.read", {"kinds": ["facts"], "password": "x"}, "none", "never", False, "x")
    start = sk.STEPPED_OPERATIONS[(SKILL, PLAN)][0]
    for ref in ("sk-live-0123456789abcdef", "A" * 45, "password: hunter2hunter2"):
        with pytest.raises(CredentialInArgsError):
            start(
                {"named": {"placeRef": ref}},
                lambda tool, args, cost, purpose, required, suffix: {"id": f"tr_s1{suffix}", "tool": tool, "args": args},
            )


def test_no_done_for_you_promise() -> None:
    """SK-P9-R011: no wording promises automated account creation, and every text of the kit passes the voice check or is held back."""
    for replay in every_output():
        assert not [text for text in strings(replay.output) if PROMISE.search(text)]
    for verdict, held in (
        ("BLOCK", "policy_blocked"),
        ("ALLOW_WITH_CHANGES", "policy_changes"),
        ("HOLD_FOR_OWNER", "policy_held"),
    ):
        replay = run(
            sk,
            SKILL,
            KIT,
            DAY1["payload"],
            kit_results(policy_check={"data": {"verdict": verdict, "ruleSetVersion": "fixture-1"}}),
        )
        assert replay.kinds() == [] and [entry["code"] for entry in replay.output["withheld"]].count(held) == 3
    down = run(
        sk,
        SKILL,
        KIT,
        DAY1["payload"],
        kit_results(policy_check={"status": "FAILED", "data": {}, "errorCode": "policy_service_unavailable"}),
    )
    assert down.kinds() == [] and [entry["code"] for entry in down.output["withheld"]].count("policy_held") == 3
    _, kit = run_fixture(sk, "skill-p9-day-1-kit")
    assert all(made["payload"]["policy"]["verdict"] == "ALLOW" for made in kit.output["proposals"])


def test_decided_setup_wording() -> None:
    """SK-P9-R015: the decided line (G9-6) is the wording of the set-up code, and the code appears wherever the skill speaks of set-up."""
    wording = json.loads((CONTRACTS / "prompt-layers" / "skill_presence_builder.wording.json").read_text(encoding="utf-8"))[
        "wording"
    ]
    assert wording == {sk.SETUP_LINE: DECIDED_LINE}
    assert "you create the account and press Allow" in wording[sk.SETUP_LINE] and not PROMISE.search(wording[sk.SETUP_LINE])
    for replay in every_output():
        assert sk.SETUP_LINE in replay.codes("observed")
