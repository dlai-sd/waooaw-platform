# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md §5 S01 Baseline and current-state audit
# Constitutional basis: C-059 (Implementation Traceability)
"""Read-only CI/CD measurement harness (WC233-R001, R024, R037).

It never changes a workflow, setting or registry. It turns three kinds of record into the same observation shape:

* a GitHub Actions run and its jobs (collected with a read-only token, or read from saved JSON),
* a local PR-preparation precheck manifest (`.git/waooaw/prechecks/<head>/precheck-manifest.json`),
* a Demo deployment run (the same run and job shape).

Every duration is in seconds. Queue time (created to started), active time (started to completed) and elapsed time
(created to completed) are always reported separately; skipped jobs add no compute. The critical path is a heuristic
(the Actions API does not return `needs`): the chain of jobs where each started right after its predecessor finished.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
import urllib.request
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

API = "https://api.github.com"
START_TOLERANCE_SECONDS = 5.0


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def seconds(start: str | None, end: str | None) -> float | None:
    if not start or not end:
        return None
    return max((parse_time(end) - parse_time(start)).total_seconds(), 0.0)


def job_record(job: Mapping[str, Any]) -> dict[str, Any] | None:
    conclusion = job.get("conclusion")
    active = seconds(job.get("started_at"), job.get("completed_at"))
    if conclusion == "skipped" or active is None:
        return None
    return {
        "name": str(job.get("name", "")),
        "conclusion": conclusion,
        "created_at": job.get("created_at") or job["started_at"],
        "started_at": job["started_at"],
        "completed_at": job["completed_at"],
        "queue_seconds": seconds(job.get("created_at"), job.get("started_at")) or 0.0,
        "active_seconds": active,
    }


def critical_path(records: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Chain back from the last job to finish; each link is the latest job that ended before the next one started."""
    if not records:
        return []
    current = max(records, key=lambda job: parse_time(job["completed_at"]))
    chain = [current]
    while True:
        started = parse_time(current["started_at"]).timestamp()
        candidates = [
            job
            for job in records
            if job is not current
            and parse_time(job["completed_at"]).timestamp() <= started + START_TOLERANCE_SECONDS
            and parse_time(job["started_at"]).timestamp() < started
        ]
        if not candidates:
            break
        current = max(candidates, key=lambda job: parse_time(job["completed_at"]))
        chain.append(current)
    chain.reverse()
    return [
        {"name": job["name"], "active_seconds": round(job["active_seconds"], 1), "started_at": job["started_at"]} for job in chain
    ]


def observe_run(run: Mapping[str, Any], jobs: Iterable[Mapping[str, Any]], *, scenario: str = "unclassified") -> dict[str, Any]:
    """One observation from a workflow run and its jobs."""
    records = [record for job in jobs if (record := job_record(job)) is not None]
    created = run.get("created_at") or run.get("run_started_at")
    first_start = min((record["started_at"] for record in records), key=parse_time) if records else None
    last_end = max((record["completed_at"] for record in records), key=parse_time) if records else None
    return {
        "kind": "hosted-run",
        "scenario": scenario,
        "workflow": run.get("name"),
        "run_id": run.get("id"),
        "event": run.get("event"),
        "head_sha": run.get("head_sha"),
        "attempt": run.get("run_attempt", 1),
        "conclusion": run.get("conclusion"),
        "queue_seconds": seconds(created, first_start) or 0.0,
        "wall_seconds": seconds(created, last_end),
        "compute_job_seconds": round(sum(record["active_seconds"] for record in records), 1),
        "job_count": len(records),
        "critical_path": critical_path(records),
        "slowest_jobs": sorted(
            ({"name": r["name"], "active_seconds": round(r["active_seconds"], 1)} for r in records),
            key=lambda item: -item["active_seconds"],
        )[:5],
    }


def observe_local_prechecks(manifest: Mapping[str, Any], *, scenario: str = "unclassified") -> dict[str, Any]:
    """One observation from a local PR-preparation precheck manifest."""
    nodes = [node for node in manifest.get("nodes", []) if isinstance(node, Mapping)]
    started = [node["started_at"] for node in nodes if node.get("started_at")]
    ended = [node["completed_at"] for node in nodes if node.get("completed_at")]
    executed = [node for node in nodes if not node.get("reused")]
    durations = {node.get("name"): seconds(node.get("started_at"), node.get("completed_at")) or 0.0 for node in nodes}
    return {
        "kind": "local-prechecks",
        "scenario": scenario,
        "head_sha": manifest.get("commit_sha"),
        "graph_version": manifest.get("graph_version"),
        "conclusion": "success" if all(node.get("status") == "PASS" for node in nodes) else "failure",
        "wall_seconds": seconds(min(started, key=parse_time), max(ended, key=parse_time)) if started and ended else None,
        "compute_job_seconds": round(sum(durations[node.get("name")] for node in executed), 1),
        "job_count": len(nodes),
        "executed": len(executed),
        "reused": len(nodes) - len(executed),
        "critical_path": [],
        "slowest_jobs": sorted(
            ({"name": name, "active_seconds": round(value, 1)} for name, value in durations.items()),
            key=lambda item: -item["active_seconds"],
        )[:5],
    }


