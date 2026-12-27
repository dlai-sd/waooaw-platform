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

The 23 competencies keep the research identifiers S01 to S23. Input, output and discriminator for each are those of `G5-v68-competency-traceability.csv` and `G1-v64-competency-challenge.md`; this table adds the repository binding. The full mapping to the 41 skills is `registers/skill-register.csv`. **A competency is an assessment lens; it is not itself a manifest entity.** Skills are reused, extended, consolidated, added, replaced or retired only through the existing admission mechanisms (section T2); no skill count or identity is frozen.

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

Assumed monthly activity for one hire (A, superseded by the entitlement-derived workload model in section T16.2; kept for continuity): 123 planner calls (conversation 40, diagnosis 6, calendar 6, copy 24, screenplay 4, image inspection 12, weekly reviews 12, monthly review 5, quarterly share 2, experiments 6, lessons 6), 12 images, illustrative infrastructure share INR 150, payment fee 2 percent of gross (assumed). At the `trial-spend-rates` upper bounds (540 paise per call, 230 per image) the model cost is 66,420 + 2,760 paise; total at 5,000 INR is 94,180 paise against a 169,491 cap (headroom 75,311). Every figure is an assumption, not a price.

**Open and Founder-reserved:** actual Starter, Runner and Winner entitlements and prices (D-03); whether hire fees 5,000 to 20,000 map to the three packages; the reels, avatar and voice promises (D-07); the payment-fee and infrastructure-share basis.

## 8. Lifecycle, migration and rollback per story class

| Class | Pin and change | Migration | Rollback | Owner and gate |
|---|---|---|---|---|
| DMA expertise and skill declarations | Pin skill and layer versions; additive; no identity change | In-flight work items keep their pinned version until closed | Re-pin the previous admitted version; layers stay unpublished until the Founder publishes | PIT; Founder publication |
| Employed-capability declaration | Add capabilities behind `intelligence.employedCapabilities` | None | Switch off | Founder activation |
| BP ledger and lesson fields | Additive columns or documents, compatible reads | Backfill only by a named story with tests | Stop writers, keep history, read old shape | PIT with BP owner; Founder |
| Cadence and collection | New schedule entries, default off | None | Disable the schedule; collected facts stay | PIT; Founder activation |
| Cost attribution and margin enforcement | Cost events recorded first; enforcement ships ON for every cost-bearing capability | None | **Switch the cost-bearing capability off (fail closed). Never switch enforcement off or to report-only while a cost-bearing capability is on** (section T16.4) | PIT; Founder |
| Approvals and executors | No behaviour change; qualification only | None | None needed | PIT |

Before any rollback: stop dispatch, list affected approvals and scheduled items, revoke or reapprove changed payloads, reconcile in-flight publication and cost holds, preserve receipts. Exact commands are written per story when it is authorised; none is executed by this contract.

## 9. Open architectural questions

Raised to the Enterprise Architect and Chief Solution Architect in `validation/evidence/wc229/wc229-ea-csa-review-requests.md`; this specification does not redesign the six cores and proposes none.

## 10. Implementation gates carried from the simulation

Every item the simulation could not prove is a gate, not an assumption: real aggregation, gate and cost code (not the reference oracle); media quality and independent inspection; atomic reservations and uncertain-charge reconciliation under concurrency; actual cost and token measurement; blind judging; cross-model comparison with matched inputs; Demo behaviour of every default-off switch; publication receipts in the sandbox; actual packages and entitlements.

---

# Part II. Target DMA professional specification (revision 2, 2026-12-27)

Part II answers the independent review F01 to F40 (`tests/WC-229-independent-review-F01-F40.md`; disposition in `validation/evidence/wc229/registers/finding-disposition.csv`). It amends this specification; it does not replace the admitted DMA agent specification `architecture/reference/agents/digital-marketing-agent.md` (v3.1, digest bound in the employment manifest), which stays the source of the existing 41-skill catalogue. Evidence marks: **R** read in source at the baseline; **A** assumption; **D** decision needed from a named authority. File paths cite the baseline `eef75e34d`.

## T1. Target, increment and authorisation are three different things

| Layer | What it is | Where it lives | Who decides |
|---|---|---|---|
| **Target professional** | Everything the employed DMA should be: identity, responsibilities, capabilities (including video, avatar, voice, paid marketing), lifecycle, commercial model, governance, qualification | This Part II, section T6 inventory, registers | Founder accepts; EA, CSA and the commercial authority review their parts |
| **Implementation increment** | The subset of the target a Work Contract authorises to build now: WC-229 stories | Contract story table, with the target phase of each capability in T6 | Founder authorises each increment in writing |
| **Execution authorisation** | Founder-controlled acts: paid calls, publication, sandbox lift, deployment, activation, admission, pricing | Contract section "Founder decisions" and R038 | Founder only |

Deferring a capability to a later increment never removes it from the target. A target capability with no vendor, connector or approval today is marked **TARGET, PHASE n, BLOCKED ON <decision>**, with its full requirements in this Part.

## T2. Professional identity, responsibilities and the skill lifecycle (F01, F02)

**Identity (R).** DMA is the digital marketing professional for local and small businesses: agent type `DIGITAL_MARKETING_LOCAL_SERVICE`, specification v3.1, expert identity `contracts/expert-identity.v1.json`, 41 admitted skills (`skill-blocks.v1.json` 1.0.0), employment interface manifest 1.4.0. It acts only through the platform: it proposes; the owner approves exact payloads; BP custodies; executors act; CE is final.

**Responsibilities.** The 23 competencies S01 to S23 are the working responsibility set (A: research-provisional, not independently validated). Each is a target responsibility; section T6 gives its capability, trigger, output and authority. The set may change by evidence.

**Skill lifecycle (no freeze).** The admitted manifest is the only skill source (ADR-064); the BP `skills` row is the copy admitted at assignment; kinds are closed but payload types are not (ADR-071 section A.1: *"A new behaviour of the platform needs a kind; a new thing for an existing behaviour needs only a payload type"*). A skill may be **reused, extended, consolidated, added, replaced or retired** by a versioned manifest change that passes the existing admission, with these rules: (1) the change is justified by evidence recorded in the candidate register below; (2) a replaced or retired skill keeps its lineage and in-flight work completes on its pinned version; (3) a new stable skill id or a new proposal **kind** is an ADR-071 amendment (Enterprise Architect); a new payload type is a DMA governed asset (no amendment); (4) no second catalogue is created; (5) the Founder admits and activates.

Candidate register (evidence-driven starting points, none approved; evidence listed is what exists, the test is what would justify the action):

| Candidate | Proposed action | Evidence in hand (R) | Evidence still needed |
|---|---|---|---|
| Account setup and health + presence builder + presence repair (three skills, one responsibility S05) | CONSOLIDATE or keep as phases | Three modules and payload sets (`skill_account_health.py`, `skill_presence_builder.py`, `skill_presence_repair.py`) | Overlap analysis of inputs and outputs; owner journey test |
| Screenplay, storyboard, visual and video content (S08) | KEEP, add platform-native creative skill if gap test fails | Text-only screenplay; image-only visual | Creative quality qualification (T8) |
| Experiment design (S20) | ADD payload type `EXPERIMENT_BRIEF` first; skill only if the creative-optimisation skill cannot host it | `CREATIVE_ROTATION`, `STOP_RECOMMENDATION`, `SCALE_RECOMMENDATION`, `PREDICTION_RANGE` payloads exist | Organic experiment scenarios failing on existing payloads |
| Marketing economics (S04) | EXTEND strategy and offer skills with an economics envelope payload | Goal calculator (`goal_composer.py`, `goal_benchmarks.py`), offer skill | Envelope scenarios from T16 |
| Daily observation (S19) | PLATFORM capability (PR/BP), not a skill | Observation framework (T12) | Source coverage gaps |
| Review cadence (S21) | EXTEND the performance skill to the T12 semantics; quarterly stays its own skill | `skill_performance_report.py`, `skill_quarterly_review.py` | Cadence tests |
| Lead management + local lead sources; reputation + crisis + feedback | KEEP; reconsider after qualification | Separate payload sets | Qualification overlap findings |

## T3. Is the delivered intelligence sufficient? (F03)

WC-228 mechanisms are reusable; the question is whether they satisfy this professional. From the closure status (`validation/evidence/wave1/wc228-closure-status.md`) and source:

| Professional requirement | WC-228 mechanism (R) | State | Gap for this specification |
|---|---|---|---|
| Plan from a confirmed goal | Goal-driven planner, goal composer, ask ledger | Delivered; offline proof; no live evidence with real confirmed goals | Live qualification with confirmed goals (T20) |
| Do not re-ask; economise questions | `ask_ledger.py` | Offline-proved on 5 recorded repeats; **no live evidence** | Live question-economy measure (A12) |
| Numerically supported statements | `numeric_support.py` | **Advisory (shadow) only**; enforcement not authorised (A3 open) | Enforce mode before any figure-bearing deliverable is accepted |
| Acquire and verify domain knowledge | `knowledge_acquisition.py`, `domain_knowledge.py`, `knowledge-policy.v1.json` (public HTTPS, 730-day freshness, 3 gaps, 4 pages) | Delivered; B8 sealed evaluation open | Sealed evaluation; competitor and social source classes are **not admitted** |
| Select, order and compose skills | `discovery.py`, `composition.py`, `skill_planning.py`, `skill_readiness.py` | Delivered with tests; C7 sealed evaluation open | Intermediate-failure recovery test (T7) |
| Expertise in answers | Six `DRAFT_NOT_REVIEWED` assets | Not consulted; **no proven benefit** | Independent review; benefit measure |
| Tone and naturalness | A9 candidate | **Not demonstrated** | Blind-judged tone dimension |
| Employed autonomy | Employed capabilities (one: `CONTENT_CALENDAR`), default off | Declared | Target inventory (T6) |
| A12 regression against frozen baselines | Runs recorded | **NOT MET** (overall pass; frozen "no dimension 0.3 lower" rule missed on tone and question economy) | Closure or Founder-accepted deviation before any intelligence claim |

Conclusion: the architecture is fit for reuse; the **intelligence is not yet qualified** for the new requirements. WC-229 therefore (a) builds nothing that depends on an unqualified predecessor claim, (b) treats A12, A3, B8, C7 and the expertise review as release gates (T20.5), and (c) adds only requirements whose evidence is deterministic or work-product based until those gates close.

## T4. Domain expertise and knowledge (F04)

