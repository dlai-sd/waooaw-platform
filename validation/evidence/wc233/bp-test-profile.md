# WC-233 WP4 profile: Business Platform .NET test job (read-only measurement)

**Status:** profiling only. Nothing in the test project, the catalog or any workflow was changed. Findings feed WP4 and are traced to
WC233-R007, R020, R021.

## 1. Hosted baseline (PR run 52694772705, job 163080879763, 30 December 2026)

| Phase | Seconds | Share | Source |
|---|---|---|---|
| Set up job, download evidence, resolve and pull the .NET validation runner | about 34 | 8% | log 06:30:02 to 06:30:36 (`runner-build.runner.consume` 25 s) |
| `dotnet restore` | 2 | 0.5% | log 06:30:38 to 06:30:40 |
| `dotnet build -warnaserror` (cold) | 107 | 26% | `Time Elapsed 00:01:47.44` |
| `dotnet test` with coverage (7827 tests) | 225 | 55% | `Duration: 3 m 45 s` |
| Coverage gate, uploads, codecov, artifacts, post steps (remainder) | about 41 | 10% | log 06:36:41 to 06:37:10 plus job teardown |
| Job total | 409 | | |

Coverage reported `line_coverage=90.04% branch_coverage=81.01%` against the thresholds 90% and 80%. **The line margin is 0.04 percentage points.**
Any change to coverage collection, test selection or sharding must prove the merged result is identical, or it can flip the gate.

## 2. Local experiments (same runner image `waooaw-platform-test-runner-dotnet`, same project, `main` at `fd68585bb`, 8-core, 31 GB machine)

The catalog gate caps the container at **`cpus: 2`, `memory_mb: 4096`** (`validation/engineering-validation.yaml`, `test-dotnet:business-platform`). The repository is
public, so the hosted runner is the standard 4 vCPU, 16 GB machine; the gate uses half of it. The experiments reproduce that cap and then lift it.

