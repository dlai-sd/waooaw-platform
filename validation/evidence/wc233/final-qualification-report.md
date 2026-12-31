# WC-233 final qualification report (draft PR #772, for Founder review before any ready, merge or deployment)

Status: **not merged, not deployed, not marked ready.** `deploy.yaml` and every other protected path are unchanged except the one
authorised exception (`scripts/goal006_registry_manifest.py`, pinned in `protected-deployment-boundary.json`). V7 and V10 are not changed.

## 1. The five revised release-qualification pins (what each protects)

The release-qualification tests lane (`scripts/run_release_qualification.sh`) runs on `main` and when Release Qualification is ON. It pins the
shape of the publish job. Five assertions were updated because the publish job legitimately changed (WC-233 S06). Pull-request CI does not run this
lane (the standing default is OFF), so hosted PR CI did not exercise them; the local run did.

| Pin | Old | New | Contract it protects and why it is preserved |
|---|---|---|---|
| `publish` permissions (two tests) | contents read, packages, id-token, attestations write | adds `actions: read` | The intent is that `publish` gains no write or identity privilege. `actions: read` is read-only, used only to download the previous release manifest artifact of this repository's successful `main` runs (`gh run list --workflow ci.yaml --branch main --event push --status success`). No write, no `id-token` or attestation change |
| Trivy scan count: `scanners: vuln`, `ignore-unfixed: true`, `severity: CRITICAL,HIGH` | 2 | 3 | The third scan is the exact carried digest, with the same scanner, severity and fixable-only policy and `exit-code: 1`; a failing scan means the member is rebuilt. It adds a control (every carried digest is rescanned in the current run); it removes none |
| Promotion lookup and build conditions (`resolve`, `build`) | run unless a candidate digest was found | also skipped when the member is carried forward | The "build unless a validated candidate was found, and never block on the lookup" contract is unchanged (`continue-on-error` kept). A carried member needs neither because its digest is already attested and scanned |

Tests that guard the new behaviour: `test_wc233_release_carry_forward.py` (the carry needs verified attestation, evidence and a clean exact-digest scan; the
carried digest is never re-attested as built by this run), `test_wc233_carry_forward_manifest.py` (tampering, relabelling, wrong digest or run, forged attestation, all fail closed),
`test_wc233_deploy_interface.py` (the deployment interface is unchanged apart from the one pinned permission).

## 2. Full release-qualification test list (local, once)

The 33 test files named by `run_release_qualification.sh` (preflight and tests lanes) were run in the Python runner: **1120 passed, 1 xfailed, 0 failed** (section 8). The postgres, trial-chain, demo-data, simulator and Azure lanes are container lanes that run on hosted `main`; they were not run locally and are not claimed.

## 3. Existing technical debt, not part of WC-233

`tests/platform/test_blueprint_ccts.py::TestC059Headers` fails on two files from `main`
(`src/digital-marketing-agent/tests/test_wc229_brand_claims.py` and `test_wc229_eligible_audience.py`, added by the WC-229 integration) that lack the C-059
`Implements:` header. It is not wired into any hosted gate and is unrelated to this programme. Recorded, not fixed.

Also recorded earlier (separate deployment contract): five init SQL files that fail the update-path guards, the unwired init-chain ratchet, DO1 to DO6.

## 4. Final requirement ledger (39 rows)

Legend: **Q-local** implemented and qualified in Docker; **Q-hosted** hosted run measured on #772; **Post-merge** needs the `main` run or Demo through `deploy.yaml`;
**Deferred** documented technical debt; **Blocked** needs a Founder decision or access.

