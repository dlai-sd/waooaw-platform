#!/bin/sh
# Implements: .github/agent-context/office-platform-it-expert.md (engineering map)
# Docker only. Usage: scripts/run_engineering_map.sh --write | --check | --find TERM
set -eu
cd "$(dirname "$0")/.."
exec docker run --rm -u "$(id -u):$(id -g)" -v "$PWD":/workspace -w /workspace -e PYTHONPATH=/workspace \
  waooaw-platform-test-runner-python:local python scripts/build_engineering_map.py "$@"
