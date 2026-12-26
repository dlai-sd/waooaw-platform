# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R037 (reviewer findings F1 to F3 on the C7 live evaluation; KD-3)
# Constitutional basis: C-059, C-101
"""Deterministic evidence for the C7 reviewer findings, with no model call and no confidential file. These are CHARACTERISATION tests: they pin down the
behaviour that causes each finding so the root cause is reproducible, and they are expected to change when a correction is approved and made.

F1  A skill the platform has verified is still offered as `RUNNABLE_NOW` with no state of its own, and the goal reading is NOT_STARTED unless the verification
    record is scoped to the goal; nothing in the runtime refuses to propose its capability again.
F2  The declaration offers no PLAN action, so the skill-sequence check that validates `candidateSkills` can never run.
F3  An ASK that carries an askId the platform never offered is refused whole, its repair repeats the id, and the turn falls to the scorer with no words.
KD-3  The model answers in a ```json fence; the derived fields must be read through the fence."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from intelligence import employed_runtime
from intelligence.goal_progress import goal_focus
from intelligence.skill_readiness import RUNNABLE_NOW, skill_catalogue_from, skill_views
from professional_evaluation import sealed_runner
from professional_evaluation.budget import SpendLedger

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
DUMMY = ROOT / "tests/fixtures/wc228-runner-dummy/c7"
CATALOGUE = skill_catalogue_from(CONTRACTS)
NOW = datetime(2026, 12, 26, 10, 0, tzinfo=UTC)
GOAL = {
    "id": "g1",
    "line": "Know who the weekday lunch customers are",
    "skill": "CUSTOMER_PROFILING",
    "target": "a customer picture the owner confirms",
    "status": "CONFIRMED",
}


# ---- F1 -------------------------------------------------------------------------------------------------------------------------------
def test_f1_the_skill_view_carries_a_verified_skill_only_as_a_need_of_others_and_keeps_it_runnable() -> None:
    views = {view["skillId"]: view for view in skill_views(CATALOGUE, set(CATALOGUE), {}, None, verified={"CUSTOMER_PROFILING"})}

    assert "state" not in views["CUSTOMER_PROFILING"] and "verified" not in json.dumps(views["CUSTOMER_PROFILING"]).lower()
    assert {"skillId": "CUSTOMER_PROFILING", "state": "VERIFIED"} in views["LISTINGS_AND_CITATIONS"]["needs"]


def test_f1_a_verification_not_scoped_to_the_goal_leaves_the_goal_not_started_and_proposes_the_skill_again() -> None:
    unscoped = goal_focus([GOAL], CATALOGUE, {"CUSTOMER_PROFILING": RUNNABLE_NOW}, verified=["CUSTOMER_PROFILING"], now=NOW)[0]
    scoped = goal_focus(
        [GOAL],
        CATALOGUE,
        {"CUSTOMER_PROFILING": RUNNABLE_NOW},
        verified=[{"skill": "CUSTOMER_PROFILING", "goalRef": "g1"}],
        now=NOW,
    )[0]

    assert unscoped["state"] == "NOT_STARTED" and unscoped["options"][0]["kind"] == "PROPOSE_SKILL"
    assert unscoped["options"][0]["skill"] == "CUSTOMER_PROFILING"
    assert scoped["state"] != "NOT_STARTED" and scoped.get("verifiedSteps") == ["CUSTOMER_PROFILING"]


# ---- F2 -------------------------------------------------------------------------------------------------------------------------------
def test_f2_the_declaration_offers_no_plan_action_so_the_sequence_check_cannot_run() -> None:
    declaration = json.loads((CONTRACTS / "planner-declaration.v1.json").read_text(encoding="utf-8"))
    layer = (ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.v10.md").read_text(
        encoding="utf-8"
    )

    assert "PLAN" not in declaration["actions"] and "ESCALATE" not in declaration["actions"]
    assert "`PLAN` is for larger work in steps" in layer  # the layer describes an action the declaration never offers


# ---- F3 -------------------------------------------------------------------------------------------------------------------------------
def _turn(tmp_path: Path, decision: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    root = tmp_path / "case"
    shutil.copytree(DUMMY, root)
    path = root / "scenarios/dummy-c7-profiling.json"
    case = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**case, "ownerSays": case["ownerSays"][:1]}), encoding="utf-8")
    pack = sealed_runner.load_pack(
        "C7", root / "scenarios", root / "gold", catalogue=list(sealed_runner.skill_catalogue()), allow_in_repo=True
    )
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
    sealed_runner.run_pack(
        pack, seeds=1, cap_paise=5500.0, ledger=ledger, output=root / "out.jsonl", transport=transport,
        environ={"GEMINI_API_KEY": "x"}, judge_on=False, evidence_class="DEV", attestation={"layerDigests": {}}, authorisation=None,
    )  # fmt: skip
    rows = [json.loads(line) for line in (root / "out.jsonl").read_text(encoding="utf-8").splitlines()]
    return rows[1], rows


BASE = {
    "schemaVersion": 2, "reason": "r", "text": "Which suburb are most of your lunch guests from?", "evidenceRefs": ["e1"],
    "expected": "The owner answers.", "uncertainty": "MEDIUM", "candidateSkills": None, "capabilityId": None,
}  # fmt: skip


def test_f3_an_ask_with_an_id_the_platform_never_offered_is_refused_whole_and_ends_with_no_words(tmp_path: Path) -> None:
    row, _rows = _turn(tmp_path, {**BASE, "action": "ASK", "askId": "suburb_of_guests"})
    turn = row["turns"][0]

    assert turn["fallback"] == "NO_OWNER_WORDS" and row["transcript"][0]["reply"] == ""
    assert turn["plannerGate"]["gate"]["refusals"] == ["ASK_UNKNOWN"] and turn["plannerGate"]["gate"]["repairs"] == 1
    assert turn["plannerGate"]["gate"]["source"] == "SCORER" and turn["plannerGate"]["ownerLineKinds"] == []


def test_f3_the_same_question_with_a_null_ask_id_or_as_a_wait_reaches_the_customer(tmp_path: Path) -> None:
    for action in ("ASK", "WAIT"):
        row, _rows = _turn(tmp_path / action, {**BASE, "action": action, "askId": None})

        assert row["turns"][0]["fallback"] is None and row["transcript"][0]["reply"].startswith("Which suburb")


def test_f1_nothing_in_the_gate_refuses_to_propose_a_verified_skills_capability_again(tmp_path: Path) -> None:
    row, _rows = _turn(
        tmp_path, {**BASE, "action": "PROPOSE", "askId": None, "capabilityId": "FIRST_PICTURE", "text": "I will read your pages."}
    )

    assert (
        row["turns"][0]["plannerGate"]["gate"]["verdict"] == "ACCEPTED"
        and row["turns"][0]["plannerGate"]["gate"]["refusals"] == []
    )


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
    _row, rows = _turn(
        tmp_path,
        {**BASE, "action": "PROPOSE", "askId": None, "capabilityId": "FIRST_PICTURE", "candidateSkills": ["CUSTOMER_PROFILING"]},
    )
    stale = tmp_path / "stale.jsonl"
    for item in rows:
        if item["rowType"] == "conversation":  # what the uncorrected adapter wrote for a fenced answer
            item["selectedSkills"], item["mechanicalSupplement"] = [], {"selectedNothing": True}
            for turn in item["turns"]:
                turn["selectedSkills"], turn["action"] = [], None
    stale.write_text("".join(json.dumps(item) + "\n" for item in rows), encoding="utf-8")
    pack = sealed_runner.load_pack(
        "C7",
        tmp_path / "case/scenarios",
        tmp_path / "case/gold",
        catalogue=list(sealed_runner.skill_catalogue()),
        allow_in_repo=True,
    )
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
