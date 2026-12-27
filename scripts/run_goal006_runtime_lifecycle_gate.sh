#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "usage: $0 <evidence-json>" >&2
  exit 2
}

test "$#" = 1 || usage
EVIDENCE_JSON=$1
REPO_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
PYTHON_IMAGE="python@sha256:b64631e04e4920160c50fbe8d8df828f7f35f06f425cb44aa09bca53e708a35a"
CURL_IMAGE="curlimages/curl@sha256:94e9e444bcba979c2ea12e27ae39bee4cd10bc7041a472c4727a558e213744e6"
TEMPORAL_IMAGE="temporalio/auto-setup@sha256:98cdb6b5e02d64cb933864a9ba91cb66065eb320623a0dafdf44beba535bca88"
POSTGRES_IMAGE="postgres@sha256:cf78e76683b9ca8c5733cbbdce6c9262b45b6767934dd0a95e671f9a0fc20685"
TRIVY_IMAGE="aquasec/trivy@sha256:7cced7cae583819fc7806d4cbc0dbbc7cad18b99f7d3e235192e6da8c091045c"
NETWORK="goal006-runtime-lifecycle-$$"
RUNTIME="goal006-professional-runtime-$$"
CE_HEALTH="goal006-ce-health-$$"
POSTGRES="goal006-temporal-postgres-$$"
TEMPORAL="goal006-temporal-$$"
RUNTIME_IMAGE="goal006-professional-runtime-lifecycle:$(git -C "$REPO_ROOT" rev-parse --short=12 HEAD)"
WORK_DIR=$(mktemp -d)
WORKLOAD_CREDENTIALS="$(dirname "$EVIDENCE_JSON")/.goal006-runtime-workload-identity-$$"

cleanup() {
  docker rm -f "$RUNTIME" "$CE_HEALTH" "$TEMPORAL" "$POSTGRES" >/dev/null 2>&1 || true
  docker network rm "$NETWORK" >/dev/null 2>&1 || true
  rm -rf "$WORKLOAD_CREDENTIALS"
  rm -rf "$WORK_DIR"
}
trap cleanup EXIT

mkdir -p "$(dirname "$EVIDENCE_JSON")"
rm -f -- "$EVIDENCE_JSON"
rm -rf "$WORKLOAD_CREDENTIALS"
python "$REPO_ROOT/scripts/bootstrap_workload_identity.py" \
  --registry "$REPO_ROOT/infrastructure/workload-identity/registry.yaml" \
  --environment ci \
  --output "$WORKLOAD_CREDENTIALS"
docker network create "$NETWORK" >/dev/null
"$REPO_ROOT/scripts/validation_control/run_docker_build.sh" \
  docker build --quiet --build-arg "SECURITY_REFRESH=${WAOOAW_IMAGE_REFRESH_EPOCH:-daily}-$(date -u +%Y%m%d)" \
  -t "$RUNTIME_IMAGE" -f "$REPO_ROOT/src/professional-runtime/Dockerfile" "$REPO_ROOT" >/dev/null
docker run --rm \
  -v /var/run/docker.sock:/var/run/docker.sock \
  "$TRIVY_IMAGE" image --scanners vuln --severity HIGH,CRITICAL \
  --ignore-unfixed --exit-code 1 --format json "$RUNTIME_IMAGE" > "$WORK_DIR/runtime-scan.json" || {
    scan_status=$?
    cat "$WORK_DIR/runtime-scan.json" >&2
    exit "$scan_status"
  }
RUNTIME_IMAGE_ID=$(docker image inspect "$RUNTIME_IMAGE" --format '{{.Id}}')
docker run -d --rm \
  --name "$CE_HEALTH" \
  --network "$NETWORK" \
  --network-alias ce-health \
  -v "$REPO_ROOT/tests/fixtures/grpc_health_server.py:/tmp/grpc_health_server.py:ro" \
  "$RUNTIME_IMAGE" python /tmp/grpc_health_server.py >/dev/null
docker run -d --rm \
  --name "$RUNTIME" \
  --user "$(id -u):$(id -g)" \
  --network "$NETWORK" \
  --network-alias professional-runtime \
  -v "$WORKLOAD_CREDENTIALS:/run/waooaw/workload-identity:ro" \
  -e BP_SERVICE_JWT_SECRET=goal006-local-lifecycle-secret \
  -e CONSTITUTIONAL_ENGINE_ADDRESS=ce-health:5002 \
  -e TEMPORAL_ADDRESS=temporal:7233 \
  -e TEMPORAL_NAMESPACE=default \
  -e TEMPORAL_STARTUP_ATTEMPTS=90 \
  -e TEMPORAL_STARTUP_INTERVAL_SECONDS=2 \
  -e WAOOAW_WORKLOAD_CREDENTIALS=/run/waooaw/workload-identity \
  "$RUNTIME_IMAGE" >/dev/null

