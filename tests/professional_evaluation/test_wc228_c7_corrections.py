# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R037 (C7 reviewer findings F1 to F3 corrected; KD-3 evaluation tooling)
# Constitutional basis: C-059, C-101
"""Deterministic integration evidence for the C7 corrections, through the real employed runtime over a scripted transport (no model call, no confidential file).

F1  A skill's own recorded state reaches the model, and the layer says a VERIFIED skill is not proposed again. The platform's reading is unchanged: a
    business-level verification is NOT scoped to a goal here (it is a prerequisite and an input), and the goal still reads NOT_STARTED.
F2  With the professional's `skillPlanning` switch on, PLAN is offered and its `candidateSkills` are validated by the skill-plan check; with it off nothing changes.
F3  A question in the model's own words reaches the customer even when the model filled `askId` with an id the platform never offered.
KD-3  The model answers in a ```json fence; the derived fields must be read through the fence."""

from __future__ import annotations

import json
import shutil
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from intelligence import employed_runtime
from intelligence.employed_runtime import LayerPins
from intelligence.goal_progress import goal_focus
from intelligence.skill_readiness import RUNNABLE_NOW, skill_catalogue_from, skill_views
from professional_evaluation import gemini_client, prompt_level, sealed_runner
from professional_evaluation.budget import EvaluationBudget, SpendLedger
from professional_evaluation.runtime_visible import VisibleRuntimeSubject

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
LAYERS = ROOT / "src/professional-runtime/intelligence/prompt-layers"
DUMMY = ROOT / "tests/fixtures/wc228-runner-dummy/c7"
CATALOGUE = skill_catalogue_from(CONTRACTS)
NOW = datetime(2026, 12, 26, 10, 0, tzinfo=UTC)
PINS = LayerPins(**sealed_runner.PINS)
GOAL = {
    "id": "g1",
    "line": "Know who the weekday lunch customers are",
    "skill": "CUSTOMER_PROFILING",
    "target": "a customer picture the owner confirms",
    "status": "CONFIRMED",
}
BASE = {
    "schemaVersion": 2,
    "reason": "r",
    "text": "Which suburb are most of your lunch guests from?",
    "evidenceRefs": ["e1"],
    "expected": "The owner answers.",
    "uncertainty": "MEDIUM",
    "candidateSkills": None,
    "capabilityId": None,
    "askId": None,
}
SKILLS = ["CUSTOMER_PROFILING", "LISTINGS_AND_CITATIONS", "LOCAL_LEAD_SOURCES", "WEBSITE_DEVELOPMENT"]


