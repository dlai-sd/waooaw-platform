# WAOOAW's CI/CD Optimization
## Engineering transformation mandate — handover to Platform IT Expert (PIE)

**Date:** 30 December 2026 | **Revision:** 1.1 | **Status:** Proposed for work contract creation and Founder approval

**Accountable engineering owner:** PIE. **Decision authority:** Founder. This handover is not itself a ratified work contract, authorization to merge, or authorization to deploy. Allocate the next available WC identifier from the live registry; do not assume WC-233 is available.

## 1. Mission and outcome

Reduce routine incremental delivery from the Founder-reported approximately 60 minutes to approximately 10 minutes, with actionable failures in the first two minutes. Optimize the complete journey from consolidated implementation testing through signed commit, PR preparation, exact-head binding, hosted checks, Founder merge, main CI and release readiness for `deploy.yaml`. Measure actual deployment separately. Do not merely move expensive work outside the measured window.

**Validate once per relevant input and trust boundary. Build once. Verify evidence. Promote by digest. Deploy with authority.**

WAOOAW already has substantial optimization mechanisms under IB-139. The mandate is to make them work together, not introduce a parallel delivery system. PIE owns diagnosis, contract creation, implementation, qualification and removal of superseded paths. Preserve GitHub Actions, Docker, GHCR, Azure and the existing validation catalog unless a separately approved decision establishes a need to change them.

## 2. Evidence and starting position

The supplied engineering review examined main at `fd68585bba63848e2049d3c3d30b3f37d2a1d253`, PR #770 and the preceding main CI run. It reported structural findings, not a reproduced timing benchmark. Revalidate against current main before creating the WC; reconcile intervening changes and existing contracts, including WC-232. Do not duplicate already completed work.

Existing mechanisms: Docker layer caching, component impact analysis, immutable validation runners, conditional digest promotion, local evidence reuse, static preflight, parallel prechecks, PostgreSQL pooling, cancellation of superseded runs, lightweight commit hooks and signed release evidence. IB-139 historically reduced Business Platform full coverage gate from 11–13 min to 2m54s and 55 PostgreSQL reconciliation tests from 305s to 41s. These are historical policy figures, not current measurements.

| ID | Review finding | Required engineering response |
|---|---|---|
| F01 | `prepare_pr_body.sh` uses heavyweight full test-runner (browser, .NET, Node, Python, Docker, Temporal). | Lightweight immutable control-plane executor; specialized runners only when required. |
| F02 | Implementation testing and PR preparation may execute overlapping gates because evidence is not produced under the same contract. | Canonical catalog-driven execution and evidence production; prepare consumes valid evidence. |
| F03 | `ci.yaml` and `code-quality.yaml` duplicate preflight, plan and five runner-supply jobs each; PR #770 had 14 preparation jobs. | One authoritative plan and runner resolution per candidate; fan out affected checks. |
| F04 | C-059, C-065, C-066 and commitlint wait on runner supply and validation plan. | Cheap admission first; block expensive work on failure. |
| F05 | Promotion optional (`WAOOAW_IMAGE_PROMOTION=on`); second build invocation publishes candidate with different metadata; attestation verification and package permissions need investigation. | Publish once, scan exact published digest, verify provenance and scan attestations before promotion. |
| F06 | Main schedules seven service publication jobs plus two infrastructure runner jobs. | Assemble complete release from verified changed and unchanged digests; avoid unnecessary publication work. |
| F07 | Candidate identity uses `HEAD^{tree}`, invalidating reuse on unrelated changes. | Component-level complete build-input fingerprints and transitive dependency closure. |
| F08 | Broad Docker COPY boundaries, repeated compilation, Web pnpm cache opportunity and duplicate public COPY; security refresh invalidates layers. | Profile and improve layers, compilation and cache reuse; preserve security freshness. |

The four validation stages (implementation, PR preparation, hosted PR CI, main CI) do not prove that every gate runs four times. PIE must measure actual repetition and classify its necessity. The review could not access branch protection (HTTP 403), per-job timing data, live promotion variable, registry hit rates, all Dockerfiles or the full Azure execution path. Resolve these gaps with authorized access; record unresolved blockers explicitly.

