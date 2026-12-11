"""WC218 skill SP (screenplay and narration writer): operations, evidence, guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §10 Skill SP (SK-SP-R001 to SK-SP-R014)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R099 to WC218-R112
# Constitutional basis: C-041, C-049, C-058, C-062, C-059

from __future__ import annotations

import copy
import json
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from studio_replay_e import Studio, build_studio, codes, kinds, load, schema_path, tool_result, walk

from digital_marketing.owner_message import find_owner_prose
from digital_marketing.skill_screenplay import OPERATIONS, SKILL_ID
from digital_marketing.skills import SkillInputDenied
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

WRITE = "skill-sp-script-with-shot-list.json"
REVISE = "skill-sp-revise-on-feedback.json"
NO_THEME = "skill-sp-no-approved-theme.json"
REVIEW = "skill-sp-week-2-no-result-events.json"
LEDGER_WITH_RESULT: dict[str, Any] = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [{"id": "res_watch", "provenance": "OBSERVED", "observedAt": "2026-12-10", "derivation": "INDEPENDENT"}],
        "lessons": [],
        "reconciliations": [{"id": "rec_1", "provenance": "OBSERVED", "observedAt": "2026-12-11"}],
    },
}


@pytest.fixture
def studio(monkeypatch: pytest.MonkeyPatch) -> Studio:
    return build_studio(monkeypatch)


def denied(studio: Studio, fixture: dict[str, Any], **changes: Any) -> str:
    """The skill's own refusal code behind ADAPTER_DOMAIN_INPUT_DENIED."""
    with pytest.raises(AdapterContractError) as error:
        studio.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def with_script(fixture: dict[str, Any], **changes: Any) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    changed["toolResults"]["llm.complete"]["data"]["json"]["script"].update(changes)
    return changed


def with_model(fixture: dict[str, Any], **changes: Any) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    changed["toolResults"]["llm.complete"]["data"]["json"].update(changes)
    return changed


