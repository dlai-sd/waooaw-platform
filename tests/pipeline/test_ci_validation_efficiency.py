import re
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
CI_PATH = ROOT / ".github/workflows/ci.yaml"
CODE_QUALITY_PATH = ROOT / ".github/workflows/code-quality.yaml"
INTEGRATION_PATH = ROOT / ".github/workflows/integration-tests.yaml"
E2E_PATH = ROOT / ".github/workflows/e2e-acceptance-tests.yaml"
VALIDATION_PLAN_PATH = ROOT / ".github/workflows/validation-plan.yaml"
RUNNER_SUPPLY_PATH = ROOT / ".github/workflows/validation-runner-supply.yaml"
VALIDATION_PLAN_REQUIREMENTS_PATH = ROOT / "requirements-validation-plan.txt"
RELEASE_QUALIFICATION_PATH = ROOT / "scripts/run_release_qualification.sh"
TEST_RUNNER_PATH = ROOT / "architecture/reference/dockerfiles/Dockerfile.test-runner"
CATALOG_PATH = ROOT / "validation/engineering-validation.yaml"
CATALOG_ACTION_PATH = ROOT / ".github/actions/run-validation-gate/action.yml"
RUNNER_ACTION_PATH = ROOT / ".github/actions/use-validation-runner/action.yml"
CATALOG_EXECUTION_PATH = ROOT / "scripts/validation_control/catalog_execution.py"
DOTNET_GATE_PATH = ROOT / "scripts/validation_control/run_dotnet_test_gate.sh"
DOTNET_QUALITY_GATE_PATH = ROOT / "scripts/validation_control/run_dotnet_quality_gate.sh"
PYTHON_GATE_PATH = ROOT / "scripts/validation_control/run_python_test_gate.sh"
PYTHON_QUALITY_GATE_PATH = ROOT / "scripts/validation_control/run_python_quality_gate.sh"
DEPENDENCY_GATE_PATH = ROOT / "scripts/validation_control/run_dependency_scan_gate.sh"
DOTNET_RUNNER_PATH = ROOT / "architecture/reference/dockerfiles/Dockerfile.test-runner-dotnet"
STATIC_PREFLIGHT_PATH = ROOT / "scripts/run_static_validation_preflight.sh"
AZURE_RUNNER_PATH = ROOT / "architecture/reference/dockerfiles/Dockerfile.test-runner-azure"
AZURE_VERIFICATION_PATH = ROOT / "scripts/run_goal006_local_azure_verification.sh"
IDENTITY_TEST_PATH = ROOT / "tests/business-platform.Tests/Identity"
WC115_GENERATOR_PATH = ROOT / "scripts/generate_wc115_clients.sh"
AIR_PROPOSAL_OPERATION_PATH = (
    ROOT
    / "src/professional-runtime/clients/generated/employment_ai_runtime"
    / "employment_air_client/models/proposal_operation.py"
)
WC115_CSHARP_CLIENT_ROOTS = (
    ROOT / "src/business-platform/Clients/Generated/EmploymentWbe/src/Waooaw.Generated.WbeEmployment",
    ROOT / ("src/business-platform/Clients/Generated/EmploymentDomainAdapter/src/Waooaw.Generated.DomainEmployment"),
)


def load_ci() -> dict[str, object]:
    return yaml.safe_load(CI_PATH.read_text(encoding="utf-8"))


def test_high_volume_identity_postgres_tests_reuse_servers_with_isolated_databases() -> None:
    fixture = (IDENTITY_TEST_PATH / "IdentityPostgresServerFixture.cs").read_text(encoding="utf-8")
    test_files = [
        IDENTITY_TEST_PATH / "CustomerWorkspaceProvisioningPostgresTests.cs",
        IDENTITY_TEST_PATH / "CustomerIdentityJourneyHttpPostgresTests.cs",
    ]

    assert "CREATE DATABASE" in fixture
    assert "DROP DATABASE" in fixture and "WITH (FORCE)" in fixture
    for path in test_files:
        source = path.read_text(encoding="utf-8")
        assert "IClassFixture<IdentityPostgresServerFixture>" in source
        assert "new PostgreSqlBuilder" not in source


