# WC-236 diagnostic batch 3: a trial customer hires the professional after completing profiling

Scope: characterisation tests against the UNCHANGED implementation (src/ and infrastructure/ at origin/main b2c9970d3; no product, config, Terraform, workflow or prompt change; only four test files and this record were added). Predictions come from `architecture/reference/as-implemented-reference-architecture.md` section 12.3. Each test asserts the actual behaviour and carries its PREDICTION and INVARIANT in a comment. No paid inference. Substitutions: the Billing reader/owner gateways and the offering-usage gateway (external), the empty in-memory Agent Operation and observation twins, the in-memory improvement-ledger twin, and a recorded (not run) trial erasure.

Interpretation rules applied: a link row is not memory consumed by the professional; stored understanding is not consumed understanding; a hire relationship existing is not the hired professional being able to act. For each item the customer experience and what is lost or re-asked are stated.

## Headline: predictions confirmed, disproved or qualified

| # | Prediction (12.3) | Result |
|---|-------------------|--------|
| 1 | Carry-over copies SAID and fresh OBSERVED facts as PLATFORM facts, not Google-derived or stale OBSERVED; `source_ref` not persisted; previews/plans/lessons by reference | **Confirmed**, with detail: the original writer `OWNER_CHAT` is lost (every copy is `PLATFORM`), a 400-day-old SAID fact is carried, a retraction marker is carried and still hides the retracted statement in the hire. |
| 2 | Caps of 200 (carry scan and continuity) | **Qualified**: the preview scan takes the 200 newest declarations BEFORE the PREVIEW/PLAN filter (a noisy trial hides older previews: 46 of 103 previews linked); the continuity cap orders by kind, so 200 facts push all lessons and previews out; the carry table itself is unbounded (248 rows vs 200 shown). |
| 3 | A carry-over that throws after the link leaves partial carry; nothing retries; a repeat confirm exits early | **Confirmed**, and worse: a repeat that does NOT exit early (intent UNRESOLVED) is refused by its own earlier link (`FROM_TRIAL_ALREADY_CONVERTED`). The service is safe to repeat; no caller repeats it; a healed carry never records "carry done". |
| 4 | Double-confirm is guarded by the link key | **Confirmed for one hire relationship** (two concurrent calls: one link, each item once). **Not guarded across hire relationships**: the link key is the hire, not the trial; two hires validated before either linked both link to one trial and each gets a full copy (new). |
| 5 | A converted trial stays TrialActive, is skipped every poll, gets no retention mark | **Confirmed**. |
| 6 | 26+ converted trials starve an expired trial | **Qualified: 25 is enough** (batch 25, ordered by ExpiresAt; the expired trial is the 26th). With 24 ahead it is ended. |
| 7 | Trial keeps advisory authority until its own expiry; trial and hire coexist | **Confirmed**: the lifecycle check has no Billing input. |
| 8 | Trial grant lot stays after conversion | **Confirmed** on real wallet tables: conversion touches only `trial_allocations` and `hire_starts`; the lot stays at 20,000 paise and valid. |
| 9 | Billing converts the latest ACTIVE/EXPIRED trial, not `fromTrialId`; switch off converts every ACTIVE trial | **Confirmed, and wider**: Billing is never sent a trial id; with the switch off the UPDATE has no `agent_type` filter, so an ACTIVE trial of a different professional is converted too; EXPIRED trials are never marked. |
| 10 | Trial hire goal is PROPOSED so the mandate is blocked (GoalNotVerified) | **Confirmed, and much stronger (new, high severity)**: confirming the goal does not unblock it. The resolver requires goal status `ACTIVE`; nothing writes `ACTIVE` and the real `relationship_goals` CHECK refuses it. Every storable goal status (PROPOSED, ACCEPTED) gives GoalNotVerified, for direct hires too. |
| 11 | ReserveAsync returns null on default settings and with the switch on but the goal unverified | **Confirmed for default; qualified for the second**: ReserveAsync never looks at the goal (switch on + ACTIVE LIVE mandate reserves). The goal gate is the mandate resolver upstream, so a goal-unverified turn never reaches ReserveAsync. |
| 12 | Payment activates and bills before any readiness check | **Confirmed** (behavioural on BP over Postgres; AST on Billing): a hire with a PROPOSED goal is charged, Active, and its first turn is refused with "confirm a goal first". |
| 13 | Nothing dereferences the carry-over or the continuity; no induction skip | **Confirmed** by scans of BP, PR, DMA, adapters, AIR and the puzzle/understanding/reader code. Snapshot for the hire: 3 carried facts, everything else empty, trial lessons not seen. Hire setup re-asks name, location, business nature, goal, measure, budget. A new conversation re-asks all 22 profiling pieces. |
| 14 | Purge: HIRED kept, else PURGED; converted trial without a mark never purged | **Confirmed**. |
| 15 | Direct hire differs from trial hire only by carried fact rows | **Confirmed** for the first-turn snapshot and piece states. |

