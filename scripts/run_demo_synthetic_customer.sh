#!/usr/bin/env bash
# Runs the Demo throwaway-customer tooling in the Azure CLI Docker image, as the calling user, so no host python or az is
# used and every file it writes (the private sign-in files) belongs to the caller and not to root.
#   scripts/run_demo_synthetic_customer.sh create --count 2 [--harness-private DIR]
#   scripts/run_demo_synthetic_customer.sh list
#   scripts/run_demo_synthetic_customer.sh delete --run-id <run>     (or: delete --all)
#   scripts/run_demo_synthetic_customer.sh az <az arguments>         (for example: az login, az keyvault secret show ...)
#   scripts/run_demo_synthetic_customer.sh jq <jq arguments>         (reads stdin, so pass a file as:  ... jq -r .key < file)
# Environment:
#   WAOOAW_AZURE_CONFIG_DIR (or AZURE_CONFIG_DIR)  required: host folder that holds the Azure login (mounted as the container's az config)
#   SYNTHETIC_CUSTOMER_DIRECTORY                   private folder for the sign-in files (default /workspaces/.synthetic-customers)
#   WAOOAW_AZURE_CLI_IMAGE                         Azure CLI image (default mcr.microsoft.com/azure-cli)
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO=$(cd "$HERE/.." && pwd)
IMAGE=${WAOOAW_AZURE_CLI_IMAGE:-mcr.microsoft.com/azure-cli}
AZURE_CONFIG_HOST=${WAOOAW_AZURE_CONFIG_DIR:-${AZURE_CONFIG_DIR:-}}
[ -n "$AZURE_CONFIG_HOST" ] || { echo "set WAOOAW_AZURE_CONFIG_DIR to the folder that holds the Azure login" >&2; exit 2; }
PRIVATE=${SYNTHETIC_CUSTOMER_DIRECTORY:-/workspaces/.synthetic-customers}
mkdir -p "$AZURE_CONFIG_HOST" "$PRIVATE"
chmod 0700 "$PRIVATE"

docker_args=(--rm --user "$(id -u):$(id -g)" -e HOME=/tmp -e AZURE_CONFIG_DIR=/azure-config -e PYTHONDONTWRITEBYTECODE=1
  -v "$AZURE_CONFIG_HOST:/azure-config")

case "${1:-}" in
  az | jq)
    tool=$1; shift
    # jq reads its input from stdin, so only it keeps stdin open; a docker call that kept stdin open would swallow a caller's `while read` loop.
    [ "$tool" = jq ] && docker_args+=(-i)
    exec docker run "${docker_args[@]}" --entrypoint "$tool" "$IMAGE" "$@"
    ;;
esac

# The private folder, and the folder named by --harness-private, are mounted; the argument is rewritten to the mount point.
arguments=()
harness_host=
while [ $# -gt 0 ]; do
  case "$1" in
    --harness-private) harness_host=${2:?--harness-private needs a folder}; arguments+=(--harness-private /harness-private); shift 2 ;;
    --harness-private=*) harness_host=${1#--harness-private=}; arguments+=(--harness-private /harness-private); shift ;;
    *) arguments+=("$1"); shift ;;
  esac
done
docker_args+=(-e SYNTHETIC_CUSTOMER_DIRECTORY=/synthetic-customers -v "$PRIVATE:/synthetic-customers" -v "$REPO:/repo:ro")
if [ -n "$harness_host" ]; then
  mkdir -p "$harness_host"
  docker_args+=(-v "$(cd "$harness_host" && pwd):/harness-private")
fi
exec docker run "${docker_args[@]}" -w /repo --entrypoint python3 "$IMAGE" scripts/demo_synthetic_customer.py "${arguments[@]}"
