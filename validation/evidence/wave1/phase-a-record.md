# WC-227 Phase A Record (PIT)

**Status:** running record, Phase A only. No live model call, no spend, no Demo change, no deployment, no configuration publication was made. Evidence class of everything below: deterministic engineering verification or repository reading, unless stated. None of it is professional-intelligence evidence.
**Baseline:** branch `ib/227/phase-a-evaluation-execution` on PR #760 head `6b827c3bf7211f8e6e666dd70562772e9a71208b`. PR #760 was OPEN with one check pending when Phase A began.

## 1. Readiness today (single-provider scope), `python -m professional_evaluation.readiness --scope single`

| Check | State | Class |
|---|---|---|
| layer texts equal prepared SQL; catalogue and seed SQL present; employed settings default off; manifest and tuple at 1.4.0 | PASS (4) | repository |
| `skill_manifest_declares_l3_layer` | **FAIL**: neither of 2 admitted skill manifests declares an `l3Layer` | engineering correction (prompt and expertise binding, D4) |
| `spend_ledger_opening_balance_confirmed` | **FAIL**: `PENDING_FOUNDER_CONFIRMATION` | Founder decision F2 |
| seven Demo checks | NOT_ATTESTED: no attested Demo status exists | F4 and attestation |

A live run is refused. This is the honest state; no check was relaxed except the provider scope (section 2).

## 2. Engineering correction E1: single-provider runs no longer need a second provider

- **Defect (D2 in review R02):** `evaluate()` required two provider profiles for every live run, so single-provider evaluation depended on F1.
- **Root cause class:** configuration of the readiness gate (testing asset defect), not product behaviour.
- **Correction:** `scripts/professional_evaluation/readiness.py` gains `--scope single|parity` (default `parity`, unchanged). Single scope needs one resolvable provider profile; the two-provider checks are not part of that run's gate; `parity_claim_allowed()` still refuses any parity claim without two distinct ready providers. The JSON report carries `scope` and `parityClaimAllowed`. No other check was relaxed.
- **Retest:** `tests/professional_evaluation/test_wc225_readiness.py` +4 tests (single run passes with one provider; still FAILs with none, absent credential or absent rates; only the provider checks differ, a switch left on still blocks; unknown scope refused and CLI reports scope). Before: 0 single-scope tests, a single-provider ready configuration was refused. After: 333 of 333 tests in `tests/professional_evaluation` pass in Docker; `ruff check` clean; `ruff format` clean on the changed harness file. The closure-simulation committed results were regenerated because the harness digest covers `readiness.py` (the only change is that digest).

## 3. R001, R003, R040: Wave 1 fixtures (`tests/fixtures/professional-evaluation/wave1/`)

Six driver-only dossiers (each declares what the professional must discover); a 60-scenario matrix (24 base, 12 sealed held-out with SHA-256 `5fcefd8a...`, 8 paired, 16 resilience); a 10-scenario pilot subset (two per business, both Hindi and Marathi); nine pre-registered Wave 1 criteria (W1 to W9, pending F5b). `tests/professional_evaluation/test_wave1_matrix.py` (11 tests) enforces the coverage rules, the seal, the paired structure, the required resilience kinds, that WAOOAW-as-customer has three offerings, and that no dossier "discoverable" fact appears in any scenario file under `wave1/scenarios/` once scenarios are authored.

## 4. R004: DMA responsibilities from code and tests (execution verification still owed)

