# WC-229 / WC-230 / WC-231 completion dashboard (69 stories)

Baseline bdefb77f4; progress log in section 0 (2026-12-28). Source of truth: `registers/story-implementation-status.csv` (status words are the closed set in
`wc229_strategic_plan.py`), `registers/outstanding-acceptance-obligations.csv` and `registers/dependency-and-gate-register.csv`. Nothing below is a competency
claim: **no story is qualified**. "Unit verified" means deterministic Docker tests pass; judged professional quality needs the gated paid qualification (G-17, G-26, G-27).

Effort figures are **UNAPPROVED engineer-day estimates** (one engineer, Docker only, including tests, gates and register upkeep); they carry no commitment and will be
replaced by measured burn.

## 00. Execution mode (Founder direction 2026-12-28): implementation first, verification consolidated

Implementation completeness and verification completeness are tracked separately and the dashboard statistics below are not pursued during implementation. Since this direction no test, regression or quality-gate suite has been executed (one compile of the Business Platform with warnings as errors, which passed, is the only check). Code and tests authored in this phase and **not yet executed** (latest batches add: platform-suspension reporting route with role checks, voiding, reporter and scope audit; media targets and dormant-capability disclosure data; billing switches declared; earlier batch: version-pin stamping and reapproval gate, person facts, allowance grant, shared cost, top-up lot persistence, publication stop at pause or termination, platform suspension credit read, competitive record wiring, ACCOUNT_HEALTH continuity declaration; two Business Platform compiles passed with warnings as errors, Python and web additions not yet compiled): customer escalation controls (portal action, documented WhatsApp control word, floor alert, web component), hire-ended notice, refund processing cost record, lesson assertions (record, relate, serve, export), plus the notice v2 wording.

| Track | Remaining effort (my unapproved estimate, engineer-days) |
|---|---|
| Productive implementation of dependency-cleared work still open: per-skill pin wiring is out of scope; remaining class-B items are the skill-side reads of the eligible-audience count (needs owner-facing catalogue strings), further structured observation producers beyond rating and review count, the late-settlement application to funded earmarks (needs G-31 unit statement), and the web and BP call sites that pass `TopUpFunding` and lot units (blocked on G-31). Everything else dependency-cleared is built | about 4 |
| Consolidated verification (all suites, quality gates, real-PostgreSQL scripts including the top-up cap, funding and shared-cost tests that need new harness fixtures, web gate, process-control refresh, BP compile of provenance and observation changes) | about 5 |
| Defect correction from consolidated verification (three real defects in about twenty earlier runs; the deferred batch has grown, so allow for roughly twelve) | about 9 |
| Total | about 18 (productive about 4, verification about 5, defect correction about 9; all provisional) |

## 00a. Batch of 28 Dec (afternoon), IMPLEMENTED_UNVERIFIED
P6.4 option A (artifact provenance, sealed, with a governed required-from moment); G-30 top-up earmark by period with reserve, settle, release and held-step retry (flag off) and the held-steps view; split of unresolved exposure from the cross-period conflict (G-31); shared cost by actual usage; structured observation records from the place read; reconciliation corrections (P1.1, P1.2, P1.9 were already wired); new gates G-31 and G-32. No test was run.

## 0. Progress since the baseline (bdefb77f4)

