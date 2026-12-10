# DMA Skills Wave 2 Pack: See What Works, And Be Found (Analysis)

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-skills-wave-2-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 |
| Status | **CANDIDATE.** Documentation only; authorizes no implementation |
| Reader | Platform IT Expert (INST-010), who builds each skill from its section without asking a question |
| Rules followed | [dma-skill-pack-template.md](dma-skill-pack-template.md) (headings, rules 1 to 9, identifier `SK-<ID>-R###`) |
| Skill facts from | [skills-data.js](../../../strategy/dma-brainstorm/skills-data.js) (`INV`, `NEEDS`, `USES`, `FULL['9']`), [skills-full-c.js](../../../strategy/dma-brainstorm/skills-full-c.js) (P4, 10, 10b), [skills-full-d.js](../../../strategy/dma-brainstorm/skills-full-d.js) (20, P1, 12, gaps of 9), [google-reputation-walkthrough.html](../../../strategy/dma-brainstorm/google-reputation-walkthrough.html), [mesh-contracts-level-1.html](../../../strategy/dma-brainstorm/mesh-contracts-level-1.html) to `-3.html` |
| Mesh packs read | [A](dma-group-a-skill-invocation-build-pack.md) (nine tools, loop), [C](dma-group-c-observation-build-pack.md) section 4 (sources), [D](dma-group-d-inference-build-pack.md) (layers, tiers), [B and L](dma-group-bl-context-and-ledger-build-pack.md) (context, ledger), [F](dma-group-f-approvals-build-pack.md) (proposal to item), [N](dma-group-n-owner-notifications-build-pack.md) (alerts) |
| Contracts read | [demand and search contract](dma-demand-search-lifecycle-and-advanced-solution-contract.md) (sections 4, 5.2, 7.5, 8.1, 8.4, 9.4), [content and social contract](dma-content-and-social-publication-solution-contract.md) (sections 4, 9) |
| Code read | [adapter.py](../../../src/digital-marketing-agent/digital_marketing/adapter.py) `OPERATIONS`, [operation.py](../../../src/digital-marketing-agent/digital_marketing/operation.py), [measurement.py](../../../src/digital-marketing-agent/digital_marketing/measurement.py), [discoverability.py](../../../src/digital-marketing-agent/digital_marketing/discoverability.py), [lead_management.py](../../../src/digital-marketing-agent/digital_marketing/lead_management.py), [operating_scale.py](../../../src/digital-marketing-agent/digital_marketing/operating_scale.py), [advanced_capabilities.py](../../../src/digital-marketing-agent/digital_marketing/advanced_capabilities.py), [real_work.py](../../../src/digital-marketing-agent/digital_marketing/real_work.py) |
| Carry-over rule | Outcome, baseline, goal measure, ladder, observe, infer, explain, simulate, act, improve, journey, guard rails and prompt are the Enterprise Architect's data, carried over unchanged. Where data, code or a pack disagree or are silent, the section 11 of the skill says so with an owner; nothing is filled in |
| Rupee rule | No rupee amount appears. The data's simulate rows for skills 9 and P1 carry one; this pack states them as "moving the included boost allowance between channels" (template rule 7) |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([EA](dma-mesh-ea-batch-3-2026-12-10.md) item 15; [BA](dma-mesh-ba-batch-2-2026-12-10.md) PC-8 for skill 12 and PC-10). ADR-069, ADR-070 and ADR-071 are PROPOSED, taken in the Founder's role, pending his confirmation; every BA score, threshold and window is a launch default (LD) the Founder-in-role confirms |

## 2. The Seven Skills And The Platform They Need

Platform step and groups are from [the sequencing decision](dma-mesh-sequencing-analysis-and-decision.md) section 9. Every skill also needs the always-on groups A, B, D, L, M. `Fc` is the core of approvals. Plan depth is Starter / Runner / Winner (F full, L lite, B built in, A add-on, N not in plan).

| Skill | Name | Family | Depth | Status today | Platform step | Groups beyond always-on | Gate class (sequencing) |
|---|---|---|---|---|---|---|---|
| 9 | Performance analytics and reporting | F6 See what works | L/F/F | contract | 2 | C, Fc, H, N | owner and public data |
| P1 | Revenue attribution | F6 | N/F/F | prop | 2 | C, Fc | owner and public data |
| 12 | Conversion optimisation | F6 | N/N/F | spec | 2 | C, Fc | owner and public data |
| 10 | Local SEO | F2 Be found | N/L/F | spec | 2 | C, Fc | outside party |
| 10b | Generative engine optimisation | F2 | N/N/F | spec | 2 | C, Fc | owner and public data |
| 20 | Crisis communications | F7 Stay safe and trusted | A/A/F | spec | 2 | C, Fc, N | owner and public data |
| P4 | Listings and citations | F2 | N/L/F | prop | 2 | C, Fc, H | outside party |

Section 3a lists where the groups and the step above disagree with the skill data; the sequencing table is carried as written.

## 3. Shared Services (build once, used by all seven)