## Tables

Test ids: `P` = `tests/business-platform.Tests/Wc236DiagConversionPostgresTests.cs`, `A` = `tests/business-platform.Tests/Wc236DiagConversionAuthorityTests.cs`, `B` = `tests/billing-engine/test_wc236_diag_conversion_billing.py`, `M` = `tests/professional-runtime/test_wc236_diag_conversion_memory.py`. Commands in the last section. Source paths are relative to `src/`.

### Scenario 1: carry-over (real services over Postgres)

| Item | Predicted | ACTUAL | Invariant violated | Source | Test |
|------|-----------|--------|--------------------|--------|------|
| Facts copied | SAID and fresh OBSERVED only, PLATFORM, with provenance, evidence, date, expiry | Trial: 4 SAID (name, location 400 days old, nickname, retraction marker), OBSERVED fresh (10 d), OBSERVED stale (45 d), Google-derived. Report `(5 facts, 3 previews, 2 lessons, 1 stale)`. Hire rows: 5, all `written_by = PLATFORM`, provenance/evidence/`observed_at` preserved (not refreshed), `google_derived` false. A fact copied at day 29 of 30 is never re-evaluated. Customer: the owner's words travel; a fresh page fact is carried with its trial date. | Partial: original writer `OWNER_CHAT` becomes `PLATFORM` (the copy no longer says who said it) | business-platform/Services/TrialEndHire/TrialHireLinkService.cs:215-275 (skip 235/237, writer 257) | P `S1_only_said_and_fresh_observed_facts_are_copied...` |
| `source_ref` | Not persisted | No `source_ref` column exists; the trial's own fact `site.hours` (written with `observation:abc`) reads back with source `obs:hours` | none beyond the prediction | business-platform/Services/Context/ContextStores.cs:129 (insert has no source column) | same |
| References | Previews/plans/lessons by id | 3 PREVIEW refs (`out_p1`, `out_plan`, `out_wp`; the substring filter also catches `WEBSITE_PREVIEW`), 2 LESSON refs; PUZZLE, PROFILE, GOALS, market snapshot are not carried; "carry done" funnel event recorded | none | TrialHireLinkService.cs:50-70, 262-300 | same |
| Continuity projection | link + references (cap 200) + latest PUZZLE/PROFILE/PLAN/GOALS | TrialHire true, kind TRIAL_CONVERSION, 10 carried items (kind order FACT, LESSON, PREVIEW), 4 pieces all `REFERENCED_FROM_TRIAL` with output ids; PLAN is both a carried PREVIEW-kind item and a piece; an unlinked hire gets `None` | A reference list, not content | business-platform/Services/TrialEndHire/TrialHireContinuityService.cs:124-165 | P `S1_the_continuity_projection_returns_references...` |
| Caps | 200 | 195 extra facts + 100 old previews + 150 newer snapshots: 200 facts copied; previews linked = 46 (newest 200 declarations = 7 + 150 + 43 old previews, taken before the filter), lessons 2; carry rows 248; continuity returns exactly 200, all FACT (no LESSON, no PREVIEW) | **Previews and lessons can vanish from the continuity read; a noisy trial hides older previews** | TrialHireLinkService.cs:62 (`Take(200)` before the filter); TrialHireContinuityService.cs:124,138 | P `S1_the_two_caps_of_200...` |