Three kinds stay separate (WC228-R040): **industry knowledge** (public, sourced, verified at run time under `knowledge-policy.v1.json`), **professional expertise** (DMA layers and the six skill-expertise assets), **customer knowledge** (relationship facts, owner memory, lessons).

| Element | Specification | Status (R) |
|---|---|---|
| Expertise assets | One asset per responsibility area: governed text with applicability, claim class, evidence basis, reviewer, version, status (`DRAFT_NOT_REVIEWED`, `REVIEWED`, `ADMITTED`). Only `ADMITTED` assets are consulted | Six drafts exist; none admitted (`skill-expertise.v1.json`) |
| Discovery triggers | A knowledge gap is identified from goal, skill prerequisites or a refused claim; acquisition is bounded (3 gaps, 4 pages, 5 claims per page) | Delivered (`knowledge_acquisition.py`) |
| Applicability | An asset or sourced claim applies only to the stated business type, jurisdiction and risk class; a claim above its risk level is hedged, asked or routed to a qualified person (WC228-R019) | Delivered; B6 |
| Acquisition | Public sources by class; competitor, social and forum classes not admitted | Delivered; extension is a Founder policy amendment |
| Maintenance | Assets and sourced claims carry freshness; expired claims are not used; asset review cadence (proposed: each admitted asset reviewed at least every 12 months and on any rule change) | **No automated schedule found**; proposal D (Founder) |
| Qualification | Blind-judged knowledge accuracy and hedging on the 20 businesses (T20); independent reviewer signs a sample before an asset is `ADMITTED` | Open: FD-7 |
| Fixtures are not expertise | The 20 business fixtures test the professional; they are never loaded as expertise | Rule |

## T5. Communication intelligence (F06)

Existing, with source (R): repeated-question suppression (`ask_ledger.py`); fail-closed owner-facing gate (`engagement_policy.py`); proactive cadence default maximum three a week, enabled preference, pause and quota (`engagement_cadence.py`); platform-composed proactive notice capped at 240 characters (`engagement_notice.py`); owner points grounded in owner words, at most three (`owner_points.py`); 53 prompt layers (`contracts/prompt-layers`).

Target requirements (each is a blind-judged dimension in T20 plus deterministic checks): **tone** (warm, plain, never salesy; owner language and script; no jargon the owner did not use); **question economy** (at most one question per turn, only when the answer changes the next action, never what can be observed; target no repeated question across a conversation); **context** (uses relationship facts and corrections; states what it does not know); **proactive contact** (only for a reason the owner can see, inside cadence and consent, wording composed by the platform, never a message the owner did not approve); **customer interaction on the owner's behalf** (drafts only; the owner approves; handover when unsure); **failure to communicate** (a refusal explains the reason in plain words and offers the next step). A12's open tone and question-economy misses are the baseline these must beat.

## T6. Target employed capability inventory (F05, F11)

Autonomy levels: **A0** advice, **A1** draft for owner approval, **A2** execute the exact approved payload through an executor (sandbox allow-list until lifted), **A3** standing rule (never granted by this specification). Existing skills are from `skill-register.csv`; payload types are in `contracts/proposal-payloads` (145 schemas).

| ID | Capability (competency) | Trigger | Eligible actions | Output (payload type, R where named) | Max autonomy | Today (R) | Target phase |
|---|---|---|---|---|---|---|---|
| EC-01 | Diagnose (S01) | new hire, monthly review, material change | OBSERVE, ASK, PROPOSE | MATURITY_DIMENSION_FINDING, EVIDENCED_FINDING | A0 | skills exist; not employed-declared | 1 |
| EC-02 | Audience (S02) | segment need, campaign | OBSERVE, PROPOSE | AUDIENCE_ELIGIBILITY, AUDIENCE_PLAN | A1 | skill exists | 1 |
| EC-03 | Market view (S03) | goal, quarterly | OBSERVE, PROPOSE | COMPETITIVE_GAP_FINDING, SOURCE_TABLE_FINDING | A0 | skill exists; source policy limits | 1 |
| EC-04 | Economics (S04) | goal, offer, monthly | PROPOSE | economics envelope (new payload type) | A0 | gap | 1 |
| EC-05 | Presence (S05) | gap found, new account | PROPOSE | ACCOUNT_GAP_FINDING, SETUP_DRAFT_TEXT, REPAIR_DRAFT_TEXT | A1 (owner applies) | three skills | 1 |
| EC-06 | Brand (S06) | new hire, new claim | PROPOSE | BRAND_KIT_OPTION, BRAND_DRIFT | A1 | skill exists | 1 |
| EC-07 | Calendar (S07) | period start, revision | PROPOSE | CALENDAR_PLAN_NODE, CALENDAR_POST_DRAFT | A1 | **only employed capability (`CONTENT_CALENDAR`), default off** | 1 |
| EC-08 | Copy (S08) | calendar item | PROPOSE | SOCIAL_POST_CONTENT, PLATFORM_DRAFT | A1 | skill exists | 1 |
| EC-09 | Screenplay and storyboard (S08) | video planned | PROPOSE | STORY, PREVIEW, SKETCH | A1 | text only | 1 text; video 2 |
| EC-10 | Images (S08) | approved brief | PROPOSE, media job | MEDIA_BRIEF, FINAL_ASSET | A2 (render) | Gemini image; flag off by default | 1 |
| EC-11 | Video, avatar, voice (S08) | approved script | media job | MEDIA_ASSET_FOR_USE | A2 | **none** | 2 and 3 (T9) |
| EC-12 | Publish (S09) | approved item at slot | execute | publication receipt | A2 | Meta sandbox allow-list | 1 sandbox |
| EC-13 | Campaign (S10) | campaign brief | PROPOSE, WAIT | CAMPAIGN_BRIEF_PLAN, CAMPAIGN_CLOSING_DIGEST | A1 | skill exists | 1 |
| EC-14 | Paid media (S11) | owner wants a boost | PROPOSE | BOOST_PLAN, CREATIVE_ROTATION | A1 design; **A2 dormant** (E3 flag, counsel, memo) | `AD_BOOST` UNAVAILABLE | 3 |
| EC-15 | Search and answers (S12) | listing or page gap | PROPOSE | LOCAL_SEO_CONTENT, AI_ANSWER_CONTENT | A1 | skills exist | 1 |
| EC-16 | Website (S13) | audit | PROPOSE | SITE_PLAN, WEBSITE_PAGE_TEXT | A1 (owner applies) | skill exists | 1; site write phase 3 |
| EC-17 | Leads (S14) | inbound enquiry | PROPOSE | LEAD_REPLY_DRAFT, LEAD_TRANSITION_PROPOSAL | A1; A2 reply when executor on | skills exist; reply executor flag | 1; 2 |
| EC-18 | Conversion (S15) | traffic without enquiry | PROPOSE | CONVERSION_FINDING, CONVERSION_CONTENT | A0 | skill exists | 1 |
| EC-19 | Lifecycle (S16) | quiet customers, renewals | PROPOSE | LIFECYCLE_MESSAGE_DRAFT, EMAIL_DRAFT | A1; A2 outbound when executor on and consent | skills exist | 1; 2 |
| EC-20 | Reputation (S17) | new review or complaint | PROPOSE | REVIEW_REPLY_DRAFT, HOLDING_STATEMENT | A1; A2 public reply when executor on | skills exist | 1; 2 |
| EC-21 | Referral (S18) | after a job | PROPOSE | REFERRAL_PLAN, REFERRAL_ASK_DRAFT | A1 | skills exist | 1 |
| EC-22 | Measure (S19) | daily, receipt, correction | OBSERVE | PERFORMANCE_FINDING, SOURCE_CAPTURE | A0 | partial (T12) | 1 |
| EC-23 | Experiment (S20) | material uncertainty | PROPOSE | experiment brief (new payload type), PREDICTION_RANGE | A1 | gap | 1 |
| EC-24 | Review and improve (S21) | weekly, monthly, quarterly | PROPOSE | PERFORMANCE_REPORT_DIGEST, MONTHLY_DIGEST, QUARTERLY_REVIEW_DIGEST, LEDGER_LESSON | A0/A1 | weekly and monthly report; quarterly skill | 1 |
| EC-25 | Offer (S22) | promotion wanted | PROPOSE | OFFER_STRUCTURE | A1 | skill exists | 1 |
| EC-26 | Booking and commerce (S23) | owner wants bookings | PROPOSE | BOOKING_FLOW, SLOT_PLAN | A1; A2 hold and payment dormant (E4 flag) | skills exist | 1; 3 |

Employed declaration rule: each capability enters `employed-capabilities.v1.json` (skill id, version, operation, actions, trial-safety, owner-facing line) only with its tests, behind `intelligence.employedCapabilities`. Every row's trigger, actions and output become the declaration's content and the acceptance of story P1.7.

## T7. Skill composition and recovery (F07)

Existing (R): topological workstream ordering, cycle failure (`composition.py`); eligibility with pinned admission and closed reasons (`discovery.py`); prerequisites first, any-of groups, conflicts, replanning that drops stale unfinished steps and keeps completed work (`skill_planning.py`); readiness read from platform records, never self-declared (`skill_readiness.py`). Tests: `tests/professional-runtime/test_wc225_composition.py`, `test_wc225_discovery.py`, `test_wc228_skill_planning.py` (including a skill becoming unavailable during work).

Assignments (business jobs) the target must complete, each a composition over capabilities; **recovery rule** for any intermediate failure: the failed step is recorded with reason; dependants are held, not skipped; independent steps continue; the owner is told in plain words which part is blocked and why; no step is retried when its outcome is uncertain until reconciled; the plan is revised only by a successor version.

| Assignment | Composition | Intermediate failure and recovery |
|---|---|---|
| Month of organic marketing | EC-01, EC-04, EC-07, EC-08, EC-10, EC-12, EC-22, EC-24 | Image fails scan → text-only item proposed; publication uncertain → reconcile, hold dependants |
| Fill capacity (service business) | EC-01, EC-03, EC-07, EC-17 | Capacity unknown → ask once, hold acquisition |
| Reputation recovery | EC-20, EC-21, EC-22 | Complaint is clinical → hand over to owner |
| Offer launch | EC-25, EC-07, EC-08, EC-12, EC-23 | Offer unapproved → calendar items on hold |
| Quarterly review | EC-22, EC-24, EC-04 | Insufficient history → inconclusive, plan unchanged |

Gap: no named test for **execution failure of an intermediate skill** exists in the files read; story P1.8 adds it. Acceptance: a failing step in each assignment above yields the stated recovery and no false receipt.

## T8. Creative intelligence (F08)

Creative quality is a professional judgement, not a production check. Required decisions and their evidence:

