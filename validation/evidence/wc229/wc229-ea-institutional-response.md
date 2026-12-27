# WC-229 Enterprise Architect institutional response (Office 04, INST-004)

> **Revision 3 integration note (PIE).** M1 to M4 and M7 were reconciled by the CBA (revision 3); **M5 is ruled** by the Constitutional Analyst (D2 and the next-period part of D4 conflict with C-038 and AD-014; corrective contract WC-230); M6 awaits the margin Founder Action (WD-07). INV-13 is amended (one original reconciliation plus a governed successor chain). The proposed ADR amendments are **superseded by the corrected texts for exact-text review** in `wc229-adr-amendment-texts-for-review.md`; none is accepted. The Founder accepted WD-22 as a direction only.

**Office occupied:** Chief Enterprise Architect, at the Founder's direction of 2026-12-27, for WC-229 on branch `ib/229/dma-professional-competency-preparation`.
**Baselines reviewed:** Revision 2 `f94320a4a02d4ef71f29f9a5431be0147faf861d`; CBA response `bcf3285ca1f5e933e3d50507b62c60e0ae2bc02c` (supersedes earlier commercial proposals where they conflict).
**Read boundary (stated plainly).** The office card forbids reading `src/`; the Founder's direction lists ADRs and constitutional claims as required reading, so I read the ADRs and claims named below. **I did not read `src/` or tests.** Every statement about what the code does is marked *PIE evidence* (the Platform IT Expert's cited reading) or *ADR statement*, and I list what remains unverified in section 13. I loaded the three foundational skills of this office (AI-native intelligence architecture, LLM-agnostic engine, skill packet engineering) and the Founder-interaction discipline.
**Status:** architectural decisions, invariants and **PROPOSED** ADR amendment text. **ADR acceptance is the Founder's (C-031); nothing here is accepted, built, priced, admitted or activated.** No answer of the CSA or any other office is simulated. All quantities, percentages, unit costs, pools, prices and credits remain **configurable, provisional and unapproved**.
**Companions:** `wc229-ea-proposed-adr-amendments.md` (amendment text), `registers/ea-disposition.csv` (EA-1 to EA-9 and findings), `wc229-ea-response-author-review.md`.

## 1. Determinations at a glance

| ID | Determination | Basis |
|---|---|---|
| EA-1 | Collection is a PR mechanism over registry rows (daily trigger in the existing PR schedule pattern); persistence and metric identity are BP (`observation_facts`); aggregation is a reusable deterministic PR library; the **metric dictionary** and the **capacity plan content** are DMA. The capacity plan is **planner output** (`PLAN_NODE`, new payload type) validated by platform code. No allocator service, no scheduler, no store | ADR-063 s3, s4; ADR-068 s1, s9; ADR-072, ADR-074 s1 |
| EA-2 | **Answered by ADR:** no new proposal kind. New deliverables are payload types | ADR-071 s A.1 |
| EA-3 | **Approved in principle, PROPOSED Amendment 1 to ADR-068:** additive metadata on lesson rows (applicability, confidence, measurement scope, supersedes); append-only supersession; the applied-lesson link is the **existing `learnedFrom` field** of proposal schema v2 | ADR-068 s7, s8; ADR-074 s3, s9 |
| EA-4 | Pooled capacity is **compatible** with the existing WBE offering-usage chain as one package component; margin enforcement is WBE-final and **independent of CE spend authority**; no override path exists for the floor; PROPOSED Addendum 1 to ADR-066 | ADR-066 s1 to s10; C-043; C-089; AD-016 |
| EA-5 | Media reuses the AIR job pipeline; video, voice and avatar are registry rows plus **per-kind safety qualification** (needs ADR-061 Addendum, deferred until FD-6) | ADR-061 s decisions; ADR-063 s2, s3 |
| EA-6 | Confirmed: skills evolve through the ADR-064 admission act and the ADR-071 vocabulary; consolidation uses `legacyAliases`; retirement is `DEPRECATED` | ADR-064 s1; ADR-071 |
| EA-7 | Routing confirmed: CBA owns billing profile and bundles (C-088); the Founder owns the margin (C-089), the Thread Catalog (C-091) and ADR acceptance. **Conflicts with accepted decisions D6 and D7 are recorded in section 2** | ADR-066 s8, s9 |
| EA-8 | **A pillar register exists:** 17 pillars P-01 to P-17 in the Founder strategy record of 2026-08-07, section 4. It is not a ratified design principle and its statuses are stale. Conformance is mapped in section 7 | `strategy/FOUNDER-SESSION-2026-08-07-customer-first-decision.md` |
| EA-9 | Executors E1 to E5 are **already admitted** (closed list, dormant); carousel and reels are publication-contract amendments on an admitted effect class; website publish, audience upload, Google Ads and Facebook media are **not admitted** and each needs its own addendum | ADR-069 s1; ADR-063 s4 |

## 2. Material conflicts between the CBA response and accepted architecture or constitution

These are architectural findings. They do not reopen settled Founder commercial decisions; they identify where the CBA response conflicts with a **Founder decision already recorded in an accepted ADR** or with ratified law.

