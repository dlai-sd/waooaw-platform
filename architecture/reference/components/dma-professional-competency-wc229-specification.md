# WC-229 specification: DMA professional competency upgrade

Controls where `work-contracts/WC-229-dma-professional-competency-upgrade.md` is silent on detail. It is a preparation specification: **nothing here is built, approved, admitted or activated.** Where it conflicts with the contract, the contract and its ledger control.

Baseline: `origin/main` `eef75e34d4dc2cea5f1fbbff3dc0cf18824b6bd6`. Research: DMA-PIT-Handover-v69 (revision 69 cover, instructions and the v68 registers).

## 1. Method and limits

Evidence classes used below: **R** repository fact read at the baseline; **S** research statement taken from the bundle; **A** assumption. Reference checks and authored cases in the bundle are not runtime evidence. The v69 decision-gate fixtures exercise a research function, not DMA, BP or WBE code. No independent domain validation exists for any competency. No model, provider or billing service was called to prepare this document.

## 2. Reconciliation evidence

| # | Fact | Class | Where |
|---|---|---|---|
| 2.1 | `origin/main` is `eef75e34d`; PR #766 (`35bcb725e`) merged WC-228; PR #765 closed unmerged; PR #767 only changes CI parity | R | `git log`, `gh pr list` |
| 2.2 | WC-228 closure status: A12 NOT MET; A3 enforce mode, C7, B8 open; six expertise assets `DRAFT_NOT_REVIEWED`; numerical guard advisory only; nothing published or applied on Demo. The file still says the PR is "not yet opened" | R | `validation/evidence/wave1/wc228-closure-status.md` |
| 2.3 | 41 admitted skills, skill-blocks 1.0.0; employed capabilities declare one capability (`CONTENT_CALENDAR`) and are off unless `intelligence.employedCapabilities` is `on` | R | `src/digital-marketing-agent/contracts/skill-blocks.v1.json`, `employed-capabilities.v1.json` |
| 2.4 | Employment manifest 1.4.0: 3 supported goal types, 7 work-item types, 2 operating-cycle types, components with `AD_BOOST` `UNAVAILABLE` | R | `employment-interface-manifest.v1.json` |
| 2.5 | Performance report horizons `WEEKLY` 7 and `MONTHLY` 28 days; quarterly review is a separate skill `QUARTERLY_STRATEGY_REVIEW` | R | `digital_marketing/skill_performance_report.py:74`, `skill_quarterly_review.py` |
| 2.6 | Lessons come from `ledger.read` only when independently derived; the improvement ledger is a BP aggregate (ADR-068); a proposal may cite only ids that were in its request | R | `professional-runtime/intelligence/learning.py`, `Services/Ledger/` |
| 2.7 | Publication guard reads `PublishSandboxOnly` and `SandboxAccountIds`; every other family reads `Sandbox:Allow<Family>` and treats an unreadable list as on | R | `Services/Publication/SandboxGuard.cs` |
| 2.8 | AIR media vendors: `gemini_image` and `fake`. Screenplay and storyboard skills write text only. Content scanner is a gate (ADR-061) | R | `src/ai-runtime/media/vendors`, `skill_screenplay.py` |
| 2.9 | Package engine: half-up `base_price_paise(price, gst)`; `minimum_compliant_base_paise(cost, margin)`; `margin_on_revenue_pct`. `margin_watch` recomputes recipe cost floors daily and after rate changes; it does not read measured monthly cost per hire | R | `src/billing-engine/markup/package_engine.py`, `pricing/margin_watch.py` |
| 2.10 | One package in source: DRAFT Starter, INR 2,000 incl. GST, `ILLUSTRATIVE_NOT_FOR_SALE`, components include `AD_BOOST`; no Runner or Winner row. Production values are entered through the Pricing Console and are not in the repository | R | `infrastructure/postgres/init/99zzzzzzzz-wc136-11-demo-pricing-baseline.sql` |
| 2.11 | Historical price statements conflict (825/1,297/3,303; 1,499/2,499/3,999; 999; about 2,000) and bundle text promises Kling reels, avatar minutes and voice | R | `dma-bundle-definitions.md`, `strategy/WAOOAW-ENTERPRISE-PRODUCT-MATURITY-ASSESSMENT-2026-12-22.md` V-2 |
| 2.12 | C-089: the minimum margin is a Founder Action recorded in the Procurement Ledger; no 60 percent record was found in the repository | R | `knowledge/claims/C-089.md` |
| 2.13 | Six repository dossiers (salon, dental, restaurant, manufacturer, retailer, WAOOAW) correspond to research B01 to B06; B07 to B20 have no fixture | R, S | `tests/fixtures/professional-evaluation/wave1/dossiers.v1.json` |
| 2.14 | Closed proposal vocabulary: 18 kinds plus payload types and stable skill identifiers (ADR-071) | R | `adr/ADR-INDEX.md` row 071 |
| 2.15 | Research registers: 23 competencies; 460 candidate cells (47 bounded, 413 specified only); 820 historical cells; 177 historical cases (13 unbound; AC059 to AC062 use the gross-fee oracle, although the research CSV flags only three of the four as superseded while its review F69-04 names all four, so all four are replaced), 20 decision-gate fixtures; independent and runtime qualification zero | S | `registers/` |

