# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md S05 (WC233-R005, R017, R018)
# Constitutional basis: C-059 (Implementation Traceability)
"""Image fingerprints: equal inputs give equal fingerprints, any input a build reads changes them, the rest cannot."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

import component_fingerprint as fp

CATALOG = """
components:
  alpha:
    service_context: .
    service_dockerfile: src/alpha/Dockerfile
  beta:
    service_context: .
    service_dockerfile: src/beta/Dockerfile
  gamma:
    service_context: src
    service_dockerfile: src/gamma/Dockerfile
  no-image:
    paths: [docs/**]
"""


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(root), *arguments], check=True, capture_output=True, text=True).stdout.strip()


def write(root: Path, path: str, text: str) -> None:
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def commit(root: Path, message: str = "chore: change") -> str:
    git(root, "add", "-A")
    git(
        root,
        "-c",
        "user.email=t@example.invalid",
        "-c",
        "user.name=t",
        "-c",
        "commit.gpgsign=false",
        "commit",
        "-q",
        "-m",
        message,
    )
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    write(tmp_path, "validation/engineering-validation.yaml", CATALOG)
    write(
        tmp_path,
        "src/alpha/Dockerfile",
        "FROM base@sha256:aaa\nARG SECURITY_REFRESH=local\nCOPY src/alpha/ /app/\nCOPY src/shared/lib.py /app/lib.py\n",
    )
    write(tmp_path, "src/alpha/app.py", "alpha\n")
    write(
        tmp_path,
        "src/beta/Dockerfile",
        "FROM base@sha256:aaa\nCOPY src/beta/ /app/\nCOPY src/shared/lib.py /app/lib.py\nCOPY --from=build /x /y\n",
    )
    write(tmp_path, "src/beta/app.py", "beta\n")
    write(
        tmp_path, "src/gamma/Dockerfile", "FROM base@sha256:aaa\nCOPY gamma/ /app/\nCOPY gamma/contracts/expertise_*.md /app/\n"
    )
    write(tmp_path, "src/gamma/app.py", "gamma\n")
    write(tmp_path, "src/gamma/contracts/expertise_a.md", "a\n")
    write(tmp_path, "src/gamma/contracts/notes.md", "n\n")
    write(tmp_path, "src/shared/lib.py", "shared\n")
    write(tmp_path, "src/unrelated/other.py", "other\n")
    write(tmp_path, "docs/readme.md", "docs\n")
    commit(tmp_path, "chore: base")
    return tmp_path


def prints(root: Path, revision: str = "HEAD") -> dict[str, str | None]:
    return fp.fingerprints(root, revision)


def changed(before: dict[str, str | None], after: dict[str, str | None]) -> set[str]:
    return {name for name in before if before[name] != after[name]}


def test_every_member_with_a_dockerfile_gets_a_fingerprint_and_a_component_without_one_does_not(repository: Path) -> None:
    assert set(prints(repository)) == {"alpha", "beta", "gamma"}
    assert all(value and value.startswith("sha256:") for value in prints(repository).values())


def test_documentation_only_change_changes_no_fingerprint(repository: Path) -> None:
    before = prints(repository)
    write(repository, "docs/readme.md", "new docs\n")
    write(repository, "src/unrelated/other.py", "changed but never copied\n")
    commit(repository)
    assert changed(before, prints(repository)) == set()


def test_commit_identity_and_message_are_not_inputs(repository: Path) -> None:
    before = prints(repository)
    git(
        repository,
        "-c",
        "user.email=t@example.invalid",
        "-c",
        "user.name=t",
        "commit",
        "-q",
        "--allow-empty",
        "-m",
        "chore: empty",
        "--no-gpg-sign",
    )
    assert prints(repository) == before


def test_single_component_change_changes_only_that_component(repository: Path) -> None:
    before = prints(repository)
    write(repository, "src/alpha/app.py", "alpha changed\n")
    commit(repository)
    assert changed(before, prints(repository)) == {"alpha"}


def test_shared_dependency_change_invalidates_every_dependent_and_no_other_member(repository: Path) -> None:
    before = prints(repository)
    write(repository, "src/shared/lib.py", "shared changed\n")
    commit(repository)
    assert changed(before, prints(repository)) == {"alpha", "beta"}


def test_multi_component_change_changes_exactly_the_union(repository: Path) -> None:
    before = prints(repository)
    write(repository, "src/beta/app.py", "beta changed\n")
    write(repository, "src/gamma/app.py", "gamma changed\n")
    commit(repository)
    assert changed(before, prints(repository)) == {"beta", "gamma"}


def test_a_new_file_in_a_copied_directory_changes_the_fingerprint(repository: Path) -> None:
    before = prints(repository)
    write(repository, "src/alpha/new.py", "new\n")
    commit(repository)
    assert changed(before, prints(repository)) == {"alpha"}


def test_a_glob_covers_matching_files_only(repository: Path) -> None:
    before = prints(repository)
    write(repository, "src/gamma/contracts/expertise_b.md", "b\n")
    commit(repository)
    assert changed(before, prints(repository)) == {"gamma"}


def test_the_base_image_digest_and_build_argument_defaults_are_inputs(repository: Path) -> None:
    before = prints(repository)
    write(
        repository,
        "src/alpha/Dockerfile",
        "FROM base@sha256:bbb\nARG SECURITY_REFRESH=local\nCOPY src/alpha/ /app/\nCOPY src/shared/lib.py /app/lib.py\n",
    )
    commit(repository)
    assert changed(before, prints(repository)) == {"alpha"}


def test_a_stage_copy_is_not_a_context_input() -> None:
    assert fp.copy_sources("FROM x\nCOPY --from=build /a /b\nCOPY src/a/ /c/\n") == ["src/a/"]


def test_line_continuations_and_flags_are_parsed() -> None:
    text = "FROM x\nCOPY --chown=a:a \\\n  src/a/one.json \\\n  src/a/two.json ./dest/\n"
    assert fp.copy_sources(text) == ["src/a/one.json", "src/a/two.json"]


@pytest.mark.parametrize(
    "instruction",
    ["ADD https://example.invalid/x.tar /x", "COPY $SOURCE /x", "COPY <<EOF /x", "COPY onlyone"],
)
def test_an_input_that_is_not_a_committed_path_cannot_be_fingerprinted(instruction: str) -> None:
    with pytest.raises(fp.UnresolvableError):
        fp.copy_sources(f"FROM x\n{instruction}\n")


def test_a_missing_source_makes_the_member_unresolvable_so_it_is_rebuilt(repository: Path) -> None:
    write(repository, "src/alpha/Dockerfile", "FROM base\nCOPY src/alpha/missing.txt /x\n")
    commit(repository)
    assert prints(repository)["alpha"] is None
    assert prints(repository)["beta"] is not None


def test_a_fingerprint_is_deterministic_across_revisions_with_equal_inputs(repository: Path) -> None:
    first = git(repository, "rev-parse", "HEAD")
    write(repository, "docs/readme.md", "again\n")
    second = commit(repository)
    assert prints(repository, first) == prints(repository, second)


def test_the_committed_release_members_all_resolve() -> None:
    root = Path(__file__).resolve().parents[2]
    resolved = fp.members(root)
    assert len(resolved) == 7
    for definition in resolved.values():
        assert (root / definition["dockerfile"]).is_file()
        for source in fp.copy_sources((root / definition["dockerfile"]).read_text(encoding="utf-8")):
            assert source, definition["dockerfile"]
