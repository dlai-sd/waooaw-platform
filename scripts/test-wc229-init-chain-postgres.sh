#!/usr/bin/env bash
# WC229 and WC230: the commercial and learning migrations exercised on a database built from the WHOLE init chain.
#
# A throwaway PostgreSQL (the image the Compose stack pins) receives every file in infrastructure/postgres/init through the image's own docker-entrypoint-initdb.d chain,
# so the WC-229 and WC-230 migrations run in their real order after everything they depend on. The migration tests then run as the application roles
# (tests/billing-engine/test_wc229_wc230_migrations_postgres.py), and the period cost cap is enforced through the production reserve and settle path
# (tests/billing-engine/test_wc229_period_cost_cap_postgres.py). The container is removed on exit.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

container="wc229-init-chain-$RANDOM-$$"
network="${WAOOAW_DOCKER_NETWORK:-$(docker compose config --format json | jq -er '.networks.default.name')}"
image="$(docker compose config --format json | jq -er '.services.postgres.image')"
password="wc229-$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')"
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
    -e WC229_INIT_CHAIN_URL="postgresql://waooaw:${password}@${container}:5432/waooaw" \
    -e WC134_METER_POSTGRES_ADMIN_URL="postgresql://waooaw:${password}@${container}:5432/waooaw" \
    test-runner pytest tests/billing-engine/test_wc229_wc230_migrations_postgres.py tests/billing-engine/test_wc229_period_cost_cap_postgres.py tests/billing-engine/test_wc230_lifecycle_postgres.py tests/billing-engine/test_wc229_top_up_cap_postgres.py tests/billing-engine/test_wc229_shared_cost_exposure_postgres.py -q
