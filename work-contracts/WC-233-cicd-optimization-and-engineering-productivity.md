# WC-233 - CI/CD optimization and engineering productivity transformation (PROPOSED NUMBER)

## Record Control

| Field | Value |
|---|---|
| Office | Platform IT Expert (Office 10, INST-010) prepares this contract; the Founder accepts and merges |
| Status | **APPROVED BY THE FOUNDER (30 December 2026) AS A STRATEGIC ENGINEERING PRODUCTIVITY INITIATIVE. IMPLEMENTATION AUTHORISED INCREMENTALLY** under existing governance. Reserved to the Founder and not authorised: ratification of the V7 amendment (D3), any security exclusion, any repository security-setting or permission change, any spend, and any expansion of deployment authority |
| Number | **WC-233 approved.** `SPRINT-REGISTRY.md` ends at WC-232, no `WC-233` exists on `origin/main`, in a branch name or in an open pull request. WC-168 to WC-173 stay reserved |
| Roadmap | Not listed in `ROADMAP.md` (Iteration 1 is current). **Roadmap deviation approved in writing by the Founder on 30 December 2026 (FR-006).** `ROADMAP.md` is not edited by this contract; the approval is recorded here, as WC-232 recorded its own |
| Source brief | `tests/Inputs/WAOOAW-CICD-Optimization-PIE-Handover-v1.1.md` (sha256 `745e36258532f80b66d659691e82a57912d3a618792e50360b4a6c6bffe289da`, 213 lines, read in full). Findings F01 to F08, stories S01 to S10 and acceptance criteria AC01 to AC22 are carried forward unchanged in meaning |
| Main baseline | Rebased on 30 December 2026 onto `origin/main` `8a9d68206c9a29d849ede418a5bfd5e97eb71b65` (PR #770 merged; its `main` CI run 52699790174 succeeded on attempt 2 after an intermittent Business Platform test failure on attempt 1). The brief's snapshot was `fd68585bb`. After the rebase, evidence was re-established, not carried forward: the protected-boundary record was regenerated on the new base (`deploy.yaml` digest identical; `infrastructure/terraform/phase2/modules/workload/feature-settings.tf`, its `.tftest.hcl` and `scripts/goal006_deployment_inputs.py` changed on `main` through #770, none by WC-233, and `git diff origin/main..HEAD` shows no protected path changed by this branch), the 287 interface and boundary tests were re-run on the new base, the ledger was revalidated, and the four commits were re-signed |
| Process control | `validation/process-control.yaml` r025-5bbcd14ee053 |
| Non-negotiable constraint | **`.github/workflows/deploy.yaml` is a protected architectural boundary** and the sole deployment mechanism for Demo, UAT and Production. WC-233 does not modify it, and does not indirectly alter deployment behaviour through the deployment engine, `scripts/goal006_*`, `infrastructure/`, environment configuration or deployment authorisation controls. Baseline digest of `deploy.yaml`: `34d4cabe95d7c3a47d17b8dae815471f45de2a3ec52f074f0d9e21c9904dc76d`, recorded with the other protected digests in `validation/evidence/wc233/protected-deployment-boundary.json` and verified by `scripts/ci_metrics/protected_boundary.py verify` at every work package and at closure. Deployment performance is assessed read-only (`validation/evidence/wc233/deployment-assessment.md`) and any optimisation needs a separate Work Contract and Founder authorisation (section 4) |
| Founder decisions | 30 December 2026: D1 approved; D2 read-only access in principle; D3 direction accepted, amendment not ratified; D4 no mandatory local CodeQL; D5 no exclusions; D6 process-control refresh inside WC-233 if governance permits; D7 conditional Demo deployment through `deploy.yaml`; D8 no spend. Section 11 records each |
| Ledger | `work-contracts/WC-233-requirements.yaml` (`WC233-R001` to `WC233-R039`; R039 added under S09 on the Founder mandate of 30 December 2026; R038 added under S06 on Founder approval of G1, 30 December 2026) |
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
| N10 | **`tests/pipeline` is not run as a suite in CI.** Only pipeline tests that a catalog gate names run; the init-chain ratchet `test_wc124_init_chain_lint.py` is named by none and **fails on `main`** (five findings, reproduced in Docker). | `validation/engineering-validation.yaml` (no gate names it); `deployment-assessment.md` section 8.1 | WC-233's own new tests (`test_wc233_*.py`) would never run in CI either. WC-233 wires them into a hosted catalog gate (S09, R034). The init-chain ratchet is wired by the deployment Work Contract with the SQL correction |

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
| Do all validation locally once, then Docker once at the end | Partly superseded by the Founder correction of 30 December 2026: each work package is qualified in Docker (targeted, with negative and interface tests) and one consolidated pass follows | Section 6; hosted runs of this branch's own pull request prove the workflow graph; the five-second static preflight (V11) runs per commit |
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
| What may change | How the digests in the manifest were produced (built or carried forward and verified) and how fast, in `ci.yaml` and its producers only. **Nothing in `deploy.yaml` (digest pinned), the deployment engine, `scripts/goal006_*`, `infrastructure/`, the artifact name, manifest schema, attestation subject, seven-member set, registry permissions, environment authorisation or the dispatch authority** | S06 acceptance; `protected_boundary.py verify` |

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
| WP5 | S10 (non-hosted half), S08 | CodeQL shift-left (lint rules, catalog diagnostic, evidence schema, `validation/evidence/**` consumption audit) and the **read-only** deployment assessment (no deployment file is edited) | WP0; WP1 evidence contract; WP3 for the carry-forward finding |
| WP6 | S09 | Policy, agent instructions, retirement, metrics regression tests, process-control refresh | after parity of WP1 to WP5 |

Implementation order: WP0, then WP1, WP2 and WP4 in parallel, then WP3, then WP5, then WP6. Every package is one or more signed commits
on one branch, each revertable on its own (rollback, section 9). No workflow replacement is retired until its replacement has passed on this
branch's hosted run.

### 5.1 Work-package dependency map and sequencing changes (30 December 2026)

```
WP0 baseline, boundary, interface pins   [done, a5d070b69]
  |-- WP4 Business Platform profiling (read-only, started now: no dependency)      -> WP4 implementation after WP1 evidence contract is fixed
  |-- WP1 local control plane (S02, S03 local)  --------------------------------+
  |-- WP2 hosted graph (S03 hosted, S04, S10 hosted)  ---------------------------+--> WP3 artifact identity and release (S05, S06, D3 package)
                                                                                 +--> WP5 CodeQL non-hosted, deployment assessment (assessment done)
                                                                                      \--> WP6 policy, retirement, process-control refresh (last)
```

| Change | Justification | Obligation kept |
|---|---|---|
| WP4 profiling runs first and in parallel; WP4 implementation is scheduled right after the WP1 evidence contract, ahead of WP2 and WP3 build-out | The 409 to 421 s Business Platform job decides both hosted critical paths (N01); profiling needs nothing else | WP1, WP2 and WP3 obligations are unchanged and each keeps its own targeted qualification; no WP1 to WP3 requirement is deferred, merged or dropped |
| S06 is elevated and split: **S06a digest churn root cause and removal of commit-specific image metadata** moves into WP3 ahead of promotion; **S06b exact-seven assembly** follows | Section 5 digest finding: unchanged members get new digests every release | S06 acceptance now includes the qualification matrix of S06 below |
| Deployment assessment (S08) is delivered now, not at WP5 | Founder clarification; read-only | No deployment implementation; boundary verification at every package |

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

**Impact classification, path level and configuration-key level (Founder direction, 30 December 2026).** Unknown impact stays conservative: an unclassified path or key broadens validation, and
that never changes. A rule is added only after its consumers are proven by search (Dockerfile `COPY`, test fixtures, build and deploy scripts, runtime readers) and after a test proves the rule fails closed.
(a) **Path level:** classify the four paths found on PR #771 (`ARCHITECTURE.md`, `knowledge/index.md`, `infrastructure/platform-settings/**`, `tests/pipeline/**`) and any further path the S01 inventory proves.
(b) **Key level:** for a structured configuration file (`infrastructure/platform-settings/demo.json` and its siblings) a catalog `config_dependencies` section maps each JSON key path to the gates and components that
consume it (for example the two WC-232 switches to the feature-settings Terraform test, the pipeline test that pins them and the deployment-input tests). The planner diffs the file's keys, not the file: a changed key selects
the gates mapped to that key, a **key with no mapping selects everything**, an added or removed key is treated as a change to every consumer of its parent, and a test requires every key present in every settings file to be mapped
or explicitly marked unknown. Key mappings are derived from the real readers, never from names. A file that cannot be parsed, or a diff that touches the structure (not only values), broadens.

**Implemented (30 December 2026; evidence `validation/evidence/wc233/impact-classification-results.md`).** An explicit `config_dependencies` contract in the catalog (readers with roles and `validated_by`, keys that select
**gates only**, never components), a lightweight `quality:settings` gate (schema and propagation, 8.2 s end to end locally) and a lightweight `quality:state` gate (derived-document currency and governance, a strict subset of
`quality:scripts`, which keeps everything), hosted jobs for both, and the previously unwired settings, fast-path, policy and WC-233 tests wired. PR #771: 43 gates and 7 image builds became 7 gates and 0 builds. Unknown impact, malformed or
incomparable configuration, undeclared readers and shared dependencies still broaden everything.

Fold Code Quality's PR jobs into the one plan and one runner resolution of `ci.yaml`, preserving job names and the no-run-on-`main` behaviour (N05). `code-quality.yaml` shrinks to the weekly full run and reuses the same plan. Plan and static preflight run in parallel; runner supply is limited to the runners the plan names. A single aggregator job reports the required status; a legitimately inapplicable path still reports (no stranded required check). Concurrency cancellation stays. Exit: AC13, AC15. Not switched until D2 gives the required check names.

### S05 Fingerprints, trusted candidate, exact-digest scan, attestation, promotion (P0, WP3)

(a) `scripts/` fingerprint module: component source, lockfiles, consumed shared libraries and generated contracts, Dockerfile and build arguments, toolchain and base digest, security refresh key, transitive closure from the existing impact graph; unknown input broadens. (b) PR builds **once**, pushes the candidate by digest, scans that digest, and records an attestation binding fingerprint to digest. (c) Promotion verifies candidate trust (built by this repository's trusted workflow on a same-repository PR; fork PRs never publish), scan freshness and fingerprint on the merged inputs; otherwise rebuild or fail closed with a recorded reason. (d) Permissions: `packages: write` only on the candidate job and only for same-repository PRs; no widening. (e) The promotion variable ceases to be a switch: the path is on, and its failure modes are tested. Exit: AC04 to AC09.

### S06 Main release assembly with verified carry-forward (P0, WP3; elevated by the Founder, 30 December 2026)

**Provenance model (Founder direction, 30 December 2026): build identity and release admission are two different facts and are never merged.**

| Fact | Where it lives | Rule |
|---|---|---|
| **Original build identity** of an image: the commit and run that built it, its input fingerprint, its builder workflow and its attestation | The image's own attestation (`attest-build-provenance`, bound to the digest) and the per-member record `build: {source_commit, run_id, input_fingerprint, attested_at}` | Truthful and immutable. A carried-forward image **keeps** its original build identity; it is never restamped with the current commit or run, and no new attestation claims the current run built it |
| **Release admission** of a digest into this release | The current release manifest (`source_commit`, run id of the current `main` CI run, signed and attested as today) plus a per-member `admission` record: `{disposition: built | carried-forward, verified: {attestation, scan, fingerprint, freshness}, verified_at, verified_by_run}` | The manifest states that **this run verified and admitted** that digest; it does not claim this run built it |
| Security freshness | A fresh Trivy scan of the exact digest in the current run, plus an age limit on the original build tied to the daily refresh epoch | A carried digest older than the freshness window, or failing the fresh scan, is rebuilt |

Compatibility: the existing manifest schema `waooaw.registry-release/v1` and the consumers (`goal006_registry_manifest.py --verify-manifest`, `gh attestation verify` on the manifest and each `oci://` image) are unchanged. The
`build` and `admission` records are carried inside each member's existing `evidence` structure so no required field is added or removed, and the contract tests of section 4 pin that. Whether the existing
verifier tolerates the extra fields is proven by a test before any workflow change; if it does not, the records move to a sibling evidence file in the same artifact instead of the manifest.

**S06a. Digest churn, root cause first.** Proven from six releases (`validation/evidence/wc233/deployment-assessment.md`, 6.2): two releases with no change under any
component, Dockerfile or workflow still produced seven new digests. Causes, each to be isolated by experiment in WP3 before any fix: (1) commit-specific labels
(`org.waooaw.spec_version`, `org.waooaw.build_date`, `org.opencontainers.image.revision`) change the image configuration on every commit; (2) BuildKit
attestations (`provenance: mode=max`, `sbom: true`) and the build-time `created` change the index digest on every build; (3) the daily security refresh (`apt` or
`apk upgrade`) legitimately changes layers across days, a control that is preserved; (4) `main` rebuilds all seven by policy. Direction: remove commit-specific
metadata from the image and carry commit identity in the attested manifest (`source_commit`, run id, and a new per-member `input_fingerprint`), which already binds
commit to digest; fix timestamps (`SOURCE_DATE_EPOCH`) where it makes equal inputs equal; carry forward a prior digest only when the fingerprint matches, the digest's
attestation verifies, and a fresh vulnerability scan of that exact digest passes within the freshness window, otherwise rebuild. The one human use of the label
(release build pack line 104) is replaced by the manifest. WC-141 (digest-gated reuse on merge) is scoped but not implemented: WC-233 reconciles to it and records the
overlap rather than duplicating it.

**S06b. Exact-seven assembly.** `main` verifies merged inputs, then assembles the seven-member manifest from published digests of changed members plus carried-forward
digests of unchanged members, each re-verified (attestation, scan age, fingerprint). Runner images promote by digest with attestation verification (N02, section 11.3),
never by tag. Publication is separated from merge validation. The `release-manifest` job's prerequisites, artifact name, schema, attestation subject and seven members are
unchanged (section 4), and a carried-forward member still appears in `goal006-digest-*`, `goal006-scan-*` and `goal006-attestation-*` so `environment-deployment.yaml`
verification (`gh attestation verify` on the manifest and every `oci://` image) is unchanged.

**Qualification matrix (targeted Docker and hosted, with negative tests):**

| Scenario | Required proof |
|---|---|
| Documentation-only | No image built; seven digests carried forward; manifest valid and attested |
| Single component (isolated Web) | One image built; six carried forward and re-verified; manifest identical for the six |
| Shared dependency (shared library, generated contract, lockfile, base image digest) | Every transitive dependent invalidated and rebuilt; unrelated members carried forward |
| Multi-component | The correct affected set; no member missed, none rebuilt unnecessarily |
| Reuse correctness | A rebuild of equal inputs is never required; a carried digest equals the previously attested digest |
| Invalidation correctness | Changing any input in the fingerprint closure changes the fingerprint and forces a rebuild |
| Negative | Missing or unverifiable attestation, failed or stale scan, fingerprint mismatch, wrong member, tampered manifest: fail closed or rebuild with a recorded reason |
| Compatibility | `test_wc233_deploy_interface.py`, the four `goal006` suites and `protected_boundary.py verify` pass; the manifest validates under `goal006_registry_manifest.py` unchanged |
| Closing Demo | Container Apps latest revision names for the seven members recorded before and after the authorised Demo qualification, so the real effect on revision creation is measured, not assumed |

**R038. Release qualification optimisation (Founder approval G1, 30 December 2026).** `release-qualification` is the longest job of the `main` CI run (517 s on run 52699790174: runner
resolution 76 s, preflight 17 s, then seven parallel lanes, the Azure lane at 378 s deciding the job). Mandatory outcomes, evidence in `validation/evidence/wc233/critical-path-evaluation.md` section 4:

| Outcome | Rule |
|---|---|
| Scope before runners | The change scope (`qualification_change_scope.py`) is evaluated first; the full and Azure runners are resolved or pulled only for lanes the scope selects. A shared path or an empty change list still selects every lane (fail closed) |
| Profile the Azure lane | The 378 s lane (`scripts/run_goal006_local_azure_verification.sh`) is profiled step by step from existing logs and one instrumented run; its internal bottlenecks are named with seconds before any change |
| No redundant execution or set-up | Repeated image resolution, builds and environment set-up across lanes and across the preflight are removed; contention and parallelism (Docker daemon, PostgreSQL, 4 vCPU) are evaluated from measured evidence, not assumed |
| Component evidence and composition | Independently qualified immutable component evidence bound to the S05 fingerprint, plus an exact-seven release composition verification (seven digests, manifest schema, attestations, interface contracts) that runs on every release; platform lanes stay scoped by their existing patterns and stay on every `main` push until V7 is ratified |
| Before and after | Critical path, compute (job-minutes) and reliability (failures and retries, counted separately) are reported before and after, with median, p90 and sample size |

Nothing here narrows `main` qualification, lowers a threshold or touches the deployment boundary.

Exit: AC06, AC10 to AC12. D3 decides whether `main` may reuse hosted PR test evidence on an identical merge tree.

### S07 Expensive suites and Docker layers (P2, WP3 layers, WP4 suites)

**Test architecture and dependency lifecycle investigation (Founder addition, 30 December 2026; executed in WP4; maps to WC233-R007, R020, R021, R037).** Result in `validation/evidence/wc233/bp-test-architecture.md`: .NET is not inherently slower
than Python (unit 6.3 ms, service 11.9 ms, Constitutional Engine 5 ms per test against 18 to 21 ms for Python); 812 real-PostgreSQL tests (10.5% of tests) take 74% of the test time, and about half of a database test is rebuilding the same
schema (391 DDL statements, 0.5 s of 1.2 s; 82 distinct recipes in 256 sampled databases). Ranked opportunities: O1 runner-aware CPU (implemented, below), O2 per-recipe schema templates with per-test clones, O3 one admin connection per lease
and no process-wide pool clearing, O4 longest-class-first ordering, O5 splitting the six longest classes. Constraints that bind every opportunity: every test, assertion and coverage threshold is kept, every test keeps its own database,
real database integration tests are never replaced by mocks, and the cluster reset still proves cleanliness (V4). Each is benchmarked before and after on the fixed representative set named in that document.

**O1 implemented (first, as agreed):** `docker-compose.yml` `test-runner-dotnet` takes `cpus: ${WAOOAW_RUNNER_DOTNET_CPUS:-2.0}`, so every other caller keeps 2.0; the hosted `test-dotnet` job resolves the allocation from the runner it received
with `scripts/validation_control/resolve_runner_cpus.sh` (floor 2, ceiling 4, fail closed on invalid input), exports it and records it in the job summary. Hosted measurement comes before O2 to O5 are decided.

Profile (done: `validation/evidence/wc233/bp-test-profile.md`). Direction accepted by the Founder on 30 December 2026: **runner-capacity-aware resource allocation**, not another fixed limit. The gate's CPU
(and memory) allocation is resolved at run time from the runner the job actually received (for example `cpus` = the runner's CPU count, bounded below by today's 2 and above by an explicit ceiling, with headroom
for the sibling PostgreSQL containers), declared once in `validation/engineering-validation.yaml` as a rule rather than a number, and recorded in the execution evidence so the allocation is part of the
evidence identity. Implemented after the WP1 evidence contract. The hosted result is **measured before any further optimisation of the longest test classes**; those classes are split only if the hosted
measurement shows they are still the critical path, with identical tests, coverage (90.04% line, 81.01% branch today; thresholds 90 and 80 unchanged) and isolation (V2 to V5). No further effort goes to restore,
coverage collection or container start-up unless new evidence changes their priority (profile: 2 s, about 0 s and 17 container starts). Sharding and compile reuse stay options only if the hosted measurement
demands them, and only with a merged-coverage identity proof and a fingerprinted, attested artifact. Dockerfiles: narrow `COPY src/` in Business Platform, remove the duplicate public COPY, add a pnpm cache mount to Web, keep `SECURITY_REFRESH` daily freshness (security refresh stays a distinct, early layer). Inspect all seven service Dockerfiles and the infrastructure runner files before any claim of complete impact coverage. Exit: measured improvement with no coverage or isolation regression.

### S08 Deployment characterisation and read-only assessment (P2, WP5)

**Read-only. WC-233 implements no deployment performance improvement.** Characterise the interface (section 4, protected-boundary digests) and
record the bottlenecks, evidence and optimisation opportunities of the observed 44 min 49 s Demo deployment (Apply demo 37 min 7 s) in the separate
assessment `validation/evidence/wc233/deployment-assessment.md`. Measure only through the Actions API and logs with a read-only token. Opportunities
DO1 to DO6 go to a separate Work Contract if the Founder authorises it. UAT and Production are not touched. Exit: AC12 (interface and manifest
compatibility), the assessment delivered, and the closing Demo qualification through the unchanged `deploy.yaml` (R035).

### S09 Policy, instructions, tests, retirement (P0 throughout, WP6)

Amend the speed policy (new rules only; V7 unchanged unless D3 is ratified), office card, `AI-RESOURCE-GOVERNANCE` references and process tests; add performance regression tests over the metrics harness; retire every superseded script, workflow path, instruction and stale test after its replacement has passed, recorded in a retirement ledger with the removing commit. Process-control refresh last (D6). Exit: AC14, AC15.

**Founder mandate (30 December 2026): process migration and future AI-agent continuity is a mandatory closure deliverable (WC233-R039).** It is not deferrable technical debt. It delivers:

1. One canonical PR preparation entry point (`scripts/prepare_pr_body.sh`, with `scripts/validate_candidate.sh` as its consolidated local validation step), and no other supported preparation path.
2. One authoritative validation and evidence policy (the catalog plus `standards/CI-VALIDATION-SPEED-POLICY.md`), referenced and not restated elsewhere.
3. Generated, exact-head-bound PR content (the prepared body is produced by the script only, bound to worktree and head).
4. Revised agent instructions listing the supported commands.
5. Consistent instructions across every surface in the inventory below.
6. Removal or explicit deprecation, recorded in the retirement ledger, of superseded preparation paths, instructions and tooling.
7. Automated enforcement: tests that fail on stale evidence, unsupported preparation paths, candidate identity mismatch, instruction drift (a stale command mentioned in any inventoried surface) and governance bypass.
8. A fresh-session qualification: an agent with no knowledge of this conversation, given only repository instructions, discovers and follows the process and prepares a representative PR with correct gate selection, valid evidence reuse and compliant exact-head binding. The recorded transcript and evidence are the closure artifact.

Inventory of instruction surfaces to reconcile (initial, from repository discovery; the final list is recorded in `validation/evidence/wc233/instruction-inventory.md`): `.github/copilot-instructions.md`, `.github/pull_request_template.md`, `.github/agent-context/office-*.md` (the Platform IT Expert card is digest-bound), `.github/skills/*` (for example `forward-fix-demo-iteration`), `.githooks/pre-commit` and `pre-push`, `README.md`, `constitution/BOOTSTRAP.md` and `AGENT-ENTRY.md`, `standards/CI-VALIDATION-SPEED-POLICY.md`, `architecture/reference/implementation-working-patterns.md`, `architecture/reference/agents/platform-it-expert-agent.md`, `architecture/reference/pipeline/*`, the work-contract template and handover templates, and the preparation scripts (`prepare_pr_body.*`, `precheck_orchestrator.py`, `run_staged_prechecks.py`, `validate_candidate.sh`, `preflight_*.sh`, `run_platform_state_refresh.sh`). Historical work contracts, reviews and blockers are records, not instructions, and are not rewritten. Constitutional authority and V7 are unchanged; digest-bound files change only in the final process-control refresh (D6).

### S10 CodeQL shift-left and authoritative hosted analysis (P0, WP2 and WP5)

See section 8. Exit: AC16 to AC22.

## 6. Qualification strategy (Founder correction of 30 December 2026)

The seven-work-package structure stands. Implementing everything before qualifying anything does **not**. Every work package carries:

| Per work package | Content |
|---|---|
| Targeted Docker qualification | Only the tests that exercise the behaviour that package changed, run in the existing Docker runners |
| Negative tests | Failure and security cases relevant to the package (forged or stale evidence, fork pull request, missing digest, failed admission, wrong scan subject, and so on) |
| Interface regression | `tests/pipeline/test_wc233_deploy_interface.py` and `protected_boundary.py verify` pass after the package |
| Evidence and traceability | Results recorded against the requirement rows and acceptance criteria in the qualification record |
| Signed, recoverable commit | One signed commit per package that can be reverted alone |

Then **one consolidated qualification pass** after all packages, with the full set of new and changed tests, the hosted run of the branch's
pull request and the benchmark campaign. The full suite is not repeated after every commit. The five-second static preflight (V11) runs at
commit time and is not a substitute for package qualification. Edits are ordered for engineering correctness, not to avoid touching a file twice.

| Cost control | How |
|---|---|
| Targeted, not full | Package qualification selects tests by impact; Business Platform and Web suites run only in the package that changes them (WP4) |
| One benchmark campaign | The S01 baseline, WP4 before and after and the S06 and S10 comparisons share synthetic changes and the 10 or more observations |
| One CodeQL evidence design | S10 reuses the S02 evidence contract and the S04 plan |
| One process-control refresh | Digest-bound edits are refreshed once, in the final signed commit, after every other package is qualified (D6). The digests are never refreshed early to legitimise an unqualified change; if governance requires independent Founder approval of that refresh, that process is followed |

Priority inside the sequence: **WP4 (Business Platform test performance) is profiled first and implemented early**, because the measured
409 to 421 second job is the critical path of both hosted pipelines (N01). Profiling covers compile and restore reuse, test parallelism, fixture and
PostgreSQL pool initialisation (V2 to V5), database isolation, container start-up, resource contention and coverage aggregation. Coverage,
isolation and qualification scope are not reduced to meet a time target.

What cannot be combined: the characterisation tests run **before** any workflow change (they pass on unchanged `main`, evidence below), and the
Demo qualification runs after Founder merge, successful `main` CI and verified release attestation (D7).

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

Qualification sequence: (1) characterisation tests and protected-boundary record on unchanged `main` (done in WP0); (2) per work package: targeted
Docker qualification, negative tests, interface regression, `protected_boundary.py verify`, signed commit, with the five-second preflight at commit
time; (3) **one** consolidated Docker pass after all packages; (4) hosted run of the branch pull request; (5) benchmark campaign of at least 10
routine and the required scenario observations (the brief's section 6 matrix plus the S10 scenarios) on synthetic or authorised changes;
(6) process-control refresh in the final signed commit (D6); (7) Founder merge; (8) `main` CI and release attestation verified; (9) Demo qualification
through the unchanged `deploy.yaml` (D7); (10) retirement ledger and final report, with environment deployment time and Founder waiting time reported separately.

## 10. Traceability

Each finding, story and criterion maps to a requirement in the ledger; each requirement's evidence is a named test path or run URL, filled
at qualification. Nothing is PASS without exact-head evidence.

| Finding | Story | Requirements |
|---|---|---|
| F01, F02, N08 | S02 | WC233-R002, R012, R013, R019, R023 |
| F03, F04, N05 | S03, S04 | WC233-R003, R004, R011, R023, R025 |
| F05, F07 | S05 | WC233-R005, R014, R015, R017, R018, R019 |
| F06, N02, N03, N09 | S06 | WC233-R006, R016, R021, R022, R038 |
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
| WC233-R008 | S08 read-only deployment assessment of the Demo deployment recorded separately with bottlenecks, evidence and optimisation opportunities; no deployment change implemented under WC-233 |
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
| WC233-R034 | `deploy.yaml` protected boundary: baseline digest recorded and verified unchanged at every work package and at closure, with the deployment engine, `scripts/goal006_*` and `infrastructure/` digests; upstream and downstream interface characterised and pinned by tests that pass on unchanged `main` before any workflow change |
| WC233-R035 | Mandatory closure: successful Demo qualification exclusively through the existing `deploy.yaml`, only after PR qualification, Founder merge, successful `main` CI and verified release attestation; UAT and Production untouched |
| WC233-R036 | Staged rollout, known-good workflow and manifest rollback path rehearsed in authorised non-production scope, with no governance disabled |
| WC233-R037 | Benchmark dataset (at least 10 routine observations, median and p90, cold and warm, queue and active, failures separate), AC ledger, current and target DAGs and final performance report; cost reported as wall clock, job-minutes, registry transfer and cache traffic (hosted minutes are not billed while the repository is public) |
| WC233-R038 | S06 release qualification optimisation: qualification scope evaluated before any validation runner is resolved or pulled; the 378 s Azure lane profiled with its internal bottlenecks named; redundant execution and set-up removed and contention and parallelism evaluated from measurement; independently qualified immutable component evidence plus exact-seven release composition verification; before and after critical path, compute and reliability reported; no narrowing of `main` qualification before V7 ratification |
| WC233-R039 | S09 process migration and AI-agent continuity (Founder mandate): one canonical PR preparation entry point, one authoritative validation and evidence policy, generated exact-head-bound PR content, updated and consistent instructions across the inventoried surfaces, superseded paths removed or deprecated, automated enforcement against stale evidence, unsupported preparation paths, candidate identity mismatch and instruction drift, and a fresh-session qualification exercise that prepares a representative PR from repository instructions alone |

## 12. Closure status (30 December 2026, intermediate checkpoint, draft PR #772)

Scope is frozen at the 39 requirements and the authorised verifier exception (D9). Status by requirement, with the evidence file:

| State | Requirements | Evidence |
|---|---|---|
| Implemented and qualified locally in Docker; hosted proven where stated | R001 baseline harness, R002 and R012 staged evidence reuse and identity admission, R004, R014, R015, R018, R023 key-level impact and selection (hosted: settings 39 s, state 61 s), R007 runner-aware CPU (hosted: .NET job 314 s against 409 to 421 s), R033 and R034 boundary and interface protection, R008 deployment assessment, R031 D5 audit | `impact-classification-results.md`, `wp1-evidence-reuse.md`, `bp-test-profile.md`, `d5-evidence-audit.md`, `deployment-assessment.md`, `representative-benchmarks.md` |
| Implemented, qualified locally, hosted proof only after merge on `main` | R005, R006, R017, R022 fingerprints, verified carry-forward, release admission, the verifier exception (D9); runner promotion by attested digest (N02, `validation-runner-supply.yaml`) | `test_wc233_*carry*`, `test_wc233_component_fingerprint.py`, `test_runner_supply.py`; the closing `main` run and the Demo qualification through `deploy.yaml` |
| Done, one obligation open | R039 process migration (authoritative process, drift tests, inventory, retirement ledger; the fresh-session exercise remains), R009 and R024 and R025 (same), R026 CodeQL configuration | `instruction-inventory.md`, `test_wc233_instruction_drift.py` |
| V7 and V10 ratified and implemented (D10, D11); hosted proof of V7 only on `main` | V7 and V10 as separately ratifiable amendments; R012, R013, R019 hosted-evidence reuse (WC-141 requirements by reference) | `decision-package-v7-v10.md` |
| Deferred with justification (technical debt, not WC-233 scope) | Compile-once, test sharding and deeper CodeQL optimisation (not the critical path after the CPU change); hosted admission without runner supply (measured start 88 s, saving under 30 s warm); one-plan consolidation of Code Quality into CI (renames required checks, which cannot be inspected until D2 is answered; the duplicated plan and supply cost about 40 s of parallel compute, not wall clock); S10 local lint rules, optional CodeQL diagnostic gate and evidence schema (R027 to R030 remainder) | `critical-path-evaluation.md` section 7, `instruction-inventory.md` section 5 |
| After the Founder's merge | R016, R035, R036 `main` manifest, exact-seven validity and Demo deployment through `deploy.yaml`; R037 benchmark sample (the contract's 10 observations per shape cannot be produced without artificial pull requests; n is 1 to 2 now and the harness collects more from ordinary pull requests); R038 Azure lane timings from the `main` run | Closing runs |

WC-141 and WC-177 status rows are reconciled in their own contracts (this pull request). D2 outputs are still outstanding.

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** NO

This programme changes engineering delivery only. It adds no customer surface, agent skill, prompt or channel.

## 11. Founder decisions (30 December 2026) and what each requires

| Id | Decision | Effect on this contract |
|---|---|---|
| D1 | **Approved.** WC-233, one branch, one pull request, seven signed work-package commits, subject to the per-package qualification of section 6 | Roadmap deviation recorded in Record Control |
| D2 | **Approved in principle, read-only.** No change to repository security settings or permissions without separate authorisation | Exact read-only requests are listed in section 11.1 |
| D3 | **Direction accepted, amendment not ratified.** Design and benchmark trusted hosted PR evidence reuse on `main`; V7 stays as written | Section 11.2 sets the equivalence conditions and the amendment package that will be presented |
| D4 | **No mandatory local CodeQL.** Hosted CodeQL stays authoritative; lightweight lint and optional targeted local analysis | Section 8 |
| D5 | **No security exclusions.** Audit `validation/evidence/**` for consumption; any justified exclusion returns as a separate decision | S10 audit; R031 |
| D6 | **Process-control refresh inside WC-233**, preferably the final signed commit, if governance permits; follow independent Founder approval if mandated; never refresh early | Section 6. Nothing in `scripts/verify_process_control.py` or the manifest forbids it (a revision bump is all it requires); the repository's earlier practice of a separate pull request is a practice, not a rule, and will be followed if you direct it |
| D7 | **Conditional Demo deployment authority.** Only after PR qualification, Founder merge, successful `main` CI and verified release attestation, through `deploy.yaml` only; no direct Azure deployment, alternative workflow or bypass; UAT and Production untouched | R035; section 4 |
| D8 | **No new runner purchase or spend** | Existing infrastructure and architecture first; no new runner image unless measurements justify it |
| D10 | **V10 ratified as proposed (30 December 2026).** Local preparation is the admission set only; hosted heavyweight gates are authoritative and mandatory before merge. Kept local: signed commits, the secret scan, the 5 s preflight, ledger and derived-state currency, exact-head binding, author accountability | Implemented: `LOCAL_ADMISSION_PRECHECKS` in `scripts/prepare_pr_body.py`, graph version v15, `WAOOAW_DEVELOPER_PRECHECKS=1` for developer testing, policy V10 text amended. Tests: `test_prepare_pr_body.py` (admission set, developer mode) |
| D11 | **V7 ratified: build and enable with the ten section 11.2 conditions and negative qualification.** Missing, stale, unverifiable or mismatched evidence runs the gate in full; release-specific qualification, security checks and nightly full validation are preserved | Implemented: `scripts/main_evidence_reuse.py`, catalogue block `main_evidence_reuse` (heavy test gates only), jobs `gate-evidence` (pull request, attested) and `reuse-evidence` (`main`), release-manifest prerequisite rule, policy V7 text amended. 68 tests including every negative case. **Nightly:** no nightly full run existed, so a daily schedule and a manual trigger were added to `ci.yaml` (full inventory, no reuse, no publish, no release, own concurrency group). Founder instruction: nothing is built that reads or acts on the nightly result in automated mode. The first real `main` run and the first nightly are the hosted proof and are not claimed before they run |
| D9 | **Narrow protected-boundary exception (Option B), 30 December 2026.** `scripts/goal006_registry_manifest.py` may be amended so a carried-forward release member keeps its truthful original build identity while the current signed manifest admits it. Conditions: new builds keep the current-run provenance rule; the original run is checked against the image's BuildKit provenance and the signed attestation statement bound to the exact digest (not the manifest alone); eligibility needs a matching fingerprint, trusted source identity and a fresh exact-digest scan; the manifest admits all seven and marks built or carried-forward; anything missing, stale or inconsistent fails closed; old manifests and `deploy.yaml` are unchanged; the baseline is **not** regenerated | Implemented in WP3 (R006). The exception is pinned in `protected-deployment-boundary.json` as `authorized_exceptions` for exactly the amended entry digest, so any further change to the protected scripts is a violation again. Tests: `test_wc233_carry_forward_manifest.py`, `test_wc233_release_carry_forward.py`, `test_wc233_component_fingerprint.py`, `test_wc233_protected_boundary.py`, with `test_wc233_deploy_interface.py` and the goal006 suites passing unchanged apart from one pinned permission (`actions: read` on `publish`). No change to `deploy.yaml`, Terraform, Azure or orchestration |

### 11.1 Read-only access for D2 (nothing is changed with these)

| Need | Read-only command or setting | Why |
|---|---|---|
| Required checks and review rules | `gh api repos/dlai-sd/waooaw-platform/branches/main/protection` and `gh api repos/dlai-sd/waooaw-platform/rulesets`, then one `gh api repos/dlai-sd/waooaw-platform/rulesets/<id>` per ruleset (token scope `repo` administration read) | Required check names for S04; whether signed commits and merge protection are enforced |
| Code scanning | `gh api repos/dlai-sd/waooaw-platform/code-scanning/default-setup`; `gh api "repos/dlai-sd/waooaw-platform/code-scanning/alerts?state=open&per_page=100"`; `gh api "repos/dlai-sd/waooaw-platform/code-scanning/analyses?per_page=30"` (scope `security_events` read) | Default versus advanced setup, duplicate scans, alert baseline for S10 |
| Repository variables | `gh api repos/dlai-sd/waooaw-platform/actions/variables` (scope `repo`; names and values, no secrets) | `WAOOAW_IMAGE_PROMOTION`, `WAOOAW_IMAGE_REFRESH_EPOCH` |
| Actions permissions | `gh api repos/dlai-sd/waooaw-platform/actions/permissions` and `.../actions/permissions/workflow` | Default token permissions and fork pull request policy (S05, trust model) |
| Package settings | `gh api /orgs/dlai-sd/packages?package_type=container` or the user equivalent, then `.../packages/container/<name>` (scope `read:packages`) | Registry visibility and write rights (promotion permissions) |
| Run and job timing | `gh api repos/dlai-sd/waooaw-platform/actions/runs/<id>/jobs` (already available) | Benchmark collection |
| Any of the above through the UI | Founder pastes the output of the pages Settings, Branches and Rules; Code security; Actions, General; Packages | Alternative if a token with these scopes is not issued |

### 11.2 V7 amendment package (D3): conditions, measurements and what will be presented

**WC-141 reconciliation.** The reuse requirements already exist as `WC141-R001` to `R007` (scoped, not implemented). This package implements them **by reference** and adds the stricter D3 conditions below as
additions; no row restates them. See `validation/evidence/wc233/wc141-wc177-reconciliation.md`.

V7 is **amended and enabled** by the Founder's ratification of 30 December 2026 (D11). Identical merge trees alone are insufficient. For `main` to reuse hosted pull request evidence, all of the following must
hold and be machine-verified, and failure of any one means the full suite runs on `main`:

| Equivalence condition | Verification |
|---|---|
| Same gate inputs | Per-gate input digest on the merged commit equals the digest recorded on the validated head (the existing selector `wc104-gate-inputs`) |
| Same runner identity and attestation | Runner digest identical and its attestation verified against this repository's trusted workflow (no tag-only trust) |
| Same validation configuration | Catalog version, graph version and gate implementation digests identical |
| Same dependencies | Lockfile, restore and base-image digests identical; security freshness epoch within its window |
| Same execution environment | Environment and service identity digests identical (PostgreSQL pool image, Temporal server, browsers) |
| Provenance | Evidence issued by a trusted hosted workflow run for this repository, signed or attested, on the pull request's merge ref, never by local or fork code |
| Merge strategy | Squash, merge and rebase each produce a different commit; the rule compares trees and input digests, not commit ids, and a rebase onto a moved `main` is a new candidate |
| Concurrent changes | If `main` moved after the evidence was produced, the merge-result inputs are recomputed; any affected gate reruns |
| Stale evidence | Age limit and security-freshness limit; vulnerability-database gates (`reusable: false`) always rerun |
| Nightly | The full suite and coverage gate still run nightly and on demand |

Deliverable at the end of WP3, before any ratification request: the measured benefit (`main` minutes with and without reuse), the trust guarantees, the
negative qualification results (forged, stale, wrong tree, moved `main`, rebased, fork, runner change, config change, lockfile change, expired
freshness) and the residual risks. The behaviour ships **disabled** and is enabled only by a ratified V7 amendment.

### 11.3 Validation runner promotion

Investigate promoting the exact validated .NET runner digest from PR CI to `main`. Trust is by digest, provenance and attestation: the digest the PR
validated is attested by this repository's workflow, verified with `gh attestation verify` on `oci://` at promotion, and its identity digest recomputed
from the repository inputs; a matching tag alone is never trusted.

## Definition Of Done

Every requirement `WC233-R001` to `R038` is PASS at the exact candidate commit with named evidence (test id, run URL, measurement, artifact),
the consolidated Docker run and the hosted run are green, the benchmark meets the section 7 budgets or the Founder records an exception, no
superseded path or instruction remains (retirement ledger), `deploy.yaml` and the protected boundary are digest-identical to the baseline, the separate
deployment assessment is delivered, the optimised `main` CI produces a valid signed exact-seven manifest, Demo is deployed through the unchanged
`deploy.yaml` from the merged release with deployment compatibility and recovery demonstrated, remaining limitations and obligations are documented,
author review is bound to the final head, and the pull request is handed to the Founder. No unmet criterion is closed without a written Founder exception.

## Stop Conditions

Stop and report if: the Founder has not authorised implementation; any change would modify `deploy.yaml`, the deployment engine, `scripts/goal006_*`,
`infrastructure/`, environment configuration or deployment authorisation (the protected-boundary check fails); any change would alter the manifest
schema, attestation subject, seven-member set or environment isolation; a deployment optimisation is proposed for implementation (it needs its own
Work Contract); a gate would be skipped but reported as PASS; evidence reuse would cross a trust boundary (local to hosted, fork to trusted); a
coverage threshold, V7 or a required check would be lowered, or V7 amendment behaviour enabled, without ratification; a security exclusion, setting
or permission change, spend, or UAT or Production action would be needed; disk headroom drops below a measured budget; the characterisation tests do
not pass on unchanged `main`.
