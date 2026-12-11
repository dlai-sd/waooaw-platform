#!/usr/bin/env bash
# WC179-R018: start a Trial end to end against a database built from the REAL init files.
#
# A throwaway PostgreSQL (the image the Compose stack pins) receives every file in infrastructure/postgres/init through
# the image's own docker-entrypoint-initdb.d chain, exactly as the local stack builds its database. The billing engine's
# /trial/start router and service then run as the real billing_runtime login with the row security migration 60 forced
# (tests/billing-engine/test_wc179_trial_chain_postgres.py). The container is removed on exit.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

container="wc179-trial-chain-$RANDOM-$$"
network="${WAOOAW_DOCKER_NETWORK:-$(docker compose config --format json | jq -er '.networks.default.name')}"
image="$(docker compose config --format json | jq -er '.services.postgres.image')"
password="wc179-$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')"
cleanup() { docker rm -f "$container" >/dev/null 2>&1 || true; }
trap cleanup EXIT

docker create --name "$container" --network "$network" \
    -e POSTGRES_USER=waooaw -e POSTGRES_PASSWORD="$password" -e POSTGRES_DB=waooaw "$image" >/dev/null
docker cp "$ROOT/infrastructure/postgres/init/." "$container:/docker-entrypoint-initdb.d/"
docker start "$container" >/dev/null

ready=false
for _ in $(seq 1 240); do
    if [ "$(docker inspect -f '{{.State.Running}}' "$container")" != "true" ]; then
        docker logs --tail 60 "$container" >&2 || true
        echo "The init chain stopped the database container before it was ready." >&2
        exit 1
    fi
    # The entrypoint runs the init files on a temporary server; PID 1 owns the data directory only once it is final.
    if docker exec "$container" sh -c 'test "$(head -n 1 /var/lib/postgresql/data/postmaster.pid 2>/dev/null)" = 1 && pg_isready -q -U waooaw -d waooaw'; then
        ready=true
        break
    fi
    sleep 2
done
if [ "$ready" != true ]; then
    docker logs --tail 60 "$container" >&2 || true
    echo "The database built from infrastructure/postgres/init did not become ready." >&2
    exit 1
fi

docker compose run --rm --no-deps \
    -e WC179_TRIAL_CHAIN_DATABASE_URL="postgresql://waooaw:${password}@${container}:5432/waooaw" \
    -e WC179_TRIAL_CHAIN_REQUIRED=1 \
    test-runner pytest tests/billing-engine/test_wc179_trial_chain_postgres.py tests/billing-engine/test_wc183_hire_publish_chain_postgres.py tests/billing-engine/test_wc186_hire_chain_postgres.py -q

# WC180-R011: the Professional Runtime's execution state, as the real pr_runtime login, in its own pytest process
# because the Billing and Professional Runtime test packages each load a module named relationship_workspace.
docker compose run --rm --no-deps \
    -e WC180_EXECUTION_STATE_DATABASE_URL="postgresql://waooaw:${password}@${container}:5432/waooaw" \
    -e WC180_EXECUTION_STATE_REQUIRED=1 \
    test-runner pytest tests/professional-runtime/test_wc180_execution_state_postgres.py -q

# WC216-R037, R044: the scheduler's booking record, as the same real pr_runtime login, in its own pytest process.
docker compose run --rm --no-deps \
    -e WC216_SCHEDULE_DATABASE_URL="postgresql://waooaw:${password}@${container}:5432/waooaw" \
    -e WC216_SCHEDULE_REQUIRED=1 \
    test-runner pytest tests/professional-runtime/test_wc216_booking_store_postgres.py -q
