# WC-229 institutional and Founder decision packages

**Prepared by:** Platform IT Expert (Office 10), revision 2, in response to the Founder direction of 2026-12-27 (section 4) and the independent review F01 to F40.
**Status of institutional answers:** **none received.** No answer from the Enterprise Architect, the Chief Solution Architect or the Chief Business Architect is simulated or assumed in this file or anywhere in the contract. Where the author could settle a question from repository evidence the package says so and asks the office only to confirm or overrule. Every other item is a request that blocks only what it names.
**Authority:** preparation only. Nothing here authorises implementation, paid evaluation, deployment, publication, admission or activation.

## How to answer

One reply per item: (1) decision, (2) evidence read, (3) contract or specification section that must change, (4) residual risk, (5) whether it blocks implementation. Specification references are Part II of `architecture/reference/components/dma-professional-competency-wc229-specification.md` (T1 to T21).

## A. Enterprise Architect (Office 04)

| # | Item | Author evidence (R) and position | Decision requested | Blocks |
|---|---|---|---|---|
| EA-1 | Ownership of daily collection cadence, metric identity and aggregation | Observation framework and source rules live in PR (`observation/registry.py`, `cache.py`, `observation-source-rules.v1.json`); the ledger is BP (ADR-068); DMA owns interpretation. **Position:** collection cadence, metric record and aggregation are reusable PR and BP mechanisms; the DMA metric dictionary and interpretation stay DMA (WC229-R033) | Confirm or place differently | P4.1, P4.2 |
| EA-2 | New proposal kinds or payload types for the economics envelope, experiment brief and review reports | **Answered by evidence:** ADR-071 section A.1 states a new payload type for an existing behaviour needs no new kind; 145 payload schemas exist, including `CREATIVE_ROTATION`, `PREDICTION_RANGE`, `STOP_RECOMMENDATION`, `SCALE_RECOMMENDATION`, `LEDGER_LESSON`, `PERFORMANCE_REPORT_DIGEST`, `MONTHLY_DIGEST`, `QUARTERLY_REVIEW_DIGEST`. **Determination:** new deliverables are DMA payload types; no ADR-071 amendment is needed unless a new platform behaviour appears | Confirm only | none |
| EA-3 | Lesson applicability, confidence, measurement scope, supersession | `LedgerStores.cs` persists skill, text, hypothesis, outcome, reconciliation id, timestamp only; `learning.py` has no contradicted-lesson filter. **Position:** optional, read-compatible, default-null fields on the lesson record, applied only by P4.7, plus an applied-lesson id list on proposals | Approve the minimal extension or choose another route | P4.7 field part |
| EA-4 | Placement of cost attribution and margin enforcement | `employed_spend.py` (hold and settle in turn), `credit_guard.py` (estimate ladder), `margin_watch.py` (recipe floor daily), C-043, C-089, ADR-066. **Position:** WBE owns a per-hire per-period cost-event aggregation over existing holds and settlements; ENFORCE is the only production mode; no report-only for cost-bearing capabilities (T15, T16.4) | Confirm placement, no new service, relation to CE spend ceiling | P6.7, P6.8 |
| EA-5 | Video, avatar, voice media class and publication of video | AIR media has one image vendor; job kinds and label policy already name clip, avatar and voice; billing catalogue rows exist; no adapter. **Position:** phase 2 (video, voice) and phase 3 (avatar) specified in T9 | Scope of ADR-061, ADR-063, ADR-069 addenda; whether a vendor class can be added without a new ADR | P2.6 build (not the specification) |
| EA-6 | Competency lens and skill lifecycle | **Answered by evidence:** R034 rewritten; no freeze; changes go through ADR-064 admission and ADR-071 vocabulary (T2) | Confirm the admission route for add, consolidate, replace, retire | none |
| EA-7 | Mandate routing for package and margin records | Routed to the Chief Business Architect (section C) | Confirm routing | none |
| EA-8 | Architectural pillars | **No document listing pillars exists** in the repository; conformance is stated against `knowledge/design-principles.md`, the AI-Native Standard, the six cores and ratified claims (T18) | Supply the pillar set if one exists | P0.4 matrix |
| EA-9 | ADR-069 addenda for new executor operations | Publication source supports Instagram image and Facebook text only; carousel, reels, Google Business Profile posts and replies, email, WhatsApp executors are not implemented (T10) | Which operations need an addendum and in what order | P3.4 beyond validation |

## B. Chief Solution Architect (Office 05)

| # | Item | Author work done (R) | Decision or completion requested | Blocks |
|---|---|---|---|---|
| CSA-1 | Bindings | **Done by the author:** `registers/skill-binding-register.csv` (41 skills with manifest version, proposal kind and payload type with schema digest, prerequisites, source module, prompt layer, expertise entry, employed declaration, tests). Identifier-level, not behaviour-level | Confirm; resolve the flagged gaps (7 skills without a prompt layer; test-to-behaviour binding) | P0.1, P0.4 |
| CSA-2 | States, failures, idempotency | Campaign states (T11), lifecycle states (T14), cost events keyed by tool-call id (T15), recovery rule (T7), existing receipt replay (`PublicationService.cs`) | Complete transition tables and retry rules for P3.2, P4.1, P4.2, P6.6 | P3.2, P4.1 |
| CSA-3 | Data contracts | Metric record fields proposed in T12 (source, unit, population, numerator, denominator, interval, zone, freshness, revision, aggregation); missing-data representation | Fix the schema; map each shared-contract field to existing planner, proposal, ledger and spend schemas (note: `observationPlan`, `payloadDigest` and `timeZone` field names were not found in the contracts read) | P4.2 |
| CSA-4 | Experiment feasibility | Existing `CREATIVE_ROTATION` (paid creatives), `PREDICTION_RANGE`, `STOP_RECOMMENDATION`, `SCALE_RECOMMENDATION`; no organic assignment tooling | What counts as controlled versus exploratory with current tooling | P4.5 |
| CSA-5 | Migration and rollback per story | Deployment order and rollback principles in T17 and specification section 8 | Per-story commands, owners, gates | P6.9 |
| CSA-6 | Cost attribution path | T15 event taxonomy; exactly-once rule | Where reservation, settlement and uncertain references flow | P6.7 |
| CSA-7 | Implementation-readiness test | The author's own readiness checks are in the simulation (structure, bindings, cap, ladder), not a substitute | Declare whether P1.7 and P6.1 can start without invention; list gaps | all |
| CSA-8 | Security and consent data flow | T17 table (data, owner core, isolation, retention, test) | Confirm; retention schedule needs the Founder and counsel | P6.5 |