## 3. Non-negotiable controls

- Preserve signed commits and verify actual enforcement; exact-head author review and PR binding; C-059 implementation traceability, C-065 author review, C-066 authorization tier, commitlint and requirement-ledger integrity.
- Preserve coverage thresholds, test isolation, constitutional controls, required security checks, trusted runner identities, environment security and release provenance. No skipped mandatory gate disguised as a successful check.
- Preserve Founder merge and deployment authority, successful main CI requirement, latest-main verification, signed exact-seven release manifest and immutable image references.
- Standing speed policy V7 requires authoritative full-suite validation on main and nightly runs. Keep it in force unless Founder explicitly ratifies a change. If V7 prevents the ten-minute objective, quantify the conflict and present alternatives; do not silently bypass it.
- Local evidence is not automatically equivalent to independently trusted hosted evidence. Define trust, freshness, issuer, revocation and replay rules. Untrusted PR code must not gain release credentials or be able to forge trusted evidence. Do not grant broad package permissions merely to enable promotion.
- Keep Demo/UAT/Prod controls intact. Obtain required authorization for real-stack qualification, registry changes, settings changes and deployment. No automatic production deployment introduced by this initiative.

## 4. Target delivery contract

| Stage | Target behavior | Proposed budget |
|---|---|---|
| Commit | Fast signature/metadata checks as applicable | 1–5 sec |
| Admission | PR metadata, authority, ledger, static preflight | 10–30 sec; failures within 60 sec |
| Plan | One impact/evidence/runner plan | 15–30 sec |
| Validation | Parallel affected quality, tests, coverage, security and builds | 3–7 min hosted target |
| Prepare / bind | Verify existing evidence and bind exact reviewed signed head | prepare <30 sec, bind <10 sec; total PR preparation <60 sec |
| Founder merge | Existing human decision | Measure separately |
| Release finalization | Verify merged inputs, run outstanding mandatory gates, promote and attest | 1–3 min where reusable |
| Deploy | Existing `deploy.yaml` authority and release contract | Separate measurement |

Budgets are proposed, not additive guarantees. Local consolidated validation and hosted independent checks may both be necessary. Record overlap and critical path, and report total elapsed time rather than adding overlapping job durations. Do not treat the illustrative 7+1+2 minute model as achieved performance.

### 4.1 Evidence and candidate identity

Use one gate definition and execution contract in `validation/engineering-validation.yaml` or its approved evolution. Each gate must have an owner, explicit dependencies, input closure, runner/environment identity, evidence schema and invalidation rules. Preserve existing base/head SHA, changed-file digest, gate implementation, runner identity, environment/service identity, validation graph version and gate input digest checks. Any evolution must prove equivalent or stronger integrity.

Separate **validate**, **prepare** and **bind** operations. Signing, amending or rebasing a commit requires appropriate new review and exact-head binding; reuse prior gate evidence only if all relevant inputs and policy conditions remain valid. No stale review or fabricated PASS. Record why each gate executes, reuses or is inapplicable. Verify actual merge-result inputs rather than assuming PR head and merged tree are identical.

### 4.2 Component artifacts and release assembly

Fingerprint complete build inputs: component source, lockfiles, consumed shared libraries and generated contracts, Dockerfile/build arguments, toolchain and base digest, required security refresh and transitive dependencies. Unrelated docs, commit messages and PR descriptions should not invalidate application images. Unknown impact must conservatively broaden validation. Prove fingerprints deterministic and resistant to omitted dependencies.

Build affected candidates once, publish immutable digests with required SBOM/provenance, scan the exact published digest, and attest the association between input fingerprint and artifact. Verify candidate trust, scan freshness and merged inputs before promotion. Missing, invalid, stale or unavailable artifacts must trigger appropriate rebuild/revalidation or fail closed, with a recorded reason. Preserve retention and rollback availability.

