import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from prepare_pr_body import (  # noqa: E402
    platform_state_violations,
    PRECHECK_DEPENDENCIES,
    PRECHECK_ORDER,
    STATIC_PRECHECKS,
    add_candidate_evidence_status,
    add_ai_native_conformance,
    add_runtime_evidence,
    add_prepush_qualification_authority,
    ai_native_conformance_result,
    business_platform_gate_required,
    changed_files_digest,
    configuration_digest,
    expected_pr_labels,
    execution_preflight,
    load_runtime_evidence,
    main,
    precheck_nodes,
    precheck_cache_root,
    preparation_head,
    prepare_body,
    pull_request_body,
    release_qualification_enabled,
    release_qualification_gate_required,
    run_ci_prechecks,
    reusable_precheck_evidence,
    reusable_precheck_evidence_file,
    reusable_runtime_evidence,
    runner_digest,
    selected_prechecks,
    update_pull_request,
    validate_static_repository,
    validate_ai_native_conformance_line,
    validate_precheck_evidence,
    qualification_status,
)
from validate_author_review import validate_author_review  # noqa: E402


HEAD = "a" * 40


@pytest.fixture(autouse=True)
def developer_prechecks(monkeypatch: pytest.MonkeyPatch) -> None:
    """These tests exercise the whole pre-check graph; V10 narrows only the default local preparation to the admission set."""
    monkeypatch.setenv("WAOOAW_DEVELOPER_PRECHECKS", "1")


def test_default_local_preparation_runs_only_the_admission_set(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """V10 (ratified 30 December 2026): heavy pre-checks are hosted-authoritative; gitleaks stays local."""
    monkeypatch.delenv("WAOOAW_DEVELOPER_PRECHECKS", raising=False)
    monkeypatch.setattr("prepare_pr_body.git", lambda *arguments: "b" * 40)
    monkeypatch.setattr(
        "prepare_pr_body.selected_prechecks", lambda changed: {"gitleaks", "scripts_quality", "typescript_quality", "test_web"}
    )
    monkeypatch.setattr("prepare_pr_body.shutil.which", lambda executable: f"/usr/bin/{executable}")
    monkeypatch.setattr("prepare_pr_body.gate_input_digest", lambda head, patterns: "p" * 64)
    monkeypatch.setattr(
        "prepare_pr_body.gate_execution_identity",
        lambda repository, gate, head, git_common_dir: {
            "catalog_version": "test",
            "gate_id": gate,
            "command_id": gate,
            "gate_implementation_digest": "i" * 64,
            "runner_digest": "r" * 64,
            "environment_digest": "e" * 64,
            "service_digest": "s" * 64,
        },
    )
    changed = ["scripts/example.py", "web/components/Button.tsx"]
    names = {node.name for node in precheck_nodes(tmp_path, tmp_path / ".git", "origin/main", HEAD, changed)}
    assert names == {"gitleaks"}, "no heavyweight pre-check runs locally by default"
    monkeypatch.setenv("WAOOAW_DEVELOPER_PRECHECKS", "1")
    developer = {node.name for node in precheck_nodes(tmp_path, tmp_path / ".git", "origin/main", HEAD, changed)}
    assert developer == {"gitleaks", "scripts_quality", "typescript_quality", "test_web"}


def test_the_admission_set_is_exactly_the_early_secret_scan() -> None:
    from prepare_pr_body import LOCAL_ADMISSION_PRECHECKS

    assert LOCAL_ADMISSION_PRECHECKS == frozenset({"gitleaks"})

def test_prepare_body_canonicalizes_author_review_for_current_head() -> None:
    source = """## Summary

Ready for review.

## Author Review

- [ ] stale wording

**Reviewed Commit:** FULL_40_CHARACTER_HEAD_SHA
**Author Review Result:** PENDING

## Specification Compliance
Content remains.
"""

    prepared = prepare_body(source, HEAD)

    assert validate_author_review(prepared, HEAD) == []
    assert prepared.count("## Author Review") == 1
    assert "## Specification Compliance\nContent remains." in prepared


def test_prepare_body_requires_template_section() -> None:
    try:
        prepare_body("## Summary\n", HEAD)
    except ValueError as error:
        assert "Author Review" in str(error)
    else:
        raise AssertionError("missing Author Review section was accepted")


@pytest.mark.parametrize(
    ("ledger_violations", "body_violations", "repository_violations", "expected_calls"),
    (
        (["ledger invalid"], [], [], 0),
        ([], ["C-059 or C-065 invalid"], [], 0),
        ([], [], ["catalog or Compose invalid"], 0),
        ([], [], [], 1),
    ),
)
def test_main_runs_costly_prechecks_only_after_static_validation(
    monkeypatch,
    tmp_path: Path,
    ledger_violations: list[str],
    body_violations: list[str],
    repository_violations: list[str],
    expected_calls: int,
) -> None:
    body_file = tmp_path / "pr-body.md"
    body_file.write_text(
        "## Release Qualification Control\n\n"
        "**Release Qualification:** ON\n"
        "**Release Qualification Authority:** N/A\n\n"
        "## Author Review\n\nPending.\n",
        encoding="utf-8",
    )
    costly_calls: list[tuple[object, ...]] = []
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "prepare_pr_body.py",
            "--body-file",
            str(body_file),
            "--expected-worktree",
            str(tmp_path),
            "--expected-head",
            HEAD,
        ],
    )
    monkeypatch.setattr("prepare_pr_body.execution_preflight", lambda *args, **kwargs: None)
    monkeypatch.setattr("prepare_pr_body.authoritative_remote_head", lambda remote: HEAD)
    monkeypatch.setattr("prepare_pr_body.validate_changed_ledgers", lambda root, paths: ledger_violations)
    monkeypatch.setattr("prepare_pr_body.platform_state_violations", lambda root, base: [])
    monkeypatch.setattr("prepare_pr_body.validate_prepared_body", lambda body, base, head: body_violations)
    monkeypatch.setattr("prepare_pr_body.validate_static_repository", lambda root: repository_violations)
    monkeypatch.setattr(
        "prepare_pr_body.run_ci_prechecks",
        lambda *args: costly_calls.append(args) or {"passed": False, "first_causal_failure": "test", "nodes": []},
    )

    def fake_git(*arguments: str) -> str:
        if arguments == ("rev-parse", "--show-toplevel"):
            return str(tmp_path)
        if arguments == ("rev-parse", "HEAD"):
            return HEAD
        if arguments == ("rev-parse", "origin/main"):
            return "b" * 40
        if arguments[:2] == ("diff", "--name-only"):
            return ""
        raise AssertionError(f"unexpected git arguments: {arguments}")

    monkeypatch.setattr("prepare_pr_body.git", fake_git)

    assert main() == 1
    assert len(costly_calls) == expected_calls