def valid_payloads(output: dict[str, Any]) -> None:
    """Every proposal payload keeps to its schema file."""
    for proposal in output["proposals"]:
        schema = json.loads(schema_path(proposal["payload"]["type"]).read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(proposal["payload"])


def node_of(output: dict[str, Any]) -> dict[str, Any]:
    return next(proposal for proposal in output["proposals"] if proposal["kind"] == "PLAN_NODE")


def test_operations_declared_no_media(studio: Studio) -> None:
    operations = {"WRITE_REEL_SCRIPT", "REVISE_SCRIPT", "REVIEW_SCRIPT_RESULTS"}
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == operations
    expected = {
        "WRITE_REEL_SCRIPT": {"context.read", "ledger.read", "credit.estimate", "llm.complete", "policy.check"},
        "REVISE_SCRIPT": {"context.read", "credit.estimate", "llm.complete", "policy.check"},
        "REVIEW_SCRIPT_RESULTS": {"ledger.read", "context.read", "credit.estimate", "llm.complete"},
    }
    for operation, tools in expected.items():
        assert set(studio.declarations.tools_for(SKILL_ID, "1.0.0", operation)) == tools
        builder = ToolRequestBuilder(studio.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("media.estimate", "media.render", "observe.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "o")
    block = studio.router._registry.block(SKILL_ID)
    declared = {
        ("PREDICTION", "PREDICTION_RANGE"),
        ("PLAN_NODE", "STORY"),
        ("FINDING", "SCRIPT_FINDING"),
        ("LESSON", "LEDGER_LESSON"),
    }
    assert all(block.declares(kind, payload_type) for kind, payload_type in declared)
    assert not block.declares("CONTENT", "STORY") and not block.declares("CONTENT", "SKETCH")


def test_unavailable_sources_say_nei(studio: Studio) -> None:
    fixture = load(WRITE)
    for source in ("competitor.public", "instagram.public_profile", "meta.page_insights", "youtube.public"):
        observation = {"source": source, "target": {"platform": "x"}, "question": "hook_lengths"}
        assert denied(studio, fixture, observations=[observation]) == "DMA_SKILL_SOURCE_FORBIDDEN"
    output = studio.run(fixture)
    assert "observe.read" not in studio.tools()
    assert {"nei.watch_through", "nei.competitor_reels"} <= set(codes(output, "unknown"))
    assert {"watch_through_unread", "competitor_reels_unread"} <= set(output["limitations"])
    review = studio.run(load(REVIEW))
    assert {"nei.watch_through", "nei.competitor_reels"} <= set(codes(review, "unknown"))


def test_hook_needs_evidence(studio: Studio) -> None:
    fixture = load(WRITE)
    hook = node_of(studio.run(fixture))["payload"]["hook"]
    assert hook["state"] == "EVIDENCED"
    assert hook["evidence"] == [{"id": "fact_phrase_trial", "provenance": "OWNER_SAID", "observedAt": "2026-12-03"}]
    invented = with_script(fixture, hook={"text": "A hook nobody can back", "evidenceIds": ["fact_invented"]})
    payload = node_of(studio.run(invented))["payload"]
    assert payload["hook"] == {"text": "A hook nobody can back", "state": "NEI", "evidence": []}
    assert "hook_nei" in payload["limitations"]
    # The comparison states a range only on a basis in the ledger; the owner's own words are not one.
    comparison = node_of(studio.run(fixture))["payload"]["hookComparison"]
    assert comparison["state"] == "NEI" and comparison["watchThrough"] is None
    ranged = with_script(fixture)
    ranged_comparison = ranged["toolResults"]["llm.complete"]["data"]["json"]["script"]["hookComparison"]
    ranged_comparison["watchThrough"]["basisIds"] = ["res_watch"]
    stated = studio.run(ranged, answers={"ledger.read": LEDGER_WITH_RESULT})
    assert node_of(stated)["payload"]["hookComparison"]["watchThrough"]["basis"] == ["res_watch"]
    own = copy.deepcopy(LEDGER_WITH_RESULT)
    own["data"]["results"][0]["derivation"] = "AGENT_STATED"
    refused = studio.run(ranged, answers={"ledger.read": own})
    assert node_of(refused)["payload"]["hookComparison"]["state"] == "NEI"
    assert "watch_through_nei" in refused["limitations"]


def test_story_node_under_theme_and_revision_supersedes(studio: Studio) -> None:
    first = studio.run(load(WRITE))
    node = node_of(first)
    assert (node["levelId"], node["parentProposalKey"], node["platformId"]) == ("STORY", "theme_bridal_trial", "INSTAGRAM")
    assert node["startDate"] == node["endDate"] == "2027-01-10"
    revised = studio.run(load(REVISE))
    successor = node_of(revised)
    assert kinds(revised) == ["PLAN_NODE"]
    assert (successor["levelId"], successor["parentProposalKey"]) == ("STORY", "theme_bridal_trial")
    assert successor["proposalKey"] != node["proposalKey"]
    assert successor["payload"]["supersedes"] == "story_first_version"
    note = {"id": "note_shorter_hook", "provenance": "OWNER_SAID", "observedAt": "2026-12-12"}
    assert note in successor["payload"]["evidence"] and successor["payload"]["ownerNote"] == note
    assert successor["payload"]["policyVerdict"] == "PASS" and "claims_unchecked" not in revised["limitations"]
    for output in (first, revised):
        assert output["sideEffects"] == [] and all(not p.get("sideEffects") for p in output["proposals"])
        valid_payloads(output)
    fixture = load(REVISE)
    assert codes(studio.run(fixture, ownerNote=None), "unknown") == ["not_ready.reason"]
    assert studio.run(fixture, ownerNote=None)["ownerMessage"]["ask"]["code"] == "ask.script_change"
    assert studio.run(fixture, earlier=None)["ownerMessage"]["ask"]["code"] == "ask.which_script"


def test_prompt_layers_pinned(studio: Studio) -> None:
    fixture = load(WRITE)
    studio.run(fixture)
    assert studio.request("llm.complete")["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_screenplay@1"}
    pinned = {"L3": "domain_beauty_artist@2", "L4": "skill_screenplay@3"}
    studio.run(fixture, promptLayers=pinned)
    assert studio.request("llm.complete")["args"]["promptLayers"] == pinned
    assert (
        denied(studio, fixture, promptLayers={"L3": "domain_beauty_artist", "L4": "skill_screenplay@1"})
        == "prompt_version_unknown"
    )
    assert denied(studio, fixture, promptLayers={"L4": "skill_screenplay"}) == "prompt_version_unknown"
    assert denied(studio, fixture, promptLayers={"L1": "x@1", "L4": "skill_screenplay@1"}) == "prompt_layer_not_skill_owned"
    assert denied(studio, fixture, promptLayers="skill_screenplay@1") == "prompt_version_unknown"


def test_prediction_before_script(studio: Studio) -> None:
    fixture = load(WRITE)
    output = studio.run(fixture)
    assert kinds(output) == ["PREDICTION", "PLAN_NODE"] and output["status"] == "COMPLETE"
    prediction = output["proposals"][0]["payload"]
    assert {"low": 50, "high": 70, "unit": "percent", "confidence": "low", "horizonDays": 14} == {
        name: prediction[name] for name in ("low", "high", "unit", "confidence", "horizonDays")
    }
    assert prediction["basis"] == ["fact_approval_habit"] and prediction["operation"] == "WRITE_REEL_SCRIPT"
    cases = {
        "prediction_refused": {
            "metric": "first_time_approval",
            "value": 60,
            "unit": "percent",
            "confidence": "low",
            "basisIds": ["fact_approval_habit"],
        },
        "no_baseline": {
            "metric": "first_time_approval",
            "low": 50,
            "high": 70,
            "unit": "percent",
            "confidence": "low",
            "basisIds": [],
        },
    }
    for reason, raw in cases.items():
        refused = studio.run(with_model(fixture, prediction=raw))
        assert kinds(refused) == ["PLAN_NODE"] and reason in refused["limitations"]
        assert refused["status"] == "PARTIAL" and "nei.prediction" in codes(refused, "unknown")
    single = with_model(
        fixture,
        prediction={
            "metric": "first_time_approval",
            "low": 70,
            "high": 70,
            "unit": "percent",
            "confidence": "low",
            "basisIds": ["fact_approval_habit"],
        },
    )
    assert "PREDICTION" not in kinds(studio.run(single))
    missing = copy.deepcopy(fixture)
    del missing["toolResults"]["llm.complete"]["data"]["json"]["prediction"]
    assert "prediction_nei" in studio.run(missing)["limitations"]


def test_week_2_no_result_events(studio: Studio) -> None:
    fixture = load(REVIEW)
    output = studio.run(fixture)
    assert studio.tools()[0] == "ledger.read" and "llm.complete" not in studio.tools()
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"
    assert {"nei.not_enough_data", "nei.reel_result"} <= set(codes(output, "unknown"))
    assert "LESSON" not in kinds(output) and output["status"] == "PARTIAL"
    # A stated value is not a result: only what the platform measured itself counts.
    stated = copy.deepcopy(LEDGER_WITH_RESULT)
    stated["data"]["results"][0]["derivation"] = "AGENT_STATED"
    assert kinds(studio.run(fixture, answers={"ledger.read": stated})) == ["FINDING"]
    valid_payloads(output)


def test_review_with_results_cites_reconciliations(studio: Studio) -> None:
    fixture = load(REVIEW)
    model = fixture["toolResults"]["llm.complete"]["data"]["json"]
    model["finding"]["evidenceIds"] = ["res_watch"]
    model["lessons"][0]["reconciliationId"] = "rec_1"
    output = studio.run(fixture, answers={"ledger.read": LEDGER_WITH_RESULT})
    assert studio.tools() == ["ledger.read", "context.read", "credit.estimate", "llm.complete"]
    assert kinds(output) == ["FINDING", "LESSON"]
    valid_payloads(output)
    model["lessons"][0]["reconciliationId"] = "rec_unknown"
    assert kinds(studio.run(fixture, answers={"ledger.read": LEDGER_WITH_RESULT})) == ["FINDING"]
    stopped = studio.run(
        fixture,
        answers={
            "ledger.read": LEDGER_WITH_RESULT,
            "credit.estimate": {"status": "REFUSED", "data": {"decision": "DENY"}, "errorCode": "x"},
        },
    )
    assert stopped["proposals"] == [] and "cost_not_cleared" in stopped["limitations"]
    down = studio.run(
        fixture,
        answers={
            "ledger.read": LEDGER_WITH_RESULT,
            "llm.complete": {"status": "ERROR", "data": {}, "errorCode": "model_unavailable"},
        },
    )
    assert down["proposals"] == [] and "model_unavailable" in down["limitations"]


def test_no_media_tool_ever_requested(studio: Studio) -> None:
    for name in (WRITE, REVISE, REVIEW):
        output = studio.run(load(name), answers={"ledger.read": LEDGER_WITH_RESULT})
        assert not [tool for tool in studio.tools() if tool.startswith("media.") or tool == "observe.read"]
        assert not [key for key, _ in walk(output) if "media" in key.lower() or "asset" in key.lower()]
        assert {proposal["kind"] for proposal in output["proposals"]} <= {"PREDICTION", "PLAN_NODE", "FINDING", "LESSON"}
    story = node_of(studio.run(load(WRITE)))["payload"]
    assert story["shotList"] and all(entry["ownerFilms"] for entry in story["shotList"])


def test_claims_never_emitted_and_policy_not_enabled(studio: Studio) -> None:
    fixture = load(WRITE)
    output = studio.run(fixture)
    assert "policy.check" in studio.tools()
    payload = node_of(output)["payload"]
    assert payload["policyVerdict"] is None and "claims_unchecked" in payload["limitations"]
    assert "claims_unchecked" in output["limitations"] and "limit.claims_unchecked" in codes(output, "unknown")
    for text, code in (
        ("Guaranteed 100% bookings", "claim_banned"),
        ("Before and after of the skin", "before_after_banned"),
        ("Only Rs 500 for the trial", "figure_not_owner"),
    ):
        changed = with_script(fixture, onScreenText=[{"scene": 1, "text": text}])
        held = studio.run(changed)
        assert held["proposals"] == [] and held["withheld"] == [{"code": code}]
        assert "policy.check" not in studio.tools()
    allowed = studio.run(
        fixture,
        answers={
            "policy.check": {"status": "OK", "data": {"verdict": "ALLOW", "ruleSetVersion": "r1", "artifactDigest": "sha256:1"}}
        },
    )
    assert node_of(allowed)["payload"]["policyVerdict"] == "PASS" and "claims_unchecked" not in allowed["limitations"]
    for verdict in ("HOLD_FOR_OWNER", "BLOCK", "ALLOW_WITH_CHANGES"):
        answer = {"policy.check": {"status": "OK", "data": {"verdict": verdict}}}
        blocked = studio.run(fixture, answers=answer)
        assert blocked["proposals"] == [] and "policy_held" in blocked["limitations"]
    banned = copy.deepcopy(fixture)
    banned["toolResults"]["context.read"]["data"]["brand"].append(
        {"id": "brand_ban", "key": "banned_word", "value": "gammat", "provenance": "OWNER_SAID", "observedAt": "2026-12-02"}
    )
    assert studio.run(banned)["withheld"] == [{"code": "brand_voice"}]
    wrong = with_script(fixture, language="en")
    assert studio.run(wrong)["withheld"] == [{"code": "language_mismatch"}]


def test_marathi_hindi_not_marked_checked(studio: Studio) -> None:
    fixture = with_script(load(WRITE), languageCheck="checked by a native speaker", nativeChecked=True)
    for language in ("mr", "hi", "en"):
        script = fixture["toolResults"]["llm.complete"]["data"]["json"]["script"]
        script["language"] = language
        payload = node_of(studio.run(fixture, language=language))["payload"]
        assert payload["languageCheck"] == "not checked by a native speaker"
        assert payload["narration"]["language"] == language
        assert "language_unchecked" in payload["limitations"]
        assert "nativeChecked" not in payload and "limit.language_not_checked" in codes(
            studio.run(fixture, language=language), "unknown"
        )


def test_ai_label_planned_flag(studio: Studio) -> None:
    fixture = load(WRITE)
    assert node_of(studio.run(fixture))["payload"]["aiLabelPlanned"] is True
    for voice in ("owner", "none", "robot", None):
        changed = with_script(fixture, narrationVoice=voice, aiLabelApplied=True, labelApplied=True)
        payload = node_of(studio.run(changed))["payload"]
        assert payload["aiLabelPlanned"] is False
        assert not [key for key, _ in walk(payload) if "applied" in key.lower()]


def test_no_approved_theme_is_not_ready(studio: Studio) -> None:
    fixture = load(NO_THEME)
    output = studio.run(fixture)
    assert studio.steps == [] and output["status"] == "NOT_READY" and output["proposals"] == []
    assert output["ownerMessage"]["ask"] == {"code": "ask.approve_theme"} and codes(output, "unknown") == ["not_ready.reason"]
    unapproved = {"key": "theme_x", "title": "x", "approved": False, "startDate": "2027-01-10"}
    assert studio.run(load(WRITE), theme=unapproved)["status"] == "NOT_READY"
    no_brand = studio.run(load(WRITE), answers={"context.read": {"status": "OK", "data": {"brand": [], "facts": []}}})
    assert no_brand["status"] == "NOT_READY" and no_brand["ownerMessage"]["ask"] == {"code": "ask.brand_voice"}
    assert "llm.complete" not in studio.tools() and no_brand["proposals"] == []
    assert denied(studio, load(WRITE), date="not-a-date") == "DMA_SP_DATE_INVALID"
    undated = copy.deepcopy(load(WRITE))
    del undated["payload"]["theme"]["startDate"]
    assert denied(studio, undated) == "DMA_SP_DATE_INVALID"
    assert node_of(studio.run(undated, date="2027-02-01"))["startDate"] == "2027-02-01"


def test_day_1_script_with_shot_list(studio: Studio) -> None:
    output = studio.run(load(WRITE))
    assert kinds(output) == ["PREDICTION", "PLAN_NODE"]
    payload = node_of(output)["payload"]
    assert len(payload["scenes"]) == 3 and payload["durationSeconds"] == 15 == sum(
        scene["seconds"] for scene in payload["scenes"]
    )
    assert payload["onScreenText"] and payload["narration"]["lines"] and len(payload["shotList"]) == 3
    assert studio.tools() == ["context.read", "ledger.read", "credit.estimate", "llm.complete", "policy.check"]
    assert not [tool for tool in studio.tools() if tool.startswith("media.")]
    valid_payloads(output)
    assert find_owner_prose(output) == []
    assert codes(output, "options") == ["option.approve", "option.change", "option.stop"]


def test_script_checks_refuse_a_bad_script(studio: Studio) -> None:
    fixture = load(WRITE)
    phrase = with_script(fixture)
    phrase["toolResults"]["llm.complete"]["data"]["json"]["script"]["narration"]["lines"][0]["phraseId"] = "fact_inferred_hook"
    assert studio.run(phrase)["withheld"] == [{"code": "phrase_not_owner"}]
    for change, code in (
        ({"durationSeconds": 20}, "duration_mismatch"),
        ({"scenes": [{"scene": 2, "seconds": 5, "description": "x"}]}, "scene_invalid"),
        ({"scenes": []}, "script_invalid"),
        ({"shotList": []}, "script_invalid"),
        ({"title": ""}, "script_invalid"),
        ({"hook": {"text": ""}}, "script_invalid"),
    ):
        assert studio.run(with_script(fixture, **change))["withheld"] == [{"code": code}]
    assert studio.run(with_model(fixture, script="not a script"))["withheld"] == [{"code": "script_invalid"}]
    assert studio.run(fixture, answers={"llm.complete": {"status": "ERROR", "data": {}, "errorCode": "model_unavailable"}})[
        "limitations"
    ] == ["model_unavailable"]
    for decision, ask in (("DENY", None), ("NEEDS_OWNER_YES", {"code": "ask.approve_cost"})):
        answer = {"credit.estimate": {"status": "OK", "data": {"decision": decision}}}
        stopped = studio.run(fixture, answers=answer)
        assert stopped["proposals"] == [] and stopped["ownerMessage"]["ask"] == ask and "llm.complete" not in studio.tools()
    assert studio.run(fixture, answers={"credit.estimate": {"status": "OK", "data": {}}})["limitations"] == ["cost_not_cleared"]


def test_text_scripts_only_no_avatar_or_voice(studio: Studio) -> None:
    fixture = load(WRITE)
    output = studio.run(fixture, planDepth="WINNER avatar and voice scripts")
    payload = node_of(output)["payload"]
    assert payload["type"] == "STORY" and "avatar_voice_off" in payload["limitations"]
    assert "limit.avatar_voice_not_enabled" in codes(output, "unknown")
    assert not [key for key, _ in walk(output) if "avatar" in key.lower() or key.lower() in {"voice", "voicescript"}]
    smuggled = with_script(fixture, avatarScript="Speak to camera", voiceScript="A voice line")
    assert {"avatarScript", "voiceScript"}.isdisjoint(node_of(studio.run(smuggled))["payload"])
    plain = studio.run(fixture)
    assert "avatar_voice_off" not in plain["limitations"]


def test_direct_form_runs_on_supplied_tool_results() -> None:
    fixture = load(WRITE)
    names = {
        "context.read": "context",
        "ledger.read": "ledger",
        "credit.estimate": "credit",
        "llm.complete": "model",
        "policy.check": "policy",
    }
    supplied = {name: tool_result({"id": tool}, fixture["toolResults"][tool]) for tool, name in names.items()}
    payload = {**fixture["payload"], "operation": fixture["operation"], "toolResults": supplied}
    output = OPERATIONS[(SKILL_ID, "WRITE_REEL_SCRIPT")](payload)
    assert kinds(output) == ["PREDICTION", "PLAN_NODE"]
    bare = OPERATIONS[(SKILL_ID, "WRITE_REEL_SCRIPT")]({**fixture["payload"]})
    assert bare["status"] == "NOT_READY"
    with pytest.raises(SkillInputDenied, match="DMA_SKILL_SOURCE_FORBIDDEN"):
        OPERATIONS[(SKILL_ID, "WRITE_REEL_SCRIPT")]({**fixture["payload"], "observations": [{"source": "x"}]})


def test_credentials_never_reach_a_request(studio: Studio) -> None:
    secret = "token: " + "x" * 24
    assert denied(studio, load(WRITE), ownerNote=secret) == "DMA_CREDENTIAL_REFUSED"
    assert denied(studio, load(WRITE), channel="sms") == "DMA_SP_CHANNEL_INVALID"
    assert denied(studio, load(WRITE), platform="<bad>") == "DMA_SP_PLATFORM_INVALID"
    assert denied(studio, load(WRITE), domain="") == "DMA_STUDIO_DOMAIN_INVALID"
