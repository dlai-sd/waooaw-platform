# WC-233 critical-path evaluation of the long-running CI gates (baseline, read-only)

**Status:** evaluation and plan. No workflow, catalog or gate is changed by this document. "After" figures are filled by the work packages; nothing here claims an improvement.
**Order applied (Founder, 30 December 2026):** (1) eliminate unnecessary execution by dependency-aware impact analysis; (2) reuse trustworthy exact-input-bound evidence; (3) eliminate repeated compile, image build and environment set-up; (4) parallelise and balance shards by measured duration; (5) optimise individual slow tests.
**Limits that stay in force:** no coverage reduction, no weaker security or evidence, no governance bypass, and **no selective qualification on `main` before V7 is ratified** (every `main` selection below is shown as design only).

## 1. Data used

| Run | What it is | Wall | Job-minutes |
|---|---|---|---|
| 52712701631 and 52712701628 | **PR #771 (configuration only: 9 files, +20/-13)**, CI and Code Quality, 30 Dec | CI attempt 1: 08:33:14 to 08:41:48 (514 s, **failed** on one flaky test); attempt 2, a re-run of the failed job requested at 08:44:01, passed at 08:50:44: 1050 s from first start to a green run. CQ 340 s | CI 41 plus 6 min 34 s re-run; CQ 17 |
| 52694772705 and 52694772661 | PR #770 (336 files), CI and Code Quality | 589 s and 458 s | 50 and 19 |
| 52357546795 and 52699790174 | `main` CI, merge of #769 and of #770 (attempt 1 failed, attempt 2 passed) | 769 s; attempt 1 about 11 min | 80 |
| 52418988844 | Demo deployment (separate, protected, not re-assessed) | 2689 s | not in scope |

Sample size is small (five CI runs, one configuration-only). The benchmark campaign of S01 repeats these shapes at least ten times before percentiles are claimed.

## 2. Critical-path catalogue: every long-running gate

Seconds are active job time; "path" says whether the gate decides the wall clock of its workflow.

| Gate (job) | PR #770 | PR #771 (config-only) | `main` #770 | On the critical path? | Dominant cost | First lever (order) |
|---|---|---|---|---|---|---|
| Business Platform .NET tests | 409 (compile 107, tests 225) | attempt 1 378 s **failed**, attempt 2 394 s passed (see 3.2) | 392 to 421 | **PR: yes. `main`: second** | 2-CPU cap, one long class, serial compile; **a flaky test (3.2)** | 3 and 4: runner-aware CPU, then compile-once and balanced shards; 1 for config-only |
| Release qualification | skipped on PR | skipped on PR | **517** (runner resolution 76, preflight 17, lanes in parallel, **Azure lane 378**) | **`main`: yes, longest job** | the Azure lane, then database-update 176, tests 101, trial-chain 94 | 1 (lane scope exists; see section 4) |
| Publish Docker image x7 | PR builds 41 to 86 | 52 to 93 | 109 to 315 (ai-runtime 315) | no (parallel, ends before tests) | rebuild of unchanged members | 2 and 3 (S05, S06) |
| SAST CodeQL (csharp, python, javascript) | 352, 316, 161 | 367, 240, 169 | 293, 187, 162 | no on PR (shorter than BP tests); **yes for first-alert time** | extraction and analysis | 4 (start with admission); 1 only with proven language impact |
| Dependency vulnerability scan | 173 | 124 | 191 | no | `reusable: false` by design | none (security freshness) |
| License compliance | 165 | 156 | 143 | no | recomputed every run | 2 (reusable on identical lockfiles) |
| Web unit tests and type check | 157 | 207 | 155 | no | Node install and tests | 3 (pnpm cache) |
| Python unit tests (professional-runtime, ai-runtime) | 123, 82 | 115, 83 | 107 | no | | 1 |
| WC-124 persistent-state gates | 111 | 132 | 106 | no | | 2 |
| OpenAPI and proto lint | 113 | 96 | 83 | no | | 1 |
| Quality: Python scripts (ruff, mypy) | 263 | 195 | not run on `main` | **CQ: yes** | whole `scripts/` mypy | 1 and 4 |
| Quality: TypeScript, .NET analyzers, others | 144, 113 to 122 | 157, 48 to 122 | n/a | CQ second tier | | 1 and 3 (analyzers repeat the Business Platform compile) |
| Static preflight, plan, runner supply (serial front end) | 64 + 15 + about 26 | 15 + 14 + about 19 | 19 + 15 + **183** | adds about 2 min to every path | serial `needs` chain; `main` rebuilds the .NET runner on a miss | 1 and 3 (S03, S04, N02) |
| Local prepare (7 pre-check nodes) | 494 s on the benchmark head | not run | n/a | local | repeats hosted gates | 2 (S02: evidence reuse) |

