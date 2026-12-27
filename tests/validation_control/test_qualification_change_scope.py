from copy import deepcopy
import json
from pathlib import Path

import jsonschema
import pytest
import yaml

from validation_control.orchestrator import build_execution_plan
from validation_control.qualification_change_scope import full_scope, scope_for_changes, shell_output
from validation_policy import classify_paths

ROOT = Path(__file__).resolve().parents[2]
CATALOG = yaml.safe_load((ROOT / "validation/engineering-validation.yaml").read_text(encoding="utf-8"))


def test_pull_request_and_push_runs_choose_release_lanes_with_the_same_selector() -> None:
    # A push to main diffs before..sha and feeds the same file list to the same selector; no event-specific branch.
    plan = (ROOT / ".github/workflows/validation-plan.yaml").read_text(encoding="utf-8")

    assert "PUSH_BASE_SHA: ${{ github.event.before }}" in plan
    assert 'git diff --name-only --find-renames "$base_sha" "$head_sha" > test-results/wc102/changed-files.txt' in plan
    lane_step = plan.split('release_scope="$RUNNER_TEMP/release-scope.env"', 1)[1].split("release_lanes=$(jq", 1)[0]
    assert "qualification_change_scope.py" in lane_step
    assert "--changed-files test-results/wc102/changed-files.txt" in lane_step
    assert "EVENT_NAME" not in lane_step


def test_business_platform_controller_change_selects_dotnet_integration_and_the_trial_chain_lane() -> None:
    scope = scope_for_changes(("src/business-platform/Controllers/AgentsController.cs",))

    assert scope.integration_dotnet is True
    assert scope.mutation_dotnet is False
    assert scope.mutation_python is False
    # WC179-R018: the end-to-end Trial test runs in the postgres lane when any Trial-chain service or init file changes.
    assert scope.release_lanes == ("postgres",)
    assert scope.broadened is False


def test_every_trial_chain_input_selects_the_postgres_lane() -> None:
    for path in (
        "src/billing-engine/trial/service.py",
        "src/professional-runtime/relationship_workspace.py",
        "src/business-platform/Services/RelationshipTrialService.cs",
        "infrastructure/postgres/init/99zzzzzzzz-wc179-01-wallet-account-lock.sql",
    ):
        assert scope_for_changes((path,)).release_lanes == ("postgres",), path

    assert scope_for_changes(("src/ai-runtime/providers/router.py",)).release_lanes == ()


def test_each_mutation_gate_tracks_only_its_owned_runtime() -> None:
    dotnet = scope_for_changes(("src/constitutional-engine/Services/EvidenceService.cs",))
    python = scope_for_changes(("src/ai-runtime/providers/router.py",))

    assert dotnet.mutation_dotnet is True and dotnet.mutation_python is False
    assert python.mutation_python is True and python.mutation_dotnet is False


def test_release_scope_selects_only_affected_lane() -> None:
    scope = scope_for_changes(("infrastructure/recovery/phase2/fixtures/valid-recovery-bundle.json",))

    assert scope.release_lanes == ("simulator",)
    assert "RELEASE_RUN_SIMULATOR=true" in shell_output("release-qualification", scope)
    assert "RELEASE_RUN_AZURE=false" in shell_output("release-qualification", scope)


def test_shared_validation_change_broadens_every_expensive_gate() -> None:
    scope = scope_for_changes(("scripts/validation_control/catalog_execution.py",))

    assert scope == full_scope()


def test_planning_only_inputs_do_not_select_release_qualification() -> None:
    scope = scope_for_changes(
        (
            "requirements-validation-plan.txt",
            "scripts/validation_control/hosted_policy.py",
        )
    )

    assert scope.release_lanes == ()
    assert scope.broadened is False


def test_azure_verifier_image_selects_only_azure_lane() -> None:
    scope = scope_for_changes(("architecture/reference/dockerfiles/Dockerfile.test-runner-azure",))

    assert scope.release_lanes == ("azure",)
    assert scope.broadened is False


def test_missing_or_ambiguous_scope_broadens_instead_of_skipping() -> None:
    assert scope_for_changes(()) == full_scope()
    assert scope_for_changes(("unexpected-root/runtime.conf",)) == full_scope()


