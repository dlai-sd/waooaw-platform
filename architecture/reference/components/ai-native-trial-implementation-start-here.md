# AI-Native Trial: Implementation Start Here (Specification Index, Build Order And Requests)

**DRAFT FOR FOUNDER APPROVAL - NOT APPROVED.** Documentation only. No implementation is authorized.

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/ai-native-trial-implementation-start-here.md` |
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-17, one pass requested by the Founder |
| Work Contract | `work-contracts/WC-220-ai-native-trial.md`, ledger `work-contracts/WC-220-requirements.yaml` (story 0, requirement WC220-R004) |
| Reader | Platform IT Expert (INST-010), only after Founder approval of these specifications and current-session authorization of the contract |
| Prohibited until then | Any file under `src/`, `web/`, `tests/`, `infrastructure/` or `scripts/` for this contract (C-059; Stop Conditions) |

## 2. The Package

Eight build packs and this index. Each pack has the same sections: purpose, requirements traced, what exists today (verified paths), what is
new, component and interface contract (field-level JSON or YAML), failure modes, observability, security and privacy, test plan with
fixture names (Docker), build order, gates, open items with deciders, and review notes (section 8 below).

| Pack | File | Stories | Requirements |
|---|---|---|---|
| 1 Journey and entry | [ai-native-trial-journey-and-entry-build-pack.md](ai-native-trial-journey-and-entry-build-pack.md) | 1 | R005 to R009, R048, R055, R056 |
| 2 Workspace and output renderer | [ai-native-trial-workspace-and-output-renderer-build-pack.md](ai-native-trial-workspace-and-output-renderer-build-pack.md) | 0B, 2 | R006, R010, R012, R013, R014, R047 |
| 3 Planner and trajectory | [ai-native-trial-planner-and-trajectory-build-pack.md](ai-native-trial-planner-and-trajectory-build-pack.md) | 3 | R011, R016, R019 to R021, R023, R025, R049, R052 to R054 |
| 4 Tools, spend and tranches | [ai-native-trial-tools-spend-and-tranches-build-pack.md](ai-native-trial-tools-spend-and-tranches-build-pack.md) | 2, 3 | R015, R017, R018 |
| 5 Goal calculator and composer | [ai-native-trial-goal-calculator-and-composer-build-pack.md](ai-native-trial-goal-calculator-and-composer-build-pack.md) | 4 | R024, R026 to R030, R039 |
| 6 End, hire and handoff | [ai-native-trial-end-hire-and-handoff-build-pack.md](ai-native-trial-end-hire-and-handoff-build-pack.md) | 5 | R031 to R035, R051, R057 |
| 7 Domain pack and economics | [ai-native-trial-domain-pack-and-economics-build-pack.md](ai-native-trial-domain-pack-and-economics-build-pack.md) | 3, 6 | R022, R036, R039, R048 |
| 8 Founder surface and enforcement | [ai-native-trial-founder-surface-and-enforcement-build-pack.md](ai-native-trial-founder-surface-and-enforcement-build-pack.md) | 0B, 6 | R037, R038 to R040, R041 to R046 |
| 9 Induction puzzle, tabs, reader and second entry (amendment A1) | [ai-native-trial-induction-puzzle-and-conversation-build-pack.md](ai-native-trial-induction-puzzle-and-conversation-build-pack.md) | 1, 2, 3 | R059 to R064 |

Requirements R001 to R003 and R050 are the Chief Enterprise Architect's decision records (section 7.2), not build packs.

### 2.1 How the pieces fit

```text
Visitor --card--> Registration (notice recorded) --intent--> Trial start (BP -> Billing -> PR workflow)      [pack 1]
                                                                  |
                         Workspace shell: conversation window  +  output window (closed catalogue)            [pack 2]
                                                                  |
        TurnPlanner (PR): propose -> AdmissionGate -> capability (skill operation, tool loop, trial-safe)     [packs 3, 4]
           |  reads: context, ledger, observe (budgeted)   spends: TRIAL grant lot 20,000 paise, tranches     [pack 4]
           |  records: planner.turn timeline events, ledger predictions and lessons                           [packs 3, 5]
           +--> goal.calculate (range, evidence classes) --> TrackComposer (Acting/Watching/Off) --> outputs   [pack 5]
                                                                  |
        Trial end: story --> hire (new relationship, carry-over, payment confirmation time) --> confirm goal  [pack 6]
        Domain packs (data) feed vocabulary, seasons, priors, look                                            [pack 7]
        Gates, register, scorecard, golden journeys keep every later build AI-native                          [pack 8]
