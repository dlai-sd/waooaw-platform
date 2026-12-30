#!/usr/bin/env python3
# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md S06 (WC233-R006, R017)
# Constitutional basis: C-059 (Implementation Traceability), C-062 (AI Security)
"""Carry-forward decision for one release member, and the admission records of a release.

A member is carried forward only when the previous release's manifest proves it: the same input fingerprint, an
admission or build identity with a known original run, a build younger than the freshness window, and a digest that is
well formed. Anything missing, malformed or stale means "build". The workflow then verifies the attestation and
scans the exact digest before the carry is final; this module never trusts the manifest alone.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import goal006_registry_manifest as registry

DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
MAX_AGE = timedelta(days=7)


def _build(reason: str) -> dict[str, Any]:
    return {"carry": False, "reason": reason}


def decide(
    previous: dict[str, Any] | None,
    member: str,
    fingerprint: str | None,
    now: datetime,
    max_age: timedelta = MAX_AGE,
) -> dict[str, Any]:
    """Return ``{"carry": True, ...}`` with the original identity, or ``{"carry": False, "reason": ...}``."""
    if fingerprint is None:
        return _build("input fingerprint is unresolvable")
    if not isinstance(previous, dict):
        return _build("no previous release manifest")
    images = previous.get("images")
    evidence = previous.get("evidence")
    if not isinstance(images, dict) or not isinstance(evidence, dict) or member not in images or member not in evidence:
        return _build("previous manifest does not contain the member")
    record = evidence[member]
    admission = record.get("admission") if isinstance(record, dict) else None
    if not isinstance(admission, dict):
        return _build("previous release recorded no admission for the member")
    if admission.get("input_fingerprint") != fingerprint:
        return _build("input fingerprint changed")
    reference = str(images[member])
    digest = reference.rsplit("@", 1)[-1]
    if not DIGEST.fullmatch(digest) or not reference.startswith(f"ghcr.io/dlai-sd/{member}@"):
        return _build("previous image reference is malformed")
    built_at = admission.get("original_built_at")
    if admission.get("disposition") == "carried-forward":
        run_id, commit = admission.get("original_run_id"), admission.get("original_source_commit")
    else:
        qualification = previous.get("qualification")
        run_id = qualification.get("github_run_id") if isinstance(qualification, dict) else None
        commit = previous.get("source_commit")
    if not re.fullmatch(r"[0-9]{1,20}", str(run_id)) or not COMMIT.fullmatch(str(commit)):
        return _build("original build identity is missing or malformed")
    try:
        built = datetime.fromisoformat(str(built_at).replace("Z", "+00:00"))
    except ValueError:
        return _build("original build time is missing or malformed")
    if built.tzinfo is None or now - built > max_age or built > now + timedelta(minutes=5):
        return _build("original build is outside the freshness window")
    return {
        "carry": True,
        "reason": "fingerprint matches a fresh, attributable previous build",
        "digest": digest,
        "original_run_id": str(run_id),
        "original_source_commit": commit,
        "original_built_at": str(built_at),
    }


def admission_record(decision: dict[str, Any], fingerprint: str | None, built_at: str, verified_by_run: str) -> dict[str, Any]:
    if decision.get("carry") is True:
        return {
            "disposition": "carried-forward",
            "input_fingerprint": fingerprint,
            "original_run_id": decision["original_run_id"],
            "original_source_commit": decision["original_source_commit"],
            "original_built_at": decision["original_built_at"],
            "verified_by_run": verified_by_run,
        }
    return {"disposition": "built", "input_fingerprint": fingerprint, "original_built_at": built_at}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    decide_parser = sub.add_parser("decide")
    decide_parser.add_argument("--previous-manifest", type=Path)
    decide_parser.add_argument("--member", required=True)
    decide_parser.add_argument("--fingerprint", default="")
    admit = sub.add_parser("admit")
    admit.add_argument("--decision", type=Path, required=True)
    admit.add_argument("--fingerprint", default="")
    admit.add_argument("--built-at", required=True)
    admit.add_argument("--run-id", required=True)
    check = sub.add_parser("check-evidence")
    check.add_argument("--provenance", type=Path, required=True)
    check.add_argument("--bundle", type=Path, required=True)
    check.add_argument("--digest", required=True)
    check.add_argument("--original-run-id", required=True)
    arguments = parser.parse_args()
    if arguments.command == "check-evidence":
        # The same checks the protected verifier applies to a carried member, run before the carry is final.
        try:
            registry._validate_provenance(arguments.provenance, arguments.original_run_id)
            registry._validate_signature_bundle(arguments.bundle)
            registry._validate_attestation_binding(arguments.bundle, arguments.digest, arguments.original_run_id)
        except (ValueError, OSError) as error:
            print(f"carry evidence rejected: {error}", file=sys.stderr)
            return 1
        return 0
    fingerprint = arguments.fingerprint or None
    if arguments.command == "decide":
        previous = None
        if arguments.previous_manifest and arguments.previous_manifest.is_file():
            try:
                previous = json.loads(arguments.previous_manifest.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                previous = None
        result = decide(previous, arguments.member, fingerprint, datetime.now(UTC))
    else:
        decision = json.loads(arguments.decision.read_text(encoding="utf-8"))
        result = admission_record(decision, fingerprint, arguments.built_at, arguments.run_id)
    json.dump(result, sys.stdout, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