def test_dotnet_vulnerability_audit_has_one_owning_gate() -> None:
    quality_gate = DOTNET_QUALITY_GATE_PATH.read_text(encoding="utf-8")
    dependency_gate = DEPENDENCY_GATE_PATH.read_text(encoding="utf-8")

    assert "package --vulnerable --include-transitive" not in quality_gate
    assert 'dotnet list "$1" package --vulnerable --include-transitive' in dependency_gate


def test_python_strict_quality_defers_generated_clients_to_contract_gates() -> None:
    quality_gate = PYTHON_QUALITY_GATE_PATH.read_text(encoding="utf-8")

    assert '-path "*/clients/generated/*" -prune' in quality_gate
    assert "--strict --explicit-package-bases" in quality_gate


def test_wc115_generator_rewrites_air_path_validation_without_codeql_invalid_regex() -> None:
    generator = WC115_GENERATOR_PATH.read_text(encoding="utf-8")
    generated_model = AIR_PROPOSAL_OPERATION_PATH.read_text(encoding="utf-8")
    replacement = (
        'value.split("/", 2)[1] in {"readiness", "billing", "authority", '
        '"evidence", "tenant", "relationship"} or not re.fullmatch'
    )

    assert replacement in generator
    assert replacement in generated_model
    assert 'if not re.match(r"^\\/(?!readiness' not in generated_model


def test_wc115_generator_removes_generated_csharp_codeql_findings() -> None:
    generator = WC115_GENERATOR_PATH.read_text(encoding="utf-8")

    assert "contentList = new List<Tuple<HttpContent" in generator
    assert "lock (GlobalConfigSync)" in generator
    for client_root in WC115_CSHARP_CLIENT_ROOTS:
        api_client = (client_root / "Client/ApiClient.cs").read_text(encoding="utf-8")
        global_configuration = (client_root / "Client/GlobalConfiguration.cs").read_text(encoding="utf-8")
        assert "contentList = new List<Tuple<HttpContent" not in api_client
        assert "get { return _globalConfiguration; }" not in global_configuration
        assert global_configuration.count("lock (GlobalConfigSync)") == 2


def test_dotnet_runner_installs_only_required_python_bootstrap_dependencies() -> None:
    dockerfile = DOTNET_RUNNER_PATH.read_text(encoding="utf-8")

    assert "python3" in dockerfile
    for dependency in (
        "aiosqlite>=0.20",
        "asyncpg==0.30.0",
        "cryptography==50.0.0",
        "fastapi==0.135.1",
        "httpx==0.27.2",
        "pyyaml>=6.0",
        "redis==5.2.0",
        "sqlalchemy[asyncio]==2.0.36",
        "uvicorn==0.30.6",
    ):
        assert dependency in dockerfile
    assert "requirements-test.txt" not in dockerfile


def test_release_qualification_reports_each_parallel_lane_duration() -> None:
    release_runner = RELEASE_QUALIFICATION_PATH.read_text(encoding="utf-8")

    assert "run_release_lane()" in release_runner
    for lane in ("tests", "postgres", "demo-data", "simulator", "azure"):
        assert f"run_release_lane {lane}" in release_runner
    assert "event=STARTED" in release_runner
    assert "event=COMPLETED" in release_runner
    assert "duration_seconds=" in release_runner


def test_static_preflight_blocks_runner_supply_and_compiles_docker_graphs() -> None:
    ci = load_ci()
    source = STATIC_PREFLIGHT_PATH.read_text(encoding="utf-8")

    assert ci["jobs"]["validation-plan"]["needs"] == "static-preflight"
    assert ci["jobs"]["runner-supply"]["needs"] == "validation-plan"
    assert "static-preflight" in ci["jobs"]["qa-campaign"]["needs"]
    checkout = ci["jobs"]["static-preflight"]["steps"][0]
    assert checkout["with"]["fetch-depth"] == 0
    preflight = ci["jobs"]["static-preflight"]["steps"][-1]
    assert "github.event.pull_request.base.sha" in preflight["env"]["BASE_SHA"]
    assert "github.event.pull_request.head.sha" in preflight["env"]["HEAD_SHA"]
    assert "rhysd/actionlint:1.7.7" in source
    assert "mapfile -t changed_files" in source
    assert 'changed_lookup["$path"]=1' in source
    assert "docker compose config --quiet" in source
    assert source.count("docker buildx build --check") == 1
    assert "no Compose graph inputs changed" in source
    assert "no Dockerfile graph inputs changed" in source
    assert 'changed_lookup["$dockerfile"]' in source
    assert "src/constitutional-engine/Dockerfile" in source
    assert "src/digital-marketing-agent/Dockerfile" in source
    assert "--push" not in source