def percentile(values: Sequence[float], fraction: float) -> float:
    """Nearest-rank percentile; the sample size is reported beside it so a small sample is never read as stable."""
    ordered = sorted(values)
    return ordered[max(math.ceil(fraction * len(ordered)) - 1, 0)]


def summarise(observations: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Median, p90 and sample size per (kind, scenario); failures and retries are separated, never averaged in."""
    groups: dict[str, list[Mapping[str, Any]]] = {}
    for observation in observations:
        groups.setdefault(f"{observation['kind']}:{observation['scenario']}", []).append(observation)
    summary: dict[str, Any] = {}
    for key, items in sorted(groups.items()):
        clean = [item for item in items if item.get("conclusion") in (None, "success") and int(item.get("attempt", 1) or 1) == 1]
        walls = [float(item["wall_seconds"]) for item in clean if item.get("wall_seconds") is not None]
        entry: dict[str, Any] = {
            "samples": len(clean),
            "failures": sum(1 for item in items if item.get("conclusion") not in (None, "success")),
            "retries": sum(1 for item in items if int(item.get("attempt", 1) or 1) > 1),
            "stable_percentile": len(clean) >= 10,
        }
        if walls:
            entry.update(
                wall_median_seconds=round(statistics.median(walls), 1),
                wall_p90_seconds=round(percentile(walls, 0.9), 1),
                compute_median_seconds=round(statistics.median(float(item["compute_job_seconds"]) for item in clean), 1),
            )
        summary[key] = entry
    return summary


def budget_violations(summary: Mapping[str, Any], budgets: Mapping[str, float]) -> list[str]:
    """Regression check (AC14): a measured p90 above its budget is a violation; a missing sample is reported, not passed."""
    found = []
    for key, limit in budgets.items():
        entry = summary.get(key)
        if entry is None or "wall_p90_seconds" not in entry:
            found.append(f"{key}: no measured sample")
        elif entry["wall_p90_seconds"] > limit:
            found.append(f"{key}: p90 {entry['wall_p90_seconds']}s exceeds budget {limit}s")
    return found


def github_get(path: str, token: str) -> Any:
    request = urllib.request.Request(  # noqa: S310  (fixed https API host, read-only GET)
        f"{API}{path}", headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
        return json.loads(response.read())


def collect_run(repository: str, run_id: int, token: str, scenario: str) -> dict[str, Any]:
    run = github_get(f"/repos/{repository}/actions/runs/{run_id}", token)
    jobs: list[dict[str, Any]] = []
    page = 1
    while True:
        batch = github_get(f"/repos/{repository}/actions/runs/{run_id}/jobs?per_page=100&page={page}", token)["jobs"]
        jobs.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return observe_run(run, jobs, scenario=scenario)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    collect = sub.add_parser("collect", help="read-only: observe hosted runs (needs GH_TOKEN with actions:read)")
    collect.add_argument("--repository", default="dlai-sd/waooaw-platform")
    collect.add_argument("--run", type=int, action="append", required=True)
    collect.add_argument("--scenario", default="unclassified")
    local = sub.add_parser("local", help="observe a local precheck manifest")
    local.add_argument("manifest", type=Path)
    local.add_argument("--scenario", default="unclassified")
    report = sub.add_parser("summarise", help="median, p90 and sample size from saved observations")
    report.add_argument("observations", type=Path)
    report.add_argument("--budgets", type=Path)
    arguments = parser.parse_args(argv)

    if arguments.command == "collect":
        token = os.environ.get("GH_TOKEN", "")
        if not token:
            print("GH_TOKEN (read-only, actions:read) is required", file=sys.stderr)
            return 2
        print(json.dumps([collect_run(arguments.repository, run, token, arguments.scenario) for run in arguments.run], indent=2))
        return 0
    if arguments.command == "local":
        manifest = json.loads(arguments.manifest.read_text(encoding="utf-8"))
        print(json.dumps(observe_local_prechecks(manifest, scenario=arguments.scenario), indent=2))
        return 0
    observations = json.loads(arguments.observations.read_text(encoding="utf-8"))
    summary = summarise(observations)
    print(json.dumps(summary, indent=2))
    if arguments.budgets:
        violations = budget_violations(summary, json.loads(arguments.budgets.read_text(encoding="utf-8")))
        for item in violations:
            print(f"budget: {item}", file=sys.stderr)
        return 1 if violations else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