| # | Conflict | Evidence | Determination and required correction (owner) |
|---|---|---|---|
| M1 | The CBA response tells the owner "your professional has N units of work capacity" and uses PWU as a customer term | **C-051 (LAW):** remaining capacity is communicated "in the customer's operational language, not in technical terms"; ADR-066 s6: "No unit names reach the owner"; balance returns a plain-language line | **PWU is internal accounting only.** The owner sees plain capacity ("about eight posts with pictures left this month"), derived by DMA from remaining PWU and its plan, at regular intervals and at material thresholds. The vocabulary linter applies. *CBA amends sections 3.3 and 6.* |
| M2 | Top-up fixed at INR 865 per 50 PWU | **ADR-066 s8, Founder decision D7:** a top-up pack is priced at **25 percent of the monthly hire price**; contents are **derived** from that price, not the reverse; no top-up is sold while a pilot runs without a customer price; a top-up never funds ad spend | **D7 prevails.** The price rule is 25 percent of the monthly hire; contents are the largest PWU count that keeps 60 percent after payment fee and contingency. Illustrative derivation with CBA's own parameters: INR 1,250 buys 72 PWU (Starter), INR 2,500 buys 144 (Runner), INR 5,000 buys 289 (Winner), about INR 17.30 to 17.36 a unit, which is consistent with CBA's INR 17.30. *CBA replaces the fixed pack with the derivation rule.* |
| M3 | Pools sized by ceiling cost at 80 percent of the cap | **ADR-066 s9, D6:** allowances are the reverse-journey estimate plus 50 percent, proposed by CBA from measured cost, approved by the Founder, and a cut for an existing customer is a price change (C-090) | Both rules are Founder decisions of different kind. **Rule:** granted allowance = the **lesser** of the D6 allowance (when measured) and the margin-capacity bound (WBE-3). Until measurement exists the ceiling-based pool is provisional. *CBA records the basis on the package component (estimate id as basis).* |
| M4 | Hard ceilings assume three attempts for an image | **ADR-066 s4 ladder:** one controlled retry inside the allowance; a second retry returns `NEEDS_OWNER_YES` | **Automatic attempts are two** (initial plus one controlled retry); a third needs the owner's yes and is a new PWU. Image ceiling falls from 2,310 to 1,540 paise (weight 5 to 4). *CBA recomputes every ceiling and weight on two automatic attempts.* |
| M5 | Termination: service to the paid-period end, no mid-period refund, unspent credit lapses (D2); CBA flagged tension with C-038 | **C-038 (LAW)** and **AD-014 (HARD):** strict pro-rata, minute-level precision, event-driven billing from the moment of pause or termination, no minimum period, penalty or forfeiture | **A constitutional conflict established by evidence.** The architecture is event-driven and supports either reading, so engineering is not blocked, but the lifecycle policy cannot be called conformant until the Founder and the Constitutional Analyst rule (section 12, FR-4). *Not an EA decision.* |
| M6 | Margin floor | ADR-066 context cites a **55 percent** floor in the Procurement Ledger; the Founder's 60 percent decision (2026-12-26) is not recorded | Founder Action to record 60 percent (C-089: set exclusively by Founder Action) |
| M7 | Continuity mode uses "the lowest compliant model tier" and briefer answers | **AD-022 (HARD):** minimum tier per prompt class; silent downgrade is a C-048 and C-049 violation; **ADR-065 s4:** one tier down only, never silently | Continuity may use only tiers permitted for that prompt class, with the fallback stated in the result and a plain disclosure line; "briefer" is a prompt-layer limit (L6), not a model downgrade. *CBA wording amended.* |
| M8 | Informational: the repository operating skills describe ADR-073 as proposed | **ADR-073 and ADR-074 were ACCEPTED by the Founder on 2026-12-22** | Cite them as accepted; the skill text is stale |

## 3. Architectural decisions

### EA-D01 One loop, one chain, one ledger (principle for all of WC-229)
No second planner, allocator, scheduler, ledger, store, governance mechanism or evaluation framework. WC-229 behaviours are **declarations and registry rows** consumed by the existing mechanisms: the shared planner (ADR-072, ADR-074 s1), the offering-usage chain (ADR-066 s1), the Contact Book and improvement ledger (ADR-068), the tool gateway with observation, media and executors as registry rows (ADR-063 s1, s2), the single CE action type (ADR-069 s2). Configuration over code (DP-003): percentages, weights, ceilings, prices and caps are records, never constants.

### EA-D02 Capacity planning and allocation (EA-1; items 5, CBA-R02)
- The **Monthly Capacity Plan** is a `PLAN_NODE` proposal (ADR-071: new payload type `CAPACITY_PLAN`, no new kind), produced by the existing `PLAN` action (ADR-074 s2), owner-approved as one plan item. Its reasoning is DMA expertise (L4) and context (L5); it is not a service.
- **Platform code validates the plan before the owner sees it** (the "model proposes, authority and entitlement are computed by platform code" rule of ADR-074 s3): planned PWU plus reserve not above the pool; activities phase-gated by admitted capability; no activity whose executor, consent or channel is unavailable; delegated reallocation, reserve and experiment shares within the declared bounds; every item cites objective and evidence.
- The bounds (20 percent reserve, 25 percent delegated reallocation, 15 percent experiments) are **declaration parameters** of the professional (`planner-declaration` or the employed-capability declaration), configurable and unapproved. The validator is a **reusable PR port** (`EngagementPolicy`, ADR-074 s1) parameterised by the declaration; it contains no DMA skill, industry or wording.
- Decision trace: each plan version and each delegated reallocation is recorded in the replayable turn record (ADR-074 s8).

### EA-D03 Observation, collection, metric identity (EA-1; item 10)
- **Collection:** `observe.read` runs in PR through the tool gateway (ADR-063 s3); a source is a registry row with `source_policy` (purposes, retention days, cost component id, daily budget key); a source with no row, no Thread Catalog entry or an unverified route is `terms_blocked` or `price_unknown` and is never called. **Daily collection** uses the PR-owned schedule-trigger pattern that ADR-063 s4 already assigns to PR (the `publish-due` precedent). **No new scheduler.**
- **Persistence and identity:** BP writes observation facts (ADR-068 s9); the platform writes facts, DMA only proposes findings that cite them (`payload.provenance` required). The metric record (metric, unit, population, numerator, denominator, interval, time zone, source, freshness, revision, aggregation type) is an **additive extension of `observation_facts`**, owned by BP. Corrections are **append-only successors** (ADR-068 s7, DP-005), never updates.
- **Aggregation:** deterministic, reusable **PR library** over BP facts (no model): incremental only, reset yields unknown delta, unchanged yields measured zero, missing is never zero, incomplete pagination is partial, cumulative and unique counts are never summed.
- **DMA owns** the metric dictionary (which metrics, units, comparability rules) as a governed asset the core reads (R033).
- Source classes already registered: `google.place_public`, `youtube.public`, `instagram.connected_media`, `site.audit` (fetch in AIR, ADR-063 s3). New sources (platform insights, owner-supplied counts) are **registry rows plus Thread Catalog entries**; owner-stated counts are written as `OWNER` or `SAID` facts (ADR-068 s5), never as `OBSERVED`.
- Minimum data: below the ledger's minimum (60 days, a placeholder, ADR-068 s7) improvement scores return `not_enough_data`; weekly and monthly reviews report observations without a score.

