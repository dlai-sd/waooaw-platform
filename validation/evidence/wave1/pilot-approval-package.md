# WC-227 Increment 1: consolidated Founder approval package for the single-provider live pilot

**From:** PIT (Office 10). **Status:** a request for decisions; nothing here is applied, spent or deployed. **Baseline:** WC-227 accepted (PR #760); PIT work on `ib/227/phase-a-evaluation-execution`.
**Read this first:** the pilot cannot start until decisions 1 to 4 are made. Everything else in Wave 1 that does not spend or publish continues meanwhile (scripted rehearsal, fixtures, results register, engineering corrections, time-mechanism and reconciliation work).

## Revision 2 (2026-12-24): after the Founder's decisions and the independent review of #761

**Founder decisions received:** C1 to C7 approved for Demo only, with the exact operation to be presented (below); Stage P approved at a hard INR 600, single provider, ten scenarios, 500 allowance units, INR 5,000 guard retained; the reservation lifecycle read route approved (spec and implementation); existing acceptance and Founder identities approved through secure credential mechanisms, no new privileges; OpenAI deferred. **Still open:** the opening balance and prior provider spend in decision 1 arrived as the placeholders "INR [amount]", so no figure is recorded and the readiness check `spend_ledger_opening_balance_confirmed` still FAILs. A live call stays refused until you give the two figures.

**Independent review findings (PR-2, committed on branch `ib/227/pilot-corrections`):**

| Finding | State | Evidence |
|---|---|---|
| R01 reservation lifecycle evidence | Spec written; consumer `FounderLifecycleReader` built and tested (proof PROVEN when wired, UNPROVEN when absent). The route itself is not yet implemented; the pilot does not wait for it | `architecture/reference/components/wc227-reservation-lifecycle-evidence-route.md` |
| R02 question-responsive customers from driver-held dossiers | Done: facts revealed only when asked, in en, hi, mr; per-run fresh customer; deterministic and free. Limit: matches topics by keywords, not meaning | 19 tests, `r02-responsive-customer.log` |
| R03 exact reply-to-execution correlation | Done: the execution bound to the message must equal the submission's, failed or cancelled executions have no reply, two candidate replies are refused, the trace `turnRef` must match | 5 correlation tests, `r03-reply-correlation.log` |
| R04 INR 600 cap and timeout reconciliation | Done: scope cap halts before the call that could pass it and records spend before halting; a timeout after an accepted message records the ceiling against that execution; reconciliation reports without editing the ledger; INR 5,000 guard intact | 10 tests, `r04-pilot-cap-and-timeouts.log` |
| R05 L3 runtime resolution and consumption | **Resolution verified, consumption NOT established (defect D-003).** The layer is declared and pinned at hire, but the employed reasoning call mints a pass for the reasoner layer only; no employed call carries the L3 text. See E-2 below | `d003-attempt1-l3-not-consumed.log` (strict expected failure) |
| R06 register digests and identity | Done: SHA-256 mandatory on every non-planned line; scenario, condition, provider, model and repetition identify a unit; living documents are referenced by immutable snapshots | 18 tests, `r06-register-identity-and-digests.log` |

**New decision E-2: how the DMA expertise layer reaches the model (D-003).** Today the pinned L3 layer gives a complete binding (audit) but does not shape any reasoning call. Recommendation: let the Business Platform compose the relationship's pinned L3 layer with the reasoner layer when it mints the employed pass, using the composer it already has for the conversation route, so the provider sees one prompt artifact with one digest. That changes the governed model-call path (pass service, provider prompt digest, runtime request), so it needs your decision and the Chief Enterprise Architect, and its own tests. **Cost:** engineering only. **Consequence of waiting:** the live pilot can still run, as a measurement of the WC-225 engine without the DMA expertise layer; after E-2 the same ten scenarios are rerun with the layer, which gives a clean before-and-after of what the expertise layer adds. **Blocks:** only the claim that C-F includes the L3 layer.

**Pilot turn basis revised.** Each conversation is eight turns (scripted opening, then answers to the professional's questions, then "what do you suggest" if nothing was asked). Ten scenarios x 3 runs x 8 turns = 240 turns per condition; plain prompt A 240, governed C-F 240, judge 240: 720 turns, about INR 288 at 40 paise, still under the INR 600 hard cap. A relationship runs at most 3 x 8 = 24 chargeable turns, within the 50-unit allowance. The responsive customer is free, so it adds no spend.

**Exact Demo operation for C1, C2, C4 (pilot variant) and C7, for your approval (nothing run):** the Environment Deployment path would also publish to UAT and Production later, so I recommend the existing one-off Demo database update job instead, which is restricted to Demo and UAT by code and run against Demo only.

1. Read-only: record the Demo restore marker (`az postgres flexible-server show psql-waooaw-demo-state`, earliest restore date) and capture the current Demo layer, catalogue and allocation state.
2. Build the payload in this order, unchanged except where stated: `99zzzzzzzz-wc225-04-professional-layers.sql` (C1), `99zzzzzzzz-wc225-05-reasoning-turn-catalogue.sql` (C2), `99zzzzzzzz-wc227-02-demo-pilot-allowance-seed.sql` (C4, 50 units, replaces the 20-unit WC-225 file), `99zzzzzzzz-wc227-01-dma-l3-layer.sql` (C7). Record each file's SHA-256 in a manifest.
3. Start the job: `python scripts/wc177_database_update_job.py` builds the typed start template for `job-demo-wc124-database-update` (Demo only; the script refuses any other environment), then `az containerapp job start` runs it in the azure-cli container with the payload mounted. Each file runs in its own transaction with its ledger row; idempotent, so a rerun changes nothing.
4. Read the job log and execution state to Succeeded; then you price the unit in the Pricing Console (C3) and arrange the Google provider profile and credential in Admin > Providers (C5). Switches (C6) stay off. Allowance is seeded only for relationships that already exist, so the ten synthetic customers are created first through the existing acceptance harness (acceptance-provisioner identity, no new privilege).
5. Verify read-only: produce the attested Demo status (layers PUBLISHED with digests equal to the files, catalogue ACTIVE, allocations unfenced with granted units, provider profile and credential resolvable by presence, switches off, no secret values), then `readiness --scope single --status ... --candidate <sha>` must report every check PASS before the first live call.
6. Rollback: retire the layers (the registry allows PUBLISHED to RETIRED; pinned engagements keep being served), fence the allocation, leave the catalogue row inert.

**What I need from you now (one reply):** (1) the opening balance and prior provider spend as figures; (2) go for the Demo operation above; (3) your decision on E-2 (compose L3 into the employed pass: yes, no, or later). Nothing else blocks the pilot except those and the Demo steps you run or authorise.

## What the pilot is

Ten synthetic customer scenarios (two each for salon, dental clinic, restaurant, manufacturer, online retailer; Hindi, Marathi and English; the `pilotSubset` of the sealed coverage matrix), run on the primary provider (Google gemini-2.0-flash) as: plain prompt A, WAOOAW governed professional C-F (with the new DMA L3 layer), and a model judge. Three runs of about twelve turns each. It answers one narrow question with real model reasoning: **does the governed professional behave better than a plain model on these ten businesses, and at what cost and latency?** It is not a verdict on DMA; it is the first honest data point, and it finds the first real defects.

| Part | Turns | Kind | INR at 40 paise per turn |
|---|---|---|---|
| C-F on primary (customer-chargeable: passes the product's reservation and metering path) | 360 | chargeable units | 144 |
| Plain prompt A (evaluation-only harness calls) | 360 | evaluation-only | 144 |
| Judge on both (priced as one pass) | 360 | evaluation-only | 144 |
| **P1 total, single provider** | **1,080** | | **432** |
| P2, C-F second provider, one run (only after F1; does not block P1) | 120 | chargeable units | 48 |

**Hard cap for the pilot: INR 600**, enforced by the existing budget guard (stops before the call that would pass it), inside the INR 5,000 guard that stays unchanged. The 40 paise figure is a WC-225 target, not a measured cost; the pilot measures the real one and I give you a forecast for the rest.

**What you get back:** the cumulative results (`testing-results.md`) with these ten scenarios executed, every transcript and decision preserved, measured cost, latency and reservation per turn, the defects found with root cause class, the corrections I make, a comparable retest on the same scenarios (never the sealed held-out set), and the forecast for the remaining evaluation.

**Controls:** no real customer, payment or provider action; synthetic tenants only; the customer allowance (units) and the evaluation spend (INR) are separate controls; scripted results never count as intelligence; reservation proof will read UNPROVEN until decision 4, so pilot results are labelled interim, not final.

## Decisions requested together

| # | Decision | Exact ask | My recommendation | Cost and consequence | Blocks | Does not block |
|---|---|---|---|---|---|---|
| 1 | **F2** Opening spend balance | Write the opening balance and prior evaluation spend (provider-console figures are outside the repository). I add the dated first ledger entry `OPENING_BALANCE` / "opening balance confirmed" and set `openingBalance` in `scripts/professional_evaluation/spend_ledger.v1.json`; until then the readiness check `spend_ledger_opening_balance_confirmed` FAILs and a live run is refused. | Give the figures now (even "INR 0 prior spend" if true). | No spend. Without it nothing live can run. | every live turn | all non-live work |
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
| C4 | Synthetic customer allowance: 50 units per synthetic relationship, 10 relationships (500 units), synthetic tenants only | `.../99zzzzzzzz-wc225-06-demo-synthetic-allowance-seed.sql` with the 20-unit default replaced by 50 before application | fence the allocation | `demo_allocation_unfenced_with_units` |
| C5 | Primary provider profile (Google gemini-2.0-flash) with rates and a resolvable credential; second profile later (F1) | Admin > Providers (you arrange credentials; none in the repository) | disable the profile | `demo_provider_profile_and_credential_resolvable` (single scope) |
| C6 | Switches `employed_adapter_gateway_enabled`, `offering_usage_estimate_enabled`, `trial_model_pass_enabled` stay off unless I show you the evaluation path needs one; then it is a separate decision with its own rollback | Demo platform settings | set back to false | `demo_switches_off` |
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
