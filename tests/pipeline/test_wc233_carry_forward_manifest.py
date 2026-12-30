# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md S06 (WC233-R006, R017, R022)
# Constitutional basis: C-059 (Implementation Traceability), C-073 (Spec Traceability)
"""Carried-forward release members: truthful original identity, explicit admission, fail closed on any mismatch.

Covers the Founder-authorised amendment of the protected registry-manifest verifier (WC-233 section 11).
"""

from __future__ import annotations

import base64
import copy
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from goal006_registry_manifest import RELEASE_MEMBERS, create_registry_manifest, validate_registry_manifest

CURRENT, ORIGINAL = "12345", "11111"
CARRIED = "web"
FINGERPRINT = "sha256:" + "c" * 64
ROOT = Path(__file__).resolve().parents[2]


def digest(index: int) -> str:
    return "sha256:" + format(index, "x") * 64


def digests() -> dict[str, str]:
    return {member: digest(index) for index, member in enumerate(sorted(RELEASE_MEMBERS))}


def provenance(run: str) -> str:
    builder = f"https://github.com/dlai-sd/waooaw-platform/actions/runs/{run}/attempts/1"
    return json.dumps(
        {
            "linux/amd64": {
                "SLSA": {
                    "buildDefinition": {"buildType": "https://mobyproject.org/buildkit@v1"},
                    "runDetails": {"builder": {"id": builder}},
                }
            }
        }
    )


def attestation(image_digest: str, run: str) -> str:
    statement = {
        "_type": "https://in-toto.io/Statement/v1",
        "subject": [{"name": "ghcr.io/dlai-sd/x", "digest": {"sha256": image_digest.removeprefix("sha256:")}}],
        "predicateType": "https://slsa.dev/provenance/v1",
        "predicate": {
            "runDetails": {
                "metadata": {"invocationId": f"https://github.com/dlai-sd/waooaw-platform/actions/runs/{run}/attempts/1"}
            }
        },
    }
    payload = base64.b64encode(json.dumps(statement).encode()).decode()
    return json.dumps({"dsseEnvelope": {"payload": payload}, "verificationMaterial": {"certificate": "test"}})


def write(directory: Path, carried: dict[str, str] | None = None) -> dict[str, str]:
    """Write the digests and evidence; ``carried`` maps member to the original run that built it."""
    carried = carried or {}
    values = digests()
    for member, value in values.items():
        run = carried.get(member, CURRENT)
        (directory / f"{member}.digest").write_text(value, encoding="utf-8")
        (directory / f"trivy-{member}.sarif").write_text(
            '{"version":"2.1.0","runs":[{"tool":{"driver":{"name":"Trivy"}},"results":[]}]}\n', encoding="utf-8"
        )
        (directory / f"{member}.sbom.json").write_text(
            '{"linux/amd64":{"SPDX":{"SPDXID":"SPDXRef-DOCUMENT","spdxVersion":"SPDX-2.3","documentNamespace":"https://waooaw.test/sbom","packages":[]}}}\n',
            encoding="utf-8",
        )
        (directory / f"{member}.provenance.json").write_text(provenance(run) + "\n", encoding="utf-8")
        (directory / f"{member}.signature.jsonl").write_text(attestation(value, run) + "\n", encoding="utf-8")
    return values


def admissions(carried: dict[str, str] | None = None) -> dict[str, dict[str, Any]]:
    carried = carried or {}
    result: dict[str, dict[str, Any]] = {}
    for member in RELEASE_MEMBERS:
        if member in carried:
            result[member] = {
                "disposition": "carried-forward",
                "original_run_id": carried[member],
                "original_source_commit": "b" * 40,
                "input_fingerprint": FINGERPRINT,
            }
        else:
            result[member] = {"disposition": "built", "input_fingerprint": FINGERPRINT}
    return result


def manifest_for(directory: Path, carried: dict[str, str] | None = None) -> dict[str, Any]:
    write(directory, carried)
    return create_registry_manifest(directory, directory, "a" * 40, CURRENT, admissions(carried))


def violations(manifest: dict[str, Any], directory: Path) -> list[str]:
    return validate_registry_manifest(manifest, evidence_directory=directory)


# ── compatibility: nothing changes for a manifest without admissions ───────────────────────────────────────────────


def test_a_manifest_without_admissions_is_created_and_verified_exactly_as_before(tmp_path: Path) -> None:
    write(tmp_path)
    manifest = create_registry_manifest(tmp_path, tmp_path, "a" * 40, CURRENT)
    assert all("admission" not in record for record in manifest["evidence"].values())
    assert violations(manifest, tmp_path) == []