| Milestone | Stories moved | Effort re-estimate |
|---|---|---|
| WC-230 lifecycle commands run by the production service on real PostgreSQL; a real defect found and fixed (the skill-removal credit wrote the stale period row back over the package switch, undoing the package change) | WC230-S01, S03, S04: IMPLEMENTED_UNVERIFIED to IMPLEMENTED_UNIT_VERIFIED | Baseline 64 days. Done about 2 days (the planned S01/S03/S04 runs). Remaining about 62. The finding adds a standing rule: every lifecycle command needs a real-PostgreSQL run before it is called verified, which raises the estimate of the not-yet-run WC-230 S05, S06 and S10 work by about 1 day |
| Rollback fence and suspension recording on real PostgreSQL: fence marks and election in the real append-only table; `PlatformSuspensionStore` records suspension events idempotently and the credit due is read from them (nothing issued: counsel gate) | WC230-S10 to IMPLEMENTED_UNIT_VERIFIED; WC230-S06 stays partial (issuing the credit is gated) | Done about 2.5 days (S10 1, S06 call-site recording 1.5). Remaining about 54 |
| WC-231 evidence export service (all evidence kinds, one relationship, erased shown as erased) verified on real PostgreSQL; S06 and S09 statuses corrected to what the tests already prove | WC231-S05, S06, S09: PARTIAL_UNVERIFIED to PARTIAL_UNIT_VERIFIED | Done about 2 days (export). S05 remainder: the owner-authorised route, about 1 day. S06 remainder: the request route plus G-28 text erasure, about 2 days. Remaining about 53 |
| Owner-authorised export and one-lesson erasure routes (default off, participant-only, OpenAPI with 403, full BP suite 7679 pass) | WC231-S05 to IMPLEMENTED_UNIT_VERIFIED; S06 stays partial (G-28 proposal text) | Done about 3 days (S05 route 1, S06 route 2). Remaining about 50 |
| Continuity carried end to end: BP reserves from the continuity component only after the conversation allowance fails and marks the reservation (hash-preserving), PR reads and records the mode and admits only declared essential capabilities; full BP suite 7682 pass, runtime 2821, DMA 1702 | none (P6.9 stays partial) | Done about 3 days of the 8 estimated for P6.9. P6.9 remainder re-estimated at 4 days (billing continuity component and real-PostgreSQL run 1.5, declare essential capabilities 0.5, notice and urgent path 1.5, tier and brevity 0.5). Remaining about 47 |
| Continuity component served on real PostgreSQL (CT-K02 core): with the conversation allocation spent the continuity component answers, the customer allocation is untouched, each cost is its own ledger row, and the shared period cap still binds it; P6.1 cap property test and P6.2 purchased-quantity test | P6.1 and P6.2: NOT_STARTED to PARTIAL_UNIT_VERIFIED; P6.9 stays partial | Done about 3 days (P6.9 1.5, P6.1 1, P6.2 0.5). P6.1 remainder 2 (shared cost once, grant writer), P6.2 remainder 1.5, P6.9 remainder 2.5. Remaining about 44 |
| Paused relationships now hold new production, scheduling and publishing (a real gap: only emergency stop and termination were held); full BP suite 7683 pass | P6.6: NOT_STARTED to PARTIAL_UNIT_VERIFIED | Done about 2 days of 5. P6.6 remainder 2 (termination behaviour for scheduled items and the owner notice, DMA-level lifecycle tests). Remaining about 42 |
| CT-K03 notice built as a reusable platform communication (closed catalogue, SYSTEM authorship, existing outbound contribution, once a day, no inference or capacity use); BP now reads the billing denial word so an outage is never told as spent; full BP suite 7693 pass | none (P6.9 stays partial) | Done about 1.5 days. P6.9 remainder 1 (essential-capability declaration, urgent escalation design and path, full-path exhaustion test). Remaining about 40.5 |
| Continuity admission made governed (see P6.9) | none | none |

Infrastructure verification is not professional qualification: these moves are deterministic, billing and lifecycle correctness only.

## 1. Headline

| Status (69 stories) | Count |
|---|---|
| IMPLEMENTED_UNIT_VERIFIED (WC-231 core and S05; WC-230 S01, S03, S04, S10) | 13 |
| IMPLEMENTED_UNVERIFIED | 0 |
| PARTIAL_UNIT_VERIFIED | 40 |
| PARTIAL_UNVERIFIED (P6.11, WC230-S02) | 2 |
| SPIKE_PASSED (P6.8, on real PostgreSQL) | 1 |
| NOT_STARTED (9 are engineering; P0.1 to P0.4 are governance rows) | 13 |

| Remaining work | Engineer-days (estimate) |
|---|---|
| Engineering the authorisation already covers (section 3) | about 40 (baseline 58; see section 0) |
| Consolidated verification, PR evidence, author review (section 5) | about 6 |
| External qualification and activation gates (section 4) | not engineering; cannot be burned down by this programme |

## 2. Per-story view

Legend: E = engineering still open and authorised; G = blocked by an external gate (ids from the gate register); Q = judged qualification (paid, unauthorised).

### Phase 0, governance
| Story | Status | Open |
|---|---|---|
| P0.1, P0.2 | Closed by generated registers (`--check` passes) | none |
| P0.3 | NOT_STARTED | G-15 independent reviewers and sealed set |
| P0.4 | NOT_STARTED | G-23 pillar ratification, remaining decision closure (Founder) |

### Phase 1, understanding and expertise
| Story | Status | Open |
|---|---|---|
| P1.1 diagnosis | PARTIAL_UNIT_VERIFIED | E 1d: serve live figures to the engine; Q |
| P1.2 consented audience | PARTIAL_UNIT_VERIFIED | E 1d: consent-source binding at dispatch; G-22 |
| P1.3 market view | PARTIAL_UNIT_VERIFIED | E 1d: skill wiring of source fidelity; Q interpretation and commercial judgement |
| P1.4 economics envelope | PARTIAL_UNIT_VERIFIED | E 1d; G-06, G-07 thread catalogue |
| P1.5 presence audit, P1.6 brand and claims | PARTIAL_UNIT_VERIFIED | Q for semantic quality; E 0.5d each |
| P1.7 inventory, P1.8 composition and recovery | PARTIAL_UNIT_VERIFIED | E 1d each: remaining dependency-cleared capability wiring |
| P1.9 expertise assets, communication | PARTIAL_UNIT_VERIFIED | E 2d: expertise applicability inside live reasoning; G-14 sourcing |