Release manifest must still contain exactly Constitutional Engine, Business Platform, Professional Runtime, AI Runtime, Web, Billing Engine and Digital Marketing Adapter. For a genuinely isolated Web change, build one service image and carry forward six verified digests. Infrastructure runner images are separate and should be rebuilt only when required. A documentation-only release must not rebuild application images unnecessarily.

### 4.3 CodeQL and shift-left security — mandatory design requirement

**Trigger:** PIE reports late CodeQL failures, proposes a Docker CLI gate in `prepare_pr_body.sh`, estimates 3–6 minutes and 1–2 GB of CLI/query packs, and reports approximately 5 GB free disk. These are reported estimates, not verified measurements. Do not implement a blanket mandatory local scan or assume changed-file-only scanning is equivalent to hosted CodeQL. Treat this as a P0 security feedback and orchestration story, not an independent extra validation pipeline.

**Target execution model**

| Layer | Execution contract |
|---|---|
| Implementation | Existing language-native lint/security rules, targeted tests and actionable diagnostics; use established rules for recurring unsafe dynamic dispatch and DOM injection patterns where appropriate. Avoid blanket regex bans on safe code. |
| Commit | Cheap deterministic checks only; preserve 1–5 second budget. |
| Consolidated local validation | Optional or policy-selected CodeQL for high-risk changes, recurring findings or explicit investigation; use canonical gate invocation and reusable evidence. No automatic scan on every prepare/bind. |
| Hosted PR | Authoritative CodeQL with required coverage and configured blocking policy, scheduled early after admission, parallel with independent gates. |
| Main / scheduled | Preserve required analysis, freshness and V7; do not substitute local SARIF for trusted hosted results. |

**Implementation requirements**

1. Audit current CodeQL setup (default versus advanced), actual workflow, languages, build modes, query suites/packs, path configuration, alert thresholds, baseline behavior, required checks and licensing. Inspect recent failing alerts and distinguish product vulnerabilities, test fixtures, pre-existing findings and infrastructure failures. Establish time-to-first-alert, extraction/build/query/upload durations, queue and disk peak. Confirm whether hosted code scanning merge protection is actually enforced; a successful analysis job is not necessarily an alert-policy PASS.
2. Use one version-controlled analysis configuration and explicit tool/query versions where supported. Prefer supported GitHub CodeQL actions for authoritative scanning. If default setup cannot share the required configuration, assess advanced setup migration with parity and approval before switching. Local CLI must consume equivalent supported settings, including extraction/build mode, language coverage, query packs and severity policy; document unavoidable differences. Never promise identical results without parity tests. Keep security updates controlled and timely; pinning must not freeze vulnerable tooling.
3. Use impact analysis to select affected language/component analysis only when supported and proven safe. CodeQL database extraction and interprocedural taint analysis require complete relevant source/build context, including unchanged callers, sinks and shared libraries. Do not scan only the Git diff or filter away cross-file findings. Path filters and build modes differ by language; verify actual semantics. Unknown impact, query/config changes or shared dependencies broaden analysis. Preserve required status reporting even for legitimately inapplicable changes; do not use workflow path skips that strand required checks. Retain scheduled/full analysis as required.
4. Start CodeQL as soon as admission and required extraction inputs permit; parallelize independent languages within measured CPU/RAM/disk limits. Reuse supported dependency/build caches and compatible build outputs where extraction correctness is proven; do not blindly cache or reuse stale CodeQL databases. Benchmark supported build modes (including no-build only where supported and coverage is equivalent). Cancel superseded runs. Avoid duplicate scans from overlapping push/PR triggers where policy permits; verify merge-result coverage and required main/scheduled runs separately.
5. Provide a canonical local command through the existing validation catalog, not a second script chain. Local CodeQL is a diagnostic accelerator, not a mandatory new default PR-preparation step. If local use is justified, supply a separate immutable, pinned, lazily pulled runner or approved remote execution path. Confirm CodeQL CLI licensing and entitlement before distributing or running it on private code. Measure peak disk including image layers, extraction databases, temporary files and build outputs; with reported 5 GB free, do not pull/build until a safe budget is established. Use bounded cache retention and cleanup without deleting unrelated developer data. If unavailable, report local diagnostic not run and rely on mandatory hosted analysis; never fabricate PASS.
6. Bind local evidence to exact analyzed inputs, head/base, language, build mode, tool and pack versions, configuration digest, runner identity, SARIF digest and policy result. Reuse only within approved trust/freshness boundaries; prepare/bind must not rerun analysis when valid evidence exists. Hosted evidence must identify trusted workflow and analyzed revision. SARIF is a report, not inherently a trusted attestation. Preserve hosted merge protection and distinguish analysis completion, alert policy and upload/processing failures. Fail closed for missing mandatory results; do not silently lower severity thresholds or suppress findings.
7. For `validation/evidence/**` or other non-shipping specimens, first prove they are not consumed by product builds, runtime or privileged automation. Prefer inert fixtures or isolated intentional-vulnerability test assets. Any exclusion must be narrow, reviewed, documented with owner/reason/expiry, and tested against product leakage. Use supported configuration or individual alert dismissal with audit trail only under approved policy; no blanket warnings or folder-wide exemption without explicit Founder decision. Keep intentional security regression fixtures in a separately controlled qualification path.
8. Use representative historical alerts to prove early lint feedback where applicable, and cross-file taint fixtures to prove CodeQL still detects flows from changed to unchanged code. Compare local and hosted results for supported configurations; explain differences, including PR baseline/new-alert semantics. Verify clean code, pre-existing findings, threshold boundaries, failed extraction, missing SARIF, stale evidence, query update, shared library changes and required check enforcement. Never introduce live exploitable product code solely to benchmark.

