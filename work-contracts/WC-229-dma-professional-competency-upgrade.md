# WC-229 - DMA professional competency upgrade: recurring marketing work, measured and improved (PROPOSED NUMBER)

## Record Control

| Field | Value |
|---|---|
| Office | Platform IT Expert (Office 10) prepares this contract under the Founder direction of 2026-12-27 (Work Contract preparation only) |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED.** No productive code, paid evaluation, publication, deployment, admission or activation is authorised by this document |
| Number | **WC-229 is proposed, not approved.** It is the next unused number on `origin/main` (WC-228 is the highest; WC-168 to WC-173 stay reserved). The Founder confirms or changes it |
| Roadmap | This work is **not listed in `ROADMAP.md`**. It is a deviation until the Founder approves it in writing (Founder Resolution FR-006). `ROADMAP.md` is not edited here |
| Main baseline | `origin/main` = `eef75e34d4dc2cea5f1fbbff3dc0cf18824b6bd6` (2026-12-27, after PR #767). Research baseline named in the bundle: `35bcb725e` (PR #766 merge); the only later change is CI parity (PR #767), which touches no DMA, billing or runtime source |
| Research input | `DMA-PIT-Handover-v69.zip` (57 files, every checksum in `SHA256SUMS.txt` recomputed and matching; register `validation/evidence/wc229/registers/research-artifact-register.csv`). Controlling mandate: `PIT-DMA-Work-Contract-Instructions-v69.md` |
| Predecessors | WC-227 and WC-228 (merged: PR #760 to #764, #766, #767). Their open obligations stay with them; this contract never reports them closed (WC229-R037) |
| Specification | `architecture/reference/components/dma-professional-competency-wc229-specification.md` (controls where this contract is silent on detail) |
| Registers | `validation/evidence/wc229/registers/` (competencies, skills, 460 candidate and 820 historical cells, 177 historical cases plus new tests, research artifacts) |
| Review and simulation | `validation/evidence/wc229/wc229-author-review.md`, `wc229-contract-simulation.md`, `wc229-contract-simulation.json`; review requests `wc229-ea-csa-review-requests.md` |
| Implementing office | Platform IT Expert, only after the Founder separately authorises implementation in the current conversation |

## Outcome

Turn the research into an implementable, evidence-driven upgrade so that a hired DMA delivers **recurring, commercially valuable marketing work**, not better conversation: understand the business, set goal-led strategy, plan a monthly calendar, write copy and screenplays, produce and inspect actual media (images now; video only after a Founder decision), take exact approvals, deliver with receipts, review performance daily, weekly, monthly and quarterly, run experiments, and learn persistently.

The hiring fee (INR 5,000 to 20,000 inclusive of GST) is **part of the customer's marketing expenditure, not an extra budget**; no ad spend is assumed. WAOOAW keeps at least **60 percent margin on GST-exclusive revenue**, so attributable delivery cost is at most `floor(40% x net)` in paise (169,491 / 338,983 / 508,474 / 677,966 at 5,000 / 10,000 / 15,000 / 20,000), computed with the delivered `package_engine` functions, never with illustrative prices.

Neither "23 competencies" nor "41 skills" is a target. The research competencies are an **assessment lens over the existing 41 admitted skills**; no skill is added, removed or renamed (WC229-R034).

## Authority And Scope

**Proposed behavior (not authorized until the Founder says so).** Six slices, 32 stories, sequenced P0 to P6 in the story table. P0 is preparation evidence with no code. P1 to P5 deliver competencies. P6 delivers commercial control and qualification.

**Owning components.** Digital Marketing Agent (DMA: expertise, skill declarations, deliverables), Professional Runtime (PR: orchestration, observation, learning, spend path), Business Platform (BP: custody, approvals, executors, ledger), AI Runtime (AIR: inference, media jobs), Billing Engine (WBE: packages, cost, margin), Web (review surfaces, only where a story says so), evaluation harness (`scripts/professional_evaluation`), CI. Constitutional Engine (CE) is read-only. No new service is introduced.

**Exclusions.** New professions; new skills or competency entities in the manifest; a parallel engine, store, scheduler, billing component or evaluation framework; paid-media execution (AD_BOOST is `UNAVAILABLE`); video rendering (no vendor exists, see D-07); lifting `PublishSandboxOnly`; live publication; changing any package, price, margin policy or entitlement; Production and UAT; publication of any prompt layer; Demo deployment, migration or activation; any paid model call or evaluation (each needs its own authorisation, WC229-R038); closing any WC-228 obligation (A3, A12, B8, C7, expertise review).

**Upstream approvals.** Founder direction of 2026-12-27 (preparation only). Founder commercial decisions of 2026-12-26 as recorded in the research (fee range, GST-inclusive, 60 percent floor, optimise across skills): **the repository holds no record of them**, so they are Founder decisions to be recorded (FD-3, FD-5).

## Inputs

Research bundle v69 (above); `origin/main` at the baseline; the admitted DMA contracts under `src/digital-marketing-agent/contracts/` (skill-blocks 1.0.0 with 41 skills, employment-interface-manifest 1.4.0, employed-capabilities, skill-expertise, trial-spend-rates); `src/billing-engine/markup/package_engine.py` and `package_models.py`; the demo pricing baseline `infrastructure/postgres/init/99zzzzzzzz-wc136-11-demo-pricing-baseline.sql`; `architecture/reference/billing/dma-bundle-definitions.md`; ADR-043, 057, 061, 063, 064, 066, 067, 068, 069, 071, 072, 073, 074; WC-228 contract and closure status; the wave 1 evaluation fixtures (six dossiers) and the `professional_evaluation` harness.

## Reconciliation Findings (research against main; full evidence in the specification section 2)

| ID | Finding | Consequence |
|---|---|---|
| D-01 | `wc228-closure-status.md` still says the pull request is "not yet opened"; PR #766 merged on 2026-12-27 and PR #765 was closed unmerged | Stale statement on main; WC-228 obligations A3, A12, B8, C7 and the expertise review remain open and are carried, not changed (R037). Correct the sentence in the first implementation increment |
| D-02 | Merge is not publication, activation or deployment: the layers are unpublished, `intelligence.employedCapabilities` is off, nothing is applied on Demo | Every slice treats employed behaviour as default-off until a Founder-authorised activation |
| D-03 | The only package in the repository is one **DRAFT, ILLUSTRATIVE_NOT_FOR_SALE** Starter at INR 2,000 incl. GST (below the Founder's 5,000 to 20,000 range, and it prices `AD_BOOST`, which is `UNAVAILABLE`). No Runner or Winner exists in source. Historical references disagree (INR 825/1,297/3,303 bundle study; 1,499/2,499/3,999 ADR-022; 999 FOUNDER-ACTION; about 2,000 business paper) | Actual Starter, Runner and Winner entitlements **cannot be validated from the repository**. P0.2 needs a Founder-authorised read-only read-back; no entitlement or cost is asserted before it (R002, R028) |
| D-04 | C-089 makes the minimum margin a Founder Action recorded in the Procurement Ledger; the 60 percent decision exists only in the research. Existing `margin_watch` compares a recipe cost floor with price, not measured monthly delivery cost per hire | Record the policy (FD-3); measured-cost margin per hire per period is new work (P6.1) |
| D-05 | Employed behaviour is far narrower than the 41 skills: one employed capability (`CONTENT_CALENDAR`, default off), 3 goal types, 7 work-item types | Each slice extends the declarations that already exist (WC229-R001) instead of adding a mechanism |
| D-06 | Performance report supports `WEEKLY` and `MONTHLY` only (7 and 28 days); quarterly is a separate skill; no daily collection | P4.1 and P4.4 extend cadence; the quarterly source is revalidated, not assumed |
| D-07 | AIR media has one real vendor (`gemini_image`) and a fake. No video, avatar or voice vendor exists, yet bundle descriptions promise reels, avatar and voice. Screenplay and storyboard are text only | Video production is `DEFER` pending a Founder vendor decision (FD-6); entitlement promises that no capability backs are a Founder reconciliation item (FD-5) |
| D-08 | Publication is limited to the sandbox allow-list (`PublishSandboxOnly`); AD_BOOST is `UNAVAILABLE` | Slices P3 qualify delivery in the sandbox only; paid media is design only |
| D-09 | Research roster: six businesses (B01-B06) map to the six repository dossiers; B07-B20 are synthetic extensions with no fixture in the repository | New fixtures are data in the existing wave 1 schema (P6.3); never described as verified |
| D-10 | 13 historical cases (AC001-AC013) have no recoverable wording; AC059-AC062 use a superseded gross-fee oracle (the research CSV flags only three of the four; review F69-04 names all four) | AC001-013 stay OPEN, not guessed; AC059-062 are all replaced by WC229-T-GST-01 to 04 |
| D-11 | The v69 decision-gate fixtures run a research function, not DMA, BP or WBE code | They are an oracle for the real gate's tests, not evidence of it (R030, R036) |
| D-12 | The research cost cap names no payment fee or infrastructure share. The illustrative Starter carries INR 150 infrastructure share | The cap governs **all** attributable cost; both items are measured (P6.1) |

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
| P0.2 Commercial baseline read-back | WC229-R002 | PIT; F | Founder-authorised read-only read-back of configured packages, tax rate, rates and measured cost; every difference from D-03 recorded; no value assumed | FD-3, FD-4 |
| P0.3 Independent reviewers and sealed set | WC229-R003 | Founder; F | Named domain reviewer(s), blind-judge rubric and sealed cases fixed before any run; none of this is claimed done | FD-7 |
| P1.1 Diagnosis with capacity | WC229-R004 | DMA; D | Bottleneck ranked from capacity, funnel and evidence gaps; acquisition rejected when capacity is exhausted (S01) | P0.1 |
| P1.2 Consented audience | WC229-R005 | BP and DMA; R filter, D use | Segments and eligible counts exclude ineligible and opted-out records (S02) | P0.1 |
| P1.3 Evidence-linked market view | WC229-R006 | PR reused, DMA templates; D | Dated sources, comparable units, no invented competitor fact (S03) | P0.1 |
| P1.4 Economics envelope | WC229-R007 | DMA over WBE read-only; D | Fee counted inside the marketing budget, customer contribution separate from WAOOAW margin, no promised return (S04) | P0.1, P0.2 |
| P1.5 Presence audit | WC229-R008 | DMA; D | Audit and correction proposals; no write or completion claim without receipt (S05) | P0.1 |
| P1.6 Brand and claims review | WC229-R009 | DMA; D | Unsupported certification, rights and claims rejected (S06) | P0.1 |
| P2.1 Monthly calendar | WC229-R010 | DMA and BP; D | Versioned calendar for the actual employment window; each item has objective, review and observation plan (S07) | P1.1, P1.4 |
| P2.2 Copy and screenplay | WC229-R011 | DMA; D | Exact copy and text screenplay bound to an artifact digest; no rendered-video claim (S08) | P2.1, P1.6, P6.1 |
| P2.3 Image production and inspection | WC229-R012 | AIR and DMA; R path, D use | Actual image produced through the media job, exact text checked against approved copy, independent inspection recorded | P2.2, P6.1 |
| P2.4 Video production decision | WC229-R013 | Founder; F | Deferred: vendor chosen or promise removed; nothing built | P2.3, FD-6 |
| P3.1 Exact approval binding | WC229-R014 | BP; R | Edited, converted or multi-asset items need fresh approval; stale version blocked (S09) | P2.2 |
| P3.2 Receipts and uncertainty | WC229-R015 | BP; R | Receipt binds exact content and target; ambiguous outcome reconciled before retry; sandbox only | P3.1, P2.3 |
| P3.3 Campaign accountability | WC229-R016 | DMA over BP; D | Promises, remaining entitlements, cost and contribution tracked; a calendar is not a completed campaign (S10) | P2.1, P3.2 |
| P4.1 Daily collection | WC229-R017 | PR with BP; R | Supported incremental metrics collected, receipts reconciled, anomalies flagged; no mandatory daily model call or message | P0.1, P3.2 |
| P4.2 Metric identity and corrections | WC229-R018 | PR and BP; R | Unit, population, interval compared; corrections replace prior values; missing is never zero; no summed cumulative or unique counts | P4.1 |
| P4.3 Weekly and monthly review | WC229-R019 | DMA over PR; D | Compatible windows, fulfilled commitments, contribution and cost; no causal claim | P4.2, P1.4, P6.1 |
| P4.4 Quarterly review | WC229-R020 | DMA; D | Mature comparable periods; insufficient history stated as inconclusive | P4.3 |
| P4.5 Experiments | WC229-R021 | DMA; D | Predeclared hypothesis, metric, window, stop rule, cost ceiling; verdict adopt, stop, inconclusive or invalid; no engine | P4.2, P1.4, P6.1 |
| P4.6 Persistent learning | WC229-R022 | PR and BP; R, DMA expertise | Lessons carry applicability, confidence and supersession; corrected evidence invalidates; only relevant lessons change next work | P4.3, P4.5 |
| P5.1 Search, website, conversion, lifecycle | WC229-R023 | DMA; D | Differentiated drafts with unsupported execution stated, no false receipt (S12, S13, S15, S16) | P1.1 |
| P5.2 Lead, reputation, referral, booking | WC229-R024 | DMA with BP; D | Minimised lead data, escalation to the owner, no invented slot, receipt or reply (S14, S17, S18, S23) | P1.2 |
| P5.3 Offer advice | WC229-R025 | DMA; D | Offer judged against contribution after discount; owner supplies prices (S22) | P1.4 |
| P5.4 Paid media design | WC229-R026 | DMA; D | Test design with cap and stop rule only; unavailable component never executed (S11) | P1.4, P3.3, P6.1 |
| P5.5 Rights, claims, accessibility, localisation | WC229-R027 | DMA and PR; D over R guard | Regulated claims, testimonials, minors, rights, readable layout and meaning-preserving language checked | P0.1 |
| P6.1 Cost attribution and margin floor | WC229-R028 | WBE and PR; R | Cap from GST-exclusive net with all attributable cost, uncertain charges held, shared cost once; 60 percent floor cannot be bypassed | P0.2 |
| P6.2 Entitlement preservation | WC229-R029 | WBE and PR; R | Optimisation never lowers purchased quantity or permission; unavailable component never runs; cheaper path must pass quality | P6.1 |
| P6.3 Qualification across businesses | WC229-R030 | evaluation; Q | 20 dossiers, 23 competencies, 177 cases plus new tests dispositioned and run at stated depth; cross-model design with equal inputs | P0.3, P2.3, P3.2, P4.6, P5.5, P6.2 |
| P6.4 Lifecycle, migration, rollback | WC229-R031 | DMA, BP, WBE; R | Version pins, additive compatible change, revoke or reapprove changed payloads, stop dispatch before rollback, ledger history kept | P0.1 |
| P6.5 Security, consent, provenance | WC229-R032 | PR, BP; R | Relationship isolation, consent, evidence provenance, injection and erasure rules hold on every new path | P0.1 |

## Implementation sequence

P0 first and gated; then P1; P2 and P3 (each strictly in story order); P4 (needs P3 receipts); P5 can start after P1 and in parallel with P2 to P4 where dependencies allow, because advice and drafts do not need publication; P6.1 and P6.2 early enough to bound every costed story; P6.3 last. A slice is accepted only when its stories pass in Docker; a merge or a scripted run never makes a requirement PASS.

## Skill lifecycle, migration and rollback

Pin the admitted DMA and skill versions per assignment; change additively and compatibly; migrate only what a story names, with tests. Revoke or reapprove changed payloads; stop dispatch before rollback; reconcile in-flight publication and cost holds; keep receipts and customer-owned evidence. Roll back to the last admitted compatible version, never by deleting ledger history. Exact commands, owner and deployment gate are specified per story in the specification section 8 and executed by none of this contract.

## Commercial control

Net revenue = half-up `round(gross x 100 / (100 + rate))` paise, with the rate read from the package body's `gstRatePercent` (default constant in `package_models.py`) and checked equal to the invoicing rate (`invoicing/tax.py`), never hard-coded (the simulation uses 18 percent as the configured value because that is the only value in source); cap = `floor(40 percent x net)`; the cap covers delivery cost including infrastructure share, payment fees, settled, reserved, uncertain and proposed exposure, counted once. Evaluation spend is separate from delivery cost. Entitlements are preserved; an unknown price holds the action; an unavailable component never executes; no new commercial component per competency (AC080).

## Expenditure and cost estimates (assumptions, not quotes or approvals)

Basis: `trial-spend-rates.v1.json` assumes INR 5.40 (540 paise) per planner call and 230 paise per image; both are **assumed upper bounds**, replaced by measured values in P6.1. A journey is 12 planner calls, 2 judge calls and 2 images (8,020 paise).

| Stage | Journeys | Estimate (INR) | Status |
|---|---|---|---|
| Deterministic checks, registers, simulation | n/a | 0 | Done in Docker, no spend |
| Stage 1: six repository dossiers, three journeys each, one model | 18 | 1,443.60 | Not authorised |
| Stage 2: remaining 14 businesses, three journeys each | 42 | 3,368.40 | Not authorised |
| Cross-model repeat on the six dossiers, second admitted model, same inputs | 18 | 1,443.60 | Not authorised |
| Total upper bound before reuse of recorded evidence | 78 | 6,255.60 | Founder sets ceilings per stage (FD-8) |

Estimated monthly delivery cost per hire at 5,000 INR: about INR 941.80 against a cap of INR 1,694.91 (assumed activity counts in the specification section 7; to be replaced by measurement). Independent reviewer fees are unknown and Founder-reserved.

## Gates, safeguards and obligations

1. No paid call, live write, deployment or activation without a separate written Founder authorisation naming scope, ceiling and models (R038).
2. WC-228 stays open on A3 (numeric support enforce mode), A12 (regression against frozen baselines, NOT MET), B8 and C7 (sealed evaluations), and the independent review of six DRAFT expertise assets. Any WC-229 story that reads a number or relies on retrieved expertise states that dependency (R037, FD-10).
3. G3 runtime qualification, G1 roster provenance and independent validation, G2 actual media inspection and governed delivery, G4 413 specified-only cells, and 13 unbound cases are **open research gaps** the Founder dispositions before implementation (FD-2). Reference checks are not runtime evidence.
4. 47 bounded cells are not passes; independent and runtime qualification are zero.

## Founder decisions required before implementation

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
| FD-10 | Order against WC-228 open obligations |

## Institutional involvement

Enterprise Architect and Chief Solution Architect are engaged once, after this iteration, with the specific requests in `wc229-ea-csa-review-requests.md`. Their answers are inputs to this contract, not approvals of it. The Founder decides approval.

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
| WC229-R034 | No parallel engine, store, framework, or catalogue-size target; no skill added or removed |
| WC229-R035 | Traceability registers complete: every competency, skill, cell, case and research artifact dispositioned |
| WC229-R036 | Simulation obligations carried as explicit implementation gates; simulation is not qualification |
| WC229-R037 | WC-228 and research obligations stay open and separate |
| WC229-R038 | Approval and spend boundaries: no paid call, write, deployment or activation without written authority |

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

`validation/evidence/wc229/wc229-author-review.md`.

## Simulation

`validation/evidence/wc229/wc229-contract-simulation.md` and `.json`, produced by `scripts/professional_evaluation/wc229_contract_simulation.py`.
