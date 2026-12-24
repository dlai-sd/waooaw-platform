# WC-227 PIT Execution Contract (living record)

**Owner:** Platform IT Expert (Office 10). **Subordinate to:** `WC-227-wave1-professional-intelligence-and-employment-value.md` (accepted, PR #760 merged `e0ec83f53`) and its 42-row ledger. This is PIT's engineering commitment and living execution record. It adds no architecture, weakens no acceptance criterion, expands no scope and creates no institutional obligation. Where it conflicts with WC-227, WC-227 governs.
**Authority:** F7 given by the Founder (execution ownership and Phase A engineering). F1 to F6, F8 and F9 stay separately controlled. No live spend, Demo change, configuration publication, provider activation or deployment happens without its own explicit approval. The INR 5,000 budget guard is retained.
**Routing:** this file is committed with the execution work in the same pull requests; there is no separate documentation PR.

## 1. Commitment

PIT answers three questions with evidence, and improves the answers by correcting the product where it is authorised to: (1) intelligent digital professionals? (2) a DMA worth employing and retaining? (3) a reusable intelligence platform for different professions? Test counts, green CI and documentation do not answer them. Every outcome O1 to O13 ends EVALUATED - PASS, EVALUATED - FAIL or INCOMPLETE - NOT EVALUABLE.

## 2. Reuse (nothing is rebuilt)

| Need | Existing asset |
|---|---|
| Evaluation, scoring, comparison, thresholds, readiness, budget | `scripts/professional_evaluation/` and `tests/professional_evaluation/` (WC-225); governed chain `live_chain.py`; snapshot, compare, checkpoint tools |
| Synthetic customers and journeys | `scripts/demo_synthetic_customer.py`, `scripts/run_acceptance_with_synthetic_customers.sh` (`FAST=1`, `PLAYWRIGHT_ARGS`), `tests/journey-acceptance/`, `tests/demo-customer-walk/`, `web/tests/e2e/` |
| Authorised customer and Founder routes | `/api/conversations`, `/api/relationships/{id}/{hire-*,workbench/*,performance-reviews,trial-*}`, `/api/admin/founder/*` (Phase A record section 7) |
| DMA skills and tests | `src/digital-marketing-agent/` (Phase A record section 4) |
| Lifecycle time | Temporal workflows and time-skipping (`TrialExpiryWorkflow`, `RenewalFailureSaga`), injectable `TimeProvider` (Phase A record section 5) |
| Wave 1 fixtures | `tests/fixtures/professional-evaluation/wave1/` (dossiers, 60-scenario matrix, sealed held-out set, pre-registered criteria W1 to W9) |

Findings already recorded in `validation/evidence/wave1/phase-a-record.md` are inputs, not to be redone: E1 single-provider readiness (done, 333 of 333 tests); no L3 layer exists for DMA; live B, C-D and C-E not reproducible by the governed chain; budget guard fixed at INR 5,000; website skill exists; roadmap and registry conflicts.

## 3. Increments, deliverables and gates

Each increment ends with the Founder-facing report in the ten dimensions the Founder set (journey, intelligence, employment value, deficiencies, corrections, improvement, economics, roadmap, limitations, decisions).

### Increment 1: live evaluation readiness (no model spend)

| # | Deliverable | Requirements | Measurable done |
|---|---|---|---|
| 1.1 | E1 single-provider readiness preserved | R025 | readiness tests green; `--scope single` reports one provider enough, parity refused without two (done) |
| 1.2 | DMA L3 expertise layer: authored as model-facing domain expertise (no decision trees), reconciled with the existing L4 layers and skill domain packs, declared in the admission manifest, prepared as not-applied SQL (candidate, not expert validated) | R004, R005, R008 | readiness `skill_manifest_declares_l3_layer` PASS; a test shows the hire-pin source resolves the layer name and version and the loop consumes its text; no profession-specific branching added |
| 1.3 | Governed live path complete, including authoritative reservation and settlement evidence (D1, D2) | R010, R025, R028 | an offline run through injected ports produces a reservation lifecycle (reserve, settle, release) tied to a trace; an unproven reservation blocks FINAL as designed; scripted subjects labelled `INTERIM_SCRIPTED` |
| 1.4 | Pilot scenarios authored from the dossiers (no dossier fact leaked; guarded by `test_wave1_matrix.py`), rehearsed with scripted subjects | R001, R002, R003 | 10 pilot scenarios load under the scenario schema; rehearsal results carry evidence class "deterministic engineering verification" and are never counted as intelligence |
| 1.5 | Complete bundle C1 to C7 and prior-spend reconciliation prepared for the Founder | R038, R039 | one package: items, scope, reversibility, verification, cost, consequence; opening-balance question stated |
| 1.6 | Time mechanism investigation made executable (Temporal time-skipping against synthetic tenants) and the monthly cycle attempted offline | R009 | a recorded result: which of trial expiry, renewal, monthly plan and review can be exercised with controls intact; F8 brought forward only with a bounded engineering recommendation if insufficient |
| 1.7 | UI timing measured where an environment allows; otherwise stated as not measured | R034 | per-spec times recorded, or an explicit not-measured note with the missing prerequisite |
| 1.8 | Historical comparison proportionate check: can an external driver run the unchanged historical implementation at B, C-D, C-E without substituting current behaviour | R024 | recorded determination (current state: not reproducible through the governed chain); proportionate, no further investment unless a cheap faithful path appears |
| 1.9 | Roadmap, registry and historical record reconciliation by evidence (later merged PRs, Docker results, acceptance reports, deployment records) distinguishing missing implementation, missing verification and stale records | R031 | table per item with evidence level L1 to L5; proposed corrections listed for F9, not applied |
| 1.10 | Results register and generator in place (section 3A), Phase A deterministic results entered, matrices 1 to 9 generated with PLANNED and BLOCKED cells where live evidence is not yet possible | R030, R033, R041 | `wave1_results.py` regenerates all nine matrices from the register; tests prove it refuses unsupported rows and edits to originals; Phase A counts match the recorded Docker runs |

Gate to Increment 2: 1.1 to 1.5 and 1.10 done; F2, F3 and F4 approved by the Founder.

### Increment 2: single-provider live pilot and immediate corrections

Pilot P1 as in WC-227 (10 scenarios, 3 runs, 12 turns; C-F against plain prompt A with the judge), customer-chargeable units and evaluation-only calls kept apart, cap INR 600 inside the INR 5,000 guard. Deliverables: preserved transcripts and decisions; consumption, latency, reservation, settlement and spend measured; deficiencies with root cause class (expertise, model reasoning, prompt or context, memory and learning, orchestration, execution capability, governance, billing, configuration, external dependency, testing asset); corrections and a comparable retest on the affected scenarios; the measured forecast for the rest. P2 (second provider) runs only after F1 and does not block P1. Requirements: R002, R005, R010, R013, R016, R018, R024 (A against C-F), R025, R026, R028, R029, R030, R033, R035, R038, R041.

### Increment 3: employment value and profession independence

Representative journeys across all six businesses, personalities and Hindi, Marathi and English, DMA lifecycle from discovery to renewal, WAOOAW employing its own DMA (three offerings), the paired consistency and revision scenarios, the 16 resilience scenarios, and the Tutor, Trading (paper) and Agriculture examinations on the common layer with attribution of every finding to layer or profession. One employment value record per representative journey. Requirements: R002 to R023, R027 to R029, R011, R012 (re-verification by execution including website and publication). Time-dependent outcomes use the R009 result and are classified honestly.

### Increment 4: consolidation

Comparative evaluation (what a plain model, expertise, context, learning, governed execution and in-wave corrections each added, never conflated), economic evaluation, Founder evaluation on the same relationships, ten scorecards, employment value records, engineering improvement record, roadmap assessment, final report answering the three questions and thirteen outcomes. Requirements: R024 to R033, R035 to R042.

## 3A. Testing results deliverable (cumulative, quantitative, maintained from now)

**What the Founder gets.** Nine result matrices, kept current in the same commits as the execution work, from which WAOOAW's intelligence, employment value, reliability and readiness can be judged without repeating the synthetic customer journeys. They are tables of counts and measured values, each row traceable to execution evidence; narrative never substitutes for a number.

**How (reuse, no new application).** One append-only run register, `validation/evidence/wave1/results/execution-register.jsonl`, holds one line per executed or planned test unit. A small generator added to the existing package, `scripts/professional_evaluation/wave1_results.py` (same pattern as `qualify.py` and its table output), reads the register plus the existing evidence it already points to and writes the nine matrices as one Markdown file, `validation/evidence/wave1/results/testing-results.md`. Existing assets stay the source of truth and are referenced, not copied: professional-evaluation records and snapshots, acceptance reports from `run_acceptance_with_synthetic_customers.sh`, Docker test output, spend ledger, readiness reports. No dashboard application, database or parallel reporting framework is created.

**Register line (fields).** `id`, `matrix` (scenario id from the coverage matrix, or a named test), `kind` (journey, intelligence, skill, resilience, profession, economics, defect-retest, roadmap, engineering), `business`, `personality`, `language`, `stage`, `attempt` (1 for the first execution, 2 and above for retests), `supersedes` (the id of the attempt it retests, else empty), `evidenceClass` (one of the six), `status` (PLANNED, EXECUTED-PASS, EXECUTED-FAIL, BLOCKED, NOT EVALUABLE), `verdict` (EVALUATED - PASS, EVALUATED - FAIL, INCOMPLETE - NOT EVALUABLE where an outcome-level verdict applies), `score` (WC-225 rubric dimension scores where applicable), `costPaise`, `latencyMs`, `tokensIn`, `tokensOut`, `evidenceRef` (path and SHA-256 of the transcript, record, trace, report or log), `headSha` (candidate commit), `defectId` (if any), `recordedAt`. A line without an `evidenceRef` is refused by the generator, except PLANNED lines.

**Initial failures and retests stay separate.** An attempt is never edited or removed; a retest is a new line with a higher `attempt` and `supersedes`. The matrices show the first-attempt result and the latest result side by side and count a defect as corrected only when a retest line passes against the same scenario at a later head.

**The nine matrices.**

| # | Matrix | Rows and columns | Source of evidence |
|---|---|---|---|
| 1 | End-to-end lifecycle, six businesses | business x stage (discovery, trial, Jigsaw, package, hire, induction, goals, monthly plan, work, performance, learning, review, renewal): planned, executed, passed, failed, blocked, first-attempt and latest result | acceptance and journey reports, conversation transcripts, API call logs |
| 2 | Intelligence comparison | scenario class x condition (plain LLM A; WAOOAW C-F before Wave 1 corrections; C-F after; second provider when F1 allows; historical B, C-D, C-E shown as INCOMPLETE - NOT EVALUABLE with reason): rubric dimension means, pass share, critical failures, cost, latency | professional-evaluation records, compare output, snapshots |
| 3 | DMA eleven responsibilities | responsibility x skill: initial class, executed, passed, failed, blocked, external dependency, latest class after execution | skill execution traces, DMA tests, S4 runs |
| 4 | Personality, language and resilience | personality x language and resilience kind: executed, passed, failed, floor breaches, recovery outcomes, validation label | S1, S2, S5, S6 runs, detector outputs |
| 5 | Employment value and economics | business: affordable plan share, verified work items, synthetic performance movement, expenditure (provider cost, customer price, allowance used), gaps, renewal justification quality, W1 to W9 criteria | employment value records, reservations and settlement, spend ledger |
| 6 | Profession independence | profession (DMA, Tutor, Trading paper, Agriculture) x examination: pass share, contamination probes, layer-versus-profession attribution, validation label | S7 runs |
| 7 | Defect register | defect id: symptom, evidence of first failure, root cause class, correction (commit), retest id, before and after measure, status (open, corrected, dispositioned) | the register lines with `defectId` |
| 8 | Roadmap capability qualification | M1 to M6, AO-M1, WC-225, WC-226 capability: level L1 to L5 with the evidence reference for each level claimed | register, reconciliation record |
| 9 | Execution dashboard, three separate parts that are never summed: 9A synthetic customer execution (scenarios, skill executions, profession examinations, employment value records: planned, executed, passed, failed, blocked, retested), 9B deterministic engineering verification (executed, passed, failed, defects corrected, retested, first failures preserved), 9C roadmap reconciliation items (provisional until historical execution evidence is reconciled; not tests); spend against the guard; open defects; outcome O1 to O13 states | the register |

**Cadence and ownership.** PIT updates the register as each run completes and regenerates the matrices in the same commit as the run's evidence; each increment report quotes the current counts. Phase A results are entered now, labelled deterministic engineering verification, and counted separately from intelligence evidence (a scripted pass is never an intelligence pass). Matrices that depend on live runs show PLANNED or BLOCKED with the blocking decision until the run exists.

**Controls.** The generator refuses unsupported rows (no evidence reference), refuses a retest that edits the original, and refuses to label a scripted result as genuine model reasoning. A matrix cell with no executed evidence is shown as not evaluated, never as zero failures. The register and matrices are subject to the same evidence-integrity rule as every other Wave 1 evidence (R035, R041) and add no requirement: they are how R030, R032, R033 and R041 are delivered.

## 4. Defect handling (applies to every increment)

1. Preserve the original evidence (transcript, decision, trace, cost) before any change.
2. Diagnose the root cause class.
3. Correct in scope. No safety control, threshold or scenario is changed to hide a failure; a floor breach fails its scope and is never offset.
4. Retest the same scenarios and held-out comparables; the held-out set is never used to tune.
5. Record before and after in the engineering improvement record (R033); unresolved items stay in it.
6. Findings in WC-226 territory (halt gate, runway notification, billing decoupling) are recorded and routed, not implemented here.

## 5. Shared engineering changes (three pull requests in total)

Wave 1 uses three pull requests in total (Founder direction 2026-12-24). PR-1 (#761, Increment 1): E1 readiness, L3 layer and manifest declaration, governed-path ports, pilot scenarios and scripted rehearsal, fixtures, this contract, the cumulative results register and approval package. PR-2 (Increment 2): corrections found by the live pilot, their retests, and the pilot's measured results and forecast. PR-3 (Increments 3 and 4 together): corrections found by the journeys and examinations, the comparative, resilience, economic and Founder evaluations, the scorecards, employment value records, engineering improvement record, roadmap assessment and final report. There are no separate documentation or reporting PRs: the cumulative results (register and `testing-results.md`) are updated in the same commit as each run's evidence and carry across all three. Each PR carries Docker regression at the exact head and the author review; no PR is split for convenience.

## 6. Controls

| Control | Rule |
|---|---|
| Expenditure | INR 5,000 guard retained; pilot cap, estimate and ceiling are proposals; every live call goes through the budget guard and spend ledger; raising the guard is a reviewed code and ledger change taken only after Founder approval |
| Testing | API-first through authorised customer and Founder routes; no privileged access or database access; UI tests retained and uplifted with measured times; targeted Docker tests while iterating, consolidated validation before each PR |
| Deployment and configuration | none without explicit approval; C1 to C7 are prepared, not applied |
| Evidence | every item carries one of the six evidence classes; scripted output is never intelligence; synthetic value is never real customer outcome; historical checkpoints are never rebuilt or substituted |
| Quality gates | constitutional, security, evidence and CI gates unchanged; platform state refresh before first push; ratchet on a clean tree |

## 7. Founder decisions and exact blocking scope (WC-227 canonical table)

F2 opening spend statement, F3 spend stages, F4 Demo bundle C1 to C7 block only live turns. F1 blocks only second-provider parity. F5 blocks only final scoring against ratified values. F6 blocks only the words "independently validated". F8 only if PIT's R009 result shows existing mechanisms insufficient. F9 only the application of record corrections. Everything else continues.

## 8. Completion against the thirteen outcomes

| O | Question | Answered by | State |
|---|---|---|---|
| O1 | How intelligent today | A against C-F, scorecards | not started |
| O2 | WC-225 improvement | A against C-F; historical conditions not evaluable (recorded) | not started |
| O3 | Genuine marketing expertise across businesses | S2 | not started |
| O4 | Personalities, languages, constraints | S1, S2, S6 | not started |
| O5 | Retains, learns, improves | S5 | not started |
| O6 | Judgement and explained changes | S5 paired scenarios | not started |
| O7 | Selects and composes skills | S3, S4 | not started |
| O8 | Continuous value through employment | S3, S4, S9 and R009 | not started |
| O9 | Hire and renew | employment value records | not started |
| O10 | Different professions, no contamination | S7 | not started |
| O11 | Resilience | S6 | not started |
| O12 | Cost | S9 | not started |
| O13 | Roadmap capability demonstrated | S10, R031 | Phase A reconciliation done |

## 9. Execution log

| Date | Increment | Event | Evidence |
|---|---|---|---|
| 2026-12-24 | Phase A | E1 single-provider readiness; Wave 1 fixtures; findings recorded | commit `2cdd5be7f`; `validation/evidence/wave1/phase-a-record.md`; 333 of 333 tests |
| 2026-12-24 | Phase A | PR #760 merged (`e0ec83f53`); F7 effective; this contract written | merge record |
| 2026-12-24 | Increment 1 | Founder added the testing-results deliverable (section 3A); DMA L3 layer authored (prepared, not applied) | `src/digital-marketing-agent/contracts/prompt-layers/digital_marketing_expertise.l3.md`, `infrastructure/postgres/prepared/99zzzzzzzz-wc227-01-dma-l3-layer.sql` |
| 2026-12-24 | Increment 1 | Results register and generator in place; Phase A deterministic results and defects D-001, D-002 (first failure and retest kept separately) entered; nine matrices generated | `validation/evidence/wave1/results/execution-register.jsonl`, `testing-results.md`, `scripts/professional_evaluation/wave1_results.py`; 349 of 349 evaluation tests |
| 2026-12-24 | Increment 1 | Dashboard split so engineering passes are never customer journeys; roadmap matrix marked provisional (Founder direction) | `testing-results.md` sections 8 and 9A to 9C; synthetic customer units executed: 0 |
| 2026-12-24 | Increment 1 | Real governed-chain ports (customer conversation, Founder trace, trace-backed settlement) over existing routes; the authoritative reservation lifecycle has no read route (E-1); ten pilot scenarios authored and rehearsed with scripted ports at zero cost | `scripts/professional_evaluation/live_ports.py`, `tests/fixtures/professional-evaluation/wave1/scenarios/`, 378 of 378 regression |
| 2026-12-24 | Increment 1 | Consolidated Founder approval package prepared (decisions 1 to 6, bundle C1 to C7, pilot cap INR 600) | `validation/evidence/wave1/pilot-approval-package.md` |
| 2026-12-24 | Increment 1 | Founder fixed three PRs for Wave 1: #761 (Increment 1), one for Increment 2, one for Increments 3 and 4; no documentation or reporting PRs | section 5 |
| 2026-12-24 | Increment 2 | #761 merged (`1e29e29f8`). Merge gates set by the Founder: #761 merged starts the live pilot and corrections; PR-2 merged starts the full synthetic customer evaluation on the corrected implementation; PR-3 merged completes Wave 1 subject to evidence acceptance | Founder direction |
| 2026-12-24 | Increment 2 | B1 to B3 accepted (explicit periods for plans and reviews; trial expiry evidenced offline; renewal-failure saga tests added, 4 passed). B4 deferred: recurring billing not evaluated, recorded as INCOMPLETE - NOT EVALUABLE; no F8 expansion | `b3-renewal-failure-saga-time-skipping.log`, register `tm-04`, `tm-03` |
| 2026-12-24 | Increment 2 | Independent review R01 to R06 addressed on `ib/227/pilot-corrections`: responsive customer, reply correlation, pilot cap and timeout reconciliation, register identity and digests, L3 resolution verified and consumption gap D-003 found, lifecycle spec and reader | register `rv-01` to `rv-05`, `d003-1`; `validation/evidence/wave1/pilot-approval-package.md` revision 2 |
| 2026-12-24 | Increment 2 | Founder approved C1, C2, C4 (pilot variant), C7 for Demo; C1, C2, C7 applied (job `job-demo-wc124-database-update-feo2d01`, passed); D-003 corrected (E-2: pinned L3 composed before L4 in the employed pass; 40 C# tests; not deployed) | `validation/evidence/wave1/results/logs/demo-config-c1-c2-c7-update.log`, `d003-attempt2-l3-composed.log` |
| 2026-12-24 | Increment 2 | Opening balance confirmed by dated ledger entry (INR 5,000 available; prior spend INR 50,000 historical); local governed chain found infeasible (D-005, kept separate); prompt-level L3 experiment on `gemini-3.6-flash`: INR 94.94 spent of the INR 600 cap | `scripts/professional_evaluation/spend_ledger.v1.json`, `local-integration-environment-gap-matrix.md`, `l3-experiment-prompt-level-attempt{1,2,3}.jsonl` |
| 2026-12-24 | Increment 2 | Defects D-004, D-006 corrected, D-007 diagnosed and corrected (100 percent of L4 and 98.4 percent of L3+L4 references resolved; two malformed references kept as a real defect with regression tests), D-008 corrected (ten pilot gold definitions, comparable dimensions), D-009 and D-010 open; L3 version 2 candidate prepared, not applied | `prompt-level-diagnosis-2026-12-24.md`, `comparable-dimensions-rescore-2026-12-24.md` |
| 2026-12-24 | Increment 2 | R01 reservation lifecycle route built and tested (11 C# tests) on a read-only projection; Founder approved C6 (individually justified switches), C8 (restricted read-only grant), L3 v2 authoring; readiness now enforces ledger reconciliation and switch necessity; allowance resized to 30 units (13 relationships, 390 of 500) | `Wc227ReservationLifecycleTests.cs`, `r01-reservation-lifecycle-route.log`, approval package Revision 3 |