def test_terraform_is_compiled_linted_and_unit_tested_before_any_other_gate_runs() -> None:
    # A syntax error in a .tf file once reached a Demo deployment because nothing on the pull request compiled Terraform (WC-220 follow-up).
    source = STATIC_PREFLIGHT_PATH.read_text(encoding="utf-8")
    runner = (ROOT / "scripts/run_terraform_gates.sh").read_text(encoding="utf-8")
    inner = (ROOT / "scripts/terraform_gates.sh").read_text(encoding="utf-8")
    phase2 = ROOT / "infrastructure/terraform/phase2"

    # It runs inside the preflight, which the plan, the runner supply and the QA campaign all wait for.
    assert "infrastructure/terraform/*" in source and "scripts/run_terraform_gates.sh" in source
    assert "no Terraform inputs changed" in source
    # Both tools run in images pinned by digest, as the repository's own non-root, read-only mount.
    for image in ("TERRAFORM_IMAGE", "TFLINT_IMAGE"):
        assert re.search(rf'{image}="[^"]+@sha256:[0-9a-f]{{64}}"', runner), image
    assert '-v "$PWD":/repo:ro' in runner and '--user "$(id -u):$(id -g)"' in runner
    # Format, all six deployment roots, and the native tests each run, and every one is reported even if an earlier one failed.
    assert "fmt -check -recursive" in inner and "init -backend=false" in inner and "validate -no-color" in inner
    assert "for environment in demo uat prod" in inner and "for root in foundation workload" in inner
    assert 'find "$phase2/modules" -type d -name tests' in inner
    # The native tests and the lint configuration exist, and the tests cover the rules that production relies on.
    tests = (phase2 / "modules/workload/tests/feature_settings.tftest.hcl").read_text(encoding="utf-8")
    assert 'mock_provider "azurerm"' in tests and "expect_failures = [var.feature_settings]" in tests
    assert "production_refuses_simulated_payments" in tests and "every_trial_switch_is_off" in tests
    assert 'preset  = "recommended"' in (phase2 / ".tflint.hcl").read_text(encoding="utf-8")


def test_validation_plan_selects_runners_before_supply() -> None:
    workflows = [
        load_ci(),
        yaml.safe_load(CODE_QUALITY_PATH.read_text(encoding="utf-8")),
        yaml.safe_load(INTEGRATION_PATH.read_text(encoding="utf-8")),
        yaml.safe_load(E2E_PATH.read_text(encoding="utf-8")),
    ]
    supply = yaml.safe_load(RUNNER_SUPPLY_PATH.read_text(encoding="utf-8"))

    for workflow in workflows:
        assert workflow["jobs"]["runner-supply"]["needs"] == "validation-plan"
        assert workflow["jobs"]["runner-supply"]["with"]["runners"] == ("${{ needs.validation-plan.outputs.required_runners }}")

    supply_source = RUNNER_SUPPLY_PATH.read_text(encoding="utf-8")
    assert "runners:" in supply_source
    assert "type: string" in supply_source
    assert supply["jobs"]["supply"]["strategy"]["matrix"]["runner"] == "${{ fromJSON(inputs.runners) }}"


def test_validation_plan_uses_lightweight_hash_pinned_control_plane() -> None:
    workflow = VALIDATION_PLAN_PATH.read_text(encoding="utf-8")
    requirements = VALIDATION_PLAN_REQUIREMENTS_PATH.read_text(encoding="utf-8")

    assert "actions/setup-python@v5" in workflow
    assert 'python-version: "3.12"' in workflow
    assert "pip install --require-hashes --no-deps -r requirements-validation-plan.txt" in workflow
    assert workflow.count("> /dev/null") >= 5
    assert "Resolve immutable validation runner" not in workflow
    assert "./.github/actions/use-validation-runner" not in workflow
    assert "waooaw.validation-control-plane/v1" in workflow
    assert "PyYAML==6.0.3" in requirements
    assert "--hash=sha256:" in requirements