def test_every_pr_shaped_state_refresh_and_process_change_runs_no_release_lane() -> None:
    # Regression: README.md, SPRINT-REGISTRY.md, validation/process-control.yaml and .githooks/* were "unknown"
    # paths, so almost every PR broadened to all lanes and paid for the 5-minute Azure lane for nothing.
    scope = scope_for_changes(
        (
            "README.md",
            "SPRINT-REGISTRY.md",
            "ARCHITECTURE.md",
            "validation/process-control.yaml",
            ".githooks/pre-push",
            "standards/CI-VALIDATION-SPEED-POLICY.md",
            "work-contracts/WC-154-requirements.yaml",
        )
    )

    assert scope.release_lanes == ()
    assert scope.broadened is False
    assert "RELEASE_RUN_AZURE=false" in shell_output("release-qualification", scope)


def test_the_gate_catalog_still_broadens_every_lane_but_other_validation_files_do_not() -> None:
    assert scope_for_changes(("validation/engineering-validation.yaml",)) == full_scope()
    assert scope_for_changes(("validation/runner-supply.json",)) == full_scope()
    assert scope_for_changes(("validation/process-control.yaml",)).broadened is False


def test_documentation_change_skips_expensive_runtime_work() -> None:
    scope = scope_for_changes(("constitution/PROJECT_STATE.md", "work-contracts/WC-109-requirements.yaml"))

    assert scope.integration_dotnet is False
    assert scope.mutation_dotnet is False
    assert scope.mutation_python is False
    assert scope.release_lanes == ()


# WC-225 SD-27 fallback (handover 7A): the cross-professional matrix runs inside quality:scripts, proved by three conditions.
SHARED_CHANGES = {
    "professional-runtime": "src/professional-runtime/intelligence/loop.py",
    "ai-runtime": "src/ai-runtime/providers/router.py",
    "trust-layer": "src/trust-layer/provider_port.py",
    "billing-engine": "src/billing-engine/trial/service.py",
    "constitutional-engine": "src/constitutional-engine/Services/EvidenceService.cs",
    "business-platform": "src/business-platform/Controllers/AgentsController.cs",
    "agent-runtime-adapter-digital-marketing": "src/digital-marketing-agent/contracts/planner-declaration.v1.json",
    "agent-adapters": "src/agent-adapters/trading/adapter.py",
    "evaluation-scripts": "scripts/professional_evaluation/qualify.py",
    "evaluation-tests": "tests/professional_evaluation/test_qualify_matrix.py",
    "blast-radius-tests": "tests/blast_radius/test_wc225_change_classes.py",
    "evaluation-fixtures": "tests/fixtures/professional-evaluation/scenarios/beauty_artist/example.json",
    "synthetic-professional-fixtures": "tests/fixtures/professional-intelligence/professionals/tutor/manifest.json",
}


@pytest.mark.parametrize("path", sorted(SHARED_CHANGES.values()))
def test_every_shared_component_and_evaluation_path_still_selects_the_matrix_gate(path: str) -> None:
    # Condition 1: a change that would have selected professional-evaluation, or any component listing it, selects quality:scripts.
    selection = classify_paths(deepcopy(CATALOG), [path])

    assert "scripts_quality" in selection["selected_prechecks"], path
    assert CATALOG["prechecks"]["scripts_quality"]["gate"] == "quality:scripts"


def test_the_matrix_gate_runs_all_four_professionals_and_the_eight_change_classes_on_every_such_change() -> None:
    # Condition 2: no subset flag, no per-path branch; the same command runs whatever shared path changed.
    command = CATALOG["commands"]["quality-scripts"]["shell"]
    segments = [segment.strip() for segment in command.split("&&")]

    assert "pytest tests/professional_evaluation -q" in segments
    assert "pytest tests/blast_radius -q" in segments
    matrix = [s for s in segments if "professional_evaluation/qualify.py" in s]
    assert len(matrix) == 1 and "--matrix-only" in matrix[0] and "--candidate" in matrix[0]
    assert not any(" -k " in s or "--deselect" in s for s in segments if "professional_evaluation" in s or "blast_radius" in s)

    from professional_evaluation import qualify

    assert set(qualify.PROFESSIONALS) == {"dma", "trading", "tutor", "agriculture"}
    assert (ROOT / "tests/blast_radius/test_wc225_change_classes.py").is_file()


