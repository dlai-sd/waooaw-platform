#!/usr/bin/env python3
# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md section 11.2 (V7 amendment, ratified 30 December 2026)
# Constitutional basis: C-059 (Implementation Traceability), C-062 (AI Security)
"""Trusted reuse of hosted pull request test evidence on ``main`` (policy V7).

Only the heavy test gates named in the catalogue (``main_evidence_reuse.gates``) can be reused. Security scans, builds, release
qualification and the nightly run never are. A gate is reused only when every equivalence condition holds; any missing, stale,
unverifiable or mismatched evidence leaves the gate to run in full. Nothing here weakens a gate: it replaces a repeated run by a
verified certificate of the identical run, and an invalid certificate means the run is repeated.

``produce`` runs on the pull request after its test jobs and writes the evidence the workflow then attests. ``resolve`` runs on
``main`` and prints the gates that may be skipped. The decision itself (``verify_evidence``) is a pure function over data.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

from validation_policy import classify_paths

SCHEMA = "waooaw.hosted-gate-evidence/v1"
CATALOG = "validation/engineering-validation.yaml"
# Files that define how a gate runs. A change to any of them is a different execution environment and voids the evidence.
CONFIGURATION_FILES = (
    ".github/workflows/ci.yaml",
    ".github/workflows/validation-plan.yaml",
    ".github/workflows/validation-runner-supply.yaml",
    CATALOG,
    "scripts/validation_policy.py",
    "scripts/main_evidence_reuse.py",
    "docker-compose.yml",
)
CONFIGURATION_PREFIXES = (".github/actions/", "scripts/validation_control/")


class EvidenceError(ValueError):
    """The evidence cannot be trusted; the affected gates run in full."""


def _git(root: Path, *arguments: str) -> str:
    executable = shutil.which("git")
    if executable is None:
        raise EvidenceError("git executable is required")
    completed = subprocess.run([executable, "-C", str(root), *arguments], check=False, capture_output=True, text=True)  # noqa: S603
    if completed.returncode != 0:
        raise EvidenceError(f"git {' '.join(arguments[:2])} failed: {completed.stderr.strip()}")
    return completed.stdout


def tree_entries(root: Path, revision: str) -> dict[str, tuple[str, str]]:
    entries: dict[str, tuple[str, str]] = {}
    for line in _git(root, "ls-tree", "-r", "-z", revision).split("\0"):
        if line:
            meta, path = line.split("\t", 1)
            mode, _kind, blob = meta.split()
            entries[path] = (mode, blob)
    return entries


def _digest(payload: object) -> str:
    return "sha256:" + hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def configuration_digest(entries: dict[str, tuple[str, str]]) -> str:
    selected = {
        path: list(value)
        for path, value in sorted(entries.items())
        if path in CONFIGURATION_FILES or path.startswith(CONFIGURATION_PREFIXES)
    }
    return _digest({"schema": SCHEMA, "files": selected})


def policy_of(root: Path) -> dict[str, Any]:
    loaded = yaml.safe_load((root / CATALOG).read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise EvidenceError("validation catalogue must be a mapping")
    return loaded


def reuse_settings(policy: dict[str, Any]) -> dict[str, Any]:
    settings = policy.get("main_evidence_reuse")
    if not isinstance(settings, dict) or settings.get("enabled") is not True:
        return {"enabled": False, "gates": [], "max_age_hours": 0}
    gates = settings.get("gates")
    max_age = settings.get("max_age_hours")
    if not isinstance(gates, list) or not all(isinstance(gate, str) for gate in gates) or not isinstance(max_age, int):
        raise EvidenceError("main_evidence_reuse is malformed")
    return {"enabled": True, "gates": gates, "max_age_hours": max_age}


def is_reusable_gate(policy: dict[str, Any], gate: str) -> bool:
    settings = reuse_settings(policy)
    return bool(settings["enabled"]) and any(fnmatch.fnmatchcase(gate, pattern) for pattern in settings["gates"])


def gate_patterns(policy: dict[str, Any], gate: str) -> tuple[str, ...]:
    """Paths whose content is an input of a gate: its components, the scopes that select it, and every global trigger."""
    patterns: list[str] = list(policy.get("global_triggers", []))
    for component in policy.get("components", {}).values():
        if gate in component.get("gates", []):
            patterns.extend(component.get("paths", []))
    for scope in policy.get("scoped_paths", {}).values():
        if gate in scope.get("gates", []):
            patterns.extend(scope.get("paths", []))
    return tuple(sorted(set(patterns)))


def input_digest(policy: dict[str, Any], gate: str, entries: dict[str, tuple[str, str]]) -> str:
    patterns = gate_patterns(policy, gate)
    matched = sorted(
        (path, mode, blob)
        for path, (mode, blob) in entries.items()
        if any(fnmatch.fnmatchcase(path, pattern) for pattern in patterns)
    )
    return _digest({"gate": gate, "patterns": patterns, "entries": matched})


def produce_evidence(
    policy: dict[str, Any],
    entries: dict[str, tuple[str, str]],
    *,
    results: dict[str, str],
    runner_digests: dict[str, str],
    metadata: dict[str, Any],
    now: datetime,
) -> dict[str, Any]:
    """Evidence for the gates that ran and succeeded on this pull request head."""
    gates: dict[str, Any] = {}
    for gate, result in sorted(results.items()):
        if result != "success" or not is_reusable_gate(policy, gate):
            continue
        runner_id = policy.get("gates", {}).get(gate, {}).get("runner_id")
        digest = runner_digests.get(str(runner_id))
        if not digest:
            continue
        gates[gate] = {"result": "success", "input_digest": input_digest(policy, gate, entries), "runner_digest": digest}
    return {
        "schema": SCHEMA,
        **metadata,
        "produced_at": now.astimezone(UTC).isoformat(),
        "configuration_digest": configuration_digest(entries),
        "gates": gates,
    }


def verify_evidence(
    evidence: object,
    policy: dict[str, Any],
    *,
    repository: str,
    pull_request: dict[str, Any],
    run: dict[str, Any],
    attestation: dict[str, Any],
    entries: dict[str, tuple[str, str]],
    runner_digests: dict[str, str],
    diff_selected_gates: set[str],
    diff_full: bool,
    now: datetime,
) -> dict[str, Any]:
    """Which gates may be skipped. Every doubt is a rejection, and a rejected gate runs in full on ``main``."""
    settings = reuse_settings(policy)
    candidates = sorted(gate for gate in policy.get("gates", {}) if is_reusable_gate(policy, gate))
    reject_all = _global_rejection(evidence, settings, repository, pull_request, run, attestation, entries, now)
    if reject_all:
        return {"reused": [], "rejected": dict.fromkeys(candidates, reject_all), "reason": reject_all}
    assert isinstance(evidence, dict)
    recorded = evidence["gates"]
    reused: list[str] = []
    rejected: dict[str, str] = {}
    for gate in candidates:
        record = recorded.get(gate) if isinstance(recorded, dict) else None
        reason = _gate_rejection(policy, gate, record, entries, runner_digests, diff_selected_gates, diff_full)
        if reason:
            rejected[gate] = reason
        else:
            reused.append(gate)
    return {"reused": sorted(reused), "rejected": rejected, "reason": ""}


def _global_rejection(
    evidence: object,
    settings: dict[str, Any],
    repository: str,
    pull_request: dict[str, Any],
    run: dict[str, Any],
    attestation: dict[str, Any],
    entries: dict[str, tuple[str, str]],
    now: datetime,
) -> str:
    if not settings["enabled"]:
        return "evidence reuse is not enabled in the catalogue"
    if not isinstance(evidence, dict) or evidence.get("schema") != SCHEMA or not isinstance(evidence.get("gates"), dict):
        return "evidence is missing or malformed"
    if evidence.get("repository") != repository or evidence.get("event") != "pull_request":
        return "evidence was not issued for a pull request of this repository"
    if attestation.get("verified") is not True:
        return "evidence attestation is not verified"
    if attestation.get("repository") != repository or attestation.get("trigger") != "pull_request":
        return "attestation was not issued by a pull request run of this repository"
    if not str(attestation.get("workflow", "")).split("@")[0].endswith("/.github/workflows/ci.yaml") or attestation.get(
        "run_id"
    ) != evidence.get("run_id"):
        return "attestation is not bound to the CI workflow run named in the evidence"
    if run.get("id") != evidence.get("run_id") or run.get("event") != "pull_request" or run.get("conclusion") != "success":
        return "the producing run is not a successful pull request run"
    if run.get("repository") != repository or run.get("head_repository") != repository:
        return "the producing run is from a fork or another repository"
    if run.get("head_sha") != evidence.get("pr_head_sha") or pull_request.get("head_sha") != evidence.get("pr_head_sha"):
        return "evidence is not for the head of the merged pull request"
    if pull_request.get("number") != evidence.get("pr_number") or pull_request.get("head_repository") != repository:
        return "evidence is not for the merged pull request"
    try:
        produced = datetime.fromisoformat(str(evidence.get("produced_at")))
    except ValueError:
        return "evidence has no valid production time"
    if (
        produced.tzinfo is None
        or produced > now + timedelta(minutes=5)
        or now - produced > timedelta(hours=settings["max_age_hours"])
    ):
        return "evidence is stale or from the future"
    if evidence.get("configuration_digest") != configuration_digest(entries):
        return "validation configuration changed since the evidence was produced"
    return ""


def _gate_rejection(
    policy: dict[str, Any],
    gate: str,
    record: object,
    entries: dict[str, tuple[str, str]],
    runner_digests: dict[str, str],
    diff_selected_gates: set[str],
    diff_full: bool,
) -> str:
    if not isinstance(record, dict) or record.get("result") != "success":
        return "no successful pull request result for the gate"
    if diff_full or gate in diff_selected_gates:
        return "the merged tree changed an input of the gate since the pull request head"
    if record.get("input_digest") != input_digest(policy, gate, entries):
        return "gate input digest differs on the merged tree"
    runner_id = str(policy.get("gates", {}).get(gate, {}).get("runner_id"))
    if not runner_digests.get(runner_id) or record.get("runner_digest") != runner_digests[runner_id]:
        return "runner identity differs"
    return ""


def filter_matrix(matrix: list[dict[str, Any]], reused: set[str]) -> list[dict[str, Any]]:
    return [entry for entry in matrix if entry.get("gate") not in reused]


def _run(executable: str, *arguments: str) -> str:
    path = shutil.which(executable)
    if path is None:
        raise EvidenceError(f"{executable} is required")
    completed = subprocess.run([path, *arguments], check=False, capture_output=True, text=True)  # noqa: S603
    if completed.returncode != 0:
        raise EvidenceError(f"{executable} {arguments[0]} failed: {completed.stderr.strip()[:200]}")
    return completed.stdout


def _runner_digests(directory: Path) -> dict[str, str]:
    digests: dict[str, str] = {}
    for path in directory.rglob("*.json"):
        try:
            manifest = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(manifest, dict) and manifest.get("schema") == "waooaw.runner-manifest/v1":
            digests[str(manifest.get("runner_id"))] = str(manifest.get("oci_digest"))
    return digests


def _cmd_produce(arguments: argparse.Namespace) -> int:
    root = Path(arguments.root)
    policy = policy_of(root)
    results = json.loads(arguments.results)
    evidence = produce_evidence(
        policy,
        tree_entries(root, arguments.head),
        results=results,
        runner_digests=_runner_digests(Path(arguments.runner_manifests)),
        metadata={
            "repository": arguments.repository,
            "event": "pull_request",
            "run_id": int(arguments.run_id),
            "run_attempt": int(arguments.run_attempt),
            "pr_number": int(arguments.pr_number),
            "pr_head_sha": arguments.pr_head_sha,
        },
        now=datetime.now(UTC),
    )
    Path(arguments.output).write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"gates": sorted(evidence["gates"])}))
    return 0


def _gh_json(path: str) -> Any:
    return json.loads(_run("gh", "api", path))


def _cmd_resolve(arguments: argparse.Namespace) -> int:
    root = Path(arguments.root)
    result: dict[str, Any] = {"reused": [], "rejected": {}, "reason": "not evaluated"}
    try:
        policy = policy_of(root)
        sha = arguments.sha
        repository = arguments.repository
        pulls = _gh_json(f"repos/{repository}/commits/{sha}/pulls")
        merged = [pull for pull in pulls if pull.get("merged_at") and pull.get("base", {}).get("ref") == "main"]
        if len(merged) != 1:
            raise EvidenceError("the commit does not belong to exactly one merged pull request")
        pull = merged[0]
        pull_request = {
            "number": pull["number"],
            "head_sha": pull["head"]["sha"],
            "head_repository": pull["head"]["repo"]["full_name"] if pull["head"].get("repo") else "",
        }
        runs = _gh_json(
            f"repos/{repository}/actions/workflows/ci.yaml/runs?head_sha={pull_request['head_sha']}&event=pull_request&per_page=30"
        )
        candidates = [r for r in runs["workflow_runs"] if r.get("conclusion") == "success"]
        if not candidates:
            raise EvidenceError("no successful CI run for the pull request head")
        run_meta = max(candidates, key=lambda r: (r["run_number"], r["run_attempt"]))
        evidence_dir = Path(arguments.workdir) / "evidence"
        _run(
            "gh",
            "run",
            "download",
            str(run_meta["id"]),
            "--name",
            f"gate-evidence-{pull_request['head_sha']}",
            "--dir",
            str(evidence_dir),
        )
        evidence_file = next(evidence_dir.rglob("gate-evidence.json"))
        verification = json.loads(
            _run("gh", "attestation", "verify", str(evidence_file), "--repo", repository, "--format", "json")
        )
        certificate = verification[0]["verificationResult"]["signature"]["certificate"]
        attestation = {
            "verified": True,
            "repository": certificate.get("sourceRepositoryURI", "").removeprefix("https://github.com/"),
            "trigger": certificate.get("githubWorkflowTrigger"),
            "workflow": certificate.get("buildSignerURI", ""),
            "run_id": int(str(certificate.get("runInvocationURI", "")).split("/runs/")[-1].split("/")[0]),
        }
        _git(root, "fetch", "--no-tags", "origin", f"pull/{pull_request['number']}/head")
        merged_entries = tree_entries(root, sha)
        diff = _git(root, "diff", "--name-status", "--find-renames", pull_request["head_sha"], sha).splitlines()
        paths = [line.split("\t")[-1] for line in diff if line]

        selection = classify_paths(policy, paths, base_sha=pull_request["head_sha"], head_sha=sha, event="pull_request")
        evidence = json.loads(evidence_file.read_text(encoding="utf-8"))
        result = verify_evidence(
            evidence,
            policy,
            repository=repository,
            pull_request=pull_request,
            run={
                "id": run_meta["id"],
                "event": run_meta["event"],
                "conclusion": run_meta["conclusion"],
                "head_sha": run_meta["head_sha"],
                "repository": run_meta["repository"]["full_name"],
                "head_repository": run_meta["head_repository"]["full_name"],
            },
            attestation=attestation,
            entries=merged_entries,
            runner_digests=_runner_digests(Path(arguments.runner_manifests)),
            diff_selected_gates=set(selection["selected_gates"]),
            diff_full=bool(selection.get("full")),
            now=datetime.now(UTC),
        )
    except (EvidenceError, KeyError, ValueError, StopIteration, IndexError, TypeError, OSError, json.JSONDecodeError) as error:
        result = {"reused": [], "rejected": {}, "reason": f"{type(error).__name__}: {error}"}
    Path(arguments.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"reused": result["reused"], "reason": result["reason"]}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    produce = sub.add_parser("produce")
    resolve = sub.add_parser("resolve")
    for command in (produce, resolve):
        command.add_argument("--root", default=".")
        command.add_argument("--repository", required=True)
        command.add_argument("--runner-manifests", required=True)
        command.add_argument("--output", required=True)
    produce.add_argument("--head", required=True)
    produce.add_argument("--results", required=True, help="JSON object: gate id to job result")
    produce.add_argument("--run-id", required=True)
    produce.add_argument("--run-attempt", required=True)
    produce.add_argument("--pr-number", required=True)
    produce.add_argument("--pr-head-sha", required=True)
    resolve.add_argument("--sha", required=True)
    resolve.add_argument("--workdir", default=".")
    arguments = parser.parse_args()
    return _cmd_produce(arguments) if arguments.command == "produce" else _cmd_resolve(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
