#!/usr/bin/env bash
# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md §5 S02 (WC233-R002)
# Constitutional basis: C-059 (Implementation Traceability), C-080 (Docker Test Isolation)
#
# The canonical consolidated local validation of a candidate: the same catalog-driven pre-checks that PR preparation
# runs, against the exact staged Git tree, producing the exact evidence that scripts/prepare_pr_body.sh verifies and
# reuses. Run it once after the work is staged; the later commit, signature, rebase of unrelated paths or amend keeps
# the evidence usable whenever the tree, or every input of a gate, is unchanged (precheck_orchestrator carry-forward).
#
#   git add <files you will commit>
#   scripts/validate_candidate.sh --expected-worktree "$PWD" --expected-head "$(git rev-parse HEAD)"   # runs the pre-checks, writes evidence
#   scripts/prepare_pr_body.sh ...           # prepare and bind: verifies that evidence, runs only what is missing
#
# Direct Docker or pytest commands remain diagnostics; only this command (and PR preparation) writes evidence.
set -euo pipefail

repository_root="$(git rev-parse --show-toplevel)"
expected_worktree=""
expected_head=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --expected-worktree) expected_worktree="${2:-}"; shift 2 ;;
    --expected-head) expected_head="${2:-}"; shift 2 ;;
    *) printf 'candidate validation failed: unknown argument %s\n' "$1" >&2; exit 2 ;;
  esac
done
# The candidate identity is named by the caller and checked before anything runs (and again by the Python orchestrator),
# so evidence can never be written for a different worktree or HEAD than the one intended.
if [[ -z "$expected_worktree" || -z "$expected_head" ]]; then
  printf 'candidate validation failed: pass --expected-worktree <absolute path> --expected-head <sha>\n' >&2
  exit 2
fi
if [[ "$(cd "$expected_worktree" 2>/dev/null && pwd -P)" != "$(cd "$repository_root" && pwd -P)" ]]; then
  printf 'candidate validation failed: selected worktree is %s, expected %s\n' "$repository_root" "$expected_worktree" >&2
  exit 2
fi
if [[ "$(git rev-parse HEAD)" != "$expected_head" ]]; then
  printf 'candidate validation failed: local HEAD is %s, expected %s\n' "$(git rev-parse HEAD)" "$expected_head" >&2
  exit 2
fi
git_common_dir="$(git rev-parse --path-format=absolute --git-common-dir)"
docker_socket="${DOCKER_HOST:-}"
docker_socket="${docker_socket#unix://}"
docker_socket="${docker_socket:-/var/run/docker.sock}"

if [[ ! -S "$docker_socket" ]]; then
  printf 'candidate validation failed: Docker socket not found at %s\n' "$docker_socket" >&2
  exit 1
fi
if git diff --cached --quiet; then
  printf 'candidate validation failed: nothing is staged; stage the files you will commit first\n' >&2
  exit 1
fi

cd "$repository_root"

staged_tree="$(git write-tree)"

# The cheap static checks first (about five seconds), so a formatting, lint, ledger or commit-message miss never costs a full run.
if [[ "${WAOOAW_SKIP_PREFLIGHT:-}" != "1" ]]; then
  if ! bash "$repository_root/scripts/preflight_changed.sh" "${WAOOAW_VALIDATE_BASE:-origin/main}"; then
    printf 'candidate validation failed: the static preflight failed; fix it and run again (nothing expensive was started)\n' >&2
    exit 1
  fi
fi

socket_gid="$(stat -c '%g' "$docker_socket")"
user_id="$(id -u)"

docker compose --profile test-control run --rm --no-deps \
  --user "$user_id:$socket_gid" \
  -e DOCKER_HOST="unix://$docker_socket" \
  -e HOME=/tmp \
  -e WAOOAW_DEVELOPER_PRECHECKS="${WAOOAW_DEVELOPER_PRECHECKS:-0}" \
  -e WAOOAW_EXPECTED_WORKTREE="$expected_worktree" \
  -e WAOOAW_EXPECTED_HEAD="$expected_head" \
  -e WAOOAW_VALIDATE_BASE="${WAOOAW_VALIDATE_BASE:-origin/main}" \
  -e WAOOAW_EXPECTED_TREE="$staged_tree" \
  -e GIT_CONFIG_COUNT=1 \
  -e GIT_CONFIG_KEY_0=safe.directory \
  -e GIT_CONFIG_VALUE_0="$repository_root" \
  -v "$docker_socket:$docker_socket" \
  -v "$repository_root:$repository_root" \
  -v "$git_common_dir:$git_common_dir" \
  -w "$repository_root" \
  test-runner-control python scripts/validation_control/run_staged_prechecks.py