| Req | Outcome (short) | State |
|---|---|---|
| R001 | Baseline, DAG, gate inventory | Q-local, `baseline.py`, `critical-path-evaluation.md` |
| R002 | Control plane in existing runner, staged evidence | Q-local (572 MB control image, staged validation, identity admission) |
| R003 | Admission needs no supply or plan | **Deferred**: measured start 88 s warm; separate supply collides on artifacts and risks required checks; C-065 poll reduced to 10 s |
| R004 | One plan, one aggregation, fan-out | Fan-out Q-hosted; one-plan consolidation **Blocked on D2** (section 6) |
| R005 | Component fingerprints | Q-local (18 tests) |
| R006 | Carry-forward exact-seven, churn causes | Q-local; exception D9; **Post-merge** on `main`. The label and timestamp experiments are **Deferred** (carry-forward removes churn for unchanged members) |
| R007 | Runner-aware CPU | Q-hosted: .NET job 314 s against 409 to 421 s |
| R008 | Read-only deployment assessment | Done (`deployment-assessment.md`); no deployment change |
| R009 | Policy, instructions, retirement, tests | Done; digest-bound refresh done in the branch |
| R010 | CodeQL programme | Partly: one config done; remainder **Deferred** (R028 to R030) |
| R011 | Invalid input detected within 60 s of admission | Local preflight 10 s; hosted: commit-message lint 72 s, first failure within 2 min of run start only when the plan and supply are warm |
| R012 | Preparation under 60 s with valid evidence | Q-local: 1 m 11 s when 3 of 5 nodes reused; **input-sensitive** (9 m 54 s on a head that changed a pre-check input) |
| R013 | Rebind of an unchanged candidate under 10 s | Hosted-evidence reuse (V7) **Blocked on ratification**; local rebind of an unchanged head measured in seconds for the body step only |
| R014 | Docs-only builds no image | Q-local policy (0 builds); 53 s local |
| R015 | Single component builds only that image | Q-local policy (1 build) |
| R016 | Unchanged members reuse verified digests | Q-local; **Post-merge** |
| R017 | Exact digest scanned and attested, promotion verifies | Q-local (carry evidence check, exact-digest scan step); runner promotion by attested digest implemented; **Post-merge** |
| R018 | Shared change invalidates dependents | Q-local (shared dependency test, 45 gates) |
| R019 | Forged, stale or untrusted evidence rejected | Q-local for the carry-forward and staged-identity paths; hosted-evidence reuse negatives are specified, not built (**Blocked on V7**) |
| R020 | Coverage and constitutional controls unchanged | Hosted: .NET gate and thresholds unchanged and green; no test removed |
| R021 | Routine delivery within 10 minutes, p90 | **Not demonstrated**: derived about 4 min for docs and config (before `main`), about 10 min for a single component; no p90 (n is 1 to 2). **Blocked on V10 and `main` measurement** |
| R022 | `deploy.yaml` still operational, exact-seven preserved | Q-local (interface tests, boundary verify); **Post-merge** Demo proof |
| R023 | No duplicate expensive execution | Hosted selection yes; the local and hosted duplicate remains until V10 is ratified (**Blocked**) |
| R024 | Performance regressions visible | Q-local (`baseline.py`, metrics tests); persistent dataset **Post-merge** |
| R025 | One authoritative workflow | Done; drift tests; **Post-merge** nothing further |
| R026 | One CodeQL configuration | Done (config and tests); required hosted checks unverified (**D2**) |
| R027 | Impact selection preserves whole-language analysis | Unchanged (CodeQL stays whole-language, no diff-only); no new fixture beyond the config pin |
| R028 | No mandatory local CodeQL | Satisfied (none exists); optional diagnostic gate **Deferred** |
| R029 | Fast lint for recurring patterns | **Deferred** |
| R030 | Missing or stale analysis cannot PASS | **Deferred** (hosted CodeQL result remains the only authority) |
| R031 | Exclusions approved and audited | Done: audit (`d5-evidence-audit.md`); no exclusion made (D5) |
| R032 | CodeQL before and after timings | Measured: C# 237 s and Python 295 s on #772 against about 367 s C# earlier; peak disk and runner-minutes **Deferred** |
| R033 | Governance parity matrix | Q-local (instruction, hook and gate tests); branch protection unreadable (**D2**) |
| R034 | `deploy.yaml` boundary verified | Q-local at every package; one authorised exception recorded |
| R035 | Demo through `deploy.yaml` only | **Post-merge**, on your authorisation |
| R036 | Staged rollout, rollback rehearsal | Rollback is reverting signed commits and the last good manifest; rehearsal **Post-merge** (not run here) |
| R037 | Benchmark of at least 10 observations | **Deviation**: n is 1 to 2 (section 7); harness collects more after merge |
| R038 | Release qualification optimisation | Scope-before-runner pinned; Azure lane profile **Post-merge**; separate composition gate **not built**; main qualification not narrowed |
| R039 | Process migration and AI-agent continuity | Done: fresh-session pass 2 prepared a bound body; residual findings recorded |

Counts: 18 implemented and qualified or measured locally or hosted, 8 post-merge, 6 deferred, 5 blocked on a Founder decision or access (V7, V10, D2), 2 partial.

