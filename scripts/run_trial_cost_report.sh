#!/bin/sh
# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.8 (WC220-R068)
# Docker only. Usage: scripts/run_trial_cost_report.sh --report report.json [--proposal] | --url BILLING_URL [--proposal]
# Prints the measured cost report and, with --proposal, the diff of the spend rates for the Founder to review. It never edits a file.
set -eu
cd "$(dirname "$0")/.."
exec docker run --rm -u "$(id -u):$(id -g)" -v "$PWD":/workspace:ro -w /workspace -e PYTHONPATH=/workspace -e OPS_AUTH_TOKEN \
  waooaw-platform-test-runner-python:local python scripts/trial_cost_report.py "$@"