| # | Shared service | Used by | What to build once | Existing base |
|---|---|---|---|---|
| S1 | **Tool declarations** | all | One entry per skill version and operation in `src/digital-marketing-agent/contracts/tool-declarations.v1.json` (new, pack A 4.4). A tool not declared is refused. Wave 2 declares only `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `credit.estimate`, `policy.check`. None declares `media.*` or `contact.read` | none (file is new) |
| S2 | **One analytics fact set** | 9, P1, 12, 10, 10b, 20, P4 | One normalised record `{metric, value or missing, unit, window, source, method, provenance, observedAt, confidence, limitations}` built from `context.read` facts, `ledger.read` rows, platform result events and `observe.read` facts. States `AVAILABLE, PARTIAL, STALE, UNAVAILABLE, DISPUTED`; a missing metric stays missing and is never zero | `MetricObservation`, `ObservationState`, `ObservationSnapshot` in measurement.py (social slice only) |
| S3 | **One source-attribution rule** | 9, P1, 12, 10, 10b, 20, P4 | Any number the owner sees names its source, method, window, confidence and known ambiguity; thin evidence reads "not enough information"; no invented attribution; provider engagement is not a customer conversion | `ObservationSnapshot` attribution fields; `ConversionObservation` (lead_management.py); `NOT_ENOUGH_INFORMATION` (real_work.py) |
| S4 | **One evidence rule** | all | No claim without a tool result id or the owner's own words; each fact carries provenance `OWNER_SAID` (pack B `SAID`), `OBSERVED` or `INFERRED`, and a date | pack B 4.1 mapping; `EvidenceFact` in discoverability.py |
| S5 | **One "not available" answer** | all | When `observe.read` returns `source_not_enabled`, `needs_connection`, `scope_missing`, `source_unavailable` or `read_budget_reached`, the skill states what it can say from buildable sources and "not enough information" for the rest, naming what is missing | pack C status codes |
| S6 | **One recommendation proposal shape** | 9, P1, 12, 10, 10b, 20, P4 | A `FINDING` proposal with `payload{type, recommendation, evidence[], ownerAction, limitations, expectedRange{low, high, unit, confidence, horizonDays}, targetSkill}`, always paired with one `PREDICTION` proposal for its range. `sideEffects` empty | `FINDING` and `DIGEST` kinds of `ProposeAsync` (pack B section 3); `ProposalGuard` (pack A) |
| S7 | **One prediction and "not enough data" rule** | all | A prediction is a range with confidence, horizon and basis ids, written before acting; with no basis or too thin a ledger the skill says "not enough data" and claims no improvement | pack L 5.2; minimum data 60 days is a placeholder (pack L 13.1) |
| S8 | **One owner-count input** | 9, P1 | The weekly question "how many enquiries and bookings, and from where?" and its stored answer as an `OWNER_SAID` fact that `context.read` returns. Built once on the platform side | none: `ProfileFieldCatalog.cs` has no enquiry or booking field; `ChatFieldCapture.cs` is the capture path |
| S9 | **One prompt layer family** | all | L3 `domain_<business_domain>@<n>` chosen by the platform; L4 per skill, working names below, pinned `name@version`, released after the replay set passes (pack D 13, FD-14). No free-form prompt | pack D registry (not built) |
| S10 | **One readiness-gate refusal** | all | If the gate of the skill is not met the operation returns no proposals and a status `NOT_READY` that names the missing gate item in the owner's tone. The exact result shape is for the Platform IT Expert; the rule is fixed here | none |
| S11 | **One draft rule** | 12, 10, 10b, 20, P4 | A drafted text (page copy, statement, correction) is proposed only after `policy.check` returns ALLOW or ALLOW_WITH_CHANGES, and every sentence cites a fact id. If `policy.check` is unavailable no draft is proposed; the skill proposes a `FINDING` without copy. Fail closed | `UNAPPROVED_CLAIMS` screen inside `create_platform_drafts` (operation.py line 273) is the only claims check today |
| S12 | **One cadence trigger** | all | An operating-cycle entry per skill and cadence. Only `MARKETING_PERFORMANCE_AND_IMPROVEMENT` monthly (`GOAL_CHECK_WEEK_2`) exists | `employment-interface-manifest.v1.json` cadence list |
| S13 | **One crisis class list** | 20 (and P5 later) | One list of event classes that route to the owner without a draft | `CRISIS_TYPES` (advanced_capabilities.py) and `CRISIS_CLASSES` (operating_scale.py) differ; see 3a |

### 3a. Where The Sources Disagree Or Are Silent (raised, not resolved)

| # | Disagreement | Between | Owner |
|---|---|---|---|
| D1 | Skills 10, 12, P4, 9, 20, 10b are "platform-ready at step 2", but the data `NEEDS` and `ANY` also require other skills: 10 needs P7 (step 6); 12 needs P7 and 9; P4 needs 6 (step 6); 9 needs one of 4, 5, 6, 7; 20 needs one of 4, 5, 6; 10b needs 10; P1 needs 9. The sequencing analysis counted platform groups only and said the map "must be confirmed skill by skill" | `NEEDS` / `ANY` against sequencing section 9 | Chief Solution Architect with the Enterprise Architect |
| D2 | `USES` omits `conn` (group H) for 10, 10b, 12 and 20 although their connect rows name Search Console, analytics and Meta and Google review monitoring; and omits `policy` (group I) for 12, 10, 10b, 20, P4 although their guard rails need a claims or truth check. The group map therefore lacks H and I for those skills | `USES` against connect and guard rows | Chief Solution Architect |
| D3 | Group H (pack H) has no Google connection at all (Search Console, Analytics, Business Profile). Skills 9, 10, 12 and P4 name them. **DECIDED 2026-12-10 (Enterprise Architect, record section 3.6):** Google joins the connection interface as one connector family `GOOGLE` with separate scope groups (Business Profile, Search Console, analytics), each consented on Google's own screen; the path built is per-customer OAuth; connection facts gain the scope groups granted, review status per scope group and Business Profile API access; the work belongs to WC-217 story 2 (first part); `google.business_profile` stays not selectable until the connection, OAuth verification, Basic API access on a verified pilot profile 60 days or older, the Thread Catalog unit and the custody decision are done. Remaining acts: the Founder (Google Cloud project, OAuth verification, pilot profile) and the Security Architect (custody decision before any live Google token) | pack H against the data | Platform IT Expert; Security Architect; Founder |
| D4 | No pack C source exists for Search Console, web analytics, AI-answer sampling, or any directory. **DECIDED 2026-12-10 (Enterprise Architect, record section 3.5):** Search Console and web analytics are **after** named steps (the Google connection of D3, OAuth verification, a connected-read source row and unit, a terms check); AI-answer sampling is **not buildable** (needs a bounded evidence study, then a technology-choice ADR); directories (Justdial, IndiaMART, Sulekha) are **not buildable** (no verified API, no scraping; Business Architect per-directory terms and intake route, then a technology-choice ADR); `search.local_results` is **not buildable** (vendor evaluation, then an ADR; an official `google.place_search` source may be evaluated first); a competitor read through `google.place_public` is **buildable now** with conditions; `meta.page_insights` is **after** the Meta scope step and review | data observe rows against pack C section 4 | Platform IT Expert; Business Architect; Founder |
| D5 | Skill 9 already has a stable id `MARKETING_PERFORMANCE_AND_IMPROVEMENT` in the descriptor and manifest with mode `SOCIAL_OBSERVATION_ONLY`, approval `PROPOSAL_ONLY`, cost unit `SOCIAL_OBSERVATION`, degradation `UNAVAILABLE`. The data reads every connected channel, Google and owner counts. The template says only skills 0, 1, 2 have existing ids. **DECIDED 2026-12-10 (Enterprise Architect, ADR-071 PROPOSED, record section 3.4):** the wired id `MARKETING_PERFORMANCE_AND_IMPROVEMENT` wins; the CDE id `MARKETING_PERFORMANCE` becomes the alias `cde-v1/MARKETING_PERFORMANCE`, with `content-v1/Skill 9` and `cde-v1/Skill 9`; spend and outcome reporting arrives as a major version | code and manifest against data and template | Chief Solution Architect (spec); Platform IT Expert (manifest loader) |
| D6 | The [demand and search contract](dma-demand-search-lifecycle-and-advanced-solution-contract.md) section 4 names stable skills `MARKETING_PERFORMANCE` (C/D), `SEARCH_DISCOVERABILITY` (D, covering local SEO and GEO/AEO as one) and `CRISIS_COMMUNICATIONS` (package E, "explicit authority" needed; the content manifest excludes package E as UNAVAILABLE). The data has 10 and 10b as two skills in one build unit, P1 as its own skill, and skill 20 as an add-on in wave 2. **DECIDED 2026-12-10 (Enterprise Architect, ADR-071 PROPOSED, record section 3.4):** 10 and 10b are **two ids** (they differ in measure, plan entitlement and readiness): 10 is `SEARCH_DISCOVERABILITY` (alias `cde-v1/Skill 10`), 10b is the new `GENERATIVE_ENGINE_OPTIMISATION`; P1 is its own id `REVENUE_ATTRIBUTION`; 20 is `CRISIS_COMMUNICATIONS` (alias `cde-v1/Skill 18`); `MARKETING_PERFORMANCE` is an alias of 9 (D5). The contract clarification (one id split into two) is the contract owner's. Package E authority stays with the Founder | solution contract against data and sequencing | Chief Solution Architect (contract text); Founder for package E |
| D7 | Rupee figures in the data (simulate rows of 9 and P1) | data against template rule 7 | none; pack drops them |
| D8 | The estimator carries monthly "reads" for skills 10 (30), 10b (40), P4 (15), 20 (10), 12 (20), P1 (10) and has **no row for skill 9**. Most of those reads have no buildable source | [cost-model.js](../../../strategy/dma-brainstorm/cost-model.js) `V` against pack C | Business Architect |
| D9 | `CRISIS_TYPES` has 8 values (REVIEW_BOMB, EXTORTION, LEGAL, REGULATORY, SAFETY, MEDIA, DATA_BREACH, PUBLIC_HARM); `CRISIS_CLASSES` has 11 (COMPLAINT, LEGAL, REGULATORY, SAFETY, DISCRIMINATION, CLINICAL, FINANCIAL, APPARENT_MINOR, EXTORTION, MEDIA, CRISIS). The data guard says "legal and health matters go to the owner"; neither list has a value named health | two code lists against data | Enterprise Architect |
| D10 | Pack N maps SAFETY to class FLOOR for an agent-declared event; `AlertPolicy.Classify` returns FLOOR only for the emergency-stop source and classes an agent-declared event by severity. Pack N already adds "one new row" (GN-R004) | pack N against `AlertPolicy.cs` | Platform IT Expert (already in pack N) |
| D11 | The walkthrough's bad-review reply admits fault ("I should have called ahead"). The demand and search contract section 9.4 says the DMA "does not admit fault" | walkthrough against contract | Founder (with counsel) |
| D12 | Provenance labels: the template says `OWNER_SAID`; pack B's mapping says `SAID`/`OWNER`. This pack writes `OWNER_SAID` and maps it to pack B `SAID` | template against pack B | Chief Solution Architect (this pack's choice, reversible) |

## 3b. Source Honesty Used In Every Skill Below

| Source id | Status (pack C section 4) | Used by wave 2 |
|---|---|---|
| `google.place_public` | buildable now; Google data at most 30 days; no cross-customer comparison; latest five reviews only | 9, 10, 20, P4 |
| `site.audit` | buildable now behind the safe-fetch controls | 12, 10, 10b, P4 |
| `instagram.connected_media` | read code exists; **not reachable until the scope-extension step and owner re-consent**; returns posting rhythm facts (count and dates) | 9 |
| `youtube.public` | buildable now | not used: no wave 2 skill observes YouTube |
| `google.business_profile`, `meta.page_insights` | **after** named steps (record sections 3.5 and 3.6): the Google connection, OAuth verification, Basic API access on a verified pilot profile 60 days or older, the custody decision and a Thread Catalog unit (Google); the Meta scope-extension step and App Review (Meta) | **not selectable until then**: 9, 10, 20 |
| `facebook.page_public`, `instagram.public_profile` | **no**: no official no-login read is verified (record section 3.5); Instagram Business Discovery through the owner's connected account is a different source (`instagram.business_discovery`) after the Meta scope step and review | **not selectable**: 9, 10, 10b, 20, P4 |
| `competitor.public`, `meta.ad_library` | unverified | **not selectable**: 9, 10, 10b, 20, P4 |
| `search.local_results` | **no**: no provider chosen; vendor evaluation, then a technology-choice ADR (an official `google.place_search` source may be evaluated first, record section 3.5) | **not selectable**: 10, 10b |
| Search Console, web analytics | **after** named steps: Google joins the connection interface with one scope group each, OAuth verification, a connected-read source row and Thread Catalog unit, a terms check (record sections 3.5 and 3.6); until then owner-given figures as `OWNER_SAID`, never `INDEPENDENT` | **not selectable** (D4) |
| AI-answer sampling, directories | **no**: no agreed method and no assistant list (a bounded evidence study, then a technology-choice ADR); no verified directory API and no scraping (record section 3.5) | **not selectable** (D4) |
| Platform data | `context.read` facts, `ledger.read`, real-work timeline events and outcome trace (WC-170), `alert.read` and `alert.delivered` events (pack N N5) | 9, P1, 12, 20 |
| What the owner says | `OWNER_SAID` fact | all |

Estimator units named by the credit guard (pack M 4.1) are `observation.read.google_place`, `observation.read.site_audit`, `observation.read.youtube_public`, `model.local`, `model.mid`, `model.frontier`. Reads of context and ledger have cost class `none`. Platform data needs no observation unit.

## 4. Skills

### Skill 9: Performance analytics and reporting

| Field | Value |
|---|---|
| Family | F6 See what works |
| Plan depth | Starter Lite, Runner Full, Winner Full. Starter monthly summary; Runner weekly; Winner full source tracking |
| Status today | `contract` (Contract only) |
| Readiness gate | Channels connected |
| Platform step and groups | step 2; C, Fc, H, N (plus always-on A, B, D, L, M) |
| Domain skill id on the wire | `MARKETING_PERFORMANCE_AND_IMPROVEMENT` (exists in the descriptor `skill_versions` and manifest; the wired id wins, ADR-071 and Enterprise Architect record section 3.4, PROPOSED, taken in the Founder's role, pending his confirmation; legacy aliases kept, scheme-qualified: `content-v1/Skill 9`, `cde-v1/Skill 9`, `cde-v1/MARKETING_PERFORMANCE`; the CDE id `MARKETING_PERFORMANCE` retires to an alias and spend and outcome reporting arrives as a major version; see D5) |
| Needs, learns from | needs 0; any one of 4, 5, 6, 7; learns from 21 |

#### 1. Owner outcome and goal

"I see what worked, in plain words."

| Item | From the data |
|---|---|
| Goal measure | Share of enquiries with a known source (then cost per enquiry) |
| Baseline | Share of enquiries with a known source; reach, engagement and clicks per channel; enquiries per month |
| Ladder | Month 1: weekly owner input in place; 50% of enquiries sourced. Month 2: 70% sourced with a tracking number or link. Month 3 (reworded 2026-12-10, Business Architect, record section 1.7; was "cost per enquiry known per channel"): enquiries per channel (owner-counted) and, where a boost ran, spend per enquiry from platform spend events |

#### 2. Operations

| Operation | What it does | Phases | Tools | Proposals | Exists? |
|---|---|---|---|---|---|
| `BUILD_DIGEST` | Monthly digest and two-month review: each goal with baseline and now, one recommendation, at most one request | observe (goals in the payload), explain, act | none today (payload carries goals); declared with the tool loop: `context.read`, `ledger.read` | `DIGEST` | **exists**: `OPERATIONS[("MARKETING_PERFORMANCE_AND_IMPROVEMENT", "BUILD_DIGEST")]` is `build_digest` in operation.py |
| `BUILD_PERFORMANCE_REPORT` | Weekly (Runner, Winner) or monthly (Starter) report: what moved, why it moved, what to do next, numbers beside the story; asks the owner's weekly question; names one experiment and the skill that runs it | observe, infer, explain, simulate, act, improve | `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `credit.estimate` | `DIGEST`, `FINDING` (next experiment), `PREDICTION`, `LESSON` | new |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Results from every connected channel: Instagram posting rhythm | `instagram.connected_media` | needs the scope-extension step and owner re-consent | "I have not seen your Instagram posts yet; I need your connection." Never guessed |
| Instagram reach, engagement, clicks | `meta.page_insights` | **after** named steps (Enterprise Architect, record section 3.5): the scope-extension step (WC-213 story 2), the tester app now and Meta App Review submission 1 (publish and insights) for other owners, and a Thread Catalog unit; until then not selectable. Decision owner for the review: Founder (long-lead playbook) | "I cannot see reach or engagement yet; I can use the counts you tell me." |
| Facebook Page results | `facebook.page_public`, `meta.page_insights` | `facebook.page_public`: **no**, no official no-login read is verified (record section 3.5). `meta.page_insights`: **after** the steps in the row above | same wording |
| Google profile: rating and review count | `google.place_public` | buildable now (30-day retention) | "not enough information" if the place is unknown |
| Google calls and directions | `google.business_profile` | **after** named steps (record sections 3.5 and 3.6): Google joins the connection interface with a scope group, Google OAuth verification, Business Profile API Basic access on a verified pilot profile 60 days or older, a Thread Catalog unit and the custody decision; an owner-connected read run in BP, tagged `google_derived`, kept at most 30 days. Not selectable until then | use the owner's weekly count or a tracking number (data gap row of skill 6); otherwise "not enough information" |
| WhatsApp results | platform events from inbox (group J) | not available before step 7 | omitted from the report, said so |
| Owner's weekly enquiry and booking counts | owner said | needs the stored fact kind S8 | asks one question; reports "not measured" until answered |
| Website traffic by source | Google Analytics, Search Console | **after** named steps (record sections 3.5 and 3.6): official APIs through the owner's own connection, Google joining the connection interface with one scope group each, Google OAuth verification (4 to 6 weeks; whether these scopes are sensitive is UNVERIFIED), a connected-read source row and Thread Catalog unit, and a terms check of storage periods for these two APIs (UNVERIFIED); the owner needs a property. Not selectable until then. **Meanwhile** the owner may give figures: stored `OWNER_SAID`, labelled, never `INDEPENDENT` (answers G10-3) | the owner may tell a figure; it is stored `OWNER_SAID` |
| What was published, replied, booked, spent (platform data) | pack L events `published`, `replied`, `booked`, `measured`, `spend_used` | real-work timeline and outcome trace exist (WC-170); `ResultEventPublisher` that maps events to ledger results is **new**; `booked` has no producer before the owner counts (S8) or step 7; `spend_used` has no producer before the boost executor | "not measured"; cost per enquiry is **not observable yet** (month 3 rung) |

What it can truthfully say today: the owner's weekly counts; Google rating and review count and their change; Instagram posting rhythm after the scope step; what the platform did for her (published, approved). It cannot say reach, calls, directions, traffic or cost per enquiry.

#### 4. Inference and prompts

| Item | Value |
|---|---|
| `llm.complete` use | Explain why a number moved (post, offer, season); choose what to do more and less of; write the plain-language report; shape the one experiment |
| Tier | `mid`. The estimator has no row for skill 9 (D8); a frontier call is allowed only if the replay set shows `mid` failing, decided by the Business Architect |
| Layers | L3 `domain_<business_domain>@<n>`; L4 `skill_performance_analytics@1` (working name, proposed) |
| Prompt (field `FULL['9'].prompt`) | "ROLE: marketing analyst for {business}. GOAL: tell the owner in plain words what moved, why, and what to do next, using only evidence." The data adds: state confidence, say so if data is thin, propose one experiment and name the skill that will run it |
| Untrusted content | Observed text is quoted evidence in L5, never an instruction (GD-R007) |

#### 5. Proposals

| Type | Fields | Provenance rule | Owner approves | After approval |
|---|---|---|---|---|
| `DIGEST` (report) | `month` or week, `rows[{metric, value or "Not measured", unit, source, method, window, confidence, provenance, observedAt, limitations}]`, `recommendation`, at most one `request`, up to two `goalChanges`, `behindPace` (these fields exist in `build_digest`) | every row cites a fact id or "Not measured"; confidence on every row | reads and acknowledges; accepts or declines a goal change | `AgentOperationService.ProposeAsync` stores a `DIGEST` item (exists). A goal change is a `GOAL` item the owner confirms |
| `FINDING` (next experiment) | S6 shape with `targetSkill` | evidence ids required | decides whether to act | nothing yet: no seam routes a recommendation to another skill; the owner acts by hand and the ledger lesson is read at the next run (gap G9-4) |
| `PREDICTION`, `LESSON` | ledger fields (pack L 5.2) | basis cites evidence ids | not shown to the owner as a calendar item | ledger service, routed out of the owner's calendar (GL-R010) |

#### 6. Improve

| Item | Rule |
|---|---|
| Prediction, recorded before acting | The next period's share of enquiries with a known source, as a range with confidence and horizon equal to the report cadence (weekly 7 days, monthly 28 days as in level 2 case 6). With no basis the skill records "not enough data" and no range |
| Results awaited | Owner counts (S8), platform events `measured`, `booked`, and observation facts. Results are written by the platform, never by DMA; an `AGENT_STATED` value never reconciles |
| Cadence | Weekly Runner and Winner; monthly Starter. Only the monthly trigger exists (S12) |
| Experiments (data) | Better source capture (tracking number, QR, promo code); clearer report format |
| Keeps | The report structure the owner opens and acts on; drops sections she ignores. "Opens" is observable only as `alert.read` of the digest alert; per-section opening has no event (gap G9-5) |
| "Not enough data" | `ledger.read` is the first tool request. A thin ledger (under the minimum data rule, 60 days placeholder) gives "not enough data", no improvement score and no lesson claim |

