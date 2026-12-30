# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md §4 deploy.yaml interface contract
# Constitutional basis: C-059 (Implementation Traceability)
"""Characterise the whole interface `deploy.yaml` consumes (WC233-R034).

These tests describe `origin/main` as it was before WC-233 and must keep passing for every later change: the
workflow identity and the successful-run lookup, the artifact name, the manifest schema and members, the attestation
steps, the registry permissions and the environment authorisation. An unchanged `deploy.yaml` is not evidence of
compatibility; the producer side (`ci.yaml`) and the consumer side (`environment-deployment.yaml`) are pinned here too.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from goal006_registry_manifest import BUILDER_WORKFLOW, RELEASE_MEMBERS

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"

RELEASE_PREREQUISITES = {
    "build",
    "publish",
    "publish-runner-images",
    "secrets",
    "test-dotnet",
    "test-python",
    "test-web",
    "spec-lint",
    "sast",
    "trivy",
    "dep-scan",
    "license-check",
    "constitutional-commit-gate",
    "authorization-tier-check",
}
FAIL_CLOSED_PREREQUISITES = {
    "publish",
    "publish-runner-images",
    "secrets",
    "test-dotnet",
    "test-python",
    "test-web",
    "spec-lint",
    "sast",
    "trivy",
    "dep-scan",
    "license-check",
}


def load(name: str) -> dict[str, Any]:
    loaded = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def text(name: str) -> str:
    return (WORKFLOWS / name).read_text(encoding="utf-8")


def triggers(workflow: dict[str, Any]) -> dict[str, Any]:
    # PyYAML reads the bare key `on` as the boolean True.
    return workflow.get("on", workflow.get(True))


def steps_of(workflow: dict[str, Any], job: str) -> list[dict[str, Any]]:
    return workflow["jobs"][job]["steps"]


# ── Producer: the main CI workflow identity and its successful-run discovery ─────────────────────────────────────


def test_main_ci_workflow_identity_is_the_file_deploy_looks_up() -> None:
    assert (WORKFLOWS / "ci.yaml").is_file()
    assert BUILDER_WORKFLOW == ".github/workflows/ci.yaml"
    deploy = text("deploy.yaml")
    assert "actions/workflows/ci.yaml/runs?branch=main&event=push&status=success" in deploy
    assert load("ci.yaml")["name"] == "CI — Build & Test"


def test_main_ci_still_runs_on_push_to_main_and_on_pull_requests() -> None:
    on = triggers(load("ci.yaml"))
    assert on["push"]["branches"] == ["main"]
    assert on["pull_request"]["branches"] == ["main"]


def test_release_manifest_job_publishes_only_on_a_main_push_and_requires_every_prerequisite() -> None:
    job = load("ci.yaml")["jobs"]["release-manifest"]
    assert "github.event_name == 'push'" in job["if"] and "github.ref == 'refs/heads/main'" in job["if"]
    assert set(job["needs"]) >= RELEASE_PREREQUISITES
    run = "\n".join(str(step.get("run", "")) for step in job["steps"])
    for prerequisite in FAIL_CLOSED_PREREQUISITES:
        assert f'"{prerequisite}=' in run, prerequisite
    assert 'test "$result" = success' in run  # a skipped mandatory gate is a failure, never a PASS


# ── Producer: artifact name, manifest identity, attestation, permissions ─────────────────────────────────────────


def test_exact_seven_artifact_name_and_contents() -> None:
    steps = steps_of(load("ci.yaml"), "release-manifest")
    upload = next(step for step in steps if step.get("name") == "Upload signed exact-seven release tuple")
    assert upload["uses"].startswith("actions/upload-artifact@")
    assert upload["with"]["name"] == "goal006-exact-seven-release-${{ github.sha }}"
    assert upload["with"]["if-no-files-found"] == "error"
    assert upload["with"]["retention-days"] == 90
    assert "release/goal006/registry-release-manifest.json" in upload["with"]["path"]
    assert "release/goal006/evidence" in upload["with"]["path"]
    assert "steps.attestation.outputs.bundle-path" in upload["with"]["path"]


def test_manifest_is_created_for_the_main_commit_and_run_and_is_attested() -> None:
    steps = steps_of(load("ci.yaml"), "release-manifest")
    create = next(step for step in steps if step.get("name") == "Create immutable registry manifest")
    assert "--source-commit '${{ github.sha }}'" in create["run"]
    assert "--run-id '${{ github.run_id }}'" in create["run"]
    attest = next(step for step in steps if step.get("id") == "attestation")
    assert attest["uses"].startswith("actions/attest-build-provenance@")
    assert attest["with"]["subject-path"] == "release/goal006/registry-release-manifest.json"
    permissions = load("ci.yaml")["jobs"]["release-manifest"]["permissions"]
    assert permissions == {"contents": "read", "id-token": "write", "attestations": "write"}


def test_manifest_schema_members_and_builder() -> None:
    assert RELEASE_MEMBERS == {
        "agent-runtime-adapter-digital-marketing",
        "constitutional-engine",
        "business-platform",
        "professional-runtime",
        "ai-runtime",
        "web",
        "billing-engine",
    }
    source = (ROOT / "scripts" / "goal006_registry_manifest.py").read_text(encoding="utf-8")
    assert '"schema": "waooaw.registry-release/v1"' in source
    assert 'manifest.get("immutable") is not True' in source
    assert "exactly seven" in source


def test_every_member_digest_scan_and_attestation_is_collected_per_service() -> None:
    ci = text("ci.yaml")
    for artifact in ("goal006-digest-", "goal006-scan-", "goal006-attestation-"):
        assert f"pattern: {artifact}*" in ci
    publish = load("ci.yaml")["jobs"]["publish"]
    assert publish["permissions"] == {
        "contents": "read",
        "packages": "write",
        "id-token": "write",
        "attestations": "write",
        "actions": "read",  # WC-233 S06: read the previous release manifest to carry unchanged members forward
    }
    assert "github.event_name == 'push'" in publish["if"] and "refs/heads/main" in publish["if"]
    assert text("ci.yaml").count("actions/attest-build-provenance@v2") >= 3  # service, runner, manifest


# ── Consumer: deploy.yaml dispatch authority, release selection, isolation ───────────────────────────────────────


def test_deploy_is_manual_dispatch_only_for_the_three_environments() -> None:
    deploy = load("deploy.yaml")
    on = triggers(deploy)
    assert set(on) == {"workflow_dispatch"}
    environment = on["workflow_dispatch"]["inputs"]["environment"]
    assert environment["options"] == ["demo", "uat", "prod"]
    assert on["workflow_dispatch"]["inputs"]["execution"]["options"] == ["plan", "apply"]
    assert deploy["permissions"] == {"contents": "read", "actions": "read", "id-token": "write"}
    assert deploy["concurrency"] == {
        "group": "goal006-${{ inputs.environment || 'demo' }}-deployment",
        "cancel-in-progress": False,
    }


def test_deploy_authorises_only_named_actors_on_main_and_never_applies_production() -> None:
    deploy = text("deploy.yaml")
    assert "dlai-sd|yk-dlaisd) ;;" in deploy
    assert 'test "$DISPATCH_REF" = "refs/heads/main"' in deploy
    assert 'test "$TARGET_ENVIRONMENT" != prod || test "$EXECUTION_MODE" = plan' in deploy
    assert "uat" in deploy and "latest_main_sha" in deploy


def test_deploy_selects_the_latest_main_release_and_the_named_artifact() -> None:
    deploy = text("deploy.yaml")
    assert "git/ref/heads/main" in deploy
    assert ".head_sha == $sha" in deploy
    assert 'artifact_name="goal006-exact-seven-release-$latest_main_sha"' in deploy
    assert "(.expired | not)" in deploy
    job = load("deploy.yaml")["jobs"]["deploy"]
    assert job["uses"] == "./.github/workflows/environment-deployment.yaml"
    with_ = job["with"]
    for key in ("release_run_id", "release_sha", "control_sha", "environment", "apply", "image_home"):
        assert key in with_, key


def test_environment_deployment_verifies_manifest_and_every_image_before_deploying() -> None:
    engine = text("environment-deployment.yaml")
    assert "pattern: goal006-exact-seven-release-*" in engine
    assert "--expected-source-commit '${{ inputs.release_sha }}'" in engine
    assert "--expected-run-id '${{ inputs.release_run_id }}'" in engine
    assert 'gh attestation verify "$manifest" --repo "$GITHUB_REPOSITORY"' in engine
    assert 'gh attestation verify "oci://$image" --repo "$GITHUB_REPOSITORY"' in engine
    assert "jq -r '.images | to_entries[] | .value'" in engine
    assert "goal006_ghcr_digest.py" in engine  # anonymous pull of each exact digest
    assert "registry-release-manifest.json" in engine


def test_environment_deployment_rechecks_that_the_control_sha_is_still_main() -> None:
    engine = text("environment-deployment.yaml")
    assert "latest_main_sha" in engine
    assert "test '${{ inputs.control_sha }}' = \"$latest_main_sha\"" in engine


@pytest.mark.parametrize("name", ["deploy.yaml", "environment-deployment.yaml", "ci.yaml"])
def test_the_interface_workflows_exist_and_parse(name: str) -> None:
    assert isinstance(load(name)["jobs"], dict)
