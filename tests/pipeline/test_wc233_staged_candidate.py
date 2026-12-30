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


def test_identity_is_admitted_only_for_the_named_worktree_and_head(tmp_path: Path) -> None:
    assert staged.identity_failures(tmp_path, "abc", str(tmp_path), "abc") == []


def test_a_different_worktree_is_rejected(tmp_path: Path) -> None:
    other = tmp_path / "other"
    other.mkdir()
    failures = staged.identity_failures(tmp_path, "abc", str(other), "abc")
    assert any("selected worktree" in failure for failure in failures)


def test_a_different_head_is_rejected(tmp_path: Path) -> None:
    failures = staged.identity_failures(tmp_path, "abc", str(tmp_path), "def")
    assert any("local HEAD" in failure for failure in failures)


@pytest.mark.parametrize(("worktree", "head"), [(None, "abc"), ("/x", None), ("", ""), (None, None)])
def test_missing_identity_is_rejected(tmp_path: Path, worktree: str | None, head: str | None) -> None:
    assert staged.identity_failures(tmp_path, "abc", worktree, head)


def test_a_relative_worktree_is_rejected(tmp_path: Path) -> None:
    assert staged.identity_failures(tmp_path, "abc", "relative/path", "abc")


def test_the_shell_entrypoint_refuses_without_identity_before_running_anything() -> None:
    script = Path(__file__).resolve().parents[2] / "scripts" / "validate_candidate.sh"
    text = script.read_text(encoding="utf-8")
    assert text.index("--expected-worktree") < text.index("preflight_changed.sh")
    assert "WAOOAW_EXPECTED_HEAD" in text


def test_a_staged_tree_that_changed_after_validation_began_is_rejected(tmp_path: Path) -> None:
    failures = staged.identity_failures(tmp_path, "abc", str(tmp_path), "abc", staged_tree="t2", expected_tree="t1")
    assert any("staged tree" in failure for failure in failures)


def test_a_matching_staged_tree_is_admitted(tmp_path: Path) -> None:
    assert staged.identity_failures(tmp_path, "abc", str(tmp_path), "abc", staged_tree="t1", expected_tree="t1") == []


def test_identity_is_checked_against_actual_repository_state_not_the_caller(repository: Path) -> None:
    # The values that are compared come from git itself (HEAD, write-tree, toplevel), the caller only names expectations.
    actual_head = staged.git("rev-parse", "HEAD")
    assert staged.identity_failures(repository, actual_head, str(repository), actual_head) == []
    assert staged.identity_failures(repository, actual_head, str(repository), "0" * 40)