**Correction to an earlier statement.** The `main` critical path is **release qualification (517 s)**, not the Business Platform job: in the 07:04 run it finished at 07:15:34, after the Business Platform job at 07:13:18. The Business Platform job decides the PR path. Both are in scope, and the retried attempt shows the cost of a flaky test: the failed job re-ran alone for 392 s and added about 7 minutes to the delivery.

## 3. Representative configuration-only benchmark: PR #771

### 3.1 Why a nine-file configuration change ran the whole platform

Reproduced locally with the repository's own `scripts/validation_policy.py` on the nine changed paths (read-only, no workflow change):

| Changed path | Classification today |
|---|---|
| `README.md`, `SPRINT-REGISTRY.md`, `constitution/*`, `architecture/reference/work-contract-delivery-ledger.yaml` | "documentation only" |
| **`ARCHITECTURE.md`** (derived by the platform-state refresh) | **unknown path** |
| **`knowledge/index.md`** (derived) | **unknown path** |
| **`infrastructure/platform-settings/demo.json`** (the two switches) | **unknown path** |
| **`tests/pipeline/test_wc232_experience_switches.py`** | **unknown path** |

Unknown impact broadens to everything, by design (the brief and the policy agree: unknown impact must conservatively broaden). The result: 43 gates selected, including all seven image builds, every unit-test gate, three CodeQL analyses and the quality gates. The cause is **four unclassified paths, not a missing capability**.

### 3.2 What ran and what a justified selection would be

| Measure (CI run 52712701631) | Value |
|---|---|
| Jobs executed | 28 completed in attempt 1 plus the Business Platform re-run |
| Compute | 41 job-minutes before the Business Platform job, plus 17 in Code Quality |
| Wall clock to the last gate that finished before the Business Platform job | 08:33:14 to 08:40:35 (7 min 21 s) |
| Business Platform job | **Attempt 1 failed** at 08:41:30 after 378 s (one test, below). The run concluded `failure` at 08:41:48. The Founder re-ran the failed job at 08:44:01 (attempt 2, created 08:44:03, started 08:44:10), which passed at 08:50:44 after 394 s. **There was no scheduler or queue delay**: the 3 min 35 s between the last sibling job (08:40:35) and the start of the job at 08:44:10 is failure detection plus the human re-run decision, and the job's own earlier attempt (08:35:12 to 08:41:30) ended after the siblings |
| The failing test | `Wc229AutonomousEventTests.ARecordIsConsumedByExactlyOneDispatchEvenWhenManyBatchesRaceForIt`, `PostgresException 23514` on `autonomous_dispatches_trigger_identity_check` (the same test that failed `main` run 52699790174 attempt 1) |
| Failure history, last 30 CI runs | 9 attempts failed; this one test accounts for the two of 30 December (a `main` run and this PR run), the others are gate findings (WC-124 gates three times, lint, author review, release qualification control). It also failed the `Attest exact-seven release manifest` job on `main`, which is fail-closed by design |

A configuration-only change to `infrastructure/platform-settings/demo.json` should select, with each rule proven before it is written: the pipeline test that pins the two switches (which today is wired to **no** gate and would not run, N10), the Terraform feature-settings test, the platform-state currency check, and the admission gates (C-059, C-065, C-066, commit lint, ledger). It must not select image builds, Business Platform, Web or CodeQL unless a proven consumer exists.

**Consumer proof required before the rule is added (S04, WC233-R004 and R014):** search every Dockerfile `COPY`, test fixture and build script for `infrastructure/platform-settings`. `git grep` is part of the S01 inventory, and an unresolved consumer keeps the path unknown (fail closed).

### 3.3 Before and after (to be completed)