def test_candidate_image_is_built_once_and_consumed_by_image_id() -> None:
    source = CI_PATH.read_text(encoding="utf-8")
    ci = load_ci()

    assert "id: candidate-build" in source
    assert "steps.candidate-build.outputs.imageid" in source
    assert "smoke_business_platform_image.sh '${{ steps.candidate-build.outputs.imageid }}'" in source
    assert "image-ref: ${{ steps.candidate-build.outputs.imageid }}" in source
    assert "scripts/record_build_evidence.sh" in source
    assert "actions/upload-artifact@v4" in source
    assert ci["jobs"]["build"]["needs"] == "validation-plan"
    assert ci["jobs"]["build"]["strategy"]["matrix"]["service"] == (
        "${{ fromJSON(needs.validation-plan.outputs.service_build_matrix) }}"
    )
    assert "has_service_builds == 'true'" in ci["jobs"]["build"]["if"]


def test_runner_images_are_verified_before_consumption() -> None:
    ci = CI_PATH.read_text(encoding="utf-8")
    catalog_action = CATALOG_ACTION_PATH.read_text(encoding="utf-8")
    runner_action = RUNNER_ACTION_PATH.read_text(encoding="utf-8")
    executor = CATALOG_EXECUTION_PATH.read_text(encoding="utf-8")

    assert ci.count("./.github/actions/run-validation-gate") >= 3
    assert "./.github/actions/use-validation-runner" in catalog_action
    assert 'gh attestation verify "oci://$image"' in runner_action
    assert 'docker pull "$image"' in runner_action
    assert "scripts/verify_runner_image.sh" in executor
    assert "WAOOAW_TEST_RUNNER_IMAGE_ID" in executor


def test_runner_image_pull_retries_transient_registry_failures_but_stays_digest_pinned() -> None:
    # Run 45122486536: one "connection reset by peer" failed the web gate before any test started.
    runner_action = RUNNER_ACTION_PATH.read_text(encoding="utf-8")
    pull_block = runner_action.split("for attempt in 1 2 3; do", 1)[1].split("done", 1)[0]

    assert 'docker pull "$image"' in pull_block
    assert 'if [ "$attempt" = 3 ]; then' in pull_block
    assert "exit 1" in pull_block
    assert runner_action.index('gh attestation verify "oci://$image"') < runner_action.index("for attempt in 1 2 3; do")


def test_test_runner_contains_wc100_nested_docker_tools() -> None:
    source = TEST_RUNNER_PATH.read_text(encoding="utf-8")

    assert "    docker.io \\\n" in source
    assert "    docker-compose-v2 \\\n" in source
    assert "    jq \\\n" in source


def test_full_runner_avoids_post_copy_metadata_mutation() -> None:
    source = TEST_RUNNER_PATH.read_text(encoding="utf-8")

    assert "COPY --chown=waooaw:waooaw web/package.json web/pnpm-lock.yaml /opt/waooaw-web/" in source
    assert "COPY --chown=waooaw:waooaw . /workspace/" not in source
    assert "RUN chmod +x scripts/*.sh" not in source


def test_release_qualification_accepts_exact_runner_without_hidden_rebuild() -> None:
    source = RELEASE_QUALIFICATION_PATH.read_text(encoding="utf-8")

    assert 'if [ -n "${WAOOAW_RUNNER_FULL_IMAGE:-}" ]; then' in source
    assert 'docker image inspect "$WAOOAW_RUNNER_FULL_IMAGE"' in source
    assert 'scripts/verify_runner_image.sh test test-runner "$WAOOAW_TEST_RUNNER_IMAGE_ID"' in source


def test_release_qualification_scopes_and_parallelizes_independent_lanes() -> None:
    source = RELEASE_QUALIFICATION_PATH.read_text(encoding="utf-8")

    assert "qualification_change_scope.py" in source
    assert "WAOOAW_HOST_CHANGED_FILES_FILE" in source
    assert source.index("qualification_change_scope.py") < source.index("run_docker_build.sh")
    assert '|| test "$RELEASE_RUN_AZURE" = true' in source
    for lane in ("TESTS", "POSTGRES", "DEMO_DATA", "SIMULATOR", "AZURE"):
        assert f'RELEASE_RUN_{lane}" = true' in source
    assert source.index("run_release_lane preflight") < source.index("run_release_lane tests")
    assert source.index("run_release_lane preflight") < source.index("run_release_lane azure")
    for test_file in (
        "test_goal006_live_inventory.py",
        "test_goal006_terraform_foundations.py",
        "test_verify_web_provider_start.py",
    ):
        assert source.count(test_file) == 1
    assert source.count("_pid=$!") == 7
    assert source.index("azure_pid=$!") < source.index('for lane_pid in "$tests_pid"')


