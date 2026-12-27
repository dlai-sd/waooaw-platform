# WC-229 — CSA solution design, schema and interface bindings

> **Revision 3 corrections (PIE).** Section 3.2: `offering_period_costs` exposure persists for expired reservations with unknown outcome (72-hour horizon escalates, never releases); the capacity hold price is a typed HOLD_ONLY estimate parameter; top-up per specification Part III CM-13. Section 4: delegated reallocation 25 percent. Section 5: ledger columns add `goal_revision`; lesson free text moves to the erasable payload store (WC-231); chain and matching per ADR-068 Amendment 1 as corrected. Section 13: amendments applied in specification Part III.

Companion to [the CSA response](wc229-csa-institutional-response.md). PROPOSED; preparation only. Facts from `src/` are **[PIE-evidence]** (read-only). All names below are design proposals for the implementer; every extension is **additive** (new columns, tables, enum values, activity types) and sits behind a default-off flag. No new service, store, scheduler or framework (INV-01).

## 1. Principles used

Reuse first: WBE reservation engine, BP ledger and observation tables, PR validators and vocabulary linter, existing scheduler queue, publication pipeline, CE `REAL_WORK_EXECUTE_STEP`. Language is model work; money, consent, verdicts and execution are code (ai-native-intelligence-architecture). Portable definitions never name a model (INV-19).

## 2. Existing bindings

| Concern | Existing artifact [PIE-evidence] | Role |
|---|---|---|
| Allocation and reservation | `business.offering_component_allocations`, `offering_component_reservations`, `offering_late_settlements` (`infrastructure/postgres/init/99zzzzz-wc134-offering-usage.sql`, `99zzzzzzzz-wc212-02-reservation-expiry.sql`) | pooled capacity |
| Engine | `src/billing-engine/meter/allowance_service.py`, `credit_guard.py`, `package_models.py`, `margin_watch.py` | reserve, settle, estimate, report |
| Employed turn | component `professional_reasoning_turn`; BP `employed_spend.py`, PR `employed_runtime.py` | conversation envelope |
| Ledger | `99zzzzzzzz-wc213-04-improvement-ledger.sql`, `ImprovementLedgerService.cs`, `LedgerStores.cs` | learning |
| Observations | `99zzzzzzzz-wc212-04-observations.sql` | facts |
| Linter | `professional-runtime/vocabulary_linter.py`, `contracts/vocabulary-rules.v1.json` | owner language |
| Router | `conversation_layer/router.py` | intent |
| Publication | `PublicationContracts.cs`, `PreflightChain.cs`, `PublicationService.cs`, `SandboxGuard.cs` | external effects |
| Skills | `contracts/skill-blocks.v1.json`, `skill-expertise.v1.json`, `employed-capabilities.v1.json`, `prompt-layers/*.l4.md` | skill packets |
| Scheduler | `scheduler/gateway.py`, `engagement_cadence.py` | wakes |

Skill and layer bindings: `registers/csa-skill-binding-register.csv` (41 skills) and `csa-competency-coverage.csv` (23 competencies).

## 3. Pooled capacity and financial reservation (P6.8, P6.1)

### 3.1 Components
| Component id | Purpose | Consumption |
|---|---|---|
| `work_capacity` | pooled professional capacity (internal PWU, never owner-visible) | `units = activity weight` |
| `standing_duty_<code>` | uncounted duties (10), each its own small allocation | one unit per run |
| `professional_reasoning_turn` | existing employed turn (conversation envelope) | one per turn |
| `continuity_turn` | ring-fenced reachability | one per continuity turn |

Components are isolated: a reserve names exactly one component and cannot draw on another (INV-08). `component_kind` uses the existing `CAPACITY` literal if the spike confirms it fits, otherwise an additive literal.

### 3.2 Schema extensions
```
offering_component_reservations  ADD step_id text NOT NULL DEFAULT ''   -- key becomes (tenant, relationship, invocation_id, step_id, component_id)
                                 ADD activity_id text, weight integer, work_state text
offering_cost_events (new, append-only)
    cost_event_id, tenant_id, relationship_id, reservation_id, thread_id, units, cost_paise, rate_snapshot, outcome (SETTLED|UNCERTAIN|LATE), created_at
    UNIQUE (reservation_id, thread_id, tool_call_id)
offering_period_costs (new)
    tenant_id, relationship_id, period_start, cost_cap_paise, reserved_ceiling_paise, settled_actual_paise   PK (tenant, relationship, period_start)
offering_restorations (new, append-only)
    restoration_id, reservation_id, units, reason (FAILED|PARTIAL|REJECTED_DEFECT|OWED_DEFERRAL), evidence_ref, created_at
    UNIQUE (reservation_id, reason, evidence_ref)
```
RLS `ENABLE` plus `FORCE` on all new tables (same pattern as `WC213MemoryPostgresTests.cs:243,332`).

