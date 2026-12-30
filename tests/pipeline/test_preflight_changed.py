"""WC-183: the static preflight stays wired into PR preparation and matched to the gates it stands in for."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
PREFLIGHT = (ROOT / "scripts" / "preflight_changed.sh").read_text(encoding="utf-8")
PREPARE = (ROOT / "scripts" / "prepare_pr_body.sh").read_text(encoding="utf-8")
COMMANDS = yaml.safe_load((ROOT / "validation" / "engineering-validation.yaml").read_text(encoding="utf-8"))


def _shell(command_id: str) -> str:
    node = COMMANDS
    while isinstance(node, dict) and command_id not in node:
        node = next((value for value in node.values() if isinstance(value, dict) and command_id in str(value)), {})
    entry = node[command_id]
    return entry["shell"] if isinstance(entry, dict) else str(entry)


def test_pr_preparation_runs_the_preflight_before_any_expensive_step() -> None:
    assert "scripts/preflight_changed.sh" in PREPARE
    assert PREPARE.index("scripts/preflight_changed.sh") < PREPARE.index("docker compose --profile test-control run")
    assert 'WAOOAW_SKIP_PREFLIGHT' in PREPARE, "a re-bind of an already prepared head can skip it explicitly"


def test_the_preflight_checks_the_same_scopes_as_the_gates() -> None:
    # csharpier: the dotnet quality gate projects
    for command in ("quality-dotnet-business-platform", "quality-dotnet-constitutional-engine"):
        project = re.search(r"run_dotnet_quality_gate\.sh (\S+)", _shell(command)).group(1)
        assert project.split("/")[-1] in PREFLIGHT, f"the preflight must cover {project}, which the {command} gate formats"
    # ruff: the scripts gate and the python quality gates
    assert "scripts/" in _shell("quality-scripts") and "scripts" in PREFLIGHT
    for command in ("quality-python-professional-runtime", "quality-python-ai-runtime"):
        service = re.search(r"run_python_quality_gate\.sh (\S+)", _shell(command)).group(1)
        assert service.split("/")[-1] in PREFLIGHT, f"the preflight must cover {service}, which the {command} gate lints"
    # the commit-msg hook and the ledger gate use these validators
    assert "scripts/validate_c059.py" in PREFLIGHT and "validate_requirement_ledger.py" in PREFLIGHT
    assert "biome format" in PREFLIGHT and "biome lint" in PREFLIGHT


def test_the_preflight_is_docker_only_and_writes_nothing_to_the_repository() -> None:
    statements = PREFLIGHT.replace("\\\n", " ")  # a continued docker argument is not a host command
    host_python = re.findall(r"^\s*(?:python3?|pip3?|pytest)\s", statements, flags=re.MULTILINE)
    assert not host_python, "the preflight must not call host Python tooling"
    assert "--write" not in PREFLIGHT and "format --check" in PREFLIGHT


def test_the_preflight_runs_the_commitlint_gate_ci_runs_on_every_pull_request() -> None:
    # WC-184 follow-up: the first preflight ran only the local hook's validator, so subjects such as "fix(ci): WC-184 ..."
    # passed it and failed CI's commit lint on four stacked pull requests.
    gate = _shell("quality-commitlint")
    assert "run_commitlint_quality_gate.sh" in gate
    gate_script = (ROOT / "scripts" / "validation_control" / "run_commitlint_quality_gate.sh").read_text(encoding="utf-8")
    assert "commitlint --from" in gate_script and "commitlint --from" in PREFLIGHT
    assert "validation-runner-typescript" in PREFLIGHT
