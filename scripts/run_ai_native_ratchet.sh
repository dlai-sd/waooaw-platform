#!/bin/sh
# Implements: architecture/reference/components/ai-native-trial-founder-surface-and-enforcement-build-pack.md §6.2 (WC220-R042)
# Docker only, same pattern as run_engineering_map.sh.
# Usage: scripts/run_ai_native_ratchet.sh [--base origin/main] [--result PATH]   the five-condition ratchet; writes ratchet-result.json
#        scripts/run_ai_native_ratchet.sh scorecard [--append YYYY-MM]            the proxy table and the monthly scorecard line
#        scripts/run_ai_native_ratchet.sh manifest [--closing-story 0B]           the fitness manifest check
#        scripts/run_ai_native_ratchet.sh register [--base origin/main]           the capability register check
set -eu
cd "$(dirname "$0")/.."
script=run_ai_native_ratchet.py
case "${1:-}" in
  scorecard) script=ai_native_coverage.py; shift ;;
  manifest) script=ai_native_manifest.py; shift ;;
  register) script=ai_native_register.py; shift ;;
esac
exec docker run --rm -u "$(id -u):$(id -g)" -v "$PWD":/workspace -w /workspace -e PYTHONPATH=/workspace \
  waooaw-platform-test-runner-python:local python "scripts/$script" "$@"