| Metric | Before (PR #771) | After | Method |
|---|---|---|---|
| Gates selected | 43 | to be measured | `validation_policy.py` on the same nine paths |
| Image builds | 7 | | run |
| CI wall clock (queue and active) | 514 s to a failed attempt, 1050 s to a green run after one re-run | | median and p90 over repeats, attempts and re-run waits reported separately |
| Compute (job-minutes) | 41 + 17, plus the open job | | harness |
| Cost implication | public repository: hosted minutes are not billed; the cost is wall-clock, queue and registry or cache traffic. Compute is recorded in job-minutes and registry transfers so a private-runner price can be applied if the repository ever stops being public | | harness |
| Reliability | 1 failed attempt on one flaky test, 6 min 34 s re-run and a 3 min 35 s wait for the re-run | | failures and retries counted separately |

## 4. Release qualification: independent components and composition

What the job does (`scripts/run_release_qualification.sh`): a preflight of pipeline tests, then up to seven lanes in parallel (tests, postgres, trial-chain, database-update, demo-data, simulator, azure). **Each lane is already scoped by changed paths** (`qualification_change_scope.py`): a lane runs only if a path matches its pattern, and a change that matches none prints "Promotion rehearsal not applicable" and exits. A **shared path** (for example `docker-compose.yml`, `validation/engineering-validation.yaml`, the runner Dockerfiles) or an empty change list runs every lane, which is why the `main` run of #770 ran all seven (WC-233 changes `docker-compose.yml` and the catalog, so its own `main` run will too).

| Observation | Value | Consequence |
|---|---|---|
| Critical lane | Azure lane 378 s of 395 s after preflight | the job is as long as its slowest lane |
| Runner resolution before the scope is known | 58 s (full runner) + 18 s (Azure runner) | **Corrected (30 December, WP2):** the scope is already decided before any pull. `validation-plan` computes the lanes and which runners they need; the job is skipped when no lane applies and each pull step is conditional on the plan (pinned by tests). The 76 s is paid only when a lane really needs those runners, which on `main` is every push until V7. The remaining saving is running the two pulls concurrently (about 18 s), not skipping them, and it is not worth a workflow change on its own |
| The lanes are independent | yes, run in parallel on one 4-vCPU job | moving lanes to separate jobs would shorten wall clock only if the runner contention (Docker, PostgreSQL) is the limit; to be measured, not assumed |

**Evaluation of independently qualified immutable components plus composition verification.** The release is exactly seven immutable images. Qualification today re-runs platform-level lanes on a change set that may touch none of the seven. The direction that stays inside the Founder's limits:

1. **Component qualification is bound to the component fingerprint** (S05): a member whose fingerprint is unchanged carries its prior qualification evidence, verified (attestation, fresh scan, freshness window).
2. **Composition verification is a separate, small gate**: the seven digests together, the manifest schema, the attestations, the exact-seven rule, and the interface contracts of section 4 of the contract (already pinned by tests). It runs on every release and is cheap.
3. **Platform-level lanes (postgres, database-update, trial-chain, demo-data, simulator, azure) stay lane-scoped by their existing patterns**, and stay on every `main` push until V7 is ratified. WC-233 does not narrow `main` selection.

What can be done now without V7: (a) evaluate the lane scope before resolving runners, (b) classify the unknown paths so a configuration-only change selects no lane, (c) measure whether splitting the Azure lane into its own job changes wall clock. None of these changes what runs when a lane pattern matches.

## 5. Application of the optimisation order, by work package

| Step | Action | Package | Not before |
|---|---|---|---|
| 1. Impact analysis | Classify `ARCHITECTURE.md`, `knowledge/index.md` (derived documentation), `infrastructure/platform-settings/**` (configuration, gates named, consumer proof) and `tests/pipeline/**` (executing gate named); scope release qualification before runner resolution; wire the WC-233 tests | WP2 (S04), WP5 | consumer proof per path; PR path only, `main` unchanged |
| 2. Reuse evidence | Local: staged validation evidence reused by preparation (WP1, measured below); hosted: D3 package, disabled | WP1, WP3 | V7 ratification for any `main` use |
| 3. Repeated compile, build, set-up | Runner-aware CPU for Business Platform; measure hosted; then compile-once, test-many through a fingerprinted attested artifact for the test job and the analyzer job; promote the validated .NET runner by attested digest (N02) | WP4, WP3 | hosted measurement of the CPU change first |
| 4. Parallel and balanced | Duration-balanced shards from TRX history (563 classes, longest class 60 s) with merged-coverage identity proof; start CodeQL with admission | WP4, WP2 | steps 1 to 3 measured; coverage margin 0.04 points |
| 5. Slow tests | Split the six longest classes (same tests, same isolation); investigate the flaky concurrency test (reported, owned elsewhere) | WP4 | hosted proof that they are still the critical path |

## 6. Mapping to the existing requirements, and gaps

| Activity | Requirement(s) |
|---|---|
| Per-gate critical-path catalogue, benchmark shapes, median, p90, compute, cost, reliability | WC233-R001, R024, R037, R021 |
| Impact classification, configuration-only selection | WC233-R004 (affected fan-out), R014 (docs-only builds nothing), R015 (single component), R018 (shared dependency invalidation), R023 (no duplicate execution) |
| Runner-aware CPU, compile-once, balanced shards, slow tests | WC233-R007, R020 (coverage and isolation unchanged), R021 |
| Release qualification scope, runner resolution order, composition verification | WC233-R006 (release assembly), R004, R017 (digest scan and attestation verified), R022 (deploy compatibility), R033 |
| Evidence reuse, trust and freshness | WC233-R002, R012, R013, R019 |
| No selective `main` before V7 | Stop condition and section 11.2 of the contract (unchanged) |

**Genuine gaps found (reported, contract not yet expanded):**

| Gap | Why it is a gap | Proposed handling |
|---|---|---|
| **G1. Release qualification is not named as a story or requirement.** R006 covers assembly; nothing owns the 517 s job that is the `main` critical path, its scope-before-runner order, or the lane-versus-component qualification design | Without an owner it would be dropped | Add one requirement row under S06 (release composition verification and release-qualification scope), no new story. Needs your acknowledgement |
| **G2. A hosted gate must run the WC-233 tests.** `tests/pipeline` runs in CI only where a gate names the test, and the release-qualification tests lane lists a fixed set | WC233-R034 already says "wired into a required hosted gate" but names no gate and no owner | Covered by R034; implementation in WP2. No new row |
| **G3. Cost reporting for a public repository.** Hosted minutes are not billed; "cost implications" need a defined measure | Section 3.3: job-minutes, wall clock, registry transfer and cache traffic; price applied only if the repository becomes private or runners are paid | Covered by R037 wording; one sentence to add |
| **G4. Business Platform job start delay: resolved, it was a failed attempt and a re-run** | The recorded timestamps 08:40:35 and 08:44:10 give 3 min 35 s, and the job graph shows no dependency or queue delay: the job's first attempt ran 08:35:12 to 08:41:30 and failed on a flaky test; the 08:44:10 start is the Founder's re-run of attempt 2. My earlier "9 min 6 s" mixed the job's first start with the 08:35 sibling times and misread the re-run | Corrected above. The real finding is reliability: a flaky concurrency test on the critical path cost 6 min 34 s of re-run plus the human wait on two of the last two `main` and PR runs; it is reported to the Business Platform owner, not fixed under WC-233 |

G1 is approved by the Founder (30 December 2026) and added as requirement WC233-R038 under S06.

## 7. WP2 hosted-graph evaluation (30 December 2026, from run 52712701631 attempt 1 job timestamps)

| Question | Measurement | Decision |
|---|---|---|
| Is admission blocked by runner supply? (S03, F04) | Run started 08:33:44; plan 08:34:07 to 08:34:21; the five supplies finished by 08:35:06 (Python last, 26 s); C-065, C-059 and C-066 started 08:35:12 to 08:35:28 and C-059 finished 08:36:01, that is 88 s to start and 2 min 17 s to finish | The 2.5 to 3.2 minute wait of the baseline was a cold-supply run. Warm, admission already starts at 1 min 28 s and the local preflight is first. A separate Python-only supply would save about 30 s warm and more cold, but the supply workflow publishes one artifact per runner (`wc104-runner-python`) and uses an empty-matrix-unsafe fan-out; a second supply collides or leaves a skipped `needs` chain. **Not implemented**: the saving is smaller than the required-check risk. Revisit only if hosted measurements on cold supply show admission above two minutes |
| Is CodeQL late? (S10) | CodeQL started 08:34:27, 6 s after the plan; C# analysis 6 min 7 s, Python 4 min, JavaScript 2 min 43 s | It already starts with the plan, so starting earlier gains seconds. C# analysis is the longest hosted job of that attempt; shortening it needs an exclusion (D5: none) or a build mode change, neither authorised. Left as it is |
| Is there one version-controlled CodeQL configuration? | No (queries were inline) | Added `.github/codeql/codeql-config.yml` with the same `security-and-quality` suite and **no** `paths-ignore` or filters; the workflow uses it; a test pins this; a change to it is a global trigger and runs the full analysis |
| Lane internals of the 378 s Azure lane | Hosted job logs return 404 for completed runs with this token, so lane step durations are not readable now | The lane script already prints `STARTED` and `COMPLETED duration_seconds` per lane. The profile is captured from the branch PR run, and from the closing `main` run |
