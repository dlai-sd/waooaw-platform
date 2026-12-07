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
FAST=${FAST:-0}   # FAST=1 keeps earlier results, sessions and secrets between runs on the same customers and skips the compile, probe and finalize steps
[ "$FAST" = 1 ] || rm -rf "$OUT" "$PRIVATE"; mkdir -p "$OUT" "$PRIVATE"; chmod 0777 "$OUT"; chmod 0700 "$PRIVATE"; cp ${HARNESS_PRIVATE:?set HARNESS_PRIVATE to the directory used with --harness-private}/run-state.json "$PRIVATE/run-state.json"; chmod 600 "$PRIVATE/run-state.json"
[ "$FAST" = 1 ] && cp "$HARNESS_PRIVATE"/session-*.json "$PRIVATE/" 2>/dev/null
U="$(id -u):$(id -g)"
# The compiled plan is reused while the plan sources are unchanged.
STAMP=$(find "$REPO/validation/acceptance" "$REPO/scripts/acceptance_static_gates.py" -type f | sort | xargs sha256sum | sha256sum | cut -c1-16)
if [ "$FAST" = 1 ] && [ -f "$OUT/plan.json" ] && [ "$(cat "$OUT/.compile-stamp" 2>/dev/null)" = "$STAMP" ]; then
  echo "compile reused"
else
  docker run --rm --user "$U" -v "$REPO:/workspace:ro" -v "$OUT:/out" -w /workspace "$PY" python scripts/acceptance_static_gates.py compile --journey "$J" --environment demo --out /out || { echo "COMPILE FAILED"; exit 2; }
  echo "$STAMP" > "$OUT/.compile-stamp"
fi
set -a; . /workspaces/.codespaces/shared/.env; set +a
: > "$PRIVATE/run.env"; chmod 600 "$PRIVATE/run.env"; : > "$OUT/unreadable-secrets.txt"
VAULT=$("$DOCKER_TOOLS" jq -r .azure.key_vault < "$OUT/profile.json")
CACHE="$HARNESS_PRIVATE/secrets-cache"
if [ "$FAST" = 1 ] && [ -f "$CACHE/run.env" ] && [ -n "$(find "$CACHE/run.env" -mmin -30 2>/dev/null)" ]; then
  cp "$CACHE/run.env" "$PRIVATE/run.env"; cp "$CACHE/unreadable-secrets.txt" "$OUT/unreadable-secrets.txt"
else
  # One jq call lists the secrets; the vault reads run in parallel, one file each, then join in profile order.
  SECRETS=$(mktemp -d); chmod 700 "$SECRETS"
  "$DOCKER_TOOLS" jq -r '(.secrets + (.pending_secrets // []))[] | [.name, .env] | @tsv' < "$OUT/profile.json" > "$SECRETS/list"
  i=0
  while IFS=$'\t' read -r n v; do
    i=$((i+1))
    ( val=$("$DOCKER_TOOLS" az keyvault secret show --vault-name "$VAULT" --name "$n" --query value -o tsv 2>/dev/null || true)
      if [ -n "$val" ]; then printf '%s=%s\n' "$v" "$val" > "$SECRETS/$i.ok"; else echo "$n" > "$SECRETS/$i.missing"; fi ) &
    [ $((i % 8)) = 0 ] && wait
  done < "$SECRETS/list"
  wait
  for f in $(ls "$SECRETS" | grep '\.ok$' | sort -n); do cat "$SECRETS/$f" >> "$PRIVATE/run.env"; done
  for f in $(ls "$SECRETS" | grep '\.missing$' | sort -n); do cat "$SECRETS/$f" >> "$OUT/unreadable-secrets.txt"; done
  rm -rf "$SECRETS"
  if [ "$FAST" = 1 ]; then
    mkdir -p "$CACHE"; chmod 700 "$CACHE"; cp "$PRIVATE/run.env" "$CACHE/run.env"; cp "$OUT/unreadable-secrets.txt" "$CACHE/unreadable-secrets.txt"; chmod 600 "$CACHE"/*
  fi
fi
echo "secrets read: $(wc -l < "$PRIVATE/run.env") unreadable: $(wc -l < "$OUT/unreadable-secrets.txt")"
"$DOCKER_TOOLS" jq -n --arg started "$(date -u +%FT%TZ)" '{services: [], provider_mode_findings: [], synthetic_volume: {customers_created: 0, customers_removed: 0, left_over: []}, started_at: $started}' < /dev/null > "$OUT/run-meta.json"
echo "flags: effective-flags capture skipped locally"; echo '{}' > "$OUT/flags.json"
if [ "$FAST" = 1 ]; then P=0; echo "probe skipped"; else
docker run --rm --user "$U" -v "$REPO:/workspace:ro" -v "$OUT:/out" -w /workspace "$TS" node tests/journey-acceptance/run.ts probe --profile /out/profile.json --out /out; P=$?
fi
echo "probe exit $P"
if [ $P = 0 ]; then
  docker run --rm --user "$U" -v "$REPO:/workspace:ro" -v "$OUT:/out" -v "$PRIVATE:/private" --env-file "$PRIVATE/run.env" -e ACCEPTANCE_OUT=/out -e ACCEPTANCE_PRIVATE=/private -e ACCEPTANCE_JOURNEY="$J" -e ACCEPTANCE_DEVICE="$D" -e PLAYWRIGHT_ARGS="${PLAYWRIGHT_ARGS:-}" -e HOME=/tmp -w /workspace "$TS" sh -c 'rm -rf /tmp/ja && cp -a /workspace/tests/journey-acceptance /tmp/ja && ln -s /opt/waooaw-web/node_modules /tmp/ja/node_modules && cd /tmp/ja && playwright test -c playwright.config.ts $PLAYWRIGHT_ARGS'
  echo "journey exit $?"
  echo "cleanup skipped (customers are removed with scripts/run_demo_synthetic_customer.sh delete)"
fi
if [ "$FAST" = 1 ]; then
  echo "finalize skipped"
  cp "$PRIVATE"/session-*.json "$HARNESS_PRIVATE/" 2>/dev/null || true
else
docker run --rm --user "$U" -v "$REPO:/workspace:ro" -v "$OUT:/out" -v "$PRIVATE:/private" -w /workspace "$TS" node tests/journey-acceptance/run.ts finalize --plan /out/plan.json --profile /out/profile.json --out /out --private-dir /private --commit "$(git -C $REPO rev-parse HEAD)" --device "$D"
echo "finalize exit $?"
fi
# Keep the run values (such as "already linked") for the next invocation on the same customers.
cp "$PRIVATE/run-state.json" "$HARNESS_PRIVATE/run-state.json" 2>/dev/null || true
rm -rf "$PRIVATE"
echo "DONE $J $D"