| Experiment | 2 CPUs (today's gate) | 4 CPUs | Change |
|---|---|---|---|
| Cold `dotnet build -warnaserror` | 108 s (hosted: 107 s) | 73 s | -35 s (-32%) |
| `dotnet test` duration, coverage on | 232 s (3 m 52 s) | 157 s (2 m 37 s) | -75 s (-32%) |
| `dotnet test` duration, coverage off | not run | 161 s (2 m 41 s) | coverage collection costs about 0 s (within noise) |
| Combined build and test | about 340 s | about 230 s | **about -110 s** |

The 2-CPU cold build matches the hosted build to the second, which is evidence that the hosted job is bound by the 2-CPU cap and not by the runner.
Local test counts differ from hosted (7725 against 7827) because the hosted run was a pull request merge ref that included WC-232 tests; one local test
(`Wc228GoalJourneyBpTests`) fails only because the harness mounts the workspace read-only and the test writes `test-results/wc228-wire`. Neither affects timing conclusions.

## 3. Where the test time goes (per-class timing from the TRX files)

| Measure | 2 CPUs | 4 CPUs |
|---|---|---|
| Test classes | 563 | 563 |
| Sum of per-test durations | 276 s | 344 s |
| Wall duration | 232 s | 157 s |
| Effective parallelism (sum over wall) | 1.2 | 2.2 |
| Classes at or above 10 s (count, total) | 6, 154 s | 7, 190 s |

Longest classes (4 CPUs): `ConversationInferenceOwnerPostgresTests` 59 s (60 tests), `ConversationReconciliationPostgresTests` 40 s (55), `ConversationPendingStartPostgresTests` 27 s (2),
`CustomerWorkspaceFullSchemaPostgresTests` 25 s (1), `CustomerIdentityProgramHostTests` 17 s (25). xUnit runs the tests of one class serially, so **the longest single class (about
60 s) is a hard floor for a class-parallel run**; the other 557 classes total about 122 s of work. The per-test sum rises from 276 s to 344 s when CPUs double, which
shows contention for the shared Docker host and PostgreSQL clusters rather than idle capacity.

## 4. Container start-up, fixtures and database operations

| Item | Measured |
|---|---|
| PostgreSQL containers started during one full run (4 CPUs, Docker events) | 17 (13 `pgvector/pgvector:pg16`, 4 `postgres:16-alpine`) plus 1 Ryuk |
| Pool behaviour | `PooledPostgres.cs` leases exclusive reset clusters; 89 test files reference the builder but only 17 containers start, so the pool works (V2 to V5 hold) |
| Share of wall time | Container start-up is not the bottleneck: 17 starts spread across the run; the dominant cost is the serial test bodies in a few classes and CPU |
| Collections that serialise | 16 files use `[Collection]`; `Migration22Postgres` groups 8 classes. No `xunit.runner.json`, so xUnit defaults apply (class-level parallelism up to the CPU count) |
| Coverage aggregation | The XPlat collector adds about 0 s measurable; aggregation across shards is not yet measured (needed before any sharding) |

## 5. Distinguishing the phases (answer to the Founder's list)

| Phase | Cost on the hosted job | Lever |
|---|---|---|
| Compilation | 107 s | More CPU (measured 73 s at 4 CPUs); reuse a build only through a fingerprinted, attested artifact (not yet justified) |
| Restore | 2 s | None needed |
| Runner pull and start-up | about 34 s | Already identity-pinned and cached; overlap with compile is possible but small |
| Test execution | 225 s | More CPU (measured 157 s at 4 CPUs); split the serial long classes; consider two shards |
| Fixture initialisation and container start-up | small (17 starts) | None needed |
| Database operations | inside the long `*PostgresTests` classes (about 150 s of the per-test sum in six classes) | Split those classes without weakening isolation |
| Resource contention | visible: per-test sum grows 25% when CPUs double | Keep pooled clusters; do not add parallel PostgreSQL clusters beyond the host |
| Coverage aggregation | about 0 s today | Must be proven identical before any shard merge (0.04 pp margin) |

## 6. Recommendation for WP4 implementation (sequenced after the WP1 evidence contract; no coverage, isolation or scope reduction)

| Step | Expected effect | Risk and proof required |
|---|---|---|
| 1. Raise the Business Platform gate resources from 2 to 4 CPUs (existing hosted runner, no spend) | about -110 s on the 409 s job (hosted proof needed: measured locally only) | Gate configuration digest changes (evidence is invalidated once, correctly); hosted run proves the gain and that coverage stays 90.04 / 81.01 |
| 2. Split the six longest classes at natural boundaries (same tests, same isolation) | lowers the class floor from about 60 s toward about 25 s, so more of the 4 CPUs are usable | Test count identical; coverage identical; V2 to V5 tests pass |
| 3. Only if still needed: two shards with merged Cobertura | further reduction | Merge must reproduce 90.04 / 81.01 to the digit; shard evidence per shard; branch protection names unchanged |
| 4. Compile reuse | up to 73 s | Only through a fingerprinted artifact with provenance (no tag-only trust); otherwise rejected |

Estimated hosted job after step 1: about 300 s (from 409 s); after steps 1 and 2: about 250 s; the hosted PR critical path then moves from 9 min 49 s toward 7 min.
These are projections from local data and are **not** claimed until a hosted run measures them.

## 7. Method and limits

One run per configuration for the timed phases (the 2 and 4 CPU test durations came from two separate runs, plus one no-coverage run); the hosted numbers are a single job. The local machine
has 8 cores and 31 GB, so the 4-CPU result is the closest local analogue of the hosted 4 vCPU runner but not identical (the hosted runner also runs the Docker daemon and the sibling
PostgreSQL containers on the same 4 vCPUs). The harness mounted the repository read-only; no result files were written to the repository.

## 8. Reliability observation on the critical-path job (retry cost)

`main` CI run 52699790174 (merge of PR #770, `8a9d68206`) failed on attempt 1 and passed on attempt 2. The only failed job was this one (`test-dotnet:business-platform`, 07:06:57 to 07:13:18,
6 min 21 s): 1 failed of 7827, `Wc229AutonomousEventTests.ARecordIsConsumedByExactlyOneDispatchEvenWhenManyBatchesRaceForIt`, `Npgsql.PostgresException 23514: new row for relation
"autonomous_dispatches" violates check constraint "autonomous_dispatches_trigger_identity_check"`. The same test passed in the PR run and in attempt 2. That is an intermittent failure in a concurrency
test: either a test race or a real product race. It is outside WC-233 scope and is **reported, not fixed here**; it costs a full re-run of the critical-path job (about 6 minutes plus queue) each time it
fires, so it counts against AC11 as a retry. The metrics harness records such runs as `retries` and `failures`, separate from the clean sample (`scripts/ci_metrics/baseline.py`). The hosted test duration on this
merge run was 3 m 16 s (7827 tests), against 3 m 45 s on the PR run: the day-to-day spread of the job is at least 30 s, which the hosted before and after measurement must account for with repeated runs.
