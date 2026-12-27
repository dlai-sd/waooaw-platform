#!/usr/bin/env bash
# Parity preflight: the gates CI runs that the static preflight and the seven prechecks do not, run locally, in parallel, to the end.
#
#   scripts/preflight_parity.sh [BASE]        (BASE defaults to origin/main)
#
# Why it exists: on a large branch the same defect classes were found one gate at a time, each costing a full PR preparation (15 min) and a CI run (9 min):
# mypy strict on a service, the OpenAPI "every route declares 403" rule, a strict .NET build (warnings as errors), the web gate (tsc, eslint, jest and coverage).
# This script selects the gates by the files you changed, runs them concurrently, and prints EVERY failure at once with its log tail, so one fix round clears them all.
# It uses the same commands the CI gates use (scripts/validation_control/*). Docker only; nothing is written to the repository.
# CodeQL, container builds, deployment and hosted checks cannot run here and stay in CI.
set -uo pipefail

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
BASE="${1:-origin/main}"
JOBS="${PARITY_JOBS:-3}"
OUT="${PARITY_OUT:-/tmp/parity}"
mkdir -p "$OUT"
rm -f "$OUT"/*.log "$OUT"/*.status

changed="$( { git diff --name-only --diff-filter=ACMR "$BASE"...HEAD; git diff --name-only --diff-filter=ACMR HEAD; git ls-files -o --exclude-standard; } | sort -u )"
[ -n "$changed" ] || { echo "No changed files against $BASE."; exit 0; }
has() { printf '%s\n' "$changed" | grep -Eq "$1"; }

local_image() { docker images --format '{{.Repository}}:{{.Tag}}' | grep "$1" | head -1; }
PY_IMAGE="${WAOOAW_PREFLIGHT_PYTHON_IMAGE:-waooaw-platform-test-runner-full:local}"
TS_IMAGE="$(local_image validation-runner-typescript)"
DN_IMAGE="$(local_image validation-runner-dotnet)"
RUN=(docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp)

declare -a names cmds
add() { names+=("$1"); cmds+=("$2"); }

if has '^(src/professional-runtime|tests/professional-runtime)/'; then
  add "mypy-professional-runtime" "${RUN[*]} -v $ROOT:/workspace -w /workspace $PY_IMAGE sh scripts/validation_control/run_python_quality_gate.sh src/professional-runtime /workspace/src/professional-runtime"
fi
if has '^(src/ai-runtime|src/trust-layer|tests/ai-runtime|tests/trust-layer)/'; then
  add "mypy-ai-runtime" "${RUN[*]} -v $ROOT:/workspace -w /workspace $PY_IMAGE sh scripts/validation_control/run_python_quality_gate.sh src/ai-runtime /workspace/src/ai-runtime:/workspace/src/trust-layer"
fi
if has '^architecture/reference/api-specs/|^src/business-platform/Controllers/'; then
  add "spec-lint-forbidden-responses" "${RUN[*]} -v $ROOT:/workspace:ro -w /workspace $PY_IMAGE python scripts/validation_control/customer_forbidden_responses.py --spec architecture/reference/api-specs/business-platform.openapi.yaml"
  for spec in business-platform professional-runtime; do
    add "spec-lint-openapi-$spec" "docker run --rm --user 1000:1000 -v $ROOT:/workspace:ro -w /workspace openapitools/openapi-generator-cli:v7.17.0 validate -i architecture/reference/api-specs/$spec.openapi.yaml"
  done
fi
if has '^(src/business-platform|tests/business-platform\.Tests)/' && [ -n "$DN_IMAGE" ]; then
  add "dotnet-strict-build" "${RUN[*]} -e DOTNET_CLI_HOME=/tmp -v $ROOT:/workspace -w /workspace $DN_IMAGE dotnet build tests/business-platform.Tests/business-platform.Tests.csproj -warnaserror --artifacts-path /tmp/artifacts/bp"
fi
if has '^web/' && [ -n "$TS_IMAGE" ]; then
  # Same checks and the same coverage thresholds as scripts/validation_control/run_web_test_gate.sh, with jest on parallel workers instead of --runInBand
  # (the gate script is frozen in validation/authoritative-gate-baseline.yaml and stays unchanged; measured 65 s against 307 s on 8 cores).
  cat >"$OUT/web-gate.sh" <<'WEB'
cp -a /workspace/web /tmp/web && rm -rf /tmp/web/node_modules && ln -s /opt/waooaw-web/node_modules /tmp/web/node_modules && cd /tmp/web \
  && tsc --noEmit --incremental false && eslint . --max-warnings 0 \
  && jest --coverage --coverageDirectory=/tmp/cov --coverageThreshold='{"global":{"lines":90,"branches":80,"functions":90,"statements":90}}'
WEB
  add "web-gate" "${RUN[*]} -v $ROOT:/workspace:ro -v $OUT/web-gate.sh:/tmp/web-gate.sh:ro $TS_IMAGE sh /tmp/web-gate.sh"
fi
add "static-preflight" "scripts/preflight_changed.sh $BASE"
if has '^(architecture/reference/api-specs/|work-contracts/|validation/|scripts/validation_control/|scripts/image_promotion\.sh|\.github/)'; then
  # the digest-bound contracts that a hosted-only run used to be the first to check (for example the WC-123 manifest pins the sha256 of the OpenAPI specs)
  # run in a copy without .git, as the hosted validation runner sees the sources (a test that shells out to git passes locally and fails there)
  add "pipeline-contracts" "${RUN[*]} -e PYTHONDONTWRITEBYTECODE=1 -v $ROOT:/src:ro $PY_IMAGE sh -c 'cp -r /src /tmp/ws && rm -rf /tmp/ws/.git && cd /tmp/ws && pytest -q -p no:cacheprovider tests/pipeline/test_wc123_impact_manifest.py tests/validation_control/test_catalog_contract.py tests/validation_control/test_qualification_change_scope.py tests/validation_control/test_image_promotion.py && python scripts/validation_control/gate_equivalence.py --repository /tmp/ws --baseline validation/authoritative-gate-baseline.yaml'"
fi
if has '^\.github/workflows/'; then
  workflows="$(printf '%s\n' "$changed" | grep -E '^\.github/workflows/.*\.ya?ml$' | tr '\n' ' ')"
  add "actionlint" "docker run --rm -v $ROOT:/repo:ro -w /repo rhysd/actionlint:latest $workflows"
fi
if has '^(\.github/|scripts/|infrastructure/|tests/pipeline/|validation/|work-contracts/|architecture/reference/api-specs/)'; then
  # The hosted WC-124 gate: the pipeline contract tests, selected from ci.yaml itself so there is one source of truth (these pin workflow and script shapes
  # that a hosted-only run used to be the first to check), plus the packaging test. Run through compose exactly as the workflow does.
  wc124_tests="$(sed -n '/PST authority, topology, runner, lifecycle, security, and rollback gates/,/PST-SEC-EVIDENCE-01/p' .github/workflows/ci.yaml | grep -o 'tests/[A-Za-z0-9_/.-]*\.py' | grep -v 'tests/billing-engine' | tr '\n' ' ')"
  add "wc124-pipeline-gate" "docker compose --profile test-python run --rm -e PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 --pull never test-runner-python sh -lc 'pytest -p pytest_asyncio.plugin -p _hypothesis_pytestplugin -o asyncio_default_fixture_loop_scope=function -q -p no:cacheprovider $wc124_tests tests/pipeline/test_goal006_six_member_packaging.py'"
fi

echo "Parity preflight against $BASE: ${#names[@]} gate(s), $JOBS at a time, logs in $OUT"
started="$(date +%s)"
run_one() {
  local name="$1" cmd="$2" t0 t1 code
  t0="$(date +%s)"
  bash -c "$cmd" >"$OUT/$name.log" 2>&1
  code=$?
  t1="$(date +%s)"
  printf '%s %s %s\n' "$code" "$((t1 - t0))" "$name" >"$OUT/$name.status"
}
for i in "${!names[@]}"; do
  while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do wait -n; done
  run_one "${names[$i]}" "${cmds[$i]}" &
done
wait

failed=0
printf '\n%-34s %-6s %s\n' "gate" "result" "seconds"
for status in "$OUT"/*.status; do
  read -r code seconds name <"$status"
  if [ "$code" = 0 ]; then result=PASS; else result=FAIL; failed=$((failed + 1)); fi
  printf '%-34s %-6s %s\n' "$name" "$result" "$seconds"
done
echo "wall time: $(($(date +%s) - started)) s"
if [ "$failed" -gt 0 ]; then
  for status in "$OUT"/*.status; do
    read -r code _ name <"$status"
    [ "$code" = 0 ] && continue
    printf '\n--- %s (last 25 lines of %s/%s.log)\n' "$name" "$OUT" "$name"
    tail -25 "$OUT/$name.log"
  done
  printf '\nParity preflight failed: %s gate(s). Fix them all, then run it once more.\n' "$failed" >&2
  exit 1
fi
echo "Parity preflight passed: CI-only gates that can run locally are green."
