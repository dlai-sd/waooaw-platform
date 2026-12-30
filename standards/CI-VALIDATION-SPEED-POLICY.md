# CI Validation Speed Policy

**Status:** Standing policy, introduced by IB-139. Founder-directed: CI and pre-commit runs must not be slow because of avoidable repeated work, and agents must not invent a new approach each time.
**Applies to:** every office and agent that adds or changes tests, validation gates, pre-checks or the CI workflow.
**Authority:** this standard records decisions; it grants no deployment, merge or gate-waiver authority. Lowering a gate threshold or skipping a gate needs a Work Contract and Founder authorization.
**Procedure:** the one authoritative step-by-step process, with the supported commands, is `standards/ENGINEERING-DELIVERY-PROCESS.md` ([link](ENGINEERING-DELIVERY-PROCESS.md)); this policy holds the rules, not the procedure.

## 1. Rules

| Rule | Detail |
|---|---|
| V1 | Cheap checks gate expensive ones. A node that runs a full test suite depends on the same component's format, lint and build check (`PRECHECK_DEPENDENCIES` in `scripts/prepare_pr_body.py`). Add the dependency when you add a test node. |
| V2 | A Postgres-backed Business Platform test never starts its own container. Use `new PostgreSqlBuilder(image)...Build()`: in the test project this resolves to `PooledPostgresBuilder` (`tests/business-platform.Tests/PooledPostgres.cs`), which leases an exclusive, reset cluster from a process-wide pool and gives each lease its own database and roles. |
| V3 | A test that must start a real container (for example init scripts mounted at start-up) names `Testcontainers.PostgreSql.PostgreSqlBuilder` explicitly. Keep these few. |
| V4 | A lease is exclusive. Never share one cluster between concurrently running tests, and never weaken the reset in `PostgresCluster.ReleaseAsync`: a cluster that cannot be proven clean is discarded, not reused. |
| V5 | Tests do not need durability. Pooled clusters use an in-memory data directory with `fsync` off. Do not do this for anything that is not a throwaway test database. |
| V6 | Reuse only evidence that is keyed by the exact inputs: gate id, input digest, runner image digest and graph version. Never reuse a result by branch name or by time. Gates marked `reusable: false` (for example dependency scans, whose result changes with the vulnerability database) always re-run. |
| V7 | The full suite and the coverage gate (90% line, 80% branch) stay authoritative on merge to `main` and on the nightly run. A faster path may select tests on a PR; it may not lower the thresholds. **Amended (Founder ratification, 30 December 2026):** `main` may reuse the hosted result of a pull request for the heavy test gates (`test-dotnet:*`, `test-python:*`, `test-web`) only when all ten equivalence conditions of `work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md` section 11.2 are machine-verified by `scripts/main_evidence_reuse.py`; any missing, stale, unverifiable or mismatched evidence runs the affected gate in full. Security scans, builds, release-specific qualification and the nightly full run are never reused. |
| V8 | A pre-check node starts the moment its own dependencies pass and never waits for unrelated nodes (`run_prechecks` in `scripts/precheck_orchestrator.py`). Declare real dependencies only; an unnecessary dependency serialises the graph. |
| V9 | PR preparation has one path: `scripts/prepare_pr_body.sh`. It reuses its own exact-head precheck and lifecycle evidence (`<body>.precheck-evidence.json`, `<body>.runtime-evidence.json`) automatically; a second bind of the same head must cost seconds. Never pass `--precheck-evidence-file` or `--runtime-evidence-file` by hand, never run `scripts/run_goal006_runtime_lifecycle_gate.sh` yourself to prepare a PR, and use `--no-reuse` only to disprove a suspected stale reuse. Bind the body to the new head with `--allow-unpushed-head --update-pr N` before every push to a branch with an open PR; `.githooks/pre-push` refuses the push otherwise. Never bypass with `--no-verify`. |
| V10 | **Amended (Founder ratification, 30 December 2026).** Local PR preparation (`scripts/prepare_pr_body.sh`, `scripts/validate_candidate.sh`) runs only the admission set: the 5-second preflight, commit-message checks, the requirement-ledger and derived-state currency checks, the secret scan (gitleaks) and the exact-head-bound PR body. Every other gate (scripts quality, TypeScript quality, web tests, .NET quality and tests, dependency scans) is authoritative on hosted CI for the exact pull request head and is mandatory before merge; a hosted failure is repaired by a new signed commit. Run any of them locally as developer testing with `WAOOAW_DEVELOPER_PRECHECKS=1`; that is never accepted as a substitute for the hosted result. The commit hook (`.githooks/pre-commit`) does nothing; `commit-msg` still checks the message and `pre-push` still checks the exact-head binding. Signed commits and author accountability are unchanged. Before committing, run the narrow formatter and linter for the files you changed so the hosted run does not find what a 10-second check would have found. |
| V11 | The 10-second check exists: `scripts/preflight_changed.sh [BASE]` runs, in Docker and in about five seconds, the static gates' own tools on the files you changed, in the gates' own scope (biome on `web/`, csharpier on `src/business-platform` and `src/constitutional-engine`, ruff on `scripts/`, `src/professional-runtime` and `src/ai-runtime`, the requirement-ledger digest and every commit message of the candidate, checked by both the C-059 validator and commitlint exactly as CI's "Commit message lint" job runs it (subject-case: a subject must not start with an upper-case reference such as "WC-184")). `scripts/prepare_pr_body.sh` runs it first, so a static miss costs seconds, never a precheck run. Run it yourself before the commit you intend to prepare. Do not extend it past the gates' scope: a check the gates do not run only produces false failures. (WC-183: one unformatted web test, three commit messages and a dirty generated file each cost a full preparation.) |
| V12 | A failed static gate stops the run. When a non-heavy gate (gitleaks, scripts, TypeScript, dotnet quality) fails, `run_prechecks` terminates the nodes still running and reports at once: any fix changes every input digest, so their results could never be reused. A failed test node does not stop its siblings, so one run still reports every test failure. `WC100_FAIL_FAST=0` switches it off. Generated per-run files (`test-results/wc104/local-plans/`, new `test-results/wc109/runs/`) are not tracked, so a run never leaves the tree dirty. |

## 2. Where things live

| Concern | Location |
|---|---|
| Pre-check graph and dependencies | `scripts/prepare_pr_body.py`, `scripts/precheck_orchestrator.py` |
| Gate catalog, inputs, reuse flags | `validation/engineering-validation.yaml` |
| Pooled Postgres for tests | `tests/business-platform.Tests/PooledPostgres.cs`, `PooledPostgresAliases.cs`, `PooledPostgresIsolationTests.cs` |

## 2.1 What is enforced by a test

| Rule | Enforced by | Effect of breaking it |
|---|---|---|
| V1 | `test_every_test_precheck_waits_for_a_static_check` in `tests/pipeline/test_prepare_pr_body.py` | A new non-static pre-check node without an entry in `PRECHECK_DEPENDENCIES` fails the test |
| V2, V3 | `tests/business-platform.Tests/PooledPostgresPolicyTests.cs` (runs in the Business Platform gate) | A test file outside its `RealContainerFiles` list that names a real Postgres container fails the gate |
| V4, V5 | `PooledPostgresIsolationTests.cs` | A reset that leaks a role, table or database fails the gate |
| V7 | Coverage thresholds in the Business Platform gate | Coverage below 90% line or 80% branch fails the gate |
| V6, V8 | Not enforced by a test: review against this policy | |
| V9 | `tests/pipeline/test_pre_push_binding_hook.py` (hook behaviour and process-control pinning), `test_exact_head_evidence_written_by_an_earlier_run_is_reused_and_stale_evidence_is_not` in `tests/pipeline/test_prepare_pr_body.py` | A push whose open PR body is not bound to the pushed head is refused; evidence for another head, base, file set, gate configuration or runner is never reused; unpinning the hook fails the test |
| V10 | `test_precommit_does_not_run_prechecks_and_pr_preparation_runs_them_once` in `tests/validation_control/test_runner_contracts.py` | A pre-commit hook that runs gates again, or a PR preparation that stops running them, fails the test |
| V11 | `tests/pipeline/test_preflight_changed.py` | A PR preparation that stops running `scripts/preflight_changed.sh` first, a preflight that no longer covers a gate's scope, or one that calls host tooling, fails the test |
| V12 | `test_a_failed_static_gate_stops_running_test_nodes_and_reports_at_once` and two sibling tests in `tests/pipeline/test_precheck_orchestrator.py` | A static gate failure that waits for running test nodes, or a test failure that stops its siblings, fails the test |

When you add a pre-check node, add its dependency in the same change; the V1 test fails until you do.

## 3. Measured effect (IB-139)

| Item | Before | After |
|---|---|---|
| `ConversationReconciliationPostgresTests` (55 tests) | 227 s test time, 305 s wall | 38 s test time, 41 s wall |
| Full Business Platform gate with coverage | 11–13 min | 2 m 54 s |
| Format failure before the Business Platform tests | found after about 13 min | found in seconds |