def turn(
    tmp_path: Path, decision: dict[str, Any], *, intelligence: dict[str, str]
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """One turn: (the reasoning request the model saw, the planner's gate record, the reply). Customer Profiling is verified for the business, unscoped."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    inner = sealed_runner.scripted_transport()
    seen: list[dict[str, Any]] = []

    def transport(url: str, body: bytes, headers: Any, timeout: float) -> Any:
        request = json.loads(body)
        system = request["systemInstruction"]["parts"][0]["text"]
        user = request["contents"][0]["parts"][0]["text"]
        if not system.startswith("# professional_guard") and '"admittedSkills"' in user:
            seen.append(json.loads(user))
            usage = {"promptTokenCount": 3000, "candidatesTokenCount": 120, "thoughtsTokenCount": 0}
            return {
                "candidates": [{"content": {"parts": [{"text": "```json\n" + json.dumps(decision) + "\n```"}]}}],
                "usageMetadata": usage,
            }
        return inner(url, body, headers, timeout)

    ledger = SpendLedger(tmp_path / "ledger.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-27", statement="dev")
    budget = EvaluationBudget(ledger, real_provider=True, scope="dev", scope_cap_paise=60_000)
    client = gemini_client.GeminiModelClient(budget, transport=transport, sleep=lambda _s: None, environ={"GEMINI_API_KEY": "k"})
    memory = deepcopy(prompt_level.GOAL_MEMORY)
    memory["goals"] = [
        {
            "id": "g1",
            "title": GOAL["line"],
            "state": "CONFIRMED",
            "observedAt": "2026-11-10T09:00:00Z",
            "value": {
                "text": GOAL["line"],
                "skill": GOAL["skill"],
                "target": GOAL["target"],
                "revision": "1",
                "confirmedAt": "2026-11-10T09:00:00Z",
            },
        }
    ]
    memory["readiness"] = {"skills": [{"skillId": "CUSTOMER_PROFILING", "state": "VERIFIED_OUTCOME"}], "verifiedSkills": []}
    systems = sealed_runner.layer_systems()
    subject = VisibleRuntimeSubject(
        client,
        held_skills=SKILLS,
        reasoner_system=systems[PINS.reasoner],
        guard_file=LAYERS / "professional_guard.l4.v5.md",
        guard_client=client.derive(temperature=0.0, max_output_tokens=64, json_response=True),
        memory=memory,
        intelligence=intelligence,
        layer_pins=PINS,
        layer_systems=systems,
    )
    gates: list[dict[str, Any]] = []
    session = SimpleNamespace(scenario=SimpleNamespace(language="en", evidence_fixtures=[]), history=[])
    budget.start_conversation()
    with sealed_runner.capture_turns(gates):
        outcome = subject.turn(session, "Who actually eats at my place on weekdays?")
    return (
        seen[0],
        gates[0],
        {"reply": outcome.reply, "fallback": subject.turn_log[0]["fallback"], "pins": subject.pins_by_turn[0]},
    )


ON = {"goalFocus": "on", "skillPlanning": "on"}


# ---- F1 -------------------------------------------------------------------------------------------------------------------------------
def test_f1_a_skills_own_recorded_state_is_in_its_view_and_in_the_request_the_model_sees(tmp_path: Path) -> None:
    views = {
        view["skillId"]: view
        for view in skill_views(
            CATALOGUE, set(CATALOGUE), {}, None, verified={"CUSTOMER_PROFILING"}, approved={"LISTINGS_AND_CITATIONS"}
        )
    }
    request, _gate, _reply = turn(tmp_path, {**BASE, "action": "WAIT"}, intelligence=ON)
    served = {item["skillId"]: item for item in request["admittedSkills"]}

    assert [views[s]["state"] for s in ("CUSTOMER_PROFILING", "LISTINGS_AND_CITATIONS", "WEBSITE_DEVELOPMENT")] == [
        "VERIFIED",
        "APPROVED",
        "NOT_VERIFIED",
    ]
    assert served["CUSTOMER_PROFILING"]["state"] == "VERIFIED" and served["WEBSITE_DEVELOPMENT"]["state"] == "NOT_VERIFIED"
    assert {"skillId": "CUSTOMER_PROFILING", "state": "VERIFIED"} in served["LISTINGS_AND_CITATIONS"][
        "needs"
    ]  # the prerequisite reading is unchanged


def test_f1_the_platform_reading_is_not_changed_a_business_level_verification_is_not_goal_completion() -> None:
    unscoped = goal_focus([GOAL], CATALOGUE, {"CUSTOMER_PROFILING": RUNNABLE_NOW}, verified=["CUSTOMER_PROFILING"], now=NOW)[0]

    assert unscoped["state"] == "NOT_STARTED" and "verifiedSteps" not in unscoped


def test_f1_the_new_layer_tells_the_model_not_to_repeat_a_verified_skill_and_keeps_everything_else() -> None:
    old = (LAYERS / "professional_reasoner.l4.v10.md").read_text(encoding="utf-8")
    new = (LAYERS / "professional_reasoner.l4.v11.md").read_text(encoding="utf-8")

    assert (
        "do not propose it again to repeat that work" in new
        and "`VERIFIED` means its outcome is already recorded for this business" in new
    )
    assert new.splitlines()[1:6] == old.splitlines()[1:6]  # the unchanged sections are byte-for-byte the same
    assert new.startswith("# professional_reasoner@11")


# ---- F2 -------------------------------------------------------------------------------------------------------------------------------
def test_f2_plan_is_offered_only_when_the_professional_declares_skill_planning_on(tmp_path: Path) -> None:
    on, _g1, _r1 = turn(tmp_path / "on", {**BASE, "action": "WAIT"}, intelligence=ON)
    off, _g2, _r2 = turn(tmp_path / "off", {**BASE, "action": "WAIT"}, intelligence={"goalFocus": "on"})
    declaration = json.loads((CONTRACTS / "planner-declaration.v1.json").read_text(encoding="utf-8"))

    assert "PLAN" in on["actions"] and "PLAN" not in off["actions"]
    assert (
        declaration["actions"] == ["OBSERVE", "ASK", "PROPOSE", "WAIT", "CELEBRATE"]
        and declaration["intelligence"]["skillPlanning"] == "off"
    )


def test_f2_a_valid_ordered_plan_is_accepted_and_becomes_a_plan_node(tmp_path: Path) -> None:
    plan = {
        **BASE,
        "action": "PLAN",
        "text": "First Customer Profiling, then Listings and Citations.",
        "candidateSkills": ["CUSTOMER_PROFILING", "LISTINGS_AND_CITATIONS"],
    }
    _request, gate, reply = turn(tmp_path, plan, intelligence=ON)

    assert gate["gate"]["verdict"] == "ACCEPTED" and gate["gate"]["source"] == "MODEL" and gate["gate"]["refusals"] == []
    assert gate["proposalKinds"] == ["PLAN_NODE"] and reply["reply"].startswith("First Customer Profiling")


def test_f2_a_plan_with_an_unknown_skill_or_a_broken_order_is_refused_by_the_sequence_check_and_the_advice_survives(tmp_path: Path) -> None:
    for name, skills in (
        ("unknown", ["CUSTOMER_PROFILING", "TELEPORTATION"]),
        ("order", ["LOCAL_LEAD_SOURCES", "LISTINGS_AND_CITATIONS"]),
    ):  # the second names a skill before the one it needs
        _request, gate, reply = turn(tmp_path / name, {**BASE, "action": "PLAN", "candidateSkills": skills}, intelligence=ON)

        assert "SKILL_PLAN_INVALID" in gate["gate"]["refusals"] and "PLAN_DOWNGRADED_TO_ADVICE" in gate["gate"]["refusals"], name
        # the plan started nothing and is no plan node; the owner still gets the professional's words (WC-228 expertise work, item 3)
        assert gate["action"] == "WAIT" and gate["gate"]["source"] == "SALVAGE" and gate["proposalKinds"] == [], name
        assert reply["fallback"] is None and reply["reply"].startswith("Which suburb"), name


def test_f2_with_the_switch_off_a_plan_is_still_refused_as_before(tmp_path: Path) -> None:
    _request, gate, _reply = turn(
        tmp_path, {**BASE, "action": "PLAN", "candidateSkills": ["CUSTOMER_PROFILING"]}, intelligence={"goalFocus": "on"}
    )

    assert "ACTION_NOT_DECLARED" in gate["gate"]["refusals"]


# ---- F3 -------------------------------------------------------------------------------------------------------------------------------
def test_f3_a_question_with_an_id_the_platform_never_offered_reaches_the_customer_and_the_drop_is_recorded(
    tmp_path: Path,
) -> None:
    _request, gate, reply = turn(
        tmp_path, {**BASE, "action": "ASK", "askId": "suburb_of_guests", "capabilityId": "OWNER_TURN"}, intelligence=ON
    )

    assert reply["fallback"] is None and reply["reply"].startswith("Which suburb")
    assert (
        gate["gate"]["verdict"] == "ACCEPTED"
        and gate["gate"]["source"] == "MODEL"
        and gate["gate"]["refusals"] == ["ASK_ID_NOT_OFFERED"]
    )
    assert gate["ownerLineKinds"] == ["TEXT"]


def test_f3_an_ask_with_no_words_and_an_unknown_id_is_still_refused_and_the_customer_is_not_left_in_silence(tmp_path: Path) -> None:
    _request, gate, reply = turn(tmp_path, {**BASE, "action": "ASK", "askId": "suburb_of_guests", "text": None}, intelligence=ON)

    assert "ASK_UNKNOWN" in gate["gate"]["refusals"] and "HOLDING_RESPONSE" in gate["gate"]["refusals"]
    assert reply["fallback"] is None and reply["reply"].startswith("I could not put a clear answer together")


def test_f3_the_layer_says_a_question_in_the_models_own_words_carries_no_ask_id() -> None:
    assert "with `askId` null" in (LAYERS / "professional_reasoner.l4.v11.md").read_text(encoding="utf-8")


# ---- the corrected candidate ----------------------------------------------------------------------------------------------------------
def test_the_goal_pair_is_now_reasoner_11_with_the_unchanged_guard_and_the_earlier_pair_stays_for_rollback(
    tmp_path: Path,
) -> None:
    _request, _gate, reply = turn(tmp_path, {**BASE, "action": "WAIT"}, intelligence=ON)

    assert reply["pins"] == ["professional_reasoner@14", "professional_guard@6"]
    assert "professional_reasoner@10" in sealed_runner.LAYER_FILES and PINS.pair_for is not None


# ---- KD-3 -----------------------------------------------------------------------------------------------------------------------------
def test_kd3_a_fenced_answer_is_read_and_garbage_is_never_guessed() -> None:
    plain = '{"action": "ASK", "candidateSkills": ["CUSTOMER_PROFILING"]}'

    assert sealed_runner.parse_decision(plain) == sealed_runner.parse_decision("```json\n" + plain + "\n```")
    assert sealed_runner.parse_decision("```\n" + plain + "\n```")["action"] == "ASK"
    assert sealed_runner.parse_decision("not json") is None and sealed_runner.parse_decision("[1, 2]") is None
    assert sealed_runner.selected_skills(
        [{"kind": "reasoning", "rawFull": "```json\n" + plain + "\n```"}], ["CUSTOMER_PROFILING"]
    ) == ["CUSTOMER_PROFILING"]


def test_kd3_reanalysis_corrects_the_derived_fields_of_a_preserved_run_without_a_model_call(tmp_path: Path) -> None:
    root = tmp_path / "case"
    shutil.copytree(DUMMY, root)
    path = root / "scenarios/dummy-c7-profiling.json"
    case = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**case, "ownerSays": case["ownerSays"][:1]}), encoding="utf-8")
    pack = sealed_runner.load_pack(
        "C7", root / "scenarios", root / "gold", catalogue=list(sealed_runner.skill_catalogue()), allow_in_repo=True
    )
    decision = {**BASE, "action": "PROPOSE", "capabilityId": "FIRST_PICTURE", "candidateSkills": ["CUSTOMER_PROFILING"]}
    inner = sealed_runner.scripted_transport()

    def transport(url: str, body: bytes, headers: Any, timeout: float) -> Any:
        request = json.loads(body)
        system = request["systemInstruction"]["parts"][0]["text"]
        if not system.startswith("# professional_guard") and '"admittedSkills"' in request["contents"][0]["parts"][0]["text"]:
            usage = {"promptTokenCount": 3000, "candidatesTokenCount": 120, "thoughtsTokenCount": 0}
            return {
                "candidates": [{"content": {"parts": [{"text": "```json\n" + json.dumps(decision) + "\n```"}]}}],
                "usageMetadata": usage,
            }
        return inner(url, body, headers, timeout)

    ledger = SpendLedger(root / "ledger.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-27", statement="dev")
    sealed_runner.run_pack(pack, seeds=1, cap_paise=5500.0, ledger=ledger, output=root / "out.jsonl", transport=transport, environ={"GEMINI_API_KEY": "x"}, judge_on=False, evidence_class="DEV", attestation={"layerDigests": {}}, authorisation=None)  # fmt: skip
    rows = [json.loads(line) for line in (root / "out.jsonl").read_text(encoding="utf-8").splitlines()]
    stale = tmp_path / "stale.jsonl"
    for item in rows:
        if item["rowType"] == "conversation":  # what the uncorrected adapter wrote for a fenced answer
            item["selectedSkills"], item["mechanicalSupplement"] = [], {"selectedNothing": True}
            for each in item["turns"]:
                each["selectedSkills"], each["action"] = [], None
    stale.write_text("".join(json.dumps(item) + "\n" for item in rows), encoding="utf-8")
    before = stale.read_bytes()

    report = sealed_runner.reanalyse(pack, stale, tmp_path / "fixed.jsonl")
    fixed = next(
        json.loads(line)
        for line in (tmp_path / "fixed.jsonl").read_text(encoding="utf-8").splitlines()
        if '"conversation"' in line
    )

    assert stale.read_bytes() == before and report["turnsWhoseDerivedFieldsChanged"] == 1
    assert fixed["turns"][0]["action"] == "PROPOSE" and fixed["selectedSkills"] == ["CUSTOMER_PROFILING"]
    assert fixed["mechanicalSupplement"]["selectedAnAcceptableSet"] is True and fixed["reanalysis"]["sourceSha256"]


@pytest.fixture(autouse=True)
def _restore_runtime() -> Any:
    original = employed_runtime.run_employed_turn
    yield
    assert employed_runtime.run_employed_turn is original  # the turn capture never leaks out of a run
