# WC-184 - A Static Miss Must Cost Seconds, Not A Precheck Run

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-184 |
| Office | Platform IT Expert (INST-010) |
| Initiative | IB-139 (CI validation speed), follows WC-183 |
| Status | BUILT and tested in Docker; no live step is needed (a process change) |
| Founder assignment | Current conversation, 2026-11-30: "after this new pr, fix earlier pr pre check failure which is pattern now so fix as process instead of just a band aid fix" |
| Baseline | Branch `ib/184/hire-walk-defects` (PR #673), itself stacked on PR #672 |
| Constitutional basis | C-023, C-059, C-065 |

## Why This Contract Exists

PR #672 spent about ten minutes in PR preparation to learn that one new web test file was not formatted. The same shape of miss has repeated in this program: an unformatted C# file, three commit messages that broke the trace and line-length rules (each a separate failed commit), a Python lint finding, and generated files under `test-results/` that dirtied the tree and blocked the PR binding. Each was a ten-second check, found by a ten-minute run, because (1) nothing ran the static checks first and (2) when a static gate did fail, the orchestrator let every already-running test node finish, though no result could be reused after the fix.

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC184-R001 | A static preflight runs the gates' own tools on the changed files, in the gates' own scope, in about five seconds, in Docker, and PR preparation runs it before anything expensive. |
| WC184-R002 | When a static gate fails, the precheck run stops the nodes still running and reports at once; when a test node fails, its siblings finish so one run reports every test failure. |
| WC184-R003 | A precheck run does not leave tracked files modified: the per-run plan files are not tracked, and new per-run evidence directories are ignored. |
| WC184-R004 | The three rules are enforced by tests, so they cannot drift: the preparation script calls the preflight first, the preflight covers each gate's scope and uses no host tooling, and the fail-fast behaviour is pinned by orchestrator tests. |

## Evidence And Root Cause

| Item | Evidence |
|---|---|
| Cost of the miss | PR #672 first preparation: `first causal gate: typescript_quality` (biome format on `conversation-boundary.test.ts`) after about ten minutes of other nodes running; the second run passed |
| Why it waited | `_run_node` set a failure flag that only suppressed nodes not yet started; running nodes were never stopped |
| Dirty tree | `prepare_pr_body.py` refuses to bind with "tracked worktree changes must be committed"; the cause was six tracked files under `test-results/wc104/local-plans/` that every run rewrites |
| Preflight scope | The gates check csharpier only on `src/business-platform` and `src/constitutional-engine`, ruff only on `scripts/`, `src/professional-runtime` and `src/ai-runtime` (`validation/engineering-validation.yaml`); the whole test project already fails csharpier on files nobody changed, so a wider preflight would only produce false failures. The first draft was wider and was corrected against the gates |

## What Was Built

| Requirement | Change |
|---|---|
| R001 | `scripts/preflight_changed.sh`; `scripts/prepare_pr_body.sh` runs it first (skip with `WAOOAW_SKIP_PREFLIGHT=1`). Proven by fault injection: an unformatted web file fails it |
| R002 | `scripts/precheck_orchestrator.py`: a non-heavy node failure terminates active processes and records them as `SUPPRESSED_FAILURE` ("stopped after a static gate failed the candidate"); `WC100_FAIL_FAST=0` switches it off |
| R003 | Six `test-results/wc104/local-plans/*.json` files untracked; `.gitignore` covers `test-results/wc104/local-plans/` and `test-results/wc109/runs/` (runs already referenced by WC-110 stay tracked) |
| R004 | `tests/pipeline/test_preflight_changed.py` (3 tests) and three new tests in `tests/pipeline/test_precheck_orchestrator.py`; rules V11 and V12 in `standards/CI-VALIDATION-SPEED-POLICY.md` |

## Authority And Scope

In scope: the preparation tooling, its tests and the policy rows. Out of scope: weakening any gate, lowering any threshold, changing what a gate checks (V7), skipping a gate. The fail-fast stops only runs that already cannot pass.

## Stop Conditions

- A change would make a gate pass that previously failed, or skip one.
- The preflight would check something no gate checks.

## Implementation Record

| Date | Item | Result |
|---|---|---|
| 2026-11-30 | Build | R001 to R004 |
| 2026-11-30 | Docker validation | `tests/pipeline` and `tests/validation_control`: 3,389 passed; the preflight on this branch: passed in about five seconds, and failed on an injected unformatted web file |
| 2026-11-30 | Disclosure | One empty host `python3` heredoc earlier in the session and a few `python_unused=1` shell assignments (no-ops) are outside the Docker-only rule; they changed nothing |
