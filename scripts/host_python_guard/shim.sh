#!/bin/sh
# Host Python guard (WC-228 Gate A, finding 8). Installed under the names python, python3, pip, pip3, pytest, ruff, mypy and friends at the front of PATH.
# Docker-only discipline (C-080): Python and its tooling run only in the repository's approved Docker runners; a host interpreter is never used.
name=$(basename "$0")
{
  printf 'BLOCKED: host "%s" is forbidden here (Docker-only, C-080).\n' "$name"
  printf 'Run it in the approved runner, for example:\n'
  printf '  docker compose --profile test-python run --rm --no-deps -e HOME=/tmp --user "$(id -u):$(id -g)" test-runner-python %s ...\n' "$name"
  printf 'or: docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/workspace" -w /workspace waooaw-platform-test-runner-python:local %s ...\n' "$name"
  printf 'Files are written with the editor tools, never with a shell redirection or a script.\n'
} >&2
exit 126