## C. Chief Business Architect (Office 03)

> **Answered 2026-12-27:** see `wc229-cba-institutional-response.md` (decisions CBA-D01 to D12, recommended Founder decisions FD-16 to FD-19, exact amendments). It is an office recommendation, not Founder approval, and nothing is applied. The table below is the original request and is kept for traceability.

Authority found in the repository: the DMA billing profile and bundle definitions (`architecture/reference/billing/`), Authority INST-003, C-088 to C-091.

| # | Item | Author evidence and proposal | Decision requested |
|---|---|---|---|
| CBA-1 | Target package schedule | T16.1 (entitlements per tier, phases) and T16.2 (workload cost: INR 1,044.88, 1,840.86 and 3,376.43 against caps INR 1,694.91, 3,389.83 and 6,779.66; break-even cost factors 1.82, 2.04, 2.20). The repository holds only one DRAFT illustrative Starter at INR 2,000, below the Founder range, pricing the unavailable `AD_BOOST`; no Runner or Winner | Define or amend packages, entitlements and customer promises; reconcile the historical prices (825/1,297/3,303; 1,499/2,499/3,999; 999; about 2,000) |
| CBA-2 | Entitlement versus capability | Reels, avatar and voice are promised in `dma-bundle-definitions.md` but no vendor exists | Which promises are removed, deferred or kept pending the vendor decision (FD-6) |
| CBA-3 | Margin revenue basis | T15 proposal: taxable value net of coupon discount and credit notes for the period; cap recomputed at each credit note | Rule the basis and the treatment of refunds and coupons |
| CBA-4 | Remedy for owed entitlements | T16.3 ladder; default hold, carry, alert | Choose the authorised remedies and whether they are disclosed at purchase |
| CBA-5 | Failed-payment and suspension rules | T14: generation limit during grace (proposal D) and suspension charge rule | Set both |
| CBA-6 | Billing profile amendment | The Founder decisions (fee range, GST-inclusive, 60 percent floor, optimise across skills) are not in the repository | Amend the DMA billing profile; prepare the C-089 Procurement Ledger entry and Pricing Console versions for Founder authorisation |

## D. Founder

**Already made, needing formal record (not re-asked):** hire fee range and GST-inclusive fee inside marketing expenditure; 60 percent minimum margin on GST-exclusive revenue; optimise across skills within package and authority (records: Pricing Console versions with evidence ids; C-089 Procurement Ledger entry; billing profile amendment).

**New decisions:**

| ID | Decision | Needed before |
|---|---|---|
| FD-1 | Confirm WC-229 numbering and approve the ROADMAP deviation in writing | any increment |
| FD-2 | Disposition of residual research gaps and the 13 unbound cases | implementation |
| FD-4 | Authorise a read-only read-back of configured packages, tax rate, rates and measured cost | P0.2 |
| FD-5, FD-12 | Reconcile entitlements and approve, amend or reject the target packages (with the Chief Business Architect) | P6.8 |
| FD-6 | Video, voice and avatar vendors, or remove the promises | P2.6 build |
| FD-7 | Name independent reviewers and approve the sealed set | P0.3, P1.9 |
| FD-8 | Admitted models and per-stage ceilings (minimal INR 8,491.20; recommended INR 14,265.60; assumptions) | any paid run |
| FD-9 | Sandbox lift, publication, deployment, activation (none requested) | each, separately |
| FD-10 | Order against WC-228 open obligations and release gates (T20.5) | P6.3, P6.10 |
| FD-11 | Remedy for an owed entitlement | P6.8 |
| FD-13 | Retention and erasure schedule (with counsel) | P6.5 |
| FD-14 | Owner-facing latency threshold; expertise-asset review cadence | P6.10, P1.9 |
| FD-15 | Pilot owner for evidence level L-C | commercial improvement claim |

## E. Genuine remaining blockers to implementation readiness

1. Actual EA answers to EA-1, EA-3, EA-4, EA-5, EA-8, EA-9 (EA-2, EA-6, EA-7 settled or routed).
2. Actual CSA answers to CSA-2 to CSA-8 and confirmation of CSA-1.
3. Chief Business Architect decisions CBA-1 to CBA-6, and the read-back (FD-4).
4. Founder decisions above, in particular FD-1, FD-2, FD-5, FD-6, FD-7, FD-8, FD-10, FD-11 and FD-12.
5. WC-228 predecessor obligations (A12, A3, B8, C7, expertise review) for any qualification claim (not for deterministic stories).
6. The research author's mapping of AC001 to AC013.

Implementation readiness remains **NOT MET** until items 1 to 4 are answered. The author has completed everything within the Platform IT Expert mandate that does not depend on them.
