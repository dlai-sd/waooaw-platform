# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md §5 S04 (WC233-R004, R014, R018, R023)
# Constitutional basis: C-059 (Implementation Traceability)
"""Key-level configuration impact: narrow only on a successful comparison, broaden on everything else."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
import yaml

from validation_policy import changed_config_keys, classify_paths, validate_policy

ROOT = Path(__file__).resolve().parents[2]
POLICY = yaml.safe_load((ROOT / "validation/engineering-validation.yaml").read_text(encoding="utf-8"))
SETTINGS = "infrastructure/platform-settings/demo.json"
ADMISSION = {
    "secrets",
    "constitutional-commit-gate",
    "author-review-gate",
    "authorization-tier-check",
    "quality:commitlint",
}
BASE, HEAD = "b" * 40, "h" * 40


def settings(**feature: object) -> str:
    base: dict[str, object] = {"workbench_enabled": True, "trial_model": {"provider": "google", "tier": "MID"}}
    base.update(feature)
    return json.dumps({"feature_settings": base, "safe_fetch_worker": {"enabled": False}})


def classify(before: str | None, after: str | None, *paths: str) -> dict[str, object]:
    blobs = {(BASE, SETTINGS): before, (HEAD, SETTINGS): after}
    return classify_paths(
        POLICY,
        list(paths) or [SETTINGS],
        base_sha=BASE,
        head_sha=HEAD,
        read_blob=lambda revision, path: blobs.get((revision, path)),
    )


def gates(result: dict[str, object]) -> set[str]:
    selected = result["selected_gates"]
    assert isinstance(selected, list)
    return set(selected)


def is_full(result: dict[str, object]) -> bool:
    return gates(result) == set(POLICY["full_gates"])


# ── the committed contract is valid and complete ───────────────────────────────────────────────────────────────


def test_the_committed_policy_is_valid() -> None:
    assert validate_policy(POLICY) == []


def test_a_key_may_select_gates_but_never_components_so_a_settings_change_never_builds_an_image() -> None:
    broken = json.loads(json.dumps(POLICY))
    broken["config_dependencies"]["platform-settings"]["keys"]["feature_settings.workbench_enabled"] = {
        "components": ["business-platform"]
    }
    assert any(item.startswith("CONFIG_KEY_COMPONENTS_NOT_ALLOWED") for item in validate_policy(broken))


def test_a_reader_that_validates_something_must_name_the_gate_that_does() -> None:
    broken = json.loads(json.dumps(POLICY))
    broken["config_dependencies"]["platform-settings"]["readers"]["tests/pipeline/test_wc212_dma_settings.py"] = {
        "role": "schema"
    }
    assert any(item.startswith("CONFIG_READER_UNVALIDATED") for item in validate_policy(broken))


def test_a_declared_gate_that_does_not_exist_is_a_violation() -> None:
    broken = json.loads(json.dumps(POLICY))
    broken["config_dependencies"]["platform-settings"]["keys"]["feature_settings.workbench_enabled"] = {"gates": ["no:such-gate"]}
    assert "GATE_UNDEFINED: no:such-gate" in validate_policy(broken)


def leaf_keys(document: object, prefix: str = "") -> list[str]:
    if isinstance(document, dict) and document:
        return [leaf for key, value in document.items() for leaf in leaf_keys(value, f"{prefix}.{key}" if prefix else key)]
    return [prefix]


def test_every_key_in_every_committed_settings_file_has_an_owner() -> None:
    declared = POLICY["config_dependencies"]["platform-settings"]["keys"]
    for path in sorted((ROOT / "infrastructure/platform-settings").glob("*.json")):
        for key in leaf_keys(json.loads(path.read_text(encoding="utf-8"))):
            owned = any(key == name or key.startswith(f"{name}.") for name in declared)
            assert owned, f"{path.name}: {key} has no owner in config_dependencies (it would broaden validation)"


# ── reader discovery and drift: the scan finds readers, the contract decides ──────────────────────────────────

SKIPPED = ("validation/evidence", "work-contracts", "architecture/reference/engineering-map", "infrastructure/platform-settings")


def discovered_readers() -> set[str]:
    found: set[str] = set()
    for directory, names, files in os.walk(ROOT):
        relative = Path(directory).relative_to(ROOT).as_posix()
        if any(relative == skip or relative.startswith(f"{skip}/") for skip in SKIPPED) or any(
            part in {".git", "node_modules", "test-results", ".terraform", "__pycache__", ".next"}
            for part in Path(relative).parts
        ):
            names[:] = []
            continue
        for name in files:
            if name.endswith((".md", ".pyc", ".png", ".svg", ".lock")):
                continue
            path = Path(directory, name)
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            if "platform-settings" in text:
                relative_path = path.relative_to(ROOT).as_posix()
                if relative_path != "validation/engineering-validation.yaml" and not relative_path.startswith(
                    "tests/pipeline/test_wc233_"
                ):
                    found.add(relative_path)
    return found


def test_a_new_or_removed_reader_of_the_settings_files_fails_until_it_is_classified() -> None:
    declared = set(POLICY["config_dependencies"]["platform-settings"]["readers"])
    discovered = discovered_readers()
    assert discovered - declared == set(), "unclassified reader(s): declare them in config_dependencies (role and validated_by)"
    assert declared - discovered == set(), "declared reader(s) that no longer mention the settings files: remove or fix them"


def test_every_pytest_reader_that_the_settings_gate_claims_is_in_the_settings_command() -> None:
    command = POLICY["commands"]["quality-settings"]["shell"]
    readers = POLICY["config_dependencies"]["platform-settings"]["readers"]
    for path, detail in readers.items():
        if "quality:settings" in detail.get("validated_by", []) and path.endswith(".py") and path.startswith("tests/"):
            assert path in command, f"{path} is declared validated by quality:settings but the gate does not run it"
    # Every test the gate runs exists, so a rename cannot silently shrink the gate.
    for token in command.split():
        if token.startswith("tests/"):
            assert (ROOT / token).is_file(), token


def test_the_behavioural_reader_is_validated_by_a_gate_that_selects_no_image_build() -> None:
    readers = POLICY["config_dependencies"]["platform-settings"]["readers"]
    behaviour = readers["tests/business-platform.Tests/AcceptanceSynthetic/SyntheticEffectsTests.cs"]
    assert behaviour["validated_by"] == ["test-dotnet:business-platform"]
    assert (ROOT / "tests/business-platform.Tests/AcceptanceSynthetic/SyntheticEffectsTests.cs").is_file()


# ── hosted execution: the gate is defined, enforced and run by a job, not only selected ──────────────────────


def test_the_settings_gate_is_defined_baselined_and_executed_by_a_hosted_job() -> None:
    assert "quality:settings" in POLICY["full_gates"]
    assert POLICY["gates"]["quality:settings"]["runner_id"] == "python"
    baseline = yaml.safe_load((ROOT / "validation/authoritative-gate-baseline.yaml").read_text(encoding="utf-8"))
    assert "quality:settings" in baseline["workflows"][".github/workflows/code-quality.yaml"]["catalog_gates"]
    workflow = yaml.safe_load((ROOT / ".github/workflows/code-quality.yaml").read_text(encoding="utf-8"))
    job = workflow["jobs"]["settings-quality"]
    assert job["needs"] == ["runner-supply", "validation-plan"]
    assert "'quality:settings'" in job["if"]
    assert any(step.get("with", {}).get("gate-id") == "quality:settings" for step in job["steps"])
    assert (
        "settings-quality" in workflow["jobs"]["shadow-comparison"]["needs"] if "shadow-comparison" in workflow["jobs"] else True
    )


# ── selection: added, modified, removed, nested, multiple, unknown ───────────────────────────────────────────


def test_an_added_mapped_key_selects_only_the_settings_gate_and_admission() -> None:
    result = classify(settings(), settings(wc232_experience_enabled=True))
    assert gates(result) == ADMISSION | {"quality:settings"}
    assert result["service_builds"] == [] and result["selected_components"] == []


def test_a_modified_mapped_key_selects_the_same_narrow_set() -> None:
    result = classify(settings(workbench_enabled=True), settings(workbench_enabled=False))
    assert gates(result) == ADMISSION | {"quality:settings"}


def test_a_removed_key_counts_as_changed() -> None:
    result = classify(settings(wc232_experience_enabled=True), settings())
    assert gates(result) == ADMISSION | {"quality:settings"}
    assert any("wc232_experience_enabled" in reason for reason in result["reasons"])  # type: ignore[union-attr]


def test_a_nested_key_resolves_to_its_most_specific_declared_owner() -> None:
    before = settings()
    after = json.dumps(
        {
            "feature_settings": {"workbench_enabled": True, "trial_model": {"provider": "openai", "tier": "MID"}},
            "safe_fetch_worker": {"enabled": False},
        }
    )
    result = classify(before, after)
    assert gates(result) == ADMISSION | {"quality:settings"}
    assert any("feature_settings.trial_model.provider" in reason for reason in result["reasons"])  # type: ignore[union-attr]


def test_a_behavioural_key_selects_the_business_platform_tests_directly_and_builds_nothing() -> None:
    result = classify(settings(acceptance_synthetic_tenants_enabled=False), settings(acceptance_synthetic_tenants_enabled=True))
    assert "test-dotnet:business-platform" in gates(result)
    assert "quality:settings" in gates(result)
    assert result["service_builds"] == [], "a configuration key must never trigger an image build"
    assert result["selected_components"] == []
    assert [item["gate"] for item in result["dotnet_test_matrix"]] == ["test-dotnet:business-platform"]  # type: ignore[union-attr]
    assert result["python_test_matrix"] == []


def test_multiple_simultaneous_changes_union_their_gates_and_stay_narrow() -> None:
    result = classify(
        settings(workbench_enabled=True, acceptance_synthetic_tenants_enabled=False),
        settings(workbench_enabled=False, acceptance_synthetic_tenants_enabled=True, wc232_experience_enabled=True),
    )
    assert gates(result) == ADMISSION | {"quality:settings", "test-dotnet:business-platform"}
    assert result["service_builds"] == []


def test_an_unmapped_new_key_broadens_to_everything() -> None:
    result = classify(settings(), settings(a_key_nobody_declared=True))
    assert is_full(result)
    assert any("unmapped config key" in reason for reason in result["reasons"])  # type: ignore[union-attr]


def test_a_formatting_only_change_selects_the_settings_gate_and_nothing_else() -> None:
    reformatted = json.dumps(json.loads(settings()), indent=4)
    result = classify(settings(), reformatted)
    assert gates(result) == ADMISSION | {"quality:settings"}
    assert any("content unchanged" in reason for reason in result["reasons"])  # type: ignore[union-attr]


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (settings(), "{not json"),
        ("{not json", settings()),
        (settings(), None),
        (settings(), "[1, 2]"),
        (settings(), json.dumps("a string")),
    ],
    ids=["malformed head", "malformed base", "deleted file", "non-object head", "scalar head"],
)
def test_a_file_that_cannot_be_compared_broadens(before: str | None, after: str | None) -> None:
    assert is_full(classify(before, after))


def test_a_missing_base_or_head_revision_broadens() -> None:
    result = classify_paths(POLICY, [SETTINGS], base_sha="", head_sha="", read_blob=lambda *_: settings())
    assert gates(result) == set(POLICY["full_gates"])
    assert changed_config_keys(SETTINGS, BASE, "", lambda *_: settings()) is None


def test_a_new_settings_file_counts_every_key_as_changed() -> None:
    result = classify(None, settings())
    assert gates(result) == ADMISSION | {"quality:settings"}


def test_a_settings_change_alongside_an_unknown_path_still_broadens() -> None:
    result = classify(settings(), settings(workbench_enabled=False), SETTINGS, "somewhere/unclassified.bin")
    assert is_full(result)


# ── test and reader edits, derived documents, shared dependencies ──────────────────────────────────────────


@pytest.mark.parametrize(
    "path",
    [
        "tests/pipeline/test_wc212_dma_settings.py",
        "tests/pipeline/test_wc213_approval_window_setting.py",
        "tests/pipeline/test_wc218_media_infrastructure.py",
        "tests/pipeline/test_wc225_employed_settings.py",
        "tests/pipeline/test_wc232_experience_switches.py",
    ],
)
def test_editing_a_settings_test_selects_the_gate_that_runs_it(path: str) -> None:
    result = classify_paths(POLICY, [path], base_sha=BASE, head_sha=HEAD)
    assert gates(result) == ADMISSION | {"quality:settings"}
    assert result["service_builds"] == []


def test_the_deployment_input_test_selects_the_settings_gate_and_keeps_its_release_qualification_owner() -> None:
    result = classify_paths(POLICY, ["tests/pipeline/test_goal006_deployment_inputs.py"], base_sha=BASE, head_sha=HEAD)
    assert {"quality:settings", "release-qualification"} <= gates(result)
    assert result["service_builds"] == []


@pytest.mark.parametrize(
    "path",
    [
        "README.md",
        "ARCHITECTURE.md",
        "SPRINT-REGISTRY.md",
        "knowledge/index.md",
        "constitution/AGENT-ENTRY.md",
        "constitution/PROJECT_STATE.md",
        "architecture/reference/work-contract-delivery-ledger.yaml",
    ],
)
def test_every_derived_state_document_selects_the_state_gate_not_the_heavy_script_gate(path: str) -> None:
    result = classify_paths(POLICY, [path], base_sha=BASE, head_sha=HEAD)
    assert gates(result) == ADMISSION | {"quality:state"}, "derived documents are checked for currency, never ignored by filename"
    assert "quality:scripts" not in gates(result)
    assert result["service_builds"] == []


def test_the_state_gate_keeps_every_check_a_derived_document_can_affect() -> None:
    state = POLICY["commands"]["quality-state"]["shell"]
    scripts = POLICY["commands"]["quality-scripts"]["shell"]
    for required in (
        "python scripts/ai_resource_governance.py",
        "tests/scripts/test_ai_resource_governance.py",
        "python scripts/sync_platform_state.py --check",
        "python scripts/verify_process_control.py --check",
        "tests/platform/test_platform_state_sync.py",
        "tests/platform/test_platform_state_derivation.py",
        "tests/pipeline/test_process_control_verifier.py",
        "tests/pipeline/test_platform_it_process_intake.py",
        "tests/pipeline/test_prepare_pr_body.py -k platform_state",
    ):
        assert required in state, required
        assert required in scripts, f"{required}: parity, quality:scripts must keep it too"
    # The state gate must not drag in the heavy parts it exists to avoid.
    for heavy in ("ruff", "mypy", "tests/professional_evaluation", "tests/visitor_simulation", "tests/blast_radius"):
        assert heavy not in state, heavy
    for token in state.split():
        if token.startswith("tests/"):
            assert (ROOT / token.split("::")[0]).exists(), token


def test_a_derived_document_that_cannot_be_read_by_the_checks_is_not_in_the_documentation_list() -> None:
    documentation = POLICY["documentation_only"]
    for derived in (
        "README.md",
        "ARCHITECTURE.md",
        "SPRINT-REGISTRY.md",
        "knowledge/index.md",
        "constitution/AGENT-ENTRY.md",
        "constitution/PROJECT_STATE.md",
        "architecture/reference/work-contract-delivery-ledger.yaml",
    ):
        assert derived not in documentation


def test_a_json_change_that_is_semantically_a_no_op_selects_no_config_dependency_beyond_the_file_gate() -> None:
    original = settings()
    reordered = json.dumps(json.loads(original), sort_keys=True)
    assert changed_config_keys(SETTINGS, BASE, HEAD, lambda revision, _path: original if revision == BASE else reordered) == set()
    result = classify(original, reordered)
    assert gates(result) == ADMISSION | {"quality:settings"}
    assert any("content unchanged" in reason for reason in result["reasons"])  # type: ignore[union-attr]


def test_a_type_change_is_never_mistaken_for_a_no_op() -> None:
    # In Python True == 1; the comparison must not inherit that.
    assert changed_config_keys(
        SETTINGS, BASE, HEAD, lambda r, _p: settings(workbench_enabled=True) if r == BASE else settings(workbench_enabled=1)
    ) == {"feature_settings.workbench_enabled"}
    assert changed_config_keys(SETTINGS, BASE, HEAD, lambda r, _p: settings(count=1) if r == BASE else settings(count=1.0)) == {
        "feature_settings.count"
    }


def test_a_list_valued_key_is_compared_whole_and_in_order() -> None:
    def blobs(revision: str, _path: str) -> str:
        return settings(employed_adapters=["a", "b"] if revision == BASE else ["b", "a"])

    assert changed_config_keys(SETTINGS, BASE, HEAD, blobs) == {"feature_settings.employed_adapters"}


def test_a_mixed_settings_and_source_change_keeps_the_source_selection_and_adds_the_settings_gate() -> None:
    blobs = {(BASE, SETTINGS): settings(), (HEAD, SETTINGS): settings(workbench_enabled=False)}
    result = classify_paths(
        POLICY,
        [SETTINGS, "src/business-platform/Program.cs"],
        base_sha=BASE,
        head_sha=HEAD,
        read_blob=lambda revision, path: blobs.get((revision, path)),
    )
    selected = gates(result)
    assert "quality:settings" in selected
    assert "business-platform" in result["service_builds"], "the source change still builds its own image"  # type: ignore[operator]
    assert "test-dotnet:business-platform" in selected
    assert result["service_builds"] == ["business-platform"] or "business-platform" in result["service_builds"]  # type: ignore[operator]


def test_a_mixed_settings_and_unclassified_source_change_broadens() -> None:
    assert is_full(classify(settings(), settings(workbench_enabled=False), SETTINGS, "tools/unclassified.bin"))


# ── required-check compatibility when the heavy jobs are skipped ─────────────────────────────────────────────

# Job names that required status checks may reference. Adding jobs is compatible; renaming or removing one is not.
PINNED_JOB_NAMES = {
    "ci.yaml": {
        ".NET unit tests",
        "Attest exact-seven release manifest",
        "C-059 Constitutional Commit Gate",
        "C-065 Author Review Gate",
        "C-066 Authorization Tier Check",
        "Dependency vulnerability scan",
        "License compliance",
        "OpenAPI + Proto lint",
        "Python unit tests + lint",
        "Release qualification",
        "Release qualification control",
        "SAST — CodeQL",
        "Secret detection",
        "Static workflow and Docker preflight",
        "Test Champion QA Campaign",
        "Trivy image scan",
        "WC-124 persistent-state blocking gates",
        "Web unit tests + type check",
    },
    "code-quality.yaml": {
        ".NET — CSharpier + analyzers + StyleCop",
        "C-073 Traceability scan (constitutional annotations)",
        "Commit message lint (C-059 traceability)",
        "Constitutional naming audit",
        "Hosted Shadow comparison",
        "OTel span PII audit",
        "Proto — buf lint + breaking",
        "Python scripts — ruff + mypy",
        "SQL — sqlfluff lint",
        "TypeScript — Biome + tsc strict",
    },
}


@pytest.mark.parametrize("name", sorted(PINNED_JOB_NAMES))
def test_no_existing_required_check_name_was_renamed_or_removed(name: str) -> None:
    workflow = yaml.safe_load((ROOT / ".github/workflows" / name).read_text(encoding="utf-8"))
    names = {job.get("name") for job in workflow["jobs"].values()}
    assert PINNED_JOB_NAMES[name] <= names, PINNED_JOB_NAMES[name] - names


def test_the_aggregators_treat_a_skipped_heavy_job_as_not_blocking() -> None:
    ci = yaml.safe_load((ROOT / ".github/workflows/ci.yaml").read_text(encoding="utf-8"))
    quality = yaml.safe_load((ROOT / ".github/workflows/code-quality.yaml").read_text(encoding="utf-8"))
    assert "always()" in ci["jobs"]["qa-campaign"]["if"]
    assert "always()" in quality["jobs"]["shadow-comparison"]["if"]
    campaign = json.dumps(ci["jobs"]["qa-campaign"])
    assert 'result == \\"failure\\"' in campaign, "only a failed gate blocks; a skipped gate does not"


def test_every_new_quality_job_is_conditional_on_its_own_gate_so_it_is_skipped_not_failed() -> None:
    quality = yaml.safe_load((ROOT / ".github/workflows/code-quality.yaml").read_text(encoding="utf-8"))
    for job_id, gate in (("settings-quality", "quality:settings"), ("state-quality", "quality:state")):
        job = quality["jobs"][job_id]
        assert f"'{gate}'" in job["if"] and "execution_gates" in job["if"]
        assert job["needs"] == ["runner-supply", "validation-plan"]
        assert quality["jobs"]["shadow-comparison"]["needs"].count(job_id) == 1


@pytest.mark.parametrize("path", ["pyproject.toml", "requirements-test.txt", "docker-compose.yml", ".github/workflows/ci.yaml"])
def test_shared_dependencies_still_broaden_everything(path: str) -> None:
    assert is_full(classify_paths(POLICY, [path], base_sha=BASE, head_sha=HEAD))


def test_a_source_change_does_not_gain_or_lose_the_script_gate_tests_it_had() -> None:
    # Execution parity: nothing was removed from quality:scripts, and the settings gate only adds.
    command = POLICY["commands"]["quality-scripts"]["shell"]
    assert "tests/pipeline/test_goal006_deployment_inputs.py" in command
    assert "pytest tests/professional_evaluation -q" in command
    result = classify_paths(POLICY, ["src/business-platform/Program.cs"], base_sha=BASE, head_sha=HEAD)
    assert "quality:settings" not in gates(result) or is_full(result)


def test_unknown_paths_still_broaden() -> None:
    assert is_full(classify_paths(POLICY, ["somewhere/unclassified.bin"], base_sha=BASE, head_sha=HEAD))


# ── execution parity: every test the settings and state gates carry is still executed for every relevant change ──


def _command_of(gate: str) -> str:
    gate_definition = POLICY["gates"].get(gate)
    if gate_definition is None:
        return ""
    command = POLICY["commands"].get(gate_definition["command_id"], {})
    return str(command.get("shell", ""))


def _executed_by_selected_gates(result: dict[str, object], needle: str) -> bool:
    directory = needle.rsplit("/", 1)[0] + "/"
    return is_full(result) or any(
        needle in _command_of(gate) or f"pytest {directory.rstrip('/')} " in _command_of(gate) for gate in gates(result)
    )


def _tests_in(command_name: str) -> list[str]:
    return [token for token in POLICY["commands"][command_name]["shell"].split() if token.startswith("tests/")]


@pytest.mark.parametrize("command_name", ["quality-settings", "quality-state"])
def test_every_test_of_the_new_gates_runs_when_the_test_itself_changes(command_name: str) -> None:
    for token in _tests_in(command_name):
        test_file = token.split("::")[0]
        result = classify_paths(POLICY, [test_file], base_sha=BASE, head_sha=HEAD)
        assert _executed_by_selected_gates(result, test_file), f"editing {test_file} would not run it"


def test_every_settings_reader_change_runs_the_test_that_claims_to_validate_it() -> None:
    readers = POLICY["config_dependencies"]["platform-settings"]["readers"]
    for path, detail in readers.items():
        for gate in detail.get("validated_by", []):
            result = classify_paths(POLICY, [path], base_sha=BASE, head_sha=HEAD)
            assert gate in gates(result) or is_full(result), f"changing reader {path} does not run {gate}"


@pytest.mark.parametrize(
    "path", ["scripts/sync_platform_state.py", "scripts/verify_process_control.py", "scripts/ai_resource_governance.py"]
)
def test_a_source_change_to_a_state_checker_still_runs_the_heavy_script_gate_and_the_state_tests(path: str) -> None:
    result = classify_paths(POLICY, [path], base_sha=BASE, head_sha=HEAD)
    assert "quality:scripts" in gates(result) or is_full(result)


def test_quality_scripts_still_contains_every_test_of_the_state_and_settings_gates_that_it_had() -> None:
    scripts = POLICY["commands"]["quality-scripts"]["shell"]
    for command_name in ("quality-state",):
        for token in _tests_in(command_name):
            assert token in scripts, f"{token} was removed from quality:scripts"
    assert "tests/pipeline/test_goal006_deployment_inputs.py" in scripts


# ── release qualification: the lane scope is decided before any runner is resolved or pulled (WC233-R038) ──────


def test_release_lane_scope_is_decided_by_the_plan_before_the_job_resolves_or_pulls_a_runner() -> None:
    ci = yaml.safe_load((ROOT / ".github/workflows/ci.yaml").read_text(encoding="utf-8"))
    job = ci["jobs"]["release-qualification"]
    assert "validation-plan" in job["needs"]
    assert "release_lanes != '[]'" in job["if"], "a release with no applicable lane must skip the whole job, pulls included"
    pulls = [step for step in job["steps"] if step.get("uses") == "./.github/actions/use-validation-runner"]
    assert len(pulls) == 2
    for pull in pulls:
        assert "needs.validation-plan.outputs.release_" in pull["if"], (
            "a runner is pulled only when the plan says a lane needs it"
        )
    steps = [step.get("name", "") for step in job["steps"]]
    assert steps.index("Execute catalog release qualification") > max(steps.index(step.get("name", "")) for step in pulls)


def test_the_plan_requires_the_azure_runner_only_for_the_azure_lane_and_the_full_runner_only_for_the_others() -> None:
    plan = (ROOT / ".github/workflows/validation-plan.yaml").read_text(encoding="utf-8")
    assert "release_azure_runner_required=$RELEASE_RUN_AZURE" in plan
    assert '"$RELEASE_RUN_TESTS" == true || "$RELEASE_RUN_POSTGRES" == true || "$RELEASE_RUN_SIMULATOR" == true' in plan


def test_a_codeql_configuration_change_broadens_to_the_full_analysis() -> None:
    assert is_full(classify_paths(POLICY, [".github/codeql/codeql-config.yml"], base_sha=BASE, head_sha=HEAD))