```

Services touched, so the builder knows the blast radius: **Web** (`web/`), **Business Platform** (`src/business-platform`, .NET),
**Billing Engine** (`src/billing-engine`), **Professional Runtime** (`src/professional-runtime`), the **DMA image** and its contracts
(`src/digital-marketing-agent`), **AI Runtime** (`src/ai-runtime`, verification only), specification and test roots. The shared platform stays generic
(R047): every agent-specific item is a declared data file listed in the packs (`trial-tools.v1.json`, `goal-ladder.v1.json`,
`tracks.v1.json`, `vocabulary-rules.v1.json`, `pressure-patterns.v1.json`, `domain-packs/*.v1.json`, manifest `planner`, `experience.workspace`,
`experience.outputCatalogue`, the catalogue manifest `trial` block).

## 3. Reading Order For The Platform IT Expert

1. This index, then the contract's Baseline, Journey and Canonical Requirement Index. 2. Pack 8 (the gates every other pack must pass) and pack 2
section 6.7 (the linter) for story 0B. 3. Then the pack of the story at hand, using `scripts/run_engineering_map.sh --find <term>` to locate files.
4. Each pack's "What exists today" names paths **already verified on 2026-12-17**; re-verify the sha of any file you open (the map says how).

## 4. What The Code Showed That Changes The Contract's Assumptions

Each row was found by reading the delivered code and is carried into the contract (Task 3, review table in the contract) and into the pack named.

| # | Contract assumption | What the code shows | Where handled |
|---|---|---|---|
| C1 | ADR-059 C.4 supports a trial that reads and calls a model | ADR-059 C.2, C.5 and C.6 say a Trial conversation skill declares no tool, the trial path is "deterministic with no model and no paid call", and the customer must accept every skill with a tool; `TrialDemonstrationService` refuses any capability that is `paid`. All conflict with R016 to R018 | R050 (new), request ER-1, pack 4 |
| C2 | "Trial-safe tool list and denial in the runtime: exists" | The denial exists only in the legacy `session_executor.py`; the delivered DMA path (`ToolLoopOrchestrator`) has no notion of a trial; no skill declares `trial_safe_tools` | R017 reworded, pack 4 |
| C3 | The 200-rupee cap is "enforced by the credit guard" | The credit guard is an estimate that "holds nothing"; the mechanism is a reservation against a bounded `TRIAL` grant lot | R018 reworded, pack 4 |
| C4 | A daily ceiling can reuse the acquisition caps | Their exposure window is "since the version took effect", not per day | R048 reworded, packs 1 and 4 |
| C5 | "Hire uses the existing conversion; `convert_to_paid` activates the subscription" | The route calls it without the wallet service so nothing activates; it refuses an expired trial; it stamps server time; nothing in the Business Platform calls it; `activate_subscription` needs a `FOUNDER_AUTHORIZED` billing profile (the only approval gate found) and stamps server time | R033 reworded, R051 (new), pack 6, I2 corrected |
| C6 | Carry-over of the trial picture is natural | A trial relationship cannot enter hire setup (`AcquisitionMode` must be `HIRE`); a hire is a new relationship and ledger scope is per relationship | R034 reworded, pack 6 |
| C7 | Goals are locked after payment | The delivered hire setup saves the goal `ACCEPTED` before the contract and payment | R057 (new), FR-15, request ER-5, pack 6 |
| C8 | The goal calculator is a declared tool | The tool catalogue is closed at nine by ADR-062 | R026 reworded, request ER-2, pack 5 (fallback stated) |
| C9 | The output renderer is new | A closed block system, capability negotiation and a declared-surface renderer exist; a test locks the experience block to five additive fields | R012 reworded, pack 2 (sibling schema) |
| C10 | FR-12 lists the digest-bound files | The Platform IT Expert's office card, `.githooks/pre-push` and its test are also digest-bound | FR-12 corrected, pack 8 section 9 |
| C11 | One trial per identity | Billing's identity binding defaults to `RECORD` (warn only); `ENFORCE` refuses | R009 reworded, pack 1 |
| C12 | Inputs table paths and counts | `skill_profiling.py` is under `digital_marketing/`; 41 skills (42 layer files); 13 domains plus `default`; DMA catalogue `trial.paidApiCallsAllowed` is `false` and only 3 skills are `applicableInTrial` | Inputs table corrected, pack 1 |
| C13 | "Planner" is new | `ConversationRouter` and `JourneyPlanner` exist for owner-typed turns and next steps; they do not choose DMA-started actions | pack 3 (reuse stated) |
| C14 | The Founder approval gate on trial start is unconfirmed | None exists on the trial path; the billing-profile check guards paid hire only | contract Known gaps updated, R007 |

## 5. Build Order Across Stories 0B To 6 (for the Platform IT Expert)

A story may be split but not reordered ahead of what it needs. Each step names the pack and section. Every step runs in Docker.

| Step | Story | What | Pack | Needs | Gate to leave |
|---|---|---|---|---|---|
| 0 | 0 (this) | Founder approves these specifications; the Enterprise Architect's records R001, R002, R003, R050 and requests ER-1 to ER-6 are decided | all | Founder | Approval recorded in each document |
| 1 | 0B | Data directory, fitness manifest, register seeded from code | 8 | Step 0 | T8-04, T8-05 |
| 2 | 0B | Vocabulary linter engine and rules (data) with the web catalogue scan | 2 (6.7) | Step 1 | T2-11 |
| 3 | 0B | Coverage proxy, baseline file, scorecard run | 8 (6.4) | Step 1 | T8-06, T8-08 |
| 4 | 0B | Ratchet runner and CI job | 8 (6.2) | Steps 2, 3 | T8-02 |
| 5 | 0B | **Separate process-control pull request** (Founder merges): template, validator, prepare script, instructions, new control, refresh | 8 (section 9) | Steps 1 to 4 | T8-01, T8-03, T8-07; `verify_process_control.py` |
| 6 | 1 | Flag framework, disclosure field, notice fact, return-to-card, funnel events, journey projection, `ENFORCE` setting, windowed ceiling, queue, switches | 1 | Step 4 (step 5 if accepted) | T1-01 to T1-10 |
| 7 | 2 | `operationMode` and the trial check in `ToolLoopOrchestrator`; `trial-tools.v1.json` | 4 | R050 approved | T4-01 to T4-05 |
| 8 | 2 | `experience-output.v1` schema, validator, renderer, capability token, fallback, pointing and direct moves, shell transformation, fixture-agent proof | 2 | Step 6 | T2-01 to T2-13 |
| 9 | 3 | Planner declaration, `AdmissionGate`, code scorer, turn record, replay harness | 3 | R002 and R050 approved; steps 7, 8 | T3-01 to T3-04, T3-16 |
| 10 | 3 | Notice and observation gating, hostile pages, competitors, minimisation, stop checks | 3 | Step 9 | T3-05 to T3-07, T3-14, T3-15 |
| 11 | 3 | Trial grant, reservation routing check, cap, tranches, acquisition-cost view, at-cap message | 4 | Step 9 | T4-06 to T4-11 |
| 12 | 3 | Picture by exception, ask card, first turn, chase, moments, philosophy and fit | 3 | Steps 9, 10 | T3-08 to T3-13 |
| 13 | 3 | Domain pack validator, three skeletons, pack-use rule, claims and counsel gate | 7 | Step 8 | T7-01 to T7-06 |
| 14 | 4 | Calculator (tool or operation host per ER-2), evidence classes, thin-evidence rule, over-claim gates | 5 | R003, ER-2 | T5-01 to T5-06, T5-14 |
| 15 | 4 | Meters, ladder, composer, per-package ranges, plan output, previews, improvement loop, calibration log | 5, 3 | Step 14 | T5-07 to T5-13, T3-12 |
| 16 | 5 | Payment confirmation time, expired-trial conversion, conversion wired to activation, `fromTrialId`, offer disclosure | 6 | ER-5, FR-4 | T6-04 to T6-09 |
| 17 | 5 | Expiry behaviour, story, carry-over, goal confirmation turn, retention and purge | 6 | Step 16, FR-2 | T6-01 to T6-03, T6-10 to T6-12 |
| 18 | 6 | Board and economics, golden journeys, calibration report, measured costs, synthetic customer (Docker, then Demo) | 7, 8 | Steps 6 to 17 | T7-07 to T7-09, T8-09, T8-10 |

If the Founder declines step 5, steps 1 to 4 stand as repository tests and R041, R043, R046 wait.

## 6. Conformance To The Ten Rules (design level)

Each story's pull request still shows its own AI-Native Conformance table. This matrix shows where the specifications meet each rule.

| # | Rule | Met in the specifications |
|---|---|---|
| 1 | Reuse first | Every pack's "What exists today"; the register (pack 8 6.3); reuse of the block system, `AlertPolicy` `NUDGE`, `TRIAL` grant, ledger, `FounderSwitches`, `fixture_orchard`, `PromptLayerAdminController` |
| 2 | The agent decides | Planner chooses action and capability within limits (pack 3 6.3, 6.4); composer and ladder by evidence (pack 5) |
| 3 | Observe before asking | Picture by exception and the ask card (pack 3 6.7) |
| 4 | Speak the owner's language | Vocabulary linter with owner-used-term rule, domain words, three languages (pack 2 6.7) |
| 5 | Simulate | Calculator, what-if, per-package ranges, smallest change (pack 5 6.1 to 6.5) |
| 6 | Act inside the Decision Space | No external action in trial (pack 4 6.3); confirmation turn naming the exact item (pack 2 6.6, pack 6 6.6) |
| 7 | Improve | Ledger predictions, lessons, owner edits (pack 3 6.12); calibration (pack 5 6.11) |
| 8 | Two windows, one channel | Closed catalogue, no model code, no command buttons, pointing as turns (pack 2) |
| 9 | The WAOOAW factor | Six delight kinds with evidence, one large moment a day (pack 3 6.11); show-ahead previews (pack 5 6.10); the story (pack 6 6.3) |
| 10 | The constitutional shell holds | Fitness manifest entries for step limit, declared tools, emergency stop, untrusted input, quiet hours, cap, hostile pages (pack 8 6.1) |

## 7. Requirements Coverage And Requests

### 7.1 Trace

R001 to R003, R050: Enterprise Architect (7.2). R004: this package. R005 to R009, R048, R055, R056: pack 1. R010, R012 to R014, R047: pack 2. R011, R016, R019 to R021,
R023, R025, R049, R052 to R054: pack 3. R015, R017, R018: pack 4. R024, R026 to R030: pack 5. R031 to R035, R051, R057: pack 6. R022, R036: pack 7. R037, R038 to
R046: pack 8. R039: packs 5 and 7. A mechanical check (review notes, section 8) confirms every requirement ID of the ledger appears in at least one pack or in 7.2.

### 7.2 Requests to the Enterprise Architect (no ADR is created here)

**Status (2026-12-17):** all six requests are decided. ER-1, ER-2, ER-4, ER-5 and ER-6 by `adr/ADR-072-ai-native-trial-evaluation-profile-planner-calculator-hire-order-and-budget.md` (accepted by the Founder on budget and limit, the remaining design delegated to the Enterprise Architect); ER-3 by `standards/AI-NATIVE-STANDARD.md`. The Enterprise Architect's own open items (OI-2.1, 3.1, 3.3, 4.4, 5.3, 6.2, 6.6, 8.3, 8.6) are decided in section 7 of the ADR. Enterprise Architect alignment review of these specifications (2026-12-17): all 34 example blocks parse; the 6 cited paths that do not exist yet are files the build creates; the decisions of ADR-072 are the ones the specifications recommended. The specifications stay "draft for Founder approval" (R004) until the Founder approves them.

| # | Request | Why it blocks | Recommendation |
|---|---|---|---|
| ER-1 | A decision record for the **trial evaluation profile** (R050): amend ADR-059 C.2, C.5 and C.6 and the `TrialDemonstrationService` rule so a `TRIAL_ADVISORY` relationship may run the evaluation planner with trial-safe read tools and bounded model spend, with the public-observation notice replacing per-skill acceptance for the evaluation set | Stories 2 and 3 cannot start; today's ADR forbids a tool and a paid call in trial | Approve with the safeguards in packs 3 and 4 (no external action, fail closed, bounded lot) |
| ER-2 | Amend ADR-062 (closed catalogue of nine tools) for a tenth tool `goal.calculate`, bundled with the planner record R002; or decline and use the stated operation-level fallback | Story 4 host choice | Tenth tool, generic and pure |
| ER-3 | The AI-native standard (R001): define the **six tests** (the contract names them but never defines them) and the file name; accept the proxy of pack 8 section 6.4 as measurement v1 | Story 0B scorecard and R046 | Use the table in pack 8 6.4 |
| ER-4 | Decide whether the output window extends the experience-block schema (v3) or uses a sibling schema `experience-output.v1` and the additive `outputs=` capability key | Story 2; `test_wc174_modes_and_boundaries.py` locks the experience block | Sibling schema |
| ER-5 | Hire ordering: the delivered hire setup accepts the goal before payment; D4 says after. Decide the sequence (pack 6 6.6) and whether a trial-originated hire is a new relationship linked by `fromTrialId` (as delivered) | Story 5 | Keep `PROPOSED` until the post-payment confirmation turn; keep the new-relationship model with carry-over |
| ER-6 | Wallet and billing: a platform-level windowed `TRIAL_DAILY` budget level (pack 1 6.6) and trial model spend reserved on the `TRIAL` account (pack 4 6.5); payment confirmation time as the hire start (pack 6 6.4); whether these amend ADR-066 or a wallet ADR | Stories 1, 3, 5 | One short amendment record |

### 7.3 Items for the Founder (beyond FR-1 to FR-13)

| # | Item | Recommendation |
|---|---|---|
| FR-14 | Is the rupee budget shown to the customer, or only the plain limits? | Plain limits only; the disclosure field exists for the record |
| FR-15 | Goal confirmation order at hire (the choice behind ER-5) | Confirm after payment, honouring D4 |
| (settings) | Maximum queue wait (pack 1, 72 hours recommended); first-slice and tranche shares (pack 4, after measurement); likelihood thresholds (pack 5, after pilots) | As in each pack |

## 8. Chief Solution Architect Review Notes (2026-12-17)

The full table of findings and repairs is the contract's record "Chief Solution Architect Review (2026-12-17)" in `work-contracts/WC-220-ai-native-trial.md`
(H1 to H20 on the handoff and the contract; A1 to A9 on these specifications). Summary for the reader of the package: 14 corrections to the
contract's assumptions are in section 4; 8 new requirements (R050 to R057), the reworded ones named in the contract record, and 6 requests to the Enterprise Architect are in sections 4 and 7; the
mechanical checks (story partition, dependency order, requirement tracing, JSON and YAML validity, path resolution, ledger validator) are
recorded in the contract; nothing here is approved and no PASS is claimed. Each pack ends with its own review notes.