### Phase 2, creative
| Story | Status | Open |
|---|---|---|
| P2.1 calendar, P2.5 creative intelligence | PARTIAL_UNIT_VERIFIED | Q; E 1d |
| P2.2 copy and screenplay digest binding | NOT_STARTED | E 1d: bind to the existing approval digest (P3.1 mechanism) |
| P2.3 image production and inspection | PARTIAL_UNIT_VERIFIED | G: a real text reader (procurement); E 0 |
| P2.4 video vendor deferral | NOT_STARTED | E 0.5d: disclosure of dormant capability; G-19 |
| P2.6 multimedia phases | NOT_STARTED | E 1d: states, costing, no entitlement sold for absent capability; G-19 |

### Phase 3, publication and campaigns
| Story | Status | Open |
|---|---|---|
| P3.1 to P3.5 | PARTIAL_UNIT_VERIFIED | E 3d together (live-figure and format-definition wiring); G-20 sandbox lift, G-22 for live publication |

### Phase 4, observation and learning
| Story | Status | Open |
|---|---|---|
| P4.1 to P4.5 | PARTIAL_UNIT_VERIFIED | E 2d together; Q |
| P4.6 persistent learning, P4.7 closed loop | PARTIAL_UNIT_VERIFIED | E 4d: BP must serve lesson kind, validity, contradiction, causal basis, context and execution reference before effective persistent learning is claimed; thresholds UNAPPROVED; Q |

### Phase 5, professional skills
| Story | Status | Open |
|---|---|---|
| P5.1 search, website, conversion | PARTIAL_UNIT_VERIFIED (structural only) | Q differentiation |
| P5.2 lead, reputation, referral, booking | PARTIAL_UNIT_VERIFIED | E 2d: person-facts (identity, contactability, consent); G-28 rationale erasure; Q evidence fidelity |
| P5.3 offer advice, P5.4 paid media design | PARTIAL_UNIT_VERIFIED | Q; E 0.5d each |
| P5.5 rights, accessibility, localisation | PARTIAL_UNIT_VERIFIED (claims data-verified; accessibility and localisation structural) | E 1d: layout readability; the reasoner instruction to emit `localisation` needs the gated layer route; Q for language, meaning, alt-text quality |

### Phase 6, platform, commercial and customer
| Story | Status | Open |
|---|---|---|
| P6.1 cost attribution and margin floor | PARTIAL_UNIT_VERIFIED | E 2d: shared (infrastructure) cost counted once, allowance-grant writer; G-06, G-07, G-13 |
| P6.2 entitlement preservation | PARTIAL_UNIT_VERIFIED | E 1.5d: lifecycle permission preservation; quality-gated cheaper routes are Q |
| P6.3 qualification across businesses | NOT_STARTED | Q: G-15, G-17, G-26, G-27. Simulated evidence only (closure simulation, 17 dossiers) |
| P6.4 versions, migration, rollback | NOT_STARTED | E 4d |
| P6.5 security, consent, provenance | PARTIAL_UNIT_VERIFIED | E 1d |
| P6.6 employment lifecycle (DMA behaviour) | PARTIAL_UNIT_VERIFIED | E 2d: termination handling of scheduled items, owner notice; CT-E03 credit issuance counsel-gated |
| P6.7 commercial lifecycle, tax, cost attribution | PARTIAL_UNIT_VERIFIED | E 4d: uncertain-charge exposure, shared cost once, revenue basis net of discount and credit notes, non-coupon price floors; G-25 tax adviser |
| P6.8 packages and feasibility spike | SPIKE_PASSED | none (real PostgreSQL) |
| P6.9 customer experience, essential comms, continuity | PARTIAL_UNIT_VERIFIED | E 1d plus observability views: essential capability declaration, urgent escalation (design decision first), full LifecycleService exhaustion test (CT-K01) |
| P6.10 qualification depth and configuration | NOT_STARTED | E 3d: fix the evaluation configuration; the runs are G-15, G-17, G-26, G-27 |
| P6.11 pooled capacity, top-ups, pacing | PARTIAL_UNVERIFIED | E 5d: WBE and PR reserve-and-settle integration beyond the cap |