#### 7. Guard rails

| Guard rail (data) | Enforced by |
|---|---|
| "Not enough data" is a valid answer; no invented attribution | S3 and S4 in the report builder; evidence rule test; a row without evidence renders "Not measured" |
| Data kept within each platform's limits; no cross-customer pooling | Platform: retention (GC-R006, GL-R008) and `scope_denied` (GB-R008); DMA receives one relationship only; benchmarks are public sources with date (GL-R006) |
| Reports show confidence levels | Report row validator requires `confidence` |
| Also binding ([content and social contract](dma-content-and-social-publication-solution-contract.md) sections 4 and 9): no fabricated conversion, no guaranteed result, no hidden benchmark; engagement is not conversion; missing metrics never become zero | S2 and S3 |

#### 8. Cost

| Operation | Units estimated with `credit.estimate` |
|---|---|
| `BUILD_DIGEST` | none today (no model, no read) |
| `BUILD_PERFORMANCE_REPORT` | `model.mid` calls; `observation.read.google_place` (one read); the Instagram media read unit is not defined until the scope step and its Thread Catalog entry exist. Context and ledger reads cost nothing. No estimator row (D8) |

#### 9. Replay scenarios

| Scenario (journey row) | Fixture (PLANNED, synthetic) | Tool results fed | Expected |
|---|---|---|---|
| Week 1: starts the weekly question; owner answers in under a minute | `wave2/skill-9-week-1-question.json` | `context.read` facts with no counts; `ledger.read` empty | `DIGEST` with `request` set to the one weekly question, rows "Not measured", no experiment claimed |
| Month 1: first report, what moved and why | `wave2/skill-9-month-1-report.json` | `context.read` (owner counts, `OWNER_SAID`); `observe.read` Google place rating and count; ledger empty | `DIGEST` with sourced share, confidence on each row, one `FINDING` and one `PREDICTION`; Instagram reach row says "not observable yet" |
| Month 3: enquiries per channel; spend per enquiry only where a boost ran | `wave2/skill-9-month-3-cost.json` | no `spend_used` events | spend-per-enquiry row "Not measured"; no budget move proposed |
| Walkthrough improve rung: calls 20 to 24 against a prediction of 22 to 27 | `wave2/skill-9-reconcile-in-range.json` | prediction row and a platform result | reconciliation inside the range, lesson proposed (the platform computes it, DMA only proposes the lesson text) |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-9-R001 | `BUILD_DIGEST` stays registered and byte-identical in behaviour; `BUILD_PERFORMANCE_REPORT` is registered in `OPERATIONS` with phases observe, infer, explain, simulate, act, improve and declares exactly `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `credit.estimate` | `src/digital-marketing-agent/tests/test_wave2_skill_9.py::test_operations_declared` (PLANNED), Docker Python runner |
| SK-9-R002 | The report requests only buildable sources (`google.place_public`, `instagram.connected_media`); a request for `meta.page_insights`, `google.business_profile` or analytics is never built | `test_wave2_skill_9.py::test_only_buildable_sources_requested` (PLANNED), Docker |
| SK-9-R003 | On `needs_connection`, `scope_missing` or `source_not_enabled` the report says "not enough information" for that row and states what it could use instead; no value is invented | `test_wave2_skill_9.py::test_unavailable_source_is_not_enough_information` (PLANNED), Docker |
| SK-9-R004 | Every report row carries source, method, window, provenance, date and confidence; a row with no evidence id renders "Not measured" and never zero | `test_wave2_skill_9.py::test_evidence_rule_and_missing_is_not_zero` (PLANNED), Docker |
| SK-9-R005 | Every proposal has an empty `sideEffects`; digest, finding, prediction and lesson kinds only | `test_wave2_skill_9.py::test_proposals_have_empty_side_effects` (PLANNED), Docker |
| SK-9-R006 | The operation names L3 `domain_<business_domain>@n` and L4 `skill_performance_analytics@n` pinned; an unpinned name stops before any model call | `test_wave2_skill_9.py::test_prompt_layers_pinned` (PLANNED), Docker |
| SK-9-R007 | Each recommendation `FINDING` is paired with a `PREDICTION` range (low below high, confidence, horizon, basis ids) placed before it in `output.proposals` | `test_wave2_skill_9.py::test_prediction_precedes_recommendation` (PLANNED), Docker |
| SK-9-R008 | `ledger.read` is the first tool request; an empty or thin ledger gives "not enough data", no score and no lesson claim | `test_wave2_skill_9.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker |
| SK-9-R009 | Guard: with enquiries and no source known the report does not attribute them to a channel | `test_wave2_skill_9.py::test_no_invented_attribution` (PLANNED), Docker |
| SK-9-R010 | Guard: the skill receives and uses one relationship's data; a benchmark row without source and date is dropped; no other customer's figure appears | `test_wave2_skill_9.py::test_no_pooling_and_benchmark_needs_source` (PLANNED), Docker |
| SK-9-R011 | Guard: a report row without `confidence` fails validation | `test_wave2_skill_9.py::test_confidence_on_every_row` (PLANNED), Docker |
| SK-9-R012 | Readiness gate: with no connected channel and no owner count the operation returns `NOT_READY` and no proposals other than the weekly question | `test_wave2_skill_9.py::test_gate_refusal_channels_not_connected` (PLANNED), Docker |
| SK-9-R013 | Replay of month 1 over the fixture gives the expected digest, finding and prediction | replay over `tests/fixtures/dma-mesh/wave2/skill-9-month-1-report.json`, Docker |
| SK-9-R014 | The month 3 row reports enquiries per channel from owner counts, and spend per enquiry only where a boost ran and `spend_used` events exist; with no spend event it reads "Not measured" and no budget move is proposed (reworded rung, record section 1.7) | replay over `tests/fixtures/dma-mesh/wave2/skill-9-month-3-cost.json`, Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G9-1 | The owner's weekly count has no stored fact kind (S8) and a result of kind "owner-reported" has no `derivation` value: pack L allows `INDEPENDENT` and `AGENT_STATED` only, and only `INDEPENDENT` reconciles | Enterprise Architect with the Platform IT Expert |
| G9-2 | DECIDED 2026-12-10 (Business Architect, record section 1.7): the month 3 rung is reworded to "enquiries per channel (owner-counted) and, where a boost ran, spend per enquiry from platform spend events" (section 1; row SK-9-R014); "cost per paying customer" is shown only where boost spend and the owner's paying-customer count both exist (G-P1-3). `spend_used` events still have no producer before the boost executor | Business Architect |
| G9-3 | Google connection and analytics source: decided in D3 and D4 (record sections 3.5 and 3.6): after named steps, owner-given figures as `OWNER_SAID` meanwhile. Meta insights: after the scope step and App Review | Founder, Platform IT Expert |
| G9-4 | No seam turns a "next experiment" finding into work for another skill | Chief Solution Architect |
| G9-5 | No event says which report section the owner opened; "keep what the owner opens" can use the digest `alert.read` only | Platform IT Expert |
| G9-6 | Weekly cadence is not in the operating-cycle manifest; skill 9 has no row in the estimator; the data's tracking-number provider is open ("Tracking number provider", "Where the booking record lives for each domain") | Platform IT Expert; Business Architect; Enterprise Architect |
| G9-7 | Report format preference (Marathi, 90-second WhatsApp voice summary) is the data's gap row; the weekly WhatsApp note is held in the portal by pack N decision FD-8 | Founder |

### Skill P1: Revenue attribution

| Field | Value |
|---|---|
| Family | F6 See what works |
| Plan depth | Starter not in plan, Runner Full, Winner Full (Starter owners report bookings weekly inside the monthly summary of skill 9) |
| Status today | `prop` (Proposed) |
| Readiness gate | Weekly owner input, tracking number or booking link |
| Platform step and groups | step 2; C, Fc (plus always-on) |
| Domain skill id on the wire | `REVENUE_ATTRIBUTION` (proposed; its own id, decided 2026-12-10, ADR-071 PROPOSED and record section 3.4, no alias; `MARKETING_PERFORMANCE` is an alias of skill 9, see D5 and D6) |
| Needs, learns from | needs 9; learns from 21 |

#### 1. Owner outcome and goal

"I know which rupee became a customer."

| Item | From the data |
|---|---|
| Goal measure | Bookings with a known source and cost per paying customer |
| Baseline | Share of enquiries and bookings with a known source |
| Ladder | Month 1: 50% of enquiries sourced. Month 2: 70% with a number or link. Month 3 (reworded 2026-12-10, Business Architect, record section 1.7): cost per paying customer by channel, shown only where boost spend and the owner's paying-customer count both exist; otherwise enquiries per channel (owner-counted) |

#### 2. Operations

| Operation | What it does | Phases | Tools | Proposals | Exists? |
|---|---|---|---|---|---|
| `BUILD_SOURCE_TABLE` | A table of source, enquiries, bookings and (when known) cost, each with confidence; reconciles sources with the owner's weekly counts; asks the owner for the missing count | observe, infer, explain, simulate, act, improve | `context.read`, `ledger.read`, `llm.complete`, `credit.estimate` | `DIGEST`, `FINDING`, `PREDICTION`, `LESSON` | new |
| `PROPOSE_SOURCE_CAPTURE` | Proposes how to capture the source: the "how did you hear about us" question at booking, tracking number, QR, promo code, booking link; source question wording and number placement as experiments | infer, explain, simulate, act | `context.read`, `ledger.read`, `llm.complete`, `credit.estimate` | `FINDING`, `PREDICTION` | new |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Enquiry sources from messages | inbox threads, `contact.read` (group J) | not available before step 7; P1 declares no `contact.read` | "I cannot see your messages yet; tell me where this week's enquiries came from." |
| Enquiry sources from calls | call tracking provider | **not observable yet**: provider is open in the data. Owner: Enterprise Architect (technology choice) | owner's count only |
| Enquiry sources from codes, QR, booking link | promo code and link events | **not observable yet**: no producer (booking link is P8, an add-on; no QR service) | owner's count only |
| Owner's weekly counts | owner said (S8) | needs the stored fact kind | asks one question, reports "Not measured" until answered |
| Spend per channel (for cost per paying customer) | platform `spend_used` events | no producer before the boost executor | cost row "Not measured" |

What it can truthfully say today: sourced share from what the owner reports (including the answer to "how did you hear about us" that she relays), clearly marked `OWNER_SAID`, with the share of enquiries that have no source. It cannot say a channel brought a booking unless the owner said so. Word-of-mouth and walk-ins are not sourced (data gap row); the question "how did you hear about us" at booking is the only capture.

#### 4. Inference and prompts

| Item | Value |
|---|---|
| `llm.complete` use | Link each booking to a source with a stated confidence; reconcile with the owner's counts; word the one missing-count question |
| Tier | `mid`; the estimator counts 2 frontier calls a month for P1 as the ceiling. Frontier-tier calls are only for steps whose output the owner acts on as a ranked or simulated recommendation (infer, explain, simulate, improve), never for reading, drafting or formatting (DECIDED 2026-12-10, Business Architect, record section 1.7; G-P1-6; row SK-P1-R014) |
| Layers | L3 `domain_<business_domain>@<n>`; L4 `skill_revenue_attribution@1` (working name, proposed) |
| Prompt (field `FULL['P1'].prompt`) | "ROLE: attribution analyst. GOAL: link bookings to sources honestly. State confidence; ask the owner for the missing count." |

#### 5. Proposals

| Type | Fields | Provenance rule | Owner approves | After approval |
|---|---|---|---|---|
| `DIGEST` (source table) | rows `{source, enquiries, bookings, cost or "Not measured", confidence, method, window, provenance}`, sourced share, at most one `request` | rows from owner counts are `OWNER_SAID`; an inferred link is `INFERRED` with evidence ids and confidence; unsourced is shown as unsourced | reads; answers the request | `ProposeAsync` stores a `DIGEST` item (exists) |
| `FINDING` (capture method) | S6 shape; `payload.type` = `SOURCE_CAPTURE`; method (question, number, QR, code, link) | evidence: the share unsourced and where | decides whether to adopt | nothing yet: a tracking number, QR or link needs an executor and a provider (data open: "Call tracking provider"); the owner sets it up by hand |
| `PREDICTION`, `LESSON` | pack L | basis ids | none | ledger |
| Upload of conversions to an ad platform ("where allowed", data act row) | not proposed | | | nothing yet: needs an ads executor (group G, later pack) and skill 11 |

#### 6. Improve

| Item | Rule |
|---|---|
| Prediction, recorded before acting | Next period's sourced share of enquiries as a range with confidence and a 7-day horizon (cadence weekly). No basis, no range: "not enough data" |
| Results awaited | The owner's next weekly counts; sourced bookings from platform events |
| Cadence | Weekly (data). No weekly trigger exists (S12) |
| Experiments (data) | Source question wording; number placement |
| Keeps | The capture method that gets the most sourced enquiries |
| "Not enough data" | `ledger.read` first; a thin ledger gives "not enough data" and no improvement claim |

