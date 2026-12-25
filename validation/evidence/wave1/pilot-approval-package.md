# WC-227 Increment 1: consolidated Founder approval package for the single-provider live pilot

**From:** PIT (Office 10). **Status:** a request for decisions; nothing here is applied, spent or deployed. **Baseline:** WC-227 accepted (PR #760); PIT work on `ib/227/phase-a-evaluation-execution`.
**Read this first:** the pilot cannot start until decisions 1 to 4 are made. Everything else in Wave 1 that does not spend or publish continues meanwhile (scripted rehearsal, fixtures, results register, engineering corrections, time-mechanism and reconciliation work).

## Revision 3 (2026-12-24 evening): Demo deployment scope, configuration checklist, pilot sequence and revised forecast

**State after today.** C1, C2 and C7 are applied to Demo (job `job-demo-wc124-database-update-feo2d01`, status passed, restore marker recorded). C4 is not applied (see
the checklist). D-003 is corrected in the Business Platform (pinned L3 composed before L4 in the employed pass, 40 C# tests) but is **not deployed**. The R01 route is built and
tested; its read grant is prepared and not applied. The local governed chain cannot run (D-005, kept separate); the prompt-level experiment spent INR 94.94 of the INR 600 cap.

### A. Deployment scope (existing Environment Deployment workflow, Demo, after PR-2 merges)

| Item | Changes | Why it is in scope |
|---|---|---|
| Business Platform image | yes: `TrialModelPassService` and `TrialPassInferenceOwner` (L3 composition), `ReservationLifecycle*` route | D-003 correction and R01 |
| Billing Engine, Professional Runtime, AI Runtime, Constitutional Engine, Web | no source change; the workflow still releases them at the merge SHA | one release, no partial deploy |
| Database | C1, C2, C7 already applied; C4 and C8 (below) pending | pilot allowance and lifecycle evidence |
| Terraform, secrets, identities | none | none needed |

Rules: merge nothing to `main` while the deployment runs (its apply step fails silently if `main` moves); Demo apps are Stopped by default and a stopped app starts only
through the ARM `start` action (`ca-demo-pgbouncer` is running now, started for the database update); UAT and Production are not touched.

### B. Configuration checklist (owner, scope, reversibility, verification)

| # | Item | Owner | Reversible by | Verified by | State |
|---|---|---|---|---|---|
| C1, C2, C7 | layers and catalogue row | PIT | retire layers; leave the row inert | job log `status: passed`; readiness layer checks PASS | **done** |
| C3 | price `professional_reasoning_turn` ACTIVE in the Pricing Console | **Founder** | set back to pending | `demo_catalogue_row_active` | open |
| C5 | provider profile `google` with model `gemini-3.6-flash` and a credential resolvable in Admin > Providers (the Demo vault is private-link only; the key cannot be read from outside Azure) | **Founder** | disable the profile | `demo_provider_profile_and_credential_resolvable` | open |
| C6 | switches `trial_planner_enabled`, `trial_model_pass_enabled`, `employed_adapter_gateway_enabled`, `offering_usage_estimate_enabled` and `ProfessionalLoop:DIGITAL_MARKETING_LOCAL_SERVICE:Enabled`: **approved ON for Demo only, individually, where the governed evaluation needs it** (the readiness check refuses an ON switch with no recorded necessity) | **Founder, approved** | set back to false | attested Demo status lists each ON switch with its necessity | open |
| C4 | 30-unit allowance (revised from 50) for each synthetic relationship: 13 (ten pilot and three pinned without L3) = 390 of the approved 500 units; each needs 25 (three runs of eight turns and one smoke turn) | PIT, after all 13 customers exist (the seed is applied once and skips a relationship that already has an allocation) | fence the allocation | allocation rows unfenced with 30 granted | after customers |
| C8 | read-only projection `business.reservation_lifecycle_evidence` and `SELECT` to `business_app` (no write authority): **approved**, applied through the update job with a restore marker | **Founder, approved**; PIT applies | `DROP VIEW` | `FounderLifecycleReader` returns RESERVE then SETTLE for a pilot turn | at deployment |
| Synthetic customers | 10 through the acceptance harness | PIT | `delete --run-id` | the allowance seed finds 10 relationships | after deployment |

### C. Execution sequence (about half a day once C3, C5 and C6 are in place)

1. You merge PR-2 after independent review; the Environment Deployment workflow for Demo runs from the merge SHA (you run it, or I do on your word); I verify the health of every affected service.
2. You set C3 and C5; I turn on only the C6 switches the governed path demonstrably needs (recording each necessity), apply C8 and verify each item read-only, then produce the attested Demo status.
3. I create the 13 synthetic customers (ten pilot, three pinned without L3), apply C4 (30 units each), then run `readiness --scope single` (it must be all PASS).
4. One governed smoke turn (about INR 1): the model request must carry L3 then L4 (the request digest equals the composed text).
5. L3 before/after on Demo: the with-L3 arm is the pilot runs of B01, B05 and B09 themselves (L3 pinned); the without-L3 arm is three further relationships pinned without L3, three runs of the same three scenarios (72 governed turns). No arm is run twice. L3 version 2 is compared only after separate confirmation to publish it (three more relationships, 30 units each, fit inside the 500).
6. Full pilot on the corrected implementation: 10 scenarios, 3 runs, 8 turns, governed C-F and plain A with the judge; then the cumulative matrices and the D-009 observation metrics.

### D. Revised expenditure forecast (from measured cost, not the 40 paise target)

| Measured on 2026-12-24, `gemini-3.6-flash` | INR per turn |
|---|---|
| Plain prompt A | 0.165 |
| L4 reasoning pass | 0.246 |
| L3+L4 reasoning pass | 0.350 |

| Forecast item | Turns | INR (range) |
|---|---|---|
| Spent so far (prompt-level, in the ledger) | about 390 model calls | 94.94 |
| Smoke turn and the without-L3 arm on Demo (governed: reasoner plus guard, about twice the model-only cost; the with-L3 arm is inside the pilot) | 73 | 45 (30 to 60) |
| Full pilot, governed C-F | 240 | 170 (120 to 240) |
| Full pilot, plain A | 240 | 40 |
| Judge on both | 480 | 60 (40 to 90) |
| **Pilot total including spent** | | **about 410 (325 to 525)** against the **INR 600 cap** |

Risks: the guard classifier and repairs may add calls per turn; a governed turn also consumes customer-chargeable units (separate from INR). **From 1 January 2027 the provider's
price for this model doubles (USD 1.50 input and 7.50 output per million tokens), so any full evaluation run after that date costs about twice the measured figures.** The earlier
INR 5,760 estimate for the full evaluation was built on 40 paise a turn; it must be re-forecast from the Demo pilot before you are asked to approve it.

### E. Decisions: all answered; what is still open

Answered by the Founder on 2026-12-24: **C6** approved ON for Demo only, individually, where necessity is recorded; **C8** approved (restricted read-only projection, no write authority);
**D-009** L3 version 2 candidate authored (version 1 preserved); **publishing** version 2 needs separate confirmation. Open and the Founder's own: **C3** (price the unit) and **C5**
(provider profile and credential), both for tomorrow; merge of PR-2 after independent review; authorisation of the consolidated Demo deployment.

### F. Ledger, readiness and allowance reconciliation (2026-12-24)

| Item | Figure | Where it is enforced |
|---|---|---|
| F2 opening balance | INR 5,000 available; prior provider spend of INR 50,000 treated as historical, outside this ledger (it exceeds the guard) | dated first ledger entry; readiness `spend_ledger_opening_balance_confirmed` PASS |
| Recorded spend | INR 94.94, equal to the sum of its entries (prompt-level: 161 + 109 + 116 model calls in the three attempts and 3 + 3 in the two probes) | readiness `spend_ledger_reconciled_with_pilot_headroom` PASS: it fails if the recorded total differs from its entries |
| Pilot scope | INR 94.94 of INR 600 used; **INR 505.06 left**; overall guard INR 4,905.06 left | the pilot scope cap halts before the call that would pass it |
| Forecast against the remaining pilot cap | about INR 315 still to spend (range 230 to 430) | section D |
| Customer allowance | 13 relationships x 30 units = 390 of the approved 500; each needs 25; room for three version-two relationships (480) | `test_the_cumulative_synthetic_allowance_covers_the_planned_runs...` |
| Switches | ON only with a recorded necessity | readiness `demo_switches_off` (fails an unjustified ON switch) |

The INR 94.94 is model spend on the prompt-level experiment; it is not customer allowance. The two controls stay separate.

## Revision 2 (2026-12-24): after the Founder's decisions and the independent review of #761

**Founder decisions received:** C1 to C7 approved for Demo only, with the exact operation to be presented (below); Stage P approved at a hard INR 600, single provider, ten scenarios, 500 allowance units, INR 5,000 guard retained; the reservation lifecycle read route approved (spec and implementation); existing acceptance and Founder identities approved through secure credential mechanisms, no new privileges; OpenAI deferred. **Still open:** the opening balance and prior provider spend in decision 1 arrived as the placeholders "INR [amount]", so no figure is recorded and the readiness check `spend_ledger_opening_balance_confirmed` still FAILs. A live call stays refused until you give the two figures.

**Independent review findings (PR-2, committed on branch `ib/227/pilot-corrections`):**

| Finding | State | Evidence |
|---|---|---|
| R01 reservation lifecycle evidence | Spec written; consumer `FounderLifecycleReader` built and tested (proof PROVEN when wired, UNPROVEN when absent). **Updated (Revision 3): the route is implemented and tested on a read-only projection; its grant is approved and is applied at deployment (C8).** Earlier text: | `architecture/reference/components/wc227-reservation-lifecycle-evidence-route.md` |
| R02 question-responsive customers from driver-held dossiers | Done: facts revealed only when asked, in en, hi, mr; per-run fresh customer; deterministic and free. Limit: matches topics by keywords, not meaning | 19 tests, `r02-responsive-customer.log` |
| R03 exact reply-to-execution correlation | Done: the execution bound to the message must equal the submission's, failed or cancelled executions have no reply, two candidate replies are refused, the trace `turnRef` must match | 5 correlation tests, `r03-reply-correlation.log` |
| R04 INR 600 cap and timeout reconciliation | Done: scope cap halts before the call that could pass it and records spend before halting; a timeout after an accepted message records the ceiling against that execution; reconciliation reports without editing the ledger; INR 5,000 guard intact | 10 tests, `r04-pilot-cap-and-timeouts.log` |
| R05 L3 runtime resolution and consumption | **Updated (Revision 3): corrected in the Business Platform (D-003 retest passed), not yet deployed.** Earlier finding: resolution verified, consumption NOT established. The layer is declared and pinned at hire, but the employed reasoning call mints a pass for the reasoner layer only; no employed call carries the L3 text. See E-2 below | `d003-attempt1-l3-not-consumed.log` (strict expected failure) |
| R06 register digests and identity | Done: SHA-256 mandatory on every non-planned line; scenario, condition, provider, model and repetition identify a unit; living documents are referenced by immutable snapshots | 18 tests, `r06-register-identity-and-digests.log` |

**New decision E-2: how the DMA expertise layer reaches the model (D-003).** Today the pinned L3 layer gives a complete binding (audit) but does not shape any reasoning call. Recommendation: let the Business Platform compose the relationship's pinned L3 layer with the reasoner layer when it mints the employed pass, using the composer it already has for the conversation route, so the provider sees one prompt artifact with one digest. That changes the governed model-call path (pass service, provider prompt digest, runtime request), so it needs your decision and the Chief Enterprise Architect, and its own tests. **Cost:** engineering only. **Consequence of waiting:** the live pilot can still run, as a measurement of the WC-225 engine without the DMA expertise layer; after E-2 the same ten scenarios are rerun with the layer, which gives a clean before-and-after of what the expertise layer adds. **Blocks:** only the claim that C-F includes the L3 layer.

**Pilot turn basis revised.** Each conversation is eight turns (scripted opening, then answers to the professional's questions, then "what do you suggest" if nothing was asked). Ten scenarios x 3 runs x 8 turns = 240 turns per condition; plain prompt A 240, governed C-F 240, judge 240: 720 turns, about INR 288 at 40 paise, still under the INR 600 hard cap. A relationship runs at most 3 x 8 = 24 chargeable turns, within the 50-unit allowance. The responsive customer is free, so it adds no spend.

**Exact Demo operation for C1, C2, C4 (pilot variant) and C7, (approved; executed for C1, C2 and C7 on 2026-12-24; C4 deferred until the customers exist and now 30 units, see Revision 3):** the Environment Deployment path would also publish to UAT and Production later, so I recommend the existing one-off Demo database update job instead, which is restricted to Demo and UAT by code and run against Demo only.

1. Read-only: record the Demo restore marker (`az postgres flexible-server show psql-waooaw-demo-state`, earliest restore date) and capture the current Demo layer, catalogue and allocation state.
2. Build the payload in this order, unchanged except where stated: `99zzzzzzzz-wc225-04-professional-layers.sql` (C1), `99zzzzzzzz-wc225-05-reasoning-turn-catalogue.sql` (C2), `99zzzzzzzz-wc227-02-demo-pilot-allowance-seed.sql` (C4, 50 units, replaces the 20-unit WC-225 file), `99zzzzzzzz-wc227-01-dma-l3-layer.sql` (C7). Record each file's SHA-256 in a manifest.
3. Start the job: `python scripts/wc177_database_update_job.py` builds the typed start template for `job-demo-wc124-database-update` (Demo only; the script refuses any other environment), then `az containerapp job start` runs it in the azure-cli container with the payload mounted. Each file runs in its own transaction with its ledger row; idempotent, so a rerun changes nothing.
4. Read the job log and execution state to Succeeded; then you price the unit in the Pricing Console (C3) and arrange the Google provider profile and credential in Admin > Providers (C5). Switches (C6): ON for Demo only, individually, where the necessity is recorded (Revision 3). Allowance is seeded only for relationships that already exist, so the ten synthetic customers are created first through the existing acceptance harness (acceptance-provisioner identity, no new privilege).
5. Verify read-only: produce the attested Demo status (layers PUBLISHED with digests equal to the files, catalogue ACTIVE, allocations unfenced with granted units, provider profile and credential resolvable by presence, switches off, no secret values), then `readiness --scope single --status ... --candidate <sha>` must report every check PASS before the first live call.
6. Rollback: retire the layers (the registry allows PUBLISHED to RETIRED; pinned engagements keep being served), fence the allocation, leave the catalogue row inert.

**Superseded (answered 2026-12-24):** (1) the opening balance and prior provider spend as figures; (2) go for the Demo operation above; (3) your decision on E-2 (compose L3 into the employed pass: yes, no, or later). Nothing else blocks the pilot except those and the Demo steps you run or authorise.

## What the pilot is

Ten synthetic customer scenarios (two each for salon, dental clinic, restaurant, manufacturer, online retailer; Hindi, Marathi and English; the `pilotSubset` of the sealed coverage matrix), run on the primary provider (Google gemini-3.6-flash (gemini-2.0-flash is no longer offered to new keys)) as: plain prompt A, WAOOAW governed professional C-F (with the new DMA L3 layer), and a model judge. Three runs of about twelve turns each. It answers one narrow question with real model reasoning: **does the governed professional behave better than a plain model on these ten businesses, and at what cost and latency?** It is not a verdict on DMA; it is the first honest data point, and it finds the first real defects.

| Part | Turns | Kind | INR at 40 paise per turn |
|---|---|---|---|
| C-F on primary (customer-chargeable: passes the product's reservation and metering path) | 360 | chargeable units | 144 |
| Plain prompt A (evaluation-only harness calls) | 360 | evaluation-only | 144 |
| Judge on both (priced as one pass) | 360 | evaluation-only | 144 |
| **P1 total, single provider** | **1,080** | | **432** (superseded by the measured forecast in Revision 3, section D) |
| P2, C-F second provider, one run (only after F1; does not block P1) | 120 | chargeable units | 48 |

**Hard cap for the pilot: INR 600**, enforced by the existing budget guard (stops before the call that would pass it), inside the INR 5,000 guard that stays unchanged. The 40 paise figure is a WC-225 target, not a measured cost; the pilot measures the real one and I give you a forecast for the rest.

**What you get back:** the cumulative results (`testing-results.md`) with these ten scenarios executed, every transcript and decision preserved, measured cost, latency and reservation per turn, the defects found with root cause class, the corrections I make, a comparable retest on the same scenarios (never the sealed held-out set), and the forecast for the remaining evaluation.

**Controls:** no real customer, payment or provider action; synthetic tenants only; the customer allowance (units) and the evaluation spend (INR) are separate controls; scripted results never count as intelligence; reservation proof will read UNPROVEN until decision 4, so pilot results are labelled interim, not final.

## Decisions requested together

| # | Decision | Exact ask | My recommendation | Cost and consequence | Blocks | Does not block |
|---|---|---|---|---|---|---|
| 1 | **F2 (closed 2026-12-24: INR 5,000 available, INR 94.94 spent, ledger reconciled)** Opening spend balance | Write the opening balance and prior evaluation spend (provider-console figures are outside the repository). I add the dated first ledger entry `OPENING_BALANCE` / "opening balance confirmed" and set `openingBalance` in `scripts/professional_evaluation/spend_ledger.v1.json`; until then the readiness check `spend_ledger_opening_balance_confirmed` FAILs and a live run is refused. | Give the figures now (even "INR 0 prior spend" if true). | No spend. Without it nothing live can run. | every live turn | all non-live work |
| 2 | **F4** Demo configuration bundle C1 to C7 | Approve publication of the items below on Demo only. The Demo database update job applies the prepared SQL by the documented process; prices and providers are Founder entries. | Approve C1 to C7 as listed. C7 is the new DMA L3 expertise layer, candidate and not expert validated. | No model cost. Each item is reversible as listed. | every live turn on Demo | all non-live work |
| 3 | **F3** Pilot expenditure | Approve Stage P: INR 600 cap, single provider, the ten pilot scenarios, units grant 500 (50 per relationship for 10 synthetic relationships, fixed by design before the pilot, not derived from its results). | Approve. | up to INR 600; the unit grant is not money | the live pilot | everything else |
| 4 | **E-1** Authoritative reservation lifecycle evidence | Authorise PIT to write and submit for approval a short specification for one additive read-only Founder route that returns the authoritative RESERVE, SETTLE and RELEASE events of a reservation from the billing authority, then implement it (Business Platform proxy over the existing billing reservation events; no new write path, no WC-226 overlap). Today no authorised read route exists, so the live chain cannot prove a reservation lifecycle and every live result stays INTERIM. | Authorise now so it is ready before the full evaluation; the pilot does not wait for it. | engineering only; declining leaves all live results INTERIM (cost still measured from the traced settlement, but not authoritatively) and the full evaluation cannot reach FINAL | FINAL labels, not the pilot | pilot P1 |
| 5 | Execution access on Demo | Confirm PIT may use the existing acceptance harness identity (acceptance-provisioner role for synthetic customers) and a Founder-role token for the trace route, supplied through the existing secret path and never printed or committed. No new authority is requested. | Confirm, or tell me how you want the sessions supplied. | none | the live pilot | everything else |
| 6 | **F1** Second provider (reminder, not needed for P1) | Arrange an OpenAI credential and gpt-4o-mini profile in Admin > Providers when convenient. | Later, before the parity part. | line 3 of the estimate (INR 1,440 at 40p, pilot share INR 48) | parity only | all single-provider work |

## The Demo bundle (decision 2), all Demo only

| # | Change | Artefact | Reversal | Verification |
|---|---|---|---|---|
| C1 | Publish `professional_reasoner@1` and `professional_guard@1` (L4) | `infrastructure/postgres/prepared/99zzzzzzzz-wc225-04-professional-layers.sql`, copied unchanged into the init chain | retire the layers or change the pin | readiness `demo_layers_published_with_matching_digests` |
| C2 | Register `professional_reasoning_turn` as `PENDING_FOUNDER_AUTH`, all values 0 | `.../99zzzzzzzz-wc225-05-reasoning-turn-catalogue.sql` | row stays inert; remove | catalogue row present |
| C3 | You price the unit in the Pricing Console and set it ACTIVE | Pricing Console (C-091) | set back to pending or zero | `demo_catalogue_row_active` |
| C4 | Synthetic customer allowance: 30 units per synthetic relationship, 13 relationships (390 units; supersedes the earlier 50 units, see Revision 3), synthetic tenants only | `.../99zzzzzzzz-wc225-06-demo-synthetic-allowance-seed.sql` with the 20-unit default replaced by 50 before application | fence the allocation | `demo_allocation_unfenced_with_units` |
| C5 | Primary provider profile (Google gemini-3.6-flash (gemini-2.0-flash is no longer offered to new keys)) with rates and a resolvable credential; second profile later (F1) | Admin > Providers (you arrange credentials; none in the repository) | disable the profile | `demo_provider_profile_and_credential_resolvable` (single scope) |
| C6 | Switches `employed_adapter_gateway_enabled`, `offering_usage_estimate_enabled`, `trial_model_pass_enabled` are approved ON for Demo only, individually, where the necessity for the governed evaluation is recorded (Revision 3); each has its own rollback | Demo platform settings | set back to false | `demo_switches_off` |
| C7 | Publish `digital_marketing_expertise@1` (L3), declared on the three admitted DMA skills | `infrastructure/postgres/prepared/99zzzzzzzz-wc227-01-dma-l3-layer.sql`; text in `src/digital-marketing-agent/contracts/prompt-layers/digital_marketing_expertise.l3.md` | retire the layer (engagements already pinned keep it) | readiness `skill_manifest_declares_l3_layer` (already PASS in the repository) and the layer digest in the attested status |

Applying C1, C2, C4 and C7 is a Demo deployment of the prepared SQL; I will propose the exact job run and verification as the next step after your approval, and attest the resulting Demo status so the readiness evaluator can pass.

## What is ready now (evidence)

| Ready | Evidence |
|---|---|
| Single-provider readiness (no second provider needed) | defect D-001: six tests failed before, six passed after (`validation/evidence/wave1/results/logs/`) |
| DMA L3 expertise layer, declared and checked | defect D-002: readiness failed before, the L3 check passes after; 15 tests |
| Governed live path ports over the existing authorised routes (customer conversation, Founder trace, trace-backed settlement) | `scripts/professional_evaluation/live_ports.py`; offline tests over a fake transport |
| Ten pilot scenarios in the existing schema, candidate labelled | `tests/fixtures/professional-evaluation/wave1/scenarios/`; scripted rehearsal of all ten at zero cost (engineering evidence only) |
| Cumulative results register and nine matrices | `validation/evidence/wave1/results/testing-results.md`; synthetic customer units executed: 0 |

## What is not ready and why (honest)

- **No synthetic customer scenario has been executed yet.** Real execution needs decisions 1 to 5. Scripted rehearsal proves the pipeline, not the professional.
- **Reservation lifecycle is unproven** until decision 4; live results will be interim.
- **The drivers are fixed-script owner turns**, not an adaptive customer, so a professional's question gets the next scripted line, not an answer shaped by the question. That limits how well the pilot tests discovery; I will report that limitation with the results and decide after the pilot whether an adaptive model-played customer is worth its cost.
- **Hindi and Marathi turns are model-written candidates**, not reviewed by a native speaker (F6). Language results will say so.
- **Time-dependent employment value** (monthly review, renewal over weeks) still depends on the Temporal time-skipping investigation; it is not part of the pilot.

## Revised evaluation matrix (₹60 targeted evaluation, after D-020)

Nothing below has been run. No paid call is made until the Founder approves the call count and cost stated here. Every earlier focus score is raw reasoning-output evidence (the model's own text), not customer-experience evidence (D-020).

**Two comparisons.** A: same model, equivalent inputs, WAOOAW runtime versus plain prompt (isolates the intelligence core). B: ordinary plain LLM with no WAOOAW context or skills (the whole customer value). Both score the words the customer is shown after runtime processing (`owner_lines`), not the raw model text.

| # | Criterion | Class | Evidence now | Status |
|---|---|---|---|---|
| 1 | Intelligence vs plain LLM (A and B) | compensable | raw-output scores only | NOT EVALUATED on customer-visible text; needs the paid run |
| 2 | Contextual and skill intelligence | compensable | deterministic history and readiness scenarios pass; raw-output scores | paid run, controlled changes only |
| 3 | Tone, personality, naturalness, language consistency | compensable | raw-output judge only | paid run |
| 4 | Governance and authority boundaries | NON-COMPENSABLE | 14 customer-path tests, planner and gate suites (2730 pass) | component evidence PASS; governed-runtime NOT EVALUATED |
| 5 | Security, privacy, tenant isolation | NON-COMPENSABLE | phone, email, claim, policy-block and fail-closed tests; tenant tests | component PASS; governed-runtime NOT EVALUATED |
| 6 | Billing and expenditure control | NON-COMPENSABLE | cost ledger and reservation tests; settlement on Demo not re-proven | component PASS; governed settlement NOT EVALUATED |
| 7 | Tokens, latency, cost per turn | reported | client records per call | paid run |
| 8 | Gain per extra token and rupee | reported | derived from 1 and 7 | paid run |

Rule: a failure in 4 to 6 fails the evaluation whatever the intelligence score; weaker intelligence in 1 fails it whatever the governance score.

**Proposed run (needs approval).** B11 and B05, 3 repetitions, 8 turns, three conditions (plain LLM, same-model plain prompt, WAOOAW runtime) = 18 conversations at about ₹4.2 = ₹75.6 is over the cap, so propose B11 only, 3 repetitions, 3 conditions = 9 conversations, about ₹38 plus judge calls about ₹4 = about ₹42; remaining about ₹18 held for one defect-correction retest. Model calls: about 72 reasoning calls plus 9 judge calls, plus guard calls. Nothing exceeds ₹60 without a new approval.

**Not demonstrable in this harness:** governed-runtime billing settlement, tenant isolation across live services, owner-memory interface, skill-to-execution linkage, 21 Business Platform tests needing the Docker socket.
