# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md section 11.2 (V7, ratified 30 December 2026), WC233-R019
# Constitutional basis: C-059 (Implementation Traceability), C-062 (AI Security)
"""Trusted reuse of hosted pull request evidence on main: positive cases, and every negative case that must run the gate in full."""

from __future__ import annotations

import copy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import yaml

import main_evidence_reuse as mer

ROOT = Path(__file__).resolve().parents[2]
POLICY = yaml.safe_load((ROOT / "validation/engineering-validation.yaml").read_text(encoding="utf-8"))
REPO = "dlai-sd/waooaw-platform"
NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
HEAD = "a" * 40
BP, PY, WEB = "test-dotnet:business-platform", "test-python:ai-runtime", "test-web"
CI_WORKFLOW = f"https://github.com/{REPO}/.github/workflows/ci.yaml@refs/pull/7/merge"


def runner_of(gate: str) -> str:
    return str(POLICY["gates"][gate]["runner_id"])


RUNNERS = {runner: f"sha256:{index}" + "0" * 63 for index, runner in enumerate(sorted(POLICY["runners"]))}
ENTRIES: dict[str, tuple[str, str]] = {
    "src/business-platform/Program.cs": ("100644", "b1"),
    "tests/business-platform.Tests/A.cs": ("100644", "b2"),
    "src/ai-runtime/app.py": ("100644", "b3"),
    "web/components/Button.tsx": ("100644", "b4"),
    "web/pnpm-lock.yaml": ("100644", "b5"),
    ".github/workflows/ci.yaml": ("100644", "c1"),
    ".github/workflows/validation-plan.yaml": ("100644", "c2"),
    ".github/workflows/validation-runner-supply.yaml": ("100644", "c3"),
    ".github/actions/run-validation-gate/action.yml": ("100644", "c4"),
    "validation/engineering-validation.yaml": ("100644", "c5"),
    "scripts/validation_policy.py": ("100644", "c6"),
    "scripts/main_evidence_reuse.py": ("100644", "c9"),
    "scripts/validation_control/runner_supply.py": ("100644", "c7"),
    "docker-compose.yml": ("100644", "c8"),
    "README.md": ("100644", "d1"),
}
GOOD_RUN = {
    "id": 900,
    "event": "pull_request",
    "conclusion": "success",
    "head_sha": HEAD,
    "repository": REPO,
    "head_repository": REPO,
}
GOOD_ATTESTATION = {"verified": True, "repository": REPO, "trigger": "pull_request", "workflow": CI_WORKFLOW, "run_id": 900}
GOOD_PULL = {"number": 7, "head_sha": HEAD, "head_repository": REPO}


def evidence(**overrides: Any) -> dict[str, Any]:
    document = mer.produce_evidence(
        POLICY,
        ENTRIES,
        results={BP: "success", PY: "success", WEB: "success", "sast:csharp": "success", "dep-scan:python": "success"},
        runner_digests=RUNNERS,
        metadata={
            "repository": REPO,
            "event": "pull_request",
            "run_id": 900,
            "run_attempt": 1,
            "pr_number": 7,
            "pr_head_sha": HEAD,
        },
        now=NOW - timedelta(hours=2),
    )
    document.update(overrides)
    return document


def verify(document: Any = None, policy: dict[str, Any] | None = None, **changes: Any) -> dict[str, Any]:
    arguments: dict[str, Any] = {
        "repository": REPO,
        "pull_request": GOOD_PULL,
        "run": GOOD_RUN,
        "attestation": GOOD_ATTESTATION,
        "entries": ENTRIES,
        "runner_digests": RUNNERS,
        "diff_selected_gates": set(),
        "diff_full": False,
        "now": NOW,
    }
    arguments.update(changes)
    return mer.verify_evidence(evidence() if document is None else document, policy or POLICY, **arguments)


# ── what may be reused at all ──────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "gate",
    [
        "sast:csharp",
        "sast:python",
        "dep-scan:python",
        "dep-scan:dotnet",
        "dep-scan:typescript",
        "license-check",
        "release-qualification",
        "secrets",
        "build:web",
        "build",
        "mutation:dotnet",
        "quality:scripts",
        "author-review-gate",
    ],
)
def test_security_scans_builds_release_qualification_and_admission_are_never_reusable(gate: str) -> None:
    assert not mer.is_reusable_gate(POLICY, gate)
    assert gate not in verify()["reused"]


