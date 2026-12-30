# WC-233 WP4: Business Platform test architecture and dependency lifecycle (measured)

**Status:** investigation executed inside WP4 on 30 December 2026. Maps to WC233-R007 (expensive suites improved with measured results), R020 (coverage, isolation and thresholds unchanged), R021 (ten-minute objective) and R037 (benchmark dataset).
**Question (Founder):** .NET test execution looks disproportionately slow next to Python for comparable volume. Is that inherent to .NET, and where does the time go?
**Method:** the existing test project and runner image, unchanged. Four instrumented full-suite runs and eleven targeted runs in Docker at 4 CPUs (8-core, 31 GB machine): TRX files for per-test timing, PostgreSQL server logs (`log_min_duration_statement`, `log_connections`, `log_statement=ddl`) enabled on each test cluster by `ALTER SYSTEM` from outside the tests, `docker events` for container life, environment-variable experiments for the runtime, and a replay of one test's schema against a scratch cluster. **No test, assertion, threshold or product file was changed.** Logging overhead was within noise (suite 2 m 39 s and 2 m 43 s against 2 m 41 s).

## Answer in one paragraph

**.NET is not slow.** Pure unit tests run at 6.3 ms and in-process service tests at 11.9 ms per test, and the Constitutional Engine suite runs 407 tests in 2 s (5 ms per test); the Python suites run at 18 to 21 ms per test. The Business Platform suite is slower because **812 real-PostgreSQL tests (10.5% of the tests) take 262 of 354 seconds (74%)**, and the Python suites contain **no real-database tests at all** (they read the SQL files as text). Inside the database tests, about half of the time is rebuilding the same schema in every test: **391 DDL statements per test, about 0.5 s of a 1.2 s test**, repeated for 256 databases that use only 82 distinct schema recipes in the instrumented sample.

## 1. Classification and count (7725 local tests, 573 classes; 7827 on the hosted run)

Categories by what each class actually uses (static analysis of the source, mapped to the TRX timing of the 4-CPU run without coverage):

| Category | Rule | Classes | Tests | Sum of test time | Per test |
|---|---|---|---|---|---|
| 1 Pure unit | no database, no host, no mocks or in-memory | 178 | 2744 | 17 s | 6.3 ms |
| 2 Service | in-process, mocks or EF in-memory | 243 | 3488 | 42 s | 11.9 ms |
| 3 Database integration | real PostgreSQL, no web host | 106 | 743 | **215 s** | **290 ms** |
| 4 Application integration | web host, no real database | 30 | 667 | 33 s | 49 ms |
| 5 End to end | web host and real PostgreSQL | 4 | 69 | 47 s | 687 ms |
| Unmapped (nested or generated) | | 12 | 14 | 0 s | |

Categories 3 and 5 are 10.5% of the tests and 74% of the time. Static facts behind the classes: 4246 `[Fact]`, 726 `[Theory]` with 3200 `[InlineData]`; 89 files build a PostgreSQL lease; 32 use a web host; 112 use a class, collection or async-lifetime fixture (64 `IClassFixture`, 5 `ICollectionFixture`, 67 `IAsyncLifetime`).

## 2. Business logic against fixture, dependency set-up and teardown

Per-test timing from the PostgreSQL log of one representative test (`ConversationInferenceOwnerPostgresTests.GovernedReservationAndSettlement...`, 3 cases):

| Phase | Warm test (1.2 s) | Source |
|---|---|---|
| Lease: `CREATE ROLE`, `CREATE DATABASE` | about 10 ms | server log: 9.8 ms per `CREATE DATABASE` |
| **Schema build: 391 DDL statements from the EF create script, plus migrations** | **about 0.5 s server time, about 0.6 s with round trips (50%)** | 1131 DDL log entries, 505 ms; replay of the same 391 statements: 495 ms net |
| Test logic (selects, inserts, EF, the evidence server) | about 0.5 s | 874 non-DDL log entries, 160 ms server, the rest client and round trips |
| Reset on release: `DROP DATABASE`, roles | about 3 ms | server log |
| Non-database .NET time | 0.1 s or less | test duration 1.24 to 1.31 s against a database window of 1.11 to 1.17 s |

