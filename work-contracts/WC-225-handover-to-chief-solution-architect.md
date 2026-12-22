# Handover To The Chief Solution Architect: WC-225 Common Professional Intelligence Engine

**From:** Chief Enterprise Architect (Office 04), 2026-12-22, at the Founder's instruction
**To:** Chief Solution Architect (Office 05)
**Status:** Instruction and evidence. It grants no implementation, deployment, spend or ADR-acceptance authority. The Founder alone grants those. **Fulfilled and superseded in part (2026-12-22):** the Chief Solution Architect's package (seven build packs for nine stories and the start-here index) now controls design detail; where this brief and the packs differ, the packs and the contract control.
**Where the work lives:** the tip of branch `ib/225/common-professional-intelligence-engine` in this repository (contract and ledger as committed in `0202c91f`, then this handover), built on `origin/main` `34349e12`. No pull request is open and nothing is pushed. Start from that branch; the Founder decides when it becomes a pull request.

## 1. Read This First (three minutes)

The Founder wants WAOOAW's employed Digital Professionals to behave as AI-native professionals: understand, observe, reason, remember, decide, act only within authority, prove what they did, and improve. The Enterprise Architect has designed the boundary and the contract. **Your job is to turn it into a groomed, implementation-ready contract that the Platform IT Expert (Office 10) can implement, test and deploy through the repository's CI/CD pipelines without inventing anything.**

