# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md §5 S07 (WC233-R007, R020)
# Constitutional basis: C-059 (Implementation Traceability)
"""Runner-aware CPU allocation for the Business Platform .NET gate: bounded, deterministic, default-preserving."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/validation_control/resolve_runner_cpus.sh"


def allocate(**environment: str) -> subprocess.CompletedProcess[str]:
    env = {key: value for key, value in os.environ.items() if not key.startswith("WAOOAW_")}
    env.update(environment)
    return subprocess.run(["sh", str(SCRIPT)], capture_output=True, text=True, env=env, check=False)


@pytest.mark.parametrize(
    ("available", "expected"),
    [("1", "2"), ("2", "2"), ("3", "3"), ("4", "4"), ("8", "4"), ("64", "4")],
)
def test_allocation_follows_the_runner_within_the_floor_and_the_ceiling(available: str, expected: str) -> None:
    result = allocate(WAOOAW_AVAILABLE_CPUS=available)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == expected


def test_floor_and_ceiling_are_explicit_inputs() -> None:
    assert allocate(WAOOAW_AVAILABLE_CPUS="16", WAOOAW_CPU_CEILING="6").stdout.strip() == "6"
    assert allocate(WAOOAW_AVAILABLE_CPUS="1", WAOOAW_CPU_FLOOR="1", WAOOAW_CPU_CEILING="2").stdout.strip() == "1"


@pytest.mark.parametrize(
    "environment",
    [
        {"WAOOAW_AVAILABLE_CPUS": "four"},
        {"WAOOAW_AVAILABLE_CPUS": "4", "WAOOAW_CPU_CEILING": "1"},
        {"WAOOAW_AVAILABLE_CPUS": "4", "WAOOAW_CPU_FLOOR": "0"},
        {"WAOOAW_AVAILABLE_CPUS": "-3"},
    ],
)
def test_invalid_inputs_fail_closed_and_print_no_allocation(environment: dict[str, str]) -> None:
    result = allocate(**environment)
    assert result.returncode == 2
    assert result.stdout == ""


def test_an_empty_or_unset_input_means_the_runner_cpu_count_and_stays_inside_the_bounds() -> None:
    for environment in ({}, {"WAOOAW_AVAILABLE_CPUS": ""}):
        result = allocate(**environment)
        assert result.returncode == 0, result.stderr
        assert 2 <= int(result.stdout.strip()) <= 4


def test_the_compose_default_keeps_the_historical_two_cpus_for_every_other_caller() -> None:
    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    assert compose["services"]["test-runner-dotnet"]["cpus"] == "${WAOOAW_RUNNER_DOTNET_CPUS:-2.0}"
    for name in ("test-runner-python", "test-runner-ts", "test-runner", "test-runner-control"):
        assert compose["services"][name]["cpus"] == 2.0, name
    assert compose["services"]["test-runner-dotnet"]["mem_limit"] == "4g"  # memory is not part of this change


def test_the_hosted_dotnet_job_resolves_the_allocation_before_the_gate_and_records_it() -> None:
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yaml").read_text(encoding="utf-8"))
    steps = workflow["jobs"]["test-dotnet"]["steps"]
    names = [step.get("name", "") for step in steps]
    resolve = names.index("Resolve runner-aware CPU allocation")
    gate = names.index("Execute catalog .NET gate (C-076, C-080)")
    assert resolve < gate
    run = steps[resolve]["run"]
    assert "resolve_runner_cpus.sh" in run
    assert 'echo "WAOOAW_RUNNER_DOTNET_CPUS=$allocation" >> "$GITHUB_ENV"' in run
    assert "GITHUB_STEP_SUMMARY" in run  # the allocation is recorded, not silent
