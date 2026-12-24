# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §6.1
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 qualification package: rows, exact-commit binding, readiness-claim refusal, INTERIM refusal, three names, table.

Deterministic and INTERIM_SCRIPTED: the harness runs on a scripted model, the row tests are replaced by a fake runner, and
nothing here claims that any professional is competent, expertise-qualified or ready for customers.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from conftest import CATALOGUE, ROOT, build_snapshot_file

from professional_evaluation import qualify
from professional_evaluation.snapshot import load_snapshot

HEAD = "a" * 40
FOUR = {"dma", "trading", "tutor", "agriculture"}


def passing(_path: str) -> tuple[int, str]:
    return 0, "3 passed in 0.1s"


@pytest.fixture(scope="module")
def package(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    base = tmp_path_factory.mktemp("qualification")
    snapshot = build_snapshot_file(base)
    out = base / "out"
    summary = qualify.build_package(HEAD, out, runner=passing, snapshot_path=snapshot, head=HEAD)
    return {"summary": summary, "dir": out / HEAD, "snapshot": snapshot}


def rows_of(package: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {row["rowId"]: row for row in json.loads((package["dir"] / "rows.json").read_text(encoding="utf-8"))}


def test_package_has_the_four_files_and_every_row_has_a_legal_status(package: dict[str, Any]) -> None:
    for name in ("summary.json", "rows.json", "digests.json", "limitations.md"):
        assert (package["dir"] / name).is_file()
    rows = rows_of(package)
    assert set(qualify.REGISTRY) | set(qualify.BLOCKED_ROWS) | {"harness_matrix_cf_scripted"} == set(rows)
    assert {row["status"] for row in rows.values()} <= {"PASS", "FAIL", "NOT_RUN", "BLOCKED"}
    assert rows["harness_matrix_cf_scripted"]["status"] == "PASS"
    assert {item["professional"] for item in package["summary"]["matrix"]} == FOUR


def test_live_rows_are_blocked_never_omitted(package: dict[str, Any]) -> None:
    rows = rows_of(package)
    for row_id in qualify.BLOCKED_ROWS:
        assert rows[row_id]["status"] == "BLOCKED" and "credential" in rows[row_id]["reason"]
    reproposal = package["summary"]["provisionalReproposal"]
    assert reproposal["status"] == "BLOCKED" and "baseline A" in reproposal["reason"]


def test_a_required_test_file_that_is_absent_is_not_run_and_never_pass(tmp_path: Path) -> None:
    spec = ("Row", "R000", ("tests/none/test_missing.py",), (), "")
    row = qualify.registry_row("row", spec, tmp_path, passing)
    assert row["status"] == "NOT_RUN" and "absent" in row["reason"] and row["evidence"] == []


def test_present_files_are_run_and_failures_and_all_skipped_are_reported(tmp_path: Path) -> None:
    (tmp_path / "t.py").write_text("", encoding="utf-8")
    spec = ("Row", "R000", ("t.py",), ("later_*.py",), "")
    assert qualify.registry_row("row", spec, tmp_path, passing)["status"] == "PASS"
    assert qualify.registry_row("row", spec, tmp_path, lambda _p: (1, "1 failed"))["status"] == "FAIL"
    skipped = qualify.registry_row("row", spec, tmp_path, lambda _p: (0, "2 skipped"))
    assert skipped["status"] == "NOT_RUN" and skipped["optionalAbsent"] == ["later_*.py"]


def test_the_candidate_must_be_the_checked_out_commit() -> None:
    assert qualify.bind_candidate(HEAD, ROOT, head=HEAD) == (HEAD, True)
    assert qualify.bind_candidate("HEAD", ROOT, head=HEAD)[0] == HEAD
    assert qualify.bind_candidate(HEAD[:8], ROOT, head=HEAD)[0] == HEAD
    with pytest.raises(qualify.QualificationRefusedError, match="CANDIDATE_NOT_CHECKED_OUT"):
        qualify.bind_candidate("b" * 40, ROOT, head=HEAD)
    with pytest.raises(qualify.QualificationRefusedError, match="CANDIDATE_NOT_CHECKED_OUT"):
        qualify.bind_candidate("abc", ROOT, head=HEAD)


def test_the_package_records_the_exact_commit_and_refuses_a_stale_one(tmp_path: Path, package: dict[str, Any]) -> None:
    assert package["summary"]["candidate"] == HEAD and package["dir"].name == HEAD
    with pytest.raises(qualify.QualificationRefusedError):
        qualify.build_package("c" * 40, tmp_path, runner=passing, head=HEAD)


@pytest.mark.parametrize("status", ["INTERIM", "INTERIM_SCRIPTED", "interim", "", "DRAFT"])
def test_interim_or_unfinished_evidence_is_refused_as_final(status: str) -> None:
    reasons = qualify.refuse_as_final({"evidenceStatus": status, "bindingCompleteness": "FULL"})
    assert reasons and not any("BINDING" in reason for reason in reasons)


def test_admission_only_binding_is_refused_as_final_and_only_final_full_passes() -> None:
    admission = {"evidenceStatus": "FINAL", "bindingCompleteness": "ADMISSION_ONLY"}
    assert any("BINDING_NOT_FULL" in reason for reason in qualify.refuse_as_final(admission))
    assert qualify.refuse_as_final({"evidenceStatus": "FINAL"}) != []
    assert qualify.refuse_as_final({"evidenceStatus": "FINAL", "bindingCompleteness": "FULL"}) == []


def test_this_package_says_it_is_interim_scripted_and_is_refused_as_final(package: dict[str, Any]) -> None:
    summary = package["summary"]
    assert summary["evidenceStatus"] == "INTERIM_SCRIPTED" and summary["bindingCompleteness"] == "ADMISSION_ONLY"
    assert summary["finalQualification"]["accepted"] is False
    assert len(summary["finalQualification"]["refusals"]) >= 2
    assert "INTERIM_SCRIPTED" in (package["dir"] / "limitations.md").read_text(encoding="utf-8")


def test_three_qualifications_are_named_separately_and_never_merged(package: dict[str, Any]) -> None:
    quals = package["summary"]["qualifications"]
    assert list(quals) == ["core", "expertise", "customerActivation"]
    assert quals["expertise"]["gate"] == "OPEN" and quals["expertise"]["reviewers"] == "NONE_NAMED"
    assert set(quals["expertise"]["perProfessional"].values()) <= {"NOT_STARTED", qualify.CANDIDATE_LABEL}
    assert all(set(gates.values()) == {"OPEN"} for gates in quals["customerActivation"]["perProfessional"].values())
    for name in ("core-qualification.md", "expertise-qualification.md", "customer-activation.md"):
        text = (package["dir"] / name).read_text(encoding="utf-8")
        assert qualify.check_readiness_wording(text) == []
    core = (package["dir"] / "core-qualification.md").read_text(encoding="utf-8")
    assert "INTERIM_SCRIPTED" in core and "nothing about the competence" in core


@pytest.mark.parametrize(
    "text",
    [
        "The tutor is expertise-qualified.",
        "The trading professional is ready for customers.",
        "Customer-ready: agriculture.",
        "DMA is expert validated.",
        "The core result shows the DMA is competent.",
        "The digital marketing agent is competent because the core matrix passed.",
    ],
)
def test_readiness_and_competence_claims_are_refused_while_a_gate_is_open(text: str) -> None:
    assert qualify.check_readiness_wording(text)


@pytest.mark.parametrize(
    "text",
    [
        "No professional is expertise-qualified.",
        "Status: CANDIDATE - NOT EXPERT VALIDATED.",
        "Customer activation is not claimed; no professional is ready for customers.",
        "The core result says nothing about the competence of any professional.",
    ],
)
def test_honest_wording_is_allowed(text: str) -> None:
    assert qualify.check_readiness_wording(text) == []


def test_a_closed_gate_may_say_ready_but_core_is_never_dma_competence() -> None:
    assert qualify.check_readiness_wording("The tutor is ready for customers.", gates_open=False) == []
    assert qualify.check_readiness_wording("The core result proves the digital marketing agent is competent.", gates_open=False)


def test_matrix_only_runs_the_four_professionals_and_leaves_the_row_tests_to_their_gates(tmp_path: Path) -> None:
    def forbidden(_path: str) -> tuple[int, str]:
        raise AssertionError("no row test may run in --matrix-only mode")

    summary = qualify.build_package(HEAD, tmp_path, runner=forbidden, head=HEAD, run_rows=False)
    rows = {row["rowId"]: row for row in json.loads((tmp_path / HEAD / "rows.json").read_text(encoding="utf-8"))}
    assert rows["harness_matrix_cf_scripted"]["status"] == "PASS"
    assert {rows[row_id]["status"] for row_id in qualify.REGISTRY} == {"NOT_RUN"}
    assert {item["professional"] for item in summary["matrix"]} == FOUR


def test_matrix_only_without_git_is_labelled_unbound_instead_of_failing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(qualify, "git_value", lambda *_a: None)
    monkeypatch.delenv("GITHUB_SHA", raising=False)
    summary = qualify.build_package("", tmp_path, runner=passing, run_rows=False)
    assert summary["binding"] == "UNBOUND" and summary["candidate"] == "unbound"
    assert any("CANDIDATE_UNBOUND" in r for r in summary["finalQualification"]["refusals"])
    monkeypatch.setenv("GITHUB_SHA", HEAD)
    assert qualify.build_package("", tmp_path, runner=passing, run_rows=False)["candidate"] == HEAD
    with pytest.raises(qualify.QualificationRefusedError, match="EXACT_COMMIT_UNKNOWN"):
        qualify.build_package("", tmp_path, runner=passing)


def test_a_report_with_an_overclaim_stops_the_package(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(qualify, "limitations_text", lambda _summary: "# Limitations\n\nThe tutor is customer-ready.\n")
    with pytest.raises(qualify.QualificationRefusedError, match="READINESS_CLAIM"):
        qualify.build_package(HEAD, tmp_path, runner=passing, head=HEAD)
    assert not (tmp_path / HEAD).exists()


def test_the_incremental_table_has_five_checkpoints_and_never_fabricates_history(package: dict[str, Any]) -> None:
    table = package["summary"]["incrementalTable"]
    assert [cell["checkpoint"] for cell in table] == ["A", "B", "C-D", "C-E", "C-F"]
    by_name = {cell["checkpoint"]: cell for cell in table}
    assert by_name["A"]["status"] == "BLOCKED"
    retained = qualify.git_value(ROOT, "cat-file", "-e", "55881e0bd07c14d3a26b9a59f7cf695cce50eb6e^{commit}") is not None
    assert by_name["B"]["candidateSha"] == "55881e0bd07c14d3a26b9a59f7cf695cce50eb6e"
    if retained:
        assert by_name["B"]["status"] == "RECORDED"
    else:
        # A shallow clone or a worktree lacks the retained commit: the cell is honestly NOT_RUN, never fabricated as RECORDED.
        assert by_name["B"]["status"] == "NOT_RUN"
        assert by_name["B"]["reason"] == "the retained candidate commit is not present in this repository"
    assert by_name["B"]["evidencePath"] and by_name["B"]["candidateSha"] != HEAD
    # C-D and C-E are retained at their own historical commits: never the current candidate, never fabricated.
    assert by_name["C-D"]["candidateSha"] == "b2fc92d8ad2d7bba6998790f0acd357b018d6105"
    assert by_name["C-E"]["candidateSha"] == "1f669a45366f8d79a3e3e7857a8fd53dd6a87d52"
    for name in ("B", "C-D", "C-E"):
        assert by_name[name]["candidateSha"] != HEAD and by_name[name]["evidencePath"]
        assert by_name[name]["status"] in {"RECORDED", "NOT_RUN"} and by_name[name]["evidenceStatus"] == "INTERIM_SCRIPTED"
    assert by_name["C-F"]["evidenceStatus"] == "INTERIM_SCRIPTED" and by_name["C-F"]["candidateSha"] == HEAD


def _write_record(root: Path, sha: str, inputs: str) -> None:
    record = {
        "checkpoint": "B",
        "candidateSha": sha,
        "evidenceStatus": "INTERIM_SCRIPTED",
        "bindingCompleteness": "FULL",
        "snapshotDigest": "d" * 64,
        "chainHead": "",
        "inputsDigest": inputs,
    }
    path = root / qualify.HISTORY / "B" / "record.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(record), encoding="utf-8")


def _git_lookup(monkeypatch: pytest.MonkeyPatch, *, present: bool) -> None:
    monkeypatch.setattr(qualify, "git_value", lambda _root, *_args: "" if present else None)


def test_a_retained_checkpoint_is_recorded_only_when_its_commit_is_present(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_record(tmp_path, "5" * 40, "same")
    _git_lookup(monkeypatch, present=True)
    assert qualify.historical_cell("B", tmp_path, "same", HEAD)["status"] == "RECORDED"
    _git_lookup(monkeypatch, present=False)
    cell = qualify.historical_cell("B", tmp_path, "same", HEAD)
    assert cell["status"] == "NOT_RUN" and cell["reason"] == "the retained candidate commit is not present in this repository"


def test_a_present_commit_with_mismatched_inputs_is_not_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _write_record(tmp_path, "5" * 40, "recorded-inputs")
    _git_lookup(monkeypatch, present=True)
    cell = qualify.historical_cell("B", tmp_path, "other-inputs", HEAD)
    assert cell["status"] == "NOT_RUN" and "not comparable" in cell["reason"]


def test_a_declared_checkpoint_without_a_record_is_not_recorded_never_not_run_or_pass(tmp_path: Path) -> None:
    sha = "55881e0bd07c14d3a26b9a59f7cf695cce50eb6e"
    assert qualify.historical_cell("B", tmp_path, "same")["status"] == "NOT_RUN"
    manifest = tmp_path / qualify.HISTORY / qualify.CHECKPOINT_MANIFEST
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"checkpoints": {"B": {"candidateSha": sha, "status": "NOT_RECORDED", "procedure": "p"}}}))
    cell = qualify.historical_cell("B", tmp_path, "same")
    assert cell["status"] == "NOT_RECORDED" and cell["candidateSha"] == sha and cell["evidencePath"] is None
    manifest.write_text(json.dumps({"checkpoints": {"B": {"candidateSha": "short", "status": "NOT_RECORDED"}}}))
    assert qualify.historical_cell("B", tmp_path, "same")["status"] == "NOT_RUN"
    assert qualify.historical_cell("A", tmp_path, "same")["status"] == "BLOCKED"


def test_a_committed_historical_record_is_read_not_replaced(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    record = tmp_path / qualify.HISTORY / "C-D" / "record.json"
    record.parent.mkdir(parents=True)
    body = {
        "checkpoint": "C-D",
        "candidateSha": "d" * 40,
        "evidenceStatus": "INTERIM",
        "bindingCompleteness": "ADMISSION_ONLY",
        "snapshotDigest": "s",
        "chainHead": "",
        "inputsDigest": "same",
    }
    record.write_text(json.dumps(body), encoding="utf-8")
    absent = qualify.historical_cell("C-D", tmp_path, "same")
    assert absent["candidateSha"] == "d" * 40 and absent["evidenceStatus"] == "INTERIM" and absent["evidencePath"]
    assert absent["status"] == "NOT_RUN" and "retained candidate commit" in absent["reason"]  # tmp_path is not a repository
    monkeypatch.setattr(qualify, "git_value", lambda *_a: "commit")
    assert qualify.historical_cell("C-D", tmp_path, "same")["status"] == "RECORDED"
    assert "not comparable" in qualify.historical_cell("C-D", tmp_path, "other")["reason"]
    substituted = qualify.historical_cell("C-D", tmp_path, "same", current="d" * 40)
    assert substituted["status"] == "NOT_RUN" and "SUBSTITUTION_REFUSED" in substituted["reason"]
    del body["candidateSha"]
    record.write_text(json.dumps(body), encoding="utf-8")
    assert "lacks candidateSha" in qualify.historical_cell("C-D", tmp_path, "same")["reason"]


def test_digests_carry_the_snapshot_digest_and_chain_head_as_the_anchor(package: dict[str, Any]) -> None:
    digests = json.loads((package["dir"] / "digests.json").read_text(encoding="utf-8"))
    snapshot = load_snapshot(package["snapshot"], CATALOGUE)
    assert digests["sourceSha"] == HEAD
    assert digests["thresholdSnapshot"] == {
        "digest": snapshot.digest,
        "chainHead": snapshot.chain_head,
        "setVersion": snapshot.set_version,
        "committedAnchor": True,
    }
    for key in ("exportIndexDigest", "maturityInventoryDigest"):
        assert len(digests[key]) == 64
    assert digests["imageDigests"]["status"] == "NOT_BUILT_HERE"
    assert digests["manifestDigests"]["dma.planner-declaration"] != "ABSENT"


def test_loosening_below_recommended_is_listed_with_its_acknowledgement(tmp_path: Path) -> None:
    quiet = load_snapshot(build_snapshot_file(tmp_path, name="quiet.json"), CATALOGUE)
    report = qualify.threshold_report(quiet, tmp_path / "quiet.json")
    entry = report["looseningBelowRecommended"][0]
    assert entry["key"] == "runs_per_scenario" and entry["value"] == 3.0 and entry["recommended"] == 5.0
    assert entry["acknowledged"] is False and report["unacknowledgedLoosenings"] == ["runs_per_scenario"]
    assert report["floorsUnchanged"] is True and report["origin"] == "FOUNDER_EXPORT"
    steps = [{"type": "*", "key": "runs_per_scenario", "language": "*", "action": "SET", "new": 3, "old": 5, "loosening": True}]
    path = build_snapshot_file(tmp_path, steps, name="acknowledged.json")
    acknowledged = qualify.threshold_report(load_snapshot(path, CATALOGUE), path)
    assert acknowledged["looseningBelowRecommended"][0]["acknowledged"] is True
    assert acknowledged["unacknowledgedLoosenings"] == []


def test_the_initial_values_snapshot_is_labelled_and_has_no_loosening() -> None:
    assert qualify.threshold_report(qualify.initial_snapshot(CATALOGUE), None)["looseningBelowRecommended"] == []
    report = qualify.threshold_report(qualify.initial_snapshot(CATALOGUE), None)
    assert report["origin"] == "INITIAL_CATALOGUE_VALUES"
    assert report["provisionalReproposal"]["status"] == "BLOCKED" and report["provisionalReproposal"]["provisionalKeys"]