**Fixtures are not the problem; per-test schema build is.** The class creates its fixture inside each test body (`Fixture.CreateAsync()` per test), so every test pays the schema build. Two tests apply the **entire production init chain** on purpose (`FullInitChain...`: 15.2 s and 16.0 s, 29 s of the 354 s): they are fidelity tests and stay as they are.

## 3. Host and dependency-injection creation frequency (static)

59 `new ServiceCollection()`, 57 `BuildServiceProvider()`, 7 `WebApplication.CreateBuilder`, 35 `CreateClient()`, 5 `WebApplicationFactory<>` subclasses of which 5 are shared as `IClassFixture`. Service and application tests build their container per test (hundreds of times, each cheap: category 2 averages 11.9 ms), while the 5 web hosts are shared per class. The host is therefore not a measured bottleneck: category 4 is 33 s in total.

## 4. PostgreSQL container lifecycle, connections, pool reuse and waits

| Measure (full run, 4 CPUs) | Value |
|---|---|
| Containers started | 15 to 17 per run (12 `pgvector`, 3 to 4 `postgres:16-alpine`), plus Ryuk |
| Container start to first connection | median 2.22 s (1.51 to 2.44 s), measured on the six clusters whose logs were captured from the first connection |
| Physical connections (lower bound, six clusters) | **3377** (1256 admin on the `postgres` database, 2121 on test databases) |
| Pools | 654 distinct (cluster, database, user) pools, **median 1 connection per pool, so pooling never amortises**; one outlier pool of 316 |
| Connection life | median 45 ms, p90 336 ms |
| Maximum simultaneous per cluster | 51, 42, 26, 16 (the busiest four) |
| Admin connections | `OpenAdminAsync` uses `Pooling = false`, so each lease opens an admin connection for each of its set-up statements and the reset; `ReleaseAsync` also calls `NpgsqlConnection.ClearAllPools()`, which clears every pool in the process, including the warm pools of tests still running |
| Connection waits | none observed; no pool-exhaustion errors; connection set-up is a small cost (3377 connections at a few milliseconds each is under 10% of the summed test time) |

## 5. Database creation, migration, seed, transaction and cleanup overhead

Create database 9.8 ms and drop 2.9 ms are negligible. The cost is the **schema build**: 77,106 DDL statements in the 256 test databases that the log captured (median 264 per database, p90 357), about 143 s of summed time at about 1.85 ms per statement (server 1.3 ms, round trip 0.55 ms). Server settings do not help: `autovacuum=off`, `wal_level=minimal`, `track_counts=off` and larger buffers left a 391-statement apply at 595 ms in every variant (DDL cost is catalog work, and `fsync` is already off).

## 6. xUnit serialisation, shared fixtures, locks, async blocking

| Measure | Value |
|---|---|
| Class-level concurrency (TRX, 159 s) | average **2.76** classes in flight on 4 CPUs; 9.5 s at zero, 15.4 s at one, 36.7 s at two; at most 5 |
| Longest class | `ConversationInferenceOwnerPostgresTests` 59 s (60 tests, serial inside the class); six classes at or over 10 s account for 154 s of the per-test sum |
| `[Collection]` use | 16 files, `Migration22Postgres` groups 8 classes; no `xunit.runner.json` (defaults) |
| Blocking calls | 98 `.Result`, 16 `.GetAwaiter().GetResult()`, 4 `.Wait(`, no `Thread.Sleep` |
| Fixed delays | 25 `Task.Delay`, mostly 10 to 100 ms; the largest are 1500 ms and 750 ms in one test each: about 2.5 s in total, not material |
| Lock contention | not observed; the per-test sum rises 25% when CPUs double (276 s to 344 s), which points at Docker and PostgreSQL sharing the same cores |

## 7. ORM initialisation, JIT, assembly loading, coverage instrumentation

| Experiment (3-test filter, first test and warm tests) | First test | Warm tests |
|---|---|---|
| Default | 8.65 s | 1.19 to 1.21 s |
| `XPlat Code Coverage` on | 8.58 s | 1.17 to 1.21 s (**coverage cost about 0**) |
| `DOTNET_TieredPGO=0` | 8.22 s (-0.4 s) | 1.08 to 1.14 s |
| `DOTNET_TieredCompilation=0` | 10.45 s (worse) | 1.08 to 1.10 s |
| `DOTNET_ReadyToRun=0` | 9.26 s (worse) | 1.19 to 1.27 s |