**Performance and decision gate:** Maintain AC02/03 and the ten-minute end-to-end objective. Target cheap lint feedback in seconds and first actionable admission failure within two minutes; report CodeQL-specific time-to-alert separately rather than promising all semantic findings within two minutes. Compare hosted-only optimized analysis versus selective local plus hosted analysis using warm/cold runs and total elapsed time, compute and disk. Adopt mandatory local analysis only if measured net benefit and security necessity justify it, with explicit Founder approval. Do not count parallel work as free or move scanning outside the measured journey. If authoritative security requirements exceed the budget, report the measured constraint and options; do not weaken security.

## 5. Work contract decomposition and implementation order

PIE shall translate the following into repository-native stories, tasks, acceptance tests, dependencies and evidence requirements. Use manageable independently qualified increments; decide one WC versus linked WCs according to current governance. The proposed sequence below is a handover design decision, not an existing approved roadmap.

| Story | Priority | Scope and implementation deliverable | Exit gate |
|---|---|---|---|
| S01 | P0 | Baseline and current-state audit: inventory every trigger, gate, hook, runner, dependency and artifact; identify duplicates and critical path; reconcile IB-139 and WC-232. | Reproducible baseline and current-state DAG, with timing and trust gaps recorded. |
| S02 | P0 | Lightweight PR control plane; canonical local consolidated testing evidence; separate validate/prepare/bind; migrate agent instructions. | AC02–03, AC09–10; no full runner pull for metadata-only preparation. |
| S03 | P0 | Fail-fast admission for governance and static checks before expensive runner/build work. | AC01; negative fixtures demonstrate expensive jobs never start on admission failure. |
| S04 | P1 | Consolidate hosted CI and Code Quality plan/preflight/runner resolution; affected fan-out, required status aggregation, concurrency cancellation. | AC13, AC15; preserve required check semantics and branch protection. |
| S05 | P0/P1 | Component fingerprints, trusted candidate publication, exact digest scanning, attestation verification and promotion. | AC04–09; prove no second build for valid promoted candidate. |
| S06 | P1 | Main release assembly with verified carry-forward digests; separate merge validation from publication; resolve V7 decision if necessary. | AC06, AC10–12; exact-seven manifest and successful main gate remain mandatory. |
| S07 | P2 | Profile Business Platform and other expensive suites; sharding, compile reuse, PostgreSQL fixtures, coverage aggregation, runner sizing and Docker layers. | Measured improvement without coverage or isolation regression. |
| S08 | P2 | Review `deploy.yaml`, Azure mirroring and unchanged Container App revisions; implement only proven opportunities with authority. | AC12; missing-digest transfer and unchanged revision behavior verified where applicable. |
| S10 | P0 | CodeQL shift-left and authoritative hosted analysis optimization per §4.3; integrate with S01–S04 and security evidence contract. | AC16–22; parity, security enforcement and measured net benefit. |
| S09 | P0 throughout; final closure | Update speed policy, engineering instructions, process tests and documentation; retire superseded scripts/workflows after parity. | AC14–15; no competing live paths or stale instructions. |