### 3.3 Reserve, settle, restore
1. BP asks `estimate` with `[{componentId:"work_capacity", activityId, units}]` (the existing estimate shape accepts component and units). Reasons returned: `OK`, `PRICE_UNKNOWN`, `ALLOWANCE_REACHED`, `ITEM_CEILING`, `PERIOD_COST_CAP`, `LADDER_NOT_SATISFIED`, `SECOND_RETRY`, fenced. The last four are implemented here (they exist only in ADR text today).
2. `reserve` locks, **in this fixed order**, the allocation row then the period-cost row; checks `granted − reserved − settled ≥ weight` and `reserved_ceiling + ceiling ≤ cap`; writes the reservation (state RESERVED, `work_state` PREPARING) and increments both counters in one transaction; idempotent on the key.
3. PR performs the provider calls and reports each `tool_call_id`, `thread_id`, outcome to BP, which forwards them in `settle`.
4. `settle(actual_units)` clamps at the hold; actual cost per thread is written as cost events; the unused remainder is freed; overrun above the hold is a platform cost event with the allocation fenced (existing behaviour) and never charged to the owner.
5. `restore` appends a compensating entry (INV-12) and raises available units once; the settlement is untouched.
6. Uncertain outcome: units and ceiling stay committed (state UNCERTAIN) until reconcile settles or releases (INV-26). Late success after expiry goes to `offering_late_settlements`, counted once in the margin read model.

### 3.4 Ceilings
`weight × pwu_ceiling ≥ Σ(thread rate × max units)` is a configuration test (INV-04). Granted allowance = lesser of the D6 basis and the ceiling-derived sizing (EA M3). `cost_cap_paise` is derived from fee excluding GST × (1 − floor) with the floor read from `platform_config` (INV-06, INV-21); no code path reads an exception flag.

### 3.5 Top-up
Price = 25% of monthly hire (EA D7); contents are derived at purchase from the current ceiling, never stored as a table of quantities.

## 4. Capacity plan contract (P1.7)

Payload `waooaw.capacity-plan/v1` (JSON, schema-validated in PR, stored through the existing BP plan and decision store as a versioned artifact; no new store):
```
planId, version, supersedesVersion?, period{start,end}, pool{totalUnits,reserveUnits},
items[{activityId, competency, skillId, plannedUnits, objectiveRef, phase, rationale}],
bounds{reallocateWithoutApproval:0.25, onDemandReserve:0.20, experimentCap:0.15, vetoed[]}, evidenceRefs[], externalEffects[] , digest
```
Validation (INV-16): items + reserve ≤ pool; every skill declared and enabled; phase and consent gates satisfied; no vetoed activity; no skill states rupees or weights (INV-03); externalEffects empty or each with a pre-flight reference. Versioning: a revision is a new version; approval binds `(planId, version, digest)`. Delegated reallocation: ≤25% of pool between items without approval (configurable declaration parameter; corrected from 20% in revision 3, where 20% is the on-demand reserve), notified at the next check-in; >25% or any external effect requires approval. Corrected evidence after approval produces a new version (CT-P04). Owner text for the plan is plain language (INV-02).

## 5. Observation and learning

### 5.1 Observation facts (P4.1, P4.2)
Additive columns on `observation_facts` [PIE-evidence: PK `(observation_id, key, evidence_ref)`, no metric fields]:
`metric_id, unit, population, interval_start, interval_end, timezone, aggregation (SUM|LAST|DELTA|RATE), revision, supersedes_evidence_ref, collection_state (MEASURED|MEASURED_ZERO|UNKNOWN|PARTIAL), source_window`.
Rules: a correction is a successor row with a new `evidence_ref`; the aggregate reads the latest revision; a decreasing counter gives UNKNOWN delta; an unchanged counter gives MEASURED_ZERO; stopped pagination gives PARTIAL; freshness expiry makes a fact unusable for a claim; owner-stated counts carry provenance `OWNER` and are never summed with `OBSERVED`. Retention is unchanged (Google-derived ≤30 days).
Daily collection: a new scheduler activity type `observation_collect` on the existing queue, idempotency key `(relationship, source, window)`, switch-gated like `proactive_wake` (D5).