def test_only_the_heavy_test_gates_are_named() -> None:
    reusable = {gate for gate in POLICY["gates"] if mer.is_reusable_gate(POLICY, gate)}
    assert reusable
    assert all(gate.startswith(("test-dotnet:", "test-python:")) or gate == "test-web" for gate in reusable)


def test_the_evidence_only_ever_contains_reusable_successful_gates() -> None:
    assert set(evidence()["gates"]) == {BP, PY, WEB}
    failed = mer.produce_evidence(
        POLICY, ENTRIES, results={BP: "failure", WEB: "success"}, runner_digests=RUNNERS, metadata={"repository": REPO}, now=NOW
    )
    assert set(failed["gates"]) == {WEB}


# ── positive ───────────────────────────────────────────────────────────────────────────────────────────────────


def test_every_condition_holding_reuses_the_gates_the_pull_request_ran() -> None:
    outcome = verify()
    assert {BP, PY, WEB} <= set(outcome["reused"])
    assert outcome["reason"] == ""


def test_a_gate_the_pull_request_never_ran_is_not_reused() -> None:
    outcome = verify()
    assert "test-dotnet:constitutional-engine" in outcome["rejected"]
    assert "test-dotnet:constitutional-engine" not in outcome["reused"]


def test_a_squash_or_rebase_merge_commit_id_is_irrelevant_trees_and_digests_decide() -> None:
    assert {BP, PY, WEB} <= set(verify(entries=copy.deepcopy(ENTRIES))["reused"])


# ── negative: provenance and trust ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("document", [{}, [], "evidence", {"schema": "other", "gates": {}}, {"schema": mer.SCHEMA, "gates": []}])
def test_missing_or_malformed_evidence_runs_everything(document: Any) -> None:
    outcome = verify(document)
    assert outcome["reused"] == [] and outcome["reason"]


def test_unverified_attestation_runs_everything() -> None:
    assert verify(attestation={**GOOD_ATTESTATION, "verified": False})["reused"] == []


@pytest.mark.parametrize(
    "change",
    [
        {"trigger": "push"},
        {"trigger": "workflow_dispatch"},
        {"repository": "evil/fork"},
        {"workflow": "https://github.com/x/y/.github/workflows/other.yaml@refs/heads/main"},
        {"run_id": 1},
    ],
)
def test_an_attestation_from_the_wrong_trigger_repository_workflow_or_run_runs_everything(change: dict[str, Any]) -> None:
    assert verify(attestation={**GOOD_ATTESTATION, **change})["reused"] == []


@pytest.mark.parametrize(
    "change",
    [
        {"event": "push"},
        {"conclusion": "failure"},
        {"head_repository": "attacker/fork"},
        {"id": 901},
        {"head_sha": "e" * 40},
    ],
)
def test_a_run_that_is_not_a_successful_same_repository_pull_request_run_of_this_head_runs_everything(
    change: dict[str, Any],
) -> None:
    assert verify(run={**GOOD_RUN, **change})["reused"] == []


def test_a_fork_pull_request_head_runs_everything() -> None:
    assert verify(pull_request={**GOOD_PULL, "head_repository": "attacker/fork"})["reused"] == []


@pytest.mark.parametrize("change", [{"number": 8}, {"head_sha": "f" * 40}])
def test_evidence_for_another_pull_request_or_head_runs_everything(change: dict[str, Any]) -> None:
    assert verify(pull_request={**GOOD_PULL, **change})["reused"] == []


def test_evidence_for_another_repository_runs_everything() -> None:
    assert verify(evidence(repository="evil/repo"))["reused"] == []


def test_evidence_that_claims_a_push_event_runs_everything() -> None:
    assert verify(evidence(event="push"))["reused"] == []


# ── negative: staleness ────────────────────────────────────────────────────────────────────────────────────────


def test_expired_evidence_runs_everything() -> None:
    assert verify(evidence(produced_at=(NOW - timedelta(hours=73)).isoformat()))["reused"] == []


def test_evidence_from_the_future_or_with_no_valid_time_runs_everything() -> None:
    assert verify(evidence(produced_at=(NOW + timedelta(hours=1)).isoformat()))["reused"] == []
    assert verify(evidence(produced_at="yesterday"))["reused"] == []
    assert verify(evidence(produced_at=NOW.replace(tzinfo=None).isoformat()))["reused"] == []