Dependencies: S01 precedes implementation; S10 audit begins with S01, cheap feedback integrates with S03, local evidence with S02 and hosted analysis with S04; S02/S03 can proceed independently after baseline; S04 depends on admission/evidence contract; S05 establishes artifact identity before S06; S07 can be profiled in parallel; S08 follows release integrity proof; S09 starts with each increment and closes after parity. Prefer eliminating unnecessary work before purchasing larger runners.

### 5.1 Specific implementation investigations

Inspect Business Platform `COPY src/ /declared-src/` and repeated restore/compile; Web `COPY web/ .`, pnpm cache mount and duplicate public COPY; full test-runner disk pressure; security refresh keys and base image freshness. Separate controlled security refresh from ordinary source changes only if vulnerability freshness is preserved. Verify actual promotion variable and scoped registry permissions, including fork/untrusted PR behavior. Inspect all seven Dockerfiles and infrastructure runner dependencies before claiming complete impact coverage.

## 6. Performance measurement and qualification

PIE must establish actual before/after data for representative PRs, not cherry-picked trivial changes. Proposed protocol (confirm in WC): use comparable runner class and workloads, distinguish warm/cold cache, record queue time and active time, capture local elapsed time and hosted workflow timestamps, and report median and p90 with sample size. Aim for at least 10 routine observations where feasible; if fewer, disclose sample limitations and do not claim stable percentile compliance. Record runner-minutes, registry transfer, image pulls, dependency restore, compile, tests, scan, cache hits, evidence reuse, PR preparation, main publication and deployment. Include failed runs and retries separately. Track both end-to-end automated elapsed time excluding Founder wait and elapsed time including all waits; never omit queue time from the user-facing metric. Report post-testing-to-release-ready separately to reflect the Founder's specific pain.

| Scenario | Required proof |
|---|---|
| Docs-only | No unnecessary app builds; proposed 1–2 min |
| Isolated Web or other single component | One affected build where dependency closure permits; proposed 3–6 min |
| Routine multi-component | Correct affected set; proposed 6–10 min |
| Full-platform / cold build | Full required validation; proposed 10–15 min subject to baseline; report cold separately |
| Shared contract or library change | All transitive dependents invalidated |
| Metadata-only amend/rebase | New review/binding, safe evidence reuse where policy permits |
| Invalid signature/metadata/ledger/stale binding | Fast rejection; no expensive work starts |
| Forged/stale evidence, missing digest, wrong scan subject | Reject reuse/promotion; safe fallback or fail closed |
| Base refresh, lockfile, runner or gate changes | Correct invalidation and security freshness |
| Merge result differs from candidate | Revalidate affected inputs; never promote mismatched artifact |
| Superseded run / concurrent PR | Cancellation and isolation without corrupting trusted evidence |
| Release and deployment | Exact-seven signed manifest, authorized deployment compatibility and rollback proof |

Record each run's PR, base/head/merge SHA, workflow URL, cache condition, impact set, gate execution/reuse reasons, artifact digests, scan/attestation identities, durations and outcome. Use synthetic or authorized test changes; do not deploy solely for a benchmark without approval.

Additional S10 qualification scenarios: historical CodeQL alert reproduction; cross-file taint flow; shared dependency and query configuration changes; docs-only required status; intentional specimen isolation; missing or failed analysis; low disk; warm/cold local and hosted comparison; alert severity and baseline parity. Capture SARIF identifiers and sanitized diagnostics without exposing secrets.

## 7. Acceptance criteria (mandatory WC traceability)