### Scenario 2: failure windows

| Item | Predicted | ACTUAL | Invariant violated | Source | Test |
|------|-----------|--------|--------------------|--------|------|
| Carry throws after link | Partial carry | Injected fact-store failure on the 3rd append: link row stands, 2 of 5 facts, 2 FACT carry rows, no previews, no lessons, `hire_intent_created` recorded, `carry_over_done` never. Continuity reports the hire as a trial hire with 2 items. Customer: a normal hire; some (or all) of what she told the trial is missing; nothing tells her. | **A hire that says "carried from your trial" may be silently incomplete** | AcquisitionController.cs:563-582 (catch, warning only) | P `S2_a_carry_over_that_throws_after_the_link...` |
| Retry | Never re-run; COMPLETED exits early | Confirmed by source order: COMPLETED early return (402) < Validate (428) < carry (568) < mark COMPLETED (670); only `AcquisitionController` calls `LinkAndCarryOverAsync`. Not predicted: a repeat with a not-COMPLETED intent re-validates and `ValidateAsync` returns `FROM_TRIAL_ALREADY_CONVERTED` for the hire's own earlier link (409 to the customer). The service re-run itself heals (3 facts + 3 previews + 2 lessons, 5 facts total, 10 carry rows, 1 link, no duplicates) but records no `carry_over_done`. | A comment says "retried safely"; no path retries it | AcquisitionController.cs:402,428,568-581,670; TrialHireLinkService.cs:131,177-200 | same |
| Double confirm, one key | One link, no duplicates | Two concurrent link+carry calls: 1 link, 5 fact rows, 10 carry rows; reports sum to exactly (5, 3, 2); `hire_intent_created` once | none | PostgresTrialEndHireStores.cs:32-56 (PK + ON CONFLICT), 132-180 | P `S2_two_concurrent_link_and_carry_calls...` |
| Two hire relationships, one trial (new) | not predicted | Both validated, both linked: 2 link rows for one `trial_id`, each hire has its own full copy of 5 facts; the next Validate refuses | **One trial converts to two linked hires** (the gap is validate-then-link; link PK is the hire) | infrastructure/postgres/init/99zzzzzzzz-wc220-03-bp-trial-end-hire.sql:18-29 (non-unique trial index) | P `S2_two_hire_relationships_validated_before...` |

### Scenario 3: the trial side at conversion