| Responsibility | Initial class | Implementing skills (`src/digital-marketing-agent/digital_marketing/`) | Tests | External dependency |
|---|---|---|---|---|
| Digital maturity | PARTIAL | `skill_market_research.py` | `test_skill_1.py`, `test_skill_2.py` | business inputs |
| Digital presence | PARTIAL | `skill_account_health.py`, `skill_brand_kit.py`, `skill_presence_builder.py`, `skill_presence_repair.py`, `skill_booking_payment.py` | `test_skill_0.py`, `test_skill_1b.py`, `test_skill_b.py`, `test_skill_sp.py` | owner details; owner applies changes |
| Customer engagement | PARTIAL | `skill_whatsapp_engagement.py`, `skill_lifecycle.py`, `skill_email_marketing.py` | `test_skill_16.py`, `test_skill_p9.py`, `test_skill_18.py` | connected accounts (real WhatsApp excluded) |
| Marketing planning | PARTIAL | `skill_campaign_theme.py`, `skill_calendar.py`, `skill_quarterly_review.py` | `test_skill_th.py`, `test_skill_7.py`, `test_skill_19.py` | owner goals, approval |
| Content strategy | IMPLEMENTED | `skill_calendar.py`, `skill_campaign_theme.py` | `test_skill_7.py`, `test_content_service.py` | none |
| Content creation | IMPLEMENTED | `content.py`, `content_service.py`, `skill_visual_content.py` | `test_content_production.py`, `test_skill_13.py` | media provider for generated media |
| Publication | EXTERNALLY_BLOCKED | `skill_calendar.py`, `skill_instagram.py`, `skill_facebook.py`, `measurement.py` | `test_publication_measurement.py`, `test_social_mcp.py` | connected social accounts (sandbox only) |
| Performance management | PARTIAL | `skill_performance_report.py`, `measurement.py` | `test_publication_measurement.py`, `test_skill_19.py` | analytics data (synthetic) |
| Campaign management | PARTIAL | `skill_campaign_manager.py`, `skill_paid_media.py`, `skill_audience_match.py` | `test_skill_cmp.py`, `test_wave5_skill_*.py` | ad account, approved budget |
| Website development | PARTIAL (the first draft said unavailable; code exists) | `skill_website.py` | `test_skill_21.py` | hosting access to implement |
| Relationship management | PARTIAL | `skill_lifecycle.py`, `skill_reputation.py`, `skill_b_feedback.py` | `test_skill_18.py`, `test_skill_pr.py` | contact data |

The Starter bundle definition lists allowances, not admitted skill ids; the admitted-skill list is `contracts/skill-blocks.v1.json` through `skill_manifest.py`. Reconciling Starter entitlement to skill ids is an S2 task, not an assumption. Per R012 each class stays provisional until each skill is executed in S2/S4.

## 5. R009: lifecycle and time mechanisms (decision: PIT's approach)

Existing, no bypass: Temporal workflow time (`TrialExpiryWorkflow.cs`, `RenewalFailureSaga.cs`) with the time-skipping test server; injectable `TimeProvider` in trial services and a `Clock` in the pricing engine (code-level, not Demo routes); acceptance operation-seed route (state, not time). Not found: a Demo period-advance route or general clock override.

**Selected approach:** drive trial expiry, renewal and the monthly cycle through the real workflows on Temporal's time-skipping environment against isolated synthetic tenants, with real activities and WBE status checks, so billing, expiry and authority controls still apply. **Honest gaps:** time-skipping does not advance the external billing period or database clocks, and monthly planning and review logic has no time-advance hook. Until PIT proves a monthly cycle through this path, extended-employment evidence for planning, review and renewal is limited to what a single real period can show, and the report will mark any outcome that depends on it INCOMPLETE - NOT EVALUABLE. No new mechanism or authority change is requested now; F8 is not raised.

### 5a. R009 execution update (Increment 1, preparatory; deterministic engineering evidence only)

**Executed:** the existing Temporal time-skipping tests ran offline in the `test-runner-dotnet` image on its pinned test server (`/opt/temporal-test-server`): `TrialExpiryWorkflowTests` and `PinnedTemporalTestEnvironmentTests`, **10 passed, 0 failed** (log `validation/evidence/wave1/results/logs/r009-temporal-time-skipping.log`). The trial-expiry workflow, its reminder, lapse, conversion race and failure paths therefore run with skipped time while the real activities and status checks stay in force.

**Monthly lifecycle blockers and recommended resolutions:**