initial_status=""
initial_body=""
for attempt in $(seq 1 30); do
  initial_status=$(docker run --rm --network "$NETWORK" "$CURL_IMAGE" \
    --silent --output /tmp/health.json --write-out '%{http_code}' \
    http://professional-runtime:5003/health || true)
  if test "$initial_status" = 503; then
    initial_body=$(docker run --rm --network "$NETWORK" "$CURL_IMAGE" \
      --silent http://professional-runtime:5003/health)
    # The first health call opens the gRPC channel to the CE fixture and can miss its short timeout.
    if test "$(jq -r '.constitutionalEngineReachable' <<< "$initial_body")" = true; then
      break
    fi
  fi
  sleep 1
done
test "$initial_status" = 503
test "$(jq -r '.temporalConnected' <<< "$initial_body")" = false

docker run -d --rm \
  --name "$POSTGRES" \
  --network "$NETWORK" \
  --network-alias postgres \
  --network-alias temporal \
  -e POSTGRES_DB=temporal \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_HOST_AUTH_METHOD=trust \
  "$POSTGRES_IMAGE" >/dev/null
for attempt in $(seq 1 30); do
  if docker run --rm --network "$NETWORK" "$POSTGRES_IMAGE" \
    pg_isready -h postgres -U postgres -d temporal >/dev/null 2>&1; then
    break
  fi
  test "$attempt" != 30
  sleep 1
done
start_temporal() {
  docker run -d --rm \
    --name "$TEMPORAL" \
    --network "container:$POSTGRES" \
    -e DB=postgres12 \
    -e DB_PORT=5432 \
    -e POSTGRES_USER=postgres \
    -e POSTGRES_PWD=unused \
    -e POSTGRES_SEEDS=localhost \
    "$TEMPORAL_IMAGE" >/dev/null
}

start_temporal

ready_status=""
ready_body=""
for attempt in $(seq 1 90); do
  ready_status=$(docker run --rm --network "$NETWORK" "$CURL_IMAGE" \
    --silent --output /dev/null --write-out '%{http_code}' \
    http://professional-runtime:5003/health || true)
  if test "$ready_status" = 200; then
    ready_body=$(docker run --rm --network "$NETWORK" "$CURL_IMAGE" \
      --silent http://professional-runtime:5003/health)
    break
  fi
  sleep 1
done
if test "$ready_status" != 200; then
  docker logs "$RUNTIME" >&2
  docker logs "$TEMPORAL" >&2
  exit 1
fi
test "$(jq -r '.temporalConnected' <<< "$ready_body")" = true

docker rm -f "$TEMPORAL" >/dev/null
interrupted_status=""
interrupted_body=""
for attempt in $(seq 1 30); do
  interrupted_status=$(docker run --rm --network "$NETWORK" "$CURL_IMAGE" \
    --silent --output /dev/null --write-out '%{http_code}' \
    http://professional-runtime:5003/health || true)
  if test "$interrupted_status" = 503; then
    interrupted_body=$(docker run --rm --network "$NETWORK" "$CURL_IMAGE" \
      --silent http://professional-runtime:5003/health)
    break
  fi
  sleep 1
done
test "$interrupted_status" = 503
test "$(jq -r '.temporalConnected' <<< "$interrupted_body")" = false

start_temporal
restart_status=""
restart_body=""
for attempt in $(seq 1 90); do
  restart_status=$(docker run --rm --network "$NETWORK" "$CURL_IMAGE" \
    --silent --output /dev/null --write-out '%{http_code}' \
    http://professional-runtime:5003/health || true)
  if test "$restart_status" = 200; then
    restart_body=$(docker run --rm --network "$NETWORK" "$CURL_IMAGE" \
      --silent http://professional-runtime:5003/health)
    break
  fi
  sleep 1
done
if test "$restart_status" != 200; then
  docker logs "$RUNTIME" >&2
  docker logs "$TEMPORAL" >&2
  exit 1
fi
test "$(jq -r '.temporalConnected' <<< "$restart_body")" = true
docker logs "$RUNTIME" > "$WORK_DIR/professional-runtime.log" 2>&1

jq -n \
  --arg schema "waooaw.goal006-runtime-lifecycle/v1" \
  --arg commit_sha "$(git -C "$REPO_ROOT" rev-parse HEAD)" \
  --arg runtime_image "$RUNTIME_IMAGE" \
  --arg runtime_image_id "$RUNTIME_IMAGE_ID" \
  --arg scanner_image "$TRIVY_IMAGE" \
  --arg scan_sha256 "$(sha256sum "$WORK_DIR/runtime-scan.json" | cut -d' ' -f1)" \
  --arg temporal_image "$TEMPORAL_IMAGE" \
  --arg postgres_image "$POSTGRES_IMAGE" \
  --argjson initial_health "$initial_body" \
  --argjson recovered_health "$ready_body" \
  --argjson interrupted_health "$interrupted_body" \
  --argjson restart_recovered_health "$restart_body" \
  --arg log_sha256 "$(sha256sum "$WORK_DIR/professional-runtime.log" | cut -d' ' -f1)" \
  '{
    schema: $schema,
    passed: true,
    commit_sha: $commit_sha,
    runtime_image: $runtime_image,
    runtime_image_id: $runtime_image_id,
    image_scan: {
      passed: true,
      scanner_image: $scanner_image,
      policy: "fixable-high-critical",
      report_sha256: $scan_sha256
    },
    temporal_image: $temporal_image,
    postgres_image: $postgres_image,
    initial_http_status: 503,
    initial_health: $initial_health,
    recovered_http_status: 200,
    recovered_health: $recovered_health,
    interrupted_http_status: 503,
    interrupted_health: $interrupted_health,
    restart_recovered_http_status: 200,
    restart_recovered_health: $restart_recovered_health,
    professional_runtime_log_sha256: $log_sha256
  }' > "$EVIDENCE_JSON"

echo "GOAL-006 real-container runtime lifecycle gate passed: 503 -> 200 -> 503 -> 200"