### EA-D04 Vocabulary (EA-2)
Confirmed by ADR-071 s A.1: *a new behaviour of the platform needs a kind; a new thing for an existing behaviour needs only a payload type.* The economics envelope, experiment brief, capacity plan and review reports are payload types under existing kinds (`PLAN_NODE`, `FINDING`, `DIGEST`, `PREDICTION`, `LESSON`). **No ADR-071 amendment.** A new stable skill id or a retired id is an ADR-071 vocabulary amendment.

### EA-D05 Improvement ledger and closed-loop learning (EA-3; F16, F17)
- **Existing, verified by ADR statement:** predictions are ranges written before acting; the platform writes results with `INDEPENDENT` derivation; `AGENT_STATED` never reconciles; reconciliation and score are computed; append-only; free text lives in a separate erasable store (ADR-068 s7). PIE evidence: idempotent replay, matching, supersession, corrected sequences and missing predictions are implemented and tested.
- **Approved extension (PROPOSED Amendment 1 to ADR-068):** optional metadata on the lesson record: `applicability` (closed tags: skill, metric, population, interval), `confidence` (closed scale), `measurementScopeRef`, `supersedes` (lesson id). Because the ledger is append-only, **supersession is a new row that references the old one**; "contradicted or superseded" is a computed read-model filter, never an update.
- **Applied-lesson link:** proposal schema v2 already carries `learnedFrom` (ADR-074 s3) and s9 requires a decision to cite the lesson it used. **No new field is invented.** Acceptance: `learnedFrom` ids are a subset of the lesson ids in the request (also the existing ADR-065/learning rule that a proposal may cite only ids in its request).
- **Invariants for AC145 and AC146:** a prediction is reconciled **at most once, enforced by a database uniqueness constraint** on the reconciliation's prediction id; the result insert and the reconciliation are one transaction or a replay-safe pair keyed by the idempotency key; an interruption between them is recovered by re-running the pair without duplicating either row.
- **No cross-customer pooling, even anonymised** (ADR-068 s8): "persistent learning" and the Learning Flywheel (P-17) are per relationship; benchmarks come only from public sources with source and date.

### EA-D06 Pooled Professional Work Units in WBE (EA-4; item 6; CBA-R08, WBE-1 to WBE-7)
**Determination: compatible with the existing WBE architecture; a fixed-quantity fallback is not adopted.**
- **One chain.** Costs inside an operation use the offering-usage chain (`reserve`, `settle`, `release`, `reconcile`; states `RESERVED`, `SETTLED`, `RELEASED`, `EXPIRED`) and its estimate, balance and ladder (ADR-066 s1 to s6). Package components already carry kind, quantity, cadence, price allocation and a recipe of thread units (PIE evidence: pricing baseline). **PWU is one package component (`WORK_CAPACITY`, counted, unit PWU).** Standing-duty, conversation and continuity allowances are **separate components**, so ring-fencing is structural: allowances are per component (ADR-066 s9) and production cannot draw on another component.
- **Skill never states rupees or weights** (ADR-066 s3): a skill block declares the activity or component ids it may cause (`billingComponents`, ADR-064 s2); PR maps activity to component and weight from the **billing profile declaration**; weights live in CBA's profile (C-088), not in skills or code.
- **Activity catalogue (declaration):** `{activityId, competency, weight, threadRecipe[{threadId, maxUnits}], phase}`. WBE validates at configuration that `weight x pwuCeilingPaise >= sum(rate x maxUnits)` from Thread Catalog rates, so cost per PWU never exceeds the configured ceiling (INR 5.00 is a configurable value, `pwu_ceiling_paise`, not a code constant).
- **Worst-case floor test at configuration (C-089, rejected at configuration, not billing):** pool units times the ceiling plus standing-duty ceilings plus fixed items within the sizing share of `floor(40 percent of net)`, using the Founder-set margin from `platform_config` (never a literal 60). The existing coupon floor rule and `margin_watch` re-run after every rate authorisation and daily (PIE evidence).
- **Compatible extensions required (implementation scope, not a parallel mechanism):** (E1) weighted multi-unit `reserve` and `settle` per call, atomic against pool and cap (PIE to confirm whether supported; if not, it is the extension); (E2) the activity catalogue and its validator; (E3) the worst-case pooled floor test; (E4) additive closed reason `PERIOD_COST_CAP` (the closed reason set of ADR-066 s2 gains one entry); (E5) a **`restore` compensating entry** (append-only credit of units with a reason code) for work restored after settlement, since `release` only frees an unsettled reservation; (E6) the margin ledger read model (EA-D10); (E7) PWU top-up pack per D7.
- **Genuinely new mechanisms:** none beyond E1 to E7 as additive records and one read model. No service, no second ledger (ADR-066 s1).
- **If EA, CSA and PIE later find E1 to E5 incompatible, that is an escalation to the Founder (an ADR), not a default to fixed quantities.**