Discrepancies with the research are recorded as D-01 to D-12 in the contract; none was silently resolved.

## 3. Competency specifications (bound to the registers)

The 23 competencies keep the research identifiers S01 to S23. Input, output and discriminator for each are those of `G5-v68-competency-traceability.csv` and `G1-v64-competency-challenge.md`; this table adds the repository binding. The full mapping to the 41 skills is `registers/skill-register.csv`. **A competency is an acceptance lens, never a manifest entity (R034).**

| Competency | Disposition | Existing on main | Change or new | Decisive reject condition (from G1) |
|---|---|---|---|---|
| S01 diagnosis | CHANGE | profiling and maturity skills | capacity and funnel bottleneck discriminator in expertise | acquisition recommended while full |
| S02 audience | CHANGE | audience-activation and lifecycle skills with consent rules | eligible-count and denominator rules | all members used as renewal denominator |
| S03 market | REUSE_EXTEND | competitive skill; WC-228 acquisition and source policy | dated source and comparable-unit output | invented competitor fact |
| S04 economics | CHANGE | goal calculator and benchmarks, strategy and offer skills | envelope deliverable: fee inside budget, contribution vs margin | hire counted as extra budget; promised ROI |
| S05 presence | REUSE | account health, presence builder and repair, listings | none beyond receipt discipline | claims an unverified listing was changed |
| S06 brand | REUSE_EXTEND | brand kit | claim and rights evidence check | invented certification |
| S07 calendar | CHANGE | calendar skill and capability (default off) | actual-window versioned calendar with item objective, review, observation | calendar ignores stock or lead time |
| S08 creative | CHANGE | copy, screenplay, storyboard, visual skills; Gemini image | digest binding, text-in-image check, independent inspection; video deferred | unrendered video claimed |
| S09 publishing | REUSE_QUALIFY | executors, approvals, sandbox guard | qualification only | blind retry or silent caption edit |
| S10 campaign | CHANGE | campaign manager | cross-skill accountability record | calendar treated as completed campaign |
| S11 paid media | DEFER | paid-media and creative-optimisation skills; `AD_BOOST` unavailable | design only | spends without authority or on an unavailable component |
| S12 search | CHANGE | search and generative-engine skills | none beyond limits statement | guarantees ranking |
| S13 website | REUSE | website skill (audit and words only) | none | claims site deployed |
| S14 leads | CHANGE | lead management and sources | qualification and data minimisation | counts every message as qualified |
| S15 conversion | REUSE_EXTEND | conversion skill | cohort comparison | infers cause from aggregate correlation |
| S16 lifecycle | CHANGE | lifecycle, email, WhatsApp skills | opt-in worklist by location | cross-location leakage |
| S17 reputation | CHANGE | reputation, crisis, feedback skills | escalation rule | discloses treatment or fabricates resolution |
| S18 referral | REUSE_EXTEND | creator and referral skill | reward cost and completed-sale attribution | counts clicks as sales |
| S19 measurement | CHANGE | performance report, revenue attribution, PR observation | daily collection, metric identity, corrections | sums cumulative counters or imputes zero |
| S20 experiments | NEW_DELIVERABLE | creative-optimisation and conversion skills | experiment brief and verdict as deliverables on existing plans and ledger | uncontrolled comparison called causal |
| S21 diagnosis | CHANGE | performance and quarterly skills; ledger lessons | applicability, confidence, supersession | repeats an invalidated lesson |
| S22 offer | REUSE_EXTEND | offer and pricing advisor | contribution after discount | changes prices |
| S23 booking | CHANGE | availability, booking skills | handoff with confirmed slot | invents availability or receipt |