| You receive | File |
|---|---|
| The Work Contract (9 stories, 72 requirements, floors, tunable thresholds, stop conditions) | `work-contracts/WC-225-common-professional-intelligence-engine.md` |
| The requirement ledger (bound to the contract's SHA-256 digest; passes the Docker validator) | `work-contracts/WC-225-requirements.yaml` |
| Investigation findings F1 to F11, discrepancy register D-01 to D-19, impact assessment, risk register, escalations E1 to E5, handoff notes, author review, and the Mulund simulation (S-01 to S-12) | `work-contracts/WC-225-investigation-and-handoff.md` |
| This instruction | `work-contracts/WC-225-handover-to-chief-solution-architect.md` |

## 2. Background

- **Founder draft.** The Founder wrote a draft WC-225 on 2026-12-22 and instructed the Enterprise Architect to examine it against the real repository, not to reformat it. The result differs from the draft in eight places (contract section "What This Contract Changed"), the most important being that **only DMA is a real professional**: Trading is a 38-line stub, Tutor and Agriculture have specifications and no code. The core is therefore proved on DMA, a Trading stub, and two synthetic conformance professionals that are never described as customer-ready.
- **Why the work matters.** The bounded planner of ADR-072 runs only inside the Trial. An employed professional is routed by a deterministic journey planner, and the model interprets and completes skills; it does not choose next steps from evidence. The goal is one reusable loop in the Professional Runtime that any admitted professional uses through declarations, with measured quality and proven isolation.
- **Simulation.** The Enterprise Architect ran a Beauty Artist (Mulund West) and a Dentist (Mulund East) through the contract and probed today's deterministic reader. Twelve gaps were repaired. Re-run those two customers against your specifications as part of your readiness test (section 6, T9).

## 3. Fixed Decisions (do not reopen)

| # | Decision | Source |
|---|---|---|
| D1 | The roadmap deviation for WC-225 is approved. `ROADMAP.md` is not edited; WC-168 to WC-173 are untouched | Founder, 2026-12-22: "authorized - roadmap deviation." |
| D2 | The Enterprise Architect set the quality thresholds; the Founder tunes them on a screen after Founder login | Founder, 2026-12-22: "i will tune values if required and you need to set values based on your analysis. Founder shall have screen on founder login of application to change" |
| D3 | AI-native means the model is used for everything that benefits from judgement; translations are AI-written; no permission screen to read public pages (consent lives in the trial and hire terms) | Founder decisions of WC-222 (2026-12-20) |
| D4 | The first DMA proof comes before generalisation, and WC-213 removal operations are excluded pending the Article XI question | WC-224 Record Control and Authority And Scope |
| D5 | Ten architectural principles, the decision set, the floors and the six-core roles in the contract | The contract |

## 4. Open Founder Decisions And How You Proceed

Design and specify against the **recommended default** in every case, mark the dependency in the specification, and do not start or authorise the gated step.

| # | Decision | Recommended default you design for | What stays gated |
|---|---|---|---|
| E1 | May Stories 3 to 8 start before WC-224 Milestones B and C complete | Yes, synthetic evidence only, reusing `outcome_proof` as the generic verifier | Implementation of Story 3 onward |
| E2 | Accept the Professional Intelligence Loop ADR (ER-A), which amends ADR-072 additively (ESCALATE, PLAN, employed use) and decides whether `SKILL_COMPLETION` carries the loop or a new closed generation kind is needed | Accept | Story 3 code. **ER-A is an Enterprise Architect output and is not yet written**; it is the first follow-up, delivered on the Founder's request. Write Story 3 to the contract's constraints and mark it "pending ER-A" |
| E3 | Second provider credential and a capped evaluation budget | Cap of INR 5,000 for the first full cycle | The second-provider run (R066) |
| E4 | Independent domain reviewers | Keep `CANDIDATE - NOT EXPERT VALIDATED` labels; name reviewers before any activation | Any claim of expert validation; any use of a dental pack's advertising constraints |
| E5 | Corrections to `ROADMAP.md` | Wait for the R009 audit table | Any edit of `ROADMAP.md` |

Stories 0 to 2 (records, evaluation harness, thresholds screen) have **no gate** and may be groomed and sequenced first.

## 5. Objectives And Expected Outcomes

**Objective.** Produce a groomed package that lets the Platform IT Expert implement, validate and deploy WC-225 through CI/CD with no design discretion.

**You must deliver**

1. **The implementation-ready contract.** Follow the WC-220 precedent: append a "Chief Solution Architect Review" section to `work-contracts/WC-225-common-professional-intelligence-engine.md`, recording each finding and each repair. You may reword, split or add requirements only to make them decomposable; record each change, **preserve the business intent, the ten principles, the floors, the thresholds, the milestone gates and the Founder decisions, and introduce no Founder-reserved decision**. After any change re-bind the ledger digest and pass the Docker validator.
2. **Build packs and an index**, one per component group, in `architecture/reference/components/`, plus a "start here" index for the Platform IT Expert in the style of `ai-native-trial-implementation-start-here.md`. Each pack carries: purpose, requirements traced, what exists today (verified paths), what is new, field-level interface contracts, failure modes, observability, security and privacy, test plan with fixture names, build order, gates, open items with deciders, review notes.
3. **Interface and data contracts** the contract leaves to you: the reasoning request and decision-proposal schema (provider-neutral, versioned); the threshold store and snapshot with replayable provenance and its audit; the replayable turn record; the version-binding record against the eleven binding elements; the port that separates the Trial from the planner; the additive manifest and AEC fields (including regulated-domain constraints); the evaluation scenario, run-record and scoring schemas; the blast-radius matrix runner.
4. **A test strategy and quality-gate plan**: Docker commands per slice, coverage and static gates, the fitness-manifest and capability-register entries to add, the exact-candidate evidence binding, the repeated-run and per-language measurement rules, and where the Founder thresholds snapshot enters qualification.
5. **A release and CI/CD plan** (section 7).
6. **A dependency-ordered Work Component plan** with pull-request slicing (suggested: A records; B process-control standard line; C harness and thresholds screen; D core loop; E expertise and continuity; F execution, isolation and qualification), each with an acceptance oracle, prerequisites, exclusions, rollout, rollback and stops.
7. **An implementation-readiness result** (section 6, T9) and your author review, then submission to the Founder.

**Expected outcome.** A Platform IT Expert who reads only the start-here index, the engineering map, `PROJECT_STATE.md` and the contract can implement each milestone, run the Docker suites, open a pull request that passes the pre-checks, and have the Founder deploy through the pipeline, with every requirement ending in evidence in the ledger.

## 6. Instructions

Follow your office card (`.github/agent-context/office-solution-architect.md`) and the Engineering Map. Find code with `scripts/run_engineering_map.sh --find <term>` and open only the files it names; read code only to verify claims. Do not invoke another office or sub-agent unless the Founder asks. Docker only; no host Python.

| Task | Do |
|---|---|
| T1 Verify | Spot-check the findings and discrepancy register against the repository (at least F1, F2, F5, F6, F8, D-05, D-07, D-17). Record any finding you cannot reproduce and return it to the Enterprise Architect rather than designing around it |
| T2 Pin | Pin the architecture: ADR-062, 064, 068, 069, 070, 071, 072, the AEC, the AI-Native Standard. Confirm which decisions need an Enterprise Architect record (ER-A to ER-D) and mark each dependency. You may not alter reference architecture or redefine capabilities |
| T3 Trace | Trace four journeys end to end with files and contracts: an employed customer turn (Business Platform, Professional Runtime, adapter, AI Runtime, Constitutional Engine, Billing Engine, back to Web); a Founder threshold change and a qualification run; a professional upgrade and rollback; a stop during a multi-step workflow |
| T4 Decompose | Assign each requirement to a component and owner, split shared-core from professional-specific changes, and name the regression each change class triggers (R058) |
| T5 Specify | Write the contracts in section 5 item 3 with protocol semantics, identity, authorisation, versioning, limits, idempotency, errors, timeouts, retries, compatibility, telemetry and degraded behaviour. A missing detail is a specification defect, not implementation discretion |
| T6 Reuse | For each capability record reuse or a build-versus-adopt determination: ADR-072 planner, tool loop, credit guard, `policy.check`, `outcome_proof`, WC-213 ledger, Founder switches, journey-acceptance harness |
| T7 Test | Write the test strategy (section 5 item 4) |
| T8 Release | Write the release plan (section 7) |
| T9 Readiness test | (a) Mechanical, in Docker: every requirement is in exactly one component and one story; every dependency points to the same or an earlier step; every reference resolves; every requirement has Docker, journey or Founder evidence. (b) Tabletop: re-run the Beauty Artist (Mulund West) and Dentist (Mulund East) scenarios, the Founder threshold change, a two-customer same-locality case, a pack update during an employment and an Emergency Stop mid-campaign against your specifications and record each result. Repair every finding |
| T10 Review and submit | Author review against the Founder objective, the ten principles, the floors and your quality gate; then submit to the Founder. Escalate only Founder-reserved matters in the five-part form (decision, alternatives, consequences, recommendation, evidence) |

## 7. CI/CD And Release Expectations (the plan you must specify; you do not authorise it)

These are the repository's actual controls; your release plan cites them and adds only what WC-225 needs.

1. **Branch and commits.** `ib/225/<slug>` from fresh `origin/main` (`origin/main` must be an ancestor of the implementation head). Conventional commit types only (`feat fix constitutional cct security docs refactor perf test chore ci revert`; not `style`), subjects ending `(WC-225)`, body lines of 100 characters or fewer, the `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>` trailer.
2. **Local validation.** Docker runners only (Engineering Map section 2 and `validation/engineering-validation.yaml`): one slice per pytest invocation; .NET gate 90 percent line and 80 percent branch; web tests; ledger validator; platform-state refresh `sh scripts/run_platform_state_refresh.sh` before the last commit; Engineering Map `--write` before the last code commit; format only the files the preflight names.
3. **Pull request.** Push, `gh pr create` from `.github/pull_request_template.md`, then `scripts/prepare_pr_body.sh --body-file <abs path> --base origin/main --expected-worktree "$PWD" --expected-head "$(git rev-parse HEAD)" --update-pr <N>` (about 15 minutes), with the head-bound `AI-Native Conformance:` line and author review bound to the exact 40-character head. Never `--no-verify`. Never `git add -A` while scratch files are in `test-results/`.
4. **CI.** `.github/workflows/ci.yaml` (build and test, validation plan, image builds) must pass on the exact head. A green badge is not requirement evidence; the ledger is.
5. **Merge.** The Founder reviews and merges; nobody else. Do not merge while a deployment runs (the deployment guard compares the release SHA with the latest `main`).
6. **Deployment.** Founder-dispatched only: `.github/workflows/deploy.yaml` (Environment Deployment) with environment, plan or apply, calling the Environment Deployment Engine. Demo first. Every new switch ships **default off**, with no value in the demo, UAT or Production settings files; the Founder enables per environment. Apply SQL before images (numbered, additive init-chain files with the `-- wc177-apply: update` header). Run the web image and probe `/api/health/live` and `/` before deploying it.
7. **Verification and evidence.** After a Founder-authorised Demo deployment: compare Demo image revisions with `main`, then run the journey-acceptance pack and read `OUT/results.jsonl`, not the ticks. Record deployed and verified as separate statuses from merged.
8. **Rollback.** Per professional: restore the previous admitted artifact (R061); disable the new switch; databases are additive so no data rollback is needed. State the exact steps and who runs them.
9. **Promotion.** UAT and Production are separate Founder decisions outside WC-225.

## 8. Constraints And Known Traps

- Platform code (`src/business-platform`, `src/professional-runtime`) must not name an agent; `tests/contract/test_wc174_modes_and_boundaries.py` fails otherwise.
- No new internal workload route until a compact grant format exists: the grant secret is within a few bytes of its 4 KiB headroom (D-17). Story 2 therefore uses an exported snapshot with replayable provenance and no workload route.
- Editing `standards/AI-NATIVE-STANDARD.md` or `scripts/validate_requirement_ledger.py` is a process-control change (their digests are in `validation/process-control.yaml`).
- The DMA image copies only `runtime_contract`, `digital_marketing`, `contracts`; the Professional Runtime image has no `runtime_contract` or `jsonschema`, so shared rules are duplicated with a test keeping them equal.
- The ledger enum has no FAIL or NOT_WITNESSED; use BLOCKED or PLANNED with a note.
- Never edit ADRs, `ROADMAP.md`, Class 1 documents or the Work Contract's business intent; never create an ADR (the Enterprise Architect does).
- Tutor and Agriculture are synthetic and unverified: never present them, or any regulated claim, as authoritative or customer-ready.
- The Article XI question on WC-213 removal operations stays open: neither extend nor test them.
- No live side effect, real customer data, real children, real farmers, live order path, spend beyond existing settings or new credential.

## 9. Stop Conditions For This Handover

Stop and return to the Founder if: a finding cannot be reproduced and the design depends on it; a requirement cannot be decomposed without a Founder-reserved decision; a technology choice needs an ADR that does not exist; two owners overlap on one boundary; an implementer would have to invent a path, state, error behaviour or test oracle; or a required Docker test cannot run.

## 10. Acceptance Of This Handover

The handover is complete when: the contract carries your review and the ledger validates against its new digest; every build pack and the start-here index exist; the readiness test passes with the Mulund scenarios recorded; the release plan names each pipeline step, owner, evidence and rollback; open items are listed with deciders; and the package is submitted to the Founder. The Enterprise Architect remains available for ER-A to ER-D and for any finding you return.
