# Implements: work-contracts/WC-228-dma-intelligence-engineering.md (CI/CD parity: build once, promote by digest)
# Constitutional basis: C-059 (Implementation Traceability)
"""The promotion of a validated pull-request image on merge is off by default, can only skip a build, and leaves the release attestation as it was."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = yaml.safe_load((ROOT / ".github/workflows/ci.yaml").read_text(encoding="utf-8"))
SCRIPT = ROOT / "scripts/image_promotion.sh"


def steps_of(job: str) -> list[dict[str, Any]]:
    return WORKFLOW["jobs"][job]["steps"]


def step(job: str, name: str) -> dict[str, Any]:
    return next(item for item in steps_of(job) if item.get("name") == name)


def test_the_pull_request_candidate_is_published_only_when_enabled_for_this_repository_and_never_blocks() -> None:
    login = step("build", "Log in to GHCR for the validated candidate")
    publish = step("build", "Publish the validated candidate image")

    assert "vars.WAOOAW_IMAGE_PROMOTION == 'on'" in login["if"]
    assert "github.event.pull_request.head.repo.full_name == github.repository" in login["if"]
    assert login["continue-on-error"] is True and publish["continue-on-error"] is True
    assert publish["if"] == "steps.candidate-login.outcome == 'success'"
    # it publishes only after the image was smoke-tested and scanned
    names = [item.get("name") for item in steps_of("build")]
    assert names.index("Scan pull-request image") < names.index("Log in to GHCR for the validated candidate")
    assert publish["with"]["tags"].endswith(":cand-${{ steps.candidate-key.outputs.key }}")
    assert publish["with"]["push"] is True and publish["with"]["sbom"] is True and publish["with"]["provenance"] == "mode=max"


def test_the_merge_job_builds_unless_a_validated_candidate_was_found_and_never_blocks_on_the_lookup() -> None:
    resolve = step("publish", "Resolve a validated candidate for this tree")
    build = step("publish", "Publish attested image")

    assert resolve["if"] == "vars.WAOOAW_IMAGE_PROMOTION == 'on' && steps.carry.outputs.carry != 'true'" and resolve["continue-on-error"] is True
    assert build["if"] == "steps.candidate.outputs.digest == '' && steps.carry.outputs.carry != 'true'", (
        "an absent or failed lookup leaves the output empty, so the build runs"
    )
    assert "image_promotion.sh promote" in resolve["run"] and "sha-${{ github.sha }}" in resolve["run"]


def test_every_release_step_after_publication_reads_the_digest_that_was_actually_published() -> None:
    names = [item.get("name") for item in steps_of("publish")]
    resolve = step("publish", "Resolve the digest that was published")

    assert names.index("Publish attested image") < names.index("Resolve the digest that was published")
    assert resolve["run"].count("steps.candidate.outputs.digest || steps.image.outputs.digest") == 1
    after = steps_of("publish")[names.index("Resolve the digest that was published") + 1 :]
    for item in after:
        rendered = yaml.safe_dump(item)
        assert "steps.image.outputs.digest" not in rendered, item.get("name")
    for needed in ("Attest published image digest", "Retry published image attestation", "Record immutable registry digest"):
        assert "steps.published.outputs.digest" in yaml.safe_dump(step("publish", needed)), needed


def test_the_release_is_still_attested_for_the_merge_commit_whichever_way_the_image_was_produced() -> None:
    primary = step("publish", "Attest published image digest")

    assert primary["uses"].startswith("actions/attest-build-provenance@")
    assert primary["with"]["subject-digest"] == "${{ steps.published.outputs.digest }}"
    assert (
        "id-token" in WORKFLOW["jobs"]["publish"]["permissions"] and "attestations" in WORKFLOW["jobs"]["publish"]["permissions"]
    )


def test_runner_images_are_not_part_of_the_promotion() -> None:
    for item in steps_of("publish-runner-images"):
        assert "candidate" not in yaml.safe_dump(item)


def test_the_script_refuses_a_malformed_digest_and_unknown_commands_before_touching_a_registry() -> None:
    bad = subprocess.run([str(SCRIPT), "promote", "r", "n", "sha256:abc", "t"], capture_output=True, text=True, check=False)
    unknown = subprocess.run([str(SCRIPT), "nope"], capture_output=True, text=True, check=False)

    assert bad.returncode == 2 and "not a digest" in bad.stderr
    assert unknown.returncode == 2 and "usage" in unknown.stderr


def test_the_content_key_is_the_git_tree_of_the_checked_out_commit() -> None:
    if not (ROOT / ".git").exists():
        pytest.skip(
            "the validation runner image carries the sources without a git checkout; the workflow runs this script after actions/checkout"
        )
    key = subprocess.run([str(SCRIPT), "key"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    tree = subprocess.run(
        ["git", "rev-parse", "HEAD^{tree}"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()

    assert key == tree and len(key) == 40


def test_the_local_lifecycle_gate_builds_with_the_daily_refresh_key_so_unchanged_layers_are_reused() -> None:
    gate = (ROOT / "scripts/run_goal006_runtime_lifecycle_gate.sh").read_text(encoding="utf-8")

    assert "date +%s%N" not in gate
    assert "SECURITY_REFRESH=${WAOOAW_IMAGE_REFRESH_EPOCH:-daily}-$(date -u +%Y%m%d)" in gate


def test_the_runner_supply_creates_a_builder_only_when_it_has_to_build() -> None:
    supply = yaml.safe_load((ROOT / ".github/workflows/validation-runner-supply.yaml").read_text(encoding="utf-8"))
    steps = supply["jobs"]["supply"]["steps"]
    names = [item.get("name", item.get("uses")) for item in steps]
    builder = next(item for item in steps if str(item.get("uses", "")).startswith("docker/setup-buildx-action@"))

    assert builder["if"] == "steps.resolve.outputs.hit != 'true'"
    assert (
        names.index("Resolve trusted immutable runner")
        < names.index(builder["name"])
        < names.index("Build and publish one runner on trusted miss")
    )
