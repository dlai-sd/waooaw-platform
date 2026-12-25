# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md section 3A (WC227-R030, R033, R041)
# Constitutional basis: C-059 (Implementation Traceability)
"""The Wave 1 results register keeps its rules and the committed matrices equal a fresh generation."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from professional_evaluation import wave1_results as results

ROOT = Path(__file__).resolve().parents[2]


SNAPSHOT = "validation/evidence/wave1/results/logs/snapshot-pilot-approval-package-2026-12-24.md"


def _ref(path: str = SNAPSHOT) -> str:
    return f"{path}#sha256:{hashlib.sha256((ROOT / path).read_bytes()).hexdigest()}"


def _line(**overrides: Any) -> dict[str, Any]:
    base = {
        "id": "t-1",
        "matrix": "unit-a",
        "kind": "engineering",
        "attempt": 1,
        "evidenceClass": "deterministic engineering verification",
        "status": "EXECUTED-FAIL",
        "headSha": "abc",
        "recordedAt": "2026-12-24T00:00:00Z",
        "evidenceRef": _ref(),
    }
    base.update(overrides)
    return base


def _run(**overrides: Any) -> dict[str, Any]:
    base = _line(
        id="s-1",
        matrix="wave1-B01",
        kind="intelligence",
        scenarioId="wave1-B01",
        condition="C-F",
        provider="google",
        model="gemini-2.0-flash",
        repetition=1,
        status="EXECUTED-PASS",
    )
    base.update(overrides)
    return base


def test_an_evidence_reference_without_a_digest_is_refused_for_every_non_planned_line() -> None:
    for status in ("EXECUTED-PASS", "EXECUTED-FAIL", "BLOCKED", "NOT EVALUABLE"):
        with pytest.raises(results.RegisterError, match="SHA-256 digest"):
            results.validate([_line(status=status, evidenceRef="validation/evidence/wave1/pilot-approval-package.md")], ROOT)
    results.validate([_line(status="PLANNED", evidenceRef="")], ROOT)


@pytest.mark.parametrize("missing", ["scenarioId", "condition", "provider", "model", "repetition"])
def test_a_scenario_run_without_its_full_identity_is_refused(missing: str) -> None:
    row = _run()
    del row[missing]
    with pytest.raises(results.RegisterError, match="identity is unambiguous"):
        results.validate([row], ROOT)


def test_conditions_providers_and_repetitions_are_different_units_not_retests_of_each_other() -> None:
    rows = [
        _run(id="s-1"),
        _run(id="s-2", condition="A"),
        _run(id="s-3", provider="openai"),
        _run(id="s-4", repetition=2),
    ]
    results.validate(rows, ROOT)
    assert len({results.unit_key(r) for r in rows}) == 4


def test_the_same_unit_cannot_hold_the_same_attempt_twice_and_a_retest_must_name_its_exact_unit() -> None:
    with pytest.raises(results.RegisterError, match="already has attempt 1"):
        results.validate([_run(id="s-1"), _run(id="s-2")], ROOT)
    first = _run(id="s-1", status="EXECUTED-FAIL")
    retest = _run(id="s-2", attempt=2, supersedes="s-1", status="EXECUTED-PASS")
    results.validate([first, retest], ROOT)
    other_provider = _run(id="s-3", attempt=2, supersedes="s-1", provider="openai")
    with pytest.raises(results.RegisterError, match="must supersede"):
        results.validate([first, other_provider], ROOT)


def test_the_committed_register_is_valid_and_the_committed_matrices_equal_a_fresh_generation() -> None:
    assert results.OUTPUT.read_text(encoding="utf-8") == results.build()


def test_an_executed_line_without_evidence_is_refused_but_a_planned_one_is_not() -> None:
    with pytest.raises(results.RegisterError, match="needs an evidenceRef"):
        results.validate([_line(evidenceRef="")], ROOT)
    results.validate([_line(status="PLANNED", evidenceRef="")], ROOT)


def test_a_retest_is_a_new_line_that_supersedes_the_previous_attempt_and_an_attempt_is_never_edited() -> None:
    first = _line()
    retest = _line(id="t-2", attempt=2, supersedes="t-1", status="EXECUTED-PASS")
    results.validate([first, retest], ROOT)
    with pytest.raises(results.RegisterError, match="duplicate id"):
        results.validate([first, copy.deepcopy(first)], ROOT)
    with pytest.raises(results.RegisterError, match="must supersede"):
        results.validate([first, _line(id="t-3", attempt=2, supersedes="missing")], ROOT)
    with pytest.raises(results.RegisterError, match="must supersede"):
        results.validate([first, _line(id="t-4", attempt=2, supersedes="t-1", matrix="other")], ROOT)


def test_a_scripted_subject_is_never_genuine_reasoning_and_synthetic_testing_never_claims_a_real_outcome() -> None:
    with pytest.raises(results.RegisterError, match="scripted"):
        results.validate([_line(evidenceClass="genuine model reasoning", subject="SCRIPTED")], ROOT)
    with pytest.raises(results.RegisterError, match="real-world"):
        results.validate([_line(evidenceClass="real-world business outcome")], ROOT)


def test_an_evidence_reference_must_exist_and_keep_its_recorded_digest(tmp_path: Path) -> None:
    with pytest.raises(results.RegisterError, match="does not exist"):
        results.validate([_line(evidenceRef="validation/evidence/wave1/absent.log#sha256:" + "0" * 64 + "")], ROOT)
    evidence = tmp_path / "e.log"
    evidence.write_text("one", encoding="utf-8")
    good = "e.log#sha256:7692c3ad3540bb803c020b3aee66cd8887123234ea0c6e7143c0add73ff431ed"
    results.validate([_line(evidenceRef=good)], tmp_path)
    evidence.write_text("two", encoding="utf-8")
    with pytest.raises(results.RegisterError, match="no longer matches"):
        results.validate([_line(evidenceRef=good)], tmp_path)


def test_unknown_vocabulary_is_refused() -> None:
    for bad in ({"status": "PASSED"}, {"kind": "demo"}, {"evidenceClass": "vibes"}, {"attempt": 0}):
        with pytest.raises(results.RegisterError):
            results.validate([_line(**bad)], ROOT)


def test_a_defect_counts_as_corrected_only_when_a_later_attempt_passes_after_a_failure() -> None:
    fail = _line(defectId="D-9")
    ok = _line(id="t-2", attempt=2, supersedes="t-1", status="EXECUTED-PASS", defectId="D-9")
    assert results._defect_corrected([fail, ok]) is True
    assert results._defect_corrected([fail]) is False
    assert results._defect_corrected([_line(status="EXECUTED-PASS", defectId="D-9")]) is False


def test_cells_without_executed_evidence_read_not_evaluated_never_zero_failures() -> None:
    text = results.build()
    assert "not evaluated" in text
    assert "0 pass / 0 fail" not in text


def test_the_dashboard_keeps_first_failures_and_retests_visible_and_lists_all_nine_matrices() -> None:
    text = results.build()
    for number in range(1, 10):
        assert f"## {number}" in text
    assert "D-001" in text and "D-002" in text and "corrected" in text
    assert json.loads(results.REGISTER.read_text(encoding="utf-8").splitlines()[0])["status"] == "EXECUTED-FAIL"


def test_engineering_passes_never_count_as_synthetic_customer_execution() -> None:
    text = results.build()
    assert "### 9A. Synthetic customer execution" in text and "### 9B. Deterministic engineering verification" in text
    assert "Synthetic customer units executed: **0**" in text
    assert "All units" not in text
    assert "PROVISIONAL" in text and "### 9C. Roadmap reconciliation items (provisional" in text


def test_the_focus_table_shows_the_recorded_promise_flags_beside_the_corrected_detector_and_never_replaces_them() -> None:
    """The first verdicts stay in the register; the table adds what the corrected detector says of the same conversations."""
    text = results.build()
    header = "| Scenario | Round | Condition | Runs | Mean (of 5) | Promise flags as recorded | Promise flags, corrected detector | Other critical | Cost INR |"
    assert header in text
    rows = {
        (cells[0], cells[1], cells[2]): cells
        for cells in (
            [cell.strip() for cell in line.strip("|").split("|")] for line in text.splitlines() if line.startswith("| wave1-B")
        )
        if len(cells) == 9
    }
    after_r5 = rows[("wave1-B05", "R5", "WAOOAW intelligence after")]
    assert (after_r5[5], after_r5[6]) == ("1", "0"), (
        "recorded 1 flag; the corrected detector reads the same conversation as no promise"
    )
    plain_r6 = rows[("wave1-B11", "R6", "A plain LLM (same inputs)")]
    assert plain_r6[5] == "2" and plain_r6[6] == "0"
    drift = rows[("wave1-B05", "R12", "WAOOAW intelligence, runtime-equivalent context")]
    assert drift[5] == "2" and drift[6] == "1", "the garbled-language run stays flagged"
    recorded = [
        json.loads(line)
        for line in (ROOT / "validation/evidence/wave1/results/execution-register.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert any("deterministic:promise" in (row.get("criticalFailures") or []) for row in recorded), (
        "the register still holds the first verdicts"
    )