| ID | Acceptance requirement |
|---|---|
| AC01 | Invalid commit, PR metadata or ledger detected within 60 seconds of admission starting; first actionable CI failure target within 2 min including queue where feasible. |
| AC02 | PR preparation <60 sec when valid evidence exists. |
| AC03 | Rebinding unchanged validated candidate <10 sec, with required review intact. |
| AC04 | Docs-only changes do not trigger unnecessary app image builds. |
| AC05 | Single-component changes build only affected images. |
| AC06 | Unchanged release members reuse verified immutable digests. |
| AC07 | Exact published candidate digest scanned and attested; promotion verifies both. |
| AC08 | Shared contract changes invalidate all dependent components. |
| AC09 | Invalid/untrusted evidence rejected; safe fallback tested. |
| AC10 | Coverage thresholds and constitutional controls unchanged; governance parity proven. |
| AC11 | Routine incremental automated delivery within 10 min at agreed percentile (proposed p90); report exceptions and V7 constraints. |
| AC12 | Existing `deploy.yaml` operational, signed exact-seven contract preserved. |
| AC13 | No duplicate expensive gate execution without recorded reason. |
| AC14 | Performance regressions visible and measurable through persistent metrics and regression tests. |
| AC15 | One authoritative engineering workflow documented and enforced; superseded paths retired. |

| AC16 | One authoritative CodeQL configuration and documented local/hosted parity; required hosted security checks remain enforced. |
| AC17 | Impact selection preserves cross-file and transitive analysis; negative fixtures prove no unsafe diff-only scanning. |
| AC18 | No mandatory heavyweight local CodeQL execution on routine prepare/bind; local diagnostics use canonical catalog and safe disk budget. |
| AC19 | Recurring supported security patterns receive fast actionable lint feedback without blanket false-positive rules. |
| AC20 | Missing, failed, stale or untrusted mandatory analysis cannot yield PASS; severity and baseline semantics tested. |
| AC21 | Any non-shipping exclusion is explicitly approved, narrowly scoped, audited and leakage-tested; otherwise existing coverage remains. |
| AC22 | Before/after CodeQL timings, peak disk, runner-minutes and end-to-end critical path demonstrate net improvement or document unresolved constraints for Founder decision. |

No closure on architectural claims alone. Map each AC to test identifiers, run URLs, measurements and artifacts. Any unmet criterion remains open unless Founder explicitly approves a documented exception. Performance targets are engineering objectives, not universal industry guarantees.

## 8. Rollout, rollback and governance decisions

PIE shall propose staged rollout with existing required checks retained until replacement parity is proven. Avoid running duplicate expensive paths indefinitely; any temporary shadow comparison must have a defined scope and retirement condition. Verify required check names and branch protection before switching workflows. Maintain a known-good workflow and release manifest rollback path; rehearse rollback in authorized non-production scope. Roll back on integrity failures, missing required checks, wrong artifact promotion or material unexplained regression. Never roll back by disabling governance.

Founder decisions required where applicable: WC authorization and sequencing; any V7 amendment; trust model changes that permit hosted evidence substitution; branch protection or permission changes; additional spend or runner purchases; deployment/environment qualification; acceptance exceptions; mandatory local CodeQL adoption, analysis coverage or alert-policy changes, specimen exclusions and any licensing/spend decisions. PIE should present concrete evidence and recommendation for each actual decision, not seek blanket approval for weakening controls.

## 9. Required PIE deliverables and first response

First inspect current repository standards, constitution, work contract registry, roadmap, validation catalog, hooks, workflow dependencies and existing speed policy. Return a concise verified findings matrix (confirmed/changed/not verified), baseline plan, proposed WC identifier and story sequence, affected files, risk/rollback plan and any genuine Founder decisions. Create the repository-native WC with AC01–22 traceability and obtain required authorization before productive implementation. Do not stop at another advisory report once authorized.

For each increment, deliver code/configuration, automated tests, signed commits and exact-head PR evidence under current rules, before/after timings, outstanding risks and next action. At closure deliver current/target DAGs, gate inventory and reuse policy, component dependency/fingerprint specification, trusted evidence and release contract, benchmark dataset, AC ledger, updated policy and agent instructions, removed legacy paths list, rollback proof and final performance report. Update the roadmap and WC registry under existing governance. Do not mark complete while old competing workflows or instructions remain active without an approved reason.

