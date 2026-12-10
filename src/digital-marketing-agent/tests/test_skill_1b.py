"""WC214 skill 1b (ACCOUNT_SETUP_AND_HEALTH): the completeness check and the proposed set-up fixes; proposals only, no executor."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §6 Skill 1b section 10 (SK-1B-R001 to SK-1B-R015)
# Constitutional basis: C-041, C-049, C-062, C-063, C-091

from __future__ import annotations

import copy
import json
from types import SimpleNamespace
from typing import Any

import pytest
from digital_marketing import skill_account_health as skill
from digital_marketing.skill_shared_a import LAYER
from digital_marketing.skills import SkillInputDenied
from digital_marketing.tool_loop import OutputGuard, SkillOperationRouter, ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError
from skill_replay_a import (
    ask_code,
    check_output,
    declarations,
    limitation_sources,
    load_replay,
    registry,
    replay,
    run_fixture,
    unknown_codes,
)

SKILL = "ACCOUNT_SETUP_AND_HEALTH"
DAY_1 = "skill-1b-day-1-checklist.json"
DAY_2 = "skill-1b-day-2-fixes-and-owner-tasks.json"
VERIFIED = "skill-1b-verified-field-not-edited.json"
DAY_7 = "skill-1b-day-7-recheck.json"
CHECK = "CHECK_ACCOUNT_HEALTH"
FIXES = "PROPOSE_SETUP_FIXES"
ALLOW = {"status": "OK", "data": {"verdict": "ALLOW"}}


def _model(**body: Any) -> dict[str, Any]:
    return {"status": "OK", "data": {"text": json.dumps(body)}}


def _facts(channel: str, failing: tuple[str, ...] = (), missing: tuple[str, ...] = ()) -> dict[str, dict[str, Any]]:
    """Facts for every checklist item of a channel, by item name: some failing (returned but empty), some not returned at all."""
    facts: dict[str, dict[str, Any]] = {}
    for spec in skill.checklist()["channels"][channel]["items"]:
        if spec["fact"] is None or spec["item"] in missing:
            continue
        facts[spec["fact"]] = {
            "value": False if spec["item"] in failing else "present",
            "ref": f"observation:{spec['item']}",
            "at": "2026-12-09T09:30:00Z",
            "obs": "obs_t1",
        }
    return facts


def _score(
    channel: str = "google", *, failing: tuple[str, ...] = (), missing: tuple[str, ...] = (), hides: bool = False
) -> dict[str, Any]:
    return skill.score_channel(skill.evaluate_channel(channel, _facts(channel, failing, missing), {}, hides))


def _walk(value: Any) -> Any:
    if isinstance(value, dict):
        for key, child in value.items():
            yield key, child
            yield from _walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk(child)


def test_operations_declared() -> None:
    declared = declarations(SKILL)
    assert set(declared.tools_for(SKILL, "1.0.0", CHECK)) == {
        "ledger.read",
        "context.read",
        "credit.estimate",
        "observe.read",
        "llm.complete",
        "policy.check",
    }
    assert set(declared.tools_for(SKILL, "1.0.0", FIXES)) == {"context.read", "credit.estimate", "llm.complete", "policy.check"}
    builder = ToolRequestBuilder(declared, SKILL, "1.0.0", FIXES)
    with pytest.raises(ToolNotDeclaredError):
        builder(
            "observe.read",
            {"source": "site.audit", "target": {}, "question": "site_basics", "purpose": "set_up_health"},
            "read",
            "x",
            False,
            "o",
        )
    router = SkillOperationRouter(registry(SKILL), declared, skill.OPERATIONS)
    envelope = SimpleNamespace(skill_id=SKILL, skill_version="1.0.0")
    assert router.declares(envelope, {"op": CHECK}, "observe.read")
    assert not router.declares(envelope, {"op": FIXES}, "observe.read")
    assert not router.declares(envelope, {"op": CHECK}, "media.render")
    for cadence in ("FIRST", "WEEKLY", "MONTHLY"):
        assert skill.check_account_health({"operation": CHECK, "cadence": cadence})["cadence"] == cadence
    for bad in ("DAILY", "first", "", None, ["FIRST"]):
        with pytest.raises(SkillInputDenied, match="DMA_CADENCE_INVALID"):
            skill.check_account_health({"operation": CHECK, "cadence": bad})
    fixture = load_replay(DAY_1)
    with pytest.raises(SkillInputDenied, match="DMA_CADENCE_INVALID"):
        replay(skill, SKILL, CHECK, {**fixture["payload"], "cadence": "DAILY"}, fixture["toolResults"])


def test_only_selectable_sources() -> None:
    fixture = load_replay(DAY_1)
    gated = ("facebook.page_public", "instagram.public_profile", "meta.page_insights", "google.business_profile")
    payload = copy.deepcopy(fixture["payload"])
    payload["observations"] += [
        {"source": source, "target": {"page": "rupali.bridal"}, "question": "profile_fields"} for source in gated
    ]
    result = replay(skill, SKILL, CHECK, payload, fixture["toolResults"])
    check_output(result.output, SKILL)
    assert result.sources() == ["google.place_public", "site.audit"]
    assert set(gated) <= limitation_sources(result.output)
    assert not [
        request for request in result.requests if request["tool"] == "observe.read" and request["args"]["source"] in gated
    ]


def test_gap_findings_have_evidence() -> None:
    good = skill.account_gap_finding(
        CHECK, "google", "photo", "OWNER_NEEDED", ["observation:obs_g1"], "2026-12-09T09:30:00Z", task="add_photo"
    )
    assert good["payload"]["provenance"] == "OBSERVED"
    assert good["payload"]["observedAt"] == "2026-12-09T09:30:00Z"
    assert good["payload"]["evidenceRefs"] == ["observation:obs_g1"]
    assert good["payload"]["actor"] == "OWNER"
    with pytest.raises(SkillInputDenied, match="DMA_GAP_NOT_OBSERVED"):
        skill.account_gap_finding(CHECK, "facebook", "bio", "NOT_OBSERVED", ["observation:obs_g1"], "2026-12-09")
    with pytest.raises(SkillInputDenied, match="DMA_PROVENANCE_MISSING"):
        skill.account_gap_finding(CHECK, "google", "bio", "DOING", [], "2026-12-09")
    with pytest.raises(SkillInputDenied, match="DMA_PROVENANCE_MISSING"):
        skill.account_gap_finding(CHECK, "google", "bio", "DOING", ["observation:obs_g1"], "")
    _, result = run_fixture(skill, DAY_1)
    findings = [proposal["payload"] for proposal in result.output["proposals"] if proposal["kind"] == "FINDING"]
    assert {entry["checklistItem"] for entry in findings} == {
        "bio",
        "photo",
        "tracking",
    }  # hours and banner were not observed: no finding
    for entry in findings:
        assert entry["provenance"] and entry["observedAt"] and entry["evidenceRefs"]

    fixture = load_replay(DAY_2)
    payload = copy.deepcopy(fixture["payload"])
    payload["gaps"].append(
        {"channel": "facebook", "checklistItem": "bio", "state": "NOT_OBSERVED", "evidenceRefs": [], "observedAt": ""}
    )
    refused = replay(skill, SKILL, FIXES, payload, fixture["toolResults"])
    assert "facebook" not in {
        proposal["payload"]["channel"] for proposal in refused.output["proposals"] if proposal["kind"] == "FINDING"
    }
    assert "gaps.not_observed" in unknown_codes(refused.output)


def test_proposals_only_no_side_effects() -> None:
    for name in (DAY_1, DAY_2, VERIFIED, DAY_7):
        _, result = run_fixture(skill, name)
        output = result.output
        assert output["sideEffects"] == []
        assert {proposal["kind"] for proposal in output["proposals"]} <= {"FINDING", "CONTENT", "PREDICTION", "GOAL"}
        for proposal in output["proposals"]:
            assert not proposal.get("sideEffects")
            if proposal["kind"] == "CONTENT":
                payload = proposal["payload"]
                assert payload["target"]["channel"] and payload["target"]["field"]
                assert payload["text"] == proposal["body"]  # the exact text is what the owner approves
    envelope = SimpleNamespace(schema_version="1.1.0", skill_id=SKILL, correlation_id="correlation-1")
    _, result = run_fixture(skill, DAY_2)
    tampered = copy.deepcopy(result.output)
    tampered["proposals"][0]["sideEffects"] = [{"type": "EDIT_PROFILE_FIELD"}]
    with pytest.raises(AdapterContractError) as error:
        OutputGuard(registry(SKILL))(envelope, tampered)
    assert error.value.code == "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"
    offline = skill.propose_setup_fixes({"operation": FIXES, "asOf": "2026-12-10", "gaps": load_replay(DAY_2)["payload"]["gaps"]})
    check_output(offline, SKILL)
    assert offline["sideEffects"] == []


def test_prompt_layers_pinned() -> None:
    for name, operation in ((DAY_1, CHECK), (DAY_2, FIXES)):
        fixture = load_replay(name)
        result = replay(skill, SKILL, operation, fixture["payload"], fixture["toolResults"])
        calls = [request for request in result.requests if request["tool"] == "llm.complete"]
        assert len(calls) == 1
        layers = calls[0]["args"]["promptLayers"]
        assert set(layers) == {"L3", "L4"}
        assert all(LAYER.fullmatch(value) for value in layers.values())
        assert layers["L4"] == "skill_account_setup_health@1"
        for bad in (
            {"L4": "skill_account_setup_health"},
            {"L3": "domain_beauty_artist@latest", "L4": "skill_account_setup_health@1"},
        ):
            with pytest.raises(SkillInputDenied, match="prompt_version_unknown"):
                replay(skill, SKILL, operation, {**fixture["payload"], "promptLayers": bad}, fixture["toolResults"])
        with pytest.raises(SkillInputDenied, match="DMA_PROMPT_LAYER_NOT_ALLOWED"):
            replay(
                skill,
                SKILL,
                operation,
                {**fixture["payload"], "promptLayers": {"L1": "platform_voice@1"}},
                fixture["toolResults"],
            )


def test_prediction_before_fixes() -> None:
    _, result = run_fixture(skill, DAY_1)
    kinds = result.kinds()
    first_gap = kinds.index("FINDING")
    assert kinds.index("PREDICTION") < first_gap
    predicted = result.output["proposals"][kinds.index("PREDICTION")]["payload"]
    assert predicted["low"] < predicted["high"]
    assert predicted["confidence"] == "low"
    assert predicted["horizonDays"] == 30
    assert predicted["basis"] == ["obs_g1"]
    assert [proposal["payload"]["rank"] for proposal in result.output["proposals"] if proposal["kind"] == "FINDING"] == [2, 1, 3]

    for single in ({"low": 5, "high": 5}, {"low": "few", "high": 9}, {"basis": []}):

        def one_number(payload: dict[str, Any], fed: dict[str, Any], single: dict[str, Any] = single) -> None:
            body = {
                "metric": "profile_effect",
                "low": 3,
                "high": 10,
                "unit": "calls",
                "confidence": "low",
                "horizonDays": 30,
                "basis": ["obs_g1"],
            }
            fed["llm.complete"] = _model(ranking=[{"channel": "google", "item": "photo"}], prediction={**body, **single})

        _, refused = run_fixture(skill, DAY_1, one_number)
        assert "PREDICTION" not in refused.kinds()
        assert "GOAL" not in refused.kinds()
        assert "prediction.unavailable" in unknown_codes(refused.output)
        assert all("rank" not in proposal["payload"] for proposal in refused.output["proposals"])


def test_profile_text_is_owner_approved_proposal() -> None:
    _, result = run_fixture(skill, DAY_2)
    drafts = [proposal for proposal in result.output["proposals"] if proposal["kind"] == "CONTENT"]
    assert len(drafts) == 1
    assert drafts[0]["payload"]["autoApply"] is False
    assert drafts[0]["payload"]["pasteOnly"] is True
    assert drafts[0]["payload"]["target"] == {"channel": "google", "field": "bio"}
    assert drafts[0]["payload"]["fromFacts"] == ["turn_07", "turn_08"]  # drafted from what the owner said or confirmed
    assert not [value for key, value in _walk(result.output) if key == "autoApply" and value is not False]
    assert not [key for key, _ in _walk(result.output) if str(key).lower() in {"apply", "executor", "execute", "edit", "publish"}]
    schema = skill.checklist()["channels"]
    assert next(spec for spec in schema["google"]["items"] if spec["item"] == "bio")["draftable"] is True
    assert not [spec for channel in schema.values() for spec in channel["items"] if spec["protected"] and spec["draftable"]]


def test_no_credential_requested() -> None:
    secret = "pass" + "word: " + "q" * 12
    day_1, day_2 = load_replay(DAY_1), load_replay(DAY_2)
    with pytest.raises(SkillInputDenied, match="DMA_CREDENTIAL_REFUSED"):
        replay(skill, SKILL, CHECK, {**day_1["payload"], "note": secret}, day_1["toolResults"])
    with pytest.raises(SkillInputDenied, match="DMA_CREDENTIAL_REFUSED"):
        replay(
            skill,
            SKILL,
            FIXES,
            {**day_2["payload"], "ownerTasks": [{"channel": "google", "code": "verify_profile", "note": secret}]},
            day_2["toolResults"],
        )
    with pytest.raises(SkillInputDenied, match="DMA_CREDENTIAL_REFUSED"):
        skill.propose_setup_fixes({"operation": FIXES, "note": secret})
    _, result = run_fixture(skill, DAY_2)
    tasks = {
        proposal["payload"]["ownerTask"]["code"]: proposal["payload"]["ownerTask"]["where"]
        for proposal in result.output["proposals"]
        if proposal["kind"] == "FINDING"
    }
    # a task that needs an access step is done on the platform's own screen
    assert tasks["verify_profile"] == "platform_screen"
    assert tasks["connect_domain"] == "platform_screen"
    assert tasks["add_photo"] == "own_account"
    for request in result.requests:
        assert "pass" + "word" not in json.dumps(request["args"]).lower()


def test_drafts_policy_checked() -> None:
    def guarantee(payload: dict[str, Any], fed: dict[str, Any]) -> None:
        fed["llm.complete"] = _model(
            drafts=[{"channel": "google", "field": "bio", "text": "Guaranteed glow for your big day, from a Pune bridal artist."}]
        )
        change = {
            "status": "OK",
            "data": {
                "verdict": "ALLOW_WITH_CHANGES",
                "requiredChanges": [{"from": "Guaranteed glow", "to": "A look made for your day"}],
            },
        }
        fed["policy.check"] = [change, ALLOW]

    _, result = run_fixture(skill, DAY_2, guarantee)
    checks = [request for request in result.requests if request["tool"] == "policy.check"]
    assert [len(step) for step in result.steps] == [2, 1, 1, 1]
    assert checks[0]["args"]["content"]["text"] == "Guaranteed glow for your big day, from a Pune bridal artist."
    assert checks[1]["args"]["content"]["text"] == "A look made for your day for your big day, from a Pune bridal artist."
    assert all("claims.domain" in request["args"]["context"]["checks"] for request in checks)
    draft = next(proposal for proposal in result.output["proposals"] if proposal["kind"] == "CONTENT")
    assert draft["body"] == checks[1]["args"]["content"]["text"] == draft["payload"]["text"]
    assert "Guaranteed" not in json.dumps(result.output)

    for verdict in (
        {"status": "OK", "data": {"verdict": "BLOCK"}},
        {"status": "OK", "data": {"verdict": "HOLD_FOR_OWNER"}},
        {"status": "FAILED", "errorCode": "tool_failed", "data": {}},
    ):

        def held(payload: dict[str, Any], fed: dict[str, Any], verdict: dict[str, Any] = verdict) -> None:
            fed["llm.complete"] = _model(
                drafts=[{"channel": "google", "field": "bio", "text": "Guaranteed glow for your big day."}]
            )
            fed["policy.check"] = [verdict]

        _, blocked = run_fixture(skill, DAY_2, held)
        assert "CONTENT" not in blocked.kinds()  # a draft that was not cleared is never offered
        assert "text.held" in unknown_codes(blocked.output)
        assert "Guaranteed" not in json.dumps(blocked.output)

    def second_change(payload: dict[str, Any], fed: dict[str, Any]) -> None:
        change = {
            "status": "OK",
            "data": {"verdict": "ALLOW_WITH_CHANGES", "requiredChanges": [{"from": "Bridal", "to": "Wedding"}]},
        }
        fed["policy.check"] = [change, change]

    _, still_changing = run_fixture(skill, DAY_2, second_change)
    assert "CONTENT" not in still_changing.kinds()  # a changed text that still needs changes is held, not looped


def test_not_ready_without_connection() -> None:
    fixture = load_replay(DAY_2)

    def no_connection(payload: dict[str, Any], fed: dict[str, Any]) -> None:
        fed["context.read"]["data"]["connections"] = []

    _, none = run_fixture(skill, DAY_2, no_connection)
    assert none.output["status"] == "NOT_READY"
    assert [(entry["channel"], entry["status"], entry["reason"]) for entry in none.output["channels"]] == [
        ("google", "NOT_READY", "no_connection"),
        ("website", "NOT_READY", "no_connection"),
    ]
    drafts = [proposal for proposal in none.output["proposals"] if proposal["kind"] == "CONTENT"]
    assert drafts and all(proposal["payload"]["pasteOnly"] is True for proposal in drafts)  # only what the owner can paste
    tasks = {
        proposal["payload"]["checklistItem"]: proposal["payload"]
        for proposal in none.output["proposals"]
        if proposal["kind"] == "FINDING"
    }
    assert tasks["connection"]["ownerTask"]["code"] == "connect_channel"
    assert tasks["connection"]["ownerTask"]["where"] == "platform_screen"

    def only_google(payload: dict[str, Any], fed: dict[str, Any]) -> None:
        fed["context.read"]["data"]["connections"] = [{"channel": "google", "state": "CONNECTED"}]

    _, partial = run_fixture(skill, DAY_2, only_google)
    assert partial.output["status"] == "PARTIAL"
    assert {entry["channel"]: entry["status"] for entry in partial.output["channels"]} == {
        "google": "READY",
        "website": "NOT_READY",
    }
    offline = skill.propose_setup_fixes({**fixture["payload"], "connections": []})
    assert offline["status"] == "NOT_READY"
    assert "channel.not_ready" in unknown_codes(offline)


def test_completeness_weights_coverage_and_complete_label() -> None:
    document = skill.checklist()
    assert document["weights"] == {"CORE": 3, "STANDARD": 2, "POLISH": 1}
    assert document["coverageMinimumPercent"] == 70
    assert document["completeMinimumPercent"] == 80
    rows = skill.evaluate_channel("google", _facts("google"), {}, False)
    assert {row["item"]: row["weight"] for row in rows} == {
        "name": 3,
        "category": 3,
        "contact": 3,
        "address": 3,
        "hours": 3,
        "services": 2,
        "bio": 2,
        "photo": 2,
        "links": 2,
        "banner": 1,
    }
    assert _score() == {"coveragePercent": 100.0, "scorePercent": 100.0, "complete": True}
    # Core 3, Standard 2, Polish 1: passing weight over applicable and observed weight
    assert _score(failing=("photo",)) == {"coveragePercent": 100.0, "scorePercent": 91.7, "complete": True}
    assert _score(failing=("banner",))["scorePercent"] == 95.8
    # "complete" needs every Core item passing as well as the score
    assert _score(failing=("hours",)) == {"coveragePercent": 100.0, "scorePercent": 87.5, "complete": False}
    assert _score(failing=("photo", "services", "bio", "links")) == {
        "coveragePercent": 100.0,
        "scorePercent": 66.7,
        "complete": False,
    }
    # below 70 percent coverage there is a coverage and no score
    thin = _score(missing=("address", "hours", "services", "bio", "photo", "links", "banner"))
    assert thin == {"coveragePercent": 37.5, "scorePercent": None, "complete": False}
    assert _score(missing=("bio", "photo", "links", "banner"))["scorePercent"] == 100.0  # 17 of 24 is 70.8 percent
    just_below = _score(missing=("services", "bio", "photo", "links"))  # 16 of 24 is 66.7 percent
    assert just_below["coveragePercent"] == 66.7
    assert just_below["scorePercent"] is None
    # an item that does not apply leaves the denominator
    assert _score(hides=True) == {"coveragePercent": 100.0, "scorePercent": 100.0, "complete": True}
    assert _score(failing=("address",), hides=True)["scorePercent"] == 100.0
    assert _score(failing=("address",))["scorePercent"] == 87.5
    hidden = skill.evaluate_channel("google", _facts("google"), {}, True)
    assert next(row for row in hidden if row["item"] == "address")["state"] == "NOT_APPLICABLE"
    # Facebook and Instagram fields cannot be read: what the owner says only lowers coverage
    told = {"facebook.bio": {"value": "Bridal artist", "ref": "turn_02", "at": "2026-12-09"}}
    facebook = skill.evaluate_channel("facebook", {}, told, False)
    assert next(row for row in facebook if row["item"] == "bio")["ownerSaid"] is True
    assert all(row["state"] == "NOT_OBSERVED" for row in facebook)
    assert skill.score_channel(facebook) == {"coveragePercent": 0.0, "scorePercent": None, "complete": False}
    # the overall score is the equal-weight mean of the channels in scope that have a score
    results = [
        {"channel": "google", "inScope": True, "scorePercent": 80.0},
        {"channel": "website", "inScope": True, "scorePercent": 100.0},
        {"channel": "facebook", "inScope": False, "scorePercent": 50.0},
        {"channel": "instagram", "inScope": True, "scorePercent": None},
    ]
    assert skill.overall_score(results) == 90.0
    assert skill.overall_score([{"channel": "google", "inScope": True, "scorePercent": None}]) is None


def test_replay_day_1_checklist() -> None:
    _, result = run_fixture(skill, DAY_1)
    channels = {entry["channel"]: entry for entry in result.output["channels"]}
    assert channels["google"]["scorePercent"] == 80.0
    assert channels["google"]["coveragePercent"] == 83.3
    assert channels["google"]["complete"] is False  # the opening hours were not returned, so a Core item is not shown as passing
    assert channels["website"]["scorePercent"] is None  # 58.3 percent coverage: no score
    assert channels["website"]["coveragePercent"] == 58.3
    for name in ("facebook", "instagram"):
        assert channels[name]["scorePercent"] is None
        assert channels[name]["done"] == channels[name]["doing"] == channels[name]["ownerNeeded"] == 0
        assert channels[name]["notObserved"] > 0
    assert result.output["overall"]["scorePercent"] == 80.0
    assert {"facebook", "instagram", "google", "website"} <= {
        entry["channel"] for entry in result.output["limitations"] if entry["code"] == "items_not_observed"
    }
    goal = next(proposal["payload"] for proposal in result.output["proposals"] if proposal["kind"] == "GOAL")
    assert goal["baseline"]["value"] == 80.0
    assert goal["baseline"]["coveragePercent"] == 70.8
    assert goal["measure"] == "account_completeness"
    assert [rung["due"] for rung in goal["ladder"]] == ["day_7", "day_30", "day_90"]


def test_replay_day_2_fixes_and_owner_tasks() -> None:
    _, result = run_fixture(skill, DAY_2)
    assert result.tools(0) == ["context.read", "credit.estimate"]
    kinds = result.kinds()
    assert kinds.count("CONTENT") == 1
    assert kinds.index("CONTENT") == 0
    codes = {proposal["payload"]["ownerTask"]["code"] for proposal in result.output["proposals"] if proposal["kind"] == "FINDING"}
    assert codes == {"add_photo", "install_tracking", "verify_profile", "connect_domain"}
    assert ask_code(result.output) is None
    assert result.output["status"] == "COMPLETE"


def test_replay_verified_field_not_edited() -> None:
    _, result = run_fixture(skill, VERIFIED)
    assert "CONTENT" not in result.kinds()
    assert {proposal["payload"]["checklistItem"] for proposal in result.output["proposals"]} == {"address", "name"}
    assert all(
        proposal["payload"]["state"] == "OWNER_NEEDED" and proposal["payload"]["actor"] == "OWNER"
        for proposal in result.output["proposals"]
    )
    assert ask_code(result.output) == "consistency.ask"
    assert result.output["ownerMessage"]["ask"]["params"] == {"field": "address"}
    assert not [
        request for request in result.requests if request["tool"] == "llm.complete"
    ]  # nothing is drafted for a protected field

    def disagree(payload: dict[str, Any], fed: dict[str, Any]) -> None:
        facts = fed["observe.read:site.audit"]["data"]["facts"]
        next(fact for fact in facts if fact["key"] == "address")["value"] = "14 Hill Street, Pune"

    _, checked = run_fixture(skill, DAY_1, disagree)
    assert "CONTENT" not in checked.kinds()
    assert ask_code(checked.output) == "consistency.ask"
    assert checked.output["ownerMessage"]["ask"]["params"] == {"field": "address"}
    assert checked.output["consistency"]["disagreements"] == ["address"]
    owner_items = [
        proposal["payload"]
        for proposal in checked.output["proposals"]
        if proposal["kind"] == "FINDING" and proposal["payload"]["checklistItem"] == "address"
    ]
    assert len(owner_items) == 1
    assert owner_items[0]["actor"] == "OWNER"
    assert owner_items[0]["ownerTask"]["code"] == "confirm_address"


def test_replay_day_7_recheck() -> None:
    _, result = run_fixture(skill, DAY_7)
    assert result.tools(0)[0] == "ledger.read"
    assert result.output["movement"] == {"overall": 28.0, "channels": {"google": 28.0}}
    topics = [
        entry["params"]["topic"] for entry in result.output["ownerMessage"]["unknown"] if entry["code"] == "not_enough_data"
    ]
    assert topics == ["effect", "fix_order"]
    google = next(entry for entry in result.output["channels"] if entry["channel"] == "google")
    assert google["complete"] is True
    assert "GOAL" not in result.kinds()  # re-checks do not propose a goal again
