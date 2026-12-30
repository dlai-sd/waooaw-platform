# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md S06 (WC233-R006, R017)
# Constitutional basis: C-059 (Implementation Traceability), C-062 (AI Security)
"""Carry-forward decisions fail closed: every doubt is a rebuild."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

import release_carry_forward as rcf

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
FP = "sha256:" + "a" * 64
DIGEST = "sha256:" + "d" * 64
COMMIT = "b" * 40


def previous(**admission: Any) -> dict[str, Any]:
    record = {"disposition": "built", "input_fingerprint": FP, "original_built_at": "2026-12-29T12:00:00Z", **admission}
    return {
        "source_commit": COMMIT,
        "qualification": {"status": "pass", "github_run_id": "777"},
        "images": {"web": f"ghcr.io/dlai-sd/web@{DIGEST}"},
        "evidence": {"web": {"admission": record}},
    }


def test_an_unchanged_fresh_member_is_carried_with_its_original_identity() -> None:
    result = rcf.decide(previous(), "web", FP, NOW)
    assert result["carry"] is True
    assert result["digest"] == DIGEST
    assert (result["original_run_id"], result["original_source_commit"]) == ("777", COMMIT)


def test_a_member_carried_twice_keeps_the_first_original_identity() -> None:
    manifest = previous(
        disposition="carried-forward",
        original_run_id="555",
        original_source_commit="c" * 40,
        original_built_at="2026-12-28T12:00:00Z",
    )
    result = rcf.decide(manifest, "web", FP, NOW)
    assert (result["original_run_id"], result["original_source_commit"]) == ("555", "c" * 40)


@pytest.mark.parametrize(
    ("manifest", "fingerprint", "reason"),
    [
        (None, FP, "no previous release manifest"),
        (previous(), None, "unresolvable"),
        (previous(), "sha256:" + "e" * 64, "input fingerprint changed"),
        (previous(input_fingerprint=None), FP, "input fingerprint changed"),
        (previous(original_built_at="2026-12-01T00:00:00Z"), FP, "freshness window"),
        (previous(original_built_at=None), FP, "build time"),
        (previous(original_built_at="2026-12-31T12:00:00Z"), FP, "freshness window"),
        (previous(original_built_at="2026-12-29T12:00:00"), FP, "freshness window"),
        ({**previous(), "images": {}}, FP, "does not contain the member"),
        ({**previous(), "images": {"web": "ghcr.io/dlai-sd/web:latest"}}, FP, "malformed"),
        ({**previous(), "images": {"web": f"ghcr.io/other/web@{DIGEST}"}}, FP, "malformed"),
        ({**previous(), "source_commit": "main"}, FP, "identity"),
        ({**previous(), "qualification": {"github_run_id": "run"}}, FP, "identity"),
        ({"images": {"web": f"ghcr.io/dlai-sd/web@{DIGEST}"}, "evidence": {"web": {}}}, FP, "no admission"),
    ],
)
def test_anything_doubtful_is_a_rebuild_with_a_reason(manifest: Any, fingerprint: Any, reason: str) -> None:
    result = rcf.decide(manifest, "web", fingerprint, NOW)
    assert result["carry"] is False
    assert reason in result["reason"]


def test_the_freshness_window_is_a_parameter_not_a_loophole() -> None:
    assert rcf.decide(previous(), "web", FP, NOW, max_age=timedelta(hours=1))["carry"] is False


def test_the_admission_record_distinguishes_built_from_carried() -> None:
    carried = rcf.admission_record(rcf.decide(previous(), "web", FP, NOW), FP, "2026-12-30T12:00:00Z", "999")
    assert carried["disposition"] == "carried-forward"
    assert carried["verified_by_run"] == "999"
    assert carried["original_built_at"] == "2026-12-29T12:00:00Z", "the original build time is not restamped"
    built = rcf.admission_record({"carry": False, "reason": "x"}, FP, "2026-12-30T12:00:00Z", "999")
    assert built == {"disposition": "built", "input_fingerprint": FP, "original_built_at": "2026-12-30T12:00:00Z"}


# ── evidence check run before a carry is final ─────────────────────────────────────────────────────────────────────


def _bundle(digest: str, run: str) -> str:
    import base64
    import json

    statement = {
        "subject": [{"digest": {"sha256": digest.removeprefix("sha256:")}}],
        "predicate": {
            "runDetails": {
                "metadata": {"invocationId": f"https://github.com/dlai-sd/waooaw-platform/actions/runs/{run}/attempts/1"}
            }
        },
    }
    payload = base64.b64encode(json.dumps(statement).encode()).decode()
    return json.dumps({"dsseEnvelope": {"payload": payload}, "verificationMaterial": {"certificate": "c"}}) + "\n"


def _provenance(run: str) -> str:
    return (
        '{"linux/amd64":{"SLSA":{"buildDefinition":{"buildType":"https://mobyproject.org/buildkit@v1"},'
        f'"runDetails":{{"builder":{{"id":"https://github.com/dlai-sd/waooaw-platform/actions/runs/{run}/attempts/1"}}}}}}}}}}\n'
    )


def _check(tmp_path: Any, provenance_run: str, bundle_run: str, bundle_digest: str = DIGEST) -> int:
    import subprocess
    import sys
    from pathlib import Path

    (tmp_path / "p.json").write_text(_provenance(provenance_run), encoding="utf-8")
    (tmp_path / "b.jsonl").write_text(_bundle(bundle_digest, bundle_run), encoding="utf-8")
    script = Path(__file__).resolve().parents[2] / "scripts/release_carry_forward.py"
    return subprocess.run(
        [
            sys.executable,
            str(script),
            "check-evidence",
            "--provenance",
            str(tmp_path / "p.json"),
            "--bundle",
            str(tmp_path / "b.jsonl"),
            "--digest",
            DIGEST,
            "--original-run-id",
            "777",
        ],
        capture_output=True,
        text=True,
        check=False,
    ).returncode


def test_consistent_original_evidence_is_accepted(tmp_path: Any) -> None:
    assert _check(tmp_path, "777", "777") == 0


@pytest.mark.parametrize(
    ("provenance_run", "bundle_run", "bundle_digest"),
    [("888", "777", DIGEST), ("777", "888", DIGEST), ("777", "777", "sha256:" + "f" * 64)],
)
def test_any_inconsistency_between_the_claim_provenance_and_attestation_is_rejected(
    tmp_path: Any, provenance_run: str, bundle_run: str, bundle_digest: str
) -> None:
    assert _check(tmp_path, provenance_run, bundle_run, bundle_digest) == 1


# ── workflow wiring: the carry is never final on its own word, and never claims this run built the image ─────────────


def _publish_steps() -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    from pathlib import Path

    import yaml

    ci = yaml.safe_load((Path(__file__).resolve().parents[2] / ".github/workflows/ci.yaml").read_text(encoding="utf-8"))
    job = ci["jobs"]["publish"]
    return job, {step["name"]: step for step in job["steps"] if "name" in step}


def test_every_build_and_attestation_step_is_skipped_for_a_carried_member() -> None:
    _, steps = _publish_steps()
    for name in ("Resolve a validated candidate for this tree", "Publish attested image", "Attest published image digest"):
        assert "steps.carry.outputs.carry != 'true'" in steps[name]["if"], name


def test_a_carry_needs_verified_attestation_evidence_and_a_clean_exact_digest_scan() -> None:
    _, steps = _publish_steps()
    candidate = steps["Evaluate carry-forward candidate"]
    assert candidate["continue-on-error"] is True, "any failure falls back to a build"
    for required in ("gh attestation verify", "gh attestation download", "check-evidence", "carry-decision"):
        assert required in candidate["run"], required
    scan = steps["Scan the exact carried digest"]
    assert "@${{ steps.carry-candidate.outputs.digest }}" in scan["with"]["image-ref"], "the exact digest, not a tag"
    assert scan["with"]["exit-code"] == 1
    final = steps["Admit the carried digest into this release"]
    assert "steps.carry-scan.outcome == 'success'" in final["if"]
    assert "attest-build-provenance" not in str(final), "a carried digest is never re-attested as built by this run"


def test_the_published_digest_prefers_the_carried_one_and_the_bundle_is_the_original() -> None:
    _, steps = _publish_steps()
    assert "steps.carry.outputs.digest ||" in steps["Resolve the digest that was published"]["run"]
    assert "carry-evidence" in steps["Select successful image attestation"]["run"]


def test_publish_can_read_earlier_runs_and_the_manifest_receives_every_admission() -> None:
    from pathlib import Path

    import yaml

    job, _ = _publish_steps()
    assert job["permissions"]["actions"] == "read"
    ci = yaml.safe_load((Path(__file__).resolve().parents[2] / ".github/workflows/ci.yaml").read_text(encoding="utf-8"))
    names = {step["name"]: step for step in ci["jobs"]["release-manifest"]["steps"] if "name" in step}
    assert "--admissions release-admissions.json" in names["Create immutable registry manifest"]["run"]
    assert names["Download exact-seven release admissions"]["with"]["pattern"] == "goal006-admission-*"