### 5.2 Ledger chain (P4.7)
```
predictions  ADD goal_id, work_item_id, population, window_start, window_end   (nullable, backfilled NULL for history)
reconciliations ADD supersedes_reconciliation_id uuid NULL, assessment_state text
   UNIQUE (prediction_id) WHERE supersedes_reconciliation_id IS NULL      -- one original
   UNIQUE (prediction_id, supersedes_reconciliation_id)                   -- no fork
```
Pairing (INV-23): metric, unit, work item and window must all match; otherwise the result is stored as unpaired with a closed mismatch code. Selection among candidate predictions is deterministic (`ORDER BY created_at, prediction_id`) with `FOR UPDATE SKIP LOCKED`. `AddResultAndReconcile` runs in one transaction; an identical replay ensures the reconciliation exists (repair-on-replay). A correction (higher result sequence, same key) appends a successor; the chain head is the active reconciliation; dependent lessons are flagged for review. Existing history is not rewritten (append-only triggers retained).

### 5.3 Applied lesson versus improvement (INV-24)
- `lesson_application` (new, append-only): proposal id, lesson ids, work item, written at proposal time; BP validates ids belong to the relationship (D4) and PR keeps `learnedFrom` ⊆ request.
- `improvement_assessment`: computed (IMPROVED, NO_CHANGE, WORSE, INCONCLUSIVE) from later independent outcomes against a baseline or comparator with the same metric, unit and window; a citation alone can never yield IMPROVED (CT-L06).

## 6. Creative production, media and campaigns

### 6.1 Media inspection record (P2.3)
Extends the scalar media proof: `{artifactDigest, checks:[exactText, format, dimensions, safety, rights], verdict:(PASS|FAIL|UNVERIFIED), reviewer:(RULE|VISION|HUMAN)}`. No vision review → `UNVERIFIED` and human review requested, never "quality pass" (EARLY-08). A failed exact-text check invalidates prior approval (EARLY-07). The scanner needs a hash-matching adapter that does not exist (G4); until then safety is `UNVERIFIED`.
### 6.2 Format rules (P3.4)
A data rules file `format-rules.v1.json` per channel (asset types, count, caption length); a new preflight sub-check before any provider call yields `FORMAT_UNSUPPORTED`, `ASSET_COUNT_UNSUPPORTED`, `CAPTION_TOO_LONG` → BLOCKED (CT-M01). Multi-asset: **recommendation (delegated):** the approval digest covers the whole ordered asset set; no per-asset approval (G6).
### 6.3 Experiments (CSA-4)
Controlled = pre-registered, equal exposure, tool-supported assignment (paid `CREATIVE_ROTATION`); organic comparisons are labelled exploratory.
### 6.4 Campaign lifecycle
A **derived projection** over `CAMPAIGN_BRIEF` and plan-node item states, not a new state machine (state spec §10).
### 6.5 Preparation versus execution (INV-25)
Preparation reserves capacity and yields a draft with status PREPARED. Execution additionally needs exact-digest approval, BP pre-flight, SandboxGuard lifted for the family and CE `REAL_WORK_EXECUTE_STEP` with a listed operation. The two are recorded separately (CT-X01..X03).

## 7. Continuity and essential communication (P6.9)

### 7.1 Essential-intent table
A data file `essential-intents.v1.json` consulted by `ConversationRouter` **before** model classification: intents `stop`, `pause`, `resume`, `terminate`, `approve`, `reject`, `status` with match rules per supported language and the BP action each calls. No inference, no allowance, no metering. Web controls (`LifecycleActions.tsx`, decision queue) remain inference-free; emergency stop goes to BP directly (C-001, 250 ms). Ambiguous input asks one deterministic clarification, never executes (fail safe).
### 7.2 Funded intelligent continuity
BP dispatch chooses the component: conversation envelope while funded; otherwise `continuity_turn`; otherwise a platform-composed notice with no inference. BP sets `engagementMode` (`ACTIVE_BOUNDED`, `CONTINUITY_BOUNDED`, `ESSENTIAL_ONLY`) in the existing envelope, which PR's `EngagementPolicy` honours (refines EA-D07). Tier never falls below AD-022's minimum and any fallback is disclosed (INV-10). Urgent requests escalate (CT-K03).
### 7.3 Owner vocabulary
New PHRASE rules: `PWU`, `work units`, `professional work unit`, `creative units`, `capacity units`, `tokens left`. The bare word "unit" is never banned; context fixtures (`FX-VOCAB`) cover "apartment unit", "unit price", "per unit cost" (CT-V02).