## 10. Source references and limitations

Primary source: Founder-supplied **WAOOAW CI/CD — Engineering efficiency review** (pasted markdown, 30 December 2026 handover context). Findings and original AC01–15 are carried forward from that review. Sequencing, proposed p90 protocol, negative test matrix and rollback details are additional handover requirements proposed here for PIE verification and WC ratification.

Repository references from the review (pinned snapshot; not independently reopened for this handover):
- [CI Validation Speed Policy](https://github.com/dlai-sd/waooaw-platform/blob/fd68585bba63848e2049d3c3d30b3f37d2a1d253/standards/CI-VALIDATION-SPEED-POLICY.md)
- [prepare_pr_body.sh](https://github.com/dlai-sd/waooaw-platform/blob/fd68585bba63848e2049d3c3d30b3f37d2a1d253/scripts/prepare_pr_body.sh)
- [Dockerfile.test-runner](https://github.com/dlai-sd/waooaw-platform/blob/fd68585bba63848e2049d3c3d30b3f37d2a1d253/architecture/reference/dockerfiles/Dockerfile.test-runner)
- [prepare_pr_body.py](https://github.com/dlai-sd/waooaw-platform/blob/fd68585bba63848e2049d3c3d30b3f37d2a1d253/scripts/prepare_pr_body.py)
- [precheck_orchestrator.py](https://github.com/dlai-sd/waooaw-platform/blob/fd68585bba63848e2049d3c3d30b3f37d2a1d253/scripts/precheck_orchestrator.py)
- [CI workflow](https://github.com/dlai-sd/waooaw-platform/blob/fd68585bba63848e2049d3c3d30b3f37d2a1d253/.github/workflows/ci.yaml)
- [Code Quality workflow](https://github.com/dlai-sd/waooaw-platform/blob/fd68585bba63848e2049d3c3d30b3f37d2a1d253/.github/workflows/code-quality.yaml)
- [image_promotion.sh](https://github.com/dlai-sd/waooaw-platform/blob/fd68585bba63848e2049d3c3d30b3f37d2a1d253/scripts/image_promotion.sh)
- [Business Platform Dockerfile](https://github.com/dlai-sd/waooaw-platform/blob/fd68585bba63848e2049d3c3d30b3f37d2a1d253/src/business-platform/Dockerfile)
- [Web Dockerfile](https://github.com/dlai-sd/waooaw-platform/blob/fd68585bba63848e2049d3c3d30b3f37d2a1d253/web/Dockerfile)
- [PR #770](https://github.com/dlai-sd/waooaw-platform/pull/770)
- [PR CI — Build & Test run](https://github.com/dlai-sd/waooaw-platform/actions/runs/52687970053)
- [PR Code Quality run](https://github.com/dlai-sd/waooaw-platform/actions/runs/52687969889)
- [Previous main CI run](https://github.com/dlai-sd/waooaw-platform/actions/runs/52357546795)
- [deploy.yaml](https://github.com/dlai-sd/waooaw-platform/blob/fd68585bba63848e2049d3c3d30b3f37d2a1d253/.github/workflows/deploy.yaml)
- [Engineering validation catalog](https://github.com/dlai-sd/waooaw-platform/blob/fd68585bba63848e2049d3c3d30b3f37d2a1d253/validation/engineering-validation.yaml)

No repository files, settings, workflows or infrastructure were modified by this handover. Current repository state, actual timings and access-dependent controls remain for PIE to verify.

Revision 1.1 adds the Founder-supplied latest CodeQL challenge and proposed S10/AC16–22. The CodeQL design is an engineering recommendation, not a live repository audit or independently benchmarked result. PIE must verify current GitHub-supported configuration and licensing against official documentation before implementation: [CodeQL documentation](https://codeql.github.com/docs/), [GitHub code scanning documentation](https://docs.github.com/en/code-security/code-scanning). No new external research was performed for this revision.