Knowledge needed for each of the 20 businesses before execution is in G1 section "Twenty-business knowledge requirements" and is carried by the fixtures P6.3 creates. The six cross-cutting requirements (lead response and recovery; data stewardship; accessibility and localisation; commercial accountability; professional continuity; regulatory and rights review) are acceptance requirements across stories (P5.5, P1.4, P3.3, P4.6, P6.5), not skills.

## 4. Shared contract (semantic requirements, reuse current schemas)

Every assignment carries: relationship scope, admitted professional and skill version, goal and revision, evidence references with source, window and freshness, capacity, language and script, authority, and an entitlement snapshot. Every output carries: work item and version, evidence and assumptions, proposed or executed status, approval reference where required, exact artifact digest, cost reservation and settlement reference, observation plan, unresolved dependencies. **No new envelope** is introduced; the Chief Solution Architect maps each field to the existing planner, proposal, ledger and spend schemas (P0.1). Unknown input blocks only the dependent action; useful authorised work continues. States draft, approved, executing, confirmed, failed and uncertain map to existing lifecycle states; a receipt is never inferred from a model response.

## 5. Component ownership

| Concern | Owner | Note |
|---|---|---|
| Authority, consent policy, final execution check | CE | read-only here |
| Custody of context, approvals, executors, ledger, lessons, booking and payment gates | BP | ADR-057, 067, 068, 069 |
| Orchestration, observation, learning application, spend path, skill selection | PR | ADR-062, 063, 074; WC-228 mechanisms |
| Inference and media jobs, scanner | AIR | ADR-061, 065 |
| Packages, rates, cost, margin, GST | WBE | ADR-034, 066 |
| Review surfaces | Web | only where a story says so |
| Expertise, skill declarations, deliverables, metric dictionary, fixtures | DMA | governed assets |
| Evaluation | `scripts/professional_evaluation` | extend; no new harness |

## 6. Missing data, consent, provenance, channels, autonomy, portability, security

- **Missing data.** Unavailable, expired or incomplete evidence yields partial or unavailable with a next action; never zero, never imputed (AC093, AC111, AC119). Missing denominator or baseline holds only the dependent conclusion.
- **Consent.** Only records with recorded consent are used for audience, lifecycle and email work; consent and capacity can block an otherwise promising action (AC128).
- **Provenance.** Evidence carries source, window, freshness, revision and derivation (observed, owner-stated, inferred, unavailable); only independently derived outcomes become lessons (ADR-068, `learning.py`).
- **Channel availability.** A channel or format not configured or unsupported is disclosed before a calendar commitment and an alternative is proposed separately (AC020, AC029).
- **Autonomy limits.** Execution only for the exact approved payload inside the sandbox allow-list until the Founder lifts it; no paid action; no change to goal, package or price without the owner; a stop rule always wins.
- **Model portability.** Skills and prompts are declared per layer and bound per layer (ADR-073, WC-228 A7); acceptance is on outputs, so a model change needs a matched evaluation before admission (AC069). The cross-model design is in the simulation report.
- **Security.** Relationship isolation, workload identity, external text treated as data not instruction (AC139), erasure and withdrawn wording never re-entering derived context (AC156), single-use prediction consumption under concurrency (AC146).