def test_main_accepts_post_push_pr_update(monkeypatch, tmp_path: Path) -> None:
    body_file = tmp_path / "pr-body.md"
    body_file.write_text("body", encoding="utf-8")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "prepare_pr_body.py",
            "--body-file",
            str(body_file),
            "--expected-worktree",
            str(tmp_path),
            "--expected-head",
            HEAD,
            "--preflight-only",
            "--update-pr",
            "465",
        ],
    )
    monkeypatch.setattr("prepare_pr_body.git", lambda *arguments: str(tmp_path) if arguments[-1] == "--show-toplevel" else HEAD)
    monkeypatch.setattr("prepare_pr_body.execution_preflight", lambda *args, **kwargs: None)

    assert main() == 0


def test_execution_preflight_rejects_inactive_repository_hooks(monkeypatch, tmp_path: Path) -> None:
    body_file = tmp_path / "pr-body.md"
    body_file.write_text("body", encoding="utf-8")
    monkeypatch.setenv("HOME", str(tmp_path))

    def fake_git(*arguments: str) -> str:
        if arguments == ("status", "--porcelain", "--untracked-files=no"):
            return ""
        if arguments == ("config", "--get", "core.hooksPath"):
            return ""
        raise AssertionError(f"unexpected git arguments: {arguments}")

    monkeypatch.setattr("prepare_pr_body.git", fake_git)

    with pytest.raises(ValueError, match="install_git_hooks"):
        execution_preflight(tmp_path, body_file, tmp_path, HEAD, HEAD, require_docker=False)


def test_precheck_cache_is_shared_through_git_common_directory(tmp_path: Path) -> None:
    git_common_dir = tmp_path / ".git"
    cache_root = precheck_cache_root(git_common_dir)
    current = cache_root / ("a" * 40)
    prior = cache_root / ("b" * 40)
    current.mkdir(parents=True)
    prior.mkdir()
    (current / "precheck-manifest.json").write_text("{}\n", encoding="utf-8")
    prior_manifest = prior / "precheck-manifest.json"
    prior_manifest.write_text("{}\n", encoding="utf-8")

    assert cache_root == git_common_dir / "waooaw" / "prechecks"
    assert reusable_precheck_evidence(cache_root, current) == [prior_manifest]


def test_pull_request_body_reads_live_issue_body(monkeypatch) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr("prepare_pr_body.shutil.which", lambda command: "/usr/bin/gh")
    monkeypatch.setattr("prepare_pr_body.github_repository", lambda gh: "waooaw/waooaw")

    def fake_run(command, **kwargs):
        calls.append(command)
        return SimpleNamespace(stdout="live body\n")

    monkeypatch.setattr("prepare_pr_body.subprocess.run", fake_run)

    assert pull_request_body(481) == "live body\n"
    assert calls == [["/usr/bin/gh", "api", "repos/waooaw/waooaw/issues/481", "--jq", ".body"]]


