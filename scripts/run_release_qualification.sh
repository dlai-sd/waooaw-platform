#!/bin/sh
# Constitutional basis: C-023, C-059, C-065, C-076, C-080

set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

scope_environment=$(mktemp)
trap 'rm -f "$scope_environment"' EXIT INT TERM
python scripts/validation_control/qualification_change_scope.py \
  --gate release-qualification \
  --changed-files "${WAOOAW_HOST_CHANGED_FILES_FILE:-${WAOOAW_CHANGED_FILES_FILE:-}}" > "$scope_environment"
. "$scope_environment"

if test "$RELEASE_RUN_TESTS" = false \
  && test "$RELEASE_RUN_POSTGRES" = false \
  && test "$RELEASE_RUN_DEMO_DATA" = false \
  && test "$RELEASE_RUN_SIMULATOR" = false \
  && test "$RELEASE_RUN_AZURE" = false; then
  echo 'Promotion rehearsal not applicable: no promotion-policy, data, or deployment inputs changed.'
  exit 0
fi

goal006_evidence_dir=
if test "$RELEASE_RUN_AZURE" = true; then
  goal006_evidence_dir=${GOAL006_EVIDENCE_DIR:-${WAOOAW_VALIDATION_OUTPUT_DIRECTORY:-test-results}/goal006-local-azure-runtime}
  mkdir -p "$goal006_evidence_dir"
fi

if test "$RELEASE_RUN_TESTS" = true \
  || test "$RELEASE_RUN_POSTGRES" = true \
  || test "$RELEASE_RUN_SIMULATOR" = true \
  || test "$RELEASE_RUN_AZURE" = true; then
  if [ -n "${WAOOAW_RUNNER_FULL_IMAGE:-}" ]; then
    WAOOAW_TEST_RUNNER_IMAGE_ID=$(docker image inspect "$WAOOAW_RUNNER_FULL_IMAGE" --format '{{.Id}}')
  elif [ -z "${WAOOAW_TEST_RUNNER_IMAGE_ID:-}" ]; then
    scripts/validation_control/run_docker_build.sh docker compose build test-runner
    WAOOAW_TEST_RUNNER_IMAGE_ID=$(scripts/runner_image_id.sh test test-runner)
  fi
  scripts/verify_runner_image.sh test test-runner "$WAOOAW_TEST_RUNNER_IMAGE_ID"
fi

tests_pid=
postgres_pid=
trial_chain_pid=
demo_data_pid=
simulator_pid=
azure_pid=

run_release_lane() {
  lane=$1
  shift
  started=$(date +%s)
  echo "[release-qualification] lane=$lane event=STARTED"
  if "$@"; then
    lane_status=0
  else
    lane_status=$?
  fi
  echo "[release-qualification] lane=$lane event=COMPLETED status=$lane_status duration_seconds=$(($(date +%s) - started))"
  return "$lane_status"
}

if test "$RELEASE_RUN_TESTS" = true || test "$RELEASE_RUN_AZURE" = true; then
  run_release_lane preflight docker compose run --rm test-runner pytest -q \
    tests/pipeline/test_goal006_live_inventory.py \
    tests/pipeline/test_goal006_terraform_foundations.py \
    tests/pipeline/test_goal006_azure_resource_names.py \
    tests/pipeline/test_goal006_wid_gate.py \
    tests/constitutional/test_wid_issuer.py \
    tests/pipeline/test_verify_web_provider_start.py -rA
fi

if test "$RELEASE_RUN_TESTS" = true; then
  run_release_lane tests docker compose run --rm test-runner pytest -q \
    tests/test_wc012_dry_run.py \
    tests/pipeline/test_goal006_data_recovery.py \
    tests/pipeline/test_goal006_qualification.py \
    tests/pipeline/test_goal006_release_manifest.py \
    tests/pipeline/test_goal006_release_simulator.py \
    tests/pipeline/test_goal006_image_home.py \
    tests/pipeline/test_goal006_runner_image_source.py \
    tests/pipeline/test_goal006_keycloak_realm_refresh.py \
    tests/pipeline/test_goal006_az_extensions.py \
    tests/pipeline/test_wc132_demo_reset_recovery.py \
    tests/pipeline/test_goal006_six_member_packaging.py \
    tests/pipeline/test_goal006_deployment_inputs.py \
    tests/pipeline/test_wc120_whatsapp_activation.py \
    tests/pipeline/test_wc134_demo_whatsapp_autopilot.py \
    tests/validation_control/test_wc120_evidence.py \
    tests/pipeline/test_auth_preview.py \
    tests/pipeline/test_prepare_pr_body.py \
    tests/pipeline/test_pre_push_binding_hook.py \
    tests/pipeline/test_wc123_impact_manifest.py \
    tests/pipeline/test_wc123_session_readiness.py \
    tests/pipeline/test_wc124_db_provisioner.py \
    tests/pipeline/test_wc143_database_chain_record.py \
    tests/pipeline/test_wc177_database_update.py \
    tests/contract/test_agent_admission_schema.py \
    tests/contract/test_wc120_contract_and_recovery.py \
    tests/pipeline/test_billing_ce_validator.py \
    tests/pipeline/test_wc091_environment_readiness.py -rA &
  tests_pid=$!
fi
if test "$RELEASE_RUN_POSTGRES" = true; then
  run_release_lane postgres scripts/test-wc059-postgres.sh &
  postgres_pid=$!
  run_release_lane trial-chain bash scripts/test-wc179-trial-chain-postgres.sh &
  trial_chain_pid=$!
  run_release_lane database-update bash scripts/wc177_database_update_local.sh &
  database_update_pid=$!
fi
if test "$RELEASE_RUN_DEMO_DATA" = true; then
  run_release_lane demo-data bash scripts/run_wc091_demo_data_verification.sh &
  demo_data_pid=$!
fi
if test "$RELEASE_RUN_SIMULATOR" = true; then
  run_release_lane simulator docker compose run --rm test-runner python \
    scripts/goal006_release_simulator.py \
    release/goal006/promotion-policy.json \
    release/goal006/release-manifest.json \
    infrastructure/recovery/phase2/fixtures/valid-recovery-bundle.json &
  simulator_pid=$!
fi
if test "$RELEASE_RUN_AZURE" = true; then
  GOAL006_EVIDENCE_DIR=$goal006_evidence_dir \
    run_release_lane azure bash scripts/run_goal006_local_azure_verification.sh &
  azure_pid=$!
fi

status=0
for lane_pid in "$tests_pid" "$postgres_pid" "$trial_chain_pid" "$database_update_pid" "$demo_data_pid" "$simulator_pid" "$azure_pid"; do
  if test -n "$lane_pid"; then
    wait "$lane_pid" || status=$?
  fi
done
exit "$status"
