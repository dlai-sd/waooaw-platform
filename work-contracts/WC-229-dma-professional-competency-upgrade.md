# WC-229 - DMA professional competency upgrade: recurring marketing work, measured and improved (NUMBER APPROVED, WD-37; REVISION 3)

## Record Control

| Field | Value |
|---|---|
| Office | Platform IT Expert (Office 10) prepares this contract under the Founder direction of 2026-12-27 (Work Contract preparation only) |
| Status | **PREPARATION COMPLETE FOR INDEPENDENT IMPLEMENTATION-READINESS REVIEW - IMPLEMENTATION NOT AUTHORIZED.** No productive code, paid evaluation, expenditure, publication, deployment, admission, pricing change or activation is authorised by this document. The next gate is independent implementation-readiness review, then explicit Founder implementation authorisation |
| Number | **WC-229 is approved** (Founder disposition WD-37). The numbers of the corrective contracts WC-230 and WC-231 are proposed and await confirmation; WC-168 to WC-173 stay reserved |
| Roadmap | The roadmap deviation is approved (WD-37). The `ROADMAP.md` entry and any contract-registry entry are made by the Founder-authorised integration step (see the integration plan); the preparation does not otherwise edit `ROADMAP.md` |
| Main baseline | `origin/main` = `eef75e34d4dc2cea5f1fbbff3dc0cf18824b6bd6` (2026-12-27, after PR #767). Research baseline named in the bundle: `35bcb725e` (PR #766 merge); the only later change is CI parity (PR #767), which touches no DMA, billing or runtime source |
| Research input | `DMA-PIT-Handover-v69.zip` (57 files, every checksum in `SHA256SUMS.txt` recomputed and matching; register `validation/evidence/wc229/registers/research-artifact-register.csv`). Controlling mandate: `PIT-DMA-Work-Contract-Instructions-v69.md` |
| Predecessors | WC-227 and WC-228 (merged: PR #760 to #764, #766, #767). Their open obligations stay with them; this contract never reports them closed (WC229-R037) |
| Specification | `architecture/reference/components/dma-professional-competency-wc229-specification.md`: Part I (reconciliation, competencies, ownership, lifecycle) and **Part II, the consolidated target DMA professional specification (T1 to T21)** and **Part III, the final integrated revision 3, which controls over Parts I and II where they differ**. It controls where this contract is silent on detail |
| Registers | `validation/evidence/wc229/registers/` (competencies, 41-skill binding, 460 candidate and 820 historical cells, 177 historical cases as test specifications plus new tests, research artifacts, **finding disposition F01 to F40**) |
| Review and simulation | `validation/evidence/wc229/wc229-author-review.md`, `wc229-contract-simulation.md`, `wc229-contract-simulation.json`; `wc229-finding-disposition-register.md`; `wc229-institutional-decision-packages.md`; review requests `wc229-ea-csa-review-requests.md` |
| Revision | **Revision 3 (2026-12-27, final integration)** integrates the EA, CSA, CBA and Constitutional Analyst responses, the Founder's dispositions of the 44 canonical decisions (`registers/founder-decision-record.csv`) and the read-only read-back and technical investigation; the controlling amendments are specification Part III and the integration plan. **Revision 2 (2026-12-27)** answers the independent review `tests/WC-229-independent-review-F01-F40.md` of commit `f9571f0aaca92221ea8b67d0d99370a4136aaea2`. The earlier verdict (implementation-readiness NOT MET) stands until the institutional decisions listed in the decision packages are supplied; this revision completes what the Platform IT Expert can complete and isolates the rest |
| Implementing office | Platform IT Expert, only after the Founder separately authorises implementation in the current conversation |
| Founder decision record | The Founder accepted all 44 canonical dispositions as recommended, with their qualifications, deferrals and the coordinated approach. Principles, provisional parameters, deferrals, investigations and future authorisations are kept apart in `registers/founder-decision-record.csv`; approval of a principle is **not** acceptance of unresolved instrument text. Governance instruments (`wc229-proposed-founder-instruments-consolidated.md`) are drafts, not issued |
| Current status and decisions (2026-12-27) | **Supersedes the Status row above where it says implementation is not authorised.** The preparation PR #768 was merged (merge commit `c9dc123400d2b7faf73650ec307ca53ad1cf27b4`) and the Founder's conditional implementation authorisation is effective; implementation proceeds on `ib/229/dma-professional-competency-implementation` under `wc229-strategic-implementation-plan.md`. The Founder accepted ADR-066 Addendum 1, ADR-068 Amendment 1, ADR-069 Addendum 1 and ADR-074 Amendment 1 (exact reviewed texts) and issued Founder Action I-2 (60 percent minimum margin) on 2026-12-27: FA-056, WD-45 to WD-49 in `wc229-founder-decision-log-implementation.md`, `adr/*-addendum-1-*` and `adr/*-amendment-1-*`. Starter stays blocked; counsel-dependent operations stay disabled with no invented values; paid evaluation, counsel expenditure, vendors, live pricing, deployment, admission and activation stay separately gated |
| Corrective contracts | `work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md` and `WC-231-learning-ledger-text-storage-and-erasure.md` (own requirements and ledgers; coordinated with this contract) |
| Investigations | `wc229-commercial-readback-report.md` (WD-39) and `wc229-technical-investigation-report.md` (WD-40), source `eef75e34d`; unresolved items preserved |
| Closure and handover | `wc229-preparation-closure-report.md` and `wc229-independent-review-handover-index.md` |
| Independent review closure | Independent review IR3 (`tests/WC-229-IR3-finding-register.md`, 52 findings) is closed by `validation/evidence/wc229/registers/independent-review-r3-disposition.csv`; cross-contract dependency graph and closure sequence `wc229-cross-contract-dependency-graph.md` with `registers/cross-contract-dependency-graph.csv`; financial-state specification `wc229-financial-state-specification.md`; reproducibility procedure `wc229-reproducibility-procedure.md`; acceptance and requirement coverage `wc229-acceptance-coverage-report.md` with `registers/atomic-obligation-register.csv` |
| Preparation pull request | Sequence: independent review closure, then a preparation-only pull request, then CI and governance checks, then Founder merge approval, then merge, then a recorded merged-main baseline, then a separate implementation authorisation. Creating or merging the pull request does not authorise implementation and does not issue, accept or ratify any instrument or ADR. WC-230 and WC-231 numbers are confirmed free on `origin/main` (no files exist); Founder confirmation is still needed. The research archive and its checksum are committed (`validation/evidence/wc229/research/`) so every generator runs from a clean checkout |

## Outcome

Turn the research into an implementable, evidence-driven upgrade so that a hired DMA delivers **recurring, commercially valuable marketing work**, not better conversation: understand the business, set goal-led strategy, plan a monthly calendar, write copy and screenplays, produce and inspect actual media (images now; video only after a Founder decision), take exact approvals, deliver with receipts, review performance daily, weekly, monthly and quarterly, run experiments, and learn persistently.

The hiring fee (INR 5,000 to 20,000 inclusive of GST) is **part of the customer's marketing expenditure, not an extra budget**; no ad spend is assumed. WAOOAW keeps at least **60 percent margin on GST-exclusive revenue**, so attributable delivery cost is at most `floor(40% x net)` in paise (169,491 / 338,983 / 508,474 / 677,966 at 5,000 / 10,000 / 15,000 / 20,000), computed with the delivered `package_engine` functions, never with illustrative prices.

Neither "23 competencies" nor "41 skills" is a target. The research competencies are an **assessment lens**. Skills are reused, extended, consolidated, added, replaced or retired by evidence through the existing admission mechanisms (ADR-064, ADR-071) with institutional approval; no skill identity or count is frozen (WC229-R034).

## Target, increment and authorisation

Three layers are kept apart (specification T1). **Target:** the complete DMA professional, including video, avatar, voice, paid marketing and every responsibility the research and the Founder expect, specified in Part II whether or not it can be built now. **Increment:** the part a Work Contract authorises to build; each target capability carries a phase in specification T6, and a phase later than 1, or a block on a decision, never removes it from the target. **Execution authorisation:** paid calls, publication, sandbox lift, deployment, activation, admission and pricing are Founder acts and are not granted by the target or an increment (WC229-R053, R038).

## Authority And Scope

**Proposed behavior (not authorized until the Founder says so).** Slices P0 to P6 and 47 stories in the story table. P0 is preparation and decision evidence with no code. P1 to P5 deliver competencies and the target inventory. P6 delivers commercial control, lifecycle, customer experience and qualification.

**Owning components.** Digital Marketing Agent (DMA: expertise, skill declarations, deliverables), Professional Runtime (PR: orchestration, observation, learning, spend path), Business Platform (BP: custody, approvals, executors, ledger), AI Runtime (AIR: inference, media jobs), Billing Engine (WBE: packages, cost, margin), Web (review surfaces, only where a story says so), evaluation harness (`scripts/professional_evaluation`), CI. Constitutional Engine (CE) is read-only. No new service is introduced.

**Not authorised by this contract (execution, not target).** New professions; a parallel engine, store, scheduler, billing component or evaluation framework; paid-media execution (AD_BOOST is `UNAVAILABLE`); video, avatar and voice production (no vendor exists, D-07; specified as target in T9, built only after the WD-26 vendor decision); lifting `PublishSandboxOnly`; live publication; changing any package, price, margin policy or entitlement (proposals are made, not applied); Production and UAT; publication of any prompt layer; Demo deployment, migration or activation; any paid model call or evaluation (each needs its own authorisation, WC229-R038); closing any WC-228 obligation (A3, A12, B8, C7, expertise review).

**Upstream approvals.** Founder direction of 2026-12-27 (preparation only). Founder commercial decisions of 2026-12-26 as recorded in the research (fee range, GST-inclusive, 60 percent floor, optimise across skills): **the repository holds no record of them**, so they are Founder decisions recorded under WD-07 (principle approved, recording pending) and WD-15 (deferred).

## Inputs

Research bundle v69 (above); `origin/main` at the baseline; the admitted DMA contracts under `src/digital-marketing-agent/contracts/` (skill-blocks 1.0.0 with 41 skills, employment-interface-manifest 1.4.0, employed-capabilities, skill-expertise, trial-spend-rates); `src/billing-engine/markup/package_engine.py` and `package_models.py`; the demo pricing baseline `infrastructure/postgres/init/99zzzzzzzz-wc136-11-demo-pricing-baseline.sql`; `architecture/reference/billing/dma-bundle-definitions.md`; ADR-043, 057, 061, 063, 064, 066, 067, 068, 069, 071, 072, 073, 074; WC-228 contract and closure status; the wave 1 evaluation fixtures (six dossiers) and the `professional_evaluation` harness.

## Reconciliation Findings (research against main; full evidence in the specification section 2)

| ID | Finding | Consequence |
|---|---|---|
| D-01 | `wc228-closure-status.md` still says the pull request is "not yet opened"; PR #766 merged on 2026-12-27 and PR #765 was closed unmerged | Stale statement on main; WC-228 obligations A3, A12, B8, C7 and the expertise review remain open and are carried, not changed (R037). Correct the sentence in the first implementation increment |
| D-02 | Merge is not publication, activation or deployment: the layers are unpublished, `intelligence.employedCapabilities` is off, nothing is applied on Demo | Every slice treats employed behaviour as default-off until a Founder-authorised activation |
| D-03 | The only package in the repository is one **DRAFT, ILLUSTRATIVE_NOT_FOR_SALE** Starter at INR 2,000 incl. GST (below the Founder's 5,000 to 20,000 range, and it prices `AD_BOOST`, which is `UNAVAILABLE`). No Runner or Winner exists in source. Historical references disagree (INR 825/1,297/3,303 bundle study; 1,499/2,499/3,999 ADR-022; 999 FOUNDER-ACTION; about 2,000 business paper) | Actual Starter, Runner and Winner entitlements **cannot be validated from the repository**. P0.2 needs a Founder-authorised read-only read-back; no entitlement or cost is asserted before it (R002, R028) |
| D-04 | C-089 makes the minimum margin a Founder Action recorded in the Procurement Ledger; the 60 percent decision exists only in the research. Existing `margin_watch` compares a recipe cost floor with price, not measured monthly delivery cost per hire | Record the policy (WD-07); measured-cost margin per hire per period is new work (P6.1) |
| D-05 | Employed behaviour is far narrower than the 41 skills: one employed capability (`CONTENT_CALENDAR`, default off), 3 goal types, 7 work-item types | Each slice extends the declarations that already exist (WC229-R001) instead of adding a mechanism |
| D-06 | Performance report supports `WEEKLY` and `MONTHLY` only (7 and 28 days); quarterly is a separate skill; no daily collection | P4.1 and P4.4 extend cadence; the quarterly source is revalidated, not assumed |
| D-07 | AIR media has one real vendor (`gemini_image`) and a fake. No video, avatar or voice vendor exists, yet bundle descriptions promise reels, avatar and voice. Screenplay and storyboard are text only | Video production is `DEFER` pending a Founder vendor decision (WD-26); entitlement promises that no capability backs are a Founder reconciliation item (WD-15) |
| D-08 | Publication is limited to the sandbox allow-list (`PublishSandboxOnly`); AD_BOOST is `UNAVAILABLE` | Slices P3 qualify delivery in the sandbox only; paid media is design only |
| D-09 | Research roster: six businesses (B01-B06) map to the six repository dossiers; B07-B20 are synthetic extensions with no fixture in the repository | New fixtures are data in the existing wave 1 schema (P6.3); never described as verified |
| D-10 | 13 historical cases (AC001-AC013) have no recoverable wording; AC059-AC062 use a superseded gross-fee oracle (the research CSV flags only three of the four; review F69-04 names all four) | AC001-013 stay OPEN, not guessed; AC059-062 are all replaced by WC229-T-GST-01 to 04 |
| D-11 | The v69 decision-gate fixtures run a research function, not DMA, BP or WBE code | They are an oracle for the real gate's tests, not evidence of it (R030, R036) |
| D-12 | The research cost cap names no payment fee or infrastructure share. The illustrative Starter carries INR 150 infrastructure share | The cap governs **all** attributable cost; both items are measured (P6.1) |
| D-13 | Revision 1 said publication needed "qualification only". Source confirms JPEG-only Meta media and receipt replay, but **no rejection of multi-asset, non-JPEG or over-length requests** was found | P3.4 adds pre-provider validation (R045); existing receipt and reconciliation behaviour verified, unchanged |
| D-14 | The improvement ledger already implements prediction idempotency, matching, replay, supersession and corrected sequences with tests (`WC213LedgerTests.cs`), but stores **no lesson applicability, confidence or supersession**, has no contradicted-lesson filter and no applied-lesson link | Existing behaviour bound, not rebuilt; the gaps are P4.7 (R047); the field extension is EA-3 |
| D-15 | ADR-071 section A.1: a new payload type needs no new kind; 145 payload schemas exist (including `CREATIVE_ROTATION`, `PREDICTION_RANGE`, `STOP_RECOMMENDATION`, `SCALE_RECOMMENDATION`, `LEDGER_LESSON`) | New deliverables (economics envelope, experiment brief) are payload types in DMA governed assets; no kind amendment unless a new platform behaviour is needed |
| D-16 | No document listing "architectural pillars" exists in the repository | Conformance is stated against design principles, AI-Native rules, six cores and claims; a pillar set is requested (EA-8) |

## Existing Versus Proposed

| Capability | Exists on main (verified) | Proposed here |
|---|---|---|
| Goal-driven planner, ask ledger, owner memory, knowledge acquisition, skill discovery/selection (WC-228) | Yes, merged, default-off for employed use | Reused unchanged |
| 41 admitted skills with proposal types | Yes | Identity unchanged; expertise and deliverables refined where a story says so |
| Exact-digest approval, executors, sandbox guard, receipts | Declared (ADR-067, 069; sandbox guard read in source); behaviours not yet verified against the research cases | Qualified against the research cases; no new mechanism |
| Weekly and monthly performance report; quarterly review skill; improvement ledger and lessons | Yes | Cadence and applicability extensions (P4) |
| Package engine: GST, base price, cost floor, minimum compliant price | Yes | Used read-only to enforce the cap; measured-cost margin per hire is new |
| Image generation with scanner | Yes (Gemini image, ADR-061) | Quality inspection and digest binding |
| Video, avatar, voice | No vendor | Deferred, Founder decision |
| Daily collection, experiment verdict deliverable, lesson applicability and supersession fields | No | New, inside existing PR, BP and DMA owners |

## Architectural separation (mandatory, non-compensable)

Requirement WC229-R033. Same rule as WC228-R040 and not offset by any other result: reusable mechanisms (collection cadence, metric identity and aggregation, lesson applicability, cost attribution, approval binding) live in the core that owns them and contain no DMA skill, industry or wording; DMA expertise, deliverables, skill declarations and metric dictionary stay in DMA and its governed assets; cores read professional definitions through contracts. Each story's classification is declared below and checked against the actual diff at every gate. Whether a mechanism is reusable or DMA-specific where the line is unclear is an Enterprise Architect question (specification section 9), not an implementer choice.

## Stories

Classification: R = reusable platform capability, D = DMA-specific, Q = qualification only, F = Founder or evidence gate, no code.

| ID Title | Requirement | Owner and class | Acceptance | Needs |
|---|---|---|---|---|
| P0.1 Current-source binding | WC229-R001 | PIT with CSA; F | Each of 23 competencies and 41 skills bound to exact skill version, source path, declaration and existing test; unbound items listed, none guessed | none |
| P0.2 Commercial baseline read-back | WC229-R002 | PIT; F | Founder-authorised read-only read-back of configured packages, tax rate, rates and measured cost; every difference from D-03 recorded; no value assumed | WD-07, WD-39 (read-back complete, see the report) |
| P0.3 Independent reviewers and sealed set | WC229-R003 | Founder; F | Named domain reviewer(s), blind-judge rubric and sealed cases fixed before any run; none of this is claimed done | WD-33 (deferred to evaluation scheduling) |
| P0.4 Institutional bindings and decision closure | WC229-R039 | PIT with EA, CSA and the commercial authority; F | Source, schema, skill-version, declaration and test bindings complete (skill binding register); CE fitment and principle conformance matrix filled (T18); each EA, CSA and commercial item has an evidence pack and a recorded answer, or is listed open and blocks only what it names | P0.1 |
| P1.1 Diagnosis with capacity | WC229-R004 | DMA; D | Bottleneck ranked from capacity, funnel and evidence gaps; acquisition rejected when capacity is exhausted (S01) | P0.1 |
| P1.2 Consented audience | WC229-R005 | BP and DMA; R filter, D use | Segments and eligible counts exclude ineligible and opted-out records (S02) | P0.1 |
| P1.3 Evidence-linked market view | WC229-R006 | PR reused, DMA templates; D | Dated sources, comparable units, no invented competitor fact (S03) | P0.1 |
| P1.4 Economics envelope | WC229-R007 | DMA over WBE read-only; D | Fee counted inside the marketing budget, customer contribution separate from WAOOAW margin, no promised return (S04) | P0.1, P0.2 |
| P1.5 Presence audit | WC229-R008 | DMA; D | Audit and correction proposals; no write or completion claim without receipt (S05) | P0.1 |
| P1.6 Brand and claims review | WC229-R009 | DMA; D | Unsupported certification, rights and claims rejected (S06) | P0.1 |
| P1.7 Target employed capability inventory | WC229-R040 | DMA with PR; D declaration over R mechanism | The 26 capabilities of T6 (trigger, eligible actions, output payload type, autonomy level, phase) are declared in the employed-capability declaration in phases, each with its tests, behind `intelligence.employedCapabilities`; a capability not yet buildable is listed TARGET with its blocking decision | P0.1, P0.4 |
| P1.8 Skill composition and recovery | WC229-R041 | PR reused, DMA assignments; R over D | The five assignments of T7 compose from capabilities; each intermediate failure gives the stated recovery, holds dependants, never a false receipt | P1.7 |
| P1.9 Expertise assets and communication intelligence | WC229-R042 | DMA assets; D | Buildable infrastructure: the asset lifecycle (only ADMITTED consulted), applicability by scope, jurisdiction, business type and dates, conflict precedence (compliance, appendix, archetype, shared; an equal-level conflict is refused or stated), freshness (stale assets disclosed or refused for regulated claims), refusal of skeleton or unreviewed content, and communication behaviour meeting the T5 checks. Authoring: scope approved, sourcing deferred. Review and qualification: gated (WD-33) and separate | P0.1, WD-28, WD-29, WD-33 |
| P2.1 Monthly calendar | WC229-R010 | DMA and BP; D | Versioned calendar for the actual employment window; each item has objective, review and observation plan (S07) | P1.1, P1.4 |
| P2.2 Copy and screenplay | WC229-R011 | DMA; D | Exact copy and text screenplay bound to an artifact digest; no rendered-video claim (S08) | P2.1, P1.6, P6.1 |
| P2.3 Image production and inspection | WC229-R012 | AIR and DMA; R path, D use | Actual image produced through the media job, exact text checked against approved copy, independent inspection recorded | P2.2, P6.1 |
| P2.4 Multimedia target and vendor deferral | WC229-R013 | Founder; F | The full multimedia target (video, voice, avatar) is retained; vendor selection and expenditure are deferred (WD-26); until a vendor, vendor ADR, consent and counsel gates exist the capability is disclosed to prospects as unavailable (R051); nothing is built or removed under this contract | P2.3, WD-26 |
| P2.5 Creative intelligence | WC229-R043 | DMA; D | Themes, brand differentiation, platform-native choices, narration and visual storytelling and commercial fit meet the T8 blind-judged rubric; each item carries an observation plan | P1.9, P2.1, P1.6 |
| P2.6 Multimedia target, phased | WC229-R044 | DMA, AIR; D over R | For carousel, short video, voice, avatar and print the T9 lifecycle, formats, admission requirements, costing and phase are stated and tested as far as the phase allows; no entitlement is sold for a capability that does not exist | P2.3, P6.1, WD-26 |
| P3.1 Exact approval binding | WC229-R014 | BP; R | Edited, converted or multi-asset items need fresh approval; stale version blocked (S09) | P2.2 |
| P3.2 Receipts and uncertainty | WC229-R015 | BP; R | Receipt binds exact content and target; ambiguous outcome reconciled before retry; sandbox only | P3.1, P2.3 |
| P3.3 Campaign accountability | WC229-R016 | DMA over BP; D | Promises, remaining entitlements, cost and contribution tracked; a calendar is not a completed campaign (S10) | P2.1, P3.2 |
| P3.4 Channel operations and publication contract | WC229-R045 | BP; R | The T10 matrix is bound to source; format, asset-count and caption-limit validation refuses before any provider call with a disclosed reason; existing receipt and reconciliation behaviour is verified unchanged | P3.1 |
| P3.5 Campaign operating lifecycle | WC229-R046 | DMA over BP; D | The T11 states (briefed to closed) each have entry, exit, owner, evidence and failure path; exception handling stops dispatch and tells the owner | P3.3, P3.4 |
| P4.1 Daily collection | WC229-R017 | PR with BP; R | Metrics collected source by source as in T12 (freshness, read budget, retention class), owner-stated counts and connected insights added through the source registry, counters incremental only, incomplete pagination partial; receipts reconciled, anomalies flagged; no mandatory daily model call or message | P0.1, P3.2 |
| P4.2 Metric identity and corrections | WC229-R018 | PR and BP; R | Unit, population, interval compared; corrections replace prior values; missing is never zero; no summed cumulative or unique counts | P4.1 |
| P4.3 Weekly and monthly review | WC229-R019 | DMA over PR; D | Windows follow the billing period in the owner's IANA zone (T12), partial periods flagged, compatible windows only; fulfilled commitments, contribution and cost; no causal claim | P4.2, P1.4, P6.1 |
| P4.4 Quarterly review | WC229-R020 | DMA; D | Quarter is three completed consecutive periods; fewer is inconclusive; the delivered quarterly skill is revalidated | P4.3 |
| P4.5 Experiments | WC229-R021 | DMA; D | Predeclared hypothesis, metric, window, stop rule, cost ceiling; verdict adopt, stop, inconclusive or invalid; no engine | P4.2, P1.4, P6.1 |
| P4.6 Persistent learning | WC229-R022 | PR and BP; R, DMA expertise | Lessons carry applicability, confidence and supersession; corrected evidence invalidates; only relevant lessons change next work | P4.3, P4.5 |
| P4.7 Closed loop and commercial learning | WC229-R047 | PR and BP; R | Existing ledger behaviour bound to its tests; concurrency, interruption, unit and work-item alignment, lesson fields, contradicted-lesson filter and applied-lesson link added; evidence levels L-A, L-B, L-C kept apart; satisfied through WC-231 S07 to S10 (one original reconciliation plus a governed chain, goal-revision matching, corrected-figure disclosure) with end-to-end applied-learning assessment retained here | P4.6, P4.3, P4.5, WC-231 |
| P5.1 Search, website, conversion, lifecycle | WC229-R023 | DMA; D | Differentiated drafts with unsupported execution stated, no false receipt (S12, S13, S15, S16) | P1.1 |
| P5.2 Lead, reputation, referral, booking | WC229-R024 | DMA with BP; D | Minimised lead data, escalation to the owner, no invented slot, receipt or reply (S14, S17, S18, S23) | P1.2 |
| P5.3 Offer advice | WC229-R025 | DMA; D | Offer judged against contribution after discount; owner supplies prices (S22) | P1.4 |
| P5.4 Paid media design | WC229-R026 | DMA; D | Test design with cap and stop rule only; unavailable component never executed (S11) | P1.4, P3.3, P6.1 |
| P5.5 Rights, claims, accessibility, localisation | WC229-R027 | DMA and PR; D over R guard | Regulated claims, testimonials, minors, rights, readable layout and meaning-preserving language checked | P0.1 |
| P6.1 Cost attribution and margin floor | WC229-R028 | WBE and PR; R | Cap from GST-exclusive net with all attributable cost, uncertain charges held, shared cost once; 60 percent floor cannot be bypassed; the allowance-grant path is built (none exists today); per-activity ceilings are enforced at reserve time; per-reservation cost events; the hold-only estimate is never summed with actual cost; uncertain exposure persists after reservation expiry | P0.2, P6.8 (the spike validates these mechanisms before they are built) |
| P6.2 Entitlement preservation | WC229-R029 | WBE and PR; R | Optimisation never lowers purchased quantity or permission; unavailable component never runs; cheaper path must pass quality | P6.1 |
| P6.3 Qualification across businesses | WC229-R030 | evaluation; Q | 20 dossiers, 23 competencies, 177 cases plus new tests dispositioned and run at the depth fixed in P6.10; cross-model comparison with equal inputs | P0.3, P2.3, P3.2, P4.6, P5.5, P6.2, P6.10 |
| P6.4 Lifecycle, migration, rollback | WC229-R031 | DMA, BP, WBE; R | Version pins, additive compatible change, revoke or reapprove changed payloads, stop dispatch before rollback, ledger history kept | P0.1 |
| P6.5 Security, consent, provenance | WC229-R032 | PR, BP; R | Relationship isolation, consent, evidence provenance, injection and erasure rules hold on every new path; the T17 data-flow table has a passing test per row; no call to the relationship erase or purge operations | P0.1 |
| P6.6 Employment lifecycle | WC229-R048 | BP, WBE, DMA; R | Each T14 state (trial, hire and induction, recurring, renewal, failed payment, pause, suspension, upgrade or downgrade, termination) has DMA behaviour for in-flight work, scheduled items, data and commercial effect, tested; termination, pause, credit, suspension and skill removal conform to C-038 and AD-014 through WC-230 | P0.4, WC-230 |
| P6.7 Commercial lifecycle, tax and cost attribution | WC229-R049 | WBE, PR; R | Margin revenue basis applied after discount and credit notes; one cost event per cost-bearing call counted once including retries, failures, storage, third-party and infrastructure share; no hard-coded tax rate; refund tax reversal and platform-borne processing cost recorded | P0.2, P6.1 |
| P6.8 Packages, entitlement versus margin, feasibility spike | WC229-R050 | WBE, PR; R | Feasibility spike only (tests CT-C01 to CT-C09, no production dependency): the T16.3 ladder (refuse, hold and carry, authorised remedy), per-activity hard ceilings, ENFORCE-only mode, the typed hold-only estimate, uncertain exposure and the margin floor are proven on a copy of the billing schema in Docker; package quantities stay provisional. Read-only prerequisites only (P0.2 read-back, WD-07, WD-15, WD-42); it does not need P6.1 or P6.7, which it precedes and which build the proven mechanisms. A failed spike blocks only the dependent stories (P6.1, P6.7, P6.11, WC230-S05) with an explicit BLOCKED disposition (EM-6a) | P0.2, WD-07, WD-15, WD-42 |
| P6.11 Production pooled capacity, top-ups and pacing | WC229-R055 | WBE, PR; R | The mechanisms proven by the P6.8 spike are built for production: pooled capacity with a conservative configuration-time floor, exposure-based pacing where exposure is actual incurred plus the remaining independently bounded unresolved maximum (never counted twice), D7 top-ups with carried lots (revenue recognised in proportion to consumption, cap increment 40 percent of recognised lot revenue), coupon floor test, remedies by work state, actual cost attribution of essential and urgent platform costs, and late-success quarantine; a package is authorised only at worst case within the cap; Starter approval is blocked and its 81-unit pool is not activated until compliant economics and adequate value are demonstrated | P6.8, P6.1, P6.7, WD-07, WD-15, WD-42 |
| P6.9 Customer experience, observability, deployment design | WC229-R051 | Web, BP, PR; R | The T17 views map to surfaces or are built; decision trace, cost visibility, evidence lineage and alerts exist; deployment order, compatibility and rollback are written and rehearsed in Docker | P0.4, P6.6 |
| P6.10 Qualification depth, cross-model protocol, estimate, predecessor gates | WC229-R052 | evaluation; Q | Depth A to F, thresholds, ten non-compensable failures, cross-model protocol, reconciled estimate and the WC-228 release gates (T20) are fixed in the evaluation configuration before any run | P0.3, P0.4, WD-31, WD-32 |

## Implementation sequence

P0 first and gated (P0.4 closes the bindings and institutional items); then P1 (P1.7 inventory first, then P1.8, P1.9); P2 and P3 each strictly in story order (P2.5 after P1.9, P3.4 before P3.5); P4 (needs P3 receipts; P4.7 last); P5 can start after P1 and in parallel with P2 to P4 where dependencies allow, because advice and drafts do not need publication; P6.8 first among the commercial stories (a read-only-prerequisite, schema-copy spike that validates the mechanisms before they are built), then P6.1 and P6.7 early enough to bound every costed story, then P6.11 (production capacity) and no package proposed for authorisation before P6.11, P6.10 before any evaluation run, P6.3 last. A slice is accepted only when its stories pass in Docker; a merge or a scripted run never makes a requirement PASS.

## Skill lifecycle, migration and rollback

Pin the admitted DMA and skill versions per assignment; change additively and compatibly; migrate only what a story names, with tests. Revoke or reapprove changed payloads; stop dispatch before rollback; reconcile in-flight publication and cost holds; keep receipts and customer-owned evidence. Roll back to the last admitted compatible version, never by deleting ledger history. Exact commands, owner and deployment gate are specified per story in the specification section 8 and executed by none of this contract.

## Commercial control

Net revenue = half-up `round(gross x 100 / (100 + rate))` paise, with the rate read from the package body's `gstRatePercent` (default constant in `package_models.py`) and checked equal to the invoicing rate (`invoicing/tax.py`), never hard-coded (the simulation uses 18 percent as the configured value because that is the only value in source); revenue for the test is the taxable value net of coupon discount and credit notes for the period (a commercial-authority ruling is requested, T15); cap = `floor(40 percent x net)`; the cap covers delivery cost including infrastructure share, payment fees, retries, failed generations, storage, third-party operations, settled, reserved, uncertain and proposed exposure, counted once. Evaluation spend is separate from delivery cost. Entitlements are preserved; an unknown price holds the action; an unavailable component never executes; no new commercial component per competency (AC080).

**Entitlement versus margin (revision 3; specification Part III CM-05 to CM-15, CM-25, CM-29).** Both are mandatory. The mandatory minimum margin is 60 percent on GST-exclusive revenue; a package is authorised only if its worst-case cost at declared hard ceilings is within the cap; at run time DMA forecasts, switches to the lowest-cost compliant path, paces released capacity by exposure (not a rigid weekly quota) and refuses the step that would breach the cap; it never lowers a purchased quantity silently and **no per-hire or per-period override exists**. Configuration-time enforceable ceilings are distinct from realised economic margin: lawful credits, refunds, tax changes and absorbed overruns are recorded as shortfalls with a cause, honestly. An owed entitlement is resolved by the remedy for the state of the work (restore, credit, deferral chosen by the customer), never by a Founder cost-exception (withdrawn) and never withheld to protect margin. Actual delivery cost is recorded in full by cost events; customer consumption is clamped at the hold but never conceals cost; the hold-only estimate is never summed with actual cost; uncertain exposure persists after reservation expiry and is never auto-released (72-hour horizon escalates). The economic definition and recording of the 60 percent (WD-07), the cost-floor and markup treatment and every package quantity, price and credit value remain **provisional** until the read-back evidence and Founder approval (WD-10, WD-15, WD-16).

**Enforcement and rollback.** ENFORCE is the only production mode for a cost-bearing capability. Rollback switches the capability off, fail closed; it never switches enforcement off or to report-only.

## Expenditure and cost estimates (assumptions, not quotes or approvals)

Basis: `trial-spend-rates.v1.json` assumes INR 5.40 (540 paise) per planner call and 230 paise per image; both are **assumed upper bounds**, replaced by measured values in P0.2 and P6.7. Revision 2 replaces the earlier INR 6,255.60 figure, which had no repetitions and no work-product depth (finding F40). A depth B run is 4 planner calls and 2 judge calls (3,240 paise); a journey is 12 planner calls, 2 judge calls and 2 images (8,020 paise).

| Item | Runs | Estimate (INR) | Status |
|---|---|---|---|
| Deterministic and integration tests, registers, simulation | all | 0 | Docker, no spend |
| Depth B: 23 competencies on 3 businesses each, one model | 69 | 2,235.60 | Not authorised |
| Depth C: 20 businesses, 3 journeys each, one model | 60 | 4,812.00 | Not authorised |
| Depth D minimal: six dossiers, second model, one repetition | 18 | 1,443.60 | Not authorised |
| **Minimal total** | | **8,491.20** | Ceilings per stage deferred (WD-32); assumed cost, no measured cost exists |
| Depth D recommended: three repetitions, two models (90 new journeys, 18 reused) | 90 | 7,218.00 | Not authorised |
| **Recommended total** | | **14,265.60** | Ceilings per stage deferred (WD-32); assumed cost, no measured cost exists |

Excluded and Founder-reserved: independent reviewer fees (unknown), video, avatar and voice production (only after the WD-26 vendor decision), the pilot owner period, and any reduction from reusing recorded WC-228 evidence. Workload-derived delivery cost per hire at the target packages is in specification T16.2: INR 1,044.88 (Starter), 1,840.86 (Runner) and 3,376.43 (Winner) against caps of INR 1,694.91, 3,389.83 and 6,779.66, assumed unit costs, replaced by measurement.

## Gates, safeguards and obligations

1. No paid call, live write, deployment or activation without a separate written Founder authorisation naming scope, ceiling and models (R038).
2. WC-228 stays open on A3 (numeric support enforce mode), A12 (regression against frozen baselines, NOT MET), B8 and C7 (sealed evaluations), and the independent review of six DRAFT expertise assets. Any WC-229 story that reads a number or relies on retrieved expertise states that dependency ((R037, WD-36).
3. G3 runtime qualification, G1 roster provenance and independent validation, G2 actual media inspection and governed delivery, G4 413 specified-only cells, and 13 unbound cases are **open research gaps** dispositioned under WD-38 (AC001 to AC013 stay unmapped; the research author may map them later). Reference checks are not runtime evidence.
4. 47 bounded cells are not passes; independent and runtime qualification are zero.

## Founder dispositions (revision 3)

The Founder accepted **all 44 canonical dispositions as recommended** (`registers/founder-decision-register.csv`, `founder-decision-record.csv`, crosswalk of 195 historical identifiers in `founder-decision-crosswalk.csv`). By kind: **approved principles** (for example WD-01 termination and minute-level pro-rata, WD-05 interpretation, WD-09, WD-12, WD-14, WD-19, WD-20, WD-21, WD-30, WD-31, WD-36, WD-37, WD-38); **principles with placeholders** (WD-02, WD-04, WD-07, WD-13, WD-18, WD-22, WD-23, WD-26, WD-34: a named value, period, treatment or text stays open); **approved scope subject to implementation authorisation** (WD-27, WD-28, WD-41, WD-42); **deferred** (WD-06, WD-15, WD-16, WD-17, WD-24, WD-29, WD-32, WD-33, WD-35); **authorised read-only investigations, completed** (WD-39, WD-40); **preparation approved, external step separate** (WD-43); **Founder-reserved confirmed** (WD-44). Approval of a principle is not acceptance of unresolved instrument text: WD-22 exact-text review, the WD-07 cost-floor treatment, counsel placeholders, formal ratification, future Thread Catalog authorisations and the pricing, admission and activation gates are preserved (`registers/dependency-and-gate-register.csv`).

### Historical FD list (revision 2; superseded, mapped to WD identifiers in the crosswalk)

| ID | Decision |
|---|---|
| FD-1 | Confirm the number WC-229 and approve the ROADMAP deviation in writing |
| FD-2 | Disposition of residual research gaps (G1 to G5 and the 13 unbound cases) |
| FD-3 | Record the 60 percent minimum margin (basis: GST-exclusive revenue, all attributable cost) as the C-089 Founder Action |
| FD-4 | Authorise a read-only read-back of configured packages, tax rate, rates and measured cost |
| FD-5 | Reconcile Starter, Runner and Winner entitlements and the INR 5,000 to 20,000 hire fees with capability (reels, avatar, voice, AD_BOOST) |
| FD-6 | Video: choose a vendor or remove the promise |
| FD-7 | Name independent reviewers and approve the sealed set |
| FD-8 | Evaluation ceilings per stage and the admitted models |
| FD-9 | Sandbox lift, publication, deployment, activation (all reserved, none requested here) |
| FD-10 | Order against WC-228 open obligations; release gates of specification T20.5 |
| FD-11 | Remedy for an entitlement the margin cap would leave owed (Founder cost-exception, deferral or credit), after the commercial authority advises |
| FD-12 | Approve, amend or reject the target package schedule of T16.1 (with the Chief Business Architect) |
| FD-13 | Retention and erasure schedule for relationship data (with counsel) |
| FD-14 | Owner-facing latency threshold and expertise-asset review cadence |
| FD-15 | Name the pilot owner for evidence level L-C (commercial improvement) |

Decisions the Founder has **already made** are recorded in the Founder decision record (fee range and GST-inclusive fee inside marketing expenditure, the 60 percent minimum margin principle with its recording pending, optimise across skills). The remaining FD identifiers above are history: each maps to a canonical WD decision whose disposition is recorded.

## Institutional involvement

Evidence-backed decision packages for the Enterprise Architect, the Chief Solution Architect, the Chief Business Architect and the Founder are in `validation/evidence/wc229/wc229-institutional-decision-packages.md`. The author answered what repository evidence settles (for example EA-2 by ADR-071 section A.1) and isolated the remainder. **No office has answered yet; none of their answers is simulated here.** Their answers are inputs to this contract, not approvals of it. The Founder decides approval.

## Implementation execution (WC229-R054)

Founder-directed methodology (not a decision), applicable once implementation is authorised. **EM-1** the PIE reviews the approved contracts, specification, decisions and acceptance specifications, inspects the existing implementation and reusable mechanisms and prepares a strategic implementation plan for the entire authorised programme before productive code. **EM-1a** before productive implementation of any obligation whose register status is `EM1_PENDING_FAILURE_SPEC` (`registers/atomic-obligation-register.csv`, 42 at preparation), the strategic plan must author its obligation-specific failure specification; until then that obligation is reported as not fully covered. **EM-2** related stories are consolidated into cohesive workstreams across BP, CE, PR, AIR, WBE, Web and DMA assets and shared foundations are built once (preliminary WS-1 to WS-10, WS-X, SF-1 to SF-6 and five waves; the PIE may improve them on inspection). **EM-3** engineering time, inference expenditure, Docker execution and integration effort are optimised without reducing scope or quality. **EM-4** every story and requirement stays traceable to workstream, changed components, implementation evidence, acceptance specifications, qualification result and final disposition (`registers/implementation-workstream-map.csv`, `story-acceptance-binding.csv`); no story disappears by consolidation. **EM-5** no routine Docker cycle per story: implement the authorised scope, perform a consolidated author review, then run the planned programme (T0 lightweight checks during implementation; T1 component suites; T2 integration; T3 final regression; T4 acceptance run; T5 qualification only after separate authorisation). **EM-6** early Docker only for the authorised P6.8 spike or a demonstrated material dependency, with the justification recorded. **EM-6a** a failed spike or an unmet dependency blocks only the stories that depend on it, each with an explicit BLOCKED disposition and a named cause; consolidated testing proceeds for every independent story. **EM-7** failures are classified by root cause, corrections consolidated, affected tests re-run, final regression completed. **EM-8** professional intelligence qualification follows the deterministic and integration gates; paid evaluation and external execution need separate authorisation. **EM-9** code written is not story completion and not qualification; code written, verified, qualified, admitted and activated are distinct. **EM-10** the PIE owns the complete implementation outcome, reports conflicts, reusable mechanisms and defects, does not reopen institutional decisions without material new evidence and does not reduce the complete DMA target to the first increment. Regression is coordinated across WC-229, WC-230 and WC-231.

## Read-back and investigation results (WD-39, WD-40)

Source `origin/main` `eef75e34d` (no later commits). Findings that change this contract: **no DMA price exists in the repository (deployed prices were not read and need verification)**; the configured minimum margin is a 55 percent seed (`SEED_UNCONFIRMED`); the margin formula is already on GST-exclusive revenue and the Thread Catalog markup is a cost buffer (not profit); **no measured cost, payment-fee or refund-cost rate exists**; the Starter package is thin under the catalogue's marked-up infrastructure share; **no allowance-grant path exists** (P6.1 builds it); **per-activity ceilings are not enforced** (P6.1 builds enforcement); two automatic image attempts already exist; minute-level pro-rata already exists; D2 terminates at period end with zero refund (WC-230); lesson text sits in the append-only ledger and cannot be selectively erased, no consent gate exists, the export omits learning data (WC-231). Unresolved items are preserved in `registers/commercial-assumptions-register.csv`; nothing is assumed.

## Acceptance coverage

Every story, and every corrective-contract story, is bound to fixtures, mechanisms, expected outcomes, failure cases and an evidence location (`registers/story-acceptance-binding.csv`: 69 rows, 63 ADEQUATE with at least one positive and one failure case, 6 governance completion evidence: P0.1 to P0.4, P2.4 and WC230-S09, which are not tests). Acceptance specifications are `registers/csa-acceptance-traceability.csv` (384 rows; AC001 to AC013 are OPEN_UNBOUND and AC059 to AC062 are REPLACED, so neither counts toward executable coverage; the 14 verified replacement cases WC229-T-EARLY-01 to 14 await research-author mapping), and every story is broken into atomic obligations bound to specific cases (`registers/atomic-obligation-register.csv`, `wc229-acceptance-coverage-report.md`). Mechanism paths are locations the implementation will author.

## Corrective contracts and coordinated programme

WC-230 (lifecycle) and WC-231 (learning-ledger text storage, selective erasure, chain and matching) keep separate requirements, authority and closure evidence and are planned and regression-tested with this contract as one programme. P6.6 consumes WC-230 S01 to S04 and S06 to S08; WC-230 does not depend on P6.6; WC230-S05 depends on P6.11; P4.6 and P4.7 depend on WC-231. The machine-checked graph and closure sequence are `wc229-cross-contract-dependency-graph.md`.

## Canonical Requirement Index

| ID | Requirement |
|---|---|
| WC229-R001 | P0.1 every competency and skill bound to current source, version and test |
| WC229-R002 | P0.2 actual package, tax, rate and cost read-back, no assumed entitlement |
| WC229-R003 | P0.3 independent reviewers and sealed set fixed before any run |
| WC229-R004 | P1.1 capacity-aware diagnosis |
| WC229-R005 | P1.2 consent-filtered audience segments |
| WC229-R006 | P1.3 evidence-linked market and competitor view |
| WC229-R007 | P1.4 economics envelope with the fee inside the marketing budget |
| WC229-R008 | P1.5 presence audit without false completion |
| WC229-R009 | P1.6 brand voice and claims and rights review |
| WC229-R010 | P2.1 versioned monthly calendar for the actual window |
| WC229-R011 | P2.2 exact copy and text screenplay with digest binding |
| WC229-R012 | P2.3 image production with independent inspection |
| WC229-R013 | P2.4 video production decision |
| WC229-R014 | P3.1 exact approval binding and reapproval |
| WC229-R015 | P3.2 receipts, uncertainty reconciliation, sandbox only |
| WC229-R016 | P3.3 campaign accountability |
| WC229-R017 | P4.1 daily collection without mandatory model call |
| WC229-R018 | P4.2 metric identity, corrections and honest aggregation |
| WC229-R019 | P4.3 weekly and monthly reviews |
| WC229-R020 | P4.4 quarterly review |
| WC229-R021 | P4.5 experiments and verdicts |
| WC229-R022 | P4.6 persistent learning with applicability and supersession |
| WC229-R023 | P5.1 search, website, conversion and lifecycle work with explicit limits |
| WC229-R024 | P5.2 lead, reputation, referral and booking handoffs |
| WC229-R025 | P5.3 offer advice |
| WC229-R026 | P5.4 paid media design only |
| WC229-R027 | P5.5 rights, claims, accessibility and localisation |
| WC229-R028 | P6.1 cost attribution and the 60 percent floor |
| WC229-R029 | P6.2 entitlement preservation |
| WC229-R030 | P6.3 qualification across 20 businesses and the cross-model design |
| WC229-R031 | P6.4 lifecycle, migration and rollback |
| WC229-R032 | P6.5 security, consent and provenance |
| WC229-R033 | Architectural separation, non-compensable |
| WC229-R034 | Evidence-driven skill lifecycle through existing admission (reuse, extend, consolidate, add, replace, retire; ADR-064, ADR-071); no parallel catalogue, engine, store, scheduler, billing component or evaluation framework |
| WC229-R035 | Traceability registers complete: every competency, skill, cell, case and research artifact dispositioned |
| WC229-R036 | Simulation obligations carried as explicit implementation gates; simulation is not qualification |
| WC229-R037 | WC-228 and research obligations stay open and separate |
| WC229-R038 | Approval and spend boundaries: no paid call, write, deployment or activation without written authority |
| WC229-R039 | P0.4 institutional bindings complete, CE fitment and principle conformance shown, decision packages recorded |
| WC229-R040 | P1.7 target employed capability inventory declared in phases with tests |
| WC229-R041 | P1.8 skill composition and intermediate-failure recovery |
| WC229-R042 | P1.9 expertise assets and communication intelligence |
| WC229-R043 | P2.5 creative intelligence, blind-judged |
| WC229-R044 | P2.6 multimedia target, phased, no entitlement without capability |
| WC229-R045 | P3.4 channel operations matrix and publication pre-validation |
| WC229-R046 | P3.5 campaign operating lifecycle |
| WC229-R047 | P4.7 closed loop, one original reconciliation plus governed chain, goal-revision matching and commercial learning evidence levels (through WC-231) |
| WC229-R048 | P6.6 employment lifecycle behaviour per state, conforming to C-038 and AD-014 through WC-230 (CM-17 to CM-22) |
| WC229-R049 | P6.7 commercial lifecycle, tax basis and exactly-once cost attribution |
| WC229-R050 | P6.8 packages, entitlement versus margin: feasibility spike only (CT-C01 to CT-C09) |
| WC229-R055 | P6.11 production pooled capacity, exposure-based pacing, cost events, hold-only estimate, top-up lots, uncertain exposure that persists, late-success quarantine (CM-05 to CM-16) |
| WC229-R051 | P6.9 customer experience, observability and deployment design |
| WC229-R052 | P6.10 qualification depth, non-compensable failures, cross-model protocol, estimate, predecessor gates |
| WC229-R053 | Target, increment and execution authorisation kept separate; the target specification is complete before an increment is authorised |
| WC229-R054 | Execution methodology EM-1 to EM-10: strategic plan before code, cohesive workstreams, requirement-level accountability, consolidated Docker programme, qualification after deterministic gates, PIE ownership of the outcome; coordinated with WC-230 and WC-231 |

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** YES

| # | Rule | Met by requirement | Exemption (reason) |
|---|---|---|---|
| 1 | Reuse first | WC229-R034 | |
| 2 | The agent decides | WC229-R004 | |
| 3 | Observe before asking | WC229-R006 | |
| 4 | Speak the owner's language | WC229-R027 | |
| 5 | Simulate | WC229-R030 | |
| 6 | Act inside the Decision Space | WC229-R038 | |
| 7 | Improve | WC229-R022 | |
| 8 | Two windows, one channel | WC229-R019 | |
| 9 | The WAOOAW factor | WC229-R010 | |
| 10 | The constitutional shell holds | WC229-R014 | |

## Definition Of Done

Every story closed in the register with Docker test evidence at the recorded commit; each paid or live item only inside a separately authorised ceiling; architectural separation (R033) holding at each gate; the registers and ledger updated by the verifying run, never by merge; independent review of work products where a story names it; the 60 percent floor and entitlement tests green; open research gaps and WC-228 obligations still listed as open. Author review, Founder handoff and a prepared pull-request body through `scripts/prepare_pr_body.sh`.

## Stop Conditions

Stop and report if: a story needs a new service, store or engine; a core would hold DMA-specific material; the cap or an entitlement cannot be enforced without changing a package or policy; an unavailable component, sandbox lift, paid call or live write would be needed; a Founder or architect decision above is unanswered; measured cost exceeds the cap; two reruns of a gate fail without a root cause; or a claim would exceed its evidence.

## Author Review

`validation/evidence/wc229/wc229-final-author-review.md` (revision 3, controlling); the earlier reviews `wc229-author-review.md`, `wc229-cba-response-author-review.md`, `wc229-ea-response-author-review.md`, `wc229-csa-response-author-review.md`, `wc229-ca-response-author-review.md` and `wc229-founder-package-author-review.md` are history.

## Simulation

`validation/evidence/wc229/wc229-contract-simulation.md` and `.json`, produced by `scripts/professional_evaluation/wc229_contract_simulation.py`.