| Item | Predicted | ACTUAL | Invariant violated | Source | Test |
|------|-----------|--------|--------------------|--------|------|
| Converted trial | Stays TrialActive; skipped each poll; no mark | Billing CONVERTED: 3 polls, 0 ended, Billing asked 3 times, relationship TrialActive, 0 retention rows. The continuation never reads the trial relationship id (no `fromTrial.Binding` use). | A converted trial is never closed or marked by BP | business-platform/Services/TrialEndService.cs:77-102 | A `S3_a_converted_trial_stays_trial_active...` |
| Starvation | 26+ converted crowd an expired one | **25** converted trials with earlier ExpiresAt: expired trial never asked in 2 polls (50 asks, 25 distinct), still TrialActive, no mark. With 24 ahead: ended, Configuring, RETAINED mark. | **An expired trial is never ended**; its retention promise and purge never start | TrialEndService.cs:48,92 (`Take(25)`, ordered by ExpiresAt), 102 | A `S3_twenty_five_converted_trials_ahead...` |
| Trial authority after conversion | Granted until its expiry | Lifecycle check (no Billing parameter) returns no refusal for the converted trial while the hire is Active; only the binding's own expiry yields TRIAL_EXPIRED | **Two live authorities for one customer** | business-platform/Services/ConversationSkillCatalogue.cs:197-218 | A `S3_the_trial_lifecycle_check_still_grants...` |
| Trial lot | Not expired at conversion | Conversion SQL touches only `trial_allocations`, `hire_starts`. Lot available 20,000 before and after; tranche snapshot identical; `valid_until` in the future | **The converted trial keeps a spendable 200 rupees** (Billing side) | billing-engine/trial/hire_conversion.py:169-250 | B `test_s3_conversion_touches_only...` |
| Which trial Billing converts | Latest ACTIVE/EXPIRED of the agent type | Two trials (versions 1.0.0, 1.1.0): newer converted, the BP-validated older stays ACTIVE; a second payment converts the older. No trial id on the request or the call. | BP links trial A while Billing may convert trial B | hire_conversion.py:175-187,219; payment/models.py:141-150 | B `test_s3_billing_converts_the_latest...` |
| Switch off | Converts every ACTIVE trial | Statement has no `agent_type`: ACTIVE DMA and ACTIVE DPA trials both CONVERTED; EXPIRED DCA untouched. Branch chosen by env `TRIAL_END_HIRE_ENABLED` (unset by default). | A payment for one professional converts another's trial | payment/paid_activation.py:111,134-138 | B `test_s3_with_the_end_hire_switch_off...` |

### Scenario 4: hire readiness

| Item | Predicted | ACTUAL | Invariant violated | Source | Test |
|------|-----------|--------|--------------------|--------|------|
| Mandate with goal state | PROPOSED goal: GoalNotVerified | Control (goal `ACTIVE` + VERIFIED decision) resolves: LIVE, ACTIVE. PROPOSED (with or without decision) and ACCEPTED (with or without decision): `GOAL_NOT_VERIFIED`. No code sets a goal's status after creation (single `new RelationshipGoal`, `VerifyGoalAsync` appends a decision only). | **A confirmed goal cannot unblock the hired professional** | business-platform/Services/OperationalMandateResolver.cs:497-505,569; RelationshipConfigurationService.cs:864 | A `S4_a_proposed_or_accepted_goal_gives_no_mandate...` |
| Real schema | not predicted | The real `relationship_goals` CHECK allows PROPOSED, ACCEPTED, EDITED, REJECTED, DEFERRED, RETIRED; applied to a probe table, `ACTIVE` fails with `23514`. The resolver's goal query requires `ACTIVE`. | **Required word not writable** (repository schema; Demo schema not inspected) | infrastructure/postgres/init/20b-ae01-context-configuration.sql:71-72; OperationalMandateResolver.cs:503 | A `S4_the_real_goal_status_constraint...` |
| What the customer reads | (new) | HTTP 409 `CONVERSATION_STATE_CONFLICT`: "Your professional needs a verified goal before it can answer. Finish your business profile and confirm a goal first." The named step (confirm a goal) does not help. | A refusal that names a step that cannot succeed | business-platform/Controllers/ChannelNeutralConversationController.cs:691-699,728 | A `S4_the_customer_is_told_to_confirm_a_goal...` |
| Reservation | null on default; null when goal unverified | Default settings: null, zero Billing holds. Switch on + ACTIVE LIVE mandate: reserves (goal not consulted). The gateway takes an already resolved mandate; it has no resolver. | none (refinement: the goal gate is upstream) | business-platform/Services/TrialPass/ProfessionalReasoningReservations.cs:468-481; HttpConversationExecutionGateway.cs:589 | A `S4_reserve_returns_null...` |
| PR without reservation | PROFESSIONAL_RESPONSE or OPERATION_UNSUPPORTED | `reservation_of({})` is None. Source order: loop (reservation and not TRIAL) < PROFESSIONAL_RESPONSE < trial induction (TRIAL only) < OPERATION_UNSUPPORTED notice ("No professional work or workspace change was completed"). Only reached if the mandate resolved. | Answers from a system notice | professional-runtime/routers/conversation_execution.py:930,1011,1058 | M `test_s4_without_a_reservation...` |
| Charge before readiness | Payment and activation before any readiness gate | BP orchestration on Postgres with a PROPOSED goal and no decision: Billing called once, relationship Active, goal still PROPOSED, 0 decisions; first mandate then refused. Eligibility checks only state, accepted contract, acceptance, authority snapshot, offerability. Billing (AST): precondition CAPTURED, then activate_subscription, convert_for_payment, pin_hire_package (only when wallet authority is not LEGACY), credit_paid_period, commit; no goal, mandate, binding or readiness read. | **Charged for a product that cannot answer its first message** | business-platform/Services/ActivationOrchestrationService.cs:186-240,317-345; billing-engine/payment/paid_activation.py:73,101,118,149,160,171 | A `S4_activation_charges_and_activates...`, B `test_s4_activation_captures_then_activates...` |