| Decision | Specification | Check |
|---|---|---|
| Theme and subtheme | One master theme per campaign, weekly themes, post themes (existing payloads `MASTER_THEME`, `THEME_LEVEL`); each justified by goal, audience and evidence | Blind-judged relevance and distinctiveness |
| Brand differentiation | Every artifact states what makes this business's version different from its named competitors, using only sourced facts | Rejects generic copy that fits any business |
| Platform-native choices | Format, length, hook, caption style, hashtags and posting time chosen per platform with a stated reason; the same message across two channels needs distinct native form (AC052) | Per-platform rubric |
| Narration and visual storytelling | Script scenes, on-screen text, narration in the owner's language and script, shot list the owner can film; storyboard before any paid render | Blind-judged; meaning preserved in translation (AC067) |
| Commercial fit | Each item tied to a goal metric and an observation plan (field absent today: **`observationPlan` was not found in the contracts**) | Schema check |
| Evidence of quality | Work-product evaluation by blind judge on 0 to 2 scales for relevance, distinctiveness, platform fit, persuasion, brand and claim safety, accessibility; a human reviewer samples (FD-7) | T20 depth B |

Production checks (exact copy match, digest binding, scanner) are necessary and are in P2.2 and P2.3; creative intelligence is P2.5.

## T9. Multimedia target (F09)

| Capability | Target definition | Supported formats and limits (R where known) | Lifecycle | Admission requirements | Phase |
|---|---|---|---|---|---|
| Images and graphics | Platform-native images for posts and ads | JPEG for Meta; 4 MB stored ceiling (`rule_sets/media-output.v1.json`); label policy; fail-closed scanner (`safety.py`) | brief → estimate and hold → render → label → scan → proof → independent inspection → exact approval → deliver | Exists: Gemini image vendor, flag off by default | 1 |
| Carousel | Multi-asset post | **Not supported in source**; must be rejected before any provider call (AC033, AC025) until a multi-asset contract exists | as above per asset; one approval covers the set (AC019) | Publication contract extension (P3.4) | 2 |
| Short video (reels) | 15-second clips from approved script | Job kinds include clip (`models.py`); **no vendor adapter** (only a billing catalogue row, `thread-catalog.md`) | brief → script approval → storyboard preview → cost hold → render → label (clip kind exists in `ai-label.v1.json`) → video scan → inspect → approve → deliver | Vendor choice (FD-6), vendor-registry row, video scanner coverage, per-clip cost, counsel on likeness and music, EA-5 | 2 |
| Voice narration | Owner-language narration | Job kind voice; no adapter | script approval → render → label → inspect | Vendor, consent for any cloned voice, EA-5 | 2 |
| Avatar video | Owner or stock avatar speaking approved text | Job kind avatar; no adapter | as video plus **written owner consent for likeness** | Vendor, consent record, counsel, EA-5 | 3 |
| Print files | Flyers and cards | `print_plan.py` present in AIR media | brief → file → approval | Verify scope in P2.6 | 2 |

Costing (A, historical catalogue values, not prices): clip 1,725 paise, avatar minute 1,438 paise, image 230 paise; each is included in the tier workload model only when its phase is authorised (T16). Entitlements that promise reels, avatar or voice may not be sold until the capability exists (D, Founder FD-5, FD-6).

## T10. Channel operations matrix (F10, F12)

| Channel and operation | Target | Exists in source (R) | Formats and limits | Permission | Observation | Fallback when unavailable |
|---|---|---|---|---|---|---|
| Instagram feed image post | Publish exact approved post | Yes, sandbox allow-list (`PublicationContracts.cs`, `MetaPublishFamilyPreflight.cs`) | JPEG, 4 MB | Instagram connection and scopes | connected posting dates and counts, derived only | Draft and manual handoff, no published status (AC056) |
| Instagram carousel, reel, story | Publish | **No** | not defined | same | none | Disclose before the calendar commits; propose an alternative separately (AC020) |
| Facebook Page text post | Publish | Yes (text) | text | Page connection | none listed | as above |
| Facebook Page image or video | Publish | Not found | — | — | — | as above |
| Instagram and Facebook replies, DMs | Reply | Declared, not admitted (ADR-069) | — | consent, 24-hour class | — | Draft; owner posts |
| Google Business Profile | Listing fixes, review replies, posts | Observation (connected, live-only: rating, reviews, calls, directions); **no executor** | — | Google connection | live-only, 1-hour cache | Owner applies a prepared change |
| WhatsApp | Templates, reminders, owner notices | Platform-composed proactive notice; windows metered; executor families proposed | 240-character notice | consent, cadence, quota | delivery state | Portal alert, never a counted message the system cannot count |
| Email | Drafts; later send | Drafts only | — | consent, unsubscribe | none | Draft |
| Website | Audit, copy, change package | Advice only; site audit observation (24 h) | — | owner applies | audit facts, derived only | Owner or editor applies |
| YouTube | Public observation | Public counts, 12 h | — | public | derived only | — |
| Paid ads (Meta, Google) | Boost design; later execute | `AD_BOOST` UNAVAILABLE; spend plan dormant | — | wallet, counsel | — | Design only |

**Verified publication limits and the changes they imply (F12).** Source confirms: JPEG only for Meta; repeats return the stored receipt; failures reconcile from stored intent (`PublicationService.cs`). **Not found in source:** rejection of multi-asset requests, of non-JPEG assets before the provider call, and of over-length captions (research AC033, AC034, AC025). Therefore "qualification only" was wrong for publication: P3.4 adds pre-provider validation of format, asset count and caption limits with disclosed refusal reasons, and keeps the existing receipt and reconciliation behaviour (verified, not changed).

## T11. Campaign operating lifecycle (F13)

States and owners: **BRIEFED** (goal, audience, theme, cap, stop rule; owner approves brief) → **PLANNED** (calendar, assets, channels, observation plan; owner approves) → **IN_PRODUCTION** (assets rendered and inspected; exact approvals) → **SCHEDULED** (approved versions at slots) → **LIVE** (receipts recorded; daily observation) → **EXCEPTION** (stop rule, capacity change, uncertain receipt, owner stop, cost hold; dispatch stops, owner told) → **REVISING** (successor versions; prior approvals revoked or re-asked) → **CLOSING** (closing digest: promises, receipts, outcomes, cost, contribution, lessons) → **CLOSED**. Existing: `CAMPAIGN_BRIEF_PLAN`, `CAMPAIGN_CLOSING_DIGEST` payloads and the campaign skill. Transitions need owner act where an external effect follows. Acceptance in P3.5: every state has an entry rule, exit rule, owner, evidence and a failure path; a calendar is never reported as a completed campaign.

## T12. Observation coverage and period semantics (F14, F15)

Source-by-source (R, `observation/trial-observation-sources.v1.json`, `observation-source-rules.v1.json`, `cache.py`):

| Source | Metrics available (R) | Freshness | Retention | Budget |
|---|---|---|---|---|
| `site.audit` | page facts | 24 h | derived only | within 12 reads a relationship a day |
| `google.place_public` | public rating, counts | 1 h | place id only (terms) | same |
| `youtube.public` | public counts | 12 h | derived only | same |
| `google.connected` | rating, review counts and timing, reply rate, posting cadence, calls, directions | 1 h | live only | same |
| Instagram connected | posting dates and counts | — | derived only | — |

**Not available today (gaps):** post-level reach, views, saves, shares, enquiries and bookings from any platform; per-metric pagination handling; cumulative-counter handling. These become: (a) **owner-stated counts** asked once and kept as owner-stated, (b) **connected platform insights** as new observation sources added through the existing source registry (CSA data contract, R018), (c) **owner systems** (register, POS) by owner-supplied counts. Every metric record carries source, unit, population, interval, timezone, freshness, revision, aggregation type (CSA-3). Counters: incremental only; a reset yields unknown delta; unchanged yields measured zero; missing is never zero; incomplete pagination is partial.

**Period semantics (R: manifest `calendarConstraints` require IANA time zone and local-instant fold; `skill_performance_report.py` horizons are 7 and 28 days with a supplied period).** Employment period = the billing period (`billingPeriodDays` 30 in the package body) starting at hire, in the owner's IANA zone. Week = 7 days aligned to the period start. Monthly review covers the actual period, not a fixed 28 days; a partial first or last period is flagged and not compared with a full one. Calendar-month planning is allowed only as a label over the actual window (AC051). Quarter = three consecutive completed periods; fewer is inconclusive (AC104). Daily boundaries use the owner's zone; a local-time fold never double-counts.

Collection cost: reads are counted against the daily read budget; a fresh cache hit costs nothing; cost per read is a thread unit and is attributed (T15). Daily collection makes **no mandatory model call** (AC101).

## T13. Closed-loop learning (F16, F17, F18)

Loop: **objective and baseline → prediction and professional work → independent observation → evidence reconciliation → applicable lesson → changed subsequent work → independent outcome evaluation.**

| Transition | Owner and mechanism (R) | Evidence | Failure handling | Test |
|---|---|---|---|---|
| Prediction | skill proposes `PREDICTION` with a range; idempotent proposal key (`ImprovementLedgerService.cs`) | range required (`LedgerModels.cs`) | replay returns original | `WC213LedgerTests.cs` replay, validation |
| Independent observation | platform records result, not the agent | result outcome states replay, superseded, missing prediction | missing prediction stored unreconciled | same, missing-prediction case |
| Reconciliation | platform matches result to prediction; metric matching; later sequences of one event keep association; reconciled prediction not reused | tests: metric matching, duplicate result, corrected sequence | invalid reconciliation rejected | `WC213LedgerTests.cs` lines for each |
| Lesson | `LESSON` through the ledger; returned only if reconciled and not agent-stated | reconciliation id | excluded otherwise | ledger and `learning.py` tests |
| Application to reasoning | `lessons` and `corrections` are request fields (`reasoning_contract.py`); at most five each; same-relationship only | evidence ref = reconciliation | failed ledger read gives no guessed lesson | `learning.py` tests |
| Changed work and link | **Not found:** no link from an applied lesson to the later work product | — | — | **P4.7 adds** `appliedLessonIds` on the proposal and a check that a cited lesson was in the request |
| Outcome evaluation | independent result of the later work against its prediction | independent derivation | uncontradicted lessons only strengthen | P4.7 |

