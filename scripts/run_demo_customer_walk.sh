#!/usr/bin/env bash
# Walks every customer and Founder route on Demo in a real browser (Docker, Playwright) and probes which Founder pages can
# start a step-up sign-in. Needs a throwaway customer:  scripts/run_demo_synthetic_customer.sh create
#   scripts/run_demo_customer_walk.sh [RUN_FILE] [OUT_DIR]
#   WALK_USER=A|B picks the customer (empty or unset means the journey's own default)
#   JOURNEY=explore|register|trial scripts/run_demo_customer_walk.sh   (a customer journey instead of the page walk)
#   JOURNEY=revisit scripts/run_demo_customer_walk.sh <persistent run file>   (returning customers are still recognised)
#   JOURNEY=portallook scripts/run_demo_customer_walk.sh <run file with customers A and B>   (the look and layout system, WC-200 to WC-203)
# Outputs walk.json plus one screenshot per page, or journey-<mode>.json plus one screenshot per step.
# The walk never changes Demo data. JOURNEY=trial confirms a Trial and JOURNEY=register fills the registration form, so
# run those only with a throwaway customer and the Founder's approval (the register journey stops at the WhatsApp step).
set -euo pipefail
RUN_FILE=${1:-$(ls -t "${SYNTHETIC_CUSTOMER_DIRECTORY:-/workspaces/.synthetic-customers}"/*.json | head -n1)}
OUT=${2:-test-results/demo-customer-walk}
IMAGE=${WAOOAW_RUNNER_TYPESCRIPT_IMAGE:?set WAOOAW_RUNNER_TYPESCRIPT_IMAGE to the validation typescript runner image}
mkdir -p "$OUT"; chmod 0777 "$OUT"
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/tests/demo-customer-walk:/walk:ro" -v "$RUN_FILE:/users/run.json:ro" \
  -v "$PWD/$OUT:/out" -e HOME=/tmp -e JOURNEY="${JOURNEY:-}" -e WALK_USER="${WALK_USER:-}" -e PROBE_PATHS="${PROBE_PATHS:-}" \
  -e REL="${REL:-}" -e MINUTES="${MINUTES:-}" -e INTERVAL_SECONDS="${INTERVAL_SECONDS:-}" -e ACTION="${ACTION:-}" -e DUP_FROM="${DUP_FROM:-}" -e COUPON="${COUPON:-}" -e TOKEN_OUT="${TOKEN_OUT:-}" -e EXPECT_DUE="${EXPECT_DUE:-}" "$IMAGE" sh -c \
  'rm -rf /tmp/w && cp -a /walk /tmp/w && ln -s /opt/waooaw-web/node_modules /tmp/w/node_modules && cd /tmp/w &&
   if [ "$JOURNEY" = probe ]; then node probe.mjs; elif [ "$JOURNEY" = workspace ]; then node workspace.mjs; elif [ "$JOURNEY" = oplayout ]; then node operation-layout.mjs; elif [ "$JOURNEY" = portal ]; then node portal-workbench.mjs; elif [ "$JOURNEY" = portalchat ]; then node portal-chat.mjs; elif [ "$JOURNEY" = portaltools ]; then node portal-tools.mjs; elif [ "$JOURNEY" = portalprofile ]; then node portal-profile.mjs; elif [ "$JOURNEY" = portallook ]; then node portal-look.mjs; elif [ "$JOURNEY" = portalmenu ]; then node portal-menu.mjs; elif [ "$JOURNEY" = portallock ]; then node portal-lock.mjs; elif [ "$JOURNEY" = portalmobile ]; then node portal-mobile.mjs; elif [ "$JOURNEY" = sessionage ]; then node session-age.mjs; elif [ "$JOURNEY" = portalplan ]; then node portal-plan.mjs; elif [ "$JOURNEY" = portalvalidate ]; then node portal-validate.mjs; elif [ "$JOURNEY" = portalfields ]; then node portal-fields.mjs; elif [ "$JOURNEY" = portalintent ]; then node portal-intent.mjs; elif [ "$JOURNEY" = firstmessage ]; then node first-message.mjs; elif [ "$JOURNEY" = registerfull ]; then node register-full.mjs; elif [ "$JOURNEY" = sessiontoken ]; then node session-token.mjs; elif [ "$JOURNEY" = verifygoal ]; then node verify-goal.mjs; elif [ "$JOURNEY" = approvegoal ]; then node approve-goal.mjs; elif [ "$JOURNEY" = hire ]; then node hire.mjs; elif [ "$JOURNEY" = hiresetup ]; then node hire-setup.mjs; elif [ "$JOURNEY" = lifecycle ]; then node hire-lifecycle.mjs; elif [ "$JOURNEY" = duplicate ]; then node duplicate-number.mjs; elif [ "$JOURNEY" = layout ]; then node layout.mjs; elif [ "$JOURNEY" = revisit ]; then node revisit.mjs; elif [ -n "$JOURNEY" ]; then node journey.mjs; else node stepup.mjs && node walk.mjs; fi'