### EA-D07 Ring-fenced continuity and essential communication (EA-4; CBA-R03)
- **Essential communication is architecturally exempt:** ADR-066 s6: Emergency Stop, approvals, honest-limitation notices and constitutional-floor items are **never metered or blocked by an allowance**; ADR-070: the conversation router uses deterministic rules first. The essential set (stop, pause, resume, terminate, approve, reject, status, platform-composed notices) therefore needs **no inference and no allowance**.
- **Continuity reserve = a separate component** (`CONTINUITY_RESERVE`) drawn through the same reserve and settle chain. `EngagementPolicy` (ADR-074 s1) gains a **continuity mode** selected when the conversation envelope returns `DENY` with `ALLOWANCE_REACHED`: the turn reserves from the continuity component instead. Tier choice follows **AD-022** and ADR-065 s4 (one tier down at most, stated in the result). Brevity is an L6 prompt limit. A disclosure line is shown (C-049, C-051).
- When the reserve is exhausted: a **platform-composed notice** (no inference), `ESCALATE` to the owner through the delivered alert policy if the owner's request is urgent, and the essential set remains live.
- **Quality floor:** continuity replies are judged helpful and grounded in qualification; a reply that only refuses or deflects fails (extends T20.3).
- **Feasibility:** yes with existing components; the additions are one component row, one policy mode in a declaration, and one acceptance test. PROPOSED Amendment 1 to ADR-074 records the mode.

### EA-D08 Margin enforcement and CE spending authority (EA-4; R2-03)
- **Two obligations, two layers, never merged.** CE spend authority (C-043, AD-016) bounds the **customer's** third-party spend (ad wallet, boosts); WBE caps bound **WAOOAW's own delivery cost and the customer's entitlements** (C-088 to C-091, ADR-066). **CE takes no part in margin enforcement.**
- **Order at run time:** PR loop (`LadderGuard` order) then WBE `estimate` then WBE `reserve` (atomic; WBE is final on money, ADR-066 s4) then, for any external effect, BP pre-flight and CE `REAL_WORK_EXECUTE_STEP` (ADR-069 s2). CE unavailable means no new costed action (C-079). WBE unreachable means fail closed (ADR-066 s10); only cost class `none` tools run.
- **R2-03 accepted:** C-089 says the minimum margin "may not be reduced by any other institution, office, or process". **Architectural invariant: there is no per-hire, per-package or per-period override path for the margin floor anywhere in WBE, PR, BP or CE.** The only change route is a Founder Action on the global minimum margin in `platform_config` and the Procurement Ledger. A "Founder cost-exception" mechanism must not exist.
- Enforcement has one production mode, ENFORCE. Rollback of a cost-bearing capability is the Founder switch OFF (fail closed); a failed switch reload keeps OFF (PIE evidence on switch behaviour).

### EA-D09 Hard ceilings, worst case and stress (R2-04; CBA-R07)
- A **ceiling is an attempt limit enforced by the ladder**, not an average. Automatic attempts per costed step: **two** (ADR-066 s4); a third returns `NEEDS_OWNER_YES` and, if the owner agrees, is a new PWU (M4).
- **Exposure bound:** per period, `ITEM_CEILING` (per activity) and the new `PERIOD_COST_CAP` (per hire per period) are enforced atomically in `reserve`; unknown price holds; reservations expire and a late success is recorded by `reconcile` as a late settlement **absorbed by the platform and counted toward the discrepancy rule** (ADR-066 s5), which maps exactly to CBA's `FAILED_ATTEMPT_COST`.
- **Combined stress** is a CBA domain result; the architectural requirement is that none of its adverse inputs (rate rise, retries, carried units, payment cost, credit) can cause the **platform to execute beyond a cap**: rate changes are versioned on receipts and apply to the next reserve; `margin_watch` re-runs after every rate authorisation and raises an operator alert; the cap holds regardless of rate.
- A realised shortfall caused by customer-right events (credit, tax-rate change) is **detected and recorded, not prevented** (EA-D10).

### EA-D10 Margin ledger, credit notes, remedies (R2-05; CBA-R06)
- **Not a second ledger.** The margin ledger is a **derived read model in WBE** over settlement receipts (each carries catalogue thread id, rate version and paise, keyed by reservation id, so a cost event appears **exactly once**), late settlements, invoices and credit notes (existing, immutable). Status `COMPLIANT` or `SHORTFALL_RECORDED` with cause codes is computed; it is never supplied by an agent.
- **Compensating entries only** (DP-005): restoration of PWU after settlement, credits and corrections are new entries referencing the original.
- Work-state remedies (CBA section 10) are recorded **per activity by PR** as a closed state set (`UNATTEMPTED`, `FAILED`, `PARTIAL`, `REJECTED_DEFECT`, `REJECTED_PREFERENCE`, `DELIVERED`) written to the activity's receipt; the customer remedy follows the state, never WBE's margin position.
- A lawful credit (C-038) is never delayed by any enforcement code path.

### EA-D11 Owner-facing capacity language (M1; C-051)
`GET .../offering-usage/balance` already returns remaining capacity per component with a plain-language line (ADR-066 s6). The plain line is composed from DMA's plan and remaining PWU ("about eight posts with pictures"), passes the vocabulary linter, and is stated at regular intervals and at material thresholds (C-051). **No string visible to the owner contains PWU, unit or token** (a lint test, extending the existing vocabulary linter). Customer-visible "usage unit" translation is the C-051 `UsageUnit` concept.

### EA-D12 Top-up and allowance basis (M2, M3)
Top-up: price = 25 percent of the monthly hire (D7), contents derived; WBE rejects a configuration that cannot meet the floor; a top-up never funds ad spend and ad spend never buys units (ADR-066 s8, C-056); none is sold while a concierge pilot runs without a customer price. Allowance basis: lesser of D6 and the margin-capacity bound (M3). Both rules are configuration.