| # | Finding (evidence) | Effect on the evaluation | Recommended resolution | Needs a Founder decision |
|---|---|---|---|---|
| B1 | Monthly plans and performance reviews are request-driven, not scheduler-driven: plan and evidence-export routes take explicit `periodFrom`/`periodTo`, and `PerformanceReviewService` records explicit `PeriodStart`/`PeriodEnd` (`WorkbenchCommandService.cs`, `PerformanceReviewService.cs`). | Month-2 planning, performance observation, learning and review can be exercised through the authorised routes by driving explicit periods with dated synthetic evidence; no clock skipping is needed for them. Not yet executed. | Use explicit periods in S3 and S5, recorded as synthetic and dated. | No |
| B2 | Trial expiry is time-driven (`TrialEndService` on an injectable `TimeProvider`, polled by `TrialEndHostedService`; `TrialExpiryWorkflow`). Time-skipping exists only in the test seam; Demo has no time-skip route. | Trial-end behaviour is verified offline (10 tests) but on Demo it happens in real time (14 days). | Evaluate the trial-end and hire path through the existing hire routes now; use the offline time-skipping evidence for expiry. | No |
| B3 | `RenewalFailureSaga` (day 1, 3, 7, 14 actions) has no tests anywhere in the repository. | The renewal-failure path cannot be called verified. | Add time-skipping tests in the same pinned environment (test-only, in scope) in PR-2. | No |
| B4 | No recurring monthly renewal or billing-period advance was found: the Razorpay webhook handler processes `payment.captured` only (`src/billing-engine/payment/webhook.py`), and no route advances a billing period. | Month-over-month renewal cannot be exercised end to end on Demo without waiting a real month. Renewal can be evaluated as the professional's renewal justification against its monthly review and the existing hire and payment sandbox routes, which tests the judgement, not recurring billing. | Proceed on that basis and mark the recurring-billing part INCOMPLETE - NOT EVALUABLE unless a mechanism is found. If the Founder wants recurring billing evidenced, F8: a bounded, off-by-default Demo and UAT only, synthetic-tenant-only period offset on the injected `TimeProvider` and billing `Clock`, guarded by the acceptance-provisioner role, running the real renewal logic. Bring it forward only after S3 confirms the need. | F8, not requested now |

## 6. R024: can the historical conditions be run live?