# ── negative: configuration, inputs, runner, moved main ────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "path",
    [
        ".github/workflows/ci.yaml",
        "validation/engineering-validation.yaml",
        "docker-compose.yml",
        ".github/actions/run-validation-gate/action.yml",
        "scripts/validation_control/runner_supply.py",
        "scripts/validation_policy.py",
        "scripts/main_evidence_reuse.py",
    ],
)
def test_any_change_to_validation_configuration_runs_everything(path: str) -> None:
    assert verify(entries={**ENTRIES, path: ("100644", "changed")})["reused"] == []


def test_a_changed_input_of_one_gate_runs_that_gate_and_not_the_others() -> None:
    outcome = verify(entries={**ENTRIES, "src/business-platform/Program.cs": ("100644", "changed")})
    assert BP in outcome["rejected"] and BP not in outcome["reused"]
    assert {PY, WEB} <= set(outcome["reused"])


def test_a_lockfile_change_runs_the_gate_that_consumes_it() -> None:
    outcome = verify(entries={**ENTRIES, "web/pnpm-lock.yaml": ("100644", "changed")})
    assert WEB in outcome["rejected"] and {BP, PY} <= set(outcome["reused"])


def test_a_new_input_file_runs_the_gate() -> None:
    assert BP in verify(entries={**ENTRIES, "tests/business-platform.Tests/New.cs": ("100644", "n1")})["rejected"]


def test_an_unrelated_change_on_the_merged_tree_does_not_void_the_evidence() -> None:
    assert {BP, PY, WEB} <= set(verify(entries={**ENTRIES, "README.md": ("100644", "other")})["reused"])


def test_the_catalogue_impact_of_the_diff_since_the_head_decides_independently_of_the_digest() -> None:
    outcome = verify(diff_selected_gates={BP})
    assert BP in outcome["rejected"] and {PY, WEB} <= set(outcome["reused"])
    assert verify(diff_full=True)["reused"] == []


def test_a_runner_change_runs_only_the_gates_on_that_runner() -> None:
    runners = {**RUNNERS, runner_of(WEB): "sha256:" + "9" * 64}
    outcome = verify(runner_digests=runners)
    assert WEB in outcome["rejected"]
    assert {gate for gate in (BP, PY) if runner_of(gate) != runner_of(WEB)} <= set(outcome["reused"])


def test_a_missing_runner_digest_on_main_runs_the_gate() -> None:
    runners = {key: value for key, value in RUNNERS.items() if key != runner_of(BP)}
    assert BP in verify(runner_digests=runners)["rejected"]


def test_a_failed_gate_in_the_evidence_is_never_reused() -> None:
    document = evidence()
    document["gates"][BP]["result"] = "failure"
    assert BP in verify(document)["rejected"]


def test_a_forged_gate_record_with_a_wrong_input_digest_is_rejected() -> None:
    document = evidence()
    document["gates"][WEB]["input_digest"] = "sha256:" + "0" * 64
    assert WEB in verify(document)["rejected"]


# ── catalogue switch and matrices ──────────────────────────────────────────────────────────────────────────────


def test_a_disabled_catalogue_reuses_nothing() -> None:
    policy = copy.deepcopy(POLICY)
    policy["main_evidence_reuse"]["enabled"] = False
    assert verify(policy=policy)["reused"] == []


def test_a_malformed_catalogue_block_is_an_error_not_a_silent_reuse() -> None:
    with pytest.raises(mer.EvidenceError):
        mer.reuse_settings({"main_evidence_reuse": {"enabled": True, "gates": "test-web", "max_age_hours": 72}})


def test_the_matrix_loses_exactly_the_reused_gates() -> None:
    matrix = [{"service": "a", "gate": "test-dotnet:a"}, {"service": "b", "gate": "test-dotnet:b"}]
    assert mer.filter_matrix(matrix, {"test-dotnet:a"}) == [{"service": "b", "gate": "test-dotnet:b"}]
    assert mer.filter_matrix(matrix, set()) == matrix
    assert mer.filter_matrix(matrix, {"test-dotnet:a", "test-dotnet:b"}) == []


def test_the_committed_catalogue_block_is_valid_and_lists_only_test_gates() -> None:
    settings = mer.reuse_settings(POLICY)
    assert settings["enabled"] is True and settings["max_age_hours"] <= 72
    assert settings["gates"] == ["test-dotnet:*", "test-python:*", "test-web"]


# ── workflow wiring: reuse is optional, fail-closed, and never covers scans, builds, release or the nightly run ──


def _ci() -> dict[str, Any]:
    loaded = yaml.safe_load((ROOT / ".github/workflows/ci.yaml").read_text(encoding="utf-8"))
    loaded["on"] = loaded.get("on", loaded.get(True))
    return loaded