## 5. V7 and V10

`decision-package-v7-v10.md` is the single package; V10 and V7 are separately ratifiable. Neither is implemented.

## 6. D2: exact read-only commands, and the required-check dependency

Run with a token that can read repository administration, code scanning, Actions and Packages settings. Nothing below changes anything.

```bash
gh api repos/dlai-sd/waooaw-platform/branches/main/protection
gh api repos/dlai-sd/waooaw-platform/rulesets
gh api repos/dlai-sd/waooaw-platform/rulesets/<id>              # one per id returned above
gh api repos/dlai-sd/waooaw-platform/code-scanning/default-setup
gh api "repos/dlai-sd/waooaw-platform/code-scanning/alerts?state=open&per_page=100"
gh api "repos/dlai-sd/waooaw-platform/code-scanning/analyses?per_page=30"
gh api repos/dlai-sd/waooaw-platform/actions/variables
gh api repos/dlai-sd/waooaw-platform/actions/permissions
gh api repos/dlai-sd/waooaw-platform/actions/permissions/workflow
gh api "/users/dlai-sd/packages?package_type=container"          # or /orgs/dlai-sd/packages if it is an organisation
gh api "/users/dlai-sd/packages/container/waooaw-validation-runner-python/versions?per_page=5"
```

**The specific blocker for one-plan consolidation.** Code Quality is a separate workflow (`code-quality.yaml`) with its own plan and runner supply, and its
jobs appear as the checks named "Code Quality / <job>". CI jobs appear as "CI — Build & Test / <job>". GitHub matches a required status by its
exact context name. Folding Code Quality into `ci.yaml` (or calling it as a reusable workflow) renames every one of those checks, and if branch protection
requires any of them the merge would be blocked or, worse, silently unprotected. The token cannot read `branches/main/protection` or the rulesets
(403), so the required names are unknown. The saving is the duplicated plan (about 20 s) and supply (about 30 s) of parallel compute, not wall clock; it is not worth an unverifiable rename.

## 7. Final performance accounting (each actual execution counted once; local and hosted kept apart)

**Hosted, full-impact pull request (measured):** head `b06ec0014` 8 m 12 s; head `c69d7584c` 8 m 49 s (CI) and 5 m 17 s (Code Quality); head `cbd98a132` (V10 and V7 built in) **7 m 26 s** (CI run 52761266234, 57 checks passed, 15 skipped by design); all green. Baseline was 9 m 49 s. The
.NET job is 314 s against 409 to 421 s. Sum of job time on the first run: 2298 s (CI) and 1182 s (Code Quality). The `main` run is not measured (baseline 12 m 49 s).

**Local mandatory validation for this head (what an author pays before the hosted run), cold:**

| Execution | Wall clock |
|---|---|
| 5-second preflight | about 10 s |
| Staged candidate validation (`validate_candidate.sh`), all five nodes | 9 m 31 s to 9 m 43 s per distinct tree |
| Preparation and bind (`prepare_pr_body.sh`) | 1 m 11 s with 3 of 5 nodes reused; 9 m 54 s when a pre-check input changed |

**Every local validation execution run during this pull request's life** (including iterations, because a repair commit is a new candidate):
six staged validations or preparations on full-impact heads (9.3, 9.6, 9.7, 14.3 (one interrupted and repeated), 1.2 and 9.9 minutes, about 54 minutes
in total), six measurement runs on scratch worktrees (about 18 minutes, two of them wasted by a missing base override that I fixed), and two fresh-session
exercises (about 30 minutes). These are development and qualification costs, not routine ones; they are counted here and not subtracted from anything.

**Routine shapes (measured local plus derived hosted, n is 1 to 2):** documentation or configuration 53 s local plus about 3 min hosted; single web component
4 m 49 s local plus about 5.5 min hosted; full-impact 9 m 40 s local plus 8 m 12 s to 8 m 49 s hosted. The `main` segment is unmeasured for all shapes.

**What is and is not an improvement.** Measured: hosted full-impact down about 1 to 1.5 minutes, .NET job down about 100 s, a documentation change validated locally in
53 s instead of a full run, a configuration-only change selecting 7 gates and 0 builds instead of 43 and 7. Not an improvement: a cold local validation (about 9.6 min) costs
what the baseline preparation cost, and the local and hosted runs still duplicate each other; the C-065 poll change and "prepare before opening the PR" remove idle waiting, not validation.
The ten-minute objective is met for documentation and configuration changes before the `main` run and is **not yet demonstrated** end to end for any shape.

