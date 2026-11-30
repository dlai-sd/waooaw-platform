#!/usr/bin/env bash
# WC-183: prove, in the REAL built images, that each service can reach the Constitutional Engine.
#
#   scripts/verify_images_reach_the_engine.sh BILLING_IMAGE [PROFESSIONAL_RUNTIME_IMAGE] [--fixed-source]
#
# Why it exists: three faults in a row (a path that only exists in a source checkout, a proto copy without the DCM types,
# and an absolute proto path grpc refuses) passed every unit test because each test replaced the next real piece with a
# stand-in, and each showed only after a 27 minute Demo deployment. Here the image's own Python, its real grpcio-tools and
# its own proto run, against a stand-in engine that speaks the image's proto over real gRPC and refuses a call with no tenant.
# Docker only; no network is needed once the images are pulled. Images come from the registry the deployment uses
# (az acr login, then docker pull) or from a local build.
#
# With --fixed-source the checked-out ce_validator.py is mounted over the image's copy, to prove a fix before it is built
# into an image; without it, the image is tested exactly as deployed.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
billing_image="${1:?billing image reference is required}"
runtime_image="${2:-}"
[ "$runtime_image" = "--fixed-source" ] && { runtime_image=""; fixed=1; } || fixed=0
[ "${3:-}" = "--fixed-source" ] && fixed=1

mounts=(-v "$ROOT/tests/image/ce_adapter_e2e.py:/tmp/probe.py:ro")
[ "$fixed" = 1 ] && mounts+=(-v "$ROOT/src/billing-engine/ce_validator.py:/app/ce_validator.py:ro")
settings=(-e DATABASE_URL=postgresql+asyncpg://unused -e REDIS_URL=redis://unused:6379/0 -e OPS_AUTH_TOKEN=probe \
  -e BILLING_CONTRACT_ID=goal006-demo -e CONSTITUTIONAL_ENGINE_ADDRESS=127.0.0.1:1)

echo "== Billing image: real loader, real request, real gRPC (stand-in engine)"
output="$(docker run --rm --entrypoint python "${settings[@]}" "${mounts[@]}" -w /app "$billing_image" /tmp/probe.py 2>&1 | grep -E '^E2E' || true)"
printf '%s\n' "$output"
printf '%s\n' "$output" | grep -q '^E2E RESULT ALLOW' || { echo "FAIL: Billing cannot reach the engine in this image" >&2; exit 1; }

if [ -n "$runtime_image" ]; then
  echo "== Professional Runtime image: the proto path form grpc accepts"
  output="$(docker run --rm --entrypoint python -v "$ROOT/tests/image/professional_runtime_proto_probe.py:/tmp/probe.py:ro" -w /app "$runtime_image" /tmp/probe.py 2>&1 | grep -E '^PR' || true)"
  printf '%s\n' "$output"
  printf '%s\n' "$output" | grep -q '^PR bare-name OK' || { echo "FAIL: the runtime image cannot load its proto by name" >&2; exit 1; }
fi
echo "PASS: the service images reach the Constitutional Engine contract"