The **cold cost is paid once per process, not per class**: in a serial run of four classes the first test of the first class took 8.5 s, and the first test of the next database class 0.7 s. About 7.3 s of every run is container start (2.2 s), Docker client and Ryuk start, assembly loading, JIT and the first EF model builds; runtime flags move it by less than 0.5 s, so it is not a JIT problem and not worth tuning (4.5% of a 159-s run).

## 8. Python comparison, normalised

| | BP unit and service | BP database (cat. 3 and 5) | Python `professional-runtime` | Python `ai-runtime` | .NET Constitutional Engine |
|---|---|---|---|---|---|
| Tests | 6232 | 812 | 2924 | 603 | 407 |
| Time | 59 s (parallel, 4 CPUs) | 262 s | 53.6 s (serial) | 12.65 s (serial) | 2 s |
| Per test | 9.5 ms | 322 ms | 18 ms | 21 ms | 5 ms |
| Real-database tests | 0 | 812 | **0** (9 of 177 files mention SQL, as text) | 0 (5 of 25 files) | 0 |
| Coverage collection | about 0 s overhead | about 0 s | branch coverage on (`--cov-branch`), a known multiple of the run time | same | about 0 s |

Normalised by category, .NET unit and service tests are as fast as or faster than Python. The gap is the presence of database tests, not the language. (Python runs without `xdist`, serially, in a 2-CPU container; both runtimes are given the same 2 CPUs by the gate today.)

## 9. Opportunities, ranked by measured effect (none applied yet; isolation, assertions and fidelity unchanged in every one)

| # | Opportunity | Measured basis | Expected effect (sum of test time, then wall) | Isolation and fidelity | Order step |
|---|---|---|---|---|---|
| O1 | **Runner-aware CPU** (2 to the runner's count) | compile 108 to 73 s, tests 232 to 157 s locally; hosted gate capped at 2 of 4 vCPUs | about -110 s on the 409 s job | none affected | 3 (first, as agreed) |
| O2 | **Schema templates**: build each distinct schema recipe once per cluster, give every test its own `CREATE DATABASE ... TEMPLATE` clone (about 20 ms) | 82 recipes for 256 databases; 55% of DDL statements repeat; clone 120 ms including exec overhead against 595 ms to apply | about -78 s summed in the sample (a lower bound), perhaps -30 s wall; per DB test about -0.47 s of 1.2 s | each test keeps its own database; cluster-level roles must be present in the template step; the cluster reset must still prove cleanliness (V4), so it reconciles the template baseline instead of dropping it; full-init-chain tests keep applying the real chain | 3 |
| O3 | One admin connection per lease and no process-wide `ClearAllPools` on release | 1256 admin connections, `Pooling=false`, global pool clearing | small, about 3 to 5% of summed time | none affected | 3 |
| O4 | Duration-balanced ordering of classes (longest first) so no long class starts late | concurrency below 2 for 25 s of 159 s; longest class 59 s | -10 to -20 s wall | none affected | 4 |
| O5 | Split the six longest classes at natural boundaries | 154 s in six classes | after O1 to O4, only if still critical | same tests, same assertions | 5 |
| Not recommended | JIT or tiering flags; server flags for DDL; coverage changes; replacing database tests by mocks | all measured at under 0.5 s or negative | none | mocks would remove production fidelity and are excluded | |

O2 is a test-infrastructure change in `PooledPostgres` plus the per-class fixture that builds its schema; it needs an opt-in per class and a before and after benchmark on the representative classes below before it is adopted. **Benchmark set fixed for before and after:** `ConversationInferenceOwnerPostgresTests` (60 tests, 59 s at 4 CPUs, 3-case filter 8.7, 1.2, 1.2 s), `ConversationReconciliationPostgresTests` (55 tests, 40 s), `CustomerIdentityProgramHostTests` (25 tests, 17 s, category 5), one category 1 class and one category 2 class, plus the full suite.

## 10. Reproducibility

Scratch assets live under `/tmp` and are not committed: the TRX files, the PostgreSQL logs and the replay script. The numbers above can be reproduced with the docker commands recorded in the session; the analysis scripts read the TRX and log formats directly. The local harness mounts the repository read-only, so `Wc228GoalJourneyBpTests` fails there (it writes `test-results/wc228-wire`); that single failure is environmental and does not affect timing.