## 8. Lifecycle (P6.6)
Employment states exist (TrialActive, Active, Paused, StoppedEmergency, Terminated; `RenewalFailureSaga` day 7 suspension, day 14 termination) [PIE-evidence]. Add: transition table enforced in code, every transition a timestamped billing event, pause and terminate stop new cost-bearing production at once (CT-E02), credit never delayed (INV-22), suspension credit beyond 24 hours (CT-E03). Professional-definition lifecycle (DRAFT, PROPOSED, ADMITTED, ACTIVE, RETIRED) uses the existing admission mechanism; admission stays Founder-reserved.

## 9. Security, consent, retention
RLS on every new table; relationship isolation tests CT-S01; no new `EraseRelationshipAsync` caller (CT-S02, WC-226 R032); consent checked before approval and at dispatch (CT-S03); retention FD-21 pending counsel (G7). The `lesson_text` location is recorded as D1.

## 10. Customer experience and observability
Owner sees: the plan in plain words, what was prepared, what needs a decision, what it cost in plain terms, evidence of each result. Operator sees: turn trace (`waooaw.turn-record/v1` via `ProfessionalTurnTraceService`), cost events, reservation states, uncertain queue, plan versions. Metrics: reservation refusals by reason, uncertain age, late settlements, fenced allocations, collection freshness. Alerts: uncertain older than the expiry window; any margin floor breach attempt.

## 11. LLM independence and qualification
Portable: skills, layers, expertise, schemas, rubric, fixtures. Compiled per model: working prompts and examples (ADR-073). Qualification thresholds: CT-Q01, CT-Q02, CT-Q03. Retrieval of expertise follows the existing skill-expertise mechanism (consult only declared statuses; advice only). No claim of intelligence qualification until WC-228 A12, A3, B8, C7 and expertise review close.

## 12. Per-story migration, rollout and rollback

| Story group | Migration | Flag (default off) | Rollback | Gate |
|---|---|---|---|---|
| P6.8 spike | additive columns, three tables | `wc229_pooled_capacity` | disable flag; additive tables left in place | CT-C01..C09 |
| P6.1 pooled reserve | package body with `work_capacity` | same | revert package to prior version; allocations unaffected | spike pass |
| P1.7 plan | none (artifact type) | `wc229_capacity_plan` | disable; plans remain readable | CT-P01..P05 |
| P6.9 essential/continuity | intent file, vocabulary rules | `wc229_essential_intents` | remove file entries; web controls remain | CT-K01..K04, V01, V02 |
| P4.7 ledger | additive columns, two partial indexes | `wc229_ledger_chain` | indexes dropped; chain rows retained, ignored | CT-L01..L07 |
| P4.1/P4.2 observation | additive columns, scheduler activity | `wc229_observation_daily` | stop activity type | CT-O01..O04 |
| P3.4 format | rules file, preflight sub-check | `wc229_format_rules` | remove sub-check | CT-M01 |
| P2.x creative | inspection record | per skill declaration | disable declaration | CT-M02 |
| P6.6 lifecycle | transition table | `wc229_lifecycle_table` | revert to existing saga | CT-E01..E03 |
| P6.5 security | RLS on new tables | n/a (always on) | n/a | CT-S01..S03 |
| P6.10 qualification | none | n/a | n/a | CT-Q01..Q03 |

Rollback never lifts a margin or consent control: a rollback disables new behaviour and falls back to the stricter existing path; it cannot grant capacity or bypass the period cap (R2-03). All production data migration needs a Founder-authorised deployment; nothing here is executed.

## 13. Exact specification and contract amendments for PIE integration

| Target | Amendment |
|---|---|
| Spec T12 | add §5.1 metric columns and the four collection states; replace "keyed by metric" with the pairing rule INV-23 |
| Spec T13 | add §6 media inspection and format rules |
| Spec T16 | state `work_capacity` and duty components, step identity, cost events, period cap, restore; owner never sees PWU; remove exception language |
| Spec T17 | reference INV-08, INV-09, INV-17..INV-26 and the CSA test ids |
| Spec T20 | replace thresholds with R2-06 and R2-07 rules; label UNQUALIFIED_PREDECESSOR |
| Contract P6.8 | make the spike the first story with exit criteria CT-C01..C09 |
| Contract P4.7 | scope the chain, single-transaction method, repair-on-replay, `lesson_application`, `improvement_assessment` |
| Contract P6.9 | add the intent table and the phrase-based vocabulary rules |
| Ledger | bind each story to the fixtures and mechanisms in `registers/csa-acceptance-traceability.csv` |
Contract text edits require recomputing the contract digest in `WC-229-requirements.yaml` and regenerating registers; the CSA **proposes** these amendments and the PIE integrates them in the next pass, so the contract digest is unchanged in this commit.
