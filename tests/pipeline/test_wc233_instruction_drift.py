# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md S09 (WC233-R009, R039)
# Constitutional basis: C-059 (Implementation Traceability)
"""One authoritative delivery process; every active instruction surface points at it and none contradicts it.

Historical records (work contracts, reviews, blockers, evidence) describe what was true then and are not scanned.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PROCESS = "standards/ENGINEERING-DELIVERY-PROCESS.md"

# Active instruction surfaces: what an agent or contributor is told to do today.
ACTIVE_SURFACES = (
    ".github/copilot-instructions.md",
    ".github/pull_request_template.md",
    ".github/agent-context/office-platform-it-expert.md",
    ".github/skills/forward-fix-demo-iteration/SKILL.md",
    "architecture/reference/implementation-working-patterns.md",
    "architecture/reference/agents/platform-it-expert-agent.md",
    "standards/CI-VALIDATION-SPEED-POLICY.md",
    ".githooks/pre-commit",
    ".githooks/pre-push",
)
# Surfaces that describe the PR preparation procedure must delegate to the authoritative process, not restate it.
PROCEDURE_SURFACES = tuple(
    path
    for path in ACTIVE_SURFACES
    if path not in {".githooks/pre-commit", ".githooks/pre-push", ".github/pull_request_template.md"}
)


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_the_authoritative_process_exists_and_every_command_it_names_exists() -> None:
    text = read(PROCESS)
    for script in sorted(set(re.findall(r"scripts/[A-Za-z0-9_./-]+\.(?:sh|py)", text))):
        assert (ROOT / script).is_file(), f"{PROCESS} names {script}, which does not exist"


def test_every_active_surface_exists() -> None:
    for path in ACTIVE_SURFACES:
        assert (ROOT / path).is_file(), path


@pytest.mark.parametrize("path", PROCEDURE_SURFACES)
def test_every_procedure_surface_points_at_the_one_authoritative_process(path: str) -> None:
    assert PROCESS in read(path), f"{path} must reference {PROCESS} instead of carrying its own procedure"


@pytest.mark.parametrize("path", ACTIVE_SURFACES)
def test_no_active_surface_tells_anyone_to_call_the_implementation_scripts_directly(path: str) -> None:
    text = read(path)
    for forbidden in (
        r"python3? +scripts/prepare_pr_body\.py",
        r"python3? +scripts/precheck_orchestrator\.py",
        r"python3? +scripts/validation_control/run_staged_prechecks\.py",
    ):
        assert not re.search(forbidden, text), f"{path} instructs a direct call: {forbidden}"


@pytest.mark.parametrize("path", ACTIVE_SURFACES)
def test_no_active_surface_endorses_bypassing_the_binding_hook_or_a_hand_written_body(path: str) -> None:
    text = read(path)
    for line in text.splitlines():
        if "--no-verify" in line:
            assert re.search(r"never|do not|not bypass|must not", line, re.IGNORECASE), f"{path}: {line.strip()}"
    assert "Hand-write the body" not in text, f"{path} still instructs a hand-written PR body"


@pytest.mark.parametrize("path", ACTIVE_SURFACES)
def test_a_validate_candidate_invocation_always_names_the_candidate_identity(path: str) -> None:
    for line in read(path).splitlines():
        if "scripts/validate_candidate.sh" in line and "validate_candidate.sh`" not in line and "--expected" not in line:
            raise AssertionError(
                f"{path}: validate_candidate.sh invoked without --expected-worktree/--expected-head: {line.strip()}"
            )


def test_the_prepare_entry_point_refuses_a_missing_candidate_identity() -> None:
    script = read("scripts/prepare_pr_body.py")
    assert re.search(r'--expected-worktree",\s*required=True', script) and re.search(r'--expected-head",\s*required=True', script)
    candidate = read("scripts/validate_candidate.sh")
    assert candidate.index("--expected-worktree") < candidate.index("preflight_changed.sh")


def test_there_is_one_supported_prepare_script_and_no_second_preparation_entry_point() -> None:
    entry_points = sorted(path.name for path in (ROOT / "scripts").glob("*prepare*pr*body*.sh"))
    assert entry_points == ["prepare_pr_body.sh"]
