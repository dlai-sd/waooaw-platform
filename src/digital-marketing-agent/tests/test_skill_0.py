"""WC214 skill 0 (CUSTOMER_PROFILING): the first picture and its refresh, evidence and provenance, the one-question and goal-readiness guards."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §6 Skill 0 section 10 (SK-0-R001 to SK-0-R015)
# Constitutional basis: C-041, C-049, C-062, C-063, C-091

from __future__ import annotations

import copy
import json
from types import SimpleNamespace
from typing import Any

import pytest
from digital_marketing import skill_profiling as skill
from digital_marketing.operation import induction_turn, propose_goals
from digital_marketing.skill_shared_a import LAYER, finding, prediction
from digital_marketing.skills import SkillInputDenied
from digital_marketing.tool_loop import OutputGuard, SkillOperationRouter, ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError
from skill_replay_a import (
    KINDS,
    ask_code,
    check_output,
    declarations,
    load_replay,
    observed_codes,
    registry,
    replay,
    run_fixture,
    unknown_codes,
)

SKILL = "CUSTOMER_PROFILING"
SAID = "skill-0-said-weekly-observed-three.json"
NOT_CONNECTED = "skill-0-instagram-not-connected.json"
SEARCH = "skill-0-search-and-competitors-not-observable.json"
GOAL = "skill-0-owner-corrects-and-agrees-goal.json"
ALL_FIXTURES = (SAID, NOT_CONNECTED, SEARCH, GOAL)
MANDATORY = (
    "DMA-IND-001",
    "DMA-IND-002",
    "DMA-IND-003",
    "DMA-IND-004",
    "DMA-IND-005",
    "DMA-IND-006",
    "DMA-IND-007",
    "DMA-IND-008",
    "DMA-IND-010",
)


def _llm(summary: str, **prediction_fields: Any) -> dict[str, Any]:
    body: dict[str, Any] = {"summary": summary}
    if prediction_fields:
        body["prediction"] = prediction_fields
    return {"status": "OK", "data": {"text": json.dumps(body)}}


def _range(**changes: Any) -> dict[str, Any]:
    return {
        "metric": "monthly_enquiries",
        "low": 2,
        "high": 6,
        "unit": "enquiries",
        "confidence": "low",
        "horizonDays": 90,
        "basis": ["observation:obs_4c1e"],
        **changes,
    }


def test_operations_declared() -> None:
    declared = declarations(SKILL)
    for operation in ("INDUCTION_TURN", "PROPOSE_GOALS", "FIRST_PICTURE", "REFRESH_PICTURE"):
        assert declared.tools_for(SKILL, "1.0.0", operation)
    assert set(declared.tools_for(SKILL, "1.0.0", "FIRST_PICTURE")) == {
        "ledger.read",
        "context.read",
        "credit.estimate",
        "observe.read",
        "llm.complete",
        "policy.check",
    }
    assert "policy.check" in declared.tools_for(SKILL, "1.0.0", "INDUCTION_TURN")
    # an undeclared tool is refused when the request is built, and by the adapter's declares check afterwards
    builder = ToolRequestBuilder(declared, SKILL, "1.0.0", "PROPOSE_GOALS")
    with pytest.raises(ToolNotDeclaredError):
        builder(
            "observe.read",
            {"source": "site.audit", "target": {}, "question": "site_basics", "purpose": "customer_profiling"},
            "read",
            "x",
            False,
            "o",
        )
    router = SkillOperationRouter(registry(SKILL), declared, skill.OPERATIONS)
    envelope = SimpleNamespace(skill_id=SKILL, skill_version="1.0.0")
    assert router.declares(envelope, {"op": "FIRST_PICTURE"}, "observe.read")
    assert not router.declares(envelope, {"op": "FIRST_PICTURE"}, "media.render")
    assert not router.declares(envelope, {"op": "PROPOSE_GOALS"}, "observe.read")
    # the existing operations behave as before when the payload does not trigger a guard
    plain = {"engagementMode": "TRIAL", "firstTurn": True}
    assert skill.OPERATIONS[(SKILL, "INDUCTION_TURN")](copy.deepcopy(plain)) == induction_turn(copy.deepcopy(plain))
    goals = {"skills": [SKILL], "baselines": {}}
    assert skill.OPERATIONS[(SKILL, "PROPOSE_GOALS")](copy.deepcopy(goals)) == propose_goals(copy.deepcopy(goals))


def test_every_proposal_has_provenance() -> None:
    for name in (SAID, GOAL):
        _, result = run_fixture(skill, name)
        for proposal in result.output["proposals"]:
            if proposal["kind"] in {"FINDING", "PROFILE_LABEL"}:
                payload = proposal["payload"]
                assert payload["provenance"] in {"OWNER_SAID", "OBSERVED", "INFERRED"}
                assert payload["observedAt"]
                assert payload["evidenceRefs"]
    offline = {
        "operation": "FIRST_PICTURE",
        "facts": [
            {
                "key": "rating",
                "value": 4.6,
                "source": "google.place_public",
                "question": "rating",
                "observedAt": "2026-12-09T09:30:00Z",
            }
        ],
    }
    with pytest.raises(SkillInputDenied, match="DMA_PROVENANCE_MISSING"):
        skill.first_picture(offline)
    for changes in ({"observed_at": ""}, {"evidence_refs": []}, {"provenance": "CONFIRMED"}):
        arguments: dict[str, Any] = {
            "skill_id": SKILL,
            "operation": "FIRST_PICTURE",
            "key": "k",
            "title": "t",
            "body": None,
            "provenance": "OBSERVED",
            "observed_at": "2026-12-09",
            "evidence_refs": ["observation:obs_x"],
            "confidence": 0.5,
            **changes,
        }
        with pytest.raises(SkillInputDenied, match="DMA_PROVENANCE_MISSING"):
            finding(**arguments)


def test_side_effects_empty_all_operations() -> None:
    outputs = [run_fixture(skill, name)[1].output for name in ALL_FIXTURES]
    offline = {
        "operation": "FIRST_PICTURE",
        "stage": "OPEN",
        "asOf": "2026-12-09",
        "facts": [
            {
                "key": "posts_last_90d",
                "value": 3,
                "source": "instagram.connected_media",
                "question": "posting_rhythm",
                "observedAt": "2026-12-09T09:10:00Z",
                "evidenceRef": "observation:obs_4c1e",
            }
        ],
        "ownerFacts": [
            {
                "key": "posting_rhythm",
                "value": "every week",
                "provenance": "OWNER_SAID",
                "turnId": "turn_01",
                "observedAt": "2026-12-09",
            }
        ],
    }
    outputs.append(skill.first_picture(copy.deepcopy(offline)))
    outputs.append(skill.refresh_picture({**copy.deepcopy(offline), "operation": "REFRESH_PICTURE"}))
    outputs.append(
        skill.propose_goals_gated(
            {"skills": [SKILL], "requirements": [{"ref": "DMA-IND-002", "state": "MISSING", "mandatory": True}]}
        )
    )
    for output in outputs:
        assert output["sideEffects"] == []
        for proposal in output["proposals"]:
            assert not proposal.get("sideEffects")
            assert proposal["kind"] in KINDS
    check_output(outputs[-3], SKILL)
    check_output(outputs[-2], SKILL)
    tampered = copy.deepcopy(outputs[0])
    tampered["proposals"][0]["sideEffects"] = [{"type": "PUBLISH"}]
    envelope = SimpleNamespace(schema_version="1.1.0", skill_id=SKILL, correlation_id="correlation-1")
    with pytest.raises(AdapterContractError) as error:
        OutputGuard(registry(SKILL))(envelope, tampered)
    assert error.value.code == "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"


def test_prompt_layers_pinned() -> None:
    fixture = load_replay(SAID)
    result = replay(skill, SKILL, "FIRST_PICTURE", fixture["payload"], fixture["toolResults"])
    calls = [request for request in result.requests if request["tool"] == "llm.complete"]
    assert len(calls) == 1
    layers = calls[0]["args"]["promptLayers"]
    assert set(layers) == {"L3", "L4"}
    assert all(LAYER.fullmatch(value) for value in layers.values())
    assert layers["L4"] == "skill_customer_profiling@1"
    for bad in ({"L4": "skill_customer_profiling"}, {"L3": "domain.beauty@latest", "L4": "skill_customer_profiling@1"}):
        with pytest.raises(SkillInputDenied, match="prompt_version_unknown"):
            replay(skill, SKILL, "FIRST_PICTURE", {**fixture["payload"], "promptLayers": bad}, fixture["toolResults"])
    with pytest.raises(SkillInputDenied, match="DMA_PROMPT_LAYER_NOT_ALLOWED"):
        replay(
            skill,
            SKILL,
            "FIRST_PICTURE",
            {**fixture["payload"], "promptLayers": {"L1": "platform_voice@1"}},
            fixture["toolResults"],
        )

    def no_estimate(payload: dict[str, Any], fed: dict[str, Any]) -> None:
        fed["credit.estimate"] = {"status": "REFUSED", "errorCode": "credit_estimate_disabled", "data": {}}

    _, refused = run_fixture(skill, SAID, no_estimate)
    assert not [request for request in refused.requests if request["tool"] == "llm.complete"]
    assert "model.unavailable" in unknown_codes(refused.output)


def test_refresh_not_enough_data() -> None:
    fixture = load_replay(GOAL)
    payload = {key: value for key, value in fixture["payload"].items() if key != "stage"}
    payload.update({"operation": "REFRESH_PICTURE", "month": "2026-12"})
    thin = replay(skill, SKILL, "REFRESH_PICTURE", payload, fixture["toolResults"])
    assert thin.tools(0)[0] == "ledger.read"
    check_output(thin.output, SKILL)
    assert thin.output["movementRows"] is None
    assert thin.output["score"] is None
    assert "not_enough_data" in unknown_codes(thin.output)
    assert not {"DIGEST", "GOAL"} & set(thin.kinds())
    enough = copy.deepcopy(fixture["toolResults"])
    enough["ledger.read"] = {
        "status": "OK",
        "data": {
            "status": "ok",
            "movement": [
                {
                    "measure": "enquiries_per_month",
                    "baseline": 15,
                    "current": 18,
                    "source": "OWNER_CONFIRMATION",
                    "freshness": "2026-12-09",
                }
            ],
        },
    }
    moved = replay(skill, SKILL, "REFRESH_PICTURE", payload, enough)
    check_output(moved.output, SKILL)
    assert moved.output["movementRows"] == 1
    assert "not_enough_data" not in unknown_codes(moved.output)
    kinds = moved.kinds()
    assert "DIGEST" in kinds
    assert kinds.index("PREDICTION") < kinds.index("GOAL")


def test_no_credential_requested() -> None:
    fixture = load_replay(SAID)
    secret = "pass" + "word: " + "q" * 12
    for place in ("target", "window"):
        payload = copy.deepcopy(fixture["payload"])
        payload["observations"][0][place] = {"note": secret}
        with pytest.raises(SkillInputDenied, match="DMA_CREDENTIAL_REFUSED"):
            replay(skill, SKILL, "FIRST_PICTURE", payload, fixture["toolResults"])
    with pytest.raises(SkillInputDenied, match="DMA_CREDENTIAL_REFUSED"):
        replay(skill, SKILL, "FIRST_PICTURE", {**fixture["payload"], "note": secret}, fixture["toolResults"])
    with pytest.raises(SkillInputDenied, match="DMA_CREDENTIAL_REFUSED"):
        skill.first_picture({"operation": "FIRST_PICTURE", "note": secret})
    for name in ALL_FIXTURES:
        _, result = run_fixture(skill, name)
        # check_output already scans every output for any request of a password or credential
        for request in result.requests:
            assert "pass" + "word" not in json.dumps(request["args"]).lower()


def test_claims_checked_before_owner_sees_text() -> None:
    fixture = load_replay(SAID)

    def guarantee(payload: dict[str, Any], fed: dict[str, Any]) -> None:
        fed["llm.complete"] = _llm("Guaranteed glow with regular posting.", **_range())
        allow = {"status": "OK", "data": {"verdict": "ALLOW"}}
        change = {
            "status": "OK",
            "data": {
                "verdict": "ALLOW_WITH_CHANGES",
                "requiredChanges": [{"from": "Guaranteed glow", "to": "A look made for your day"}],
            },
        }
        fed["policy.check"] = [allow, change, allow]

    _, result = run_fixture(skill, SAID, guarantee)
    checks = [request for request in result.requests if request["tool"] == "policy.check"]
    assert [len(step) for step in result.steps] == [4, 1, 2, 1]
    assert all("claims.domain" in request["args"]["context"]["checks"] for request in checks)
    assert checks[1]["args"]["content"]["text"] == "Guaranteed glow with regular posting."
    assert checks[2]["args"]["content"]["text"] == "A look made for your day with regular posting."
    assert "Guaranteed" not in json.dumps(result.output)
    summary = [
        proposal
        for proposal in result.output["proposals"]
        if proposal["payload"].get("detail", {}).get("kind") == "picture_summary"
    ]
    assert summary[0]["body"] == "A look made for your day with regular posting."

    for verdict in (
        {"status": "OK", "data": {"verdict": "BLOCK"}},
        {"status": "REFUSED", "errorCode": "tool_not_available", "data": {}},
    ):

        def held(payload: dict[str, Any], fed: dict[str, Any], verdict: dict[str, Any] = verdict) -> None:
            fed["llm.complete"] = _llm("Guaranteed glow with regular posting.", **_range())
            fed["policy.check"] = [{"status": "OK", "data": {"verdict": "ALLOW"}}, verdict]

        _, blocked = run_fixture(skill, SAID, held)
        assert "Guaranteed" not in json.dumps(blocked.output)
        assert "text.held" in unknown_codes(blocked.output)
    assert fixture["toolResults"]["policy.check"]


def test_one_question_never_asks_observed() -> None:
    _, result = run_fixture(skill, SAID)
    ask = result.output["ownerMessage"]["ask"]
    assert isinstance(ask, dict)
    assert ask["code"] == "induction.ask"
    assert ask["params"]["requirementRef"] == "DMA-IND-001"
    assert ask_code(result.output) != "topic.ask"  # the rhythm was observed, so it is not asked again

    def observed_first(payload: dict[str, Any], fed: dict[str, Any]) -> None:
        fed["context.read"]["data"]["profile"] = [
            {"requirementRef": "DMA-IND-001", "provenance": "OBSERVED", "evidenceRefs": ["observation:obs_4c1e"]}
        ]

    _, skipped = run_fixture(skill, SAID, observed_first)
    assert skipped.output["ownerMessage"]["ask"]["params"]["requirementRef"] == "DMA-IND-002"

    _, not_read = run_fixture(skill, NOT_CONNECTED)
    assert not_read.output["ownerMessage"]["ask"]["params"] == {"topic": "posting_rhythm"}

    found = {
        "engagementMode": "TRIAL",
        "firstTurn": True,
        "findings": [
            {
                "requirementRef": "DMA-IND-002",
                "value": "Bridal trials",
                "source": "https://rupali.example/",
                "confidence": 0.7,
                "group": "Customers",
            }
        ],
    }
    before = induction_turn(copy.deepcopy(found))
    after = skill.induction_turn_one_question(copy.deepcopy(found))
    assert before["nextQuestion"]["requirementRef"] == "DMA-IND-002"
    assert after["nextQuestion"]["requirementRef"] == "DMA-IND-003"
    assert after["summaryState"] == before["summaryState"]
    assert after["labels"] == before["labels"]
    clean = {"engagementMode": "TRIAL", "firstTurn": True}
    assert skill.induction_turn_one_question(copy.deepcopy(clean)) == induction_turn(copy.deepcopy(clean))
    assert "policy.check" in declarations(SKILL).tools_for(SKILL, "1.0.0", "INDUCTION_TURN")


def test_goal_refused_before_owner_confirms() -> None:
    def one_open(payload: dict[str, Any], fed: dict[str, Any]) -> None:
        fed["context.read"]["data"]["profile"] = [
            {"requirementRef": ref, "state": "CONFIRMED"} for ref in MANDATORY if ref != "DMA-IND-010"
        ]

    _, result = run_fixture(skill, GOAL, one_open)
    assert result.output["status"] == "NOT_READY"
    assert result.output["pictureReady"] is False
    assert not {"GOAL", "PREDICTION"} & set(result.kinds())
    assert "goal.not_ready" in unknown_codes(result.output)
    assert result.output["ownerMessage"]["ask"]["params"]["requirementRef"] == "DMA-IND-010"

    requirements = [{"ref": ref, "state": "CONFIRMED", "mandatory": True} for ref in MANDATORY]
    requirements[3]["state"] = "MISSING"
    refused = skill.propose_goals_gated({"skills": [SKILL], "requirements": requirements})
    assert refused["status"] == "NOT_READY"
    assert refused["proposals"] == []
    assert refused["ownerMessage"]["ask"]["params"]["requirementRef"] == "DMA-IND-004"
    requirements[3]["state"] = "CONFIRMED"
    allowed = skill.propose_goals_gated({"skills": [SKILL], "requirements": requirements})
    assert [proposal["kind"] for proposal in allowed["proposals"]] == ["GOAL"]


def test_completeness_and_claims_checked_computed() -> None:
    entries: list[dict[str, Any]] = [{"requirementRef": ref, "state": "CONFIRMED"} for ref in MANDATORY[:4]]
    entries += [{"requirementRef": ref, "provenance": "OWNER_SAID"} for ref in MANDATORY[4:6]]
    entries.append({"requirementRef": MANDATORY[6], "provenance": "OBSERVED", "evidenceRefs": ["observation:obs_x"]})
    entries.append(
        {"requirementRef": MANDATORY[7], "provenance": "OBSERVED", "evidenceRefs": ["observation:obs_y"], "disputed": True}
    )
    measures = skill.profile_measures(entries)
    assert measures["mandatoryFields"] == 9
    assert measures["confirmedFields"] == 5  # four confirmed and one observed with evidence and not disputed
    assert measures["ownerSaidFields"] == 2
    assert measures["completenessPercent"] == 66.7  # (5 + 0.5 * 2) / 9: an owner-said field counts half
    assert measures["gateMet"] is False
    assert skill.profile_measures([{"requirementRef": MANDATORY[0], "provenance": "OWNER_SAID"}])["completenessPercent"] == 5.6
    everything = skill.profile_measures([{"requirementRef": ref, "state": "CONFIRMED"} for ref in MANDATORY])
    assert everything["completenessPercent"] == 100.0
    assert everything["gateMet"] is True

    said = {
        "posting_rhythm": {"value": "every week"},
        "rating": {"value": "4.5"},
        "average_booking_value": {"value": "a few thousand"},
    }
    observed = [{"key": "posts_last_90d", "value": 3, "source": "instagram.connected_media", "question": "posting_rhythm"}]
    claims = skill.claims_checked(said, observed)
    assert claims["checkableClaims"] == 2  # the booking value cannot be observed by a buildable source, so it stays out
    assert claims["notCheckableClaims"] == 1
    assert claims["checkedClaims"] == 1
    assert claims["sharePercent"] == 50.0
    assert claims["verdicts"] == {"posting_rhythm": "contradicted"}

    def model_numbers(payload: dict[str, Any], fed: dict[str, Any]) -> None:
        fed["llm.complete"] = {
            "status": "OK",
            "data": {
                "text": json.dumps(
                    {"summary": "Posting is lighter than described.", "completenessPercent": 99, "claimsCheckedPercent": 100}
                )
            },
        }

    _, result = run_fixture(skill, SAID, model_numbers)
    assert result.output["profile"]["completenessPercent"] == 0.0
    assert result.output["profile"]["mandatoryFields"] == 9
    assert result.output["claimsChecked"]["sharePercent"] == 100.0
    assert result.output["claimsChecked"]["checkableClaims"] == 1


def test_replay_search_and_competitors_not_observable() -> None:
    _, result = run_fixture(skill, SEARCH)
    assert result.sources() == ["google.place_public", "site.audit"]
    sources = {
        entry["payload"]["detail"]["source"]
        for entry in result.output["proposals"]
        if "source" in entry["payload"].get("detail", {})
    }
    assert sources == {"google.place_public", "site.audit"}
    assert result.output["score"] is None


def test_replay_instagram_not_connected() -> None:
    _, result = run_fixture(skill, NOT_CONNECTED)
    assert result.output["status"] == "PARTIAL"
    assert result.output["proposals"] == []
    assert ask_code(result.output) == "topic.ask"
    assert "fact.observed" not in observed_codes(result.output)


def test_replay_said_weekly_observed_three() -> None:
    _, result = run_fixture(skill, SAID)
    pair = [
        proposal
        for proposal in result.output["proposals"]
        if proposal["payload"].get("detail", {}).get("kind") == "claim_vs_evidence"
    ]
    assert len(pair) == 1
    detail = pair[0]["payload"]["detail"]
    assert detail["said"] == {"value": "every week", "provenance": "OWNER_SAID"}
    assert detail["observed"]["provenance"] == "OBSERVED"
    assert detail["verdict"] == "contradicted"
    assert "turn_01" in pair[0]["payload"]["evidenceRefs"]
    assert "observation:obs_4c1e" in pair[0]["payload"]["evidenceRefs"]
    assert not [proposal for proposal in result.output["proposals"] if proposal["kind"] == "PROFILE_LABEL"]


def test_replay_owner_corrects_and_agrees_goal() -> None:
    _, result = run_fixture(skill, GOAL)
    kinds = result.kinds()
    assert kinds.index("PREDICTION") < kinds.index("GOAL")
    predicted = result.output["proposals"][kinds.index("PREDICTION")]["payload"]
    assert predicted["low"] < predicted["high"]
    assert predicted["confidence"] == "low"
    assert predicted["horizonDays"] == 90
    assert predicted["basis"]
    goal = result.output["proposals"][kinds.index("GOAL")]["payload"]
    assert goal["measure"] == "enquiries_per_month"
    assert goal["baseline"] == {"value": 15, "provenance": "OWNER_SAID"}
    assert goal["target"] == 22
    assert len(goal["ladder"]) == 3
    label = result.output["proposals"][kinds.index("PROFILE_LABEL")]["payload"]
    assert label["provenance"] == "OWNER_SAID"

    for single in (_range(low=4, high=4), _range(low="few", high=6)):

        def model_single(payload: dict[str, Any], fed: dict[str, Any], single: dict[str, Any] = single) -> None:
            fed["llm.complete"] = _llm("Bridal trials are the priority.", **{**single, "basis": ["observation:obs_g1"]})

        _, refused = run_fixture(skill, GOAL, model_single)
        assert not {"PREDICTION", "GOAL"} & set(refused.kinds())
        assert "prediction.unavailable" in unknown_codes(refused.output)
    with pytest.raises(SkillInputDenied, match="DMA_PREDICTION_NOT_A_RANGE"):
        prediction(
            skill_id=SKILL,
            operation="FIRST_PICTURE",
            metric="monthly_enquiries",
            low=5,
            high=5,
            unit="enquiries",
            confidence="low",
            horizon_days=90,
            basis=["x"],
        )