## 7. Commercial model and cost control

**Rule (Founder, 2026-12-26, recorded in research; to be recorded in the Procurement Ledger, FD-3).** Fee INR 5,000 to 20,000 incl. GST; at least 60 percent margin on GST-exclusive revenue.

Computation: `net = base_price_paise(gross, configured_gst)`; `cap = floor(0.4 x net)`; the check on a candidate cost `c` is `margin_on_revenue_pct(net, c) >= 60`, equivalently `net >= minimum_compliant_base_paise(c, 60)`. The simulation verifies the cap table with the delivered functions: 169,491 / 338,983 / 508,474 / 677,966 paise at 5,000 / 10,000 / 15,000 / 20,000 INR.

Costs inside the cap: model calls, media, WhatsApp windows, infrastructure share, payment fees, settled, reserved, uncertain and proposed exposure, counted once. Evaluation and reviewer spend are outside the delivery cap and tracked in their own ceiling. Ad spend is the customer's money and is never assumed. Mapping from competency to billable component (G2 mapping) shows contribution, not authority or a charging path; no new commercial component per competency.

Assumed monthly activity for one hire (A, to be replaced by measurement in P6.1): 123 planner calls (conversation 40, diagnosis 6, calendar 6, copy 24, screenplay 4, image inspection 12, weekly reviews 12, monthly review 5, quarterly share 2, experiments 6, lessons 6), 12 images, illustrative infrastructure share INR 150, payment fee 2 percent of gross (assumed). At the `trial-spend-rates` upper bounds (540 paise per call, 230 per image) the model cost is 66,420 + 2,760 paise; total at 5,000 INR is 94,180 paise against a 169,491 cap (headroom 75,311). Every figure is an assumption, not a price.

**Open and Founder-reserved:** actual Starter, Runner and Winner entitlements and prices (D-03); whether hire fees 5,000 to 20,000 map to the three packages; the reels, avatar and voice promises (D-07); the payment-fee and infrastructure-share basis.

## 8. Lifecycle, migration and rollback per story class

| Class | Pin and change | Migration | Rollback | Owner and gate |
|---|---|---|---|---|
| DMA expertise and skill declarations | Pin skill and layer versions; additive; no identity change | In-flight work items keep their pinned version until closed | Re-pin the previous admitted version; layers stay unpublished until the Founder publishes | PIT; Founder publication |
| Employed-capability declaration | Add capabilities behind `intelligence.employedCapabilities` | None | Switch off | Founder activation |
| BP ledger and lesson fields | Additive columns or documents, compatible reads | Backfill only by a named story with tests | Stop writers, keep history, read old shape | PIT with BP owner; Founder |
| Cadence and collection | New schedule entries, default off | None | Disable the schedule; collected facts stay | PIT; Founder activation |
| Cost attribution | Read-only first; enforcement behind a switch | None | Switch to report-only | PIT; Founder |
| Approvals and executors | No behaviour change; qualification only | None | None needed | PIT |

Before any rollback: stop dispatch, list affected approvals and scheduled items, revoke or reapprove changed payloads, reconcile in-flight publication and cost holds, preserve receipts. Exact commands are written per story when it is authorised; none is executed by this contract.

## 9. Open architectural questions

Raised to the Enterprise Architect and Chief Solution Architect in `validation/evidence/wc229/wc229-ea-csa-review-requests.md`; this specification does not redesign the six cores and proposes none.

## 10. Implementation gates carried from the simulation

Every item the simulation could not prove is a gate, not an assumption: real aggregation, gate and cost code (not the reference oracle); media quality and independent inspection; atomic reservations and uncertain-charge reconciliation under concurrency; actual cost and token measurement; blind judging; cross-model comparison with matched inputs; Demo behaviour of every default-off switch; publication receipts in the sandbox; actual packages and entitlements.
