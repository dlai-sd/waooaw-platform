#!/usr/bin/env bash
# Runs one customer-journey-acceptance journey locally in Docker, mirroring .github/workflows/customer-journey-acceptance.yaml,
# against customers made by scripts/run_demo_synthetic_customer.sh create ... --harness-private DIR.
# az and jq run through scripts/run_demo_synthetic_customer.sh (Azure CLI image, as the calling user); nothing runs from the host.
# usage: [PLAYWRIGHT_ARGS="-g S28a"] run_acceptance_with_synthetic_customers.sh JOURNEY [desktop|mobile]   (env: HARNESS_PRIVATE, WAOOAW_AZURE_CONFIG_DIR, WAOOAW_RUNNER_PYTHON_IMAGE, WAOOAW_RUNNER_TYPESCRIPT_IMAGE)
set -uo pipefail
J=$1; D=${2:-desktop}
REPO=${REPO:-$PWD}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
DOCKER_TOOLS="$HERE/run_demo_synthetic_customer.sh"
export WAOOAW_AZURE_CONFIG_DIR=${WAOOAW_AZURE_CONFIG_DIR:-${AZURE_CONFIG_DIR:?set WAOOAW_AZURE_CONFIG_DIR to the folder that holds the Azure login}}
PY=${WAOOAW_RUNNER_PYTHON_IMAGE:?set WAOOAW_RUNNER_PYTHON_IMAGE}
TS=${WAOOAW_RUNNER_TYPESCRIPT_IMAGE:?set WAOOAW_RUNNER_TYPESCRIPT_IMAGE}
OUT=${OUT_ROOT:-$REPO/test-results/acceptance-local}/$J-$D; PRIVATE=${PRIVATE_ROOT:-/tmp/acceptance-private}/$J-$D
rm -rf "$OUT" "$PRIVATE"; mkdir -p "$OUT" "$PRIVATE"; chmod 0777 "$OUT"; chmod 0700 "$PRIVATE"; cp ${HARNESS_PRIVATE:?set HARNESS_PRIVATE to the directory used with --harness-private}/run-state.json "$PRIVATE/run-state.json"; chmod 600 "$PRIVATE/run-state.json"
U="$(id -u):$(id -g)"
docker run --rm --user "$U" -v "$REPO:/workspace:ro" -v "$OUT:/out" -w /workspace "$PY" python scripts/acceptance_static_gates.py compile --journey "$J" --environment demo --out /out || { echo "COMPILE FAILED"; exit 2; }
set -a; . /workspaces/.codespaces/shared/.env; set +a
: > "$PRIVATE/run.env"; chmod 600 "$PRIVATE/run.env"; : > "$OUT/unreadable-secrets.txt"
VAULT=$("$DOCKER_TOOLS" jq -r .azure.key_vault < "$OUT/profile.json")
"$DOCKER_TOOLS" jq -c '(.secrets + (.pending_secrets // []))[]' < "$OUT/profile.json" | while read -r e; do
  n=$("$DOCKER_TOOLS" jq -r .name <<<"$e"); v=$("$DOCKER_TOOLS" jq -r .env <<<"$e")
  val=$("$DOCKER_TOOLS" az keyvault secret show --vault-name "$VAULT" --name "$n" --query value -o tsv 2>/dev/null || true)
  if [ -n "$val" ]; then printf '%s=%s\n' "$v" "$val" >> "$PRIVATE/run.env"; else echo "$n" >> "$OUT/unreadable-secrets.txt"; fi
done
echo "secrets read: $(wc -l < "$PRIVATE/run.env") unreadable: $(wc -l < "$OUT/unreadable-secrets.txt")"
"$DOCKER_TOOLS" jq -n --arg started "$(date -u +%FT%TZ)" '{services: [], provider_mode_findings: [], synthetic_volume: {customers_created: 0, customers_removed: 0, left_over: []}, started_at: $started}' < /dev/null > "$OUT/run-meta.json"
echo "flags: effective-flags capture skipped locally"; echo '{}' > "$OUT/flags.json"
docker run --rm --user "$U" -v "$REPO:/workspace:ro" -v "$OUT:/out" -w /workspace "$TS" node tests/journey-acceptance/run.ts probe --profile /out/profile.json --out /out; P=$?
echo "probe exit $P"
if [ $P = 0 ]; then
  docker run --rm --user "$U" -v "$REPO:/workspace:ro" -v "$OUT:/out" -v "$PRIVATE:/private" --env-file "$PRIVATE/run.env" -e ACCEPTANCE_OUT=/out -e ACCEPTANCE_PRIVATE=/private -e ACCEPTANCE_JOURNEY="$J" -e ACCEPTANCE_DEVICE="$D" -e PLAYWRIGHT_ARGS="${PLAYWRIGHT_ARGS:-}" -e HOME=/tmp -w /workspace "$TS" sh -c 'rm -rf /tmp/ja && cp -a /workspace/tests/journey-acceptance /tmp/ja && ln -s /opt/waooaw-web/node_modules /tmp/ja/node_modules && cd /tmp/ja && playwright test -c playwright.config.ts $PLAYWRIGHT_ARGS'
  echo "journey exit $?"
  echo "cleanup skipped (customers are removed with scripts/run_demo_synthetic_customer.sh delete)"
fi
docker run --rm --user "$U" -v "$REPO:/workspace:ro" -v "$OUT:/out" -v "$PRIVATE:/private" -w /workspace "$TS" node tests/journey-acceptance/run.ts finalize --plan /out/plan.json --profile /out/profile.json --out /out --private-dir /private --commit "$(git -C $REPO rev-parse HEAD)" --device "$D"
echo "finalize exit $?"
# Keep the run values (such as "already linked") for the next invocation on the same customers.
cp "$PRIVATE/run-state.json" "$HARNESS_PRIVATE/run-state.json" 2>/dev/null || true
rm -rf "$PRIVATE"
echo "DONE $J $D"