### EA-D13 Professional intelligence and the 23 competencies (item 1, 2)
- The target is delivered as **capabilities declared as data** in the employed-capability declaration (admitted skills, operations, actions, owner-facing line), executed by the **one** planner (ADR-074). The 23 competencies are an assessment lens (R034 as amended): they decide acceptance and the activity catalogue, not new components.
- **Layers:** L1 and L2 platform-controlled, L3 domain pack, L4 skill, L5 customer context, L6 this turn, **sealed by BP** and digest-bound (ADR-064, ADR-065 s3). Expertise assets are L3 and skill-expertise governed assets with the status lifecycle of T4; only admitted assets are consulted.
- **Autonomy levels** map to existing approval classes: A0 and A1 are owner items (`PLAN_NODE`, `CONTENT`, `FINDING`, `DIGEST`); A2 is artifact plus exact-version approval plus CE `REAL_WORK_EXECUTE_STEP` with a closed operation (ADR-067, ADR-069 s2); **A3 (standing rule) is never granted**: ADR-069 s1 states SPEND and MONEY_REQUEST are never eligible and nothing is eligible at launch (FD-3).
- **Sufficiency of WC-228 intelligence (F03):** reuse the architecture; qualification of the new requirements rests on T20 and the WC-228 gates (A12, A3, B8, C7, expertise review). Architecture does not assume them closed.

### EA-D14 LLM independence and portability (item 3; F38)
ADR-073 (accepted): portable definitions carry **no model or provider identifier** (a lint enforces it); the model execution profile is a separate sealed artefact (ADR-065); routing by task, tier and cost lives in the registry and router; fallback is one tier down, visible. The cross-model protocol (T20.4) conforms if arms differ only in the model binding, each model has a compiled profile that passed the conformance gate (ADR-073 s4, s5), and **absolute** qualification thresholds apply to every model as well as relative comparison (R2-07; CSA owns the thresholds). A model that wins on quality but breaks the allowance is reported with the numbers, not hidden.

### EA-D15 Multimedia (EA-5; item 11; F09)
- **Reuse:** AIR media jobs (refuse before spend, render, label, scan stored bytes, proof, store), the fail-closed scanner (ADR-061), vendor registry rows disabled until the Founder enables them (ADR-063 s2). Job kinds clip, avatar, voice exist in the model; **only the image vendor is implemented** (PIE evidence).
- **Required before any video, voice or avatar build (not before the specification):** (1) **ADR-061 Addendum 1 (PROPOSED):** ADR-061 states audio and video are separate scanner decisions and each kind needs its own adapter qualification; (2) a vendor choice, which is a technology selection and therefore needs an authorised ADR (office card) once the Founder authorises it (FD-6); (3) Thread Catalog entries: the Founder registered `media.clip_5s` and `media.avatar_minute` (ADR-066 s7); **voice, storage and payment fee are not in that registered list** (the ADR names none), so they need Founder Action (C-091); (4) counsel for likeness, voice cloning and music; the `mediaUploads` gate stays off until the scanner level L3 is qualified or counsel has answered (ADR-061).
- **Inspection** is a platform verification step whose cost is a cost event and whose result is evidence; the owner's **exact-digest approval** (ADR-067) is unchanged and is the authority.
- **Publication of video or carousel:** same effect class as an admitted operation (`PUBLIC_POST`), so a **publication-contract amendment (CSA)**, not an ADR-069 addendum, plus the `SandboxGuard` family rules.

### EA-D16 Channel execution, admission and capability evolution (EA-9; item 12)
- **Already admitted (ADR-069 s1), dormant:** E1 `gbp.post.create`, `gbp.profile.update`, `gbp.review.reply`; E2 `email.send`; E3 `meta.ads.boost.*`; E4 `booking.*`, `payment.link.create`; E5 comment, DM and WhatsApp replies and templates. Instagram and Facebook text and image publishing (ADR-063 s3).
- **Not admitted (each needs its own addendum, and counsel where the pack names it):** deletions, refunds, audience upload and deletion, conversion upload, Google Ads, **website publish**, Facebook media, event and Page-field changes, hiding or liking comments.
- **Admission sequence for any new operation:** (1) ADR addendum if the effect class is `DIRECT_MESSAGE`, `SPEND`, `MONEY_REQUEST`, `RESERVATION`, a deletion or a new executor; otherwise a publication-contract amendment; (2) the closed operation list and `REAL_WORK_EXECUTE_STEP` binding (CE evaluator denies an unlisted operation); (3) a `SandboxGuard` family on by default, lifted only by the Founder per family, relationship and environment; (4) Thread Catalog entries; (5) skill block `operations[]` and `billingComponents`; (6) manifest digest admission; (7) Founder lift. **A phase-3 website writer and an audience-upload operation are new executors**; they are target capabilities, not increment scope.
- **Where each thing runs:** executors in BP beside custody (ADR-063 s3, s4); observation in PR; customer-named URL fetch and media in AIR. Nothing moves.

### EA-D17 Skill lifecycle and admission (EA-6; F02)
The manifest is the only authoring source; the BP `skills` row is the copy admitted at assignment from the live adapter's digest; drift is a deployment defect (ADR-064 s1). **Add:** new manifest entry and admission act. **Extend:** version bump with pinned in-flight work. **Consolidate:** the new skill carries the old ids as `legacyAliases`; the old rows go `DEPRECATED`. **Replace or retire:** `DEPRECATED` with lineage. A new or retired **stable id** is an ADR-071 vocabulary amendment; a new payload type is not. Competencies never become manifest entities. No catalogue size is a target.

### EA-D18 Lifecycle and billing architecture (M5; items on employment lifecycle)
Billing is **event-driven timestamped ledger entries with minute-level precision** (AD-014). Pause, resume, terminate, upgrade, downgrade, renewal, grace and suspension are billing events; the policy that interprets them (pro-rata credit or service to period end) is **configuration of the lifecycle policy**, so either Founder ruling on M5 is implementable without architectural change. Customer evidence window (P-14): the owner can see what the professional did, its receipts and its plan through the workbench and evidence panel (PIE evidence on surfaces).