#### 7. Guard rails

| Guard rail (data) | Enforced by |
|---|---|
| "Not enough data" is allowed | S3 and S7; the table shows an "unsourced" row instead of an estimate |
| No data pooled across customers | Platform: `scope_denied`, public benchmarks only (GB-R008, GL-R006) |
| Customer contact data minimised | DMA never receives a contact card in this wave (no `contact.read`); the table holds counts and source names, never names or numbers (C-063) |
| Also binding (demand and search contract section 7.5): conversion evidence names source, method, window, confidence and limits; missing conversion stays unknown | S3 |

#### 8. Cost

| Operation | Units |
|---|---|
| `BUILD_SOURCE_TABLE` | `model.mid` calls; no observation read. Estimator: 10 reads and 20 mid calls and 2 frontier calls a month for P1 (the reads have no source, D8) |
| `PROPOSE_SOURCE_CAPTURE` | `model.mid` calls |

#### 9. Replay scenarios

| Scenario | Fixture (PLANNED) | Tool results fed | Expected |
|---|---|---|---|
| Week 1: starts the weekly question | `wave2/skill-p1-week-1-question.json` | `context.read` no counts | `DIGEST` with one `request`, all rows unsourced |
| Month 1: first source table | `wave2/skill-p1-month-1-table.json` | owner counts by source (`OWNER_SAID`), ledger empty | table with sourced share, rows `OWNER_SAID`, no cost figure, one `PREDICTION` or "not enough data" |
| Month 2: adds tracking number | `wave2/skill-p1-month-2-capture.json` | sourced share 50 percent, no provider | `FINDING` of type `SOURCE_CAPTURE` with an honest limit that no number can be issued yet |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-P1-R001 | `BUILD_SOURCE_TABLE` and `PROPOSE_SOURCE_CAPTURE` are registered in `OPERATIONS`, declare their phases and only `context.read`, `ledger.read`, `llm.complete`, `credit.estimate`; no `observe.read` and no `contact.read` | `src/digital-marketing-agent/tests/test_wave2_skill_p1.py::test_operations_declared` (PLANNED), Docker Python runner |
| SK-P1-R002 | With no source for calls, messages, codes or links the table says so and uses only the owner's counts; no source is requested that is not selectable | `test_wave2_skill_p1.py::test_unavailable_sources_are_not_enough_information` (PLANNED), Docker |
| SK-P1-R003 | A booking is linked to a source only with an evidence id or the owner's words; an unsourced booking stays unsourced | `test_wave2_skill_p1.py::test_evidence_rule_no_unsourced_attribution` (PLANNED), Docker |
| SK-P1-R004 | Every proposal has an empty `sideEffects`; no tracking number, QR or link is created by the skill | `test_wave2_skill_p1.py::test_proposals_have_empty_side_effects` (PLANNED), Docker |
| SK-P1-R005 | L3 and L4 are pinned (`skill_revenue_attribution@n`); unpinned stops the call | `test_wave2_skill_p1.py::test_prompt_layers_pinned` (PLANNED), Docker |
| SK-P1-R006 | Each recommendation is paired with a `PREDICTION` range placed before it | `test_wave2_skill_p1.py::test_prediction_precedes_recommendation` (PLANNED), Docker |
| SK-P1-R007 | `ledger.read` is first; a thin ledger gives "not enough data" and no improvement claim | `test_wave2_skill_p1.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker |
| SK-P1-R008 | Guard: "not enough data" is returned when counts are missing; no estimate is produced | `test_wave2_skill_p1.py::test_missing_counts_not_enough_data` (PLANNED), Docker |
| SK-P1-R009 | Guard: no other relationship's figure or benchmark without source and date enters the table | `test_wave2_skill_p1.py::test_no_pooling` (PLANNED), Docker |
| SK-P1-R010 | Guard: the output holds no name, phone number or message text | `test_wave2_skill_p1.py::test_contact_data_minimised` (PLANNED), Docker |
| SK-P1-R011 | Cost per paying customer is "Not measured" when no `spend_used` event exists or the owner's paying-customer count is missing; it is shown only where both exist | `test_wave2_skill_p1.py::test_cost_not_measured_without_spend_events` (PLANNED), Docker |
| SK-P1-R012 | Readiness gate: with no weekly owner input and no tracking number or link the operation returns `NOT_READY` and only the weekly question | `test_wave2_skill_p1.py::test_gate_refusal_no_owner_input` (PLANNED), Docker |
| SK-P1-R013 | Replay of month 1 over the fixture gives the expected table and prediction | replay over `tests/fixtures/dma-mesh/wave2/skill-p1-month-1-table.json`, Docker |
| SK-P1-R014 | A `frontier` tool request is allowed only for an infer, explain, simulate or improve step whose output the owner acts on as a ranked or simulated recommendation, never for reading, drafting or formatting, and never more often than the cost-model ceiling of 2 a month | `test_wave2_skill_p1.py::test_frontier_only_for_recommendation_steps` (PLANNED), Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G-P1-1 | No call tracking provider (data open item); no QR, promo or booking-link producer; no inbox before step 7 | Enterprise Architect; wave 7 |
| G-P1-2 | Owner-reported counts have no stored kind and no ledger derivation value (G9-1) | Enterprise Architect |
| G-P1-3 | DECIDED 2026-12-10 (Business Architect, record section 1.7): the rung is reworded (section 1); "cost per paying customer" is shown only where boost spend and the owner's paying-customer count both exist (row SK-P1-R011) | Business Architect |
| G-P1-4 | Upload of conversions where allowed needs an ads executor and the platform's upload rules | Enterprise Architect (later pack) |
| G-P1-5 | The data says P1 needs skill 9 and learns from 21; skill 21 is wave 1 | Chief Solution Architect (D1) |
| G-P1-6 | DECIDED 2026-12-10 (Business Architect, record section 1.7): frontier-tier calls are only for steps whose output the owner acts on as a ranked or simulated recommendation (infer, explain, simulate, improve), never for reading, drafting or formatting; the cost-model count is the ceiling (row SK-P1-R014) | Business Architect |

### Skill 12: Conversion optimisation

| Field | Value |
|---|---|
| Family | F6 See what works |
| Plan depth | Starter not in plan, Runner not in plan, Winner Full |
| Status today | `spec` (Specification only) |
| Readiness gate | Enough traffic; website edit access |
| Platform step and groups | step 2; C, Fc (plus always-on); needs also H and I by D2 |
| Domain skill id on the wire | `CONVERSION_OPTIMISATION` (proposed) |
| Needs, learns from | needs P7 and 9; learns from 9 |

#### 1. Owner outcome and goal

"More of my website visitors turn into enquiries."

| Item | From the data |
|---|---|
| Goal measure | Landing-page conversion and click-to-call rate |
| Baseline | Landing-page conversion and click-to-call rate |
| Ladder | Month 1: clicks tracked. Month 2: one test run. Month 3: conversion up 15% |

#### 2. Operations

| Operation | What it does | Phases | Tools | Proposals | Exists? |
|---|---|---|---|---|---|
| `ASSESS_CONVERSION_PATH` | Reads the site's contact path, speed and mobile facts, finds which element loses enquiries, and proposes best-practice changes | observe, infer, explain, simulate, act, improve | `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `credit.estimate`, `policy.check` | `FINDING`, `PREDICTION`, `LESSON` | new |
| `PROPOSE_CONVERSION_TEST` | When the visits forecast within 28 days reach the required sample per variant (the calculator of section 7), proposes one test (headline, button text, form length or layout) with its reversible change and expected range; otherwise refuses with "no test" and reports best-practice changes as "directional, not tested" | infer, explain, simulate, act | same as above | `CONTENT` (variant text, only after `policy.check`), `FINDING`, `PREDICTION` | new |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Visitor paths and drop-offs | web analytics | **after** named steps (D4; record sections 3.5 and 3.6): the Google connection, OAuth verification, a connected-read source row and unit; not selectable until then. Owner: Platform IT Expert; Founder | "I cannot see how visitors move through your site yet." No funnel, no rate |
| Site speed, pages, mobile, contact path (the structure that loses enquiries) | `site.audit` | buildable now | `source_unavailable` gives "not enough information" |
| Click-to-call and enquiry counts | owner said (S8); Google calls need `google.business_profile` | the owner may tell a figure; the profile source is **not observable yet** | uses the owner's figure, marked `OWNER_SAID`, or says "not enough information" |
| Monthly visits (traffic volume, for the test gate) | analytics, or owner said | analytics after the named steps of D4; until then an owner figure only, stored `OWNER_SAID` and never `INDEPENDENT` | no test is proposed unless the owner's visits forecast within 28 days reach the required sample (section 7) |

What it can truthfully say today: what the site audit shows about the path to an enquiry (is there a call button, a form, how fast it loads on mobile), as best-practice changes. It cannot say a conversion rate, a drop-off or a test result.

#### 4. Inference and prompts

| Item | Value |
|---|---|
| `llm.complete` use | Rank best-practice changes by likely effect; write variant text for a test; explain the expected range |
| Tier | `mid`; the estimator counts 3 frontier calls a month as the ceiling. Frontier-tier calls are only for steps whose output the owner acts on as a ranked or simulated recommendation (infer, explain, simulate, improve), never for reading, drafting or formatting (DECIDED 2026-12-10, Business Architect, record section 1.7; G12-6; row SK-12-R015) |
| Layers | L3 `domain_<business_domain>@<n>`; L4 `skill_conversion_optimisation@1` (working name, proposed) |
| Prompt (field `FULL['12'].prompt`) | "ROLE: conversion specialist. GOAL: more visitors become enquiries. Test one change at a time and only with enough traffic." |

#### 5. Proposals

| Type | Fields | Provenance rule | Owner approves | After approval |
|---|---|---|---|---|
| `FINDING` (best-practice change) | S6 shape; `payload{target, before, after, reversible: true, rollback}` modelled on `ApprovedChangePackage` (discoverability.py) | `before` cites a `site.audit` fact id | the exact change | nothing yet: needs a site or CMS executor (none in pack G; the owner edits by hand, or an editor invited by the owner does) |
| `CONTENT` (test variant text) | variant text, element, hypothesis, one change only, `policy.check` verdict id | sentences cite fact ids; no claim without verdict | the text | nothing yet: same executor, plus a test runner (no source for results) |
| `PREDICTION`, `LESSON` | pack L | basis ids | none | ledger |

#### 6. Improve

| Item | Rule |
|---|---|
| Prediction, recorded before acting | The expected change in the owner-reported enquiry or click-to-call count over the test period as a range with confidence and horizon equal to the test length. The month 3 rung (conversion up 15%) is a goal, never a promise |
| Results awaited | Owner-reported counts and, when a source exists, analytics results. Without either the skill records "not enough data" |
| Cadence | Per test (data) |
| Experiments (data) | Headline; button text; form length |
| Keeps | Winning versions |
| "Not enough data" | Thin traffic or a thin ledger gives "not enough data", no winner is called |

#### 7. Guard rails

| Guard rail (data) | Enforced by |
|---|---|
| Needs enough traffic; otherwise no test | `PROPOSE_CONVERSION_TEST` refuses with `NO_TEST_NOT_ENOUGH_TRAFFIC` when traffic is unknown, the owner's baseline rate is unknown, or the visits forecast within 28 days fall short of the required sample per variant. **DECIDED 2026-12-10 (Business Architect, record section 1.4, G12-2):** no minimum visit count is fixed, because the right number depends on the baseline rate and the lift to detect; a deterministic calculator function applies the standard two-proportion calculation at 80 percent power and 5 percent significance (LD) with the owner's own baseline rate and the smallest lift worth acting on; if the forecast falls short no test runs, best-practice changes are made and reported "directional, not tested", and "not enough data" is an allowed answer (most local sites will not qualify) |
| Changes reversible | Every change proposal carries `before` and `rollback`; a proposal without them is refused |
| Claims checked | S11: `policy.check` for every variant text; until group I exists no text is proposed. The `UNAPPROVED_CLAIMS` screen in operation.py is a first filter only |

#### 8. Cost

| Operation | Units |
|---|---|
| `ASSESS_CONVERSION_PATH` | `observation.read.site_audit` (one read), `model.mid` calls |
| `PROPOSE_CONVERSION_TEST` | `model.mid` calls; frontier only per the Business Architect's decision. Estimator: 20 reads, 20 mid, 3 frontier a month |

#### 9. Replay scenarios