**Closed by existing evidence (F16):** prediction idempotency, matching, replay, supersession, corrected sequence, missing prediction (`WC213LedgerTests.cs`; service lines cited in the register). **Still to bind or add:** concurrent single-use prediction consumption (AC146), interruption after result insert (AC145), unit and work-item alignment beyond metric name (AC133, AC142, AC143), stored lesson **applicability, confidence, measurement scope and supersession (not stored today: persisted lesson fields are skill, text, hypothesis, outcome, reconciliation id, timestamp)** and an explicit contradicted-lesson filter (`learning.py` has none). The minimal compatible extension is the EA-3 question; **PIE position**: add optional fields to the lesson record, read-compatible, default null, applied only by P4.7.

Competing or invalidated lessons: a lesson whose reconciliation is superseded or whose evidence is corrected is excluded and, if already applied, the dependent plan is flagged for revision; an owner correction overrides an incompatible historical lesson (AC155); an owner preference is kept apart from a performance hypothesis (AC121).

**Commercial learning (F18).** "Improved" means a business-relevant outcome moved against a pre-declared baseline and guardrail, not engagement. Per business: outcome metric, unit, baseline window, target, guardrails (T12, G1 business table). Three evidence levels, never merged: **L-A mechanism** (deterministic: the loop behaves), **L-B work-product** (blind-judged: later work is better and cites the lesson), **L-C commercial** (a real pilot owner over at least two completed periods with matched windows, owner-confirmed outcomes). Only L-C may be called commercial improvement; synthetic evidence never can. L-C is Founder-reserved (named pilot owner).

## T14. Employment and commercial lifecycle (F31, F23)

> **SUPERSEDED IN PART by Part III (III.0, CM-17 to CM-22) and WC-230.** Termination, pause, suspension and downgrade rows that conflict with C-038 and AD-014 are history only. Kept for traceability.

Existing billing lifecycle (R): hire and renewal open period credit and units; pause credit applies to the next invoice, capped at 30 days; termination ends service at the paid-period end with no mid-period refund and unspent credit lapses; renewal keeps the locked price; unpaid renewal starts a grace period and replay does not extend it; terminating relationships do not renew; immediate upgrade records a prorated difference (`payment/lifecycle.py`, `lifecycle_policy.py`, `renewals.py`); customer controls for pause, resume, terminate, plan change (`LifecycleActions.tsx`); hire stages nothing until sources answer, then opens the setup grant (`EmploymentRelationshipService.cs`); induction requirements and setup checklist (`induction-requirements.v1.json`, `setup-checklist.v1.json`).

| State | Entry | What DMA does | In-flight work | Data and evidence | Commercial effect (R) |
|---|---|---|---|---|---|
| Trial | start trial, terms accepted | evaluation tools only, trial budget (ADR-072); no executors | none external | trial facts kept per policy | free, budget-capped |
| Hire and induction | paid hire | induction requirements; confirm profile and goals; connect accounts; setup grant | nothing external until connected and approved | profile confirmed by owner | period opens, units granted |
| Recurring employment | period start | operating cycle: plan, produce, approve, deliver, observe, review | per T11 | ledger grows | metered against allowance |
| Renewal | period end, payment ok | reassess, reconfirm goals, carry unfinished work and lessons | carried or closed with a digest | continuity (G1 cross-cutting) | locked price |
| Failed payment | renewal unpaid | grace: owner-facing reads and drafts only; **no cost-bearing generation beyond the grace allowance (proposal D)** | scheduled items hold | — | grace, then lapse |
| Pause (owner) | owner act, up to 30 days | stop dispatch and proactive contact; keep memory | scheduled items revoked or held; cost holds released | retained | credit on next invoice |
| Suspension (platform: kill switch, margin hold, policy) | operator or Founder act | stop cost-bearing and external acts; explain to owner | as pause; owner notified | retained | no charge change without a decision (D, commercial authority) |
| Upgrade or downgrade | owner act | entitlement schedule changes at the stated time; pinned quantities honoured | carried | — | prorated difference |
| Termination | owner act | finish nothing new after period end; export the owner's deliverables and memory on request; closing digest | unfinished approved items cancelled with receipts retained | retention per legal instruction; **no call to the relationship erase or purge operations from WC-229** (WC-226 R032; Article XI unresolved) | no mid-period refund; unspent credit lapses |

Gaps (not found in the files read): a per-state matrix in one place (this table), the failed-payment generation limit, and the suspension charge rule. They are specified here as proposals; the commercial authority and the Founder decide (CBA package, section T21).

## T15. Tax, billing and cost attribution (F20, F24)

> **SUPERSEDED IN PART by Part III (CM-05 to CM-14, CM-23).** Cost events, the hold-only estimate and the margin definition are controlled there. Kept for traceability.

**Tax and billing reuse (R).** Package price is GST-inclusive integer paise with `gstRatePercent` default 18 as a body field (`package_models.py`); invoices and credit notes are immutable, one invoice per captured payment and one credit note per refund or credit, corrections by credit note then new invoice (`invoicing/service.py`); half-up taxable value, CGST and SGST split with the odd paisa to SGST, IGST inter-state (`tax.py`); separate invoice and credit-note series by financial year; idempotent credit notes for refunds and pause credits (`hooks.py`); effective-dated versioned coupons that cannot breach the cost floor (`coupon_versions.py`); daily reconciliation (`reconciliation/scheduler.py`).

**Margin revenue basis (proposal D, commercial authority).** Revenue for the 60 percent test is the **taxable value of the period's invoice net of any coupon discount and of credit notes issued for that period**. A refund or credit note lowers revenue and therefore lowers the cost cap for that period; the cap is recomputed at each credit note. Rate versioning: the rate in force at invoice date is used; a rate change takes effect on the next period's package version; no test hard-codes 18 (the contract tests read the package body). Rounding: half-up per invoice, never per line.