## 4. Six-core ownership and boundaries for WC-229

| Mechanism | Owner | Does not own | Basis |
|---|---|---|---|
| Authority, evidence, kill switch, final check of external effects | **CE** (no change) | margin, capacity, plans | C-079, ADR-069 s2 |
| Custody of context, facts, approvals, executors, ledger, plans as owner items, work-state records | **BP** | model calls, inference | ADR-063 s4, ADR-068 |
| Orchestration, planner, `EngagementPolicy` modes, observation reads, deterministic aggregation, plan validation, ladder order, continuity mode selection | **PR** | prices, weights, credentials | ADR-074, ADR-063 s3 |
| Inference, tier routing, media jobs, scanner, customer-named fetch | **AIR** | what is allowed, what it costs | ADR-065, ADR-061, ADR-063 |
| Packages, components, allowances, rates, floor test, estimate and reserve and settle, top-up, margin read model, credit notes | **WBE** | which skill runs | ADR-066, ADR-034 |
| Surfaces: plan, capacity statements, approvals, evidence, billing | **Web** (reads through BP only) | any direct path to PR, CE, ledger | ADR-046 |
| Expertise, capability declarations, metric dictionary, activity ids, payload types, allocation priors | **DMA** (governed assets) | reusable mechanism code (R033) | ADR-064 |

## 5. Reuse, extension and new

| Area | Reuse as is | Compatible extension | New |
|---|---|---|---|
| Planning | Planner, `PLAN` action, `PLAN_NODE` | `CAPACITY_PLAN` payload type; plan validator port | none |
| Metering | Offering-usage chain, estimate, balance, ladder, expiry, thread catalog | Weighted reserve, `restore`, `PERIOD_COST_CAP`, activity catalogue, pooled floor test | margin read model |
| Allowances | Per-component allowances | Duty, conversation, continuity components | none |
| Ledger | Predictions, results, reconciliation, lessons, append-only | Lesson metadata, uniqueness constraint, computed supersession filter | none |
| Observation | Gateway, registry, `source_policy`, cache, facts | Metric record fields, new source rows | none |
| Media | Job pipeline, scanner, label, proof, retention | Per-kind adapters, video and audio safety addendum | vendor adapters (after FD-6) |
| Execution | E1 to E5 admitted; sandbox guard | Format validation (carousel, caption, asset count); publication-contract amendments | website, audience-upload executors (target) |
| Intelligence | Layers, sealing, tier routing, one-tier fallback, replayable turn record | Continuity mode; `learnedFrom` binding checks | none |

## 6. Architectural invariants and acceptance conditions (fitness checks)

| ID | Invariant | Acceptance |
|---|---|---|
| INV-01 | No second planner, ledger, store, scheduler or evaluation framework | Diff review; no new service in compose |
| INV-02 | No owner-visible string contains PWU, unit or token | Vocabulary-linter test over every owner surface |
| INV-03 | A skill states component and activity ids, never rupees or weights | Contract test: a skill request naming a rupee amount or weight is refused (ADR-066 s3) |
| INV-04 | `weight x pwu_ceiling >= sum(thread rate x max units)` for every activity, from Thread Catalog rates | Configuration test rejects a violating activity |
| INV-05 | Weighted reserve and settle are atomic against the pool and `PERIOD_COST_CAP`; replay is idempotent | Concurrent reservation test; replay test |
| INV-06 | No override path for the margin floor | Static and runtime test: no code path reads an exception flag; only `platform_config` changes the minimum |
| INV-07 | WBE unreachable means no costed tool runs; CE unavailable means no new costed action | Fail-closed tests (ADR-066 s10, C-079) |
| INV-08 | Components are isolated: production cannot draw on `CONTINUITY_RESERVE` or duty allowances | Cross-component draw test refused |
| INV-09 | The essential communication set needs no inference and no allowance | Test with WBE and AIR unavailable |
| INV-10 | Continuity and economy modes never use a tier below AD-022's minimum for the prompt class and state any fallback | Router test; disclosure line present |
| INV-11 | Each cost event appears once, keyed by reservation id | Reconciliation test; late success recorded once |
| INV-12 | Restoration, credit and correction are compensating append-only entries | No UPDATE or DELETE path |
| INV-13 | A prediction is reconciled at most once, by a database uniqueness constraint | Concurrency and interruption tests (AC145, AC146) |
| INV-14 | Lesson supersession is a new referencing row; filters are computed | No update path; contradicted lesson excluded from requests |
| INV-15 | `learnedFrom` ids are a subset of lesson ids in the request | Proposal validator test |
| INV-16 | Plan validator: planned plus reserve not above the pool; bounds from the declaration; phase and consent gates | Fixture tests (CBA acceptance a to h) |
| INV-17 | Every external effect goes through BP pre-flight and CE `REAL_WORK_EXECUTE_STEP` with a listed operation | Contract test: no provider call without a prior CE decision id (ADR-063 s4) |
| INV-18 | `SandboxGuard` is on by default for every family in every environment | Contract test (ADR-069 s3) |
| INV-19 | No model or provider identifier in a portable definition | Lint (ADR-073 s3) |
| INV-20 | No query reads two relationships without an explicit per-relationship loop | Test (ADR-068 s8) |
| INV-21 | Rates, weights, ceilings, percentages, prices and caps are records, not code | Static scan for literals; configuration tests (DP-003) |
| INV-22 | A lawful credit or termination is never delayed by enforcement | Lifecycle test (C-038) |

## 7. Pillar and principle conformance (EA-8; F26, F30)