**Update after V10 (measured on this branch, 55.7 s):** with the admission set the local candidate validation for this full-impact branch is 55.7 s instead of 9 m 31 s to 9 m 43 s,
so the local segment of every row above becomes about 1 minute plus body binding. The heavy gates now run once, on hosted CI. The preparation after a commit was not re-measured under V10 at the
time of writing (it follows the first push of this head). The `main` segment with V7 reuse and carry-forward is not measured until the `main` run exists.

## 8. Release-qualification test list result

The 33 files named by `scripts/run_release_qualification.sh` (preflight and tests lanes), run once in the Python runner with the git object store mounted:
**1120 passed, 1 xfailed, 0 failed, in 1 m 41 s.** (An xfail is an expected failure already marked in the repository.) Before the five pin updates the same
list had 3 failures from this branch's workflow changes (plus the unrelated C-059 failure in a different directory, which is not in this list).
The container lanes (postgres, trial-chain, database-update, demo-data, simulator, Azure) run on hosted `main` and are not claimed.

## 9. Ratified amendments (Founder, 30 December 2026) and what was built

**V10 ratified as proposed; V7 ratified to build and enable with all ten section 11.2 conditions.** Founder conditions: eliminate redundant execution without reducing mandatory
validation coverage; any missing, stale, unverifiable or mismatched evidence runs the affected gate in full; release-specific qualification, security checks and nightly full
validation preserved; V10 keeps signed commits, local secret scanning, lightweight admission, author accountability and exact-head binding, with hosted heavyweight checks
mandatory before merge; deployment interface and release integrity preserved; positive and negative qualification; complete cycle measured; instructions updated. Instruction on
the nightly run: nothing is built that reads or acts on it in automated mode.

| Amendment | What changed | Qualification |
|---|---|---|
| V10 | Local preparation runs only the admission set (secret scan plus the static checks and body binding). Heavy pre-checks are developer testing behind `WAOOAW_DEVELOPER_PRECHECKS=1`. Policy text and process amended | `test_prepare_pr_body.py` (admission set, developer mode, graph version); measured on this branch: **staged validation 55.7 s with 1 node executed (gitleaks), against 9 m 31 s to 9 m 43 s before** |
| V7 | `scripts/main_evidence_reuse.py`, catalogue block `main_evidence_reuse` (only `test-dotnet:*`, `test-python:*`, `test-web`), PR job `gate-evidence` (same-repository pull requests, attested), `main` job `reuse-evidence`, release-manifest rule that accepts a skipped heavy test job only when every one of its gates was reused | `test_wc233_main_evidence_reuse.py`: 68 tests. Positive: reuse when every condition holds, merge-commit id irrelevant. Negative (each runs the gate in full): missing or malformed evidence, unverified or wrong-trigger or wrong-repository or wrong-run attestation, run not a successful same-repository pull request run, fork head, wrong pull request or head, other repository, stale, future or untimed evidence, any change to configuration (workflow, actions, catalogue, policy code, verifier, compose, validation control scripts), changed input, lockfile or new input file, catalogue impact of the diff, runner change, missing runner digest, failed or forged gate record, disabled or malformed catalogue block. Security scans, builds, release qualification and admission gates are asserted never reusable |
| Nightly | None existed (only the weekly Code Quality run). Daily schedule and manual trigger added to `ci.yaml`: full inventory, no reuse, no publish, no release, own concurrency group | Wiring tests. **Not run yet**; first run happens after merge. No automation reads or acts on it |

How the ten V7 conditions map: gate inputs (per-gate input digest plus the catalogue's own impact analysis of the diff since the pull request head), runner identity (runner digest from the
attested runner manifests), validation configuration (digest of the workflows, actions, catalogue, policy code and validation control scripts), dependencies and environment (component
paths including lockfiles, and `docker-compose.yml`, inside the same digests), provenance (artifact attestation checked by `gh attestation verify`, then trigger, repository, workflow and run
compared with the evidence and the run metadata), merge strategy (commit ids are never compared), concurrent changes (the diff since the pull request head is classified), staleness (72 hours),
nightly (added). Governance note: the verifier is itself in the configuration digest, so a pull request that changes it cannot be reused for its own merge.