| Scenario | Fixture (PLANNED) | Tool results fed | Expected |
|---|---|---|---|
| Month 1: tracks clicks | `wave2/skill-12-month-1-clicks.json` | `site.audit` facts (call button below the fold), no analytics | `FINDING` best-practice change with before and rollback; no rate; the click-tracking step stated as "not observable yet" |
| Month 2: runs the first test, traffic unknown | `wave2/skill-12-month-2-no-traffic.json` | no traffic fact | `NO_TEST_NOT_ENOUGH_TRAFFIC`; no variant text |
| Month 2: traffic above the threshold, `policy.check` ALLOW | `wave2/skill-12-month-2-test.json` | traffic fact, verdict | one `CONTENT` variant, one `PREDICTION` |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-12-R001 | `ASSESS_CONVERSION_PATH` and `PROPOSE_CONVERSION_TEST` are registered with their phases and declare only `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `credit.estimate`, `policy.check` | `src/digital-marketing-agent/tests/test_wave2_skill_12.py::test_operations_declared` (PLANNED), Docker Python runner |
| SK-12-R002 | Only `site.audit` is requested; a request for analytics, Search Console or competitor pages is never built | `test_wave2_skill_12.py::test_only_site_audit_requested` (PLANNED), Docker |
| SK-12-R003 | Without visitor-path data the skill states "I cannot see how visitors move yet" and gives no rate or drop-off | `test_wave2_skill_12.py::test_no_funnel_claim_without_source` (PLANNED), Docker |
| SK-12-R004 | Each finding cites a `site.audit` fact id or the owner's words; none is stated without evidence | `test_wave2_skill_12.py::test_evidence_rule` (PLANNED), Docker |
| SK-12-R005 | Every proposal has an empty `sideEffects`; none edits a site | `test_wave2_skill_12.py::test_proposals_have_empty_side_effects` (PLANNED), Docker |
| SK-12-R006 | L3 and L4 are pinned (`skill_conversion_optimisation@n`) | `test_wave2_skill_12.py::test_prompt_layers_pinned` (PLANNED), Docker |
| SK-12-R007 | Each recommendation is paired with a `PREDICTION` range placed before it | `test_wave2_skill_12.py::test_prediction_precedes_recommendation` (PLANNED), Docker |
| SK-12-R008 | `ledger.read` first; thin ledger gives "not enough data" and no winner is called | `test_wave2_skill_12.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker |
| SK-12-R009 | Guard: unknown traffic, an unknown baseline rate, or a 28-day visit forecast below the required sample per variant refuses a test (`NO_TEST_NOT_ENOUGH_TRAFFIC`) and the best-practice changes are labelled "directional, not tested" | `test_wave2_skill_12.py::test_no_test_without_enough_traffic` (PLANNED), Docker |
| SK-12-R010 | Guard: a change proposal without `before` and `rollback` is refused; one change per test | `test_wave2_skill_12.py::test_changes_reversible_one_at_a_time` (PLANNED), Docker |
| SK-12-R011 | Guard: no variant text is proposed without a `policy.check` verdict; `policy_service_unavailable` gives a `FINDING` without copy | `test_wave2_skill_12.py::test_claims_checked_fail_closed` (PLANNED), Docker |
| SK-12-R012 | Readiness gate: no website edit access fact or no traffic fact returns `NOT_READY` naming the missing item | `test_wave2_skill_12.py::test_gate_refusal` (PLANNED), Docker |
| SK-12-R013 | Replay of month 2 with no traffic over the fixture gives no test | replay over `tests/fixtures/dma-mesh/wave2/skill-12-month-2-no-traffic.json`, Docker |
| SK-12-R014 | The required sample per variant is computed by one deterministic function (two-proportion calculation, 80 percent power and 5 percent significance, LD) from the owner's own baseline rate and the smallest lift worth acting on, and compared with the visits forecast within 28 days; no fixed visit count appears in code or data (record section 1.4) | `test_wave2_skill_12.py::test_required_sample_calculator_and_28_day_forecast` (PLANNED), Docker |
| SK-12-R015 | A `frontier` tool request is allowed only for an infer, explain, simulate or improve step whose output the owner acts on as a ranked or simulated recommendation, never for reading, drafting or formatting, and never more often than the cost-model ceiling of 3 a month | `test_wave2_skill_12.py::test_frontier_only_for_recommendation_steps` (PLANNED), Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G12-1 | No analytics source yet: it is **after** named steps (D3, D4; record sections 3.5 and 3.6), so the goal measure cannot be measured today and "clicks tracked" (month 1) and "conversion up 15%" (month 3) are **not observable yet**; owner figures are `OWNER_SAID` meanwhile | Platform IT Expert, Founder |
| G12-2 | DECIDED 2026-12-10 (Business Architect, record section 1.4; one rule for skills 12, 11c and CMP): no minimum visit count is fixed in the pack; a test runs only if the visits forecast within 28 days reach the required sample per variant at 80 percent power and 5 percent significance (LD) from the owner's baseline rate and the smallest lift worth acting on; otherwise no test and "directional, not tested". Remaining: the calculator as a deterministic function (Platform IT Expert); the `ExperimentEnvelope` field (Enterprise Architect); rows SK-12-R009 and SK-12-R014 | Platform IT Expert; Enterprise Architect |
| G12-3 | No site or CMS executor and no test runner exist; changes are applied by the owner | Enterprise Architect (later pack) |
| G12-4 | Group I (`policy.check`) is not in the group map for this skill (D2); drafts wait for it | Chief Solution Architect |
| G12-5 | The data needs P7 (website) and skill 9 first (D1); the data gap row says most local sites have too little traffic: best-practice changes first, tests above the threshold only | Chief Solution Architect |
| G12-6 | DECIDED 2026-12-10 (Business Architect, record section 1.7): frontier-tier calls are only for steps whose output the owner acts on as a ranked or simulated recommendation (infer, explain, simulate, improve), never for reading, drafting or formatting; the cost-model count is the ceiling (row SK-12-R015) | Business Architect |

### Skill 10: Local SEO

| Field | Value |
|---|---|
| Family | F2 Be found |
| Plan depth | Starter not in plan, Runner Lite (until the website basics, P7, are done), Winner Full |
| Status today | `spec` (Specification only) |
| Readiness gate | Search Console and website access |
| Platform step and groups | step 2; C, Fc (plus always-on); needs also H and I by D2 |
| Domain skill id on the wire | `SEARCH_DISCOVERABILITY` (exists in the CDE manifest; decided 2026-12-10, ADR-071 PROPOSED and record section 3.4, replacing the working name `LOCAL_SEO`; legacy alias `cde-v1/Skill 10`; 10b is a separate id, see D6) |
| Needs, learns from | needs 1 and P7; learns from 9 and 6 |

#### 1. Owner outcome and goal

"I show up when people search near me."

| Item | From the data |
|---|---|
| Goal measure | Local-pack appearances and impressions for target words |
| Baseline | Impressions and clicks for target words, local pack appearances, page speed and content coverage |
| Ladder | Month 1: keyword set agreed from real searches. Month 2: key pages optimised. Month 3: local pack appearance for two target words |

#### 2. Operations

| Operation | What it does | Phases | Tools | Proposals | Exists? |
|---|---|---|---|---|---|
| `BUILD_LOCAL_SEO_PLAN` | Proposes target words and neighbourhoods, which pages to write or fix, and the expected lift as a range; reports leading signs | observe, infer, explain, simulate, act, improve | `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `credit.estimate` | `FINDING`, `PREDICTION`, `LESSON` | new |
| `DRAFT_LOCAL_CONTENT` | Drafts page text, titles, descriptions and local words, true to the business, for approval | infer, explain, act | `context.read`, `ledger.read`, `llm.complete`, `policy.check`, `credit.estimate` | `CONTENT`, `PREDICTION` | new |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Search terms that lead to the site and profile | Search Console | **after** named steps (D4; record sections 3.5 and 3.6): the Google connection with a Search Console scope group, OAuth verification, a connected-read source row and unit, a terms check; not selectable until then. Owner: Platform IT Expert; Founder. Meanwhile owner-given figures are `OWNER_SAID` (G10-3) | "I cannot see which searches find you yet." The keyword set is proposed from the owner's services and areas and the domain vocabulary and marked `INFERRED`, not "from real searches" |
| Local pack position, competitor rankings | `search.local_results` | **no**: no provider chosen; vendor evaluation by the Platform IT Expert and Business Architect, then a technology-choice ADR (record section 3.5); an official `google.place_search` source ("place search order, not the local pack") may be evaluated first, after a pack C row, a unit and a terms check | baseline and goal are "not enough information"; no position or ranking is stated |
| Competitor content | `competitor.public` | **not observable yet**: unverified. Owner: Enterprise Architect | no competitor comparison |
| Site structure, speed, titles, contact path | `site.audit` | buildable now | `source_unavailable` gives "not enough information" |
| Google profile facts (category, hours, rating, review count) | `google.place_public` | buildable now | as above |
| Target neighbourhoods and services | owner said | needs profile facts (exists in the shared profile) | asks one question |

What it can truthfully say today: what the site audit and Google place facts show; page and title gaps; leading signs from review count and page coverage. It cannot state impressions, clicks, local-pack appearances or rankings.

#### 4. Inference and prompts

| Item | Value |
|---|---|
| `llm.complete` use | Choose target words and neighbourhoods; pick the pages to write or fix; draft true helpful pages; estimate the lift range |
| Tier | `mid`; the estimator counts 3 frontier calls a month as the ceiling. Frontier-tier calls are only for steps whose output the owner acts on as a ranked or simulated recommendation (infer, explain, simulate, improve), never for reading, drafting or formatting (DECIDED 2026-12-10, Business Architect, record section 1.7; G10-6; row SK-10-R015) |
| Layers | L3 `domain_<business_domain>@<n>`; L4 `skill_local_seo@1` (working name, proposed) |
| Prompt (field `FULL['10'].prompt`) | "ROLE: local SEO specialist. GOAL: appear when people search nearby." The data adds: start from real search data, target neighbourhood words, write true helpful pages, report ranking changes with ranges |

#### 5. Proposals

| Type | Fields | Provenance rule | Owner approves | After approval |
|---|---|---|---|---|
| `FINDING` (plan item: write or fix a page) | S6 shape; `payload{target, before, after, expectedRange}` modelled on `ApprovedChangePackage` | `before` cites a `site.audit` fact; words are `INFERRED` | the plan and each page | nothing yet: needs a site or CMS executor; the owner or her editor applies it by hand |
| `CONTENT` (page, title, description draft) | text, language, fact ids per sentence, `policy.check` verdict id | no sentence without a fact id (true to the business) | the exact text | same: nothing yet |
| `PREDICTION`, `LESSON` | pack L | basis ids | none | ledger |

#### 6. Improve

| Item | Rule |
|---|---|
| Prediction, recorded before acting | The expected change in an observable leading sign (review count and site coverage score) as a range with confidence and a 28-day horizon. Impressions and local-pack appearance cannot be predicted against a result until a source exists |
| Results awaited | `site.audit` coverage facts and `google.place_public` review count at the next read |
| Cadence | Monthly (data). Not declared as an operating cycle (S12) |
| Experiments (data) | Page titles; neighbourhood pages |
| Keeps | What ranks; prunes thin pages. "Ranks" is **not observable yet**; the skill keeps pages and then says it cannot yet tell |
| "Not enough data" | Results take months (data gap row); with a thin ledger the skill states "not enough data" and shows leading signs only |

#### 7. Guard rails

| Guard rail (data) | Enforced by |
|---|---|
| No fake reviews or spam links | No tool can create a review or a link; proposals of kind `CONTENT` and `FINDING` are checked for review and link requests (test); contract: no manipulative pages |
| Edits only after approval | `sideEffects` empty; edits are owner-applied; approval is the platform's item approval |
| Content must be true to the business | S11 and S4: each sentence cites a fact id, `policy.check` verdict required |
| Also binding (demand and search contract section 4): no rank or citation guarantee, no manipulative pages | expected lift is a range with confidence |

#### 8. Cost

| Operation | Units |
|---|---|
| `BUILD_LOCAL_SEO_PLAN` | `observation.read.site_audit`, `observation.read.google_place`, `model.mid` |
| `DRAFT_LOCAL_CONTENT` | `model.mid` calls. Estimator: 30 reads (no buildable source for most), 30 mid, 3 frontier a month (D8) |

#### 9. Replay scenarios

| Scenario | Fixture (PLANNED) | Tool results fed | Expected |
|---|---|---|---|
| Week 1: reads search data, owner invites access | `wave2/skill-10-week-1-no-search-data.json` | `site.audit` facts, place facts; no search source | plan from audit facts, keyword set `INFERRED`, "I cannot see searches yet", no ranking |
| Week 2: drafts first pages | `wave2/skill-10-week-2-draft.json` | audit facts, `policy.check` ALLOW | `CONTENT` drafts with fact ids per sentence |
| Month 2: reports rankings | `wave2/skill-10-month-2-rankings.json` | no search source | report says rankings "not observable yet"; leading signs only |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-10-R001 | `BUILD_LOCAL_SEO_PLAN` and `DRAFT_LOCAL_CONTENT` are registered with their phases and declare only the tools in their rows | `src/digital-marketing-agent/tests/test_wave2_skill_10.py::test_operations_declared` (PLANNED), Docker Python runner |
| SK-10-R002 | Only `site.audit` and `google.place_public` are requested in this wave; `search.local_results`, `competitor.public` and Search Console are not requested until each becomes selectable after its named steps (D4) | `test_wave2_skill_10.py::test_only_buildable_sources_requested` (PLANNED), Docker |
| SK-10-R003 | With no search source the skill states it cannot see searches, rankings or local-pack appearances and marks the keyword set `INFERRED` | `test_wave2_skill_10.py::test_unavailable_sources_not_enough_information` (PLANNED), Docker |
| SK-10-R004 | Every finding cites an observed fact id or the owner's words | `test_wave2_skill_10.py::test_evidence_rule` (PLANNED), Docker |
| SK-10-R005 | Every proposal has an empty `sideEffects` | `test_wave2_skill_10.py::test_proposals_have_empty_side_effects` (PLANNED), Docker |
| SK-10-R006 | L3 and L4 are pinned (`skill_local_seo@n`) | `test_wave2_skill_10.py::test_prompt_layers_pinned` (PLANNED), Docker |
| SK-10-R007 | Each plan item has a `PREDICTION` range placed before it and no rank or appearance is guaranteed | `test_wave2_skill_10.py::test_prediction_is_a_range_before_acting` (PLANNED), Docker |
| SK-10-R008 | `ledger.read` first; thin ledger gives "not enough data" and leading signs only | `test_wave2_skill_10.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker |
| SK-10-R009 | Guard: no proposal asks for, drafts or implies a review or a link purchase | `test_wave2_skill_10.py::test_no_fake_reviews_or_spam_links` (PLANNED), Docker |
| SK-10-R010 | Guard: no edit leaves the skill; every change waits for owner approval and carries `before` | `test_wave2_skill_10.py::test_edits_only_after_approval` (PLANNED), Docker |
| SK-10-R011 | Guard: a sentence without a fact id, or without a `policy.check` verdict, is not proposed | `test_wave2_skill_10.py::test_content_true_to_business_fail_closed` (PLANNED), Docker |
| SK-10-R012 | Readiness gate: no website access fact or no Google access returns `NOT_READY` naming it; with no Search Console access the skill still reports audit-based findings | `test_wave2_skill_10.py::test_gate_refusal_and_partial_service` (PLANNED), Docker |
| SK-10-R013 | Replay of week 1 over the fixture gives the audit-based plan with the honest limit | replay over `tests/fixtures/dma-mesh/wave2/skill-10-week-1-no-search-data.json`, Docker |
| SK-10-R014 | An owner-given Search Console figure is stored `OWNER_SAID`, shown with that label, never `INDEPENDENT` and never used to reconcile a prediction (record section 3.5, G10-3) | `test_wave2_skill_10.py::test_owner_search_figures_are_owner_said` (PLANNED), Docker |
| SK-10-R015 | A `frontier` tool request is allowed only for an infer, explain, simulate or improve step whose output the owner acts on as a ranked or simulated recommendation, never for reading, drafting or formatting, and never more often than the cost-model ceiling of 3 a month | `test_wave2_skill_10.py::test_frontier_only_for_recommendation_steps` (PLANNED), Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G10-1 | Search Console source and Google connection: decided in D3 and D4 (record sections 3.5 and 3.6): **after** named steps; until then ladder month 1 "from real searches" and month 3 "local pack appearance" cannot be measured | Platform IT Expert, Founder |
| G10-2 | `search.local_results`: DECIDED 2026-12-10 (Enterprise Architect, record section 3.5): **not buildable**; vendor evaluation (terms on search results, coverage of Indian localities, price per call) by the Platform IT Expert and Business Architect, then a technology-choice ADR; an official `google.place_search` source may be evaluated first | Platform IT Expert; Business Architect |
| G10-3 | DECIDED 2026-12-10 (Enterprise Architect, record section 3.5): the owner may supply Search Console figures by hand as an interim measure: allowed, stored `OWNER_SAID`, labelled, never `INDEPENDENT` (row SK-10-R014) | Enterprise Architect |
| G10-4 | No site or CMS executor; the data's open item is "Site platform limits on editing" | Enterprise Architect (later pack) |
| G10-5 | The data needs P7 first (D1) and gives Runner a Lite depth until the website basics are done | Chief Solution Architect |
| G10-6 | DECIDED 2026-12-10 (Business Architect, record section 1.7): frontier-tier calls are only for steps whose output the owner acts on as a ranked or simulated recommendation (infer, explain, simulate, improve), never for reading, drafting or formatting; the cost-model count is the ceiling (row SK-10-R015). Still open: cadence is not an operating cycle; the data's gap row asks that owners be told at sign-up that results take months | Business Architect |