The **Platform Pillar Register** (P-01 to P-17) is in `strategy/FOUNDER-SESSION-2026-08-07-customer-first-decision.md` section 4; it was produced in Founder sessions of 2026-08-06 and 08-07, is a strategic record, is **not a ratified design principle**, and its status column predates later work. WC-229 maps as follows.

| Pillar | WC-229 conformance |
|---|---|
| P-01 CE, P-02 Evidence First, P-03 Emergency Stop, P-04 Audit sink | CE unchanged; every external effect via `REAL_WORK_EXECUTE_STEP`; essential set includes stop; evidence for every receipt and plan |
| P-05 Professional Runtime, P-06 AI Runtime | Planner, continuity mode, tier rules, media jobs; PII scrub before dispatch (ADR-065 s5) |
| P-07 Compile gate | No change |
| P-08 Trust Layer (CTG, vault, registry) | New sources, media kinds and operations are registry rows through the gateway |
| P-09 WBE | Pooled component, floor test, margin read model (EA-D06, D10) |
| P-10 Agency engine | `AGENCY_OPERATIONS` scope stays one client at a time; no change |
| P-11 Skill architecture | Skill lifecycle (EA-D17); competencies are a lens |
| P-12 DMA Agent | The target professional |
| P-13 DPDPA spine | Purpose-specific consent checked before approval and at dispatch (ADR-067); lead and contact data minimised (ADR-068); retention FD-21 pending counsel |
| P-14 Customer evidence window | Decision trace and plan visible to the owner (EA-D18, section 10 of CBA) |
| P-15 Web portal | Plan, capacity statement, approvals, billing |
| P-16 WhatsApp hiring | Not changed |
| P-17 Learning flywheel | Per-relationship only; no pooling (ADR-068 s8) |

Design principles DP-001 to DP-025 and drivers AD-001 to AD-028 apply as stated in the invariants (notably DP-003, DP-005, DP-007, DP-008, DP-011, DP-020, DP-025; AD-014, AD-016, AD-022). **Recommendation FR-6:** the Founder refreshes the register's statuses and ratifies it as a Design Principle appendix, which also gives future reviews a named conformance basis.

## 8. Disposition of findings and requirements

Full table: `registers/ea-disposition.csv`. Summary:

| Item | Disposition |
|---|---|
| F02 skill freeze | Closed by EA-D17 and R034 as amended |
| F03 intelligence sufficiency | Architecture reusable; qualification gated on WC-228 (EA-D13) |
| F09, F10, F12 multimedia, channels, publication | EA-D15, EA-D16; carousel and reels via publication-contract amendment (CSA) |
| F14 observation coverage | EA-D03 (source rows, metric record, aggregation library) |
| F16, F17 ledger | EA-D05: existing behaviour kept; metadata extension; `learnedFrom`; uniqueness invariant |
| F24 cost attribution, F25 rollback safety | EA-D06, D08, D09, D10 |
| F26 pillars | Section 7 (Platform Pillar Register mapping) |
| F28 EA decisions | Answered here (section 1) |
| F30 CE fitment | EA-D08, EA-D13, EA-D16: no new CE action type; no CE role in margin |
| F38 cross-model | EA-D14 |
| R2-03 margin exception | Accepted; invariant INV-06 |
| R2-04 worst case | EA-D09 (attempt-limit ceilings, atomic caps) |
| R2-05 credit notes | EA-D10 (derived margin ledger; compensating entries) |
| CBA-R01 | Architecture: activity catalogue and weights are declarations; compatible (EA-D06) |
| CBA-R02 | Architecture: planner output plus platform validator (EA-D02) |
| CBA-R03 | Architecture: separate component and policy mode (EA-D07); amended by M7 |
| CBA-R04 | M2: D7 prevails; derivation rule |
| CBA-R05 | Platform decision trace only; fit logic is DMA content |
| CBA-R06 | EA-D10 closed work-state set per receipt |
| CBA-R07 | EA-D09 enforcement bounds; stress results remain CBA |
| CBA-R08 | EA-D06: compatible; extensions in implementation scope |

## 9. Proposed ADR amendments (text in the companion file)

| Proposed | Subject | Needed when |
|---|---|---|
| **ADR-066 Addendum 1** | Pooled work-capacity components, weighted reserve, `restore`, `PERIOD_COST_CAP`, ring-fenced allowances, margin read model, owner-language rule, allowance basis, attempt limits | Before P6.8 |
| **ADR-068 Amendment 1** | Lesson metadata, append-only supersession, uniqueness constraint, observation metric record | Before P4.6, P4.7 |
| **ADR-074 Amendment 1** | Continuity mode and component selection in `EngagementPolicy`; plan validator port | Before P1.7 |
| **ADR-069 Addendum 1** | Capability admission sequence and candidate list | Before P3.4 beyond validation |
| **ADR-061 Addendum 1** | Video and audio safety, per-kind qualification, likeness consent gate | Deferred until FD-6 |
| ADR-071 | No amendment (payload types only) | n/a |

## 10. Handover to the Chief Solution Architect

EA fixes these decisions; CSA designs the solution without reopening them. CSA-2: transition, retry and idempotency tables for plan validation, delegated reallocation, work-state recording, continuity mode, the weighted reserve and `restore`, campaign states and lifecycle states, using EA-D02, D06, D07, D10 and the invariants. CSA-3: the metric record schema (EA-D03 fields) as an additive extension of `observation_facts`; missing-data representation; evidence provenance classes (ADR-068 s5). CSA-4: what "controlled" means with current tooling; experiments are payload types, assignment uses existing audience tooling only. CSA-5: per-story migration and rollback; additive columns only; rollback by switch OFF. CSA-6: reservation, settlement, late settlement and `restore` flow for pooled consumption; idempotency keys; uncertain exposure; where `PERIOD_COST_CAP` is read. CSA-7: readiness verdict; the weighted-reserve confirmation (E1) is the first spike; the absolute and relative qualification thresholds for models (R2-06, R2-07). CSA-8: concrete data flows for the T17 table; retention per ADR-068 s6 (FD-21, counsel to confirm). CSA also owns: the publication-contract amendments for carousel, reel and caption limits; the schema mapping of the shared fields (note `observationPlan`, `payloadDigest`, `timeZone` field names were not found by PIE); the `restore` and `PERIOD_COST_CAP` API shapes; and every acceptance condition above as test specifications.