def test_update_pull_request_publishes_body_and_labels_atomically(monkeypatch) -> None:
    calls: list[tuple[list[str], dict[str, object]]] = []
    monkeypatch.setattr("prepare_pr_body.shutil.which", lambda command: "/usr/bin/gh")
    monkeypatch.setattr("prepare_pr_body.github_repository", lambda gh: "waooaw/waooaw")

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return SimpleNamespace(stdout="")

    monkeypatch.setattr("prepare_pr_body.subprocess.run", fake_run)

    update_pull_request(481, "prepared body", "wc/109-process")

    assert len(calls) == 1
    command, kwargs = calls[0]
    assert command == [
        "/usr/bin/gh",
        "api",
        "--silent",
        "--method",
        "PATCH",
        "repos/waooaw/waooaw/issues/481",
        "--input",
        "-",
    ]
    assert json.loads(str(kwargs["input"])) == {
        "body": "prepared body",
        "labels": ["tier:2-feature", "status:pr-open", "awaiting:review"],
    }


def test_static_repository_validation_reports_catalog_and_compose_failures(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(
        "prepare_pr_body.yaml.safe_load",
        lambda content: {"schema": "invalid"},
    )
    monkeypatch.setattr(
        "prepare_pr_body.subprocess.run",
        lambda *args, **kwargs: SimpleNamespace(returncode=1, stderr="invalid compose", stdout=""),
    )

    violations = validate_static_repository(tmp_path)

    assert any("validation catalog" in violation for violation in violations)
    assert "Docker Compose: invalid compose" in violations


def test_preparation_head_rejects_unpushed_commit_by_default() -> None:
    try:
        preparation_head("a" * 40, "b" * 40, False)
    except ValueError as error:
        assert "does not match pushed branch HEAD" in str(error)
    else:
        raise AssertionError("unpublished commit was accepted without explicit prebinding")


def test_preparation_head_allows_explicit_existing_pr_prebinding() -> None:
    assert preparation_head("a" * 40, "b" * 40, True) == "a" * 40


def test_loaded_runtime_evidence_must_match_selected_head(tmp_path: Path) -> None:
    evidence_file = tmp_path / "runtime.json"
    evidence_file.write_text('{"commit_sha":"' + ("b" * 40) + '"}', encoding="utf-8")

    try:
        load_runtime_evidence(evidence_file, HEAD)
    except ValueError as error:
        assert "selected branch HEAD" in str(error)
    else:
        raise AssertionError("stale runtime evidence was accepted")


def test_runtime_evidence_is_inserted_before_author_review() -> None:
    source = "## Summary\n\nReady.\n\n## Author Review\n\nPending.\n"
    evidence = {
        "schema": "waooaw.goal006-runtime-lifecycle/v1",
        "passed": True,
        "commit_sha": HEAD,
        "initial_http_status": 503,
        "recovered_http_status": 200,
    }

    prepared = add_runtime_evidence(source, evidence)

    assert prepared.index("## Pre-PR Runtime Evidence") < prepared.index("## Author Review")
    assert '"initial_http_status": 503' in prepared
    assert '"recovered_http_status": 200' in prepared


def test_prepush_authority_is_generated_once_and_replaces_stale_identity() -> None:
    source = "## Summary\n\nReady.\n\n## Author Review\n\nPending.\n"
    stale = add_prepush_qualification_authority(source, {"candidate_sha": "b" * 40})
    prepared = add_prepush_qualification_authority(stale, {"candidate_sha": HEAD})

    assert prepared.count("## Pre-Push Qualification Authority") == 1
    assert f'"candidate_sha": "{HEAD}"' in prepared
    assert '"candidate_sha": "' + ("b" * 40) + '"' not in prepared
    assert prepared.index("## Pre-Push Qualification Authority") < prepared.index("## Author Review")


def test_candidate_evidence_status_replaces_stale_candidate_state() -> None:
    source = "## Summary\n\nReady.\n\n## Author Review\n\nPending.\n"
    stale = add_candidate_evidence_status(source, {"candidate_sha": "b" * 40, "qualification": "PASS"})
    prepared = add_candidate_evidence_status(body=stale, status={"candidate_sha": HEAD, "qualification": "PENDING"})

    assert prepared.count("## Candidate Evidence Status") == 1
    assert f'"candidate_sha": "{HEAD}"' in prepared
    assert '"qualification": "PENDING"' in prepared
    assert '"qualification": "PASS"' not in prepared


def test_qualification_status_requires_exact_candidate_and_complete_inventory(tmp_path: Path) -> None:
    evidence_file = tmp_path / "qualification.json"
    results = [{"result": "PASS"} for _ in range(40)] + [
        {"result": "BLOCKED", "disposition": "BLOCKED-DEFERRED"} for _ in range(3)
    ]
    evidence = {"candidate_sha": HEAD, "passed": True, "run_state": "PASSED", "gate_results": results}
    evidence_file.write_text(json.dumps(evidence), encoding="utf-8")

    assert qualification_status(evidence_file, HEAD) == "PASS"
    evidence["candidate_sha"] = "b" * 40
    evidence_file.write_text(json.dumps(evidence), encoding="utf-8")
    with pytest.raises(ValueError, match="exact-candidate"):
        qualification_status(evidence_file, HEAD)


def test_runtime_evidence_rejects_failed_gate() -> None:
    try:
        add_runtime_evidence("## Author Review\n", {"passed": False})
    except ValueError as error:
        assert "passed=true" in str(error)
    else:
        raise AssertionError("failed runtime evidence was accepted")


def test_business_platform_gate_covers_shared_runtime_and_deployment_paths() -> None:
    for path in (
        "src/business-platform/Program.cs",
        "tests/business-platform.Tests/OwnerGatewayCoverageTests.cs",
        "infrastructure/postgres/init/029_identity.sql",
        "infrastructure/postgres/init/61-wc120-whatsapp-traffic-reservations.sql",
        "architecture/reference/api-specs/business-platform.openapi.yaml",
    ):
        assert business_platform_gate_required([path])


def test_business_platform_gate_ignores_unrelated_paths() -> None:
    for path in (
        "web/components/auth/LoginView.tsx",
        "infrastructure/terraform/phase2/modules/workload/main.tf",
        "reviews/R-144-wc104-platform-it-expert-author-review.md",
    ):
        assert not business_platform_gate_required([path])


def test_release_qualification_gate_matches_ci_change_paths() -> None:
    for path in (
        "infrastructure/terraform/phase2/modules/workload/main.tf",
        "tests/pipeline/test_wc091_environment_readiness.py",
        "scripts/goal006_release_simulator.py",
        ".github/workflows/ci.yaml",
        "docker-compose.yml",
    ):
        assert release_qualification_gate_required([path])


def test_release_qualification_gate_ignores_application_only_paths() -> None:
    assert not release_qualification_gate_required(["web/components/auth/LoginView.tsx"])


def test_release_qualification_switch_accepts_default_on() -> None:
    body = "**Release Qualification:** ON\n**Release Qualification Authority:** N/A\n"
    assert release_qualification_enabled(body)


def test_release_qualification_switch_allows_founder_authorized_off() -> None:
    body = "**Release Qualification:** OFF\n**Release Qualification Authority:** Founder instruction - WC-111\n"
    assert not release_qualification_enabled(body)


@pytest.mark.parametrize("authority", ("", "N/A", "NONE", "TBD"))
def test_release_qualification_off_rejects_missing_or_placeholder_authority(
    authority: str,
) -> None:
    body = f"**Release Qualification:** OFF\n**Release Qualification Authority:** {authority}\n"
    with pytest.raises(ValueError, match="Founder authority"):
        release_qualification_enabled(body)


@pytest.mark.parametrize(
    "body",
    (
        "**Release Qualification Authority:** Founder instruction - WC-111\n",
        "**Release Qualification:** ON\n"
        "**Release Qualification:** OFF\n"
        "**Release Qualification Authority:** Founder instruction - WC-111\n",
    ),
)
def test_release_qualification_switch_rejects_missing_or_duplicate_mode(body: str) -> None:
    with pytest.raises(ValueError, match="exactly one"):
        release_qualification_enabled(body)


def test_expected_pr_labels_include_lifecycle_and_branch_tier() -> None:
    assert expected_pr_labels("fix/precheck") == (
        "tier:1-bugfix",
        "status:pr-open",
        "awaiting:review",
    )
    assert expected_pr_labels("agent/update/platform") == (
        "tier:3-constitutional",
        "status:pr-open",
        "awaiting:review",
    )
    assert expected_pr_labels("feature/new-flow")[0] == "tier:2-feature"


def test_update_pull_request_uses_bounded_rest_calls(monkeypatch, tmp_path: Path) -> None:
    body_file = tmp_path / "pr-body.md"
    body_file.write_text("prepared body\n", encoding="utf-8")
    calls: list[tuple[list[str], dict[str, object]]] = []

    def run(command: list[str], **kwargs: object) -> SimpleNamespace:
        calls.append((command, kwargs))
        return SimpleNamespace(returncode=0, stdout="dlai-sd/waooaw-platform\n")

    monkeypatch.setattr("prepare_pr_body.shutil.which", lambda executable: f"/usr/bin/{executable}")
    monkeypatch.setattr("prepare_pr_body.subprocess.run", run)

    update_pull_request(476, body_file, "wc/106-unified-docker-process")

    assert calls[0][0] == ["/usr/bin/gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"]
    assert calls[1][0] == [
        "/usr/bin/gh",
        "api",
        "--silent",
        "--method",
        "PATCH",
        "repos/dlai-sd/waooaw-platform/issues/476",
        "--input",
        "-",
    ]
    assert json.loads(calls[1][1]["input"]) == {
        "body": "prepared body\n",
        "labels": ["tier:2-feature", "status:pr-open", "awaiting:review"],
    }
    assert len(calls) == 2


def test_precheck_evidence_must_match_base_and_head() -> None:
    digest = changed_files_digest(["scripts/example.py"])
    evidence = {
        "schema": "waooaw.pr-prechecks/v4",
        "passed": True,
        "base_sha": "b" * 40,
        "commit_sha": HEAD,
        "changed_file_digest": digest,
        "graph_version": "wc109-prechecks-v15",
        "configuration_digest": "c" * 64,
        "runner_digest": "r" * 64,
    }
    assert validate_precheck_evidence(evidence, "b" * 40, HEAD, digest, "c" * 64, "r" * 64) == evidence

    for base_sha, head in (("c" * 40, HEAD), ("b" * 40, "d" * 40)):
        try:
            validate_precheck_evidence(evidence, base_sha, head, digest, "c" * 64, "r" * 64)
        except ValueError as error:
            assert "selected base and branch HEAD" in str(error)
        else:
            raise AssertionError("stale precheck evidence was accepted")


def test_exact_head_evidence_written_by_an_earlier_run_is_reused_and_stale_evidence_is_not(tmp_path: Path) -> None:
    # Rule V9: the second bind of the same head must not repeat the prechecks or the lifecycle gate.
    digest = changed_files_digest(["scripts/example.py"])
    precheck = {
        "schema": "waooaw.pr-prechecks/v4",
        "passed": True,
        "base_sha": "b" * 40,
        "commit_sha": HEAD,
        "changed_file_digest": digest,
        "graph_version": "wc109-prechecks-v15",
        "configuration_digest": "c" * 64,
        "runner_digest": "r" * 64,
    }
    precheck_file = tmp_path / "body.precheck-evidence.json"
    precheck_file.write_text(json.dumps(precheck), encoding="utf-8")

    assert reusable_precheck_evidence_file(precheck_file, "b" * 40, HEAD, digest, "c" * 64, "r" * 64) == precheck
    assert reusable_precheck_evidence_file(precheck_file, "b" * 40, "d" * 40, digest, "c" * 64, "r" * 64) is None
    assert reusable_precheck_evidence_file(precheck_file, "b" * 40, HEAD, digest, "x" * 64, "r" * 64) is None
    assert reusable_precheck_evidence_file(tmp_path / "missing.json", "b" * 40, HEAD, digest, "c" * 64, "r" * 64) is None

    runtime_file = tmp_path / "body.runtime-evidence.json"
    runtime_file.write_text(json.dumps({"passed": True, "commit_sha": HEAD}), encoding="utf-8")
    assert reusable_runtime_evidence(runtime_file, HEAD) == {"passed": True, "commit_sha": HEAD}
    runtime_file.write_text(json.dumps({"passed": False, "commit_sha": HEAD}), encoding="utf-8")
    assert reusable_runtime_evidence(runtime_file, HEAD) is None
    runtime_file.write_text("not json", encoding="utf-8")
    assert reusable_runtime_evidence(runtime_file, HEAD) is None
    assert reusable_runtime_evidence(tmp_path / "missing.json", HEAD) is None


def test_every_test_precheck_waits_for_a_static_check() -> None:
    # Rule V1 of standards/CI-VALIDATION-SPEED-POLICY.md: a test node never starts before its cheap check passes.
    test_nodes = set(PRECHECK_ORDER) - STATIC_PRECHECKS

    assert set(PRECHECK_DEPENDENCIES) == test_nodes
    assert set(PRECHECK_DEPENDENCIES.values()) <= STATIC_PRECHECKS


def test_precheck_evidence_rejects_changed_files_or_graph_version() -> None:
    evidence = {
        "schema": "waooaw.pr-prechecks/v4",
        "passed": True,
        "base_sha": "b" * 40,
        "commit_sha": HEAD,
        "changed_file_digest": "d" * 64,
        "graph_version": "wc104-prechecks-v4",
        "configuration_digest": "c" * 64,
        "runner_digest": "r" * 64,
    }

    for digest, graph_version in (("e" * 64, "wc104-prechecks-v4"), ("d" * 64, "stale")):
        try:
            validate_precheck_evidence(
                evidence,
                "b" * 40,
                HEAD,
                digest,
                "c" * 64,
                "r" * 64,
                graph_version,
            )
        except ValueError as error:
            assert "changed files" in str(error) or "gate graph" in str(error)
        else:
            raise AssertionError("stale precheck evidence was accepted")


def test_precheck_evidence_rejects_configuration_or_runner_mismatch() -> None:
    evidence = {
        "schema": "waooaw.pr-prechecks/v4",
        "passed": True,
        "base_sha": "b" * 40,
        "commit_sha": HEAD,
        "changed_file_digest": "d" * 64,
        "graph_version": "wc109-prechecks-v15",
        "configuration_digest": "c" * 64,
        "runner_digest": "r" * 64,
    }

    for config, runner, expected in (
        ("x" * 64, "r" * 64, "configuration"),
        ("c" * 64, "x" * 64, "runner"),
    ):
        try:
            validate_precheck_evidence(evidence, "b" * 40, HEAD, "d" * 64, config, runner)
        except ValueError as error:
            assert expected in str(error)
        else:
            raise AssertionError(f"stale {expected} identity was accepted")


def test_precheck_graph_canonicalizes_symbolic_base_before_digesting(monkeypatch, tmp_path: Path) -> None:
    base_sha = "b" * 40
    monkeypatch.setattr("prepare_pr_body.git", lambda *arguments: base_sha)
    monkeypatch.setattr("prepare_pr_body.selected_prechecks", lambda changed: {"scripts_quality"})
    monkeypatch.setattr("prepare_pr_body.shutil.which", lambda executable: f"/usr/bin/{executable}")
    monkeypatch.setattr("prepare_pr_body.gate_input_digest", lambda head, patterns: "p" * 64)
    monkeypatch.setattr(
        "prepare_pr_body.gate_execution_identity",
        lambda repository, gate, head, git_common_dir: {
            "catalog_version": "test",
            "gate_id": gate,
            "command_id": gate,
            "gate_implementation_digest": "i" * 64,
            "runner_digest": "r" * 64,
            "environment_digest": "e" * 64,
            "service_digest": "s" * 64,
        },
    )

    symbolic = precheck_nodes(tmp_path, tmp_path / ".git", "origin/main", HEAD, ["scripts/example.py"])
    resolved = precheck_nodes(tmp_path, tmp_path / ".git", base_sha, HEAD, ["scripts/example.py"])

    assert symbolic[0].command == resolved[0].command
    assert symbolic[0].command[symbolic[0].command.index("--base") + 1] == base_sha
    assert runner_digest(symbolic) == runner_digest(resolved)


def test_prepare_pr_body_uses_requirement_ledger_validator() -> None:
    source = (ROOT / "scripts/prepare_pr_body.py").read_text(encoding="utf-8")

    assert "validate_changed_ledgers" in source
    assert '"--preflight-only"' in source


def test_ai_native_conformance_line_is_bound_to_the_exact_head(tmp_path: Path) -> None:
    contracts = tmp_path / "work-contracts"
    contracts.mkdir()
    (contracts / "WC-300-touching.md").write_text(
        "**Touches a customer touchpoint or an agent skill:** YES\n", encoding="utf-8"
    )
    (contracts / "WC-301-plain.md").write_text("**Touches a customer touchpoint or an agent skill:** NO\n", encoding="utf-8")

    assert ai_native_conformance_result(tmp_path, ["work-contracts/WC-301-plain.md"], HEAD).startswith("NOT_APPLICABLE")
    assert ai_native_conformance_result(tmp_path, ["work-contracts/WC-300-touching.md"], HEAD) == f"PASS at {HEAD}"

    ratchet = tmp_path / "scripts"
    ratchet.mkdir()
    (ratchet / "run_ai_native_ratchet.py").write_text("", encoding="utf-8")
    assert ai_native_conformance_result(tmp_path, ["work-contracts/WC-300-touching.md"], HEAD) == f"FAIL at {HEAD}"
    result = tmp_path / "test-results/ai-native"
    result.mkdir(parents=True)
    (result / "ratchet-result.json").write_text(json.dumps({"ok": True, "head": "b" * 40, "dirty": False}), encoding="utf-8")
    assert ai_native_conformance_result(tmp_path, ["work-contracts/WC-300-touching.md"], HEAD) == f"FAIL at {HEAD}"
    (result / "ratchet-result.json").write_text(json.dumps({"ok": True, "head": HEAD, "dirty": False}), encoding="utf-8")
    assert ai_native_conformance_result(tmp_path, ["work-contracts/WC-300-touching.md"], HEAD) == f"PASS at {HEAD}"


def test_ai_native_conformance_line_replaces_stale_state_and_rejects_other_heads() -> None:
    body = add_ai_native_conformance("## Summary\n\nx\n\n## Author Review\n\nPending.\n", f"PASS at {'b' * 40}")
    body = add_ai_native_conformance(body, f"PASS at {HEAD}")

    assert body.count("**AI-Native Conformance:**") == 1
    assert body.index("## AI-Native Conformance") < body.index("## Author Review")
    assert validate_ai_native_conformance_line(body, HEAD) == []
    assert validate_ai_native_conformance_line(body, "c" * 40)[0].startswith("AI_NATIVE_CONFORMANCE_NOT_PASS")
    assert validate_ai_native_conformance_line("## Summary\n", HEAD)[0].startswith("AI_NATIVE_CONFORMANCE_LINE_MISSING")
    assert validate_ai_native_conformance_line(add_ai_native_conformance(body, f"FAIL at {HEAD}"), HEAD)


def test_typescript_quality_replaces_copied_node_modules_before_linking_runner_dependencies() -> None:
    source = (ROOT / "scripts/validation_control/run_typescript_quality_gate.sh").read_text(encoding="utf-8")

    remove = "rm -rf /tmp/web/node_modules"
    link = "ln -s /opt/waooaw-web/node_modules /tmp/web/node_modules"
    assert remove in source
    assert source.index(remove) < source.index(link)


def test_dotnet_gate_removes_stale_coverage_before_running() -> None:
    source = (ROOT / "scripts/validation_control/run_dotnet_test_gate.sh").read_text(encoding="utf-8")

    remove = 'rm -rf "$result_directory"'
    collect = '--collect:"XPlat Code Coverage"'
    assert remove in source
    assert source.index(remove) < source.index(collect)


def test_run_ci_prechecks_builds_current_gate_graph(monkeypatch, tmp_path: Path) -> None:
    captured: dict[str, object] = {}

    monkeypatch.setattr(
        "prepare_pr_body.git", lambda *arguments: "b" * 40 if "--git-common-dir" not in arguments else str(tmp_path)
    )
    monkeypatch.setattr("prepare_pr_body.shutil.which", lambda executable: f"/usr/bin/{executable}")
    monkeypatch.setattr(
        "prepare_pr_body.gate_execution_identity",
        lambda repository, gate, head, git_common_dir: {
            "catalog_version": "test",
            "gate_id": gate,
            "command_id": gate,
            "gate_implementation_digest": "i" * 64,
            "runner_digest": "r" * 64,
            "environment_digest": "e" * 64,
        },
    )

    def capture(nodes, **arguments):
        captured["nodes"] = nodes
        captured.update(arguments)
        return {"passed": True}

    monkeypatch.setattr("prepare_pr_body.run_prechecks", capture)

    assert run_ci_prechecks(
        "origin/main",
        HEAD,
        ["src/business-platform/Program.cs", "scripts/prepare_pr_body.py", ".github/workflows/ci.yaml"],
    )["passed"]
    nodes = captured["nodes"]
    assert [node.name for node in nodes] == [
        "gitleaks",
        "scripts_quality",
        "typescript_dependency_scan",
        "dotnet_quality_business_platform",
        "typescript_quality",
        "test_web",
        "business_platform",
    ]
    assert [node.command[node.command.index("--gate") + 1] for node in nodes] == [
        "precheck:gitleaks",
        "quality:scripts",
        "dep-scan:typescript",
        "quality:dotnet:business-platform",
        "quality:typescript",
        "test-web",
        "test-dotnet:business-platform",
    ]
    assert nodes[0].reusable is False
    assert nodes[1].heavy is False
    assert nodes[2].heavy is False
    assert nodes[2].reusable is False
    assert nodes[3].heavy is False
    assert nodes[4].heavy is False
    assert nodes[5].dependencies == ("typescript_quality",)
    assert nodes[6].dependencies == ("dotnet_quality_business_platform",)
    assert all("docker compose" not in " ".join(node.command) for node in nodes)
    assert all("run_release_qualification.sh" not in " ".join(node.command) for node in nodes)
    assert all(node.command[node.command.index("--base") + 1] == "b" * 40 for node in nodes)
    assert captured["graph_version"] == "wc109-prechecks-v15"
    assert captured["configuration_digest"] == configuration_digest()
    assert captured["runner_digest"] == runner_digest(nodes)
    assert nodes[0].runner_digest == "r" * 64


def test_compose_change_selects_exact_web_gate() -> None:
    selected = selected_prechecks(["docker-compose.yml"])
    policy = yaml.safe_load((ROOT / "validation/engineering-validation.yaml").read_text(encoding="utf-8"))

    assert "test_web" in selected
    assert policy["prechecks"]["test_web"]["gate"] == "test-web"


def test_runner_digest_binds_every_per_node_authority_field() -> None:
    from dataclasses import replace
    from precheck_orchestrator import PrecheckNode

    node = PrecheckNode(name="gate", command=("true",))
    baseline = runner_digest([node])
    mutations = (
        {"catalog_version": "v2"},
        {"gate_id": "gate:new"},
        {"command_id": "command-new"},
        {"gate_implementation_digest": "i" * 64},
        {"runner_digest": "sha256:" + "r" * 64},
        {"environment_digest": "e" * 64},
        {"service_digest": "s" * 64},
        {"input_digest": "i" * 64},
        {"input_patterns": ("src/**",)},
    )

    assert all(runner_digest([replace(node, **mutation)]) != baseline for mutation in mutations)


def test_execution_preflight_rejects_wrong_worktree_before_docker(monkeypatch, tmp_path: Path) -> None:
    repository_root = tmp_path / "selected"
    repository_root.mkdir()
    body_file = tmp_path / "pr-body.md"
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr("prepare_pr_body.git", lambda *arguments: "")

    try:
        execution_preflight(
            repository_root,
            body_file,
            tmp_path / "other",
            HEAD,
            HEAD,
            require_docker=False,
        )
    except ValueError as error:
        assert "selected worktree" in str(error)
    else:
        raise AssertionError("wrong worktree was accepted")


def test_execution_preflight_checks_tools_only_when_gates_will_run(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(
        "prepare_pr_body.git",
        lambda *arguments: str(tmp_path / ".githooks") if arguments == ("config", "--get", "core.hooksPath") else "",
    )
    monkeypatch.setattr("prepare_pr_body.shutil.which", lambda executable: None)

    execution_preflight(tmp_path, tmp_path / "pr-body.md", tmp_path, HEAD, HEAD, require_docker=False)
    try:
        execution_preflight(tmp_path, tmp_path / "pr-body.md", tmp_path, HEAD, HEAD, require_docker=True)
    except ValueError as error:
        assert "bash, docker, jq" in str(error)
    else:
        raise AssertionError("missing costly-run tools were accepted")


def test_execution_preflight_rejects_wrong_head(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr("prepare_pr_body.git", lambda *arguments: "")

    try:
        execution_preflight(tmp_path, tmp_path / "pr-body.md", tmp_path, "b" * 40, HEAD, require_docker=False)
    except ValueError as error:
        assert "local HEAD" in str(error)
    else:
        raise AssertionError("wrong HEAD was accepted")


def test_execution_preflight_rejects_read_only_output_before_docker(monkeypatch, tmp_path: Path) -> None:
    body_file = tmp_path / "pr-body.md"
    body_file.write_text("body", encoding="utf-8")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr("prepare_pr_body.git", lambda *arguments: "")
    monkeypatch.setattr(
        "prepare_pr_body.os.access",
        lambda path, mode: Path(path) != body_file.resolve(),
    )
    docker_checked: list[str] = []
    monkeypatch.setattr(
        "prepare_pr_body.shutil.which",
        lambda executable: docker_checked.append(executable) or f"/usr/bin/{executable}",
    )

    with pytest.raises(ValueError, match="output file is not writable"):
        execution_preflight(tmp_path, body_file, tmp_path, HEAD, HEAD, require_docker=True)

    assert docker_checked == []


def test_execution_preflight_probes_body_and_evidence_atomic_replacement(monkeypatch, tmp_path: Path) -> None:
    body_file = tmp_path / "pr-body.md"
    body_file.write_text("body", encoding="utf-8")
    probed: list[Path] = []
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(
        "prepare_pr_body.git",
        lambda *arguments: str(tmp_path / ".githooks") if arguments == ("config", "--get", "core.hooksPath") else "",
    )
    monkeypatch.setattr("prepare_pr_body.probe_atomic_output", lambda path: probed.append(path))

    execution_preflight(tmp_path, body_file, tmp_path, HEAD, HEAD, require_docker=False)

    assert probed == [body_file, body_file.with_suffix(".precheck-evidence.json")]


def test_execution_preflight_rejects_tracked_worktree_changes(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr("prepare_pr_body.git", lambda *arguments: " M scripts/prepare_pr_body.py")

    try:
        execution_preflight(tmp_path, tmp_path / "pr-body.md", tmp_path, HEAD, HEAD, require_docker=False)
    except ValueError as error:
        assert "tracked worktree changes" in str(error)
    else:
        raise AssertionError("dirty tracked worktree was accepted")


def test_execution_preflight_checks_each_docker_capability(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr("prepare_pr_body.git", lambda *arguments: "")
    monkeypatch.setattr("prepare_pr_body.shutil.which", lambda executable: f"/usr/bin/{executable}")

    for failing_subcommand, expected in (("info", "daemon"), ("compose", "Compose"), ("buildx", "Buildx")):
        monkeypatch.setattr(
            "prepare_pr_body.subprocess.run",
            lambda command, failing=failing_subcommand, **unused: SimpleNamespace(returncode=1 if command[1] == failing else 0),
        )
        try:
            execution_preflight(tmp_path, tmp_path / "pr-body.md", tmp_path, HEAD, HEAD, require_docker=True)
        except ValueError as error:
            assert expected in str(error)
        else:
            raise AssertionError(f"unavailable Docker {failing_subcommand} was accepted")


def test_platform_state_violations_report_each_stale_surface(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr("prepare_pr_body.synchronize", lambda **unused: [Path("README.md")])
    monkeypatch.setattr("prepare_pr_body.load_manifest", lambda root: {"revision": 1})
    monkeypatch.setattr("prepare_pr_body.process_control_violations", lambda root, manifest: ["stale digest for a.md"])
    monkeypatch.setattr("prepare_pr_body.ledger_gaps", lambda root, base: ["#9"])

    found = platform_state_violations(tmp_path, "origin/main")

    assert found[0].startswith("README.md is stale")
    assert "stale digest for a.md" in found
    assert any("lacks merged pull requests #9" in item for item in found)


def test_platform_state_violations_pass_for_the_repository_tree() -> None:
    assert platform_state_violations(ROOT, "HEAD", check_ledger=False) == []