def test_coverage_thresholds_are_unchanged() -> None:
    dotnet_gate = DOTNET_GATE_PATH.read_text(encoding="utf-8")
    python_gate = PYTHON_GATE_PATH.read_text(encoding="utf-8")
    web_gate = (ROOT / "scripts/validation_control/run_web_test_gate.sh").read_text(encoding="utf-8")

    assert "lines >= 0.90 && branches >= 0.80" in dotnet_gate
    assert "lines >= 90 and branches >= 80" in python_gate
    assert '"lines":90,"branches":80,"functions":90,"statements":90' in web_gate


def test_required_gate_aggregation_is_preserved() -> None:
    ci = load_ci()
    needs = ci["jobs"]["qa-campaign"]["needs"]

    for gate in (
        "build",
        "secrets",
        "test-dotnet",
        "test-python",
        "test-web",
        "spec-lint",
        "sast",
        "dep-scan",
        "constitutional-commit-gate",
        "author-review-gate",
    ):
        assert gate in needs


def test_costly_ci_jobs_are_guarded_by_the_validation_plan() -> None:
    ci = load_ci()

    assert ci["jobs"]["test-dotnet"]["if"] == (
        "(needs.reuse-evidence.outputs.dotnet_test_matrix || needs.validation-plan.outputs.dotnet_test_matrix) != '[]'"
    )
    assert ci["jobs"]["test-python"]["if"] == (
        "(needs.reuse-evidence.outputs.python_test_matrix || needs.validation-plan.outputs.python_test_matrix) != '[]'"
    )
    for job_id in ("test-web", "spec-lint", "sast", "dep-scan", "license-check"):
        condition = ci["jobs"][job_id].get("if", "")
        assert "needs.validation-plan.outputs.execution_gates" in condition, job_id
        assert "validation-plan" in (
            [ci["jobs"][job_id]["needs"]] if isinstance(ci["jobs"][job_id]["needs"], str) else ci["jobs"][job_id]["needs"]
        ), job_id
    assert "needs.validation-plan.outputs.release_required == 'true'" in ci["jobs"]["release-qualification"]["if"]
    assert "needs.validation-plan.outputs.release_lanes != '[]'" in ci["jobs"]["release-qualification"]["if"]
    assert "needs.qualification-control.outputs.enabled == 'true'" in ci["jobs"]["release-qualification"]["if"]
    assert set(ci["jobs"]["release-qualification"]["needs"]) == {
        "runner-supply",
        "validation-plan",
        "qualification-control",
    }


def test_csharp_codeql_is_buildless_without_reducing_query_coverage() -> None:
    sast = load_ci()["jobs"]["sast"]
    rendered = yaml.safe_dump(sast)

    assert sast["strategy"]["matrix"]["language"] == ["csharp", "python", "javascript"]
    init = next(step for step in sast["steps"] if step.get("uses") == "github/codeql-action/init@v4")
    assert init["with"]["build-mode"] == "none"
    assert init["with"]["config-file"] == "./.github/codeql/codeql-config.yml"
    assert "queries" not in init["with"], "the query suite lives in the one version-controlled configuration"
    config = yaml.safe_load((ROOT / ".github/codeql/codeql-config.yml").read_text(encoding="utf-8"))
    assert config["queries"] == [{"uses": "security-and-quality"}]
    assert not {"paths-ignore", "paths", "query-filters"} & set(config), "D5: no security exclusions are authorised"
    assert "github/codeql-action/autobuild" not in rendered


def test_release_plan_supplies_only_lane_specific_auxiliary_runners() -> None:
    workflow = VALIDATION_PLAN_PATH.read_text(encoding="utf-8")
    release_job = load_ci()["jobs"]["release-qualification"]

    assert 'required_runners=$(jq -c \'. + ["full"] | unique\'' in workflow
    assert 'required_runners=$(jq -c \'. + ["azure"] | unique\'' in workflow
    assert "release_full_runner_required == 'true'" in yaml.safe_dump(release_job)
    assert "release_azure_runner_required == 'true'" in yaml.safe_dump(release_job)


