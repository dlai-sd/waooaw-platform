#!/bin/sh
# Implements: work-contracts/WC-220-ai-native-trial.md (the Terraform compile, format and unit-test gate)
# Constitutional basis: C-041, C-059, C-080
#
# Runs INSIDE the pinned Terraform image (see run_terraform_gates.sh); never on the host. It needs no cloud login, no state and no spend:
#   1. terraform fmt -check on every Terraform file
#   2. terraform init -backend=false and terraform validate on all six deployment roots (demo, uat and prod; foundation and workload)
#   3. terraform test (native tests with mocked providers) in every module that has a tests directory
# Every step runs even when an earlier one fails, so one run names every problem; the exit code is non-zero if any step failed.
set -u

REPO="${TF_GATES_REPO:-/repo}"
WORK=/tmp/tf-gates
failures=""

rm -rf "$WORK"
mkdir -p "$WORK" /tmp/tf-plugins
# The modules read files from scripts/ and infrastructure/, so both are copied with their layout.
cp -R "$REPO/infrastructure" "$REPO/scripts" "$WORK/"
export TF_PLUGIN_CACHE_DIR=/tmp/tf-plugins
export TF_IN_AUTOMATION=1
phase2="$WORK/infrastructure/terraform/phase2"

record() {
  failures="$failures
  - $1"
}

echo "== terraform fmt -check"
if ! terraform -chdir="$phase2" fmt -check -recursive -diff -no-color; then
  record "terraform fmt: run 'terraform fmt -recursive' in infrastructure/terraform/phase2"
fi

for environment in demo uat prod; do
  for root in foundation workload; do
    directory="$phase2/environments/$environment/$root"
    echo "== terraform validate: $environment/$root"
    if ! terraform -chdir="$directory" init -backend=false -input=false -no-color >/tmp/tf-init.log 2>&1; then
      tail -20 /tmp/tf-init.log
      record "terraform init: $environment/$root"
      continue
    fi
    if ! terraform -chdir="$directory" validate -no-color; then
      record "terraform validate: $environment/$root"
    fi
  done
done

for tests in $(find "$phase2/modules" -type d -name tests | sort); do
  module=$(dirname "$tests")
  name=${module#"$phase2/"}
  echo "== terraform test: $name"
  if ! terraform -chdir="$module" init -backend=false -input=false -no-color >/tmp/tf-init.log 2>&1; then
    tail -20 /tmp/tf-init.log
    record "terraform init (tests): $name"
    continue
  fi
  if ! terraform -chdir="$module" test -no-color; then
    record "terraform test: $name"
  fi
done

if [ -n "$failures" ]; then
  echo
  echo "TERRAFORM GATE FAILED:$failures"
  exit 1
fi
echo "Terraform gate passed: format, validate (6 roots) and native tests."
