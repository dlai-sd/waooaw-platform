# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md §5 S02 (WC233-R002, R012)
# Constitutional basis: C-059 (Implementation Traceability)
"""The staged validation candidate must be bound the way PR preparation binds, or its evidence cannot be reused."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from validation_control import run_staged_prechecks as staged


def run(repository: Path, *arguments: str) -> str:
    return subprocess.run(["git", *arguments], cwd=repository, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    run(tmp_path, "init", "-q", "-b", "main")
    run(tmp_path, "config", "user.email", "t@example.invalid")
    run(tmp_path, "config", "user.name", "t")
    run(tmp_path, "config", "commit.gpgsign", "false")
    (tmp_path / "base.txt").write_text("base\n")
    run(tmp_path, "add", "-A")
    run(tmp_path, "commit", "-q", "-m", "chore: base")
    run(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    run(tmp_path, "checkout", "-q", "-b", "feature")
    (tmp_path / "committed.txt").write_text("committed\n")
    run(tmp_path, "add", "-A")
    run(tmp_path, "commit", "-q", "-m", "chore: committed work")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_the_candidate_is_bound_to_origin_main_and_the_whole_branch_change_set(repository: Path) -> None:
    (repository / "staged.txt").write_text("staged\n")
    run(repository, "add", "staged.txt")

    base, candidate, changed = staged.staged_candidate("origin/main")

    assert base == run(repository, "rev-parse", "origin/main")
    assert run(repository, "rev-parse", f"{candidate}^") == run(repository, "rev-parse", "HEAD")
    # Prepared the way scripts/prepare_pr_body.py prepares: base..head, committed and staged work together.
    assert changed == sorted(["committed.txt", "staged.txt"])
    assert changed == run(repository, "diff", "--name-only", f"{base}..{candidate}").splitlines()


def test_the_candidate_tree_is_the_staged_tree_not_the_working_tree(repository: Path) -> None:
    (repository / "staged.txt").write_text("staged\n")
    run(repository, "add", "staged.txt")
    (repository / "unstaged.txt").write_text("never staged\n")

    _, candidate, changed = staged.staged_candidate("origin/main")

    assert "unstaged.txt" not in changed
    assert run(repository, "rev-parse", f"{candidate}^{{tree}}") == run(repository, "write-tree")


def test_nothing_staged_is_refused(repository: Path) -> None:
    with pytest.raises(ValueError, match="at least one staged file"):
        staged.staged_candidate("origin/main")


def test_the_candidate_commit_does_not_move_head_or_the_index(repository: Path) -> None:
    (repository / "staged.txt").write_text("staged\n")
    run(repository, "add", "staged.txt")
    head_before, index_before = run(repository, "rev-parse", "HEAD"), run(repository, "write-tree")

    staged.staged_candidate("origin/main")

    assert run(repository, "rev-parse", "HEAD") == head_before
    assert run(repository, "write-tree") == index_before