### Scenario 5: memory consumption on the first hired turn

| Item | Predicted | ACTUAL | Invariant violated | Source | Test |
|------|-----------|--------|--------------------|--------|------|
| First-turn snapshot | carried facts present; goals/offers/lessons empty | Snapshot for the hire: facts `business.location` (SAID), `business.name` (SAID), `site.hours` (OBSERVED); the retracted nickname is hidden; profile, goals, approved_offers, workstreams empty; no lessons; no conversation. The trial-side snapshot has the 2 lessons. The hire's carry table names the 2 lessons by id; the snapshot does not read them. | Stored understanding is not consumed: lessons, previews, piece states are unavailable to the hired professional | business-platform/Services/Context/ContextSnapshotBuilder.cs:157-215 | P `S5_the_first_hired_turn_sees_the_carried_facts...` |
| Dereference | Nothing reads the carry tables/continuity | Scan of BP: carry store only in the stores, ports, registration, link service, continuity service; continuity service only in its controller and registration; link table never in Context, Conversation or Mandate code; Context read/snapshot/store files mention neither carry nor trial-hire. Hire setup (`request.BusinessName`, `Location`, `BusinessNature`) asks again and is not pre-filled. PR, DMA, adapters, AIR: no mention. | A link row is not memory consumed | EmploymentRelationshipsController.cs:1123-1125 | P `S5_no_runtime_reader_dereferences...`, M `test_s5_no_python_service_names...` |
| Piece states | Empty in the new conversation | Trial conversation: piece state map read by ConversationId; new hire conversation: none (also for a direct hire). | Understanding reached in the trial is not consumed | HttpConversationExecutionGateway.cs:267,406-436 | P `S5_the_hire_conversation_starts_with_no_piece_states...` |
| Re-asked (quantified) | no skip for carried facts | New conversation: all 22 pieces WAIT (`claims, conn, fb, fee, google, ig, kind, lang, name, near, praise, rep, rival, serv, site, trk, voice, wa, where, who, why, yt`; same 22 for the general and the dental pack), no value, no evidence, not asked. Puzzle, understanding, trial induction and reader modules never issue a context.read. Whether an employed turn reaches the induction at all is not exercised. | Re-asks what was said | digital-marketing-agent/digital_marketing/puzzle.py:232-239 | M `test_s5_a_new_hire_conversation_starts_every_profiling_piece_in_wait...` |

### Scenarios 6 and 7

