#!/usr/bin/env bash
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R007
# Constitutional basis: C-059
# Runs the conversation scenarios (tests/journey-acceptance/scenarios) against Demo with one synthetic customer per scenario, in Docker only.
# usage: [ONLY=id1,id2] scripts/run_conversation_scenarios.sh [RUN_ID]   (RUN_ID defaults to the newest run of scripts/run_demo_synthetic_customer.sh create)
set -uo pipefail
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
RUN="${1:-$(ls -t /workspaces/.synthetic-customers/*.json | head -1 | xargs basename | sed 's/\.json$//')}"
IMAGE="${WAOOAW_RUNNER_TYPESCRIPT_IMAGE:-$(docker images --format '{{.Repository}}:{{.Tag}}' | grep validation-runner-typescript | head -1)}"
OUT="${OUT_DIR:-$ROOT/test-results/conversation-scenarios}"
mkdir -p "$OUT"
chmod 0777 "$OUT"
exec docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -e NODE_PATH=/opt/waooaw-web/node_modules \
  -e RUN_FILE="/syn/$RUN.json" -e BASE="${BASE:-https://cp.demo.waooaw.com}" -e ONLY="${ONLY:-}" -e OFFSET="${OFFSET:-0}" -e OUT=/out \
  -v /workspaces/.synthetic-customers:/syn:ro -v "$ROOT/tests/journey-acceptance/scenarios":/scenarios:ro -v "$OUT":/out \
  --entrypoint sh "$IMAGE" -c "cd /opt/waooaw-web && node /scenarios/conversation-scenarios.cjs"
