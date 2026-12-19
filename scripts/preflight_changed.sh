#!/usr/bin/env bash
# Static preflight: the cheap checks that PR preparation runs first, on the files you changed, in about a minute.
#
#   scripts/preflight_changed.sh [BASE]        (BASE defaults to origin/main)
#
# Why it exists (WC-183): the same few static misses (an unformatted web file, an unformatted C# file, a Python lint
# finding, a commit message that breaks the trace or line rules, a ledger digest left stale) each cost one full PR
# preparation to discover. Run this before the commit that you intend to prepare. Docker only; nothing is written to
# the repository. It runs the same tools as the gates (biome, csharpier, ruff, validate_requirement_ledger.py and
# validate_c059.py), so a pass here means those gates cannot fail on formatting or lint.
set -uo pipefail

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
GIT_COMMON="$(git rev-parse --path-format=absolute --git-common-dir)"
BASE="${1:-origin/main}"
failures=()

changed="$( { git diff --name-only --diff-filter=ACMR "$BASE"...HEAD; git diff --name-only --diff-filter=ACMR HEAD; git ls-files -o --exclude-standard; } | sort -u )"
[ -n "$changed" ] || { echo "No changed files against $BASE."; exit 0; }

pick() { printf '%s\n' "$changed" | grep -E "$1" || true; }
web_files="$(pick '^web/.*\.(ts|tsx|js|mjs|json|css)$' | grep -v '^web/\(node_modules\|\.next\)/' || true)"
cs_files="$(pick '^src/(business-platform|constitutional-engine)/.*\.cs$' | grep -v '/\(obj\|bin\)/\|/Clients/Generated/' || true)"
py_files="$(pick '^(scripts|src/professional-runtime|src/ai-runtime|tests/professional-runtime|tests/ai-runtime)/.*\.py$' | grep -v '/clients/generated/' || true)"
ledgers="$(pick '^work-contracts/WC-[0-9]+-requirements\.yaml$')"

local_image() { docker images --format '{{.Repository}}:{{.Tag}}' | grep "$1" | head -1; }
# The Python runner the gates use (it carries ruff); override with WAOOAW_PREFLIGHT_PYTHON_IMAGE.
PY_IMAGE="${WAOOAW_PREFLIGHT_PYTHON_IMAGE:-waooaw-platform-test-runner-full:local}"
docker image inspect "$PY_IMAGE" >/dev/null 2>&1 || { echo "Missing image $PY_IMAGE; build it with: docker compose --profile test build test-runner" >&2; exit 2; }
compose_image() { printf '%s' "$PY_IMAGE"; }
report() { if [ "$1" = 0 ]; then echo "PASS  $2"; else echo "FAIL  $2"; failures+=("$2"); fi; }

if [ -n "$web_files" ]; then
  image="$(local_image validation-runner-typescript)"
  # The CI gate runs biome on the whole web tree (about a second), so do the same: no per-file path lists, which break on
  # folders such as (application) and [draftId].
  docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$ROOT":/workspace -v "$GIT_COMMON":"$GIT_COMMON":ro -w /workspace/web "$image" \
    sh -c "biome format . && biome lint --diagnostic-level=error ." >/tmp/preflight-web.log 2>&1
  code=$?; report "$code" "web format and lint (biome) on $(printf '%s\n' "$web_files" | wc -l) files"
  [ "$code" = 0 ] || tail -25 /tmp/preflight-web.log
fi

if [ -n "$cs_files" ]; then
  image="$(local_image validation-runner-dotnet)"
  # shellcheck disable=SC2086
  docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$ROOT":/workspace -v "$GIT_COMMON":"$GIT_COMMON":ro -w /workspace "$image" \
    csharpier check $(printf '%s ' $cs_files) >/tmp/preflight-cs.log 2>&1
  code=$?; report "$code" "C# format (csharpier) on $(printf '%s\n' "$cs_files" | wc -l) files"
  [ "$code" = 0 ] || tail -15 /tmp/preflight-cs.log
  git checkout -- CSharpier 2>/dev/null || true
fi

if [ -n "$py_files" ]; then
  image="$(compose_image test-runner)"
  # shellcheck disable=SC2086
  docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$ROOT":/workspace -v "$GIT_COMMON":"$GIT_COMMON":ro -w /workspace "$image" \
    sh -c "ruff check --config pyproject.toml $(printf '%s ' $py_files) && ruff format --check --config pyproject.toml $(printf '%s ' $py_files)" \
    >/tmp/preflight-py.log 2>&1
  code=$?; report "$code" "Python lint and format (ruff) on $(printf '%s\n' "$py_files" | wc -l) files"
  [ "$code" = 0 ] || tail -15 /tmp/preflight-py.log
fi

for ledger in $ledgers; do
  contract="$(ls "work-contracts/$(basename "$ledger" -requirements.yaml)"-*.md 2>/dev/null | head -1)"
  image="$(compose_image test-runner)"
  docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -e PYTHONPATH=/workspace:/workspace/scripts \
    -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0='*' \
    -v "$ROOT":/workspace -v "$GIT_COMMON":"$GIT_COMMON":ro -w /workspace "$image" \
    python scripts/validate_requirement_ledger.py --ledger "$ledger" --contract "$contract" --repository-root /workspace \
    >/tmp/preflight-ledger.log 2>&1
  code=$?; report "$code" "requirement ledger $ledger (digest and ids)"
  [ "$code" = 0 ] || tail -10 /tmp/preflight-ledger.log
done

# Every commit message of the candidate, by the validators the commit-msg hook and CI run: C-059 traceability and commitlint
# (CI's "Commit message lint" job also enforces subject-case, which the C-059 validator does not).
ts_image="$(local_image validation-runner-typescript)"
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$ROOT":/workspace -v "$GIT_COMMON":"$GIT_COMMON":ro -w /workspace "$ts_image" \
  commitlint --from "$BASE" --to HEAD >/tmp/preflight-commitlint.log 2>&1
code=$?; report "$code" "commit subjects (commitlint, as CI runs it)"
[ "$code" = 0 ] || grep -E '^(⧗|✖)' /tmp/preflight-commitlint.log | head -12
image="$(compose_image test-runner-python 2>/dev/null || compose_image test-runner)"
for commit in $(git rev-list --reverse "$BASE"..HEAD); do
  git log -1 --format=%B "$commit" >/tmp/preflight-message
  docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$ROOT":/workspace -v "$GIT_COMMON":"$GIT_COMMON":ro -v /tmp/preflight-message:/tmp/commit-message:ro \
    -w /workspace "$image" python scripts/validate_c059.py --commit-message-file /tmp/commit-message >/tmp/preflight-commit.log 2>&1
  code=$?; report "$code" "commit message ${commit:0:8}"
  [ "$code" = 0 ] || tail -6 /tmp/preflight-commit.log
done

dirty="$(git status --porcelain | grep -E '^ M test-results/' || true)"
if [ -n "$dirty" ]; then
  echo "NOTE  generated files under test-results are modified; restore them: git checkout -- test-results"
  failures+=("generated test-results files modified")
fi

if [ "${#failures[@]}" -gt 0 ]; then
  printf 'Preflight failed: %s\n' "${failures[*]}" >&2
  exit 1
fi
echo "Preflight passed: PR preparation cannot fail on these static checks."
