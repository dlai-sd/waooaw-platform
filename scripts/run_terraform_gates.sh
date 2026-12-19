#!/bin/sh
# Implements: work-contracts/WC-220-ai-native-trial.md (the Terraform compile, lint and unit-test gate)
# Constitutional basis: C-041, C-059, C-080
# Docker only, same pattern as run_engineering_map.sh. Runs the Terraform gate and the tflint gate with no cloud login, no state and no spend.
# Usage: scripts/run_terraform_gates.sh            format, validate (six roots), native tests, then tflint
#        scripts/run_terraform_gates.sh terraform  only the Terraform image's steps
#        scripts/run_terraform_gates.sh tflint     only tflint
set -eu
cd "$(dirname "$0")/.."

# Pinned by digest. Tags for humans: hashicorp/terraform:1.9.8 (the version every root requires), tflint v0.55.1.
TERRAFORM_IMAGE="hashicorp/terraform@sha256:18f9986038bbaf02cf49db9c09261c778161c51dcc7fb7e355ae8938459428cd"
TFLINT_IMAGE="ghcr.io/terraform-linters/tflint@sha256:4136a6ec3d6659551f2b8f63be8bd413c8c1d842506a5597a26bf4e8bc1eac16"

step="${1:-all}"
status=0

if [ "$step" = all ] || [ "$step" = terraform ]; then
  docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/repo:ro --entrypoint /bin/sh "$TERRAFORM_IMAGE" /repo/scripts/terraform_gates.sh || status=1
fi

if [ "$step" = all ] || [ "$step" = tflint ]; then
  echo "== tflint"
  docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/repo:ro --entrypoint /bin/sh "$TFLINT_IMAGE" -c '
    set -u
    failed=0
    cd /repo/infrastructure/terraform/phase2
    for directory in $(find modules environments -name "*.tf" -exec dirname {} \; | sort -u); do
      tflint --chdir="$directory" --config=/repo/infrastructure/terraform/phase2/.tflint.hcl --format=compact || { echo "tflint failed: $directory"; failed=1; }
    done
    exit "$failed"
  ' || status=1
fi

exit "$status"