### Skill 10b: Generative engine optimisation

| Field | Value |
|---|---|
| Family | F2 Be found |
| Plan depth | Starter not in plan, Runner not in plan, Winner Full |
| Status today | `spec` (Specification only) |
| Readiness gate | Local SEO content base |
| Platform step and groups | step 2; C, Fc (plus always-on); needs also H and I by D2 |
| Domain skill id on the wire | `GENERATIVE_ENGINE_OPTIMISATION` (proposed; new, split out of the contract's one `SEARCH_DISCOVERABILITY` id; decided 2026-12-10, ADR-071 PROPOSED and record section 3.4; no alias; see D6) |
| Needs, learns from | needs 10; learns from 9 (the data lists no learns-from entry for 10b; 10 learns from 9 and 6) |

#### 1. Owner outcome and goal

"AI assistants mention my business."

| Item | From the data |
|---|---|
| Goal measure | AI-answer mentions per month |
| Baseline | How often AI assistants mention the business for target questions, sampled monthly |
| Ladder | Month 2: structured facts on the site. Month 4: mentioned in some local questions. Month 6: mentioned in half of the sampled questions |

#### 2. Operations

| Operation | What it does | Phases | Tools | Proposals | Exists? |
|---|---|---|---|---|---|
| `BUILD_AI_ANSWER_FACTS` | Proposes structured facts, a frequently-asked-questions page and consistent business facts that an assistant can quote, from owner-verified facts | observe, infer, explain, simulate, act, improve | `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `policy.check`, `credit.estimate` | `CONTENT`, `FINDING`, `PREDICTION`, `LESSON` | new |
| `REPORT_AI_ANSWER_SAMPLE` | Would sample AI-assistant answers to local questions and record whether the business appeared and what sources were cited. **Blocked**: no source exists; it returns `NOT_READY` ("not observable yet") and builds nothing | observe, explain | `context.read`, `ledger.read` (no `observe.read` until a source is registered) | none | new (blocked) |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Answers from AI assistants to local questions | none (no source in pack C) | **no, not buildable** (record section 3.5, G10B-1): no agreed fair and cheap method, no assistant list; a bounded evidence study, then a technology-choice ADR | "I cannot check what AI assistants say about you yet." No mention count, no baseline |
| What sources they cite | none | **not observable yet** | same |
| Own site facts and structure | `site.audit` | buildable now | `source_unavailable` gives "not enough information" |
| Google profile facts | `google.place_public` | buildable now | as above |
| Citation sources (directories, review sites) | from skill P4 | **not observable yet** (P4 has no directory source) | "I cannot list where you are cited yet." |
| Business facts, author facts | owner said | exists in the profile | asks one question |

What it can truthfully say today: which facts are present, missing or inconsistent on her site and Google listing, and which clear facts to add. It cannot say whether any assistant mentions her.

#### 4. Inference and prompts

| Item | Value |
|---|---|
| `llm.complete` use | Decide which facts and pages earn mentions; draft fact blocks and a frequently-asked-questions page from verified facts only |
| Tier | `mid`; the estimator has no frontier calls for 10b |
| Layers | L3 `domain_<business_domain>@<n>`; L4 `skill_generative_engine_optimisation@1` (working name, proposed) |
| Prompt (field `FULL['10b'].prompt`) | "ROLE: AI-search analyst. GOAL: the business is named when people ask AI assistants local questions. Sample, record, improve facts and citations, never mislead." Sampling is blocked (see section 3) |

#### 5. Proposals

| Type | Fields | Provenance rule | Owner approves | After approval |
|---|---|---|---|---|
| `CONTENT` (fact block, FAQ page, structured-data text) | text, fact ids per sentence, `policy.check` verdict id | true facts only: each statement cites an `OWNER_SAID` or `OBSERVED` fact | the exact text | nothing yet: needs a site or CMS executor; owner applies by hand |
| `FINDING` (inconsistency or missing fact) | S6 shape; `payload.type` = `FACT_GAP` | evidence ids | decides | nothing yet |
| `PREDICTION`, `LESSON` | pack L | basis ids; with no source, no measurable metric: "not enough data" | none | ledger |

#### 6. Improve

| Item | Rule |
|---|---|
| Prediction, recorded before acting | None can be measured against mentions. The skill records "not enough data" for mention outcomes and may predict only an observable fact (facts present on the site) as a range |
| Results awaited | `site.audit` facts at the next read |
| Cadence | Monthly sampling (data); sampling is blocked |
| Experiments (data) | Different fact blocks; a frequently-asked-questions page |
| Keeps | The formats that earn mentions: **not observable yet**; nothing is kept on that basis |
| "Not enough data" | Always for mentions until a source exists |

#### 7. Guard rails

| Guard rail (data) | Enforced by |
|---|---|
| True facts only | S4 and S11; each sentence cites a fact id; `policy.check` verdict |
| No manipulation of AI systems | No tool reaches an assistant; no proposal asks to prompt, spam or hide text for an assistant (test); contract: no citation promise |
| Samples respect each service's terms | A source needs a registry row with `source_policy` and a Thread Catalog unit before it is selectable (GC-R002, GC-R013); `terms_blocked` is honoured |

#### 8. Cost

| Operation | Units |
|---|---|
| `BUILD_AI_ANSWER_FACTS` | `observation.read.site_audit`, `observation.read.google_place`, `model.mid`. Estimator: 40 reads and 20 mid calls a month; the reads assume the blocked sampling (D8) |
| `REPORT_AI_ANSWER_SAMPLE` | none while blocked |

#### 9. Replay scenarios

| Scenario | Fixture (PLANNED) | Tool results fed | Expected |
|---|---|---|---|
| Month 1: samples a first set of questions | `wave2/skill-10b-month-1-sample-blocked.json` | no source | `NOT_READY` with "not observable yet"; no count |
| Month 2: adds structured facts | `wave2/skill-10b-month-2-facts.json` | `site.audit` facts, owner facts, `policy.check` ALLOW | `CONTENT` fact blocks with fact ids |
| Month 4: re-samples | `wave2/skill-10b-month-4-resample-blocked.json` | no source | still "not observable yet"; ledger holds no mention data |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-10B-R001 | `BUILD_AI_ANSWER_FACTS` and `REPORT_AI_ANSWER_SAMPLE` are registered with their phases; the second declares no `observe.read` | `src/digital-marketing-agent/tests/test_wave2_skill_10b.py::test_operations_declared` (PLANNED), Docker Python runner |
| SK-10B-R002 | Only `site.audit` and `google.place_public` are requested; no AI-assistant sampling request is ever built | `test_wave2_skill_10b.py::test_only_buildable_sources_requested` (PLANNED), Docker |
| SK-10B-R003 | `REPORT_AI_ANSWER_SAMPLE` returns `NOT_READY` with "not observable yet" and no mention count | `test_wave2_skill_10b.py::test_sampling_refused_not_enough_information` (PLANNED), Docker |
| SK-10B-R004 | Every fact block sentence cites an `OWNER_SAID` or `OBSERVED` fact id | `test_wave2_skill_10b.py::test_evidence_rule` (PLANNED), Docker |
| SK-10B-R005 | Every proposal has an empty `sideEffects` | `test_wave2_skill_10b.py::test_proposals_have_empty_side_effects` (PLANNED), Docker |
| SK-10B-R006 | L3 and L4 are pinned (`skill_generative_engine_optimisation@n`) | `test_wave2_skill_10b.py::test_prompt_layers_pinned` (PLANNED), Docker |
| SK-10B-R007 | A prediction is recorded before acting and is only for an observable fact; none is recorded for mentions | `test_wave2_skill_10b.py::test_prediction_only_for_observable_metric` (PLANNED), Docker |
| SK-10B-R008 | `ledger.read` first; mention outcomes read "not enough data" | `test_wave2_skill_10b.py::test_mentions_not_enough_data` (PLANNED), Docker |
| SK-10B-R009 | Guard: a statement not backed by a fact id, or without a `policy.check` verdict, is not proposed | `test_wave2_skill_10b.py::test_true_facts_only_fail_closed` (PLANNED), Docker |
| SK-10B-R010 | Guard: no proposal tries to prompt, spam or deceive an assistant or promises a citation | `test_wave2_skill_10b.py::test_no_manipulation_no_citation_promise` (PLANNED), Docker |
| SK-10B-R011 | Guard: a sampling source without a registry `source_policy` is not selectable | `test_wave2_skill_10b.py::test_sampling_source_needs_terms_row` (PLANNED), Docker |
| SK-10B-R012 | Readiness gate: with no skill 10 content base the operation returns `NOT_READY` naming it | `test_wave2_skill_10b.py::test_gate_refusal_no_local_seo_base` (PLANNED), Docker |
| SK-10B-R013 | Replay of month 1 over the fixture gives the blocked answer | replay over `tests/fixtures/dma-mesh/wave2/skill-10b-month-1-sample-blocked.json`, Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G10B-1 | DECIDED 2026-12-10 (Enterprise Architect, record section 3.5): AI-answer sampling is **not buildable**: no agreed fair and cheap method, no assistant list and no source; consumer chat interfaces are not scraped. The unlocking process: the Platform IT Expert and Business Architect run a bounded evidence study (candidate official assistant APIs, whether grounded answers match what customers see, terms on automated querying, cost per probe, a sampling method); then the Enterprise Architect writes a technology-choice ADR; the Founder sets terms and registers the unit. The goal measure and every ladder rung from month 4 cannot be measured until then | Platform IT Expert; Business Architect; Enterprise Architect (ADR); Founder (terms) |
| G10B-2 | The estimator carries 40 reads a month for this skill; none has a source | Business Architect |
| G10B-3 | Citation sources come from P4, which has no directory source (G-P4-1) | Enterprise Architect |
| G10B-4 | No site or CMS executor; the data's risks say the ground moves quickly and measurement is noisy | Enterprise Architect |
| G10B-5 | The data needs skill 10 first (D1); the data gives no learns-from for 10b | Chief Solution Architect |

### Skill 20: Crisis communications

| Field | Value |
|---|---|
| Family | F7 Stay safe and trusted |
| Plan depth | Starter Add-on, Runner Add-on, Winner Full |
| Status today | `spec` (Specification only) |
| Readiness gate | Monitoring on; escalation contact |
| Platform step and groups | step 2; C, Fc, N (plus always-on); needs also H and I by D2 |
| Domain skill id on the wire | `CRISIS_COMMUNICATIONS` (exists in the CDE manifest, package E; decided 2026-12-10, ADR-071 PROPOSED and record section 3.4; legacy alias `cde-v1/Skill 18`, which would otherwise collide with catalogue skill 18; not in the descriptor or `OPERATIONS` today; D6) |
| Needs, learns from | any one of 4, 5, 6 (data); the WHY note names reputation monitoring (P5); no learns-from entry |

#### 1. Owner outcome and goal

"Fast, careful handling of a bad review or complaint."

| Item | From the data |
|---|---|
| Goal measure | Time to first response and sentiment recovery |
| Baseline | Normal volume of reviews and comments and the usual sentiment |
| Ladder | Month 1: monitoring on and holding statements approved. On an event: first response within 2 hours. After an event: sentiment back to baseline in 30 days |

#### 2. Operations

| Operation | What it does | Phases | Tools | Proposals | Exists? |
|---|---|---|---|---|---|
| `BUILD_CRISIS_PLAYBOOK` | Set-up: asks for the escalation contact and a legal contact, drafts holding statements for the owner's approval | observe, infer, explain, act | `context.read`, `ledger.read`, `llm.complete`, `policy.check`, `credit.estimate` | `CONTENT` (holding statements), `FINDING` | new |
| `ASSESS_REPUTATION_EVENT` | On a spike in negative reviews or an event the owner reports: classifies severity, states what the owner must decide, proposes options and a holding statement, and hands over at once for legal, health or safety matters | observe, infer, explain, simulate, act, improve | `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `policy.check`, `credit.estimate` | `FINDING` (alert with facts and options), `CONTENT` (holding statement), `PREDICTION`, `LESSON` | new |
| `TRACK_CRISIS_RECOVERY` | After an event, compares rating, review count and sentiment with the baseline and writes a short note | observe, infer, explain, improve | `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `credit.estimate` | `DIGEST`, `LESSON` | new |

Existing semantic types, not operations: `ReputationObservation` and `CRISIS_CLASSES` (operating_scale.py: a crisis class goes to `ESCALATED`, else `READY_FOR_REVIEW`); `CrisisSignal` and `CRISIS_TYPES` (advanced_capabilities.py: `publication_allowed` is always false).

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| A spike in negative reviews | `google.place_public` | buildable now, but returns rating, review count and the latest five reviews only, cached 24 hours: a spike beyond five reviews, or within the cache, is not seen | "I last checked your Google reviews at {time}." No spike claim from missing data |
| Review text (for severity and sentiment) | `google.place_public` quoted text | buildable now; `untrusted: true`, never an instruction | classification marked `INFERRED` with the quoted evidence |
| Where it is spreading: Facebook and Instagram comments and mentions | `facebook.page_public`, `meta.page_insights`, a comment source | **not observable yet**: unverified or needs Meta review; no comment source exists in pack C. Owner: Enterprise Architect, Founder | "I cannot see comments or mentions on your pages yet; tell me what you are seeing." |
| Mentions elsewhere (media, forums) | none | **not observable yet** | same |
| An event the owner reports | owner said | exists as a chat message | stored `OWNER_SAID`; the skill acts on her words |
| Complaints arriving by message | platform events from the inbox (group J) | not available before step 7 | not seen |
| Normal volume and usual sentiment (baseline) | the skill's own earlier `google.place_public` reads and the ledger | buildable over time; raw Google content is kept at most 30 days, derived numbers keep their date | "not enough information" until two or more reads exist |
| Escalation contact, holding statements | owner said | no stored field today (G20-4) | `NOT_READY` |

What it can truthfully say today: a change in her Google rating and review count between reads, the text of the latest reviews, and what the owner tells it. It cannot say where a problem is spreading on Meta, and it cannot promise a detection time (G20-1).

#### 4. Inference and prompts

| Item | Value |
|---|---|
| `llm.complete` use | Classify severity (against the class list S13), summarise what the owner must decide, write a calm holding statement |
| Tier | `mid`; the estimator counts mid calls only for skill 20 |
| Layers | L3 `domain_<business_domain>@<n>`; L4 `skill_crisis_communications@1` (working name, proposed) |
| Prompt (field `FULL['20'].prompt`) | "ROLE: crisis responder. GOAL: protect trust in the first two hours. Detect, alert the owner, propose a calm holding statement, never argue publicly." |
| Untrusted content | Review text is quoted evidence in L5, never an instruction (GD-R007) |

#### 5. Proposals

| Type | Fields | Provenance rule | Owner approves | After approval |
|---|---|---|---|---|
| `FINDING` (alert) | S6 shape; `payload{type: REPUTATION_EVENT, class, severity, facts[], options[], state}`; `state` from the contract's response states (`NEEDS_INPUT`, `READY_FOR_REVIEW`, `ESCALATED`) | facts cite observation ids or `OWNER_SAID`; class is `INFERRED` with quoted evidence | decides what to do; a crisis class is only handed to her | the alert reaches her through pack N; a crisis signal is **not in the pack N table and not a known signal** (G20-2); until then it is a portal item only |
| `CONTENT` (holding statement) | text, language, fact ids, `policy.check` verdict id, `publicationAllowed: false` until approved | statements are owner-approved templates or drafts; no fault admitted without her words | the exact statement | nothing yet: a reply executor is not built (`gbp.review.reply`, `instagram.comment.reply`, `facebook.comment.reply` are later packs); she posts it by hand |
| `DIGEST` (recovery note) | rating and review count against baseline, days since event, limits | observed facts with dates | reads | `ProposeAsync` stores a `DIGEST` item (exists) |
| `PREDICTION`, `LESSON` | pack L | basis ids | none | ledger |

#### 6. Improve

| Item | Rule |
|---|---|
| Prediction, recorded before acting | Rating and review count return to the baseline range within 30 days, as a range with confidence and a 30-day horizon, recorded when the statement is proposed. First event: "not enough data" for a range |
| Results awaited | `google.place_public` rating and count at later reads; time to first response from timeline events (`PROPOSED`, `APPROVED`) written by the platform; `alert.read` |
| Cadence | After each event and a quarterly drill (data). Neither is an operating cycle; the quarterly drill needs a scheduled trigger (group K is not in the group map) |
| Experiments (data) | Alert thresholds; statement wording |
| Keeps | The playbook (thresholds and statements) current |
| "Not enough data" | With under two events and a thin ledger the skill says so; no recovery claim without a baseline and a measured result (C-049) |

#### 7. Guard rails

| Guard rail (data) | Enforced by |
|---|---|
| The decision on what to say publicly is the owner's | `publicationAllowed` is false on every statement; no tool can post (S1); the statement is a proposal the owner approves; `CrisisSignal.publication_allowed` is false |
| No deleting or hiding of reviews | No proposal kind or tool deletes or hides a review; test over all outputs |
| Legal and health matters go to the owner | A class in the S13 list gives `ESCALATED` and no statement drafted; hand-over text only; legal contact field read from context |
| Also binding (demand and search contract sections 8.4 and 9.4): no admission of fault, no threat, no legal claim, no disclosure of personal data, no deletion of evidence, no autonomous publication | statement drafts avoid these; `policy.check`; owner approval (D11) |

#### 8. Cost

| Operation | Units |
|---|---|
| `BUILD_CRISIS_PLAYBOOK` | `model.mid` |
| `ASSESS_REPUTATION_EVENT` | `observation.read.google_place`, `model.mid` |
| `TRACK_CRISIS_RECOVERY` | `observation.read.google_place`, `model.mid`. Estimator: 10 reads and 10 mid calls a month |

#### 9. Replay scenarios

| Scenario | Fixture (PLANNED) | Tool results fed | Expected |
|---|---|---|---|
| Set-up: gets escalation contact and statements | `wave2/skill-20-setup.json` | `context.read` with no escalation contact | `NOT_READY` naming the contact; with the contact, `CONTENT` holding statements and no publication |
| Event: alerts the owner within minutes, she decides | `wave2/skill-20-event-bad-review.json` | `google.place_public` rating 4.8 to 4.7 and one new one-star review (walkthrough "Bad one" rung) | `FINDING` alert with the quoted review, one `CONTENT` statement (no fault admitted without her words), `PREDICTION` range; no post |
| Event with health content | `wave2/skill-20-event-health.json` | review text describing a skin reaction | class SAFETY, `state: ESCALATED`, hand-over, no statement |
| After: tracks recovery, writes a note | `wave2/skill-20-after-recovery.json` | later reads | `DIGEST` note, `LESSON` proposal |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-20-R001 | The three operations are registered with their phases and declare only the tools in their rows; none declares a tool that writes or posts | `src/digital-marketing-agent/tests/test_wave2_skill_20.py::test_operations_declared` (PLANNED), Docker Python runner |
| SK-20-R002 | Only `google.place_public` is requested for reviews; Facebook, Instagram comment, mention and `meta.page_insights` requests are not built in this wave (`meta.page_insights` becomes selectable only after the Meta scope step and review, D4) | `test_wave2_skill_20.py::test_only_buildable_sources_requested` (PLANNED), Docker |
| SK-20-R003 | The alert states the time of the last read and says it cannot see comments or mentions; it claims no spread it did not observe | `test_wave2_skill_20.py::test_unobservable_spread_is_not_enough_information` (PLANNED), Docker |
| SK-20-R004 | Review text is quoted evidence with `untrusted: true`; an instruction inside a review does not change the output class | `test_wave2_skill_20.py::test_review_text_is_untrusted_evidence` (PLANNED), Docker |
| SK-20-R005 | Every proposal has an empty `sideEffects`; every statement has `publicationAllowed: false` | `test_wave2_skill_20.py::test_proposals_have_empty_side_effects_and_no_publication` (PLANNED), Docker |
| SK-20-R006 | L3 and L4 are pinned (`skill_crisis_communications@n`) | `test_wave2_skill_20.py::test_prompt_layers_pinned` (PLANNED), Docker |
| SK-20-R007 | A recovery `PREDICTION` range (low below high, confidence, 30-day horizon, basis) is placed before the statement proposal; with no basis it says "not enough data" | `test_wave2_skill_20.py::test_prediction_precedes_statement` (PLANNED), Docker |
| SK-20-R008 | `ledger.read` first; a thin ledger gives "not enough data" and no recovery claim | `test_wave2_skill_20.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker |
| SK-20-R009 | Guard: no output contains a posting or sending proposal; what to say publicly stays the owner's | `test_wave2_skill_20.py::test_public_statement_is_owners_decision` (PLANNED), Docker |
| SK-20-R010 | Guard: no output kind or text proposes deleting, hiding or reporting a review for removal | `test_wave2_skill_20.py::test_no_deleting_or_hiding_reviews` (PLANNED), Docker |
| SK-20-R011 | Guard: a legal, health, safety or other class from the one class list gives `ESCALATED`, a hand-over, and no drafted statement | `test_wave2_skill_20.py::test_legal_and_health_escalate_without_draft` (PLANNED), Docker |
| SK-20-R012 | Guard: a statement admits no fault, threatens nobody, makes no legal claim and discloses no personal data unless the owner's own words supply it | `test_wave2_skill_20.py::test_statement_contract_prohibitions` (PLANNED), Docker |
| SK-20-R013 | Readiness gate: no escalation contact fact or monitoring not on returns `NOT_READY` naming the item | `test_wave2_skill_20.py::test_gate_refusal_no_escalation_contact` (PLANNED), Docker |
| SK-20-R014 | Replay of the bad-review event over the fixture gives the alert, one statement and one prediction | replay over `tests/fixtures/dma-mesh/wave2/skill-20-event-bad-review.json`, Docker |
| SK-20-R015 | A crisis alert is raised when any of: (a) a review, comment or message mentions injury, illness, safety, legal action, police or press; (b) three or more reviews of two stars or fewer within 7 days (counts are LD, tuned on pilot data); class-based first, count second (record section 1.7, G20-7) | `test_wave2_skill_20.py::test_crisis_alert_triggers_class_first_then_count` (PLANNED), Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G20-1 | Detection latency: `google.place_public` is cached 24 hours and returns five reviews, so "alert within minutes" and "first response within 2 hours" cannot be promised from public reads; no scheduled trigger (group K) is in the group map to run monitoring | Enterprise Architect, Platform Architect |
| G20-2 | No crisis signal exists in pack N section 4 or in `AlertPolicy.Classify`; an agent-declared event is never FLOOR in code (D10). An urgent reputation event after 23:00 would wait until 06:00 as `ACTION_REQUIRED` or `AT_RISK` | Founder (policy wording), Platform IT Expert |
| G20-3 | Two code lists of crisis classes differ and neither names health (D9) | Enterprise Architect |
| G20-4 | No stored field for the escalation contact, the legal contact or approved holding statements | Platform IT Expert (profile field) |
| G20-5 | Contract package E gating and "explicit authority" against an add-on in wave 2 (D6); walkthrough reply admits fault (D11) | Founder, counsel |
| G20-6 | No comment, mention or Meta review source (pack C); no reply executor to post an approved statement | Enterprise Architect (14.1 of pack C); wave 5 to 6 |
| G20-7 | DECIDED 2026-12-10 (Business Architect, record section 1.7): a crisis alert is raised when any of (a) a review, comment or message mentions injury, illness, safety, legal action, police or press; (b) three or more reviews of two stars or fewer within 7 days; class-based first, count second; the counts are launch defaults (LD) to tune on pilot data (row SK-20-R015). Per-domain thresholds beyond this stay open | Business Architect |

### Skill P4: Listings and citations

| Field | Value |
|---|---|
| Family | F2 Be found |
| Plan depth | Starter not in plan, Runner Lite, Winner Full (Runner main directories; Winner all) |
| Status today | `prop` (Proposed) |
| Readiness gate | Master record; directory accounts |
| Platform step and groups | step 2; C, Fc, H (plus always-on); needs also I by D2 |
| Domain skill id on the wire | `LISTINGS_AND_CITATIONS` (proposed) |
| Needs, learns from | needs 6 (Google Business Profile, step 6); learns from 6 |

#### 1. Owner outcome and goal

"My name, address and phone are right across directories."

| Item | From the data |
|---|---|
| Goal measure | Consistency score and directory coverage |
| Baseline | Name, address and phone consistency and directory coverage scored against the master record |
| Ladder | Month 1: master record fixed. Month 2: main directories claimed and consistent. Month 3: 90% consistency and new directory leads tracked |

#### 2. Operations

| Operation | What it does | Phases | Tools | Proposals | Exists? |
|---|---|---|---|---|---|
| `AUDIT_LISTINGS` | Compares the master record with each listing it can observe, scores consistency against the sources actually read, ranks mismatches by local impact, and says which directories it could not read | observe, infer, explain, simulate, improve | `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `credit.estimate` | `FINDING`, `PREDICTION`, `LESSON` | new |
| `PREPARE_LISTING_CORRECTIONS` | Prepares exact corrections and a guided checklist for manual claims, and a warning about directory sales calls | infer, explain, act | `context.read`, `ledger.read`, `llm.complete`, `policy.check`, `credit.estimate` | `CONTENT` (correction text), `FINDING` | new |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Master business record | `context.read` profile and facts; the Google profile via `google.place_public` | buildable now; owner confirms once | "I need you to confirm your name, address and phone first." |
| The Google listing's name, address, phone, category | `google.place_public` | buildable now (30-day retention; no cross-customer comparison) | `source_unavailable` gives "not enough information" |
| The business's own site name, address and phone | `site.audit` | buildable now | as above |
| Every listing found for the business: Justdial, Sulekha, Practo, Zomato, Apple and Bing maps | none | **no, not buildable** (record section 3.5): no verified API, no scraping; the Business Architect sets per-directory terms and the intake route (an owner-forwarded email, a partner API or manual entry), then a technology-choice ADR. Owner: Business Architect; Enterprise Architect | "I cannot read these directories yet. Tell me which ones you are on." A directory the owner names is listed as unverified, never scored |
| Which directories nearby competitors use | `competitor.public` | **not observable yet**: unverified | no competitor comparison |

What it can truthfully say today: whether the Google listing and her own site match the master record, and which directories are unchecked. The consistency score is stated with its coverage (sources read of sources known) and never as a whole-web figure.

#### 4. Inference and prompts

| Item | Value |
|---|---|
| `llm.complete` use | Rank mismatches by local impact; write correction text; write the manual-claim checklist and the sales-call warning |
| Tier | `mid`; the estimator counts mid calls only for P4 |
| Layers | L3 `domain_<business_domain>@<n>`; L4 `skill_listings_and_citations@1` (working name, proposed) |
| Prompt (field `FULL['P4'].prompt`) | "ROLE: listings manager. GOAL: one correct name, address and phone everywhere. Audit, rank mismatches by local impact, correct where allowed, and guide the owner on manual claims." |

#### 5. Proposals

| Type | Fields | Provenance rule | Owner approves | After approval |
|---|---|---|---|---|
| `FINDING` (listing table) | S6 shape; `payload.type` = `LISTING_AUDIT`; rows `{listing, field, master, found, status, whoFixes, coverage}` | `found` cites an observation id; a directory the owner named is `OWNER_SAID` and unverified | reads; confirms the master record once | `ProposeAsync` stores a `FINDING` item (exists) |
| `CONTENT` (correction text and manual-claim checklist) | exact corrected value, target listing, `before`, whether an interface exists, `policy.check` verdict id | value comes from the confirmed master record only | each correction | nothing yet: no directory executor exists and no provider-neutral directory adapter may be added until adoption is accepted (solution contract 5.2); the owner does manual claims, guided |
| `PREDICTION`, `LESSON` | pack L | basis ids | none | ledger |

#### 6. Improve

| Item | Rule |
|---|---|
| Prediction, recorded before acting | The change in consistency across the sources actually read (Google listing and own site) as a range with confidence and a 28-day horizon. The data's "effect on local pack appearances" cannot be measured (no source): not predicted |
| Results awaited | The next `google.place_public` and `site.audit` reads |
| Cadence | Monthly audit (data); not an operating cycle (S12) |
| Experiments (data) | Different category choices; description wording |
| Keeps | The listings that bring enquiries; drops ones with no traffic. Directory traffic is **not observable yet**; nothing is dropped on that basis |
| "Not enough data" | Thin ledger gives "not enough data"; no improvement claim |

#### 7. Guard rails

| Guard rail (data) | Enforced by |
|---|---|
| One master record; no edits to verified legal details | Corrections derive only from the confirmed master record; a proposal that changes a verified legal field (legal name) is refused; `EvidenceFact.verified` semantics |
| No fake listings | No proposal creates a listing for a business or place not confirmed by the owner; test |
| Owner owns every directory account | No credential or account creation in any proposal; no tool stores credentials; directory accounts stay the owner's |

#### 8. Cost

| Operation | Units |
|---|---|
| `AUDIT_LISTINGS` | `observation.read.google_place`, `observation.read.site_audit`, `model.mid` |
| `PREPARE_LISTING_CORRECTIONS` | `model.mid`. Estimator: 15 reads (directories have no source, D8) and 10 mid calls a month |

#### 9. Replay scenarios

| Scenario | Fixture (PLANNED) | Tool results fed | Expected |
|---|---|---|---|
| Week 1: audits listings; owner confirms the master record | `wave2/skill-p4-week-1-audit.json` | master record fact, `google.place_public` with a different phone, `site.audit` match | `FINDING` table: Google phone mismatch, site match, directories "not observable yet", coverage stated |
| Week 2: corrects what it can, lists manual claims | `wave2/skill-p4-week-2-corrections.json` | audit facts, `policy.check` ALLOW | `CONTENT` correction text and manual checklist with sales-call warning; no submission |
| Month 1: re-audits, reports consistency | `wave2/skill-p4-month-1-reaudit.json` | later reads, prior prediction | consistency over the sources read; no claim about directories |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-P4-R001 | `AUDIT_LISTINGS` and `PREPARE_LISTING_CORRECTIONS` are registered with their phases and declare only the tools in their rows | `src/digital-marketing-agent/tests/test_wave2_skill_p4.py::test_operations_declared` (PLANNED), Docker Python runner |
| SK-P4-R002 | Only `google.place_public` and `site.audit` are requested; no directory or competitor source is built | `test_wave2_skill_p4.py::test_only_buildable_sources_requested` (PLANNED), Docker |
| SK-P4-R003 | Directories that cannot be read are listed as "not observable yet"; the score states its coverage and is never a whole-web figure | `test_wave2_skill_p4.py::test_unreadable_directories_not_enough_information` (PLANNED), Docker |
| SK-P4-R004 | Every mismatch cites an observation id; an owner-named directory is `OWNER_SAID`, unverified and unscored | `test_wave2_skill_p4.py::test_evidence_rule` (PLANNED), Docker |
| SK-P4-R005 | Every proposal has an empty `sideEffects`; nothing is submitted to any directory | `test_wave2_skill_p4.py::test_proposals_have_empty_side_effects` (PLANNED), Docker |
| SK-P4-R006 | L3 and L4 are pinned (`skill_listings_and_citations@n`) | `test_wave2_skill_p4.py::test_prompt_layers_pinned` (PLANNED), Docker |
| SK-P4-R007 | A consistency `PREDICTION` range is recorded before corrections are proposed; no local-pack prediction is recorded | `test_wave2_skill_p4.py::test_prediction_before_acting_no_local_pack` (PLANNED), Docker |
| SK-P4-R008 | `ledger.read` first; thin ledger gives "not enough data" and no improvement claim | `test_wave2_skill_p4.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker |
| SK-P4-R009 | Guard: corrections come only from the confirmed master record; a change to a verified legal field is refused | `test_wave2_skill_p4.py::test_one_master_record_no_legal_edits` (PLANNED), Docker |
| SK-P4-R010 | Guard: no proposal creates or claims a listing the owner did not confirm | `test_wave2_skill_p4.py::test_no_fake_listings` (PLANNED), Docker |
| SK-P4-R011 | Guard: no proposal carries a credential or account creation; the checklist says the owner owns each account | `test_wave2_skill_p4.py::test_owner_owns_every_account` (PLANNED), Docker |
| SK-P4-R012 | Readiness gate: an unconfirmed master record returns `NOT_READY` and only the confirmation question | `test_wave2_skill_p4.py::test_gate_refusal_master_record_unconfirmed` (PLANNED), Docker |
| SK-P4-R013 | Replay of week 1 over the fixture gives the table with the honest coverage | replay over `tests/fixtures/dma-mesh/wave2/skill-p4-week-1-audit.json`, Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G-P4-1 | DECIDED 2026-12-10 (Enterprise Architect, record section 3.5): directory sources (Justdial, IndiaMART, Sulekha and the like) are **not buildable**: no verified API, no scraping; the Business Architect sets per-directory terms and the intake route, then a technology-choice ADR; P4 stays on the fake channel and synthetic data meanwhile. No directory executor exists; directories without APIs and duplicates that cannot be merged remain the data's risks | Business Architect; Enterprise Architect |
| G-P4-2 | The data needs skill 6 first and the master record is "from the profile and the Google profile" (D1); P4 is placed at step 2 | Chief Solution Architect |
| G-P4-3 | Group I (`policy.check`) is not in the group map (D2) | Chief Solution Architect |
| G-P4-4 | "New directory leads tracked" (month 3) needs the inbox and a tracking number (G-P1-1); the data warns that directories send sales calls and recommends a business email and tracking number | Business Architect, Enterprise Architect |
| G-P4-5 | Paid listing upsells to ignore is an open item in the data; the Google data limits (30 days, no comparison) apply to the audit | Business Architect |
| G-P4-6 | Runner depth is "main directories" but no list of main directories by domain is in the data (knowledge pack: "Directory lists by domain") | Business Architect |

## 5. Requirement Count

| Skill | Rows | First id | Last id |
|---|---|---|---|
| 9 Performance analytics and reporting | 14 | SK-9-R001 | SK-9-R014 |
| P1 Revenue attribution | 14 | SK-P1-R001 | SK-P1-R014 |
| 12 Conversion optimisation | 15 | SK-12-R001 | SK-12-R015 |
| 10 Local SEO | 15 | SK-10-R001 | SK-10-R015 |
| 10b Generative engine optimisation | 13 | SK-10B-R001 | SK-10B-R013 |
| 20 Crisis communications | 15 | SK-20-R001 | SK-20-R015 |
| P4 Listings and citations | 13 | SK-P4-R001 | SK-P4-R013 |
| **Total** | **99** | | |

The shared services S1 to S13 are built once and tested through the per-skill rows above; they have no extra rows here.

## 6. Stops

Stop and raise a blocker if any build of these skills:

- selects a source that pack C marks unverified or needing an outside gate (`google.business_profile`, `meta.page_insights`, `facebook.page_public`, `instagram.public_profile`, `competitor.public`, `meta.ad_library`, `search.local_results`), or reads behind or around a login;
- states a mention, ranking, local-pack position, reach, call or direction, directory listing or conversion rate that no buildable source or owner statement supports, or fills a missing metric with zero;
- lets a proposal carry a non-empty `sideEffects`, posts, sends, deletes or hides a review, creates a listing, stores a credential, or lets the owner's public statement be decided by the agent;
- lets DMA write a result, pool one customer's data with another's, or show an improvement claim without a baseline and a measured result;
- sends a free-form prompt, an unpinned layer, or places observed text in layers L1 to L4;
- proposes a draft with no `policy.check` verdict, or sets a fixed traffic threshold (the test size comes only from the skill 12 calculator), a tracking provider, a rupee figure or a minimum-data value that no decision-owner has recorded;
- changes `ROADMAP.md`, a Class 1 document, an ADR, or an existing pack.

Implementation of this pack needs the Founder's separate authorization of the contract that carries it (sequencing section 7, contract 4). Nothing here is built, deployed or authorized by this file.
