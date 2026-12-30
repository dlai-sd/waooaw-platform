# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md §5 S01
# Constitutional basis: C-059 (Implementation Traceability)
from __future__ import annotations

from ci_metrics.baseline import (
    budget_violations,
    critical_path,
    job_record,
    observe_local_prechecks,
    observe_run,
    percentile,
    summarise,
)


def job(name: str, start: str, end: str, conclusion: str = "success", created: str | None = None) -> dict[str, str]:
    return {
        "name": name,
        "conclusion": conclusion,
        "created_at": f"2026-12-30T06:{created or start}Z",
        "started_at": f"2026-12-30T06:{start}Z",
        "completed_at": f"2026-12-30T06:{end}Z",
    }


# Shape of PR run 52694772705: admission, plan, runner supply, then the Business Platform tests decide the end.
PR_JOBS = [
    job("preflight", "27:40", "28:44"),
    job("plan", "29:00", "29:15"),
    job("runner", "29:21", "29:47"),
    job("images", "29:20", "30:46"),
    job("codeql", "29:22", "35:14"),
    job("bp-tests", "30:02", "36:51"),
    job("qa", "37:00", "37:10"),
    job("skipped-publish", "27:33", "27:33", conclusion="skipped"),
]


def test_critical_path_follows_the_chain_that_decides_the_end() -> None:
    records = [record for item in PR_JOBS if (record := job_record(item)) is not None]
    path = [step["name"] for step in critical_path(records)]
    assert path[-2:] == ["bp-tests", "qa"]
    assert "codeql" not in path and "images" not in path


def test_skipped_jobs_add_no_compute_and_queue_is_reported_separately() -> None:
    run = {"id": 1, "name": "CI", "created_at": "2026-12-30T06:27:30Z", "conclusion": "success", "event": "pull_request"}
    observation = observe_run(run, PR_JOBS, scenario="pr")
    assert observation["job_count"] == 7
    assert observation["queue_seconds"] > 0
    assert observation["wall_seconds"] == 580.0  # 06:27:30 to 06:37:10
    assert observation["compute_job_seconds"] > 0


def test_percentiles_are_reported_with_sample_size_and_failures_are_kept_apart() -> None:
    observations = [
        {
            "kind": "hosted-run",
            "scenario": "docs",
            "conclusion": "success",
            "wall_seconds": float(value),
            "compute_job_seconds": 1.0,
        }
        for value in (100, 110, 120, 130, 140, 150, 160, 170, 180, 900)
    ] + [
        {"kind": "hosted-run", "scenario": "docs", "conclusion": "failure", "wall_seconds": 30.0, "compute_job_seconds": 1.0},
        {
            "kind": "hosted-run",
            "scenario": "docs",
            "conclusion": "success",
            "attempt": 2,
            "wall_seconds": 10.0,
            "compute_job_seconds": 1.0,
        },
    ]
    entry = summarise(observations)["hosted-run:docs"]
    assert entry["samples"] == 10 and entry["failures"] == 1 and entry["retries"] == 1
    assert entry["stable_percentile"] is True
    assert entry["wall_p90_seconds"] == 180.0 and percentile([1, 2, 3], 0.9) == 3


def test_a_sample_below_ten_is_never_called_stable() -> None:
    few = [{"kind": "hosted-run", "scenario": "x", "conclusion": "success", "wall_seconds": 5.0, "compute_job_seconds": 1.0}] * 3
    assert summarise(few)["hosted-run:x"]["stable_percentile"] is False


def test_a_budget_regression_or_a_missing_sample_is_reported_never_passed() -> None:
    summary = {"hosted-run:pr": {"samples": 10, "wall_p90_seconds": 700.0}}
    assert budget_violations(summary, {"hosted-run:pr": 600.0}) == ["hosted-run:pr: p90 700.0s exceeds budget 600.0s"]
    assert budget_violations(summary, {"hosted-run:main": 600.0}) == ["hosted-run:main: no measured sample"]
    assert budget_violations(summary, {"hosted-run:pr": 800.0}) == []


def test_a_local_precheck_manifest_is_observed_with_reuse_counted() -> None:
    manifest = {
        "commit_sha": "a" * 40,
        "graph_version": "v",
        "nodes": [
            {
                "name": "gitleaks",
                "status": "PASS",
                "reused": False,
                "started_at": "2026-12-30T06:45:23+00:00",
                "completed_at": "2026-12-30T06:45:26+00:00",
            },
            {
                "name": "business_platform",
                "status": "PASS",
                "reused": False,
                "started_at": "2026-12-30T06:47:03+00:00",
                "completed_at": "2026-12-30T06:53:37+00:00",
            },
            {
                "name": "test_web",
                "status": "PASS",
                "reused": True,
                "started_at": "2026-12-30T06:47:30+00:00",
                "completed_at": "2026-12-30T06:50:00+00:00",
            },
        ],
    }
    observation = observe_local_prechecks(manifest, scenario="local")
    assert observation["wall_seconds"] == 494.0
    assert observation["executed"] == 2 and observation["reused"] == 1
    assert observation["compute_job_seconds"] == 397.0
    assert observation["conclusion"] == "success"