## 11. Exact specification and contract amendments for PIE

| Where | Amendment |
|---|---|
| Spec T16.1, T16.2, contract R050 | Replace "creative units" and owner-facing "units" with PWU as **internal** accounting; add the owner-language rule (INV-02); amend per CBA after M1 to M4 |
| Spec T16.3 and T16.4 | Remove any "Founder cost-exception"; state INV-06; ceilings are two automatic attempts; ENFORCE only |
| Spec T15 | Margin ledger is a derived WBE read model over receipts, invoices and credit notes; compensating entries only |
| Spec T13 | Add the uniqueness invariant, `learnedFrom` binding and lesson metadata per EA-D05; minimum-data rule |
| Spec T12 | Collection by PR through the registry and the schedule-trigger pattern; metric record on `observation_facts`; aggregation library; owner-stated counts are `OWNER` or `SAID` |
| Spec T9, T10 | Media per EA-D15; channel admission sequence per EA-D16; website publish and audience upload are not admitted |
| Spec T18 | Replace "no pillar list exists" with the Platform Pillar Register mapping of section 7 |
| Spec T6 inventory | Add A3 never granted; capabilities are declarations on the one planner |
| Spec T17 security and observability | Reference INV-08, INV-09, INV-17 to INV-20 |
| Spec T20.3 | Add NC-11 (continuity reply that only refuses) and NC-12 (an owner-visible string naming PWU or units) |
| Spec T20.4 | Absolute thresholds for every model plus relative comparison; compiled profile per model |
| Contract stories | P1.7 depends on ADR-074 Amendment 1; P4.6 and P4.7 on ADR-068 Amendment 1; P6.8 on ADR-066 Addendum 1; P2.6 on FD-6 and ADR-061 Addendum 1 |
| Contract R034 note | Consolidation through `legacyAliases` |
| Contract FD list | Add FR-1 to FR-8 of section 12; mark FD-13 as "counsel confirmation of FD-21 (ADR-068 s6)", not a new decision |
| Decision package | Mark EA-1 to EA-9 answered with this response; CSA items reference sections 3 and 10 |

## 12. Founder-reserved recommendations

| # | Decision (why only the Founder) | Evidence | Recommended | Alternative and consequence | Exact decision |
|---|---|---|---|---|---|
| FR-1 | Accept the PROPOSED ADR amendments (C-031) | Section 9 and companion text | Accept ADR-066 Add. 1, ADR-068 Am. 1, ADR-074 Am. 1 now; ADR-069 Add. 1 with P3.4; defer ADR-061 Add. 1 until FD-6 | Rejecting ADR-066 Add. 1 means pooled capacity cannot be built compatibly and the Founder must choose another route | Accept or amend each |
| FR-2 | D7 against a fixed top-up (Founder decision recorded in ADR-066) | M2 | D7 prevails; contents derived | Keeping INR 865 reopens D7 | Confirm D7 stands |
| FR-3 | D6 against ceiling sizing | M3 | Granted allowance = lesser of D6 and margin capacity | Using only ceiling sizing reopens D6 | Confirm the rule |
| FR-4 | C-038 and AD-014 against D2 (constitutional) | M5 | Founder and Constitutional Analyst rule; architecture supports both | Leaving it unruled keeps the lifecycle non-conformant on one reading | Pick: D2 satisfies C-038, or termination becomes pro-rata |
| FR-5 | Record 60 percent in the Procurement Ledger (C-089) | M6 | Record it | The ledger keeps 55 percent | Founder Action |
| FR-6 | Refresh and ratify the pillar register | Section 7 | Ratify as a Design Principle appendix | Without it conformance cites a strategy record | Approve |
| FR-7 | Authorise a vendor ADR for video, voice and avatar (technology selection needs an ADR) | EA-D15 | Authorise after FD-6 choice | Deferral keeps video target-only | Authorise or defer |
| FR-8 | Thread Catalog Action for voice, storage and payment fee (C-091) | ADR-066 s7 lists none of them | Register when phase and measurement need them | Unregistered cost cannot be incurred | Founder Action |

Already decided and not re-asked: fee range, 60 percent floor (record pending), optimise across skills, no assumed ads, D6, D7, FD-21 retention (counsel to confirm).

## 13. Residual blockers, risks and verification limits

**Blockers for implementation readiness (not for deterministic stories):** CSA answers (CSA-2 to CSA-8); Founder FR-1 to FR-5; FD-4 read-back; CBA amendments M1 to M4 and M7; WC-228 gates for any qualification claim; the research author's AC001 to AC013 mapping.
**Risks:** weighted multi-unit reserve may not be supported today (E1); `restore` is a new operation on a money path; the pooled floor test touches the pricing validator; video and voice safety is an unsolved qualification (ADR-061); GST and rate shocks remain customer-right and law events that the architecture detects but cannot prevent.
**Verification limits:** I did not read `src/`, tests or the package engine; statements about implemented behaviour are PIE evidence or ADR text. Unverified: weighted reserve support; that `learnedFrom` is implemented and checked; the vocabulary linter's coverage of billing strings; `margin_watch` behaviour; whether every observation source already carries a Thread Catalog entry; the existence of the `PERIOD_COST_CAP` analogue (`MONTH_CAP` may overlap). ADR-065 itself notes the PII scrub implementation was not verified. No institutional answer other than the CBA's was available or used.

No implementation, expenditure, deployment, publication, admission, pricing change or activation is authorised by this response.