def test_a_legacy_member_whose_provenance_names_another_run_still_fails_creation(tmp_path: Path) -> None:
    write(tmp_path, {CARRIED: ORIGINAL})
    with pytest.raises(ValueError, match="invalid registry SLSA evidence"):
        create_registry_manifest(tmp_path, tmp_path, "a" * 40, CURRENT)


# ── positive: seven members, all explicitly admitted, built and carried distinguished ──────────────────────────────


def test_all_built_release_admits_every_member_as_built(tmp_path: Path) -> None:
    manifest = manifest_for(tmp_path)
    assert {record["admission"]["disposition"] for record in manifest["evidence"].values()} == {"built"}
    assert violations(manifest, tmp_path) == []


def test_a_carried_member_keeps_its_original_identity_and_the_release_admits_it(tmp_path: Path) -> None:
    manifest = manifest_for(tmp_path, {CARRIED: ORIGINAL})
    admission = manifest["evidence"][CARRIED]["admission"]
    assert admission["disposition"] == "carried-forward"
    assert admission["original_run_id"] == ORIGINAL
    assert manifest["qualification"]["github_run_id"] == CURRENT, "the release run is not restamped as the builder"
    assert manifest["images"][CARRIED].endswith(digests()[CARRIED]), "the digest is the original, immutable one"
    assert {m for m, r in manifest["evidence"].items() if r["admission"]["disposition"] == "built"} == RELEASE_MEMBERS - {CARRIED}
    assert violations(manifest, tmp_path) == []


def test_every_member_may_be_carried_forward(tmp_path: Path) -> None:
    manifest = manifest_for(tmp_path, dict.fromkeys(RELEASE_MEMBERS, ORIGINAL))
    assert violations(manifest, tmp_path) == []


# ── negative and tampering: any inconsistency fails closed ─────────────────────────────────────────────────────────


def test_a_carried_claim_the_provenance_does_not_support_is_rejected_at_creation(tmp_path: Path) -> None:
    write(tmp_path)  # evidence names the current run for every member
    with pytest.raises(ValueError, match="invalid registry SLSA evidence"):
        create_registry_manifest(tmp_path, tmp_path, "a" * 40, CURRENT, admissions({CARRIED: ORIGINAL}))


def test_an_attestation_for_another_digest_is_rejected(tmp_path: Path) -> None:
    write(tmp_path, {CARRIED: ORIGINAL})
    (tmp_path / f"{CARRIED}.signature.jsonl").write_text(attestation(digest(9), ORIGINAL) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="does not bind the digest"):
        create_registry_manifest(tmp_path, tmp_path, "a" * 40, CURRENT, admissions({CARRIED: ORIGINAL}))


def test_an_attestation_from_another_run_is_rejected(tmp_path: Path) -> None:
    write(tmp_path, {CARRIED: ORIGINAL})
    (tmp_path / f"{CARRIED}.signature.jsonl").write_text(attestation(digests()[CARRIED], "99999") + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="does not bind the digest"):
        create_registry_manifest(tmp_path, tmp_path, "a" * 40, CURRENT, admissions({CARRIED: ORIGINAL}))


def test_an_attestation_that_cannot_be_decoded_is_rejected(tmp_path: Path) -> None:
    write(tmp_path, {CARRIED: ORIGINAL})
    (tmp_path / f"{CARRIED}.signature.jsonl").write_text(
        '{"dsseEnvelope":{"payload":"test"},"verificationMaterial":{"certificate":"test"}}\n', encoding="utf-8"
    )
    with pytest.raises(ValueError, match="invalid GitHub attestation statement"):
        create_registry_manifest(tmp_path, tmp_path, "a" * 40, CURRENT, admissions({CARRIED: ORIGINAL}))