def test_the_matrix_gate_evidence_binds_to_the_exact_candidate_head() -> None:
    # Condition 3: the plan node carries the head, is invalidated by the shared paths, and qualify.py refuses any other commit.
    head = "a" * 40
    plan = build_execution_plan(
        deepcopy(CATALOG), ["quality:scripts"], mode="qualification", head_sha=head, run_id="wc225-matrix"
    )
    node = plan["nodes"][0]

    assert node["inputs"]["head_sha"] == head
    assert {"src/professional-runtime/**", "src/business-platform/**", "tests/blast_radius/**"} <= set(
        node["invalidation_rule"]["changed_paths"]
    )
    assert "head_sha" in node["invalidation_rule"]["identity_fields"]
    assert '--candidate "$(git rev-parse HEAD)"' in CATALOG["commands"]["quality-scripts"]["shell"]

    from professional_evaluation import qualify

    with pytest.raises(qualify.QualificationRefusedError):
        qualify.bind_candidate("b" * 40, ROOT, head=head)


def test_the_professional_evaluation_component_is_not_in_the_catalogue_and_the_contract_is_unchanged() -> None:
    # The preferred component is rejected by the catalogue contract, so the fallback above is the recorded choice.
    assert "professional-evaluation" not in CATALOG["components"]
    schema = json.loads((ROOT / "validation/catalog.schema.json").read_text(encoding="utf-8"))
    candidate = deepcopy(CATALOG)
    candidate["components"]["professional-evaluation"] = {
        "component_id": "professional-evaluation",
        "paths": ["scripts/professional_evaluation/**", "src/professional-runtime/intelligence/**"],
        "gates": ["test-python:professional-evaluation"],
        "reverse_dependencies": [],
    }

    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(candidate, schema)


def test_a_component_sharing_the_runtime_paths_would_force_the_full_inventory() -> None:
    candidate = deepcopy(CATALOG)
    candidate["components"]["professional-evaluation"] = {
        **candidate["components"]["professional-runtime"],
        "component_id": "professional-evaluation",
        "paths": ["scripts/professional_evaluation/**", "src/professional-runtime/intelligence/**"],
    }

    shared = "src/professional-runtime/intelligence/loop.py"
    assert classify_paths(deepcopy(CATALOG), [shared])["full"] is False
    forced = classify_paths(candidate, [shared])
    assert forced["full"] is True and any("conflicting owners" in reason for reason in forced["reasons"])


# CI/CD parity: paths that used to fall through to a full run ("unknown path" or "conflicting owners") select their own gates, and nothing here weakens the
# full run for a path that can change pipeline behaviour.
@pytest.mark.parametrize(
    "path",
    [
        ".gitleaksignore",
        "scripts/professional_evaluation/prompt_level.py",
        "tests/professional_evaluation/test_x.py",
        "tests/professional-runtime/test_x.py",
        "src/safe-fetch-worker/fetch_app.py",
        "validation/evidence/wave1/wc228-closure-status.md",
        "architecture/reference/engineering-map/index.json",
        "ROADMAP.md",
        "SPRINT-REGISTRY.md",
        "infrastructure/postgres/prepared/99zzzzzzzz-x.sql",
    ],
)
def test_evidence_generated_state_and_evaluation_paths_no_longer_force_a_full_run(path: str) -> None:
    selection = classify_paths(CATALOG, [path])

    assert selection["full"] is False, selection["reasons"]
    assert len(selection["selected_gates"]) < 43


@pytest.mark.parametrize(
    "path",
    [
        "validation/engineering-validation.yaml",
        "validation/process-control.yaml",
        "validation/authoritative-gate-baseline.yaml",
        "validation/runner-supply.json",
        ".github/workflows/ci.yaml",
        "scripts/prepare_pr_body.py",
        "pyproject.toml",
        "docker-compose.yml",
    ],
)
def test_a_path_that_changes_the_pipeline_itself_still_forces_the_full_run(path: str) -> None:
    assert classify_paths(CATALOG, [path])["full"] is True


def test_every_tracked_validation_file_is_either_a_trigger_or_recorded_evidence() -> None:
    present = sorted(
        str(path.relative_to(ROOT))
        for path in (ROOT / "validation").rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    )
    stray = [
        path
        for path in present
        if not path.startswith(("validation/evidence/", "validation/acceptance/"))
        and classify_paths(CATALOG, [path])["full"] is False
    ]

    assert present and stray == [], f"a pipeline file under validation/ no longer forces the full run: {stray}"