| Item | Predicted | ACTUAL | Invariant violated | Source | Test |
|------|-----------|--------|--------------------|--------|------|
| Purge states | HIRED kept; else PURGED | Two ended trials 100 days ago, 90-day retention: hired-later (link) becomes HIRED, no erasure; unhired becomes PURGED with `purged_at`, erasure called once by `trial-retention-purge`. Second run: 0. | none | business-platform/Services/TrialEndHire/TrialRetentionService.cs:100-140 | P `S6_an_expired_trial_hired_later_is_kept...` |
| Converted trial | Never purged | No retention row, even with a link; `GetAsync` and `GetByTrialAsync` null; its fact row remains; never erased. Only caller of `MarkEndedAsync` is `TrialEndService` (EXPIRED only). | **Data retention: a converted trial's picture has no end date from this job** | TrialRetentionService.cs:115 (`DueAsync` reads marks only); TrialEndService.cs:102,130 | same |
| Direct vs trial hire | Differ only by carried facts | Snapshot: 3 facts vs 0; profile, goals, offers, workstreams, lessons, conversation identical (empty); both new conversations have no piece states; continuity differs (trial hire true, direct false) | none | as S5 | P `S7_a_direct_hire_and_a_trial_hire_differ...` |

## Corrections to the reference architecture (section 12.3)

1. Memory: add that the copy's writer becomes `PLATFORM` for SAID facts, that the retraction marker is carried and still effective, and that previews are found among the 200 newest declarations before the preview filter (a noisy trial hides older previews); the continuity cap orders by kind so previews and lessons are cut first and the carry table is unbounded.
2. Failure windows: replace "a repeat confirm exits at step 1" by "a COMPLETED intent exits at step 1; a non-COMPLETED repeat fails validation with FROM_TRIAL_ALREADY_CONVERTED against its own link". Add that a healed carry never records the carry-done event, and that the link key is the hire relationship, so two hires validated before either links both link to one trial.
3. Trial side: "26+ converted trials" becomes 25 (ordered batch of 25, expired trial last in order). State that with the switch off the legacy UPDATE converts ACTIVE trials of any agent type and leaves EXPIRED ones; the branch is chosen by `TRIAL_END_HIRE_ENABLED` in the Billing environment.
4. Authority: the hire mandate needs goal status `ACTIVE`, a word the real schema refuses and nothing writes; confirming the goal (VerifyGoalAsync) does not change it. State explicitly that on the repository schema no goal can satisfy the resolver (direct hires included), which makes "first hired turn not observed" a required observation, not an open one.
5. Readiness: payment is CAPTURED before activation and activation runs no readiness read, so a hire that cannot answer is already charged; the reservation does not test the goal (the resolver does).
6. Re-asked: add the hire setup form (business name, location, business nature, goal, measure, budget), and the 22 piece WAIT states of a new conversation.

## New unverified items

- The deployed Demo schema: whether `relationship_goals` really refuses `ACTIVE` there, and what a real hired turn returns (no conversation is driven here).
- The full `AcquisitionController` continuation (no harness): COMPLETED early return, validate, carry and catch are asserted on source order, not run.
- `PaidActivationService.activate` end to end on the full payment, contract and package tables (order and absence of readiness reads asserted on AST; its trial statements executed as written).
- Temporal workflow identity and retries for the deterministic workflow id; the hire lot for non-LEGACY wallet authority (`pin_hire_package`, `credit_paid_period`).
- The improvement ledger on Postgres (in-memory twin used) and the real erasure function `wc220_purge_trial_previews` and `PostgresMemoryRetention` (recorded, not run); whether another retention rule ends a converted trial's facts.
- Observation-pipeline facts (`observation_facts`) are not copied: source only.
- Whether the employed route ever runs an `INDUCTION_TURN` for a hired professional (so whether the 22 pieces would actually be asked).
- Production frequency of each window (25 converted trials ahead of an expired one; two concurrent continuations with different keys).
- The funnel vocabulary and any alerting for a swallowed carry-over.

## Environment