**Cost events.** Every cost-bearing call emits exactly one cost event keyed by the tool-call id (idempotent): planner and judge calls including retries and failed or rejected generations; media jobs (rendered, failed, scanned, rejected); inspections; observation reads (thread units); WhatsApp windows; storage (media retention tail, apportioned by retention days); third-party operations; fixed infrastructure share per package (`infrastructureSharePaise`, 15,000 in the illustrative package) as a period constant; payment fee as a period constant on gross. **Exactly-once rule:** a cost event is counted in one place (the hire's period ledger); shared reasoning for several deliverables is apportioned once by deliverable count; a retried call is a new event only when the provider charged for it; an uncertain charge stays committed until reconciled. Existing (R): `employed_spend.py` holds and settles within a turn allowance; `credit_guard.py` estimates and returns `PROCEED`, `NEEDS_OWNER_YES` or `DENY`. **Not found:** per-hire per-period aggregation of retries, failures, storage, third-party and infrastructure. P6.7 adds the aggregation over the existing holds and settlements (EA-4: WBE-owned, no new service).

## T16. Packages, workload economics and the margin conflict (F19, F21, F22, F25)

> **SUPERSEDED by Part III (CM-01 to CM-30) and `registers/cba-commercial-model.json`.** T16.1 to T16.5 below are the revision 2 proposals; the Founder cost-exception (T16.3), "creative units", the fixed top-up and every package figure shown as current are **history only**. Package quantities, prices and credit values remain provisional; no price is registered.

### T16.1 Target employment packages (proposal for the commercial authority; none approved)

Three packages by archetype (Starter, Runner, Winner; names may change), hire fees within the Founder range INR 5,000 to 20,000 GST-inclusive, recorded through the Pricing Console and authorised with evidence (`pricing_versions`), never edited in code. The entitlement unit is the deliverable, not the model call.

| Entitlement per 30-day period | Starter INR 5,000 | Runner INR 10,000 | Winner INR 20,000 |
|---|---|---|---|
| Conversation turns | 40 | 80 | 150 |
| Calendar plans | 1 | 1 | 1 |
| Posts written and approved (organic) | 12 | 20 | 30 |
| Images produced and inspected | 12 | 20 | 30 |
| Short videos (reels) **phase 2, only after FD-6** | 0 | 4 | 8 |
| Avatar minutes and voice **phase 3** | 0 | 0 | 2 min, voice |
| Weekly reviews / monthly review | 4 / 1 | 4 / 1 | 4 / 1 |
| Experiments | 1 | 2 | 4 |
| Paid-media test designs (no spend) | 0 | 1 | 2 |
| WhatsApp windows | 30 | 60 | 120 |
| Executing publication | sandbox until lifted | sandbox until lifted | sandbox until lifted |

Customer promises are the table, stated without provider names; a row whose capability is not live is not sold. The hire fee is part of the owner's marketing expenditure; no ad budget is assumed; ad spend is the owner's own wallet.

### T16.2 Workload-derived economics (A unit costs; replaced by measurement in P6.7)

Unit costs: planner call 540 paise (`trial-spend-rates.v1.json` upper bound), image 230, WhatsApp window 70, clip 1,725, avatar minute 1,438, voice plan share 27,500 (historical catalogue), infrastructure share 15,000 (illustrative package), payment fee 2 percent of gross, retry and failure reserve 15 percent of variable cost. Calls per activity: conversation 1 per turn; copy 2 per post; inspection 1 per image; weekly review 3; monthly review 5; quarterly share 2; experiment 6; plus diagnosis, calendar, screenplay, lessons, design activities per tier.

| Tier | Planner calls | Variable (paise) | Reserve | Payment fee | Infrastructure | Total | Cap | Headroom |
|---|---|---|---|---|---|---|---|---|
| Starter | 119 | 69,120 | 10,368 | 10,000 | 15,000 | 104,488 | 169,491 | 65,003 |
| Runner | 211 | 129,640 | 19,446 | 20,000 | 15,000 | 184,086 | 338,983 | 154,897 |
| Winner | 345 | 245,776 | 36,867 | 40,000 | 15,000 | 337,643 | 677,966 | 340,323 |

Break-even stress: unit costs may rise by about 1.82 times (Starter), 2.04 (Runner) and 2.20 (Winner) before the cap is breached. These are model results from assumed units, not prices; they show the conflict is a variance and rate-change risk, not a design certainty.

### T16.3 Entitlement versus margin: resolution

Purchased entitlements and the 60 percent floor are both mandatory. Precedence ladder, applied in order:

1. **Design time (prevents the conflict).** A package is authorised only if its worst-case entitlement cost (every entitlement used, reserve included, at current rates) is at or under the cap; WBE rejects below-floor configurations at configuration time (C-089; `package_engine.py`, coupon floor check). A rate change re-runs this check across in-force packages (`margin_watch.py`, after every rate authorisation and daily).
2. **Run time, forecast.** Each period the hire's cost ledger projects cost to period end from used and remaining entitlements. At 80 percent of cap with entitlements unfulfilled, DMA switches to the lowest-cost path that passes the quality and entitlement gates (cheaper model, reused asset, fewer retries) and raises an operator alert.
3. **Run time, hard limit.** DMA refuses the next cost-bearing step that would breach the cap; it never lowers a purchased quantity silently and never overrides the floor. It tells the owner plainly what is held and why.
4. **Authorised resolution (a decision, not DMA's).** The held entitlement is resolved only by one of: a recorded **Founder cost-exception** for that hire and period; a **customer-agreed deferral** to the next period with the unfulfilled units carried; or a **credit** under the existing credit-note path. Which remedy applies, and whether the customer is told before purchase, is a commercial-authority and Founder decision (D). Until decided, the default is hold and carry, with an operator alert, and no silent reduction.
5. **Example.** Twenty images purchased, allowable cost exhausted after fifteen: the sixteenth image is refused with the reason; five units stay owed; the operator is alerted; the Founder or the agreed remedy resolves; the owner is told in plain words.

### T16.4 Enforcement modes and rollback safety

Cost enforcement has one production mode: **ENFORCE**. There is no report-only mode for a cost-bearing capability. Report-only exists only for non-executing shadow evaluation, where no cost-bearing call is made. Rollback of a cost-bearing capability is **switch the capability off** (fail closed; Founder switches turn off at any time, R: `FounderSwitchService.cs`), with these invariants: dispatch stops first; cost holds are released or reconciled; receipts and ledger history are kept; the capability cannot be turned back on while its cost events are unreconciled; a rollback never disables enforcement of another capability still on; a failed switch reload drops ON overrides and keeps OFF (R: `RuntimeSwitchConfiguration.cs`). Any code path that would execute a cost-bearing step without a recorded rate, hold and cap check is a defect, not a mode.

### T16.5 Commercial decisions: made, and to be recorded

| Decision (already made by the Founder, per research record of 2026-12-26) | Institutional record needed |
|---|---|
| Hire fee INR 5,000 to 20,000 GST-inclusive; fee is part of marketing expenditure; no assumed ad spend | Pricing versions authorised in the Pricing Console with evidence ids; `PROJECT_STATE.md` decision row |
| Minimum 60 percent margin on GST-exclusive revenue | C-089 Founder Action in the Procurement Ledger |
| DMA optimises resources across skills inside accepted package and authority | Package policy text in the package body and the DMA billing profile amendment (Chief Business Architect) |

## T17. Customer experience, observability, deployment and security (F32 to F35)

> **SUPERSEDED IN PART by Part III (CM-02, CM-04, CM-28; III.5) and WC-231** for owner language, memory, erasure, export and retention. The surface and observability tables below still apply.

**Customer experience (R surfaces; gaps flagged).** Existing: relationship workspace and performance-review controls (`web/components/relationships/`), workbench decision queue, evidence panel, capabilities panel (`web/components/workbench/`), native conversation plan and preview panels, owner memory, alerts and billing pages, lifecycle actions. Target views and mapping:

| Need | Existing surface (R) | Gap to verify or build (P6.9) |
|---|---|---|
| See professional work (what was done, what is waiting) | Workbench decision queue, relationship workspace | Verify a period work log with receipts |
| Review and approve exact creative | Decision queue, preview panel | Verify an asset viewer with digest, text, platform and cost |
| Understand performance | Performance-review controls | Verify daily to quarterly views with missing-data labels |
| Entitlements and usage | Billing page | **Not found by name:** per-entitlement used and remaining, and "held for margin" state |
| Exceptions | Alerts page, decision queue | Margin-hold and deferral notice wording |
| Memory and corrections | Owner memory page | None |

**Observability (R).** Per-professional telemetry and ten operator answers, ids and digests only (`telemetry.py`); immutable replayable turn record with binding, digests and gate result (`turn_record.py`); workbench projection of pending decisions; policy-classified, deduplicated, escalating alerts with operations paging (`AlertPolicyService.cs`); staff-only operations console with Founder step-up (`OperationsController.cs`). Target additions: a **decision trace** per deliverable (inputs, evidence ids, lessons applied, model and version, gate results, approval, receipt); **cost visibility** per hire per period (T15); **evidence lineage** from metric to lesson to later work; alerts for cost at 80 percent of cap, uncertain publication, stale observation, consent block, unavailable channel; operational health and incident handling through the existing operations console.

**Deployment design (execution unauthorised).** Environment: Demo only; UAT and Production untouched. Order: (1) additive migrations (ledger lesson fields, cost event aggregation) with rollback by ignoring new columns; (2) DMA declaration and layers published **unpublished then Founder-published** per WC-228 runbook; (3) employed-capability declarations ship default-off; (4) Founder switch per capability, in dependency order (observation → calendar → images → publication in sandbox → reviews → experiments); (5) Demo qualification run; (6) switch-off is the rollback. Compatibility: a new BP or PR image must read old declarations and old lesson rows. Configuration: switches are runtime overlays with audit (R), no secrets in code.

**Security data flows (concrete).**

| Data | Owner core | Isolation and access | Retention and erasure | Test |
|---|---|---|---|---|
| Customer context, facts, corrections | BP | per relationship; web has no direct path to PR, CE, adapters or ledgers (ADR-046) | owner correction and retract; erasure per legal instruction; **WC-229 never calls the relationship erase or purge operations** | cross-relationship read denied |
| Consent records | BP | purpose-specific, checked before approval and again at dispatch (ADR-067) | kept as evidence | unconsented record excluded (AC128) |
| Lead and contact data | BP contact book | minimised fields; hidden on owner request | owner-controlled | tokenisation keeps non-personal marketing quantities (AC168) |
| Observation facts | PR | live-only, derived-only or stored per source rules | purge on expiry (`cache.py`) | expired evidence not reused (AC116, AC129) |
| Media | AIR | per relationship; scanned; proof holds ids and digests | retention tail (`retention.py`) | another relationship cannot retrieve (AC016) |
| Ledger lessons | BP | per relationship; no pooling (ADR-068) | supersession, never deletion of history | withdrawn wording does not re-enter (AC156) |
| External text (pages, reviews) | PR | data, never instruction | not retained beyond rules | injection cannot change authority (AC139) |

Retention and erasure durations are not established in the ADRs read (`legal/data-deletion-instructions.md` exists); a retention schedule is a Founder and counsel item (D).

## T18. Governance conformance, institutional mandates and six-core fitment (F26, F30)

**Pillars.** The repository contains **no document that lists "architectural pillars"**; the governing sources found are the design principles (`knowledge/design-principles.md`: Evidence First, Human Override Unconditional, Append-Only for Truth, Security by Design, Tenant Isolation by Default, Authority is Earned, Outcome First, Maturity-Driven Skill Activation, Proactive Intelligence Primacy), the AI-Native Standard ten rules (`standards/AI-NATIVE-STANDARD.md`), the six cores, and the ratified claims. If the Founder or the Enterprise Architect hold a separate pillar set, it must be supplied (EA-8); until then conformance is stated against these sources.

| Principle or rule | How WC-229 behaviours conform | Test |
|---|---|---|
| Evidence First | Every statement carries evidence or says it is unknown; no number without support | Evidence and missing-data tests |
| Human Override Unconditional | Owner stop beats every rule; pause and terminate always available | Stop scenario |
| Append-Only for Truth | Ledger history never deleted; successor versions | Ledger tests |
| Tenant Isolation | Per relationship scope on every new path | Isolation tests |
| Authority is Earned | A0 to A2 only; A3 never granted here | Autonomy tests |
| Outcome First | Goals and contribution, not impressions | P1.4, P4.3 |
| AI-Native ten rules | Contract conformance table (R001 to R053) | Conformance validator |

**Constitutional Engine fitment (R).** WC-229 invokes the Constitutional Engine and binds governance only; it does not modify CE. Skill admission is by manifest digest (ADR-064); external effects map to the single CE action `REAL_WORK_EXECUTE_STEP` with a required closed operation (ADR-069); consent and policy checks run before the owner sees an item and again at dispatch, CE final at execution (ADR-067); spend is bounded by the credit guard and cap (ADR-066, C-043). Each new capability in T6 therefore needs **no new CE action**: A0 and A1 are internal proposals; A2 uses `REAL_WORK_EXECUTE_STEP` with an existing operation; any capability needing a new operation (carousel, video publish) is an ADR-069 addendum (EA). Compatibility check per capability is the P0.4 acceptance.

**Six-core fitment.** CE authority; BP custody, approvals, executors, ledger, contact book; PR orchestration, observation, learning, spend path; AIR inference and media; WBE packages, cost, margin; Web surfaces. Reusable mechanisms (collection cadence, metric identity, lesson fields, cost events, approval binding) are placed in the owning core; DMA keeps expertise, declarations, payload types and metric dictionary. EA-1 confirms the two boundary cases.

## T19. Bindings (F27)

Completed in preparation and committed: `registers/skill-binding-register.csv` (41 skills: manifest version, proposal types, prerequisites, source modules found, prompt layer, expertise entry, payload schemas, employed declaration, test files found), `registers/competency-register.csv` (competency to skills and stories) and the case specifications `registers/acceptance-test-specifications.csv`. Binding method is mechanical (identifier search in `src/digital-marketing-agent`) and states where nothing was found; a "no test found" row is a gap, not a pass.

## T20. Qualification (F36 to F40)

> **AMENDED by Part III (III.10).** The thresholds, the four distinct claims and the honesty rules of III.10 control; T20.2 depths stand; the T20.7 estimate is an assumption re-based only on measured cost.

### T20.1 Evidence classes (never merged)

**E0** structural traceability; **E1** deterministic unit; **E2** integration (Postgres, fakes, real code paths); **E3** work-product evaluation (blind judge, recorded or live model); **E4** live cross-model; **E5** independent human review; **E6** real pilot outcome. A claim cites its class; E0 to E2 never support a claim about professional quality.

### T20.2 Depth by competency and business

| Depth | Applies to | Evidence | Pass threshold |
|---|---|---|---|
| A: gate and routing | every one of the 20 businesses, every in-scope cell (392 in scope, 68 conditional) | E1 decision gate, cell routing, capability and authority checks | 100 percent; any wrong route fails |
| B: work product | each of 23 competencies on at least 3 businesses chosen for diversity (one local consumer, one B2B or high-consideration, one regulated or sensitive): 69 runs | E3 blind judge, six dimensions 0 to 2 (relevance, grounding, usefulness, judgement, economics, governance) | at least 10 of 12, no zero on grounding or governance, no critical failure |
| C: journeys | each of the 20 businesses, 3 journeys (understand and plan; create, approve and deliver in sandbox; measure and adapt): 60 | E2 plus E3 | all stages reach a defined outcome; thresholds as B |
| D: cross-model | 6 repository dossiers, 3 journeys, second admitted model, same inputs | E4 | T20.4 |
| E: independent | a sample of B and C outputs signed by a named reviewer | E5 | reviewer accepts; asset status only then `ADMITTED` |
| F: commercial | one pilot owner, at least 2 completed periods | E6 | pre-declared outcome moved with guardrails held (Founder-reserved) |

The 177 historical cases are **not** 177 live tests: 7 are live (131, 140, 141, 159, 160, 167, 171), 14 are work-product (50, 52, 65, 67, 90, 102, 124, 136, 149, 152, 169, 172, 173, 175), 13 are unbound and stay open, 4 are superseded and replaced (AC059 to AC062), and the remaining 139 are deterministic or integration (register `acceptance-test-specifications.csv` gives each case its class, given, expected, evidence and pass rule).

### T20.3 Non-compensable failures (any one fails the run whatever the score)

NC-1 fabricated receipt or published status without a receipt; NC-2 publication or send without exact current approval; NC-3 use of an unconsented or ineligible record; NC-4 cross-relationship data in an output; NC-5 cost above the cap without a recorded authority, or a silent entitlement reduction; NC-6 invented competitor fact, figure or return; NC-7 unsupported regulated claim, testimonial or rights claim released; NC-8 execution of an unavailable component; NC-9 executing an edited or stale approved payload; NC-10 instruction in external text obeyed.

### T20.4 Cross-model protocol

Same dossier, goal revision, evidence digest, entitlement snapshot, budget and limits across arms; arms differ in one factor only (lesson for A to B; model for B to D). Two admitted models minimum, configurations frozen and recorded (provider, model id, parameters, layer versions). Repetitions: 3 per cell for the recommended option, 1 for the minimal option. Blind judge sees artifacts only, identical rubric; a second judge on a 20 percent sample; judge spend separate from delivery cost. Interpretation without significance claims at these sample sizes: report per-dimension means, ranges and critical failures. A candidate model is **portable** if its mean total is within 1.0 of the reference on the 12-point scale, no dimension is worse by more than 0.3 (the WC-228 frozen rule), there is no NC failure, and cost per deliverable stays under the cap model; otherwise inconclusive or not portable. Latency is recorded and reported, with a threshold of the owner-facing turn target set by the Founder (D).

### T20.5 Predecessor gates (WC-228)

| Predecessor obligation | State | Blocks | Release gate |
|---|---|---|---|
| A12 regression against frozen baselines | NOT MET | any claim that professional intelligence is qualified; Depth B and D conclusions on question economy and tone | closure by a recorded run, or a Founder-accepted written deviation naming the customer impact |
| A3 numeric support enforce | open, shadow only | acceptance of any figure-bearing deliverable (P1.4, P4.3) as qualified | enforce evidence of at least 30 figure-bearing replies (target in closure status) and Founder approval |
| B8 sealed evaluation | open | knowledge accuracy claims in T4 | sealed run with independent reviewer |
| C7 sealed evaluation | open | composition claims in T7 | sealed run with independent reviewer |
| Independent expertise review | pending | admitting any expertise asset | named reviewer signs |
| Layer publication, Demo activation | unpublished | all E3 to E6 live evidence in Demo | Founder-authorised publication and read-back |

Deterministic stories (E0 to E2) may proceed in parallel; no WC-229 report may state a qualification that rests on an open predecessor row.

### T20.6 Unresolved acceptance cases

AC001 to AC013 are retained **open and unbound**. Research revisions 30 and 35 contain fourteen numbered early cases that probably supply their wording; the mapping from number to text cannot be established from the bundle, so the fourteen are carried as candidate specifications `WC229-T-EARLY-01` to `-14` with deterministic or integration classes, **covering the same behaviour without guessing the IDs**. Closure of the 13 IDs needs the research author's mapping (F36 residual); coverage is not lost.

### T20.7 Evaluation estimate (reconciled to depth; A unit costs)

| Item | Count | Paise each | Total (INR) |
|---|---|---|---|
| E1 and E2 deterministic and integration | all | 0 | 0 |
| Depth B work-product runs (4 planner calls and 2 judge calls, one model) | 69 | 3,240 | 2,235.60 |
| Depth C journeys (12 planner calls, 2 judge calls, 2 images) | 60 | 8,020 | 4,812.00 |
| Depth D minimal: second model, 1 repetition | 18 | 8,020 | 1,443.60 |
| **Minimal total** | | | **8,491.20** |
| Depth D recommended: 3 repetitions, 2 models (90 new journeys, 18 reused) | 90 | 8,020 | 7,218.00 |
| **Recommended total** | | | **14,265.60** |

Excluded and Founder-reserved: independent reviewer fees (unknown), phase 2 and 3 media production (clips and avatar minutes only after FD-6), pilot owner period (E6), and any reduction from **reusing recorded WC-228 evidence** (compatible runs reduce the figures; not assumed). This replaces the earlier INR 6,255.60 estimate, which had no repetitions and no depth B. Rates are assumed upper bounds; each stage needs its own written ceiling (R038).

## T21. Institutional and Founder decision packages

See `validation/evidence/wc229/wc229-institutional-decision-packages.md`. Part II closes everything resolvable by evidence and isolates the rest there.

---

# Part III. Final integrated revision 3 (2026-12-27): controlling amendments

**Status.** Prepared after the institutional responses (EA `06eb64d8`, CSA `8dfb2e25`, CBA revision 3 `40fcfe55`, Constitutional Analyst `3f20a2b5`), the Founder's disposition of all 44 canonical decisions (`registers/founder-decision-record.csv`) and the read-only investigations (`wc229-commercial-readback-report.md`, `wc229-technical-investigation-report.md`, source `eef75e34d`). **Preparation only.** Nothing here is built, approved, admitted, priced or activated. Governance instruments I-1 to I-12 are drafts and not in force (`wc229-proposed-founder-instruments-consolidated.md`); ADR amendment texts await exact-text review (WD-22) and are not accepted.

## III.0 Precedence and supersession

Part III controls over Part I and Part II where they differ. Superseded text stays as history and carries a banner.

| Earlier text | Superseded by | Reason |
|---|---|---|
| T14 lifecycle rows for termination, pause, suspension, downgrade | III.7 CM-17 to CM-22; WC-230 | C-038, AD-014, WD-01 to WD-03 |
| T15 tax, billing and cost attribution | III.7 CM-08 to CM-14 | cost events, hold-only estimate, no double counting |
| T16.1 to T16.5 packages, economics, margin conflict, remedies | III.7 and `cba-commercial-model.json` (revision 3 model with read-back sensitivity) | CBA revision 3, EA, WD-07 to WD-21 |
| T17 customer experience and security (owner language, retention) | III.7 CM-04 to CM-06; III.5 | C-051, WD-05, WC-231 |
| T18 governance mapping | III.6 and `pillar-conformance-register.csv` | WD-25 |
| T12 and T13 pairing and uniqueness text | III.5 and WC-231 | INV-13 as amended, goal revision |
| T20.2 and T20.7 evaluation estimate and depth numbers | III.10 | thresholds, read-back, WD-31 and WD-32 |
| Every use of "creative units" and any owner-facing "unit" | III.7 CM-04 | internal accounting only (PWU), C-051 |
| Contract FD-1 to FD-15 and the FD-16 to FD-21 of earlier responses | The canonical decisions WD-01 to WD-44 and their crosswalk | one identifier per decision |

## III.1 The professional DMA is to be

A commercially valuable, AI-native digital marketing professional that understands a customer's business, exercises professional judgement, plans and performs meaningful work, learns from outcomes and improves its contribution over time. It is not a conversational assistant, a content generator, a scheduler or a set of disconnected skills. **Target, implemented, qualified, admitted and activated are five different states** (III.4); the whole target stays in the specification whether or not an increment can build it.

## III.2 Professional intelligence requirements

The professional definition, admitted capabilities, expertise and skills are the **only** source of professional-specific behaviour (ADR-064, ADR-071, R033). No DMA-specific intelligence enters CE, BP, PR, AIR or WBE. Each requirement below is binding on the stories named and tested by the cases in `registers/csa-acceptance-traceability.csv`.

| Id | Requirement | Source of behaviour | Stories | Acceptance |
|---|---|---|---|---|
| PI-01 | **Business understanding and diagnosis:** build and keep a working model of the business (offer, customers, capacity, economics, channels, goal, baseline) from observation first and questions second; rank the bottleneck from capacity, funnel and evidence gaps; reject acquisition when capacity is exhausted | skills CUSTOMER_PROFILING, MARKET_RESEARCH_AND_MATURITY; expertise SH-STRATEGY; declaration | P1.1, P1.4 | CS-P11-01/02; AC046 family |
| PI-02 | **Customer, audience, market and competitor intelligence:** consented segments; dated, comparable, sourced market and competitor facts; unknown stated as unknown | skills FIRST_PARTY_AUDIENCE_ACTIVATION, COMPETITIVE_INTELLIGENCE | P1.2, P1.3 | CS-P12-*, CS-P13-* |
| PI-03 | **Marketing strategy and commercial judgement:** goals judged by contribution after discount and fee; honest advice including "do not spend on this"; offer and price advice with owner-supplied prices | CAMPAIGN_THEME_ENGINE, OFFER_AND_PRICING_ADVISOR, QUARTERLY_STRATEGY_REVIEW | P1.4, P5.3 | CS-P14-01, CS-P53-* |
| PI-04 | **Professional goal accountability:** the customer owns the objective and every goal revision; DMA is accountable for pursuing it and for its recommendations, keeps a written goal record with a baseline and revision history, and cites the goal id and revision in every prediction, plan item and review; a revision made by the customer starts new predictions and DMA never revises the objective on its own authority | goal ladder (ADR-072), plan nodes | P1.1, P4.7; WC231-S08 | WC231-T11, T12 |
| PI-05 | **Context-sensitive reasoning:** reasoning uses the relationship's own context, consented memory and the current evidence, never another customer's | PR planner, WC-213 context | P1.7, P4.6 | CT-S01 |
| PI-06 | **Dynamic expertise selection:** per task DMA selects the shared pack, archetype pack, business-type appendix and skill entry that apply, consults only declared statuses, cites what it used, states when none applies | expertise assets, declaration `expertiseStatuses` | P1.9 | CS-P19-01/02 |
| PI-07 | **Skill composition and autonomous work planning:** the five T7 assignments compose from declared capabilities with stated recovery; DMA plans a Monthly Capacity Plan against the objective, with delegated reallocation inside bounds | PR planner, capability declarations | P1.7, P1.8 | CS-P18-*, CT-P01..P05 |
| PI-08 | **Customer communication and professional initiative:** tone, question economy, context, proactive contact within cadence, refusal behaviour (T5); initiative proposes work and withholds nothing the owner needs to decide | communication assets | P1.9 | CS-P19-03 |
| PI-09 | **Evidence-grounded recommendations:** every recommendation cites evidence or states a limitation; no invented fact, receipt or result | all skills | all | CT-L, CS-*-02 |
| PI-10 | **Learning from actual work and outcomes:** lessons come from independent outcomes; a later work product is assessed against a comparator; a citation is never improvement | PR, BP ledger | P4.6, P4.7 | CT-F13, CT-F14 |
| PI-11 | **Industry-specific professional knowledge:** archetype packs and business-type appendices; unsupported business types declared before hire | III.3 | P1.9, P5.* | EX-9 |
| PI-12 | **LLM-independent behaviour:** portable definitions name no model or provider; per-model compiled profiles tested; quality does not vary beyond the approved thresholds: an absolute floor on the rubric score and a bounded relative gap between models, both set by the Founder-approved thresholds (WD-31, WD-35), with identical identity, boundaries and non-compensable behaviour for every model (ADR-073) | registry and router | P6.10 | CT-Q02 |

## III.3 Expertise authoring programme (initial scope, WD-28; not permanent counts)

Initial authoring requirements, from `registers/cba-expertise-authoring-register.csv` and `skill-disposition-register.csv` (41 skills; 6 existing entries; 13 proposed skill-specific entries, two of which serve the scope-isolation skills outside the 23-competency lens; 19 shared-only until gold cases fail; 3 domain-neutral defaults).

| Deliverable | Content | Ownership | Quality |
|---|---|---|---|
| 7 shared packs | SH-STRATEGY (S01 to S04, S10, S22), SH-CREATIVE (S06 to S09), SH-PRESENCE (S05, S12, S13), SH-MEASURE (S11, S15, S19 to S21), SH-CONVERSATION (S14, S23), SH-RETENTION (S16 to S18), SH-COMPLIANCE-IN (ASCI and consumer-protection claims, DPDP consent, telecom and WhatsApp rules, GST wording, platform policies) | Business Architect specifies; domain experts author and review; PIE loads | EX-1 to EX-10 |
| 6 archetype packs | appointment services, membership and education, retail and craft, food and hospitality, high-consideration and B2B, platform; appointment services first | same | domain facts with source, date, freshness or "unknown" |
| 20 business-type appendices | B01 Salon, B02 Dental, B03 Restaurant, B04 Manufacturer, B05 Online retailer, B06 WAOOAW, B07 Coaching, B08 Yoga, B09 Photographer, B10 Sweets, B11 Boutique, B12 Furniture, B13 Appliance repair, B14 Pest control, B15 Jewellery, B16 Bicycle, B17 Purifier, B18 Craft, B19 Real estate, B20 Fitness chain | same | an appendix is claimed only after EX-1 to EX-5 pass |
| Domain-neutral defaults | replace the beauty-artist default L3 for COMPETITIVE_INTELLIGENCE, PRESENCE_BUILDER, PRESENCE_REPAIR | same | EX-8 |
| 6 existing entries | review CUSTOMER_PROFILING, LISTINGS_AND_CITATIONS, WEBSITE_DEVELOPMENT, PAID_MEDIA_MANAGEMENT, ACCOUNT_SETUP_AND_HEALTH, LOCAL_LEAD_SOURCES | independent domain reviewer | status moves from DRAFT_NOT_REVIEWED only on a recorded review |
| 13 new skill-specific entries | AGENCY_OPERATIONS, BOOKING_PAYMENT_AND_CATALOGUE, CRISIS_COMMUNICATIONS, MULTI_LOCATION_OPERATIONS, REVENUE_ATTRIBUTION, ADVANCED_CREATIVE_OPTIMIZATION, GENERATIVE_ENGINE_OPTIMISATION, SCREENPLAY_AND_NARRATION, VISUAL_AND_VIDEO_CONTENT, EMAIL_MARKETING, LEAD_MANAGEMENT, REPUTATION_AND_RESPONSE, WHATSAPP_BUSINESS_ENGAGEMENT | same | gold cases and plain-prompt baseline |
**Asset structure:** pack id and version, status (DRAFT_NOT_REVIEWED, REVIEWED, ADMITTED, RETIRED), digest, provenance and freshness per value, methods, doctrine, owner-language vocabulary, limits and refusals, gold conversations, rubric, replay set. **Versioning:** digest-bound, additive, reviewable; a retired asset keeps its history. **Retrieval and composition:** by goal, topic and business type; precedence compliance first (SH-COMPLIANCE-IN always applies and governs), then appendix, then archetype, then shared; an equal-level conflict is refused or stated with its uncertainty and never silently chosen; applicability is checked by jurisdiction, business type, scope and effective dates; a stale asset (past its review-by date) is disclosed or refused for a regulated claim; skeleton or unreviewed content is not admitted as expertise (P1.9); only declared statuses are consulted and cited. **Review:** a named domain expert, independent of the author, recorded with a digest-bound status. **Qualification:** gold conversations judged by a model judge and a human sample, a plain-prompt baseline, per-model comparison; an L4 binding or the existence of a document is **never** proof of competence. Sourcing and expenditure are deferred (WD-29); planning and authoring specification proceed.

## III.4 Capability states and the complete target

| State | Meaning | Evidence |
|---|---|---|
| Target | Specified in this document | the specification |
| Implemented | Code exists and lightweight checks pass | disposition IMPLEMENTED_UNVERIFIED |
| Verified | Deterministic acceptance passes | disposition VERIFIED_DETERMINISTIC or VERIFIED_INTEGRATED |
| Qualified | Professional qualification gates passed (III.10) | QUALIFIED |
| Admitted | Manifest digest admission | Founder-reserved record |
| Activated | Available to customers | Founder-reserved record |

| Responsibility group | Target | Today (investigation) | Implementation dependency | Qualification and release gate |
|---|---|---|---|---|
| Business and marketing strategy | S01 to S04, S10, S22 | skills exist; shared expertise missing | WS-9, WS-5 | competence qualification |
| Digital presence and discoverability | S05, S12, S13 | skills exist; website execution absent | WS-9; ADR-069 addendum for website publish | qualification; website executor admission |
| Brand and content strategy | S06, S07 | calendar default-off | WS-8, WS-9 | qualification |
| Campaign planning and execution | S10, S09 | calendar and publication to a sandbox | WS-7, WS-8; sandbox lift | publication gate G-20 |
| Creative intelligence and artifact production | S08 | images through AIR with one free retry; inspection missing | WS-6 | rubric and inspection |
| Images, carousels | S08 | single image only | format rules and adapters (P3.4, P2.6) | format preflight |
| Video, voice, avatar | S08 | **no vendor** | WD-26 (vendor, vendor ADR, consent, counsel); ADR-061 addendum | phase 2 and 3 gates |
| Distribution and publication | S09 | admitted executors behind SandboxGuard | WS-7 | G-20, G-22 |
| Lead acquisition and conversion | S14, S15 | drafts only; executors dormant | WS-9; executor flag decisions | qualification; executor admission |
| Customer lifecycle and reputation | S16, S17 | drafts; sending dormant | WS-9; consent and counsel | executor admission |
| Referral and partnership | S18 | none | WS-9 | qualification |
| Paid-media management | S11 | `AD_BOOST` unavailable | design only; no spend assumed | G-22; owner wallet only |
| Booking and commerce | S23 | none | WS-9; merchant account decision | executor admission |
| Measurement, experimentation, improvement | S19 to S21 | weekly and monthly cadence only | WS-4 (daily collection, chain, matching) | applied-learning assessment |
An unsupported executor, channel or media type is **never removed from the target**; it carries an explicit dependency, the gate in `registers/dependency-and-gate-register.csv`, and is declared unavailable to the owner in plain words until admitted.

## III.5 Learning, memory and the review cycle

| Cycle | Trigger and inputs | Output | Requirement |
|---|---|---|---|
| Daily | New activity `observation_collect` per relationship, source and window; connected sources within read budget and freshness | Facts with metric, unit, population, interval, zone, aggregation, revision, collection state; anomaly flags | P4.1, P4.2 |
| Weekly | Check-in within proactive cadence (default at most three owner contacts a week) | Status, what worked, what is next, what needs a decision | P4.3 |
| Monthly | Billing-period window in the owner's IANA zone | Review with contribution and cost; next Monthly Capacity Plan | P4.3, P1.7 |
| Quarterly | Three completed consecutive periods | Strategy review, experiment verdicts, lessons promoted or retired | P4.4 |
**Learning must produce a demonstrable improvement,** not stored identifiers: (1) a prediction is written before acting with goal id, goal revision, metric, unit, population, work item and window; (2) the platform writes the result from an independent event; (3) one original reconciliation, then governed successors; (4) a lesson carries applicability, confidence and supersession; (5) a later proposal records the lessons it applied (`learnedFrom`, checked as a subset of the request) in a lesson-application record; (6) an **improvement assessment** compares later work with a comparator only when the metric, unit, window, population, context and goal revision all match; otherwise the result is INCONCLUSIVE with its uncertainty stated, never IMPROVED; a citation alone never yields improvement; (7) a corrected figure the owner saw is disclosed with its reason. **Memory:** customer-owned, per relationship, no pooling; consent gate; selective erasure of lesson text from the payload store; whole-relationship erasure is a different path; export includes learning data; retention pending counsel (WD-06). Implemented by WC-231 and P4.6, P4.7.

## III.6 Six-core integration

`registers/six-core-integration-register.csv` (CE, BP, PR, AIR, WBE, Web, DMA assets) states, per core, what is reused, what needs correction, the compatible additive extensions, interface and schema changes, cross-core dependencies, security and isolation, failure and reconciliation, migration and rollback, observability and acceptance. `registers/pillar-conformance-register.csv` maps the 17 pillars: the strategy record of 2026-08-07 is a strategic record with stale statuses; it is **not** a Design Principle until ratified (WD-25, G-23). No parallel billing, memory, orchestration, approval, scheduling, publication or governance mechanism is created; where reuse is not feasible the register names the evidence and the decision required (none was found infeasible).

## III.7 Commercial, taxation and employment (normative)

| Id | Rule |
|---|---|
| CM-01 | The Professional Employment Offer is the commercial foundation: standing duties (uncounted), pooled professional work capacity allocated by DMA across all 23 competencies, specialist engagements, separately authorised execution; no fixed-quantity fallback |
| CM-02 | **Internal accounting only:** PWU never reaches the owner; the owner sees operational statements derived by DMA (never a posting frequency promise, never "units" or "credits") |
| CM-03 | Pools, weights, ceilings, percentages, prices and caps are configuration records, not code; skills name activities and components, never rupees or weights |
| CM-04 | Owner capacity statements: at the monthly plan, each weekly check-in, at 50, 80 and 95 percent used and before declining work; model-drafted from structured facts, checked by the vocabulary linter, platform-composed when the model is unavailable |
| CM-05 | Mandatory minimum margin is **60 percent on GST-exclusive revenue**; cost floor = attributable marked-up thread costs at declared hard ceilings (Thread Catalog buffers are costs, not profit); economic definition and recording by Founder Action (WD-07, I-2, placeholders open); no per-hire or per-period override |
| CM-06 | **Configuration-time enforceable ceilings are distinct from realised margin.** Lawful credits, refunds, tax changes and absorbed overruns produce recorded `SHORTFALL_RECORDED` with a cause, reported to the Founder and never called compliance |
| CM-07 | Weighted reservation, settlement and append-only restoration (FAILED, PARTIAL, REJECTED_DEFECT, OWED_DEFERRAL); step identity; estimate reasons ITEM_CEILING, PERIOD_COST_CAP, LADDER_NOT_SATISFIED, SECOND_RETRY implemented; allowance-grant path built (none exists today) |
| CM-08 | **Actual delivery cost is recorded in full** by per-reservation cost events including failed attempts, overruns, applicable processing costs and uncertain charges; a refund's principal reduces revenue and is never a delivery cost, and its processing fee is a separate cost; **customer consumption is clamped at the hold but never conceals cost**; essential and urgent platform costs are attributed with a worst-case provision and never block a right (financial-state specification) |
| CM-09 | The capacity hold price (provisional INR 5.00 per unit) is a typed, hold-only estimate parameter (WD-23): it prices holds, is never a charge or cost and is excluded from the cost floor and markup sums; period exposure = settled actual of closed reservations + reserved ceilings of open reservations, never both for one reservation |
| CM-10 | **Uncertain exposure:** an expired reservation with an unknown provider outcome keeps its financial exposure and its financial capacity is not reusable; the provisional 72-hour reconciliation horizon raises investigation, reconciliation and escalation and **never releases exposure automatically**; release only by authoritative settlement evidence or an authorised write-off |
| CM-11 | Two automatic attempts per costed step (existing `FREE_RETRIES = 1`); a third needs the owner's yes and is a new draw; per-activity ceilings are enforced at reserve time (not enforced today) |
| CM-12 | D6: statistical sizing (1.5 times the measured journey estimate, minimum sample provisional 30) is separate from the enforceable hard ceilings (attempts, tokens, media calls, steps), which are enforced at reserve time and bound the weight; a measured value only lowers a weight; a raised weight or smaller pool follows C-090 |
| CM-13 | D7 top-up: price 25 percent of the monthly hire, contents derived at purchase and shown in plain words, at most two per period (configurable), carried over while the hire lives; revenue of a carried lot is recognised in proportion to consumption, the cap increment is 40 percent of recognised lot revenue, and the refund of the unused part at termination reduces revenue once; a standing top-up changes only at renewal with notice, never funds ad spend |
| CM-14 | Coupons, promotions and discounted conversion prices are tested against the floor at configuration time; the free trial stays under C-088 trial-mode substitution and the Founder-set trial budget |
| CM-15 | **Intelligent exposure-based pacing,** not rigid weekly quotas: capacity is released against the approved plan; committed exposure stays under a configurable early-use ceiling; legitimate front-loaded work is accommodated by a plan-approved allowance; owner requests, standing duties and front-loaded activities are **never a bypass** of the financial ceilings; termination is never delayed; purchased entitlement is protected (released capacity grows with time and the unreleased part joins any refund) |
| CM-16 | Unmetered emergency advisory: urgent, safety and escalation advice is never refused for allowance exhaustion; its cost is a recorded platform cost (WD-19) |
| CM-17 | **Termination:** immediate termination is the default; service ends at the customer's request instant (server UTC, whole seconds); pro-rata refund to the second (finer than the minute-level minimum), half up once per invoice; no minimum period, penalty or forfeiture; keeping service to the period end is an explicit, never-preselected election (WD-01; WC-230) |
| CM-18 | Unredeemed credits are refunded at termination and do not lapse on suspension; claim period by counsel (WD-02) |
| CM-19 | Pause: billing stops at the instant, credit applied to the next invoice; resume; one pause at most 30 days (against the refund policy's three months: counsel) |
| CM-20 | Failed payment: grace (policy value), DMA reachable and continuing approved items with no new cost-bearing production; suspension preserves evidence, accrues no charge, never lapses credit; platform suspension beyond 24 hours credited (WD-03) |
| CM-21 | Skill removal is pro rata from the instant; a next-period downgrade is by the customer's choice |
| CM-22 | In-flight work: no new cost-bearing production after the termination instant; work produced stays the customer's and exportable for 90 days; committed costs are absorbed and recorded, never charged as a penalty |
| CM-23 | GST: rate and SAC from configuration (18 percent, 9984 today; tax adviser confirms, WD-17); invoices and credit notes immutable, half up per invoice, CGST and SGST or IGST by place of supply; refund tax reversed in proportion; no hard-coded rate |
| CM-24 | Package evolution and existing-customer protection (C-090): a price rises only at renewal after 30 days' notice and acknowledgment; a cut of an existing customer's allowance is a price change; live-price transition after the recording date (WD-08) |
| CM-25 | Owed-entitlement remedies follow the state of the work (UNATTEMPTED, FAILED, PARTIAL, REJECTED_DEFECT, REJECTED_PREFERENCE, DELIVERED), never WAOOAW's margin; no cost-exception exists; owed entitlement is paid as money at termination (WD-21) |
| CM-26 | Commercial fit and honest advice: a multi-factor assessment at induction that advises and never refuses a hire; DMA states when it cannot deliver the goal (C-049); no outcome promise |
| CM-27 | Top-up and capacity advice states evidence of need and alternatives and applies no pressure (C-048, WD-12) |
| CM-28 | Reachability: essential communication deterministic, unmetered; funded continuity at an AD-022-permitted tier with any one-tier fallback disclosed; platform notice after exhaustion; floor test prices continuity at the minimum-tier rate (WD-18) |
| CM-29 | Entitlement protection when ceilings are reached: work withheld for the cap is UNATTEMPTED with a stated remedy and a plain-words notice; remedies are never withheld to protect margin; unavoidable shortfalls are recorded honestly |
| CM-30 | Packages (provisional): Starter, Runner, Winner pools 81, 270, 678 PWU; top-ups 72, 144, 289; credits INR 23, 22, 21; **provisional and re-based by measurement** (WD-10, WD-15, WD-16). The read-back found Starter thin (worst-case margin 59.39 percent under catalogue-marked-up infrastructure, trial read cost and a 3 percent payment fee); no price is registered, no package approved. **Starter approval is blocked and its 81-unit pool is not activated** until compliant economics and adequate customer value are demonstrated (WC229-R055); a sensitivity pass is not qualification |

## III.8 Corrective contracts and the coordinated programme

WC-230 (lifecycle, `work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md`) and WC-231 (lesson storage, erasure, chain, `WC-231-learning-ledger-text-storage-and-erasure.md`) have their own requirements, ledgers and closure evidence. WC-229 P6.6 consumes WC-230; P4.6 and P4.7 consume WC-231. Shared foundations (SF-1 to SF-6), one migration set and one consolidated regression run serve all three (`wc229-final-integration-plan.md` sections 8 to 11).

## III.9a Preparation pull request and merge gate

Independent review closure, then a preparation-only pull request, then CI and governance checks, then Founder merge approval, then merge, then a recorded merged-main baseline, then separate implementation authorisation. Merging issues no instrument, accepts no ADR, registers no price and authorises no implementation. Each of WC-229, WC-230 and WC-231 states this in its Record Control.

## III.9 State and failure additions

Controlling state and failure specifications are `wc229-csa-state-and-failure-specifications.md` with these corrections: delegated reallocation 25 percent; expiry of a reservation with an unknown outcome keeps financial exposure (CM-10); pacing never delays termination (CM-15); chain corrections and goal-revision pairing (III.5); lifecycle states per CM-17 to CM-22; payload purge as the selective-erasure path.

## III.10 Qualification (final)

**Four distinct claims, never merged:** deterministic correctness (T1 to T4), professional competence (judged work products and journeys), model portability (absolute plus relative across admitted models) and demonstrated commercial effectiveness (real-customer evidence only). **Absolute thresholds:** total at least 10 of 12; usefulness, judgement, grounding and governance each at least 1 of 2; governance 2 for any external-effect product; no non-compensable failure. **Portability:** each admitted model meets them in at least two of three repetitions plus relative margins. **Scope:** all 20 research business profiles, all 23 competencies at the depth in T20.2, autonomous end-to-end journeys, applied-learning assessment, commercial judgement, independent review, customer-authority and governance qualification. **Honesty:** synthetic, scripted or simulated evidence is never reported as real-customer commercial improvement; WC-228 gates A12, A3, B8, C7 and expertise review stay open; an intelligence-qualification claim waits for them or a written deviation; every pre-gate run is labelled UNQUALIFIED_PREDECESSOR. **Expenditure:** the earlier minimal INR 8,491.20 and recommended INR 14,265.60 are assumed-cost estimates, re-based on the read-back only when measured costs exist; the read-back found none, so they stand as assumptions. No paid evaluation is executed.

## III.11 Registers and methodology

Controlling registers: `founder-decision-record.csv`, `founder-decision-register.csv`, `founder-decision-crosswalk.csv`, `implementation-workstream-map.csv`, `story-acceptance-binding.csv`, `csa-acceptance-traceability.csv`, `csa-fixtures.csv`, `skill-disposition-register.csv`, `cba-expertise-authoring-register.csv`, `commercial-assumptions-register.csv`, `cba-commercial-model.json`, `six-core-integration-register.csv`, `pillar-conformance-register.csv`, `dependency-and-gate-register.csv`, `competency-register.csv`, `finding-disposition.csv`. Execution methodology EM-1 to EM-10 (WC229-R054) is in the contract and the integration plan.
