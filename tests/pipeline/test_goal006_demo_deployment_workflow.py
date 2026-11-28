"""Contracts for private GOAL-006 Demo deployment execution."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = (ROOT / ".github/workflows/environment-deployment.yaml").read_text(encoding="utf-8")
DISPATCH_WORKFLOW = (ROOT / ".github/workflows/deploy.yaml").read_text(encoding="utf-8")
FOUNDATION_MODULE = (ROOT / "infrastructure/terraform/phase2/modules/foundation/main.tf").read_text(encoding="utf-8")
WORKLOAD_MODULE = (ROOT / "infrastructure/terraform/phase2/modules/workload/main.tf").read_text(encoding="utf-8")
WORKLOAD_VARIABLES = (ROOT / "infrastructure/terraform/phase2/modules/workload/variables.tf").read_text(encoding="utf-8")


def test_environment_deployment_uses_qualified_private_runner_lifecycle() -> None:
    assert "  resolve-environment:" in WORKFLOW
    assert "  start-broker:" in WORKFLOW
    assert "needs: resolve-environment" in WORKFLOW
    assert "needs: [resolve-environment, start-broker]" in WORKFLOW
    assert "${{ needs.resolve-environment.outputs.runner_label }}" in WORKFLOW
    assert "goal006-demo-private" not in WORKFLOW
    assert "  cleanup-private:" in WORKFLOW
    assert "needs: [resolve-environment, start-broker, terraform, provider-operation, whatsapp-activation]" in WORKFLOW
    assert "if: always()" in WORKFLOW
    assert WORKFLOW.count("goal006_runner_execution.py broker") == 1
    assert WORKFLOW.count("goal006_runner_execution.py cleanup") == 1
    assert WORKFLOW.count("goal006_runner_execution.py pointer") == 1
    # Deployments never build images: the dispatcher carries no image overrides and the
    # engine runs every execution on the blueprint-pinned runner image.
    for forbidden in (
        "break_fix",
        "break-fix",
        "runner_image:",
        "control_image:",
        "billing_image:",
        "docker buildx build",
        "docker/setup-buildx-action",
        "packages: write",
    ):
        assert forbidden not in DISPATCH_WORKFLOW, forbidden
    for forbidden in ("break_fix", "break-fix", "BREAK_FIX", "runner_image:", "control_image:", "billing_image:"):
        assert forbidden not in WORKFLOW, forbidden
    assert "    needs: authorize\n" in DISPATCH_WORKFLOW
    assert WORKFLOW.count('execution_runner_image="$blueprint_runner_image"') == 2
    assert WORKFLOW.count('execution_control_image="$blueprint_runner_image"') == 2
    assert WORKFLOW.count('--execution-image "$execution_runner_image"') == 2
    assert WORKFLOW.count('--control-image "$execution_control_image"') == 2
    assert WORKFLOW.count('--expected-image "$blueprint_runner_image"') == 2


def test_october_defect_patterns_remain_prevented_or_captured() -> None:
    # D1: expected migration jobs must exist under their exact deployed names.
    assert (
        'az containerapp job show \\\n              --resource-group "$RESOURCE_GROUP" \\\n              --name "$job_name"'
        in WORKFLOW
    )
    assert 'job_name="job-${TARGET_ENVIRONMENT}-${component}-migration"' in WORKFLOW
    # D2: realm secrets are rendered and unresolved placeholders fail closed.
    assert "replace_secret DEMO_FOUNDER_PASSWORD" in WORKLOAD_MODULE
    assert "Keycloak realm contains unresolved secret placeholders" in WORKLOAD_MODULE
    # D3-D4: completed transitions still canonicalize URLs and propagate immutable versions.
    assert "--refresh-existing-urls" in WORKFLOW
    assert 'pgbouncer_host="ca-${TARGET_ENVIRONMENT}-pgbouncer"' in WORKFLOW
    assert "missing database secret version for " in WORKFLOW
    # D5: reconciliation has exact, temporary, data-plane-proven authority.
    assert "Grant bounded WC-124 reconciliation authority" in WORKFLOW
    assert "vault_authorization_attempts" in (ROOT / "scripts/wc124_db_provisioner.py").read_text(encoding="utf-8")
    # D6: migration failures retain execution and container-log evidence.
    assert "capture_vendor_migration_evidence()" in WORKFLOW
    assert "capture_billing_evidence()" in WORKFLOW
    # D7-D8: cache paths still produce plans bound to exact release/run/state provenance.
    assert "if: inputs.apply || steps.foundation-cache.outputs.cache_hit != 'true'" in WORKFLOW
    assert "--release-run-id" in WORKFLOW
    assert "foundation-plan-provenance.json" in WORKFLOW
    # D9-D10: identity operations and transition/rerun states fail closed.
    assert "await_vault_authorization" in (ROOT / "scripts/wc124_db_provisioner.py").read_text(encoding="utf-8")
    assert "RECOVERY_HOLD" in WORKFLOW
    # D11-D12: effective secret versions and private ACA DNS/TCP are activation prerequisites.
    assert "select(.keyVaultUrl != null)" in WORKFLOW
    assert "Preflight PgBouncer from private ACA environment" in WORKFLOW
    assert "accepted-for-activation" in WORKFLOW
    # D13: deterministic ownership recovery rejects unknown assignments and verifies absence.
    assert "without positively established lifecycle ownership" in WORKFLOW
    assert "deterministic-recovery" in WORKFLOW
    assert 'exit "$cleanup_failed"' in WORKFLOW


def test_demo_deployment_never_opens_public_storage_access() -> None:
    assert "Open temporary state firewall rule" not in WORKFLOW
    assert "Close state firewall rule" not in WORKFLOW
    assert "network-rule add" not in WORKFLOW
    assert "network-rule remove" not in WORKFLOW
    assert "RUNNER_IP" not in WORKFLOW
    assert "api.ipify.org" not in WORKFLOW


def test_private_runner_steps_do_not_require_a_docker_daemon() -> None:
    assert "docker/setup-buildx-action" not in WORKFLOW
    assert "docker buildx" not in WORKFLOW
    # The third use resolves the runner digest for the WC-127 ACR mirror on the GitHub-hosted start-broker job.
    assert WORKFLOW.count("scripts/goal006_ghcr_digest.py") == 3
    assert '--expected-digest "$expected_digest"' in WORKFLOW
    assert "https://mcr.microsoft.com/v2/$repository/manifests/$expected_digest" in WORKFLOW
    assert WORKFLOW.count('test "$actual_digest" = "$expected_digest"') == 2


def test_wc124_live_cli_contracts_match_the_pinned_runner() -> None:
    provisioner = WORKFLOW.split("      - name: Create WC-124 database provisioner", 1)[1].split(
        "      - name: Run WC-124 database provisioner", 1
    )[0]
    handoff = WORKFLOW.split("      - name: Verify WC-124 database credential handoff", 1)[1].split(
        "      - name: Build workload inputs", 1
    )[0]
    authority_handoff = WORKFLOW.split("      - name: Finalize WC-124 PostgreSQL authority handoff", 1)[1].split(
        "      - name: Remove WC-124 Entra bootstrap authority", 1
    )[0]
    bootstrap_removal = WORKFLOW.split("      - name: Remove WC-124 Entra bootstrap authority", 1)[1].split(
        "      - name: Verify WC-124 database credential handoff", 1
    )[0]

    assert '--reference "$release_tag"' in provisioner
    assert "replicaRetryLimit: 1" in provisioner
    assert "az resource wait" in provisioner
    assert "--deleted" in provisioner
    assert "keys(identity.userAssignedIdentities)" in provisioner
    assert 'test "$actual_identities" = "$expected_identities"' in provisioner
    assert "--tail 300" in WORKFLOW
    assert "--tail 500" not in WORKFLOW
    assert "postgres flexible-server microsoft-entra-admin list" in handoff
    assert "postgres flexible-server ad-admin" not in WORKFLOW
    assert 'if [ "$secret_id" = "db-pgbouncer-auth" ]' in handoff
    assert 'expected_role="pgbouncer_auth"' in handoff
    assert '.tags["wc124-role"] // ""' in handoff
    assert "/opt/waooaw/wc124_db_handoff.py" in authority_handoff
    assert "steps.foundation.outcome == 'success' &&" in authority_handoff
    assert "steps.database-transition.outputs.handoff_required == 'true'" in authority_handoff
    assert 'test "$actual_identities" = "$expected_identities"' in authority_handoff
    assert '"remaining_bootstrap_dependencies": 0' in authority_handoff
    assert '-var="database_bootstrap_admin_enabled=false"' in bootstrap_removal
    assert '-var="database_provisioner_vault_access_enabled=false"' in bootstrap_removal
    assert "microsoft-entra-admin list" in bootstrap_removal


@pytest.mark.parametrize("creation", ["success", "failure", "skipped", ""])
@pytest.mark.parametrize("handoff_required", ["true", "false"])
def test_wc124_handoff_requires_verified_job_creation_without_disabling_terminal_cleanup(
    creation: str, handoff_required: str
) -> None:
    steps = yaml.safe_load(WORKFLOW)["jobs"]["terraform"]["steps"]
    create = next(step for step in steps if step.get("name") == "Create WC-124 database provisioner")
    assert create["id"] == "database-provisioner"
    handoff = next(step for step in steps if step.get("id") == "database-handoff")
    condition = " ".join(handoff["if"].split())
    facts = {
        "always()": True,
        "inputs.apply": True,
        "steps.foundation.outcome == 'success'": True,
        "steps.database-provisioner.outcome == 'success'": creation == "success",
        "steps.database-transition.outputs.handoff_required == 'true'": handoff_required == "true",
    }
    assert all(term in facts for term in condition.split(" && "))
    assert "steps.database-provisioner.outcome == 'success'" in condition
    assert all(facts[term] for term in condition.split(" && ")) == (creation == "success" and handoff_required == "true")
    terminal = next(step for step in steps if step.get("name") == "Ensure zero WC-124 database authority on terminal path")
    assert terminal["if"] == "always() && inputs.apply && steps.database-transition.outputs.revocation_required == 'true'"
    assert "database-provisioner.outcome" not in terminal["if"]


@pytest.mark.parametrize("environment", ["demo", "uat"])
@pytest.mark.parametrize("failure", ["", "update", "dependencies"])
def test_wc124_handoff_executes_structured_job_update(tmp_path: Path, environment: str, failure: str) -> None:
    step = next(
        step
        for step in yaml.safe_load(WORKFLOW)["jobs"]["terraform"]["steps"]
        if step.get("name") == "Finalize WC-124 PostgreSQL authority handoff"
    )
    bootstrap_id = "/identities/bootstrap"
    provisioner_id = "/identities/provisioner"
    definition = {
        "name": f"job-{environment}-wc124-db-provisioner",
        "location": "centralindia",
        "identity": {"userAssignedIdentities": {bootstrap_id: {}, provisioner_id: {}}},
        "properties": {
            "configuration": {"triggerType": "Manual", "replicaTimeout": 1800},
            "template": {
                "containers": [
                    {
                        "name": f"job-{environment}-wc124-db-provisioner",
                        "image": "example.invalid/runner@sha256:" + "a" * 64,
                        "command": ["/usr/bin/python3"],
                        "args": ["/opt/waooaw/wc124_db_provisioner.py", "--reset-demo-databases"],
                        "resources": {"cpu": 0.5, "memory": "1Gi"},
                    }
                ]
            },
        },
    }
    (tmp_path / "original.json").write_text(json.dumps(definition), encoding="utf-8")
    az = tmp_path / "az"
    az.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "from pathlib import Path\n"
        "args = sys.argv[1:]\n"
        "operation = args[2]\n"
        "if operation == 'update':\n"
        "    if '--args' in args or os.environ['FAILURE'] == 'update':\n"
        "        sys.exit('job update failed')\n"
        "    payload = Path(args[args.index('--yaml') + 1]).read_text()\n"
        "    Path('updated.json').write_text(payload)\n"
        "elif operation == 'show':\n"
        "    if '--query' in args:\n"
        "        print(json.dumps(['/identities/bootstrap', '/identities/provisioner']))\n"
        "    else:\n"
        "        print(Path('original.json').read_text())\n"
        "elif operation == 'start':\n"
        "    Path('started').touch()\n"
        "    print('handoff-execution')\n"
        "elif operation == 'execution':\n"
        "    print('Succeeded')\n"
        "elif operation == 'logs':\n"
        "    print(json.dumps({'remaining_bootstrap_dependencies': "
        "1 if os.environ['FAILURE'] == 'dependencies' else 0}))\n"
        "else:\n"
        "    sys.exit('unexpected az operation: ' + repr(args))\n",
        encoding="utf-8",
    )
    az.chmod(0o755)
    result = subprocess.run(
        ["bash", "-c", step["run"]],
        cwd=tmp_path,
        env={
            **os.environ,
            "PATH": f"{tmp_path}:{os.environ['PATH']}",
            "BOOTSTRAP_CLIENT_ID": "bootstrap-client",
            "BOOTSTRAP_IDENTITY_ID": bootstrap_id,
            "DATABASE_PROVISIONER_CLIENT_ID": "provisioner-client",
            "DATABASE_PROVISIONER_IDENTITY_ID": provisioner_id,
            "KEY_VAULT_NAME": f"kv-waooaw-{environment}",
            "POSTGRESQL_SERVER_FQDN": "postgres.example.invalid",
            "RESOURCE_GROUP": f"waooaw-{environment}-rg",
            "TARGET_ENVIRONMENT": environment,
            "FAILURE": failure,
        },
        capture_output=True,
        text=True,
        check=False,
        timeout=20,
    )
    if failure:
        assert result.returncode != 0, result.stdout
        assert (tmp_path / "started").exists() == (failure != "update")
    else:
        assert result.returncode == 0, result.stderr
        definition["properties"]["template"]["containers"][0]["args"] = [
            "/opt/waooaw/wc124_db_handoff.py",
            "--environment",
            environment,
            "--vault-name",
            f"kv-waooaw-{environment}",
            "--server-fqdn",
            "postgres.example.invalid",
            "--bootstrap-client-id",
            "bootstrap-client",
            "--bootstrap-name",
            f"id-waooaw-{environment}-db-bootstrap",
            "--provisioner-client-id",
            "provisioner-client",
        ]
        assert json.loads((tmp_path / "updated.json").read_text(encoding="utf-8")) == definition


def test_wc124_handoff_shell_dependency_is_supplied_by_lean_python_runner() -> None:
    dockerfile = (ROOT / "architecture/reference/dockerfiles/Dockerfile.test-runner-python").read_text(encoding="utf-8")
    assert "\n    jq \\" in dockerfile


def test_wc124_normal_revocation_requires_successful_handoff_and_terminal_cleanup_remains_unconditional() -> None:
    steps = {step.get("name"): step for step in yaml.safe_load(WORKFLOW)["jobs"]["terraform"]["steps"]}
    assert steps["Finalize WC-124 PostgreSQL authority handoff"]["id"] == "database-handoff"
    assert steps["Verify interrupted WC-124 handoff before revocation"]["id"] == "database-handoff-verification"
    revocation = steps["Remove WC-124 Entra bootstrap authority"]["if"]
    assert "steps.database-handoff.outcome == 'success'" in revocation
    assert "steps.database-handoff-verification.outcome == 'success'" in revocation
    assert "steps.database-transition.outputs.handoff_required != 'true'" in revocation
    assert "steps.database-transition.outputs.revocation_verification_required != 'true'" in revocation
    terminal = steps["Ensure zero WC-124 database authority on terminal path"]["if"]
    assert terminal == "always() && inputs.apply && steps.database-transition.outputs.revocation_required == 'true'"
    bootstrap = FOUNDATION_MODULE.split(
        'resource "azurerm_postgresql_flexible_server_active_directory_administrator" "bootstrap" {', 1
    )[1].split('\nresource "', 1)[0]
    assert 'delete = "5m"' in bootstrap


def test_completed_wc124_transition_still_refreshes_and_rebinds_database_urls() -> None:
    create_step = WORKFLOW.split("      - name: Create WC-124 database provisioner", 1)[1].split(
        "      - name: Run WC-124 database provisioner", 1
    )[0]
    run_step = WORKFLOW.split("      - name: Run WC-124 database provisioner", 1)[1].split(
        "      - name: Apply reviewed PostgreSQL Plan B compatibility", 1
    )[0]
    input_step = WORKFLOW.split("      - name: Build workload inputs from trusted foundation outputs", 1)[1].split(
        "      - name: Terraform workload plan", 1
    )[0]

    assert (
        "if: inputs.apply && steps.database-chain.outputs.reuse != 'true' "
        "&& (inputs.environment == 'demo' || inputs.environment == 'uat')"
    ) in create_step
    assert "full_provisioning='${{ steps.database-transition.outputs.provisioner_required }}'" in create_step
    assert 'pgbouncer_host="ca-${TARGET_ENVIRONMENT}-pgbouncer"' in create_step
    assert "pgbouncer.internal.${{ steps.foundation.outputs.container_app_environment_default_domain }}" not in create_step
    assert "--refresh-existing-urls" in create_step
    assert '"--reset-demo-databases"' in create_step
    assert 'if $target_environment == "demo"' in create_step
    assert "if $full_provisioning then [$bootstrap, $provisioner] else [$provisioner] end" in create_step
    assert (
        "if: inputs.apply && steps.database-chain.outputs.reuse != 'true' "
        "&& (inputs.environment == 'demo' || inputs.environment == 'uat')"
    ) in run_step
    assert "wc124-db-credential-inventory.json" in input_step
    assert "missing database secret version for " in input_step
    assert '.value = (.value + "/" + $versions[$secret_name])' in input_step
    assert "immutable-version database credential references" in WORKLOAD_VARIABLES
    assert "vault[.]azure[.]net/secrets/[^/]+/[^/]+" in WORKLOAD_VARIABLES


def test_billing_failure_emits_container_logs_and_execution_evidence() -> None:
    billing_step = WORKFLOW.split("      - name: Run additive Billing authority migration through PgBouncer", 1)[1].split(
        "      - name: Plan application activation after migration", 1
    )[0]

    assert 'echo "Billing migration execution: $execution"' in billing_step
    assert "capture_billing_evidence()" in billing_step
    assert "--container billing-migration" in billing_step
    assert "cat wc124-billing-migration.log >&2" in billing_step
    assert "Billing migration timed out with status: $status" in billing_step
    assert "wc124-billing-migration-execution.json" in WORKFLOW
    assert "wc124-billing-migration.log" in WORKFLOW


def test_migration_jobs_are_inventoried_and_require_versioned_database_references() -> None:
    vendor_step = WORKFLOW.split("      - name: Run vendor schema migrations against private PostgreSQL", 1)[1].split(
        "      - name: Run additive Billing authority migration", 1
    )[0]
    billing_step = WORKFLOW.split("      - name: Run additive Billing authority migration through PgBouncer", 1)[1].split(
        "      - name: Plan application activation after migration", 1
    )[0]

    assert "az containerapp job show" in vendor_step
    assert 'select(.name == "migration-database" and .keyVaultUrl != null)' in vendor_step
    assert "all(" not in vendor_step
    assert 'test("vault[.]azure[.]net/secrets/[^/]+/[^/]+$")' in vendor_step
    assert "az containerapp job show" in billing_step
    assert 'test("vault[.]azure[.]net/secrets/[^/]+/[^/]+$")' in billing_step
    assert "select(.keyVaultUrl != null)" in billing_step
    assert 'test "$(jq -r \'.name\' "$job_evidence")" = "$job_name"' in vendor_step
    assert 'test "$(jq -r \'.name\' wc124-billing-migration-job.json)" = "$job_name"' in billing_step


def test_vendor_migration_failures_emit_execution_and_sanitized_log_evidence() -> None:
    vendor_step = WORKFLOW.split("      - name: Run vendor schema migrations against private PostgreSQL", 1)[1].split(
        "      - name: Run additive Billing authority migration", 1
    )[0]

    assert "capture_vendor_migration_evidence()" in vendor_step
    assert "az containerapp job execution show" in vendor_step
    assert "az containerapp job logs show" in vendor_step
    assert 'cat "$console_evidence" >&2' in vendor_step
    assert "wc124-keycloak-migration-execution.json" in WORKFLOW
    assert "wc124-keycloak-migration.log" in WORKFLOW


def test_pgbouncer_resume_and_authenticated_preflight_block_migrations() -> None:
    resume_index = WORKFLOW.index("      - name: Resume PgBouncer before migration preflight")
    preflight_index = WORKFLOW.index("      - name: Preflight PgBouncer from private ACA environment")
    vendor_index = WORKFLOW.index("      - name: Run vendor schema migrations against private PostgreSQL")
    billing_index = WORKFLOW.index("      - name: Run additive Billing authority migration through PgBouncer")
    preflight = WORKFLOW[preflight_index:vendor_index]

    assert resume_index < preflight_index < vendor_index < billing_index
    resume = WORKFLOW[resume_index:preflight_index]
    assert "--scope migration" in resume
    assert "--resume-stopped" in resume
    assert "wc124-migration-readiness.json" in WORKFLOW
    assert "wc124_pgbouncer_preflight_job.py" in preflight
    assert 'job_name="job-${TARGET_ENVIRONMENT}-wc124-billing-migration"' in preflight
    assert '--subscription-id "$ARM_SUBSCRIPTION_ID"' in preflight
    assert "--database-query" in preflight
    assert "--yaml wc124-pgbouncer-preflight-template.json" in preflight
    assert "--container billing-migration" in preflight
    assert "--method patch" not in preflight
    assert "az containerapp job update" not in preflight
    assert "capture_pgbouncer_preflight_evidence()" in preflight
    assert "PgBouncer private ACA preflight failed" in preflight
    assert "wc124-pgbouncer-preflight-execution.json" in WORKFLOW
    assert "wc124-pgbouncer-preflight.log" in WORKFLOW


def test_application_activation_requires_persisted_migration_acceptance() -> None:
    acceptance_index = WORKFLOW.index("      - name: Verify migration evidence before application activation")
    dependency_index = WORKFLOW.index("      - name: Activate runtime dependencies before application revisions")
    dependency_readiness_index = WORKFLOW.index(
        "      - name: Require runtime dependency revisions before application activation"
    )
    activation_index = WORKFLOW.index("      - name: Plan application activation after migration")
    acceptance = WORKFLOW[acceptance_index:activation_index]

    assert acceptance_index < dependency_index < dependency_readiness_index < activation_index
    assert "wc124-pgbouncer-preflight-execution.json" in acceptance
    assert "wc124-billing-migration-execution.json" in acceptance
    assert "temporary-authority-revoked" in acceptance
    assert 'all(.executions[]; .status == "Succeeded")' in acceptance
    assert "accepted-for-activation" in acceptance
    assert "wc124-migration-acceptance.json" in acceptance
    assert "wc124-migration-acceptance.json" in WORKFLOW


def test_activation_stages_migrations_dependencies_and_application_revisions() -> None:
    migration = WORKFLOW.split("      - name: Terraform dormant workload and migration dependency apply", 1)[1].split(
        "      - name: Preflight PgBouncer from private ACA environment", 1
    )[0]
    dependencies = WORKFLOW.split("      - name: Activate runtime dependencies before application revisions", 1)[1].split(
        "      - name: Require runtime dependency revisions before application activation", 1
    )[0]
    dependency_readiness = WORKFLOW.split("      - name: Require runtime dependency revisions before application activation", 1)[
        1
    ].split("      - name: Plan application activation after migration", 1)[0]
    activation = WORKFLOW.split("      - name: Plan application activation after migration", 1)[1].split(
        "      - name: Apply application activation", 1
    )[0]

    assert "-target=module.workload.azurerm_container_app.pgbouncer[0]" in migration
    assert "-target=module.workload.azurerm_container_app_job.keycloak_migration[0]" in migration
    assert "-target=module.workload.azurerm_container_app_job.billing_migration[0]" in migration
    assert "-target=module.workload.azurerm_container_app_job.temporal_migration[0]" in migration
    assert "--scope workload-migration" in migration
    assert "workload-migration.tfplan" in migration
    assert "terraform apply -input=false -auto-approve workload-migration.tfplan" in migration
    assert "terraform apply -input=false -auto-approve workload.tfplan" not in migration

    assert ".application_activation_enabled = false | .dependency_activation_enabled = true" in dependencies
    assert "-target=module.workload.azurerm_container_app.auth_redis[0]" in dependencies
    assert "-target=module.workload.azurerm_container_app.keycloak[0]" in dependencies
    assert "-target=module.workload.azurerm_container_app.identity_edge[0]" in dependencies
    assert "-target=module.workload.azurerm_container_app.temporal[0]" in dependencies
    assert "--scope workload-dependencies" in dependencies
    assert "workload-dependencies.tfplan" in dependencies
    assert "--scope dependencies" in dependency_readiness
    assert "--resume-stopped" in dependency_readiness

    assert ".application_activation_enabled = true | .dependency_activation_enabled = true" in activation


def test_activation_and_tls_evidence_are_retained_and_fail_closed() -> None:
    activation = WORKFLOW.split("      - name: Apply application activation", 1)[1].split(
        "      - name: Bind Demo Azure-managed TLS certificates", 1
    )[0]
    tls = WORKFLOW.split("      - name: Bind Demo Azure-managed TLS certificates", 1)[1].split(
        "      - name: Preserve workload state after apply failure", 1
    )[0]

    assert "workload-activation-apply.log" in activation
    assert "--resume-stopped" in activation
    assert "| tee workload-activation-apply.log" in activation
    assert "demo-managed-certificates.log" in tls
    assert "demo-managed-certificates.json" in tls
    assert 'select(.bindingType == "SniEnabled")' in tls
    for evidence in (
        "workload-activation-plan.json",
        "workload-activation-policy.json",
        "workload-activation-provenance.json",
        "workload-activation.tfplan",
        "workload-activation-apply.log",
        "workload-dependencies-plan.json",
        "workload-dependencies-provenance.json",
        "workload-dependencies-apply.log",
        "wc124-dependency-readiness.json",
        "demo-managed-certificates.json",
        "demo-managed-certificates.log",
    ):
        assert evidence in WORKFLOW


def test_wc124_plan_b_uses_sealed_structured_provider_update() -> None:
    assert 'source  = "Azure/azapi"' in FOUNDATION_MODULE
    assert 'resource "random_password" "postgresql_breakglass_administrator"' in FOUNDATION_MODULE
    assert 'name         = "db-server-breakglass-admin"' in FOUNDATION_MODULE
    assert 'resource "azapi_update_resource" "postgresql_plan_b_authentication"' in FOUNDATION_MODULE
    assert 'type        = "Microsoft.DBforPostgreSQL/flexibleServers@2024-08-01"' in FOUNDATION_MODULE
    assert 'administratorLogin         = "wc124_breakglass_admin"' in FOUNDATION_MODULE
    assert "administratorLoginPassword = random_password.postgresql_breakglass_administrator[0].result" in FOUNDATION_MODULE
    assert 'passwordAuth        = "Enabled"' in FOUNDATION_MODULE
    assert "authentication[0].password_auth_enabled" in FOUNDATION_MODULE


def test_database_transition_state_fails_closed_on_azure_errors() -> None:
    transition = WORKFLOW.split("      - name: Resolve WC-124 database transition state", 1)[1].split(
        "      - name: Terraform foundation plan", 1
    )[0]

    assert "az postgres flexible-server list" in transition
    assert "microsoft-entra-admin list" in transition
    assert "az role assignment list" in transition
    assert "wc124_database_transition.py" in transition
    assert "RECOVERY_HOLD" in transition
    assert "2>/dev/null" not in transition


def test_database_transition_reconciles_revocation_only_after_independent_handoff_verification() -> None:
    foundation_plan = WORKFLOW.split("      - name: Terraform foundation plan", 1)[1].split(
        "      - name: Terraform foundation apply", 1
    )[0]
    recovery = WORKFLOW.split("      - name: Verify interrupted WC-124 handoff before revocation", 1)[1].split(
        "      - name: Remove WC-124 Entra bootstrap authority", 1
    )[0]

    assert "database_provisioner_vault_access_enabled" in foundation_plan
    assert "revocation_verification_required" in WORKFLOW
    assert "--verify-only" in WORKFLOW
    assert '"remaining_bootstrap_dependencies": 0' in recovery
    assert '"remaining_bootstrap_sessions": 0' in recovery
    assert '"status": "verified-after-entra-bootstrap-removal"' in recovery
    assert "provisioner_vault_role_count" in WORKFLOW
    assert 'status: "revocation-verified"' in WORKFLOW
    assert "wc124-bootstrap-revocation-evidence.json" in WORKFLOW
    delete_provisioner = WORKFLOW.split("      - name: Delete WC-124 database provisioner", 1)[1].split(
        "      - name: Retain persistent-state lifecycle execution evidence", 1
    )[0]
    assert "inputs.apply" in delete_provisioner
    assert "inputs.environment == 'demo' || inputs.environment == 'uat'" in delete_provisioner
    assert "Reconcile legacy PgBouncer credential metadata" in WORKFLOW
    assert 'test "$current_role" = pgbouncer || {' in WORKFLOW
    assert 'PYTHONPATH="$GITHUB_WORKSPACE/scripts"' in WORKFLOW
    assert "from wc124_db_provisioner import environment_specs, parse_authfile" in WORKFLOW
    assert "az keyvault secret set-attributes" in WORKFLOW
    assert "wc124-pgbouncer-metadata-reconciliation.json" in WORKFLOW
    assert "expected_count=$(jq" in WORKFLOW


def test_pgbouncer_reconciliation_import_executes_with_runner_module_path() -> None:
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(ROOT / "scripts")

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from wc124_db_provisioner import environment_specs, parse_authfile; "
                "assert len(environment_specs('demo')) == 18; "
                'assert parse_authfile(\'"role" "SCRAM-SHA-256$4096:salt$stored:server"\\n\') == '
                "{'role': 'SCRAM-SHA-256$4096:salt$stored:server'}"
            ),
        ],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr


def test_wc124_container_app_job_names_fit_azure_limit() -> None:
    workload = (ROOT / "infrastructure/terraform/phase2/modules/workload/main.tf").read_text(encoding="utf-8")
    assert 'name                         = "job-${var.environment}-temporal-migration"' in workload
    assert 'name                         = "job-${var.environment}-keycloak-migration"' in workload
    assert len("job-demo-temporal-migration") <= 32
    assert len("job-demo-keycloak-migration") <= 32


def test_wc124_vendor_job_names_fit_azure_limit() -> None:
    workload = (ROOT / "infrastructure/terraform/phase2/modules/workload/main.tf").read_text(encoding="utf-8")

    assert 'name                         = "job-${var.environment}-temporal-migration"' in workload
    assert 'name                         = "job-${var.environment}-keycloak-migration"' in workload
    assert len("job-demo-temporal-migration") <= 32
    assert len("job-demo-keycloak-migration") <= 32
    migration_step = WORKFLOW.split("      - name: Run vendor schema migrations", 1)[1].split(
        "      - name: Run additive Billing authority migration", 1
    )[0]
    assert 'keycloak|temporal) job_name="job-${TARGET_ENVIRONMENT}-${component}-migration"' in migration_step
    assert 'job_name="job-${TARGET_ENVIRONMENT}-wc124-${component}-migration"' not in migration_step


def test_application_activation_plan_is_policy_and_provenance_bound() -> None:
    plan_step = WORKFLOW.split("      - name: Plan application activation after migration", 1)[1].split(
        "      - name: Apply application activation", 1
    )[0]
    apply_step = WORKFLOW.split("      - name: Apply application activation", 1)[1].split(
        "      - name: Bind Demo Azure-managed TLS certificates", 1
    )[0]

    assert "terraform plan -detailed-exitcode" in plan_step
    assert "0|2) ;;" in plan_step
    assert "--output workload-activation-policy.json" in plan_step
    assert ".dependency_activation_enabled = true" in plan_step
    assert "--plan-binary workload-activation.tfplan" in plan_step
    assert "--output workload-activation-provenance.json" in plan_step
    assert "cmp --silent workload-activation-provenance.json" in apply_step
    assert apply_step.index("cmp --silent") < apply_step.index("terraform apply")


def test_private_job_uses_only_live_runner_commands() -> None:
    private_job = WORKFLOW.split("  terraform:", 1)[1].split("  cleanup-private:", 1)[0]

    assert "python3 " in private_job
    assert "python " not in private_job
    assert "gh api" not in private_job
    assert "gh attestation" not in private_job
    assert "https://api.github.com/repos/$GITHUB_REPOSITORY/git/ref/heads/main" in private_job


def test_private_job_uses_pinned_native_terraform_without_node_wrapper() -> None:
    private_job = WORKFLOW.split("  terraform:", 1)[1].split("  cleanup-private:", 1)[0]

    assert "hashicorp/setup-terraform" not in private_job
    assert 'test "$(command -v terraform)" = "/usr/local/bin/terraform"' in private_job
    assert 'test "$(terraform version -json | jq -r \'.terraform_version\')" = "1.9.8"' in private_job


def test_private_seeder_passes_distinct_shell_arguments_in_structured_definition() -> None:
    private_job = WORKFLOW.split("  terraform:", 1)[1].split("  cleanup-private:", 1)[0]

    assert "seeder_script='set -eu;" in private_job
    assert 'command: ["/bin/sh"]' in private_job
    assert 'args: ["-c", $script]' in private_job
    assert "--yaml secret-seeder-job-definition.json" in private_job
    assert "seeder_args=$(jq" not in private_job
    assert "--args=" not in private_job


def test_private_credential_seeding_preserves_existing_values() -> None:
    seeder = WORKFLOW.split("seeder_script=", 1)[1].split("\n", 1)[0]

    assert "az keyvault secret show" in seeder
    assert 'if secret_json=$(az keyvault secret show --vault-name "$KEY_VAULT_NAME" --name "$name"' in seeder
    assert "az keyvault secret set-attributes" in seeder
    assert 'goal006-credential-schema="$CREDENTIAL_SCHEMA"' in seeder
    assert 'echo "credential_status name=$name status=preserved"' in seeder
    assert 'echo "credential_status name=$name status=created"' in seeder
    assert "status=invalid-length" in WORKFLOW
    assert 'test "$name" != "conversation-cursor-hmac"' in seeder
    assert 'jq -r ".value | length"' in seeder
    assert seeder.index("az keyvault secret show") < seeder.index("/dev/urandom")


def test_private_credential_seeding_runs_only_for_incomplete_inventory() -> None:
    assert "      - name: Check credential inventory" in WORKFLOW
    assert "credential-inventory.json" in WORKFLOW
    assert WORKFLOW.count("steps.credential-inventory.outputs.seeding_required == 'true'") == 3
    assert "schema-update-required" in WORKFLOW
    assert "SecretNotFound" in WORKFLOW
    assert "is disabled and will not be re-enabled automatically" in WORKFLOW


def test_workload_plan_safely_adopts_the_live_identity_edge() -> None:
    workload_plan = WORKFLOW.split("      - name: Terraform workload plan", 1)[1].split(
        "      - name: Terraform workload apply", 1
    )[0]

    assert "module.workload.azurerm_container_app.identity_edge[0]" in workload_plan
    assert "terraform state list > workload-state-before-plan.txt" in workload_plan
    assert 'if ! grep -Fxq "$resource_address" workload-state-before-plan.txt' in workload_plan
    assert 'edge_name="ca-${{ inputs.environment }}-identity-edge"' in workload_plan
    assert "az containerapp list" in workload_plan
    assert 'if [ "$edge_count" = "1" ]' in workload_plan
    assert 'elif [ "$edge_count" != "0" ]' in workload_plan
    assert ".properties.managedEnvironmentId == $environment_id" in workload_plan
    assert "nginxinc/nginx-unprivileged@sha256:62a904036bfc0e4a4f2b556e34cbf17bc136b47fde8cdb4628762725f48c5782" in workload_plan
    assert ".properties.configuration.ingress.external == true" in workload_plan
    assert ".properties.configuration.ingress.targetPort == 8080" in workload_plan
    assert '.properties.provisioningState == "Succeeded"' in workload_plan
    assert "azure_edge_id=$(jq -er" in workload_plan
    assert "scripts/goal006_azure_resource_id.py" in workload_plan
    assert '--container-app-id "$azure_edge_id"' in workload_plan
    assert '--expected-resource-group "$edge_resource_group"' in workload_plan
    assert '--expected-name "$edge_name"' in workload_plan
    edge_import = 'terraform import -input=false -lock-timeout=5m "$resource_address" "$edge_id"'
    assert edge_import in workload_plan
    assert workload_plan.index("goal006_azure_resource_id.py") < workload_plan.index(edge_import)
    assert workload_plan.index(edge_import) < workload_plan.index("terraform plan")
    assert "terraform show -json workload.tfplan > workload-plan.json" in workload_plan
    assert "scripts/goal006_tfplan_policy.py" in workload_plan
    assert WORKFLOW.index("goal006_tfplan_policy.py", WORKFLOW.index("Terraform workload plan")) < WORKFLOW.index(
        "      - name: Terraform dormant workload and migration dependency apply"
    )
    assert "workload/workload-plan.json" in WORKFLOW
    assert "workload/workload-state-before-plan.txt" in WORKFLOW


def test_workload_plan_safely_adopts_keycloak_migration_role_assignments() -> None:
    workload_plan = WORKFLOW.split("      - name: Terraform workload plan", 1)[1].split(
        "      - name: Terraform workload apply", 1
    )[0]

    assert 'keycloak_identity_name="id-${TARGET_ENVIRONMENT}-keycloak-migration"' in workload_plan
    assert "az identity list" in workload_plan
    assert "keycloak_identity_count=$(jq 'length'" in workload_plan
    assert "web_secret_scope=$(jq -er '.key_vault_secret_resource_ids.web'" in workload_plan
    assert "bp_secret_scope=$(jq -er '.key_vault_secret_resource_ids[\"business-platform\"]'" in workload_plan
    assert 'test "${bp_secret_scope%/secrets/business-platform}" = "$vault_scope"' in workload_plan
    assert "keycloak-role-assignment-adoption.tsv" in workload_plan
    assert "module.workload.azurerm_role_assignment.keycloak_migration_realm_credential[0]" in workload_plan
    for alias in (
        "google-client-id",
        "google-client-secret",
        "meta-login-id",
        "meta-login-secret",
        "bp-reader-secret",
        "bp-writer-secret",
    ):
        assert f'module.workload.azurerm_role_assignment.keycloak_migration_realm_secrets["{alias}"]' in workload_plan
    assert 'if grep -Fxq "$assignment_address" workload-state-before-plan.txt' in workload_plan
    assert "az role assignment list" in workload_plan
    assert '--assignee-object-id "$keycloak_principal_id"' in workload_plan
    assert '--scope "$assignment_scope"' in workload_plan
    assert "4633458b-17de-408a-b874-0445c86b69e6" in workload_plan
    assert "(.principalId | ascii_downcase) == $principal_id" in workload_plan
    assert "(.scope | ascii_downcase) == $scope" in workload_plan
    assert 'terraform import -input=false -lock-timeout=5m "$assignment_address" "$assignment_id"' in workload_plan
    assert "Expected zero or one Keycloak migration role assignment" in workload_plan
    assert workload_plan.index("keycloak-role-assignment-adoption.tsv") < workload_plan.index("terraform plan")


def test_apply_generates_internal_activation_bundle_after_both_plans() -> None:
    bundle_step = WORKFLOW.split(
        "      - name: Generate internal WC-124 activation bundle",
        1,
    )[1].split(
        "      - name: Terraform dormant workload and migration dependency apply",
        1,
    )[0]

    assert "if: inputs.apply" in bundle_step
    assert "scripts/wc124_deployment_bundle.py" in bundle_step
    assert "--foundation-plan" in bundle_step
    assert "--foundation-plan-binary" in bundle_step
    assert "--foundation-plan-provenance" in bundle_step
    assert "--foundation-policy-result" in bundle_step
    assert "--workload-plan" in bundle_step
    assert "--workload-plan-binary" in bundle_step
    assert "--workload-plan-provenance" in bundle_step
    assert "--workload-policy-result" in bundle_step
    assert "--secret-catalog" in bundle_step
    assert "--dependency-file registry-release-manifest.json" in bundle_step
    assert "--migration-file infrastructure/postgres/init/59-wc124-billing-authority.sql" in bundle_step
    assert '"${schema_arguments[@]}"' in bundle_step
    assert 'test -s "$evidence_file"' in bundle_step
    assert "scripts/wc124_persistent_state_lifecycle.py" in bundle_step
    assert "--action activate" in bundle_step
    assert WORKFLOW.index("Terraform foundation plan") < WORKFLOW.index("Generate internal WC-124 activation bundle")
    assert WORKFLOW.index("Terraform workload plan") < WORKFLOW.index("Generate internal WC-124 activation bundle")
    assert WORKFLOW.index("Generate internal WC-124 activation bundle") < WORKFLOW.index(
        "Terraform dormant workload and migration dependency apply"
    )
    assert "wc124-deployment-activation-bundle.json" in WORKFLOW
    assert "wc124-lifecycle-authorization-record.json" in WORKFLOW


def test_identity_catalog_evidence_blocks_activation_independently() -> None:
    open_authority = WORKFLOW.index("Open bounded WC-124 schema reconciliation authority")
    provisioner = WORKFLOW.index("Run WC-124 database provisioner")
    verify = WORKFLOW.index("Verify migration evidence before application activation")
    activation = WORKFLOW.index("Apply application activation")

    assert "schema_reconciliation_required" in WORKFLOW
    assert "wc124-schema-reconciliation" in WORKFLOW
    assert '.identity_schema.status == "passed"' in WORKFLOW
    assert "wc124-db-provisioner-result.json" in WORKFLOW
    assert "scripts/wc124_pre_activation_evidence.py" in WORKFLOW
    assert open_authority < provisioner < verify < activation


def test_temporal_pool_evidence_blocks_activation_independently() -> None:
    migrations = WORKFLOW.index("Run vendor schema migrations against private PostgreSQL")
    qualification = WORKFLOW.index("Qualify exact Temporal startup through PgBouncer")
    verify = WORKFLOW.index("Verify migration evidence before application activation")
    activation = WORKFLOW.index("Apply application activation")

    assert 'job_name="job-${TARGET_ENVIRONMENT}-temporal-startup"' in WORKFLOW
    assert ".qualification_seconds >= 60" in WORKFLOW
    assert "query_wait_timeout_events" in WORKFLOW
    assert "max_waiting_clients" in WORKFLOW
    assert "minimum_postgresql_headroom" in WORKFLOW
    assert "ContainerAppConsoleLogs_CL" in WORKFLOW
    assert "wc124-temporal-pool-evidence.json" in WORKFLOW
    assert migrations < qualification < verify < activation


def test_plan_evidence_is_current_exact_run_and_cache_drift_fails_closed() -> None:
    foundation_plan = WORKFLOW.split("      - name: Terraform foundation plan", 1)[1].split(
        "      - name: Terraform foundation apply", 1
    )[0]
    workload_plan = WORKFLOW.split("      - name: Terraform workload plan", 1)[1].split(
        "      - name: Generate internal WC-124 activation bundle", 1
    )[0]

    assert "if: inputs.apply || steps.foundation-cache.outputs.cache_hit != 'true'" in foundation_plan
    assert "terraform plan -detailed-exitcode" in foundation_plan
    assert "0) plan_has_changes=false" in foundation_plan
    assert "2) plan_has_changes=true" in foundation_plan
    assert 'test "$CACHE_HIT" = true && test "$plan_has_changes" = true' in foundation_plan
    assert "refusing automatic apply" in foundation_plan
    assert "goal006_plan_provenance.py" in foundation_plan
    assert "--output foundation-plan-policy.json" in foundation_plan
    assert "--policy-result foundation-plan-policy.json" in foundation_plan
    assert "--scope foundation" in foundation_plan
    assert '--release-sha "$RELEASE_SHA"' in foundation_plan
    assert '--workflow-run-id "$GITHUB_RUN_ID"' in foundation_plan
    assert "terraform plan -detailed-exitcode" in workload_plan
    assert "0|2)" in workload_plan
    assert "goal006_plan_provenance.py" in workload_plan
    assert "--output workload-plan-policy.json" in workload_plan
    assert "--policy-result workload-plan-policy.json" in workload_plan
    assert "--scope workload" in workload_plan


def test_identity_edge_state_reconciliation_is_environment_parameterized() -> None:
    workload_plan = WORKFLOW.split("      - name: Terraform workload plan", 1)[1].split(
        "      - name: Terraform dormant workload and migration dependency apply", 1
    )[0]

    for environment in ("demo", "uat", "prod"):
        rendered_plan = workload_plan.replace("${{ inputs.environment }}", environment)
        assert f'edge_name="ca-{environment}-identity-edge"' in rendered_plan

    assert 'edge_name="ca-demo-identity-edge"' not in workload_plan


def test_private_workload_inputs_and_temporary_resources_are_environment_scoped() -> None:
    assert "CONFIG_BLOB: ${{ inputs.environment }}/workload-configuration.json" in WORKFLOW
    assert "SEEDER_JOB: goal006-${{ inputs.environment }}-secret-seeder" in WORKFLOW
    assert "CONFIG_BLOB: demo/workload-configuration.json" not in WORKFLOW
    assert "SEEDER_JOB: goal006-secret-seeder" not in WORKFLOW
    assert WORKFLOW.count("set -euo pipefail") >= 2


def test_uat_configuration_initialization_is_explicit_create_only_and_private() -> None:
    initialization = WORKFLOW.split("      - name: Initialize UAT configuration from Demo", 1)[1].split(
        "      - name: Download environment configuration with OIDC", 1
    )[0]

    assert "if: inputs.initialize_configuration" in initialization
    assert 'test "$TARGET_ENVIRONMENT" = uat' in initialization
    assert "source_blob=demo/workload-configuration.json" in initialization
    assert "--overwrite false" in initialization
    assert "del(.founder_ipv4_cidr)" in initialization
    assert "scripts/goal006_lease.py" in initialization
    assert 'test "$promoted_sha256" = "$verified_sha256"' in initialization
    assert "configuration-promotion.json" in initialization
    assert "default: false" in WORKFLOW.split("initialize_configuration:", 1)[1]
    assert "initialize_configuration: true" not in DISPATCH_WORKFLOW
    assert not (ROOT / ".github/workflows/deploy-demo.yaml").exists()


def test_expired_lease_fails_before_foundation_plan_and_apply_renewal_is_etag_bound() -> None:
    configuration = WORKFLOW.split("      - name: Download environment configuration with OIDC", 1)[1].split(
        "      - name: Capture configuration storage diagnostics", 1
    )[0]

    assert configuration.count("properties.etag") == 3
    assert 'test "$etag_before" = "$etag_after"' in configuration
    assert "REQUESTED_LEASE_EXPIRES_AT" in configuration
    assert "TARGET_ENVIRONMENT" in configuration
    assert 'if test "$TARGET_ENVIRONMENT" = prod' in configuration
    assert 'test -z "$REQUESTED_LEASE_EXPIRES_AT"' in configuration
    assert "REQUESTED_ACCESS_CIDR" not in configuration
    assert ".founder_ipv4_cidr = $access_cidr" not in configuration
    assert '--expires-at "$REQUESTED_LEASE_EXPIRES_AT"' in configuration
    assert "--expires-at '${{ inputs.lease_expires_at }}'" not in configuration
    assert "scripts/goal006_lease.py" in configuration
    assert '--if-match "$etag_after"' in configuration
    assert 'test "$renewed_sha256" = "$verified_sha256"' in configuration
    assert "previous_etag" in configuration
    assert "renewed_etag" in configuration
    assert "configuration-lease-renewal.json" in WORKFLOW
    assert "configuration-lease-validation.json" in WORKFLOW
    assert "configuration-renewal-verification-attempts.jsonl" in WORKFLOW
    assert WORKFLOW.index("configuration-lease-validation.json") < WORKFLOW.index("      - name: Terraform foundation plan")


def test_plan_policy_reports_the_plan_scope() -> None:
    foundation = WORKFLOW.split("      - name: Terraform foundation plan", 1)[1].split(
        "      - name: Terraform foundation apply", 1
    )[0]
    workload = WORKFLOW.split("      - name: Terraform workload plan", 1)[1].split("      - name: Terraform workload apply", 1)[0]

    assert "--scope foundation" in foundation
    assert "--scope workload" in workload


def test_private_seeder_retains_diagnostics_before_deletion() -> None:
    private_job = WORKFLOW.split("  terraform:", 1)[1].split("  cleanup-private:", 1)[0]

    assert "capture_seeder_evidence()" in private_job
    assert "secret-seeder-job-definition.json" in private_job
    assert "secret-seeder-job.json" in private_job
    assert "secret-seeder-execution.json" in private_job
    assert "secret-seeder-console.log" in private_job
    assert "az containerapp job logs show" in private_job
    assert "Failed|Stopped)" in private_job
    assert "Private credential seeder timed out" in private_job
    assert private_job.count("capture_seeder_evidence") == 5
    assert "cat secret-seeder-console.log >&2" in private_job
    delete_index = private_job.index("Delete private credential seeder")
    assert private_job.rindex("capture_seeder_evidence", 0, delete_index) < delete_index


def test_job_polling_rejects_empty_and_unknown_statuses() -> None:
    assert WORKFLOW.count("Processing|Running)") == 9
    assert WORKFLOW.count("Processing|Running|Waiting)") == 3
    assert WORKFLOW.count("returned unknown status: ${status:-<empty>}") == 11


def test_job_polls_use_short_sleeps_with_at_least_the_previous_budget() -> None:
    # WC142-R002/R003: sleep 3 s per poll; attempts x 3 s never falls below the former attempts x 10 s.
    # WC-177 adds the database update job to the 400-attempt group.
    for attempts, old_attempts, count in ((600, 180, 2), (200, 60, 2), (400, 120, 2)):
        assert attempts * 3 >= old_attempts * 10
        assert len(re.findall(rf"for (?:poll|attempt) in \$\(seq 1 {attempts}\)", WORKFLOW)) == count
    for old in ("seq 1 180)", "seq 1 60)", "seq 1 120)", "seq 1 360)", "seq 1 240)"):
        for line in WORKFLOW.splitlines():
            assert not (("for poll in" in line or "for attempt in" in line) and old in line and "sleep" in line)
    assert WORKFLOW.count("--interval-seconds 3 \\") == 3
    assert "--interval-seconds 15" not in WORKFLOW


def test_provisioner_replacement_waits_for_confirmed_deletion() -> None:
    create_step = WORKFLOW.split("      - name: Create WC-124 database provisioner", 1)[1].split(
        "      - name: Run WC-124 database provisioner", 1
    )[0]

    assert "az containerapp job list" in create_step
    assert "az resource wait" in create_step
    assert "--deleted" in create_step
    assert "--timeout 300" in create_step
    assert "2>/dev/null" not in create_step


def test_completed_transition_uses_deterministic_vault_scoped_reconciliation_authority() -> None:
    authority = WORKFLOW.split("      - name: Grant bounded WC-124 reconciliation authority", 1)[1].split(
        "      - name: Create WC-124 database provisioner", 1
    )[0]

    assert "uuid.uuid5(uuid.NAMESPACE_URL" in authority
    assert '"|wc124-reconciliation"' in authority
    assert '--scope "$KEY_VAULT_ID"' in authority
    assert 'role_id="b86a8fe4-44ce-4948-aee5-eccb2c155cd7"' in authority
    assert '--assignee-object-id "$principal_id"' in authority
    assert "subscription" not in authority.lower()
    assert "created-by-current-execution" in authority
    assert "adopted-orphaned-reconciliation-authority" in authority


def test_transition_owned_authority_is_positively_identified_and_preserved() -> None:
    authority = WORKFLOW.split("      - name: Grant bounded WC-124 reconciliation authority", 1)[1].split(
        "      - name: Create WC-124 database provisioner", 1
    )[0]
    cleanup = WORKFLOW.split("      - name: Delete WC-124 database provisioner", 1)[1].split(
        "      - name: Retain persistent-state lifecycle execution evidence", 1
    )[0]

    assert "module.foundation.azurerm_role_assignment.database_provisioner_vault[0]" in authority
    assert "transition_assignment_id" in authority
    assert "Found WC-124 vault authority without positively established lifecycle ownership" in authority
    assert "[?name == '$assignment_name']" in cleanup
    assert "transition_assignment_id" not in cleanup


def test_reconciliation_authority_cleanup_is_immediate_recoverable_and_fail_closed() -> None:
    immediate = WORKFLOW.split("      - name: Revoke bounded WC-124 reconciliation authority", 1)[1].split(
        "      - name: Apply reviewed PostgreSQL Plan B compatibility", 1
    )[0]
    final = WORKFLOW.split("      - name: Delete WC-124 database provisioner", 1)[1].split(
        "      - name: Retain persistent-state lifecycle execution evidence", 1
    )[0]

    assert "if: always()" in immediate
    assert 'az role assignment delete --ids "$ASSIGNMENT_ID"' in immediate
    assert "uuid.uuid5(uuid.NAMESPACE_URL" in final
    assert "deterministic-recovery" in final
    assert "cleanup_failed=1" in final
    assert 'exit "$cleanup_failed"' in final
    assert "cleanup-failed" in final
    assert "wc124-reconciliation-authority.json" in WORKFLOW


def test_reconciliation_failure_still_runs_both_cleanup_paths() -> None:
    provisioner = WORKFLOW.split("      - name: Run WC-124 database provisioner", 1)[1].split(
        "      - name: Revoke bounded WC-124 reconciliation authority", 1
    )[0]

    assert "WC-124 database provisioner failed with status" in provisioner
    assert "always() && steps.reconciliation-authority.outputs.assignment_id != ''" in WORKFLOW
    assert "always() &&" in WORKFLOW.split("      - name: Delete WC-124 database provisioner", 1)[1].split("        env:", 1)[0]


def test_wc124_database_jobs_emit_unambiguous_poll_progress() -> None:
    provisioner = WORKFLOW.split("      - name: Run WC-124 database provisioner", 1)[1].split(
        "      - name: Revoke bounded WC-124 reconciliation authority", 1
    )[0]
    handoff = WORKFLOW.split("      - name: Finalize WC-124 PostgreSQL authority handoff", 1)[1].split(
        "      - name: Verify interrupted WC-124 handoff before revocation", 1
    )[0]

    assert "for poll in $(seq 1 600)" in provisioner
    assert "[wc124-db-provisioner] poll=%s elapsed=%ss status=%s time=%s" in provisioner
    assert "for poll in $(seq 1 600)" in handoff
    assert "[wc124-db-handoff] poll=%s elapsed=%ss status=%s time=%s" in handoff
    assert "attempt=%s" not in provisioner
    assert "attempt=%s" not in handoff


def test_terminal_cleanup_forces_and_verifies_zero_database_authority() -> None:
    cleanup = WORKFLOW.split("      - name: Ensure zero WC-124 database authority on terminal path", 1)[1].split(
        "      - name: Delete private credential seeder", 1
    )[0]
    final = WORKFLOW.split("      - name: Delete WC-124 database provisioner", 1)[1].split(
        "      - name: Retain persistent-state lifecycle execution evidence", 1
    )[0]

    assert "if: always()" in cleanup
    assert "database_bootstrap_admin_enabled=false" in cleanup
    assert "database_provisioner_vault_access_enabled=false" in cleanup
    assert 'test "$bootstrap_admin_count" = 0' in cleanup
    assert 'test "$provisioner_vault_role_count" = 0' in cleanup
    assert "wc124-terminal-authority-cleanup.json" in cleanup
    # Run 40518989967: authority cleanup after a failed workload plan read as continued deployment.
    for step in (cleanup, final):
        assert "DEPLOYMENT_JOB_STATUS: ${{ job.status }}" in step
        assert 'if [ "$DEPLOYMENT_JOB_STATUS" != success ]; then' in step
        assert "::notice title=WC-124 post-failure safety cleanup::" in step
        assert "This does not continue the deployment." in step
    assert 'cleanup_mode: (if $deployment_status == "success" then "normal-terminal" else "post-failure-safety" end)' in cleanup
    assert cleanup.index("post-failure safety cleanup") < cleanup.index("terraform init")
    assert "all_officer_assignments=$(az role assignment list" in final
    assert '[ "$cleanup_failed" = 0 ] && [ -n "$job_id" ]' in final


def _terminal_step_run_script() -> str:
    steps = yaml.safe_load(WORKFLOW)["jobs"]["terraform"]["steps"]
    step = next(step for step in steps if step.get("name") == "Ensure zero WC-124 database authority on terminal path")
    return step["run"].replace("${{ inputs.environment }}", "demo")


def _run_terminal_step(tmp_path: Path, status: str, bootstrap_admins: str, vault_roles: str) -> tuple[subprocess.CompletedProcess, list[str]]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "calls.log"
    (bin_dir / "az").write_text(
        "#!/usr/bin/env bash\n"
        'echo "az $*" >> "$STUB_LOG"\n'
        'case "$*" in\n'
        '  "identity show"*) echo principal-id ;;\n'
        '  "keyvault show"*) echo /vault-id ;;\n'
        '  *microsoft-entra-admin*) echo "$STUB_BOOTSTRAP_ADMINS" ;;\n'
        '  *"role assignment"*) echo "$STUB_VAULT_ROLES" ;;\n'
        "esac\n",
        encoding="utf-8",
    )
    (bin_dir / "terraform").write_text(
        '#!/usr/bin/env bash\necho "terraform $*" >> "$STUB_LOG"\n[ "$1" = output ] && echo client-id\nexit 0\n', encoding="utf-8"
    )
    (bin_dir / "python3").write_text('#!/usr/bin/env bash\necho "python3 $*" >> "$STUB_LOG"\n', encoding="utf-8")
    for tool in bin_dir.iterdir():
        tool.chmod(0o755)
    (tmp_path / "work").mkdir()
    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "STUB_LOG": str(log),
        "STUB_BOOTSTRAP_ADMINS": bootstrap_admins,
        "STUB_VAULT_ROLES": vault_roles,
        "DEPLOYMENT_JOB_STATUS": status,
        "GITHUB_WORKSPACE": str(tmp_path),
        "TFSTATE_RESOURCE_GROUP": "rg",
        "TFSTATE_STORAGE_ACCOUNT": "sa",
        "TFSTATE_CONTAINER": "c",
    }
    result = subprocess.run(
        ["bash", "-c", _terminal_step_run_script()], cwd=tmp_path / "work", env=env, capture_output=True, text=True, check=False
    )
    calls = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return result, calls


def test_terminal_cleanup_skips_foundation_apply_when_success_and_azure_reports_zero_authority(tmp_path: Path) -> None:
    result, calls = _run_terminal_step(tmp_path, "success", "0", "0")

    assert result.returncode == 0, result.stderr
    assert not any(call.startswith("terraform") for call in calls)
    evidence = json.loads((tmp_path / "wc124-terminal-authority-cleanup.json").read_text(encoding="utf-8"))
    assert evidence["cleanup_mode"] == "normal-terminal"
    assert evidence["status"] == "zero-authority-verified"
    assert evidence["bootstrap_admin_count"] == 0
    assert evidence["provisioner_vault_role_count"] == 0


@pytest.mark.parametrize(("bootstrap_admins", "vault_roles"), [("1", "0"), ("0", "1")])
def test_terminal_cleanup_forces_removal_when_success_leaves_authority_behind(
    tmp_path: Path, bootstrap_admins: str, vault_roles: str
) -> None:
    result, calls = _run_terminal_step(tmp_path, "success", bootstrap_admins, vault_roles)

    # The stubbed Azure keeps reporting the leftover authority after the apply, so the step must fail closed.
    assert result.returncode != 0
    assert any(call.startswith("terraform apply") for call in calls)
    assert not (tmp_path / "wc124-terminal-authority-cleanup.json").exists()


def test_terminal_cleanup_after_failure_always_runs_the_forced_removal(tmp_path: Path) -> None:
    result, calls = _run_terminal_step(tmp_path, "failure", "0", "0")

    assert result.returncode == 0, result.stderr
    assert any(call.startswith("terraform plan") for call in calls)
    assert any(call.startswith("terraform apply") for call in calls)
    evidence = json.loads((tmp_path / "wc124-terminal-authority-cleanup.json").read_text(encoding="utf-8"))
    assert evidence["cleanup_mode"] == "post-failure-safety"


def test_foundation_authority_flips_reuse_the_refreshed_state_but_terminal_fallback_refreshes() -> None:
    for plan in ("foundation-schema-reconciliation", "foundation-plan-b", "foundation-bootstrap-removal"):
        command = WORKFLOW.split(f"-out={plan}.tfplan", 1)[0].rsplit("terraform plan", 1)[1]
        assert "-refresh=false" in command, plan
    terminal = WORKFLOW.split("-out=foundation-terminal-authority-removal.tfplan", 1)[0].rsplit("terraform plan", 1)[1]
    assert "-refresh=false" not in terminal
    initial = WORKFLOW.split("-out=foundation.tfplan", 1)[0].rsplit("terraform plan", 1)[1]
    assert "-refresh=false" not in initial


def test_hosted_jobs_restore_the_pinned_az_extensions_from_a_dockerfile_keyed_cache() -> None:
    jobs = yaml.safe_load(WORKFLOW)["jobs"]
    for job in ("start-broker", "cleanup-private"):
        steps = jobs[job]["steps"]
        names = [step.get("name") for step in steps]
        cache = steps[names.index("Restore pinned Azure CLI extensions")]
        assert names.index("Restore pinned Azure CLI extensions") < names.index("Install pinned Azure CLI extensions")
        assert cache["uses"].startswith("actions/cache@") and len(cache["uses"].split("@")[1]) == 40
        assert cache["with"]["path"] == "~/.azure/cliextensions"
        assert "infrastructure/runner/Dockerfile" in cache["with"]["key"]
    # The private runner has no cache service and installs from the pinned Dockerfile versions.
    assert "Restore pinned Azure CLI extensions" not in [step.get("name") for step in jobs["terraform"]["steps"]]


def test_cost_evidence_is_queried_once_and_reused_by_private_job() -> None:
    assert WORKFLOW.count("CostManagement/query?api-version=2023-11-01") == 1
    assert WORKFLOW.count("CostManagement/forecast?api-version=2023-11-01") == 1
    assert "Download pre-start cost evidence" in WORKFLOW
    assert "goal006-private-runner-prestart-${{ github.run_id }}-${{ github.run_attempt }}" in WORKFLOW
    assert "Enforce workload cost boundary" in WORKFLOW


def test_batch_cost_control_suppresses_every_azure_cost_call_with_evidence() -> None:
    assert "enforce_cost_controls:" in WORKFLOW
    assert WORKFLOW.count("if: inputs.enforce_cost_controls") == 3
    assert "Record batch cost control mode" in WORKFLOW
    assert "cost-control.json" in WORKFLOW
    assert "suppress-for-pipeline-build" in WORKFLOW
    assert "Azure cost and budget calls are suppressed" in WORKFLOW


def test_environment_deployment_cleanup_is_independent_and_retains_evidence() -> None:
    cleanup = WORKFLOW.split("  cleanup-private:", 1)[1]

    assert "client-id: ${{ env.RUNNER_CLEANUP_CLIENT_ID }}" in cleanup
    assert "client-id: ${{ env.ARM_CLIENT_ID }}" not in cleanup
    assert '--private-job-conclusion "$PRIVATE_JOB_CONCLUSION"' in cleanup
    assert '--cleanup-execution-name "$execution"' in cleanup
    assert "cleanup/${{ inputs.environment }}/$GITHUB_RUN_ID/$GITHUB_RUN_ATTEMPT.json" in cleanup
    assert "goal006-private-runner-cleanup-${{ github.run_id }}-${{ github.run_attempt }}" in cleanup
    assert "cleanup-attempt-*.classification.json" in cleanup
    assert "if: always()" in cleanup
    assert "ib/532/wc124-transition-reconciliation" not in WORKFLOW


def test_runner_retry_is_bounded_and_requires_proven_pre_pull_failure() -> None:
    broker = WORKFLOW.split("      - name: Start private signing broker", 1)[1].split(
        "      - name: Retain hosted pre-start evidence", 1
    )[0]
    cleanup = WORKFLOW.split("      - name: Start private cleanup broker", 1)[1].split(
        "      - name: Verify zero active private executions", 1
    )[0]

    assert broker.count("for execution_attempt in 1 2") == 1
    assert cleanup.count("for execution_attempt in 1 2") == 1
    assert "for poll_attempt in $(seq 1 132)" in broker
    assert "for correlation_attempt in $(seq 1 24)" in broker
    assert '--prefix "broker-attempt-${execution_attempt}"' in broker
    assert '--prefix "cleanup-attempt-${execution_attempt}"' in cleanup
    assert "Processing|Running|Waiting)" in broker
    assert "Processing|Running|Waiting)" in cleanup
    assert "broker-child-attempt-1.classification.json" in broker
    assert "cleanup-attempt-1.classification.json" in cleanup
    assert broker.count("'.retry_eligible'") == 3
    assert cleanup.count("'.retry_eligible'") == 1
    assert "broker-runner-before-${execution_attempt}.json" in broker
    assert "broker-runner-delta-${execution_attempt}.json" in broker
    assert "broker-attempt-1.classification.json" in broker
    assert "child_count=$(jq -er '.matches | length'" in broker
    assert "Private broker produced ambiguous child runners" in broker
    assert "Broker failed while child runner is non-terminal" in broker


def test_runner_failure_evidence_is_uploaded_even_when_execution_fails() -> None:
    broker_artifact = WORKFLOW.split("      - name: Retain hosted pre-start evidence", 1)[1].split("  terraform:", 1)[0]
    cleanup_artifact = WORKFLOW.split("      - name: Retain hosted cleanup evidence", 1)[1]

    assert "if: always()" in broker_artifact
    assert "broker-runner-correlation-*.json" in broker_artifact
    assert "broker-child-attempt-*.events.json" in broker_artifact
    assert "if: always()" in cleanup_artifact
    assert "cleanup-attempt-*.events.json" in cleanup_artifact
    assert "cleanup-record.json" in cleanup_artifact


def test_cleanup_verifies_all_private_job_executions_are_terminal() -> None:
    verification = WORKFLOW.split("      - name: Verify zero active private executions", 1)[1].split(
        "      - name: Retain hosted cleanup evidence", 1
    )[0]

    assert '"$RUNNER_JOB" "$RUNNER_BROKER_JOB" "$RUNNER_CLEANUP_BROKER_JOB"' in verification


def test_demo_deployment_binds_broker_and_cleanup_to_authorized_control_sha() -> None:
    assert WORKFLOW.count("ref: ${{ inputs.control_sha }}") >= 2
    assert "test '${{ inputs.release_sha }}' = \"$latest_main_sha\"" in WORKFLOW
    assert "test \"$GITHUB_SHA\" = '${{ inputs.control_sha }}'" in WORKFLOW
    assert "ib/532" not in WORKFLOW


def test_deployment_workflows_pin_every_third_party_action_to_a_commit() -> None:
    import re

    pinned = re.compile(r"^\s*-?\s*uses:\s+\S+@[0-9a-f]{40}\s+# \S", re.MULTILINE)
    for name in ("deploy.yaml", "environment-deployment.yaml", "private-runner-image.yaml"):
        text = (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
        for line in text.splitlines():
            stripped = line.strip()
            if not stripped.startswith(("uses:", "- uses:")) or "uses: ./" in stripped:
                continue
            assert pinned.match(line), f"{name}: unpinned action: {stripped}"


def test_workflows_carry_no_log_masked_literals() -> None:
    # PR 522 committed a log-masked "Authorization: ******" header, which fails the main-freshness
    # check of every application activation; masked text must never be pasted back into a workflow.
    for path in sorted((ROOT / ".github/workflows").glob("*.y*ml")):
        assert "******" not in path.read_text(encoding="utf-8"), path.name
    freshness = WORKFLOW.split("latest_main_sha=$(curl --fail --silent --show-error \\", 1)[1].split(
        "| jq -er '.object.sha')", 1
    )[0]
    assert '--header "Authorization: Bearer $GH_TOKEN" \\' in freshness


def test_foundation_output_consumers_on_always_paths_require_resolved_foundation() -> None:
    # Database transition state resolves before "Resolve foundation outputs"; an earlier failure
    # would otherwise run these steps with empty Azure IDs. "Ensure zero WC-124 database
    # authority on terminal path" reads Terraform state directly and still covers that case.
    steps = yaml.safe_load(WORKFLOW)["jobs"]["terraform"]["steps"]
    by_name = {step.get("name"): step for step in steps}
    for name in (
        "Finalize WC-124 PostgreSQL authority handoff",
        "Remove WC-124 Entra bootstrap authority",
        "Delete WC-124 database provisioner",
    ):
        condition = str(by_name[name]["if"])
        assert "always()" in condition, name
        assert "steps.foundation.outcome == 'success'" in condition, name
    terminal = by_name["Ensure zero WC-124 database authority on terminal path"]
    assert "steps.foundation" not in str(terminal["if"]) + str(terminal.get("env", ""))
    assert "terraform output -raw deployment_client_id" in terminal["run"]