**Proven before merge on this pull request (head `cbd98a132`, CI run 52761266234).** The `gate-evidence` job passed on the hosted runner (18 s, system Python with PyYAML works, attestation created). The
evidence artifact was downloaded and checked with `gh attestation verify --format json`: the certificate fields the verifier reads exist exactly as parsed (`sourceRepositoryURI`, `githubWorkflowTrigger` =
`pull_request`, `buildSignerURI` = `.../.github/workflows/ci.yaml@refs/pull/772/merge`, `runInvocationURI` with the run id). The pure verifier was then run on that real evidence, the real attestation fields,
the run's real runner manifests and the head tree: **it reused 5 gates** (`test-dotnet:business-platform`, `test-dotnet:constitutional-engine`, `test-python:ai-runtime`, `test-python:professional-runtime`,
`test-web`) and rejected 2 (`test-python:billing-engine`, `test-python:digital-marketing-agent`, because the pull request did not run them), with no global rejection. What is still unproven is the `main`-side
glue: finding the merged pull request through the API after a real merge, fetching `pull/N/head`, and the runner digests on `main` equalling the pull request's (they do when the runner identity is unchanged, by the identity tag
and the attested promotion). The `reuse-evidence` job ran as a no-op on this pull request (4 s). If any of that fails on `main`, nothing is reused and `main` runs every gate.

## 10. Post-merge results on `main` and Demo (31 December 2026)

**The `main` runs.**

| Run | Head | Result | Duration | What it showed |
|---|---|---|---|---|
| 52766033978 | `5fa43a233` (#772) | failed | 7 m 33 s | V7 activated: .NET, Python and web test jobs skipped on verified evidence, manifest created. Release-qualification preflight failed: one pin counted four `attest-build-provenance` uses and V7 added a fifth. Fixed by #773. My error: the release-qualification list was not re-run after V7. Baseline `main` was 12 m 49 s |
| 52790447610 | `50328c389` (#773) | failed, then green on re-run | about 11 m (first attempt) | A timing race in the `ai-runtime` signer test (unrelated). #773 ran no heavy gates, so nothing was reused and all 7 test gates and all 7 images ran. All 7 images rebuilt, because the earlier successful `main` manifest recorded no admission |
| 52797116943 | `cc1bed460` (#774, WC-234) | green | 7 m 51 s | V7 reused 3 gates (`test-python:ai-runtime`, `test-python:professional-runtime`, `test-web`); 4 were not reusable because the pull request did not run them. **Carry-forward: 6 of 7 images carried by digest, only `web` rebuilt.** Release manifest created, signed and attestation verified with `gh attestation verify` (exit 0) |

**Demo through `deploy.yaml`.** `deploy.yaml` was not modified. Run 52794127810 (release `50328c389`) applied, then failed its independent verify step because #774 merged to `main` mid-run (the existing latest-`main` guard). It is a known guard, not a defect of WC-233. Run 52800454459 (release `cc1bed460`, environment `demo`, execution `apply`, image home `azure`) **succeeded in 27 m 07 s**; every job passed including `verify`. Production and UAT were untouched.

Container App revisions on Demo, after the first apply and after the successful one: web 0000203 to 0000204, business-platform 0000354 to 0000357; the other ten apps (including `ai-runtime` 0000167, `professional-runtime` 0000189, `billing-engine` 0000178, `constitutional-engine` 0000163, `dma` 0000133) kept their revisions, so carried digests caused no new revision. All apps reported Healthy. The revisions before the very first run were not captured and are not claimed.

**Row reconciliation.** R006, R016, R017, R022, R035 move from Post-merge to PASS on this evidence (carry-forward on `main`, attested manifest, Demo through `deploy.yaml`). R013, R019 and R023 move from Blocked to implemented: hosted V7 reuse works on `main` (68 verifier tests, 3 gates reused on 52797116943), with the limits that evidence exists only for gates the pull request ran and that reuse is a no-op for a pull request that ran no heavy gates; the under-10-second rebind of R013 is still measured only for the body step. R021 stays **not demonstrated**: `main` 7 m 51 s and hosted pull request 5 m 45 s (WC-234) are measured, but n is 1 and the Demo deployment is 27 m 07 s (the apply is about 23 minutes of the engine WC-233 may not change), so the 10-minute routine target is met only for the validation segment. R024 remains partial: no persistent dataset was added. R036 (rollback rehearsal), the nightly full run and the D2 consolidation are still open and are not claimed. Deferred items are unchanged.