def test_a_member_cannot_be_carried_from_the_current_run(tmp_path: Path) -> None:
    write(tmp_path)
    with pytest.raises(ValueError, match="CARRIED_FROM_CURRENT_RUN"):
        create_registry_manifest(tmp_path, tmp_path, "a" * 40, CURRENT, admissions({CARRIED: CURRENT}))


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"disposition": "reused"}, "ADMISSION_DISPOSITION_INVALID"),
        ({"input_fingerprint": None}, "CARRIED_WITHOUT_FINGERPRINT"),
        ({"input_fingerprint": "md5:abc"}, "ADMISSION_FINGERPRINT_INVALID"),
        ({"original_run_id": "run-1"}, "ORIGINAL_RUN_INVALID"),
        ({"original_source_commit": "main"}, "ORIGINAL_COMMIT_INVALID"),
    ],
)
def test_an_incomplete_or_malformed_admission_is_rejected(tmp_path: Path, change: dict[str, Any], code: str) -> None:
    write(tmp_path, {CARRIED: ORIGINAL})
    bad = admissions({CARRIED: ORIGINAL})
    bad[CARRIED].update(change)
    with pytest.raises(ValueError, match=code):
        create_registry_manifest(tmp_path, tmp_path, "a" * 40, CURRENT, bad)


def test_admissions_must_cover_exactly_the_seven_members(tmp_path: Path) -> None:
    write(tmp_path)
    partial = admissions()
    del partial["billing-engine"]
    with pytest.raises(ValueError, match="exactly the seven"):
        create_registry_manifest(tmp_path, tmp_path, "a" * 40, CURRENT, partial)


def test_tampering_with_the_original_run_after_signing_is_detected_against_the_evidence(tmp_path: Path) -> None:
    manifest = manifest_for(tmp_path, {CARRIED: ORIGINAL})
    forged = copy.deepcopy(manifest)
    forged["evidence"][CARRIED]["admission"]["original_run_id"] = "22222"
    assert f"{CARRIED}:PROVENANCE_RUN_MISMATCH" in violations(forged, tmp_path)


def test_relabelling_a_built_member_as_carried_is_detected(tmp_path: Path) -> None:
    manifest = manifest_for(tmp_path)
    forged = copy.deepcopy(manifest)
    forged["evidence"][CARRIED]["admission"] = admissions({CARRIED: ORIGINAL})[CARRIED]
    assert f"{CARRIED}:PROVENANCE_RUN_MISMATCH" in violations(forged, tmp_path)


def test_substituting_a_digest_after_signing_is_detected(tmp_path: Path) -> None:
    manifest = manifest_for(tmp_path, {CARRIED: ORIGINAL})
    forged = copy.deepcopy(manifest)
    forged["images"][CARRIED] = f"ghcr.io/dlai-sd/{CARRIED}@{digest(8)}"
    assert violations(forged, tmp_path), "the evidence subject no longer matches the image"


def test_evidence_file_tampering_is_detected(tmp_path: Path) -> None:
    manifest = manifest_for(tmp_path, {CARRIED: ORIGINAL})
    (tmp_path / f"{CARRIED}.provenance.json").write_text(provenance(CURRENT) + "\n", encoding="utf-8")
    assert f"{CARRIED}:PROVENANCE_CONTENT_MISMATCH" in violations(manifest, tmp_path)


def test_a_non_mapping_admission_is_rejected(tmp_path: Path) -> None:
    manifest = manifest_for(tmp_path)
    manifest["evidence"][CARRIED]["admission"] = "carried-forward"
    assert f"{CARRIED}:ADMISSION_INVALID" in violations(manifest, tmp_path)


# ── the command line the workflow uses ─────────────────────────────────────────────────────────────────────────────


def test_the_command_line_creates_and_verifies_a_carried_manifest(tmp_path: Path) -> None:
    write(tmp_path, {CARRIED: ORIGINAL})
    (tmp_path / "admissions.json").write_text(json.dumps(admissions({CARRIED: ORIGINAL})), encoding="utf-8")
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    for path in tmp_path.iterdir():
        if path.is_file() and path.name != "admissions.json" and not path.name.endswith(".digest"):
            (evidence / path.name).write_bytes(path.read_bytes())
    output = tmp_path / "manifest.json"
    script = ROOT / "scripts/goal006_registry_manifest.py"
    created = subprocess.run(
        [
            sys.executable,
            str(script),
            str(tmp_path),
            str(evidence),
            str(output),
            "--source-commit",
            "a" * 40,
            "--run-id",
            CURRENT,
            "--admissions",
            str(tmp_path / "admissions.json"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert created.returncode == 0, created.stderr
    verified = subprocess.run(
        [
            sys.executable,
            str(script),
            "--verify-manifest",
            str(output),
            "--expected-source-commit",
            "a" * 40,
            "--expected-run-id",
            CURRENT,
            "--evidence-directory",
            str(evidence),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert verified.returncode == 0, verified.stdout
    assert json.loads(verified.stdout) == {"passed": True, "violations": []}