### WC-230, employment lifecycle
| Story | Status | Open |
|---|---|---|
| S01, S03, S04 | IMPLEMENTED_UNIT_VERIFIED (real PostgreSQL) | none |
| S02 election | PARTIAL_UNVERIFIED | G-10 counsel; E 0 |
| S05 top-up lots | PARTIAL_UNIT_VERIFIED | E 2d: lot persistence and callers; GST credit waits on G-25 |
| S06 suspension credit | PARTIAL_UNIT_VERIFIED | Recording and reading done; issuing the credit is G-10 and S07 gated; E 0 |
| S07 credit note | NOT_STARTED | E 3d (non-tax part); G-25 |
| S08 migration | PARTIAL_UNIT_VERIFIED | G-10 (notice and election) |
| S09 published policy | NOT_STARTED | G-10 counsel advice and Founder approval; no engineering |
| S10 rollback fence | IMPLEMENTED_UNIT_VERIFIED (real PostgreSQL) | none |

### WC-231, learning ledger
| Story | Status | Open |
|---|---|---|
| S01 to S04, S07, S08, S10, S12 | IMPLEMENTED_UNIT_VERIFIED | none beyond consolidated re-run |
| S05 export | IMPLEMENTED_UNIT_VERIFIED | none (activation gated) |
| S06 selective erasure | PARTIAL_UNIT_VERIFIED | G-28 covers operation-item and proposal text (Founder decision on route); E 0 for lessons |
| S09 obligations | PARTIAL_UNIT_VERIFIED | E 1d: owner-facing detail screen |
| S11 regression and rollback | NOT_STARTED | E 1d: existing WC-213 suites, rollback never deletes evidence |

## 3. Engineering burn-down (authorised, dependency-cleared first)

| Order | Block | Stories | Est. days |
|---|---|---|---|
| 1 | Continuity and essential controls (selector and envelope done): continuity component, declaration, notice, full-path exhaustion test | P6.9 | 4 |
| 2 | Capacity and cost: reserve-and-settle integration, margin floor, entitlement preservation, tax-neutral attribution | P6.1, P6.2, P6.7, P6.11 | 16 |
| 3 | Lifecycle: WC-230 call sites, credit note, top-up lots, PostgreSQL runs, DMA lifecycle behaviour, versions and rollback | WC230 S01, S03, S04, S05, S06, S07, S10; P6.4, P6.6; WC231-S11 | 20 |
| 4 | Learning and erasure: serve lesson metadata, selective erasure, export, obligations | P4.6, P4.7, WC231 S05, S06, S09 | 10 |
| 5 | DMA competency closure: live-figure wiring, expertise in reasoning, creative digest binding, disclosure, person-facts | P1.x, P2.2, P2.4, P2.6, P3.x, P5.2 | about 12 (overlaps the rows above in shared code) |
| | Total at baseline (de-duplicated estimate; current remainder in section 0) | | about 58 |

## 4. External gates, not engineering

| Gate | What it blocks | Owner |
|---|---|---|
| G-10 counsel, G-25 tax adviser | Election and notice text, refund tax treatment, credit-note tax, published Refund Policy | Founder |
| G-06, G-07, G-11, G-12, G-13 thread catalogue, package approval, Billing Profile | Prices, sale, admission | Founder |
| G-14 expertise sourcing, G-15 reviewers, G-16 pilot owner, G-17 evaluation spend, G-18, G-26, G-27 | Every judged qualification (including all items marked Q) | Founder and reviewers |
| G-19 vendor, G-20 sandbox lift, G-21 deployment, G-22 admission and activation | Media, live publication, any environment change, customer availability | Founder |
| G-28 erasure coverage | Production activation of lead qualification and any customer-owned proposal text | Founder and PIE |

## 5. Closure steps once section 3 is done
1. Full consolidated Docker programme (runtime, DMA, evaluation, billing, BP, web, real-PostgreSQL scripts) and all quality gates; trust-layer baseline unchanged (4 pre-existing errors on `main`).
2. Consolidated author review and register regeneration.
3. One PR preparation (`prepare_pr_body.sh`), draft only. No merge, deployment, paid inference or activation.


## Consolidated acceptance must cover (Founder direction 2026-12-28)
Publication stop-at-dispatch correction: queued publication, advertising dispatch (SpendMonitor, SafeDirectionPause), retries, and pause and resume behaviour. Platform-suspension reporting: system and manual roles, refusal of authentication without role, voiding, idempotency, no duplicate credit obligation. Not executed during implementation.


## Reconciliation
The 69-story reconciliation against the registers is in `wc229-implementation-reconciliation.md` (classes A complete with verification deferred, B incomplete wiring, C gated, Q judged). Remaining class B productive implementation is listed there.
