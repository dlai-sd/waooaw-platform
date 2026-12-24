# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §6.1
# Constitutional basis: C-059 (Implementation Traceability)
"""Checkpoint records: bound to the historical commit, refused on mismatch, deterministic, never substituted by a later commit."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

from professional_evaluation import qualify, record_checkpoint as record

ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.invalid",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.invalid",
    "GIT_COMMITTER_DATE": "2026-12-01T00:00:00+00:00",
    "GIT_AUTHOR_DATE": "2026-12-01T00:00:00+00:00",
}


def git(root: Path, *arguments: str) -> str:
    done = subprocess.run(["git", *arguments], cwd=root, env=ENV, capture_output=True, text=True, check=True)
    return done.stdout.strip()


def commit(root: Path, name: str, text: str) -> str:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", f"add {name}")
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path: Path) -> dict[str, Any]:
    root = tmp_path / "historical"
    root.mkdir()
    git(root, "init", "-q")
    commit(root, "tests/fixtures/professional-evaluation/scenarios/s/a.json", "{}")
    old = commit(root, "scripts/professional_evaluation/harness.py", "A = 1\n")
    return {"root": root, "old": old}


def fake_runner(_root: Path, module: str) -> dict[str, str]:
    return {f"{module}::test_one": "PASSED"}


def fake_probe(_root: Path) -> dict[str, str]:
    return {"digest": "s" * 64, "chainHead": ""}


def make(repo: dict[str, Any], checkpoint: str = "C-D", candidate: str | None = None) -> dict[str, Any]:
    return record.build_record(checkpoint, candidate or repo["old"], repo["root"], runner=fake_runner, probe=fake_probe)


def test_the_record_binds_to_the_checked_out_historical_commit(repo: dict[str, Any]) -> None:
    body = make(repo)
    assert body["candidateSha"] == repo["old"] and body["checkpoint"] == "C-D"
    assert body["evidenceStatus"] == "INTERIM_SCRIPTED" and body["bindingCompleteness"] == "ADMISSION_ONLY"
    assert body["modelProvider"] == "SCRIPTED" and body["costPaise"] == 0 and body["recordedAt"].startswith("2026-12-01")
    assert body["snapshotDigest"] == "s" * 64 and body["chainHead"] == "" and len(body["inputsDigest"]) == 64
    assert set(body["results"]) == set(record.CD_MODULES)
    assert set(make(repo, "C-E")["results"]) == set(record.CE_MODULES)


def test_a_candidate_that_is_not_head_or_a_dirty_tree_is_refused(repo: dict[str, Any]) -> None:
    other = commit(repo["root"], "scripts/professional_evaluation/later.py", "B = 2\n")
    with pytest.raises(record.RecordRefusedError, match="CANDIDATE_NOT_CHECKED_OUT"):
        make(repo)  # the declared candidate is the earlier commit but HEAD moved on
    assert make(repo, candidate=other)["candidateSha"] == other
    (repo["root"] / "scripts/professional_evaluation/harness.py").write_text("A = 2\n", encoding="utf-8")
    with pytest.raises(record.RecordRefusedError, match="WORKING_TREE_DIRTY"):
        make(repo, candidate=other)
    with pytest.raises(record.RecordRefusedError, match="CHECKPOINT_UNKNOWN"):
        record.build_record("C-F", other, repo["root"], runner=fake_runner, probe=fake_probe)


def test_the_record_is_deterministic_and_reads_only_the_commit(repo: dict[str, Any], tmp_path: Path) -> None:
    first = record.write_record(make(repo), tmp_path / "a").read_bytes()
    second = record.write_record(make(repo), tmp_path / "b").read_bytes()
    assert first == second
    assert record.write_record(make(repo), tmp_path / "a").parent.name == "C-D"
    digests = json.loads(first)["sourceDigests"]
    assert digests["scripts/professional_evaluation"] != "ABSENT" and digests[record.CD_MODULES[0]] == "ABSENT"


def test_a_module_absent_at_the_commit_is_recorded_absent_not_replaced(repo: dict[str, Any]) -> None:
    assert record.run_module(repo["root"], record.CD_MODULES[0]) == {"": "ABSENT"}


def test_main_refuses_a_mismatched_candidate_and_writes_nothing(repo: dict[str, Any], tmp_path: Path) -> None:
    out = tmp_path / "out"
    code = record.main(["--checkpoint", "C-D", "--candidate", "f" * 40, "--root", str(repo["root"]), "--out", str(out)])
    assert code == 2 and not out.exists()


def test_qualify_reads_the_record_and_refuses_the_current_candidate(repo: dict[str, Any], tmp_path: Path) -> None:
    body = make(repo)
    target = record.write_record(body, tmp_path / qualify.HISTORY)
    assert target == tmp_path / qualify.HISTORY / "C-D" / "record.json"
    cell = qualify.historical_cell("C-D", repo["root"].parent / "none", body["inputsDigest"])
    assert cell["status"] == "NOT_RUN" and "no committed immutable evidence" in cell["reason"]
    # The record is committed in a repository that holds the historical commit, so it is RECORDED when inputs match.
    committed = repo["root"]
    record.write_record(body, committed / qualify.HISTORY)
    assert qualify.historical_cell("C-D", committed, body["inputsDigest"], current="c" * 40)["status"] == "RECORDED"
    refused = qualify.historical_cell("C-D", committed, body["inputsDigest"], current=body["candidateSha"])
    assert refused["status"] == "NOT_RUN" and "SUBSTITUTION_REFUSED" in refused["reason"]