def test_azure_verification_uses_prebuilt_extension_and_records_phase_timings() -> None:
    dockerfile = AZURE_RUNNER_PATH.read_text(encoding="utf-8")
    verification = AZURE_VERIFICATION_PATH.read_text(encoding="utf-8")

    assert "CONTAINERAPP_EXTENSION_VERSION=1.3.0b4" in dockerfile
    assert "AZURE_EXTENSION_DIR=/opt/az-extensions" in dockerfile
    assert "WAOOAW_RUNNER_AZURE_IMAGE" in verification
    assert 'if [ -z "${WAOOAW_RUNNER_AZURE_IMAGE:-}" ]; then' in verification
    assert "extension show --name containerapp --query version" in verification
    for phase in (
        "image-and-emulator",
        "extension-readiness",
        "positive-deployment",
        "negative-deployment",
        "cleanup-broker",
    ):
        assert phase in verification
    assert "phase_timings_seconds" in verification


def test_release_qualification_control_is_founder_bound_and_push_fail_closed() -> None:
    control = load_ci()["jobs"]["qualification-control"]
    source = control["steps"][0]["run"]

    assert control["outputs"]["enabled"] == "${{ steps.control.outputs.enabled }}"
    assert 'authority="push-to-main"' in source
    assert 'if [[ "$EVENT_NAME" == "pull_request" ]]' in source
    assert "Release Qualification:" in source
    assert "(ON|OFF)" in source
    assert "OFF requires one non-placeholder Founder authority record" in source


def test_main_release_manifest_fails_when_a_prerequisite_is_not_successful() -> None:
    release_manifest = load_ci()["jobs"]["release-manifest"]

    assert release_manifest["if"] == ("always() && github.event_name == 'push' && github.ref == 'refs/heads/main'")
    prerequisite = release_manifest["steps"][0]
    assert prerequisite["name"] == "Require successful exact-seven validation prerequisites"
    assert set(prerequisite["env"]) == {
        "PUBLISH_RESULT",
        "RUNNER_IMAGES_RESULT",
        "SECRETS_RESULT",
        "DOTNET_RESULT",
        "PYTHON_RESULT",
        "WEB_RESULT",
        "SPEC_LINT_RESULT",
        "SAST_RESULT",
        "TRIVY_RESULT",
        "DEPENDENCY_SCAN_RESULT",
        "LICENSE_RESULT",
        "DOTNET_PLANNED",
        "DOTNET_REMAINING",
        "PYTHON_PLANNED",
        "PYTHON_REMAINING",
        "WEB_REUSED",
    }
    assert 'test "$result" = success' in prerequisite["run"]


def test_shadow_mode_keeps_full_main_publication_authoritative() -> None:
    ci = load_ci()
    plan_workflow = (CI_PATH.parent / "validation-plan.yaml").read_text(encoding="utf-8")

    assert "validation/engineering-validation.yaml" in plan_workflow
    assert "WC-102 validation plan" in plan_workflow
    assert "python scripts/validation_policy.py" in plan_workflow
    assert ci["jobs"]["validation-plan"]["uses"] == "./.github/workflows/validation-plan.yaml"
    assert "needs.validation-plan.outputs.has_service_builds == 'true'" in ci["jobs"]["build"]["if"]
    assert ci["jobs"]["publish"]["if"] == "github.event_name == 'push' && github.ref == 'refs/heads/main'"
    assert len(ci["jobs"]["publish"]["strategy"]["matrix"]["service"]) == 7
    assert "validation-plan" in ci["jobs"]["qa-campaign"]["needs"]
    assert "build" in ci["jobs"]["qa-campaign"]["needs"]


def test_language_tests_use_docker_runners() -> None:
    catalog = CATALOG_PATH.read_text(encoding="utf-8")
    executor = CATALOG_EXECUTION_PATH.read_text(encoding="utf-8")
    python_gate = PYTHON_GATE_PATH.read_text(encoding="utf-8")
    dependency_gate = DEPENDENCY_GATE_PATH.read_text(encoding="utf-8")

    assert "profile: test-python" in catalog
    assert "profile: test-dotnet" in catalog
    assert "profile: test-ts" in catalog
    assert '"compose"' in executor
    assert '"--pull"' in executor and '"never"' in executor
    assert "export COVERAGE_FILE=/tmp/.coverage" in python_gate
    assert 'export ArtifactsPath="/tmp/dependency-audit/$project_name"' in dependency_gate