def test_the_reuse_job_runs_on_every_event_never_fails_the_run_and_only_works_on_main_pushes() -> None:
    job = _ci()["jobs"]["reuse-evidence"]
    assert job["continue-on-error"] is True
    for step in job["steps"]:
        assert "github.event_name == 'push'" in step["if"] and "refs/heads/main" in step["if"], step.get("name")
    assert next(s for s in job["steps"] if s.get("id") == "resolve")["continue-on-error"] is True
    assert job["permissions"] == {"contents": "read", "actions": "read", "attestations": "read", "pull-requests": "read"}


def test_each_heavy_test_job_falls_back_to_the_plans_own_matrix_when_nothing_is_reused() -> None:
    jobs = _ci()["jobs"]
    for name, family in (("test-dotnet", "dotnet"), ("test-python", "python")):
        assert "reuse-evidence" in jobs[name]["needs"]
        expression = f"needs.reuse-evidence.outputs.{family}_test_matrix || needs.validation-plan.outputs.{family}_test_matrix"
        assert expression in jobs[name]["if"] and expression in jobs[name]["strategy"]["matrix"]["include"]
    assert "needs.reuse-evidence.outputs.web_reused != 'true'" in jobs["test-web"]["if"]


def test_only_the_heavy_test_jobs_depend_on_the_reuse_decision() -> None:
    jobs = _ci()["jobs"]
    dependants = {name for name, job in jobs.items() if "reuse-evidence" in (job.get("needs") or [])}
    assert dependants == {"test-dotnet", "test-python", "test-web", "release-manifest", "gate-evidence"} - {"gate-evidence"}


def test_the_release_manifest_accepts_a_skipped_test_job_only_when_every_one_of_its_gates_was_reused() -> None:
    steps = {step["name"]: step for step in _ci()["jobs"]["release-manifest"]["steps"] if "name" in step}
    script = steps["Require successful exact-seven validation prerequisites"]["run"]
    assert 'test "$DOTNET_PLANNED" != "[]" && test "$DOTNET_REMAINING" = "[]"' in script
    assert 'test "$WEB_REUSED" = "true"' in script
    assert 'test "$result" = success' in script, "every other skip or failure still refuses the release"
    assert "*) return 1 ;;" in script, "only the three heavy test jobs can be reuse-skipped"
    for scan in ("SAST_RESULT", "TRIVY_RESULT", "DEPENDENCY_SCAN_RESULT", "LICENSE_RESULT", "SECRETS_RESULT", "PUBLISH_RESULT"):
        assert scan in steps["Require successful exact-seven validation prerequisites"]["env"]


def test_the_certificate_is_produced_attested_and_retained_only_for_same_repository_pull_requests() -> None:
    job = _ci()["jobs"]["gate-evidence"]
    assert "github.event_name == 'pull_request'" in job["if"]
    assert "github.event.pull_request.head.repo.full_name == github.repository" in job["if"]
    assert job["continue-on-error"] is True
    assert job["permissions"] == {"contents": "read", "actions": "read", "id-token": "write", "attestations": "write"}
    uses = [step.get("uses", "") for step in job["steps"]]
    assert any(item.startswith("actions/attest-build-provenance@") for item in uses)
    assert set(job["needs"]) >= {"test-dotnet", "test-python", "test-web"}


def test_no_new_job_installs_host_packages() -> None:
    jobs = _ci()["jobs"]
    for name in ("reuse-evidence", "gate-evidence"):
        for step in jobs[name]["steps"]:
            assert "pip install" not in step.get("run", ""), name


def test_the_nightly_run_is_a_full_inventory_that_never_reuses_publishes_or_releases() -> None:
    ci = _ci()
    triggers = ci["on"]
    assert "schedule" in triggers and "workflow_dispatch" in triggers
    group = ci["concurrency"]["group"]
    assert "nightly" in group and "github.event_name" in group, "a nightly run must not cancel or be cancelled by a main push"
    for name in ("reuse-evidence",):
        assert all("github.event_name == 'push'" in step["if"] for step in ci["jobs"][name]["steps"])
    for name in ("publish", "release-manifest", "trivy"):
        assert "github.event_name == 'push'" in ci["jobs"][name]["if"], f"{name} must not run on the nightly schedule"
    plan = (ROOT / ".github/workflows/validation-plan.yaml").read_text(encoding="utf-8")
    assert '"$EVENT_NAME" == "schedule"' in plan and "policy_event=push" in plan, "the nightly run selects the full inventory"
