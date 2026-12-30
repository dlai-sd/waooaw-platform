# WC-233 - CI/CD optimization and engineering productivity transformation (PROPOSED NUMBER)

## Record Control

| Field | Value |
|---|---|
| Office | Platform IT Expert (Office 10, INST-010) prepares this contract; the Founder accepts and merges |
| Status | **PREPARED FOR FOUNDER AUTHORISATION. PRODUCTIVE IMPLEMENTATION NOT AUTHORISED.** No workflow, script, Dockerfile, policy or setting is changed by this contract's preparation |
| Number | **WC-233 proposed.** `SPRINT-REGISTRY.md` ends at WC-232, no `WC-233` exists on `origin/main`, in a branch name or in an open pull request. WC-168 to WC-173 stay reserved. The handover's "do not assume WC-233" was honoured by checking the live registry |
| Roadmap | Not listed in `ROADMAP.md` (Iteration 1 is current). Taking this work is a **roadmap deviation that needs the Founder's written approval** (FR-006). `ROADMAP.md` is not edited by this contract |
| Source brief | `tests/Inputs/WAOOAW-CICD-Optimization-PIE-Handover-v1.1.md` (sha256 `745e36258532f80b66d659691e82a57912d3a618792e50360b4a6c6bffe289da`, 213 lines, read in full). Findings F01 to F08, stories S01 to S10 and acceptance criteria AC01 to AC22 are carried forward unchanged in meaning |
| Main baseline | `origin/main` `fd68585bba63848e2049d3c3d30b3f37d2a1d253` (PR #769 merged), the same snapshot the brief examined. Re-verified on 30 December 2026 |
| Process control | `validation/process-control.yaml` r025-5bbcd14ee053 |
| Non-negotiable constraint | `deploy.yaml` stays the sole deployment mechanism for Demo, UAT and Production. Its dispatch authority, signed exact-seven release manifest, immutable digests and environment isolation are not weakened (section 4) |
| Ledger | `work-contracts/WC-233-requirements.yaml` (`WC233-R001` to `WC233-R037`) |
| Implementing office | Platform IT Expert, after explicit Founder authorisation in the session that implements |

## Outcome

One routine change travels from consolidated local testing to a release-ready `main` without repeating work that an exact-input
evidence record already proves, with the first actionable failure inside two minutes, and with every existing governance,
security and release-integrity control unchanged or stronger. The closing sentence of the programme is the brief's:
**validate once, build once, verify evidence, promote by digest, deploy with authority.**

## 1. Verified findings (independent of the brief)

Method: workflow and script text at `origin/main`, hosted job timings from the GitHub Actions API for runs 52694772705 (PR CI),
52694772661 (PR Code Quality), 52357546795 (previous `main` CI) and 52418988844 (Demo deployment), and the local precheck
manifest for head `3214c32d` on the same day. Settings that need administrator rights returned HTTP 403 to this session.

| Id | Brief finding | Status | Evidence | Story |
|---|---|---|---|---|
| F01 | `prepare_pr_body.sh` runs in the full runner | **Confirmed** | `scripts/prepare_pr_body.sh` ends `docker compose --profile test run ... test-runner python scripts/prepare_pr_body.py`; `test-runner` is `waooaw-platform-test-runner-full` (7.58 GB; Playwright, .NET, Node, Temporal, Docker). The orchestrator only needs Python, git, gh and the Docker CLI; gates already start their own specialised runners | S02 |
| F02 | Implementation testing and PR preparation overlap | **Confirmed and quantified** | Prepare ran 7 gates (gitleaks, scripts, TypeScript dependency scan, dotnet quality, TypeScript quality, web tests, Business Platform tests) in 8 min 14 s (06:45:23 to 06:53:37). Six of them also run on hosted CI. Evidence from a consolidated Docker run is not produced under the prepare contract, so prepare reruns it | S02 |
| F03 | `ci.yaml` and `code-quality.yaml` duplicate preflight, plan and runner supply | **Confirmed** | Each starts a 64 s to 68 s static preflight, one plan and five runner-supply jobs: 7 preparation jobs each, 14 for PR #770. 50 + 19 = 69 hosted job-minutes on that PR | S04 |
| F04 | Cheap admission waits for runner supply and plan | **Confirmed** | C-059, C-065, C-066 start 06:30:01 and commitlint 06:30:46 for a run that began 06:27:32: 2.5 to 3.2 minutes of waiting for a 37 to 57 s check | S03 |
| F05 | Promotion is optional; candidate built twice; attestation and permissions unverified | **Confirmed in part** | Variable `WAOOAW_IMAGE_PROMOTION` is unreadable (403) but run 52694772705 shows "Log in to GHCR for the validated candidate" and "Publish the validated candidate image" **skipped**, so promotion is off in practice. The workflow rebuilds with a second `docker/build-push-action`. Scan subject on PR is the local image id, not a published digest. Attestation verification before promotion is not implemented. Package permission scope is **not verified** | S05 |
| F06 | `main` schedules seven service plus two runner publications | **Confirmed** | Run 52357546795: seven `Publish Docker image` jobs (72 s to 415 s) and two `Publish runner image` jobs, then seven Trivy jobs | S06 |
| F07 | Candidate identity is `HEAD^{tree}` | **Confirmed** | `scripts/image_promotion.sh key` prints `git rev-parse HEAD^{tree}`. Runner images already use a content identity, so a precedent for component fingerprints exists | S05 |
| F08 | Docker COPY boundaries, repeated compile, no pnpm cache, duplicate public COPY | **Confirmed** | `src/business-platform/Dockerfile` copies `src/` whole (line 10) after a restore layer; `web/Dockerfile` has `COPY web/ .`, no cache mount, and `COPY --from=build /app/public ./public` twice (lines 31 and 32). The other five Dockerfiles are listed in the story and **not yet inspected** | S07 |
| Gaps | Branch protection, code-scanning setup, repository variables, alerts | **Not verified: HTTP 403 to every settings endpoint** | Founder decision D2 supplies read access or the output | S01, S10 |

### 1.1 Findings the brief does not contain

| Id | Finding | Evidence | Consequence |
|---|---|---|---|
| N01 | **The hosted critical path is the Business Platform .NET test job, not the image builds.** | PR run: preflight 64 s, plan 15 s, runner supply to about 60 s, then `test-dotnet business-platform` 409 s; run ends 9 min 49 s. Image builds (41 s to 86 s) and CodeQL (161 s to 352 s) finish earlier. 394 s of the 409 s is one catalog gate | A ten-minute target is reached by sharding or compile-reusing that suite and trimming the roughly 2 minute serial front end. Build and publication work saves money and runner-minutes, not elapsed time, until those two are fixed |
| N02 | `main` rebuilds the .NET validation runner on a registry miss. | `main` run: `Supply dotnet validation runner` 183 s, of which 155 s is "Build and publish one runner on trusted miss"; the PR run resolved it in 26 s. PRs publish `candidate-<sha>-<identity>`; `main` resolves only `identity-<digest>` | Promote the PR's validated runner to the identity tag (same digest) on merge: about 3 minutes off the `main` critical path (12 min 49 s) |
| N03 | Publication is not on the `main` critical path either. | `main` seven publishes finish by about 18:31:30; the last test finishes 18:35:33 | Build-once (S05, S06) is a cost and reliability story. It still matters, because it is the precondition for identical-tree reuse (D3) |
| N04 | Deployment, not CI, is the largest single block of the Founder's journey. | Environment Deployment run 52418988844: 44 min 49 s, of which `Apply demo` 37 min 7 s, `start-broker` 3 min 21 s, `cleanup-private` 2 min 49 s, `verify` 2 min 15 s | The brief measures deployment separately. S08 is kept P2 and profile-first, but it is the first place to look if the Founder's 60 minutes includes deployment |
| N05 | Code Quality runs only on pull requests and weekly, not on `main`. | `code-quality.yaml` triggers `pull_request` and cron `0 0 * * 0` | Not a regression and not widened. Merging it into the CI plan (S04) must keep this behaviour exactly |
| N06 | Four digest-bound control sources are in scope: `scripts/prepare_pr_body.py`, `architecture/reference/dockerfiles/Dockerfile.test-runner`, `standards/CI-VALIDATION-SPEED-POLICY.md`, `.githooks/pre-push` (plus the office card used for agent-instruction migration). | `validation/process-control.yaml` `source_digests` | Changing them needs a process-control revision bump and refresh. See D6 on whether that is a separate Founder-merged pull request |
| N07 | Local disk is a hard constraint. | `df -h /`: 63 GB, 55 GB used, 5.5 GB free (91%); local runner images already hold about 23 GB | No new local image or CodeQL pack is pulled until a measured disk budget exists. This supports D4 |
| N08 | AC03 may already hold for an unchanged head. | Speed policy V9 and `test_exact_head_evidence_written_by_an_earlier_run_is_reused_and_stale_evidence_is_not` | S01 measures it first; S02 closes the real gap (evidence from consolidated testing, not only from prepare) |
| N09 | The brief's four stages do not each rerun every gate: the repeated work is local prepare against hosted PR CI (six gates) and hosted PR CI against `main` CI (the same full suite, V7). | Section 1 F02 and the two runs above | D3 is the only way the ten-minute journey and V7 both hold |

## 2. Measured baseline (one observation, not a benchmark)

| Measure | Value | Source |
|---|---|---|
| Local prepare, 7 gates, head `3214c32d` | 8 min 14 s | `.git/waooaw/prechecks/<head>/precheck-manifest.json` |
| Hosted PR "CI - Build & Test" | 9 min 49 s wall, 50 job-minutes | run 52694772705 |
| Hosted PR "Code Quality" (parallel) | 7 min 38 s wall, 19 job-minutes | run 52694772661 |
| Hosted `main` CI | 12 min 49 s wall, 80 job-minutes | run 52357546795 |
| Critical path, PR | preflight 64 s, plan 15 s, runner 26 s plus queue, Business Platform tests 409 s, QA 10 s | run 52694772705 |
| Critical path, `main` | preflight 19 s, plan 15 s, dotnet runner 183 s, Business Platform tests 421 s, attest 18 s, QA 9 s | run 52357546795 |
| CodeQL per language (hosted, build-mode none, `security-and-quality`) | csharp 352 s, python 316 s, javascript 161 s, all off the critical path | run 52694772705 |
| Demo deployment | 44 min 49 s (Apply 37 min 7 s) | run 52418988844 |
| Automated sum today, local prepare plus PR CI plus `main` CI (no consolidated testing, no Founder wait) | about 30.9 min | sum of the three rows above |

Sample limits: one run each, one warm cache state, queue time not separated. S01 replaces this with at least 10 routine observations
before any improvement is claimed. The Founder's 60 minutes is not reproduced by these numbers; the consolidated local testing time and
waits are the unmeasured remainder, and S01 records them.

## 3. Where this contract challenges the brief

| Brief proposal | Challenge | Resolution |
|---|---|---|
| New "lightweight immutable control-plane executor" (F01, S02) | An image already exists for it: `waooaw-platform-test-runner-python` (1.39 GB, Python, git, buf) and the validation runner family keyed by identity | Reuse the Python runner plus the Docker CLI and `gh`; add no new image family. Specialised runners start only for gates that need them |
| Build and publish work as the main lever for ten minutes | N01 and N03 show tests and the serial front end are the lever; publication is off the critical path | Order: S07 and S03 and S04 trimming first for elapsed time; S05 and S06 for cost, reliability and D3 |
| Component-level fingerprints replace `HEAD^{tree}` (F07) | Correct, but keep the tree key as a verified fast path: identical tree means identical inputs | Fingerprint = tree-independent closure; `HEAD^{tree}` equality accepted as a sufficient (never necessary) proof |
| CodeQL local gate as a shift-left candidate | Hosted CodeQL (<= 352 s) finishes before the 409 s test job, so it adds no elapsed time; a local scan costs 3 to 6 minutes, 1 to 2 GB and the 5.5 GB we have | Recommend hosted-only authoritative analysis plus fast lint feedback; local CodeQL is a catalog diagnostic, never default (D4, section 8) |
| Do all validation locally once, then Docker once at the end | Agreed (Founder instruction of 30 December 2026). Workflow changes cannot be fully proven in Docker | One consolidated Docker pass for logic and contracts; hosted runs of this branch's own pull request prove the workflow graph; the five-second static preflight (V11) runs per commit |
| Move expensive gates earlier | Admission must stay independent of runner supply, or it never starts first | S03 gives admission its own minimal path (section 5, S03) |

## 4. `deploy.yaml` interface contract (characterised before any change)

`deploy.yaml` is untouched by this programme except for tests that pin its contract. Characterisation tests are written **first** and
must pass on `origin/main` before any workflow change.

| Side | Contract today | Pin |
|---|---|---|
| Upstream trigger | `workflow_dispatch` only; actors `dlai-sd` and `yk-dlaisd`; ref must be `refs/heads/main`; `prod` is plan-only | existing `tests/pipeline/test_goal006_deployment_inputs.py` plus a new interface test |
| Upstream release selection | Latest `main` SHA must have a **successful `ci.yaml` run, event `push`**; `ci.yaml` must not be renamed, split or re-triggered in a way that changes that lookup | new test: the run lookup and workflow file name |
| Upstream artifact | Unexpired artifact `goal006-exact-seven-release-<main sha>` from that run, holding `registry-release-manifest.json`, evidence and the attestation bundle | new test over `release-manifest` job and `goal006_registry_manifest.py` |
| Downstream consumption | `environment-deployment.yaml` runs `gh attestation verify` on the manifest and on every `oci://` image, requires exactly seven members, deploys by digest | existing `test_goal006_release_simulator.py`, `test_goal006_six_member_packaging.py`, `test_goal006_image_home.py` |
| What may change | How the digests in the manifest were produced (built or carried forward and verified) and how fast. **Nothing in the artifact name, manifest schema, attestation subject, seven-member set or the dispatch authority** | S06 acceptance |

Consequences the design obeys: the carried-forward digests must have been attested by this repository's workflow; the `main` run that
publishes the manifest must still conclude `success` only when every prerequisite listed in `release-manifest` passed (no skipped
mandatory gate); an unchanged-member digest reused on `main` is re-verified (attestation, scan freshness, input fingerprint) before it
enters the manifest.

## 5. Story specification, grouped into work packages

The ten stories are implemented in **seven work packages**, each owning one component area, so no file is touched twice and Docker
qualification happens once (Founder instruction, 30 December 2026). Order matters only where the dependency column says so.

| Package | Stories | Component area (files it owns) | Depends on |
|---|---|---|---|
| WP0 | S01 | Read-only measurement: `scripts/ci_metrics/`, `validation/evidence/wc233/` | none (first, and its results gate WP2 to WP6 sizing) |
| WP1 | S02, local half of S03 | Local control plane: `scripts/prepare_pr_body.sh`, `scripts/prepare_pr_body.py`, `scripts/precheck_orchestrator.py`, `scripts/preflight_changed.sh`, `docker-compose.yml` runner selection, `validation/engineering-validation.yaml` evidence contract | WP0 |
| WP2 | S03 hosted half, S04, hosted half of S10 | Hosted graph: `.github/workflows/ci.yaml`, `code-quality.yaml`, `validation-plan.yaml`, `validation-runner-supply.yaml`, CodeQL configuration, required-status aggregation | WP0; names fixed by D2 |
| WP3 | S05, S06, runner promotion (N02), layer half of S07 | Artifact identity and release: fingerprint module, `scripts/image_promotion.sh`, `ci.yaml` publish and `release-manifest`, the seven service Dockerfiles, runner promotion | WP2 graph shape, D3 |
| WP4 | S07 (suites) | Test-suite speed: Business Platform sharding and compile reuse, coverage aggregation, PostgreSQL fixtures, Web pnpm cache | WP0 (profile); independent of WP1 to WP3 |
| WP5 | S10 (non-hosted half), S08 | CodeQL shift-left (lint rules, catalog diagnostic, evidence schema, specimen audit) and `deploy.yaml` and Azure mirroring review (characterisation plus proven opportunities only) | WP0; WP1 evidence contract; WP3 for S08 |
| WP6 | S09 | Policy, agent instructions, retirement, metrics regression tests, process-control refresh | after parity of WP1 to WP5 |

Implementation order: WP0, then WP1, WP2 and WP4 in parallel, then WP3, then WP5, then WP6. Every package is one or more signed commits
on one branch, each revertable on its own (rollback, section 9). No workflow replacement is retired until its replacement has passed on this
branch's hosted run.

### S01 Baseline and current-state audit (P0, WP0)

Inventory every trigger, gate, hook, runner, dependency and artifact; build the current DAG with timings and trust gaps; reconcile IB-139
and WC-232 (WC-232 changes no workflow or script named here: no overlap). Deliver a reproducible harness that reads workflow run and job
timestamps and the local precheck manifest and writes median, p90, sample size, warm or cold, queue and active time, runner-minutes,
cache and evidence reuse. Collect at least 10 routine observations on synthetic or authorised changes, failures and retries separate.
Exit: reproducible baseline and DAG; gaps recorded. **Closes AC14 (with S09), AC13 evidence.**

### S02 Lightweight control plane, canonical local evidence, validate/prepare/bind (P0, WP1)

(a) Run the prepare orchestrator in the existing Python runner plus Docker CLI, not the 7.58 GB runner; specialised runners start only when a gate needs them. (b) One catalog-driven consolidated-testing command that **produces** evidence under the exact contract prepare consumes (gate id, input digest, runner identity, graph version, base, head, changed-file digest, schema, invalidation), so prepare **verifies** rather than reruns. (c) Separate `validate`, `prepare` and `bind`; `bind` needs only the signed exact head and the review line. (d) Migrate agent instructions (office card, speed policy V9 to V12) in WP6. Reuse is refused for any changed input, runner, graph version, base, head or reuse-forbidden gate (V6). Exit: AC02, AC03, AC09, AC10; no full-runner pull for metadata-only preparation.

### S03 Fail-fast admission (P0, WP1 and WP2)

Local half: the existing preflight stays first. Hosted half: a new `admission` job needs **only** the Python runner resolution and the pull request payload, not the plan, the five runner supplies or any build. It runs C-059, C-065, C-066, commitlint, ledger integrity and the static workflow preflight. Every expensive job gains `needs: admission`. Negative fixtures prove no build, test or scan job starts when admission fails. Existing job names are kept so required-check names do not change. Exit: AC01.

### S04 One hosted plan, affected fan-out, status aggregation (P1, WP2)

Fold Code Quality's PR jobs into the one plan and one runner resolution of `ci.yaml`, preserving job names and the no-run-on-`main` behaviour (N05). `code-quality.yaml` shrinks to the weekly full run and reuses the same plan. Plan and static preflight run in parallel; runner supply is limited to the runners the plan names. A single aggregator job reports the required status; a legitimately inapplicable path still reports (no stranded required check). Concurrency cancellation stays. Exit: AC13, AC15. Not switched until D2 gives the required check names.

### S05 Fingerprints, trusted candidate, exact-digest scan, attestation, promotion (P0, WP3)

(a) `scripts/` fingerprint module: component source, lockfiles, consumed shared libraries and generated contracts, Dockerfile and build arguments, toolchain and base digest, security refresh key, transitive closure from the existing impact graph; unknown input broadens. (b) PR builds **once**, pushes the candidate by digest, scans that digest, and records an attestation binding fingerprint to digest. (c) Promotion verifies candidate trust (built by this repository's trusted workflow on a same-repository PR; fork PRs never publish), scan freshness and fingerprint on the merged inputs; otherwise rebuild or fail closed with a recorded reason. (d) Permissions: `packages: write` only on the candidate job and only for same-repository PRs; no widening. (e) The promotion variable ceases to be a switch: the path is on, and its failure modes are tested. Exit: AC04 to AC09.

### S06 Main release assembly with verified carry-forward (P1, WP3)

`main` verifies merged inputs, then assembles the seven-member manifest from published digests of changed members plus carried-forward digests of unchanged members, each re-verified (attestation, scan age, fingerprint). Runner images promote by identity tag (N02). Publication is separated from merge validation. The `release-manifest` job's prerequisites, artifact name, schema, attestation subject and seven members are unchanged (section 4). Exit: AC06, AC10 to AC12. D3 decides whether `main` may reuse hosted PR test evidence on an identical merge tree.

### S07 Expensive suites and Docker layers (P2, WP3 layers, WP4 suites)

Profile Business Platform first (394 s catalog gate): sharding, restore and compile reuse, PostgreSQL fixtures (V2 to V5 unchanged), coverage aggregation across shards with 90% line and 80% branch thresholds unchanged (V7), runner sizing only after elimination of work. Dockerfiles: narrow `COPY src/` in Business Platform, remove the duplicate public COPY, add a pnpm cache mount to Web, keep `SECURITY_REFRESH` daily freshness (security refresh stays a distinct, early layer). Inspect all seven service Dockerfiles and the infrastructure runner files before any claim of complete impact coverage. Exit: measured improvement with no coverage or isolation regression.

### S08 `deploy.yaml`, Azure mirroring, unchanged revisions (P2, WP5)

Characterise (section 4), profile the 37-minute Apply step, and implement only proven opportunities (for example missing-digest-only mirroring and skipping revisions whose digest and configuration are unchanged) with authority. Not in the ten-minute budget (separate measurement). UAT and Production are not touched. Exit: AC12, and Demo deployment through `deploy.yaml` (R035).

### S09 Policy, instructions, tests, retirement (P0 throughout, WP6)

Amend the speed policy (new rules only; V7 unchanged unless D3 is ratified), office card, `AI-RESOURCE-GOVERNANCE` references and process tests; add performance regression tests over the metrics harness; retire every superseded script, workflow path, instruction and stale test after its replacement has passed, recorded in a retirement ledger with the removing commit. Process-control refresh last (D6). Exit: AC14, AC15.

### S10 CodeQL shift-left and authoritative hosted analysis (P0, WP2 and WP5)

See section 8. Exit: AC16 to AC22.

## 6. Strategic plan: combining similar items for time and cost

| Combination | What is merged | Saving |
|---|---|---|
| One edit pass per file family | The seven work packages above: `ci.yaml` and the sibling workflows are edited once (WP2, WP3 add disjoint jobs in sequence), Dockerfiles once (WP3), `prepare_pr_body.*` once (WP1) | No file is reopened by a later story; one review per component area |
| One Docker qualification | All stories implemented first; **one** consolidated Docker run executes the new and changed tests for every package: `tests/pipeline` (policy, evidence reuse, interface, negative fixtures), `tests/validation_control`, metrics harness tests, Business Platform shard and coverage aggregation, Web build with cache, workflow lint | Runner images pulled and built once; a single failure list; the brief's per-story Docker cost avoided |
| Per-commit cheap check only | `scripts/preflight_changed.sh` (about 5 s, Docker, V11) per commit | Static mistakes caught without a story-level Docker run |
| One hosted qualification | The branch's pull request run exercises the new graph for real; shadow comparison against the old path exists only inside that run and is removed with the old path | No standing duplicate pipeline |
| One benchmark campaign | S01 baseline, WP4 before and after, S06 and S10 comparisons share the same synthetic changes and the 10+ observations | The benchmark dataset is built once |
| One CodeQL evidence design | S10 uses the S02 evidence contract and the S04 plan; no second script chain | No isolated heavyweight gate |
| One process-control refresh | Digest-bound edits (N06) are batched into the final commit | One revision bump |

What cannot be combined: the characterisation tests for `deploy.yaml` run **before** any workflow change (they must pass on
unchanged `main`), and the Demo deployment runs after the merge on `main` (it deploys the merged release).

## 7. Performance budgets (proposed; replaced by measured numbers at S01)

| Stage | Baseline | Budget | Notes |
|---|---|---|---|
| Commit | hook does nothing, commit-msg only | 1 to 5 s | unchanged |
| Admission (hosted) | 2.5 to 3.2 min before C-059 and commitlint start | first failure <= 60 s from start; <= 2 min including queue | AC01 |
| Plan plus runner resolution | 64 s + 15 s + 26 to 183 s in series | parallel with admission; <= 45 s | |
| Local prepare with valid evidence | 8 min 14 s | < 60 s; bind < 10 s | AC02, AC03 |
| Hosted PR validation (wall) | 9 min 49 s | <= 7 min p90 (Business Platform suite is the path) | AC11 |
| `main` CI | 12 min 49 s | <= 8 min under V7 as written; <= 4 min if D3 is ratified | |
| Docs-only | not measured | <= 2 min, no application image built | AC04 |
| Single component | not measured | <= 6 min, one image built | AC05 |
| Deployment | 44 min 49 s | measured separately | S08 |

Honest result under V7 as written: a PR run of 7 minutes plus a `main` run of 8 minutes is about 15 minutes of automated time, not 10.
Ten minutes needs either D3 or a materially faster Business Platform suite than the 3 minutes assumed here. The contract reports whichever
is measured and presents the gap; it does not move work outside the measured window.

## 8. CodeQL within the programme (S10, AC16 to AC22)

Current state (verified from workflow text and run 52694772705): `ci.yaml` job `sast` runs `github/codeql-action` v4 for csharp, python
and javascript, `build-mode: none`, `queries: security-and-quality`, in a matrix, started after the validation plan, on every pull request
and on `main`. There is no `.github/codeql` configuration file. Trivy SARIF is uploaded through the same action. **Not verified**: whether
GitHub default setup is also enabled (duplicate scans), whether alerts block merges, open alerts and licence terms (all 403 or external).

| Layer | Decision |
|---|---|
| Implementation | Language-native lint (Biome, ruff, analyzers) extended only for recurring, supported patterns proven from historical alerts; no blanket regex bans (AC19) |
| Commit | No change (1 to 5 s) |
| Consolidated local validation | A catalog gate `codeql-diagnostic` on demand or policy-selected for high-risk changes; never run by prepare or bind (AC18). Runs only after a measured disk budget exists; otherwise "local diagnostic not run" is reported and hosted analysis remains the only PASS |
| Hosted PR | One version-controlled configuration (`.github/codeql/codeql-config.yml`), explicit languages and query suite, full source context per language, one required status even for inapplicable changes; scheduled and `main` full analysis kept |
| Impact selection | Whole-language analysis only; a language is skipped only when the plan proves no input of that language or its shared closure changed; query or config or shared-library change broadens; never a diff-only scan (AC17) |
| Evidence | Local or hosted result records analysed revision, languages, build mode, tool and pack versions, configuration digest, runner identity, SARIF digest and policy outcome; missing, failed, stale or untrusted analysis is never PASS (AC20); hosted results are never replaced by local SARIF |
| Specimens | `validation/evidence/**` has 447 tracked files. First prove whether any is consumed by product build, runtime or privileged automation (S10 audit); exclude nothing without D5 |

Early time-to-alert is improved by starting CodeQL with admission (it needs no plan output once language impact is a static rule) and by
the S04 cancellation of superseded runs, not by new local cost. Net comparison (hosted-only against selective local plus hosted, warm
and cold, wall, compute, peak disk) is recorded for AC22. Expected from the baseline: hosted-only wins because CodeQL is off the critical
path.

## 9. Risks, rollback and qualification

| Risk | Control |
|---|---|
| Breaking `deploy.yaml` through `ci.yaml` changes | Section 4 tests first; `ci.yaml` filename, `push` run, `release-manifest` prerequisites and artifact name pinned; Demo deployment at closure proves it end to end |
| Required check names unknown (403) | Job names retained; aggregator added before any rename; D2 |
| Fork or untrusted PR gaining credentials | Candidate publish only for same-repository PRs; no `pull_request_target`; evidence issuer and revocation rules in the evidence schema; forged-evidence negative tests (AC09) |
| Coverage or isolation loss when sharding | Aggregated thresholds identical; V2 to V5 tests retained; per-shard evidence |
| Stale carried-forward digest | Re-verification on `main`; fail closed to rebuild |
| Metrics hide queue time | Queue, active and elapsed reported separately; Founder-wait excluded and included both shown |
| Local disk exhaustion | N07: no pull or build before a budget; cleanup limited to the tool's own cache |
| Process-control drift | WP6 refresh; `verify_process_control.py --check` in the consolidated run |

Rollback: every work package is a separate signed commit, so `git revert` returns the previous workflow; the last known-good `ci.yaml`
at `fd68585b` is the recorded fallback, and the last good release manifest artifact (90-day retention) stays deployable by digest.
Roll back on an integrity failure, a missing required check, a wrongly promoted artifact or an unexplained material regression.
Governance is never disabled to roll back. Rollback is rehearsed on this branch's pull request, not in UAT or Production.

Qualification sequence: (1) characterisation tests on unchanged `main`; (2) per-commit five-second preflight; (3) **one** consolidated Docker
pass after all packages are implemented; (4) hosted run of the branch pull request; (5) benchmark campaign of at least 10 routine and the
required scenario observations (`tests` matrix of the brief, section 6, plus the S10 scenarios) on synthetic or authorised changes;
(6) Founder merge; (7) `main` CI; (8) authorised Demo deployment through `deploy.yaml`; (9) retirement ledger and final report.

## 10. Traceability

Each finding, story and criterion maps to a requirement in the ledger; each requirement's evidence is a named test path or run URL, filled
at qualification. Nothing is PASS without exact-head evidence.

| Finding | Story | Requirements |
|---|---|---|
| F01, F02, N08 | S02 | WC233-R002, R012, R013, R019, R023 |
| F03, F04, N05 | S03, S04 | WC233-R003, R004, R011, R023, R025 |
| F05, F07 | S05 | WC233-R005, R014, R015, R017, R018, R019 |
| F06, N02, N03, N09 | S06 | WC233-R006, R016, R021, R022 |
| F08, N01 | S07 | WC233-R007, R020, R021 |
| N04 | S08 | WC233-R008, R022, R035 |
| N06, N07 | S09 | WC233-R009, R024, R025, R036 |
| CodeQL | S10 | WC233-R010, R026 to R032 |
| Baseline | S01 | WC233-R001, R037 |
| Cross-cutting | all | WC233-R033 (governance parity), R034 (deploy.yaml interface), R036 (rollback) |

## Canonical Requirement Index

| Requirement | Statement |
|---|---|
| WC233-R001 | S01 reproducible baseline, current-state DAG, gate inventory, timing and trust gaps recorded; IB-139 and WC-232 reconciled |
| WC233-R002 | S02 lightweight control plane, canonical consolidated-testing evidence, separate validate, prepare and bind, no full runner for metadata-only preparation |
| WC233-R003 | S03 fail-fast admission that needs no runner supply, plan or build, with negative fixtures |
| WC233-R004 | S04 one hosted plan and runner resolution, affected fan-out, one required status aggregation, cancellation, Code Quality behaviour preserved |
| WC233-R005 | S05 complete component fingerprints with transitive closure, deterministic and omission-resistant |
| WC233-R006 | S06 main release assembly with verified carry-forward digests and runner promotion by identity |
| WC233-R007 | S07 expensive suites and Docker layers improved with measured results and no coverage or isolation regression |
| WC233-R008 | S08 `deploy.yaml`, Azure mirroring and unchanged revisions reviewed; only proven opportunities implemented with authority |
| WC233-R009 | S09 speed policy, agent instructions, process tests, retirement and metrics regression tests |
| WC233-R010 | S10 CodeQL shift-left and authoritative hosted analysis per section 8 |
| WC233-R011 | AC01 invalid commit, PR metadata or ledger detected within 60 seconds of admission starting; first actionable CI failure within 2 minutes including queue where feasible |
| WC233-R012 | AC02 PR preparation under 60 seconds when valid evidence exists |
| WC233-R013 | AC03 rebinding an unchanged validated candidate under 10 seconds with required review intact |
| WC233-R014 | AC04 docs-only changes build no application image |
| WC233-R015 | AC05 single-component changes build only affected images |
| WC233-R016 | AC06 unchanged release members reuse verified immutable digests |
| WC233-R017 | AC07 exact published candidate digest scanned and attested, promotion verifies both |
| WC233-R018 | AC08 shared contract changes invalidate all dependent components |
| WC233-R019 | AC09 invalid or untrusted evidence rejected, safe fallback tested |
| WC233-R020 | AC10 coverage thresholds and constitutional controls unchanged, governance parity proven |
| WC233-R021 | AC11 routine incremental automated delivery within 10 minutes at the agreed percentile (proposed p90), exceptions and V7 constraints reported |
| WC233-R022 | AC12 existing `deploy.yaml` operational and the signed exact-seven contract preserved |
| WC233-R023 | AC13 no duplicate expensive gate execution without a recorded reason |
| WC233-R024 | AC14 performance regressions visible through persistent metrics and regression tests |
| WC233-R025 | AC15 one authoritative engineering workflow documented and enforced, superseded paths retired |
| WC233-R026 | AC16 one authoritative CodeQL configuration, documented local and hosted parity, required hosted security checks enforced |
| WC233-R027 | AC17 impact selection preserves cross-file and transitive analysis, negative fixtures prove no unsafe diff-only scanning |
| WC233-R028 | AC18 no mandatory heavyweight local CodeQL on routine prepare or bind, local diagnostics through the catalog within a safe disk budget |
| WC233-R029 | AC19 recurring supported security patterns get fast actionable lint feedback without blanket false-positive rules |
| WC233-R030 | AC20 missing, failed, stale or untrusted mandatory analysis cannot yield PASS, severity and baseline semantics tested |
| WC233-R031 | AC21 any non-shipping exclusion is approved, narrow, audited and leakage-tested, otherwise existing coverage remains |
| WC233-R032 | AC22 before and after CodeQL timings, peak disk, runner-minutes and critical path show net improvement or document unresolved constraints for the Founder |
| WC233-R033 | Governance parity matrix: signed commits, exact-head binding, C-059, C-065, C-066, commitlint, ledger integrity, trusted runner identity, environment security, branch protection unchanged or stronger |
| WC233-R034 | `deploy.yaml` upstream and downstream interface characterised and pinned by tests that pass on unchanged `main` before any workflow change |
| WC233-R035 | Mandatory closure: successful authorised Demo deployment through `deploy.yaml`; UAT and Production untouched |
| WC233-R036 | Staged rollout, known-good workflow and manifest rollback path rehearsed in authorised non-production scope, with no governance disabled |
| WC233-R037 | Benchmark dataset (at least 10 routine observations, median and p90, cold and warm, queue and active, failures separate), AC ledger, current and target DAGs and final performance report |

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** NO

This programme changes engineering delivery only. It adds no customer surface, agent skill, prompt or channel.

## 11. Founder decisions required

| Id | Decision | Recommendation and evidence |
|---|---|---|
| D1 | Authorise WC-233, the roadmap deviation from Iteration 1, one branch and one pull request in seven signed work-package commits, and the grouped single Docker qualification | Recommend yes. Precedent: WC-170 and WC-232 |
| D2 | Provide read access or output for branch protection and rulesets (required check names), code-scanning default setup and alerts, repository variables (`WAOOAW_IMAGE_PROMOTION`, `WAOOAW_IMAGE_REFRESH_EPOCH`) and package permissions | Needed before S04 renames or aggregation and before S10 setup decisions; every call returned 403 to this session. Until then job names stay unchanged |
| D3 | Amend V7 to allow `main` to reuse hosted PR test evidence when the merge tree equals the validated tree (nightly full suite stays) | Recommend ship S01 to S07 first, measure, then decide. Without D3 the journey is about 15 minutes (section 7); with it about 11 to 12 |
| D4 | Mandatory local CodeQL | Recommend **no**: hosted CodeQL is off the critical path and local needs 1 to 2 GB on a 5.5 GB-free machine |
| D5 | Any specimen exclusion under `validation/evidence/**` | Recommend none until the S10 audit proves non-consumption |
| D6 | Process-control refresh for N06 files inside this pull request or in its own Founder-merged pull request | Prior practice in this repository is a separate pull request; the verifier itself only needs a revision bump. Recommend one final commit here unless you want it separate |
| D7 | Demo deployment authority for closure through `deploy.yaml` (plan, then apply), and whether the Apply step may be profiled | Needed at closure only; no UAT or Production |
| D8 | No new runner purchase or spend | Recommend none; eliminate work first |

## Definition Of Done

Every requirement `WC233-R001` to `R037` is PASS at the exact candidate commit with named evidence (test id, run URL, measurement, artifact),
the consolidated Docker run and the hosted run are green, the benchmark meets the section 7 budgets or the Founder records an exception, no
superseded path or instruction remains (retirement ledger), Demo is deployed through `deploy.yaml` from the merged release, author review is
bound to the final head, and the pull request is handed to the Founder. No unmet criterion is closed without a written Founder exception.

## Stop Conditions

Stop and report if: the Founder has not authorised implementation; any change would alter the `deploy.yaml` dispatch authority, manifest
schema, attestation subject, seven-member set or environment isolation; a gate would be skipped but reported as PASS; evidence reuse would
cross a trust boundary (local to hosted, fork to trusted); a coverage threshold, V7 or a required check would be lowered without Founder
authority; disk headroom drops below a measured budget; the characterisation tests do not pass on unchanged `main`; UAT or Production
action would be needed.
