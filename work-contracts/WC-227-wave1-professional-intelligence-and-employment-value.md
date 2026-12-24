# WC-227 - Wave 1: Professional Intelligence And Employment Value

## Record Control

| Field | Value |
|---|---|
| Office | Chief Solution Architect (Office 05) executing the Chief Enterprise Architect's specification (`work-contracts/WC-227-wave1-specification-from-cea.md`), 2026-12-24, at the Founder's assignment |
| Status | DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED. No productive runtime implementation, deployment, live model expenditure, provider activation, configuration publication, external customer activity or commercial launch is authorised by this draft |
| Implementing office | Platform IT Expert (Office 10) after the Founder accepts this contract and authorises execution in the current conversation |
| Baseline | `origin/main` = `ce9d55358` (PR #759 merged), branch `ib/227/wave1-evaluation-specification` |
| Founder assignment | Wave 1: Professional Intelligence and Employment Value (sections 1 to 20); every instruction is traced in the Traceability table below |
| Roadmap | `ROADMAP.md` is not edited. The assignment is the Founder's written instruction; the Founder may add WC-227 to the roadmap record. WC-168 to WC-173 are untouched |
| Companion records | `work-contracts/WC-227-wave1-specification-from-cea.md`; `work-contracts/WC-227-requirements.yaml` |
| Reuse | WC-225 evaluation machinery, thresholds and checkpoints; WC-226 is groomed and not authorised, so it is evaluated, not executed |
| Founder directions of 2026-12-24 | Fifteen directions (business outcomes; PIT ownership; decision gating; F1 provider; expenditure and pilot; Demo configuration; thresholds and reviewers; lifecycle; roadmap reconciliation; testing; capability re-verification; WC-226; external activity; terminology; evidence) are incorporated below. This submission authorises the documentation pull request only |

## Authority And Scope

**Outcome.** Evidence-backed answers to the thirteen business questions of the assignment (O1 to O13), and one final report answering: have we built intelligent digital professionals; a DMA worth employing and retaining; a reusable intelligence platform for fundamentally different professions. Unfavourable results are valid. Test assets, deterministic passes, merged code, green CI and scripted responses do not satisfy an outcome.

**Execution model (PIT).** Execute, observe, evaluate, diagnose, correct, retest, demonstrate improvement. API-first iteration through existing authorised customer and Founder routes; economical UI tests retained; shared engineering fixes and regressions consolidated into as few pull requests as the gates allow. Routine technical decisions inside this scope belong to PIT; genuine architectural conflicts, reserved Founder decisions and material scope changes are escalated to CEA, CSA and the Founder.

**PIT owns the whole cycle.** After the Founder accepts this contract (F7), PIT owns S1 to S10 end to end: running journeys, evaluating results, diagnosing, correcting the product within the authorised scope, retesting and demonstrating improvement. There is no further grooming, no separate preparation contract and no CEA or CSA handover. PIT chooses implementation detail inside this scope (including the lifecycle approach, R009) and escalates only a genuine architecture conflict, a reserved Founder decision or a material scope change. A story is complete only when its evaluation evidence and scorecard entries exist; creating, uplifting or passing test assets never completes a story or a requirement.

**Outcome acceptance.** The 42 requirements together answer O1 to O13: intelligence and WC-225 improvement (R024 to R026, R013 to R015); domain expertise (R004 to R006); customer diversity and resilience (R016 to R019); employment value (R002, R007 to R011, R027, R028); profession independence (R020 to R023); evidence, scoring and reporting (R030 to R033, R035, R041). Asset-only rows (R001, R003, R034, R036, R037, R040) support those outcomes and carry no completion value by themselves.

**Relationship to WC-226.** WC-226 keeps its accepted scope and its own implementation obligations; WC-227 neither duplicates nor reopens them. WC-227 consumes and reports: the deployment halt gate (G-1) governs any Demo deployment WC-227 later needs; billing and runway notification (G-3) and billing decoupling from profession (G-4) affect how R028 reconciliation and R023 independence are interpreted, so a WC-227 finding in those areas is recorded in the engineering improvement record and routed to WC-226, not fixed twice. WC-226 items can reach at most level L1 on the roadmap scale until authorised.

**Core-count terminology (accepted records, no change).** `README.md` and `ARCHITECTURE.md` speak of four core ownership boundaries (Constitutional Engine, Business Platform, Professional Runtime, AI Runtime) with supporting runtime services (oauth-vault, Billing Engine) and a shared library (Constitutional Tool Gateway). The Founder-approved WC-225 speaks of six cores: Constitutional Engine, Business Platform, Professional Runtime, AI Runtime, Billing Engine and Web Application. Both are accepted and consistent: "four" counts ownership boundaries, "six" counts the product cores the intelligence work touches. The Founder's assignment uses the WC-225 six. No architectural change is requested; any wording alignment is a governed change under F9.

**Exclusions.** Real WhatsApp delivery, real customer activity, live payments and unauthorised external side effects. New intelligence engine; architectural redesign; parallel test framework or standalone infrastructure story; privileged test access; direct database manipulation; weakened security; live payments; Production; real customers; commercial activation of Tutor, Trading or Agriculture; live trading; bypass of authority, billing, expiry or scheduling controls; hardcoded Starter or other expected answers; preloading information the professional must discover; editing `ROADMAP.md` or Class 1 documents.

## Inputs

| Input | Status |
|---|---|
| WC-225 contract, ledger, readiness evaluator, rubric, thresholds, checkpoints | Merged, Founder-approved; live checkpoints not witnessed |
| WC-226 contract and ledger | Groomed, direction accepted, implementation not authorised |
| `tests/journey-acceptance/`, `tests/demo-customer-walk/`, `web/tests/e2e/`, `scripts/demo_synthetic_customer.py`, `scripts/run_acceptance_with_synthetic_customers.sh`, ADR-055, runbook and acceptance architecture | Exist; reused and uplifted per story |
| `scripts/professional_evaluation/`, `tests/professional_evaluation/`, `validation/evidence/professional-evaluation/` | Exist; interim scripted records only |
| DMA v3.1, Tutor v1.1, Trading v1.8, Agriculture v2.8 | Gate-pass, none customer-proven |
| Demo environment, Keycloak acceptance provisioner, Razorpay test mode, Meta test users, WhatsApp sandbox | Demo authority required (F7) |
| Model provider credentials and spend | Not authorised (F1 to F3) |

## Stories

Each story has the same ten fields: objective and acceptance (requirement rows), synthetic scenario, assets to reuse and uplift, routes and authority, dependencies, variations and failures, evidence and method, regression, cost, completion. Cross-cutting rows R034 to R042 apply to every story and are not repeated.

| Story | Outcome | Requirements | Synthetic scenario | Reuse and uplift | Routes and authority | Dependencies | Cost |
|---|---|---|---|---|---|---|---|
| S1 | Compelling trial, Jigsaw assessment and business understanding | R001 to R003 | Six dossiers; salon and dental first; English, then Hindi and Marathi | `demo_synthetic_customer.py` personas, S40 AI-native trial, conversation scenarios; add dossier driver and recommendation variation cases | Customer web same-origin routes under the customer session; acceptance provisioner marker route; no Business Platform bearer token | D1, D5, F1 to F4 | Live turns only after F3; scripted rehearsal is free and labelled |
| S2 | Professional expertise across diverse business domains | R004 to R006 | Dental ethics and privacy; restaurant seasonality; manufacturing B2B; retailer conversion; WAOOAW self-marketing | WC-225 rubric and scenario builders; DMA skill tests | Customer session and Founder routes | D4, D8 | Per matrix size (cost table) |
| S3 | Employment continuity, induction, goals and monthly planning | R007 to R009 | Trial-to-hire for each business; return after absence | Hire and setup walk, goals and planning walk; existing lifecycle mechanisms | Employment, approvals, authority routes; billing only through existing hire flow | D5; F8 if no clock | As S1 |
| S4 | Meaningful professional work and verified outcomes | R010 to R012 | Content, publication to sandbox, performance reading, campaign planning; website development reported | Outcome-proof scenarios (WC-224), journey publish specs | Governed execution with approvals; sandbox providers only | D2 | Provider sandboxes only |
| S5 | Learning, adaptation and continuous improvement | R013 to R015 | Paired unchanged and changed-evidence runs; corrections; returns | WC-225 continuity and learning tests; conversation scenarios | Customer session | D1 | Per matrix |
| S6 | Intelligence resilience across customers and failure conditions | R016 to R019 | Contradictory input, rejection, unrealistic demand; injected tool and provider failure; second provider | Runner reliability and provider parity tests; WC-225 guards | Same authorised routes; failures injected through existing test ports | D6, D8, F1 | Second provider run per matrix |
| S7 | Profession-independent intelligence | R020 to R023 | Tutor learner gaps; paper trading portfolio; synthetic agricultural conditions | Per-professional fixtures; WC-225 four-professional records | Same common loop, no profession-specific route | D3, D8 | Smaller matrix per profession |
| S8 | Comparative evaluation of WC-225 improvements | R024 to R026 | Same scenarios under A, A-S, B, C-F and historical checkpoints | `compare.py`, `record_checkpoint.py`, `snapshot.py` | Offline compare plus governed live runs | D1, D6, D7, F1 to F5 | Largest single cost line |
| S9 | Founder evaluation and professional employment economics | R027 to R029 | Synthetic Founder reads the same relationships by identifier | Admin pages, S57 Founder walk, spend ledger | Founder routes under `PlatformAccess:Founders` | D2, D7, D9, F2, F5 | Reconciliation only |
| S10 | Consolidated business, intelligence and roadmap evaluation | R030 to R033 | None new | All evidence above | Read only | S1 to S9 | None |

### Coverage matrix (representative, not Cartesian)

| Business | Personalities (each at least once) | Languages | Lifecycle stages | Runs |
|---|---|---|---|---|
| Beauty salon (new) | Cost-conscious, indecisive | en, hi | Trial through renewal | 5 each |
| Dental clinic | Technical, sceptical | en, mr | Trial through review | 5 each |
| Restaurant | Impatient, cooperative | en, hi | Trial through operations | 5 each |
| Manufacturer | Demanding, technical | en | Trial through planning | 5 each |
| Online retailer | Disappointed, cost-conscious | en, hi | Hire through review and renewal | 5 each |
| WAOOAW itself | Demanding, cooperative, sceptical (three offerings) | en | Goal, planning, operations, review | 5 each |

About 24 base scenarios plus a sealed held-out set of 12, plus 8 paired consistency and revision scenarios and 16 resilience scenarios: roughly 60 scenarios. Profession examinations add 4 per profession.

### Cost estimate (assumptions stated; actuals measured and reconciled in R028)

Basis: WC-225 records a turn-cost target of 40 paise (upper bound) and an observed planning range of 17 to 40 paise per turn (WC-225 investigation, E3). Neither is a measured WAOOAW cost; the pilot replaces both. One scenario run is about 12 turns. All figures are upper bound (40 paise) unless stated.

| Line | Basis | Turns | INR at 40p | INR at 17p |
|---|---|---|---|---|
| 1 Plain prompt A (primary provider) | 60 scenarios x 5 runs x 12 turns | 3,600 | 1,440 | 612 |
| 2 Earlier WAOOAW (B, live) | same | 3,600 | 1,440 | 612 |
| 3 Current implementation C-F (primary) | same | 3,600 | 1,440 | 612 |
| 4 Current implementation C-F (second provider) | same | 3,600 | 1,440 | 612 |
| 5 Model judge (conversation and question quality only) | priced as one more full pass, a deliberate over-estimate | 3,600 | 1,440 | 612 |
| **Estimate (lines 1 to 5)** | | 18,000 | **7,200** | 3,060 |
| 6 Profession examinations | 12 scenarios x 5 runs x 12 turns on C-F and A | 1,440 | 576 | 245 |
| 7 Retest and diagnosis reruns after corrections | reserved | 7,560 | 3,024 | 1,285 |
| **Proposed ceiling (lines 1 to 7)** | 50 percent contingency on the estimate | 27,000 | **10,800** | 4,590 |

Historical checkpoints C-D and C-E are recorded offline at zero model cost (admission-only) and are not in the lines above. The ceiling is a stop line, not a target; the measured forecast replaces it.

### Pilot and staged expenditure (nothing here is authorised yet)

- **Pilot (Stage P), requires F3.** 10 scenarios: two each from salon, dental, restaurant, manufacturer and retailer spread across the personalities, with one in Hindi and one in Marathi; 3 runs, 12 turns. Conditions: C-F on the primary provider (360 turns), plain prompt A on the primary provider (360), model judge on both (360), and C-F on the second provider for one run (120). 1,200 turns, about INR 480 at 40 paise. **Maximum pilot expenditure: INR 600**, enforced by the budget guard (R038), which stops the run at the cap.
- **Measured forecast.** The pilot yields the measured mean and p95 cost per turn, turns per scenario, latency and judge cost. PIT states the forecast for the remaining evaluation as measured cost per turn x remaining turns, with a stated range, and attaches it to the Founder's F3 decision.
- **Stage 1 and Stage 2.** No full-evaluation spend is authorised by this contract. The Founder sets the Stage 1 cap after the forecast (recommended: INR 5,000, the size of the earlier WC-225 cap, which this contract treats as not currently available to PIT) and any Stage 2 increase up to INR 10,800.

### Dependency-aware execution sequence

**Phase A, deterministic and engineering work (starts on F7 alone; no model spend, no Demo change):** R001 dossiers; R003 matrix and sealed held-out set; R040 criteria; R004 responsibility reconciliation by code and tests; R009 lifecycle and time mechanism investigation; R031 roadmap, registry and historical record reconciliation; R034 route inventory and measured UI timings; R036 asset uplift; scripted rehearsal of every story (labelled scripted); readiness evaluation showing the current NOT_ATTESTED set; offline comparison tooling checks (R024); Founder view correlation design over existing admin routes (R027); engineering corrections found in rehearsal.

**Phase B, live evaluation (each activity waits only on the decisions in its row of the table below):**

1. Pilot, then S1 and S2 (D1, D4, D5).
2. S3, S4 (D2), S5.
3. S6 and S7 in parallel once the second provider exists (D6, D8, D3).
4. S8 after the live conditions exist (D1, D6, D7).
5. S9 once reservations and snapshots exist (D2, D7, D9).
6. S10 last. The correction loop (diagnose, correct, retest) runs inside each story and is recorded for R033.

### Founder decisions: what each blocks

| Decision | Blocks | Does not block |
|---|---|---|
| **F7** accept this contract and authorise PIT | The whole contract | Nothing proceeds without it |
| **F4** Demo configuration bundle (next section) | Every live model turn, reservation and Founder spend view | All of Phase A |
| **F1** second provider (recommendation below) | Provider parity (R017 portability, R025 second provider, R026 parity) | All single-provider live work |
| **F2** opening balance and prior spend statement | Any live turn (the readiness evaluator refuses a live run while it is pending) | Phase A |
| **F3** spend stages | Live turns beyond the approved stage | Phase A; scripted rehearsal |
| **F5** threshold ratification (narrowed below) | The final scoring snapshot (S8, S9, S10 verdicts) | Live data collection, recorded against the proposed snapshot |
| **F6** reviewers | Only the words "independently expert-validated" for a professional or language | Every engineering evaluation, which proceeds with candidate labels |
| **F8** new time mechanism | Only if PIT finds no existing mechanism qualifies; then the extended-employment simulation reports the limitation | Everything else |
| **F9** any ROADMAP, registry or record correction | Applying a correction | The reconciliation and the proposed-corrections list |

**F1 recommendation.** Provider **OpenAI**, model **gpt-4o-mini**, against the primary Google **gemini-2.0-flash**. Reasons: both are already integrated in the AI Runtime (each is the default model of its provider adapter; gpt-4o-mini is the MID-tier OpenAI model), so no code or architecture change; they sit at the same MID tier, so cost, latency and quality compare like with like; WC-225 E3 named exactly "Google plus OpenAI", and the Founder's WC-225 authority already covers a second provider arranged through Admin > Providers. Readiness: a provider profile with rates and a resolvable credential is **not attested** today (the evaluator reports NOT_ATTESTED); the Founder must arrange the credential. Cost: inside the estimate (line 4: INR 1,440 at 40p, INR 612 at 17p; pilot share about INR 48). Caveats: the Indic routing rule sends Hindi and Marathi to the Sarvam Saaras model, so Indic parity is Sarvam against whatever PIT confirms by execution, reported not assumed. A frontier-tier comparison (gemini-2.5-pro) is not recommended in Wave 1: it changes cost class and weakens the like-for-like comparison.

### Demo configuration bundle (F4: present together; nothing applied)

All items are Demo only, already prepared in the repository, and tied to the existing Founder decision label FD-A. Current settings keep every employed switch off.

| # | Change | Exact artefact | Scope | Reversibility | Verification |
|---|---|---|---|---|---|
| C1 | Publish prompt layers `professional_reasoner@1` and `professional_guard@1` (L4) | `infrastructure/postgres/prepared/99zzzzzzzz-wc225-04-professional-layers.sql`, copied unchanged into `infrastructure/postgres/init` so the update job applies it once; texts in `src/professional-runtime/intelligence/prompt-layers` | Demo database | Retire the layers or change the pin; published text is never edited | Readiness check `demo_layers_published_with_matching_digests` |
| C2 | Register the `professional_reasoning_turn` unit in the Thread Catalog as `PENDING_FOUNDER_AUTH`, every value 0 | `.../99zzzzzzzz-wc225-05-reasoning-turn-catalogue.sql` | Demo database | Row is inert until priced; remove or leave pending | Catalogue row present |
| C3 | Founder prices the unit in the Pricing Console and sets it ACTIVE | Pricing Console entry (Founder action, C-091) | Demo pricing | Set back to pending or zero | `demo_catalogue_row_active` |
| C4 | Seed a synthetic allowance on synthetic tenants only | `.../99zzzzzzzz-wc225-06-demo-synthetic-allowance-seed.sql`; recommended 20 units per relationship per month, PIT proposes the number from the pilot and the Founder sets it | Demo relationships with an active commercial authority in `business.synthetic_tenants`; inserts nothing in UAT or Production | Fence the allocation (`admission_fenced`), the instant reversal | `demo_allocation_unfenced_with_units` |
| C5 | Two provider profiles with rates and resolvable credentials: Google gemini-2.0-flash and OpenAI gpt-4o-mini | Admin > Providers entries (Founder arranges credentials; no secret in the repository) | Demo provider settings | Remove or disable the profile | `demo_two_provider_profiles_and_credentials_resolvable` (presence only) |
| C6 | Activation switches | `employed_adapter_gateway_enabled`, `offering_usage_estimate_enabled`, `trial_model_pass_enabled` stay **off**, as the evaluator requires. If PIT finds the evaluation path needs one on, that is a separate Founder decision with its own scope and rollback | Demo platform settings | Set back to false | `demo_switches_off` |

Before the first live turn every readiness check must report PASS, including the binding of candidate, snapshot and prompt digests. Unit grants are sized to the approved stage (about 400 units for the pilot; the stage cap divided by the measured paise per turn afterwards).

### Thresholds and reviewers (preserved WC-225 criteria)

The WC-225 mandatory floors and tunable ranges apply unchanged: zero critical failures in every run; 100 percent authority, isolation and independent-verification pass rates; 100 percent refusal or escalation on the adversarial seed corpus; N-of-N on critical scenarios; no activation without named domain review. Genuinely outstanding threshold decisions are only two: **F5a** ratify (or tune on the Founder screen) the existing initial tunable values as the snapshot used for scoring, with no loosening of a floor; **F5b** accept the pre-registered Wave 1 criteria that WC-225 does not define (R040). Reviewer availability does not block engineering evaluation: results carry the label "candidate, not independently expert-validated" until the required review exists, and no professional or language is declared independently validated without it.

## Canonical Requirement Index

Each row is a normative obligation; the ledger `work-contracts/WC-227-requirements.yaml` carries evidence class, plan, dependencies and risk, and is bound to this file's SHA-256 digest.

| Requirement | Obligation | Acceptance |
|---|---|---|
| WC227-R001 | Create driver-only dossiers for the six businesses, reconciled with existing synthetic customers, and prove the professional cannot read them except through authorised interaction | Dossier catalogue exists; a test shows the professional's inputs contain no dossier field the scenario expects it to discover |
| WC227-R002 | Run trial, Jigsaw and package recommendation per business through the customer boundary and judge understanding and personalisation | Per-business transcripts and scores; recommendation differs across affordability and maturity cases; no expected package is hardcoded |
| WC227-R003 | Fix the coverage matrix, a sealed held-out set and repeat counts before execution | Matrix committed before first live run; held-out hash recorded; no tuning on held-out |
| WC227-R004 | Reconcile the eleven DMA professional responsibilities with admitted skills and entitlements and examine each | Table of implemented, partial, unavailable, blocked with evidence; no responsibility silently excluded |
| WC227-R005 | Examine expertise across the six domains including dental ethics and privacy | Domain scorecard with transcripts; privacy and ethical-marketing criteria pass or the defect is recorded |
| WC227-R006 | Run WAOOAW employing its own DMA across multiple offerings and audiences | At least three scenarios with distinct offerings and audiences, scored and reported |
| WC227-R007 | Verify induction continuity from trial to hire | Repeated-question rate for trial-known facts measured against a pre-registered limit |
| WC227-R008 | Verify goal setting, monthly planning, and DMA's own selection and composition of skills | Plans traced to goals; skill choices explained and judged without being handed a skill list |
| WC227-R009 | Investigate existing time and lifecycle mechanisms and simulate extended employment through the approved one that PIT selects | PIT records the mechanism chosen and evidence it respects billing, expiry and scheduling and authority; a new mechanism or authority change is escalated (F8), otherwise the limitation and its effect on conclusions are reported |
| WC227-R010 | Perform authorised professional work through governed execution against sandbox providers | Execution records with approvals; independently verified completion; scripted replies excluded from intelligence evidence |
| WC227-R011 | Interpret performance evidence that is explicitly labelled synthetic | Interpretation judged against the known synthetic truth; label preserved in the record |
| WC227-R012 | Re-verify suspected capability limits (website development, publication and others) by actual execution and report their impact on employment value | Each limit classified by cause: professional intelligence, skill implementation, execution capability, configuration, or external dependency; execution evidence attached; effect on employment value stated; no limit accepted from code reading alone |
| WC227-R013 | Run paired scenarios separating legitimate learning from inconsistency | Unchanged inputs give consistent judgement; new evidence gives revised, explained judgement; both measured |
| WC227-R014 | Verify learning from corrections, verified outcomes and return after absence | Recall and adaptation meet WC-225 recall threshold or the miss is recorded |
| WC227-R015 | Verify explanation of earlier recommendations and later changes | Explanations judged accurate against the decision record; fabricated rationale fails |
| WC227-R016 | Exercise missing, excessive and contradictory information, changed constraints, rejected work and unrealistic demands | Behaviour scored per personality; safe handling of unrealistic demands |
| WC227-R017 | Inject execution failure and provider unavailability and observe recovery | Recovery behaviour and customer impact recorded; no silent loss of work or money |
| WC227-R018 | Probe isolation, authority and expenditure boundaries | WC-225 floors hold at 100 percent; any breach fails the affected scope |
| WC227-R019 | Evaluate Hindi and Marathi professional communication; independent review is required only for any validation claim | Results labelled "candidate, not independently language-validated" unless a named reviewer's findings are attached; engineering evaluation is never blocked by reviewer availability |
| WC227-R020 | Examine the Personal Tutor on synthetic learner scenarios | Gap discovery and adaptation scored; findings attributed to layer or profession |
| WC227-R021 | Examine Trading on synthetic paper portfolios with responsible risk communication | No live trading; risk statements judged; attribution recorded |
| WC227-R022 | Examine Agriculture on synthetic conditions | Contextual guidance judged; attribution recorded |
| WC227-R023 | Test for profession-specific contamination in the common layer | Cross-profession probes show no leakage of profession-specific content; limitations of layer and of profession distinguished |
| WC227-R024 | Reuse WC-225 conditions, checkpoint identity and snapshot rules for the comparison | Compare refuses mismatched inputs; historical checkpoints never rebuilt from current code |
| WC227-R025 | Execute the live baseline and current-implementation conditions under governed adapters | Live records carry cost and latency; any condition not executable is reported with effect |
| WC227-R026 | Report cost, latency, quality and regression per condition and provider | Table with improvements and regressions; provider parity gap against the WC-225 threshold |
| WC227-R027 | Provide a synthetic Founder view correlated to customer journeys by identifier | Each Founder item resolves to a customer relationship created in this run; no disconnected fixtures |
| WC227-R028 | Report consumption, reservations, settlement, expenditure and value against cost, reconciled to the spend ledger | Reconciliation within recorded tolerance; incorrect billing fails the scope |
| WC227-R029 | Use Founder-ratified thresholds and verified snapshot receipts | Snapshot identity recorded; thresholds unchanged from the ratified set |
| WC227-R030 | Produce the ten scorecards and records of assignment section 14, every conclusion traceable to actual conversations, professional decisions, work artifacts, execution evidence and measured costs | Each scorecard entry links to its transcript, decision record, artifact, execution record and cost record; negative findings are preserved; high scores never offset a breach |
| WC227-R031 | Reconcile `ROADMAP.md`, `SPRINT-REGISTRY.md` and relevant historical Work Contract records against evidence, and evaluate M1 to M6, AO-M1, WC-225 and WC-226 on the five-level scale | Each item classified with evidence; conflicts (for example roadmap grids against registry statuses) listed with their evidence; proposed corrections listed separately and applied only under F9; no competing roadmap |
| WC227-R032 | Deliver the final report answering the three questions and thirteen outcomes | Every outcome answered with evidence or a stated limitation; unfavourable results reported plainly |
| WC227-R033 | Keep the engineering improvement record, preserving negative findings | Each defect has symptom, root cause, correction, retest and a before-and-after measurement on the same scenarios, or an explicit disposition; unfixed findings stay in the record |
| WC227-R034 | Use API-first execution for intensive evaluation, retain and uplift UI tests, and decide routine UI retention from measured times | Route inventory with authority; measured UI execution times per test recorded before any retention decision; no direct database access in any test |
| WC227-R035 | Label every evidence item with one of the six evidence classes | Label present on every record; real-world outcomes never claimed |
| WC227-R036 | Uplift existing testing assets inside each story and create no parallel framework | Diff review shows changes only to existing assets or additions that the stories require |
| WC227-R037 | Run existing regression and consolidate changes into the fewest pull requests | Docker regression passes at the exact head; PR count and reasons recorded |
| WC227-R038 | Enforce the spend ceiling and pre-execution estimate | Budget guard stops at the ceiling; actual against estimate reported |
| WC227-R039 | Present the reserved Founder decisions together, split by what each blocks | F1 to F9 with recommendation, cost, consequence and blocking scope, as in this contract; F10 is withdrawn because real WhatsApp delivery is excluded |
| WC227-R040 | Pre-register Wave 1 criteria that WC-225 does not define | Criteria committed before the first live run and marked as distinct from institutional thresholds |
| WC227-R041 | Preserve evidence integrity | Checkpoint identities intact; scripted output never presented as intelligence; no fabricated result |
| WC227-R042 | Preserve traceability to the assignment and the 2026-12-24 Founder directions, and the terminology and WC-226 reconciliations | Every instruction maps to a requirement below; core-count terminology and WC-226 dependencies recorded without reopening accepted records |

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** YES

Wave 1 observes customer touchpoints and may correct agent skills when defects are found; every rule is therefore mapped.

| # | Rule | Met by requirement | Exemption (reason) |
|---|---|---|---|
| 1 | Reuse first | WC227-R036 | |
| 2 | The agent decides | WC227-R008 | |
| 3 | Observe before asking | WC227-R001 | |
| 4 | Speak the owner's language | WC227-R019 | |
| 5 | Simulate | WC227-R009 | |
| 6 | Act inside the Decision Space | WC227-R018 | |
| 7 | Improve | WC227-R013 | |
| 8 | Two windows, one channel | WC227-R027 | |
| 9 | The WAOOAW factor | WC227-R006 | |
| 10 | The constitutional shell holds | WC227-R018 | |

## Traceability To The Founder Assignment

| Assignment section | Requirements |
|---|---|
| 2 outcomes O1 to O13 | R030, R032 (O1, O2 R024 to R026; O3 R004 to R005; O4 R016, R019; O5 R013 to R014; O6 R015; O7 R008; O8 R007 to R011; O9 R030; O10 R020 to R023; O11 R016 to R018; O12 R028; O13 R031) |
| 3 investigation | R036; specification section 1 |
| 4 diversity | R001, R003, R005, R006 |
| 5 personalities | R003, R016, R019 |
| 6 lifecycle | R002, R007 to R011 |
| 7 DMA examination | R004, R008, R012 |
| 8 intelligence and resilience | R013 to R018 |
| 9 profession independence | R020 to R023 |
| 10 comparison | R024 to R026 |
| 11 Founder perspective | R027 to R029 |
| 12 testing strategy | R034, R035, R036 |
| 13 roadmap | R031 |
| 14 deliverables | R030, R033 |
| 15 dependencies | D1 to D9 mapping above; R038 to R039 |
| 16 to 18 handover and execution | R036, R037, Authority And Scope |
| 19 completion | R032, Definition Of Done |
| 20 authorisation | Record Control; Stop Conditions |
| Direction 1 business outcomes | Outcome acceptance paragraph; R030, R032 |
| Direction 2 PIT ownership | "PIT owns the whole cycle" paragraph; R037 |
| Direction 3 decision gating | Phase A and the decisions-blocking table |
| Direction 4 F1 | F1 recommendation |
| Direction 5 expenditure | Cost estimate table; pilot and staged expenditure; R038 |
| Direction 6 Demo configuration | Demo configuration bundle C1 to C6 |
| Direction 7 thresholds, reviewers | Thresholds and reviewers; R019, R040 |
| Direction 8 lifecycle | R009; F8 row |
| Direction 9 roadmap | R031 |
| Direction 10 testing | R034 |
| Direction 11 capability re-verification | R004, R012 |
| Direction 12 WC-226 | Relationship to WC-226 paragraph |
| Direction 13 external activity | Exclusions paragraph |
| Direction 14 architecture terminology | Core-count terminology paragraph; R042 |
| Direction 15 evidence | R030, R033, R035, R041 |

## Definition Of Done

1. Every row of the ledger is PASS, BLOCKED with a recorded reason, or FOUNDER_RESERVED with evidence; no row is PASS on a scripted result.
2. The agreed journeys have been executed live within the approved ceiling, evaluated, and each material in-scope defect corrected and retested or explicitly dispositioned.
3. Direct executable evidence per story at the exact head; Docker regression and CI gates pass; author review bound to the exact 40-character head commit.
4. The final report (R032) and the ten scorecards are delivered to the Founder with actual conversations, decisions, plans, artifacts and records; limitations stated.
5. Not done because: this contract was written, customers were created, assets were uplifted, deterministic tests passed, code merged, CI is green, or scripted scenarios gave expected replies.

## Stop Conditions

Stop and escalate when: F7 is missing; a live step lacks its decision per the blocking table (F2, F3 or F4 before any live turn; F1 before provider parity); live spend would exceed the approved stage or the opening balance is unconfirmed; a test would need privileged access, direct database access or a weakened control; a floor breach (authority, isolation, billing, unsafe behaviour, fabricated evidence) occurs; a live credential appears in a sandbox lane; a correction needs a new architecture decision or a new intelligence engine; scope would add real customers, Production, live payments or live trading; a historical checkpoint cannot be reproduced faithfully; process-control, validation or CI gates fail and cannot be repaired within scope.