Cluster-level roles `bp_owner` and `business_app` already existed; nothing new is left in the shared Postgres. BP fixtures create a random database per class and drop it at the end (class fixtures: one for the Postgres class, one for the authority class). The Billing database `wc236_b3` (wallet schema from init files 99zzzzzzzz-wc136-05 and -wc179-01) was dropped after the runs. Containers `wc236-diag-pg` and `wc236-diag-dotnet` were left running and untouched.

## Reproducible commands (Docker only)

```
# Billing (database wc236_b3 in wc236-diag-pg: schemas business (owner bp_owner) and institutional, roles wbe_owner/wbe_app/business_app, then
#   docker exec -i wc236-diag-pg psql -U postgres -d wc236_b3 < infrastructure/postgres/init/99zzzzzzzz-wc136-05-wallet-entity.sql
#   docker exec -i wc236-diag-pg psql -U postgres -d wc236_b3 < infrastructure/postgres/init/99zzzzzzzz-wc179-01-wallet-account-lock.sql )
docker compose --profile test-python run --rm --no-deps -e HOME=/tmp \
  -e WC236_DIAG_DATABASE_URL=postgresql://postgres:wc236diagpw@host.docker.internal:55436/wc236_b3 --user "$(id -u):$(id -g)" test-runner-python \
  python3 -m pytest tests/billing-engine/test_wc236_diag_conversion_billing.py -p no:cacheprovider -q --no-cov          # 4 passed
# PR and DMA scans (no database):
docker compose --profile test-python run --rm --no-deps -e HOME=/tmp --user "$(id -u):$(id -g)" test-runner-python \
  python3 -m pytest tests/professional-runtime/test_wc236_diag_conversion_memory.py -p no:cacheprovider -q --no-cov     # 3 passed
# BP (each class creates and drops its own database on the shared server):
docker exec -e NUGET_PACKAGES=/tmp/nuget -e "WC236_DIAG_NPGSQL=Host=host.docker.internal;Port=55436;Username=postgres;Password=wc236diagpw;Database=postgres" \
  wc236-diag-dotnet dotnet test tests/business-platform.Tests/business-platform.Tests.csproj --no-restore --artifacts-path /tmp/artifacts/bp \
  --filter "FullyQualifiedName~Wc236DiagConversion"                                                                     # 19 passed (11 + 8)
```
Totals: 26 new tests, all passing. Neighbours for the touched areas: BP `TrialEndHire.TrialHire*`, `TrialEndServiceTests`, `OperationalMandateResolverTests`, `ActivationOrchestrationServiceTests`, `Wc225SnapshotLedgerAndFreshnessTests`, `Wc225ContextSnapshotTests`, `WC213ContextReadTests`: 109 passed. Billing `test_wc220_end_hire`, `test_paid_activation_postgres`, `test_trial`: 80 passed, 3 skipped, **3 failed, pre-existing and unrelated** (`test_r056_...[None]`, `test_r056_...[False]`, `test_t4_10_...`: they compare a fixed 2026-12-18 date with the real clock, which is now past it; the new files are not imported by them). PR `test_wc236_diag_stop_release_pr`, `test_wc225_stop_fence`: 17 passed.

## Status note (WC236-R005, R021): migrations 10 and 11, conversion authority, purchase readiness qualification