Commit identity exists for all three: B `55881e0bd` (PR #754), C-D `b2fc92d8a` (PR #755), C-E `1f669a453` (PR #756). The governed live chain (`live_chain.py`, CS-QUAL-09) is **absent at all three**; `src/professional-runtime/intelligence` is absent at B. A live governed run of B, C-D or C-E would need the harness of a later commit driving older product code, which is substitution. **Determination:** live B, C-D and C-E are INCOMPLETE - NOT EVALUABLE; the existing offline records (`B`, `C-D`, `C-E`, all `INTERIM_SCRIPTED` / `ADMISSION_ONLY`, zero cost) stay as they are; `checkpoints.v1.json` is not altered. The WC-225 comparison therefore rests on live A against live C-F, which does answer "what did the engine add over a plain model" but does not answer "how much better than the earlier WAOOAW product". This limits O2.

## 7. R034: API-first route inventory and UI timing

Customer boundary (web same-origin, customer session): acquisition `POST /api/acquisition/{continue,events}`; conversation `GET,POST /api/conversations/{relationshipId}`; hire `POST hire-start`, `GET,POST hire-setup`, `GET hire-plan`, `POST hire-plan/confirm` under `/api/relationships/{relationshipId}/`; goals, plans, work items, approvals under `/api/relationships/{relationshipId}/workbench/...`; `GET performance-reviews`; `GET trial-status`; `GET,POST trial-retention`. Founder boundary: `GET /api/admin/founder/...` (Founder role). Business Platform controllers behind them: `ConversationController`, `TrialEndHireController`, `WorkbenchController`, `RelationshipEvaluationController`, `TrialObservationController`, `FounderController`, `FounderTrialCostReportController`, `FounderTrialEconomicsController`. Acceptance provisioning and operation seeding are acceptance-provisioner-only and are used for setup, not as customer or Founder access. No route needing database access was found. Exact paths are confirmed per call during S1 because some are route families.

UI timing: `FAST=1` and `PLAYWRIGHT_ARGS="-g S28a"` exist in `scripts/run_acceptance_with_synthetic_customers.sh`; the runbook states about 20-30 seconds for a targeted rerun and about 3 minutes to create customers. **No UI execution time has been measured by PIT yet**: that needs the Demo environment and acceptance credentials, which this phase has not been given. R034's retention decision stays open until measured.

## 8. Findings that matter to the Founder now

1. **Single-provider evaluation was blocked by F1 in the gate.** Fixed (E1).
2. **The WC-225 budget guard is hard-coded to INR 5,000** (`budget.py` `CAP_PAISE = 500_000`; the ledger must carry the same cap). Stage 1 (INR 5,000) fits; the proposed ceiling INR 8,640 does not without a deliberate code and ledger change. That change is a Founder-decision-gated correction: it must not be done silently. Recommendation: keep INR 5,000 for Stage 1 and decide Stage 2 after the pilot forecast.
3. **No admitted skill manifest declares the L3 layer, and no L3 domain layer exists to declare.** The schema defines `l3Layer` as the published L3 domain prompt layer a skill is served with (name and version), resolved at hire; `infrastructure/postgres` holds no `L3` layer row. So this is not a manifest-only edit: declaring one without a real published layer would fake readiness. It is an expertise-authoring correction (D4): PIT will author a DMA L3 domain layer as a prepared, not-applied SQL file (same pattern as `99zzzzzzzz-wc225-04`), labelled candidate and not expert validated, and declare it in the admission manifest; publishing it becomes a seventh item (C7) in the Demo configuration bundle for the Founder. The evaluator keeps refusing a live run until then.
4. **Live B, C-D and C-E are not evaluable** (section 6). The comparison for O2 will be A versus C-F only.
5. **Website development is not "unavailable"**: a skill and tests exist (the CEA first draft over-stated). Execution in S4 decides.
6. **Roadmap and registry conflict** (reconciliation below).

## 9. R031: roadmap, registry and ledger reconciliation (evidence level L1 to L5; corrections are proposals, applied only under F9)

| Item | ROADMAP.md | SPRINT-REGISTRY.md / contract | Ledger | Merged PRs | Level |
|---|---|---|---|---|---|
| M1 / WC-168 | implementation authorized, in progress | `IMPLEMENTATION_AUTHORIZED` | 1 PLANNED | #640, #654 | L1 |
| M2 / WC-169 | in progress; deployment and read-back pending | in progress | 1 PLANNED | #640-642, #645 | L1 |
| M3 / WC-170 | built; deployment and read-back pending | contract: built, awaiting review; registry: accepted on grooming merge | PLANNED | #643, #645, #717 | L1 |
| M4 / WC-171 | groomed, build not authorized | built, Docker validation pending | PLANNED | #645, #648 | L1 |
| M5 / WC-172 | groomed, build not authorized | built, validation pending, go-live approval required | PLANNED | #645, #647, #648, #651 | L1 |
| M6 / WC-173 | number reserved, contract not written | no row | none | none | none evidenced |
| AO-M1 / WC-174 | groomed | groomed, build not authorized | PLANNED | #649, #650, #687, #717, #739, #759 | L1 |

Conflicts: ROADMAP says WC-171 and WC-172 are groomed with build not authorized while SPRINT-REGISTRY and the contracts say built; ROADMAP section 5 grids show every iteration "no" despite merged implementation PRs; WC-170 status differs between ROADMAP, contract and registry; WC-174 is described as build not authorized while implementation PRs #650 and #759 are merged. No ledger row for M1 to M5 or AO-M1 is PASS, so nothing exceeds L1 on records alone; L2 and above need evidence this evaluation has not yet produced (Wave 1 will add L3 and L4 where it actually runs). **Proposed corrections (not applied):** align the ROADMAP status text for WC-170/171/172 to the registry and contract statements, and reflect the merged PRs in the progress grid; leave WC-173 as reserved. WC-225 and WC-226 are outside M1 to M6 and are reported separately in S10.

## 10. Next in Phase A (no Founder decision needed)

E2: author the DMA L3 domain layer as prepared SQL plus the admission-manifest declaration and tests (engineering and expertise correction D4, before-and-after readiness result), then add it to the bundle as C7 for the Founder; scripted rehearsal of the salon and dental pilot scenarios against the existing harness, labelled scripted; offline comparison tooling checks; Founder-view correlation design over `/api/admin/founder/...`; then the pilot preparation package for the Founder.

## 11. Founder decisions

| Decision | Needed for | Recommendation | Cost and consequence | Meanwhile |
|---|---|---|---|---|
| F2 opening spend statement | any live turn | give the written prior-spend statement | none; refusal keeps S1 to S10 scripted-only | all Phase A continues |
| F4 Demo bundle C1 to C6 (plus C7, the DMA L3 layer, once authored) | live turns on Demo | approve as presented in the contract; C7 follows with its text | no model cost by itself; reversible per item | all Phase A continues |
| F3 pilot (cap INR 600) | the pilot | approve after F2 and F4 | up to INR 600 | Phase A continues |
| Budget cap | Stage 2 above INR 5,000 | keep INR 5,000 now; decide after the pilot forecast | raising it needs a reviewed change to `budget.py` and the ledger | nothing blocked |