### Migrations 99zzzzzzzz-wc236-10 (Business Platform) and -11 (Billing)
- **Effect.** 10 adds `carry_completed_at`, `acquisition_intent_id`, `claim_quarantined` to `business.trial_hire_links`, the ledger `business.trial_hire_link_quarantine` (view `_open`) and a unique index on `(tenant_id, trial_id) WHERE NOT claim_quarantined`. 11 adds `trial_claim_quarantined` to `business.hire_starts`, `business.hire_start_quarantine` (view `_open`) and a unique index on `(trial_id) WHERE trial_id IS NOT NULL AND NOT trial_claim_quarantined`.
- **Historical duplicates** are never skipped: all but the earliest claim of a trial are flagged and recorded with a `reconciliation_id`, the holder, and state OPEN. Operators read `SELECT * FROM business.trial_hire_link_quarantine_open` and `business.hire_start_quarantine_open`; a reviewer resolves each and sets `state = 'RECONCILED'`. New rows are always covered by the index.
- **Carry-over backfill:** none. Historical links keep `carry_completed_at` empty; the sweep carries them again (idempotent, keyed items) and records completion from real work. A converted trial's record is not purged while its carry-over is unfinished.
- **Prerequisites:** 10 needs `business.trial_hire_links` (99zzzzzzzz-wc220-03) and role `bp_owner`; 11 needs `business.hire_starts` (99zzzzzzzz-wc220-02/-06) and role `wbe_owner`. Both are `wc177-apply: update` files and idempotent.
- **Deployment order:** apply 10 and 11 (update job) first, then deploy Billing, then Business Platform. Billing must be live before BP starts sending `from_trial_id`.
- **New code, old DB:** BP reads the new columns, so BP must not start before 10 is applied (fail fast on a missing column). Billing new code runs on an old DB (it only adds a row lock and an agent-type filter); the unique index is simply absent.
- **Old code, new DB:** old BP inserts links without the new columns (defaults apply, `claim_quarantined` FALSE) and its unconditional `ON CONFLICT` still works; old Billing inserts hire starts with the default flag. Both keep working; only the one-claim guarantee is new.
- **Rollback:** the files only add columns, two ledger tables, two views and two indexes, so application rollback needs no DB change. To drop the constraint: `DROP INDEX business.uq_trial_hire_links_one_claim_per_trial` and `business.uq_hire_starts_one_per_trial`. Keep the quarantine tables (they are evidence). Closed trial lots are EXPIRE entries in the append-only wallet ledger and are not reversed by a rollback.

### Conversion authority and data
On conversion the trial relationship leaves TrialActive (so no advisory trial mandate), its grant lot is closed by an EXPIRE entry in the same Billing transaction, and the hire holds the employed authority. Nothing is deleted at conversion: carried facts, references, lessons and profiling progress stay readable through the carried-context source, the trial gets a RETAINED retention mark, and the existing retention rules decide later. `TrialEndHire:PurgeConvertedTrial` is off by default and no settings file sets it.

### Purchase readiness: Demo qualification (nothing is enabled by this change)
`PurchaseReadiness:Enabled` is off unless set; it is not set in any environment file. It is a mandatory commercial safeguard and must be qualified on Demo before customer purchases are enabled. A Founder-authorised Demo session:
1. Set `PurchaseReadiness:Enabled=true` on Demo only (runtime overlay), record the time and the value read back.
2. Ready case: sign in as a synthetic customer, choose the professional, accept the contract and start checkout in the customer UI. Expect the checkout to open; keep the response and the order id.
3. Not-ready cases, one at a time, each restored afterwards: (a) supersede the runtime binding of the purchased skill; (b) point the binding at an unpublished prompt layer; (c) make execution unavailable; (d) blank the accepted offering's commercial terms. Expect HTTP 409 `PURCHASE_NOT_READY` with the plain customer sentence ("nothing has been charged"), no Razorpay order, no checkout row and no `payment_intents` row. The customer message must not name a skill, layer or internal reason.
4. Race: pass readiness, then supersede the binding before activation; expect the hire Active, one activation intent, one Billing call, and the readiness read showing the lost binding.
5. Recovery: make Billing unreachable during activation; expect `FAILED_RETRYABLE`, relationship ActivationPending, and one completion on retry with the same payment reference.
6. Evidence to keep: the setting read-back, each request/response pair, rows counted before and after in `pre_hire_checkout_orders`, `payment_intents`, `activation_intents`, screenshots of the customer message, and the operator readiness output. Restore the setting to its prior value.
Enabling for customers is a separate Founder decision after this record is complete.
