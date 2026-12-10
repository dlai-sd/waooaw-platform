# DMA Skills Wave 1 Pack: Know Where I Stand

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-skills-wave-1-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 |
| Status | **CANDIDATE.** Documentation only; authorizes no implementation |
| Reader | Platform IT Expert (INST-010), who builds each skill from its section without asking a question |
| Template and rules | [dma-skill-pack-template.md](dma-skill-pack-template.md) (section headings, the nine rules, requirement id `SK-<ID>-R###`) |
| Wave and steps | [dma-mesh-sequencing-analysis-and-decision.md](dma-mesh-sequencing-analysis-and-decision.md) sections 5 to 9: wave 1 is "Know where I stand", ready after platform step 2 (owner memory and loop) |
| Source of the skill facts | `strategy/dma-brainstorm/skills-data.js` (`INV`, `NEEDS`, `USES`, `FULL['0']`, the `gaps` patch of `FULL['0']`), `skills-full-a.js` (`FULL` of 1, 1b, 13, 21, P9, P10), [profiling-walkthrough.html](../../../strategy/dma-brainstorm/profiling-walkthrough.html) (skills 0 and 1), [mesh-contracts-level-1.html](../../../strategy/dma-brainstorm/mesh-contracts-level-1.html) to [level-3](../../../strategy/dma-brainstorm/mesh-contracts-level-3.html) and [api-mesh-blueprint.html](../../../strategy/dma-brainstorm/api-mesh-blueprint.html). The data is the Enterprise Architect's; this pack carries it over and does not redesign it |
| Mesh packs it stands on | [A](dma-group-a-skill-invocation-build-pack.md) (nine tools, loop), [C](dma-group-c-observation-build-pack.md) section 4 (the only buildable sources), [D](dma-group-d-inference-build-pack.md) (layers, tiers), [B and L](dma-group-bl-context-and-ledger-build-pack.md) (context, provenance, ledger), [F](dma-group-f-approvals-build-pack.md) (proposal to item), [N](dma-group-n-owner-notifications-build-pack.md) (digest), [H](dma-group-h-connections-build-pack.md) (connection facts), [G](dma-group-g-executors-build-pack.md) (executors), [M](dma-group-m-credit-guard-build-pack.md) (units) |
| Existing code read | [adapter.py](../../../src/digital-marketing-agent/digital_marketing/adapter.py) `OPERATIONS`, [skills.py](../../../src/digital-marketing-agent/digital_marketing/skills.py), [operation.py](../../../src/digital-marketing-agent/digital_marketing/operation.py), [employment.py](../../../src/digital-marketing-agent/digital_marketing/employment.py) (`MATURITY_DIMENSIONS`, `assess_maturity`) |
| Not authorized by this pack | Any file under `src/`, any runnable code, any change to `ROADMAP.md`, a Class 1 document or an ADR. Building each skill needs its own Work Contract and the Founder's implementation authorization |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([EA](dma-mesh-ea-batch-3-2026-12-10.md) item 14; [BA](dma-mesh-ba-batch-2-2026-12-10.md) PC-1 to PC-6). ADR-069, ADR-070 and ADR-071 are PROPOSED, taken in the Founder's role, pending his confirmation; every BA score, threshold and window is a launch default (LD) the Founder-in-role confirms |

## 2. The Seven Skills And Their Platform Step

Platform step, groups and gate class are from the sequencing analysis section 9. Groups are those beyond the always-on A, B, D, L, M. "Today" is the data's status word (`code` means guard rails only in the data's own legend). Wire ids are domain skill ids (UPPER_SNAKE): "exists" is in `adapter.py` `OPERATIONS`, `_handle` or `STABLE_SKILLS`; the rest are working names (proposed).

| Skill | Name | Family | Plan depth S/R/W | Step | Groups | Gate class | Today | Wire id |
|---|---|---|---|---|---|---|---|---|
| 0 | Customer profiling | F1 Know where I stand | F/F/F | 2 | C, Fc, H, N | owner and public data | code | `CUSTOMER_PROFILING` (exists) |
| 1 | Market research and maturity score | F1 | F/F/F | 2 | C, Fc | owner and public data | code | `MARKET_RESEARCH_AND_MATURITY` (exists) |
| 1b | Account health and standard set-up | F1 | F/F/F | 2 | C, Fc, H | outside party (owner's grants) | spec | `ACCOUNT_SETUP_AND_HEALTH` (proposed) |
| 13 | Competitive intelligence | F1 | N/N/F | 2 | C, Fc | owner and public data | spec | `COMPETITIVE_INTELLIGENCE` (proposed) |
| 21 | Quarterly strategy review | F1 | N/N/F | 2 | Fc, N | owner and public data | spec | `QUARTERLY_STRATEGY_REVIEW` (proposed) |
| P9 | Presence builder | F2 Be found | B/B/B | 2 | Fc, N | owner and public data | prop | `PRESENCE_BUILDER` (proposed) |
| P10 | Presence repair | F2 | B/B/B | 2 | C, Fc, H | owner and public data | prop | `PRESENCE_REPAIR` (proposed) |

Build order inside the wave (data `NEEDS`): 0 first; then 1, 1b, P9 (each needs 0); then 13 (needs 0 and 1) and P10 (needs 0 and 1b); 21 last (data `NEEDS` lists skill 9, see gap G21-1).

Wire-id rule (ADR-071 and Enterprise Architect record section 3.4, PROPOSED, taken in the Founder's role, pending his confirmation): the stable id is the only wire id; catalogue codes (0, 1b, P9, ...) are labels in `catalogueCodes[]`, never on the wire and never aliases. The seven ids above are the ids of the 41-id table; none of them carries a legacy alias.

## 3. Conventions Used In Every Skill Section

| Convention | Meaning |
|---|---|
| Source status words | **buildable now** = in pack C section 4 and first build (`youtube.public`, `google.place_public`, `site.audit`); **buildable after the Meta scope step** = `instagram.connected_media` (needs the `instagram_basic` scope, owner re-consent, tester app until Meta review); **owner said** = the owner's own words, stored as `OWNER_SAID`; **not observable yet** = the source is unverified, has no provider, or needs an outside gate (named per row). A "not observable yet" source is never requested; the registry would answer `source_not_enabled` (GC-R002, GC-R013) |
| Honest phrase | When a source cannot be read the skill says, in the one voice, what it could not see and why, and adds a limitation. It never scores, estimates or infers the missing fact. Short form in tables: **NEI** = "not enough information" with a limitation |
| Provenance names | `OWNER_SAID`, `OBSERVED`, `INFERRED` as in the template. The owner's confirmation is an item **state** (`CONFIRMED`), not a provenance (pack B and L section 4.1). Vocabulary mismatch with the code is gap WG-1 |
| Standard result | Every operation returns `{kind, status, limitations[], proposals[], sideEffects: []}`, the pattern of `research_market` and `enrich_public_footprint` in `skills.py` and `operation.py`; `status` is `COMPLETE`, `PARTIAL` (a source was missing) or `NOT_READY` (a readiness gate is not met). `sideEffects` is always empty and `ProposalGuard` fails the invocation otherwise (GA-R010) |
| Proposal kinds | The agent intake `AgentOperationService.ProposeAsync` stores a suggestion of kind `EVENT, PLAN_NODE, CONTENT, PROFILE_LABEL, FINDING, DIGEST, GOAL`; `PREDICTION` and `LESSON` are ledger kinds routed to the ledger (pack B and L 5.2). No other kind is used here |
| After approval | The owner's record is the Agent Operation item (FD-23). For an advisory proposal "approval" means the owner confirms, edits or hides the item (`ConfirmLabelAsync`, `EditAsync`, `HideAsync`, `ApproveAsync`); nothing is executed. Where a skill wants a change on an outside account, no executor exists in pack G; this is stated as "nothing yet" and the owner applies the change by hand |
| Tools | `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `policy.check`, `credit.estimate` (pack A 4.3). `media.*` and `contact.read` are not used in wave 1. Each operation is declared in `src/digital-marketing-agent/contracts/tool-declarations.v1.json` (new) |
| Phases | O observe, I infer, E explain, S simulate, A act (a proposal), M improve. Internal only; never wire operations |
| Prompt ids | `L3` = `domain.<domain>@<version>`, `L4` = `skill.<name>@<version>`; both are working names marked proposed. L1 and L2 are chosen by Business Platform, never by the skill (ADR-064, GD-R014) |
| Tier | `local`, `mid` or `frontier` per tool request cost class; fallback one tier down only (D5). The data states no tier; tiers are proposed (gap WG-3) |
| Tests | Every row names one test and a Docker location. Test files are PLANNED under `src/digital-marketing-agent/tests/` (where the existing DMA tests live, as pack A GA-R009 also uses) and run in the DMA Docker Python runner; replay files are PLANNED under `tests/fixtures/dma-mesh/` (mesh start-here section 7). No host interpreter anywhere. Fixtures are synthetic only |
| Money | No rupee amount, limit or allowance appears here. Costs are named units priced in the Thread Catalog (pack M 4.1) |

## 4. Shared Services (Build Once, Use By All Seven)

| # | Shared service | Used by | What it is | Rule |
|---|---|---|---|---|
| SH-1 | **Observation source set** | all seven | One constant list of the four selectable sources and one table of the non-selectable sources with their gate. One helper turns a refused or unavailable source into a limitation and an NEI line | A skill never names a source outside the list. Planned module `digital_marketing/observation_sources.py` |
| SH-2 | **Evidence and provenance recorder** | all seven | Builds each fact as `{key, value, provenance, observedAt, evidenceRef}` with `evidenceRef = observation:{observationId}` for `OBSERVED` and the owner turn id for `OWNER_SAID` (B4, DMA_PROVENANCE_MISSING) | No claim without a recorded fact; thin evidence yields NEI |
| SH-3 | **NEI and limitation renderer** | all seven | One function and one wording set for "I could not see this, here is why, here is how we could find out", in the owner's language, in the one voice (R11) | Never a default low score |
| SH-4 | **Prompt layer family** | all seven | One L3 per business domain (extends the existing domain vocabulary `contracts/domain-vocabulary.v1.json`) and seven L4 skill layers sharing one structure: ROLE, GOAL, EVIDENCE RULES, OUTPUT, IMPROVE. Layer text is registered in BP `prompt_layers` and pinned by `name@version` (GD-R002) | An L4 is released only after its replay set passes (FD-14) |
| SH-5 | **Finding proposal shape** | 0, 1, 1b, 13, P10 (and 21 for evidence lines) | `FINDING` with `payload {provenance, evidenceRefs[], observedAt, confidence, limitation?, skillId, operation, rank?}`; one builder, one validator | Refused without provenance (GB-R002) |
| SH-6 | **Goal-ladder recorder** | all seven | Builds one `GOAL` proposal per skill from the data: `measure`, `baseline`, `asOf`, `source`, ordered `ladder` rungs with due dates. A goal without a baseline and a measure is refused (GB-R005) | Two GOAL payload shapes exist today (gap WG-12) |
| SH-7 | **Prediction and lesson builder** | all seven | Builds `PREDICTION` (range, confidence, horizon, basis) before the act phase and `LESSON` after a read-back; refuses a single number (GL-R001) | Written before acting; DMA never writes a result |
| SH-8 | **Ledger read and "not enough data" rule** | all seven | `ledger.read` at the start of every operation; `not_enough_data` from the score route is passed on as "not enough data" | Minimum data is a platform placeholder (60 days, BL 13.1) |
| SH-9 | **Owner-voice composer** | 0, P9 (turns); all (owner text) | Warm plain words, one objective question at a time, reflect first, never ask what was observed, say what is unknown; owner-facing text passes `policy.check` `voice.conduct` | Owner language from the profile |
| SH-10 | **Per-channel profile checklist (data, not code)** | 1b, P9, P10 | One checklist of fields per channel and domain: name, photo, bio, hours, services, buttons, links, linked accounts, tracking, policy pages, name-address-phone consistency. 1b checks it, P9 prepares text for it, P10 repairs against it | The checklist does not exist yet (gap WG-5) |
| SH-11 | **Tool-loop step functions and request builder** | all seven | The pack A `OperationStep`, `ToolRequestBuilder`, `ContinuationCodec`, plus one declarations entry per operation | No generator; state fits 65,536 bytes |
| SH-12 | **Replay harness** | all seven | Loads a fixture, answers each tool request from it, asserts the proposals; fails on any tool request not declared | No live provider |

## 5. Gaps That Touch Several Skills

Raised once here; each skill section lists the ones it depends on and adds its own.

| # | Gap | Owner of the decision |
|---|---|---|
| WG-1 | Provenance words differ: template `OWNER_SAID`; pack B and L `SAID, OBSERVED, INFERRED, OWNER`; code `skills.py` `PROVENANCE_CLASSES = OBSERVED, INFERRED, MISSING, CONFIRMED` (no `SAID`); walkthrough "Said, Observed, Inferred, Confirmed, Missing". This pack uses the template words | Chief Solution Architect (template and pack B and L); Enterprise Architect (code vocabulary) |
| WG-2 | `context.read` kinds are `facts, profile, goals, connections, approved_offers, brand` (pack B and L B2). None returns earlier **findings** or a **gap list**, which 1b, 13 and P10 need from skills 0, 1 and 1b | Chief Solution Architect (pack B and L addendum) |
| WG-3 | The data names no model tier. This pack proposes `mid` for drafting and judgement and `local` only as the fallback; no `frontier` in wave 1 | Platform IT Expert after the first replay (pack D 13.3); L4 release by the skill owner (FD-14) |
| WG-4 | No L3 domain layer or L4 skill layer is registered; `prompt_layers` does not exist yet. L3 owner is the Founder until a domain owner exists (FD-14) | Founder |
| WG-5 | DECIDED 2026-12-10 (Business Architect, record section 1.2): the per-channel profile checklist (SH-10) is one checklist per channel built from the baseline items, with Core, Standard and Polish weights, not-applicable items removed from the denominator, and a 70 percent coverage rule (see skill 1b section 1, LD values). Still owed: the item list per channel and what each source can report, by the Enterprise Architect | Enterprise Architect |
| WG-6 | DECIDED 2026-12-10 (Enterprise Architect, record section 3.5) per source. **Now:** a competitor read through `google.place_public` against a place the owner names (conditions in skill 13 G13-1). **After a named step:** `site.audit` on a competitor's site (fetch worker I-4 and its qualification); `google.business_profile`, Search Console and web analytics (Google joins the connection interface with a scope group each, Google OAuth verification, Business Profile API Basic access on a verified pilot profile 60 days or older, a Thread Catalog unit, the custody decision; until then owner-given figures are `OWNER_SAID`, never `INDEPENDENT`); `meta.page_insights` (the Meta scope-extension step and App Review). **Not buildable:** `competitor.public`, `facebook.page_public`, `instagram.public_profile` (no verified no-login route; Instagram Business Discovery through the owner's connected account is a different source after the Meta scope step and review), `meta.ad_library`, `search.local_results` (no provider; needs a technology-choice ADR), and AI-answer mentions (no agreed method; needs a bounded evidence study, then an ADR). Nothing here is selectable until its unit is registered (C-091) | Enterprise Architect (pack C 14.1 and 14.2); Platform IT Expert; Business Architect; Founder |
| WG-7 | Pack G (section 4.1 and 12) has no executor that edits a profile field, posts to a Page or Google profile for the purpose of set-up, or replies to a review (`gbp.review.reply` is the Founder's second step). Skills 1b, P9 and P10 therefore propose text and tasks the owner applies by hand | Enterprise Architect (executor scope); Founder (step order D12) |
| WG-8 | Results for the goal measures arrive only as platform events (pack B and L 5.3). Skill 9 (wave 2) and the owner's weekly count are the planned sources; whether an owner-reported count is `INDEPENDENT` for scoring (DC-5) is not decided | Enterprise Architect |
| WG-9 | The template shows `tests/digital-marketing-agent/` as an example path; existing DMA tests live in `src/digital-marketing-agent/tests/` and `tests/fixtures/dma-mesh/` does not exist yet (mesh start-here section 7: first Work Component). This pack uses the existing location | Chief Solution Architect; Platform IT Expert |
| WG-10 | Level 1 case 1 of the contract pages names `instagram.public_profile` (not selectable). Pack C 1a U1 says the pilot reads rhythm through `instagram.connected_media`, which needs the Meta scope step. Replays here use the connected source and a "no connection" variant | Chief Solution Architect (fixture extraction) |
| WG-11 | The Thread Catalog has no unit for an `instagram.connected_media` read (pack M 4.1 lists `observation.read.google_place`, `.site_audit`, `.youtube_public` only). No source is enabled without its unit (C-091) | Business Architect with the Founder |
| WG-12 | Two `GOAL` payload shapes: code `propose_goals` `{skillId, baseline, target, evidenceSource, cadence, authorityState}`; pack B and L B3 `{measure, baseline, asOf, source}`. Neither carries ladder rungs. SH-6 emits the union and adds `ladder` | Chief Solution Architect (pack B and L addendum) |
| WG-13 | Every skill here has a cadence (weekly, monthly, quarterly, "re-run monthly", trigger refresh). No pack defines what starts a recurring skill invocation: pack K schedules approved publications, and the scheduler step is step 5. Until a trigger exists a refresh is started by the platform or the owner on request | Chief Solution Architect with the Enterprise Architect |
| WG-14 | The data gates skills on other skills (`NEEDS`, `ANY`, for example skills 2, 4, 5 and 6 need any of 1b, P9, P10). No pack says how a skill's completion is recorded or read | Chief Solution Architect |

## 6. Skill Sections

### Skill 0: Customer profiling

| Field | Value |
|---|---|
| Family | F1 Know where I stand |
| Plan depth | Starter Full, Runner Full, Winner Full ("same in every plan; the on-ramp") |
| Status today (data) | `code`: guard rails only. Code: `profile_customer`, `induction_turn`, `propose_goals` exist |
| Readiness gate (data) | One conversation with the owner |
| Platform step and groups | Step 2; C, Fc, H, N (sequencing table section 9) |
| Domain skill id on the wire | `CUSTOMER_PROFILING` (exists in `adapter.py`, `STABLE_SKILLS`, `GOAL_TEMPLATES`) |
| Needs (data `NEEDS`) | none. Learns from skill 21 (`LEARNS`) |
| Services used (data `USES`) | `obs`, `appr`, `notify`, `conn`, `bench` |

#### 1. Owner outcome and goal

**Outcome (data):** "The agent knows my business, goals and budget."
**Goal measure (data):** profile completeness and share of claims checked against evidence. **Definitions (DECIDED 2026-12-10, Business Architect, record section 1.1; LD = launch default, tuned from pilot data, not a market benchmark):** both numbers are computed by the platform or by code from stored items, never by the model, and each shows its coverage. *Profile completeness* = confirmed mandatory fields ÷ mandatory fields; "mandatory" is the set marked mandatory in `induction-requirements.v1.json` (the Enterprise Architect owns the list and reconciles the 6, 13 and 17 field lists of G0-2); a field is confirmed only when the owner confirmed it (`CONFIRMED`) or it is `OBSERVED` with an evidence reference and not disputed; an `OWNER_SAID` field counts as half until confirmed (LD); optional fields never lower the score. *Claims-checked share* = checkable owner claims that now carry an evidence verdict (supported or contradicted) ÷ checkable owner claims; a claim is checkable only if a buildable source can observe it (posting rhythm, rating, hours, site contact path); the rest are listed as "not checkable" and left out of the denominator, never counted as checked. Computed from `PROFILE_LABEL` provenance and `evidenceRefs`.
**Baseline (data, `FULL['0'].baseline`):** the first observation itself: 90 days of posts, reviews, profile completeness, site, local search and three competitors. See the honesty rows in section 3: local search and competitors are not observable yet.
**Goal (data, `FULL['0'].goal`, prose):** a confirmed one-page picture within the first session, a 90-day goal from the owner's own baseline, and a monthly refresh that shows what moved.

| Ladder (the data gives no rung list; its goal sentence is carried as three rungs, unchanged) | When |
|---|---|
| A confirmed one-page picture | First session |
| A 90-day goal from the owner's own baseline | End of the first session |
| A monthly refresh that shows what moved | Every month |

#### 2. Operations

| Operation | What it does | Phases | Tools it asks for | Proposals returned | Exists? |
|---|---|---|---|---|---|
| `INDUCTION_TURN` | One focused turn: what is already found, labels to confirm, exactly one new question; the sensitive-item purpose is explained first | O I E A | None today (payload-fed). With the loop: `context.read`, `llm.complete`, `policy.check` (see G0-3) | `PROFILE_LABEL` | **exists**: `OPERATIONS[("CUSTOMER_PROFILING","INDUCTION_TURN")]` -> `induction_turn` |
| `PROPOSE_GOALS` | One `GOAL` per selected skill with baseline, target, evidence source, cadence, authority state | A | `context.read` (baselines) | `GOAL` | **exists**: `OPERATIONS[("CUSTOMER_PROFILING","PROPOSE_GOALS")]` -> `propose_goals` |
| (no `operation` in the payload) | Validates the six profile fields and their provenance; `INCOMPLETE` or `READY_FOR_CONFIRMATION` | A | None | `CUSTOMER_PROFILE_PROPOSAL` (a result, not an item kind) | **exists**: `_handle` handlers -> `profile_customer` in `skills.py` |
| `FIRST_PICTURE` | Before the first message: read the public and connected evidence, record each fact with source and date. At the finish: strengths, weaknesses, opportunities, threats, a fishbone for the main pain, scores with confidence, claim-versus-evidence gaps, what-if ranges | O I E S A | `context.read`, `ledger.read`, `credit.estimate`, `observe.read`, `llm.complete`, `policy.check` | `FINDING`, `PROFILE_LABEL`, `PREDICTION` | new |
| `REFRESH_PICTURE` | Monthly, and on a trigger (a change in profile facts or a score drop): refresh the observations, show what moved and why, propose the next goal | O I E S A M | same as `FIRST_PICTURE` | `FINDING`, `GOAL`, `DIGEST`, `PREDICTION`, `LESSON` | new |

#### 3. Observation

Questions the owner is asked (walkthrough section 5) are `owner said`: how she serves clients, base, where clients are, service area rule, best-fit client and booking value, enquiry and booking volume, competitors she loses to, weekly hours, limits, languages, 90-day goal. Each is asked only if it was not observed.

| What the data says it observes | Source | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Instagram posts in 90 days: count, dates, days since last post | `instagram.connected_media` | Buildable after the Meta scope step (owner connects, re-consents; tester app until Meta review) | "I can't see your Instagram posts until you connect it, so I have only what you told me." Rhythm is not observed; the owner's claim is kept as `OWNER_SAID` and no gap is stated |
| Instagram reels, followers, public engagement | `instagram.public_profile` | Not observable yet: unverified (pack C 14.1); connected media gives count and dates only (GC-R015) | "Not enough information on reels and followers." Listed as a limitation |
| Facebook Page info, posts, events | `facebook.page_public` | Not observable yet: unverified (pack C 14.1) | NEI; the Page link the owner typed is kept as `OWNER_SAID` |
| Google profile: rating, review count, photos, fields | `google.place_public` | Buildable now. Google-derived content is kept 30 days; reviews beyond the latest five are not returned | A field the result does not return is "not observed", never "missing on Google" |
| Website: speed, pages, mobile, contact path, tracking | `site.audit` | Buildable now (behind `SafeFetcher`) | If refused or down: NEI for the site; limitation names the cause |
| YouTube public counts (if the owner names a channel) | `youtube.public` | Buildable now | NEI for YouTube |
| Local search position for her own words and area | `search.local_results` | Not observable yet: no provider chosen, no ADR (pack C 14.2) | "I can't yet check where you show up in local search, so I won't give a search score." |
| Three nearby competitors | `competitor.public` | Not observable yet: unverified. The owner's own list is `OWNER_SAID` (induction requirement `DMA-IND-013`) | "You named them, but I can't read their posts or reviews yet." No comparison is drawn |
| Reviews on other sites (Justdial and the like) | none | Not observable yet: no source in pack C | NEI |
| Facts already stored | `context.read` kinds `profile`, `facts`, `goals` | Buildable now (platform) | If empty, the first turn says nothing was found |

#### 4. Inference and prompts

`llm.complete` is used to: write the one-sentence reflection of each turn, choose the next open area, state a claim-versus-evidence difference kindly, build the strengths-weaknesses-opportunities-threats view and the fishbone, give scores with confidence (NEI where evidence is thin), and write what-if ranges. Tier: `mid`, with `local` only as the one-tier fallback (proposed, WG-3).

| Layer | Pinned id (proposed) | Content |
|---|---|---|
| L3 | `domain.<domain>@v` (for the pilot persona, the beauty domain: vocabulary, seasons, typical cycles, allowed claims) | WG-4 |
| L4 | `skill.customer_profiling@v` | Data source: walkthrough section 4 "The profiling skill prompt (sketch)": ROLE "the owner's marketing expert for {business type} in {city}"; GOAL "by the end of onboarding the owner has confirmed a one-page picture: who they serve, where, how they compare, what is holding enquiries back, and a 90-day improvement goal" |

Observed text (a bio, a review) travels in L5 as delimited untrusted evidence, never in L1 to L4 (GC-R010, GD-R007).

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | After approval |
|---|---|---|---|---|
| `PROFILE_LABEL` | `title`, `reason`, `sourceRef`, `confidence`, `payload {requirementRef, group, provenance}` | `OWNER_SAID`, `OBSERVED` or `INFERRED`; DMA never marks one `CONFIRMED` | Confirm, edit or hide the label | `ConfirmLabelAsync` marks it `CONFIRMED`; later skills read it with `context.read` kind `profile`. Owner correction wins (GB-R007) |
| `FINDING` (observed fact; claim-versus-evidence gap with both facts) | SH-5 shape | `OBSERVED` with evidence ref, or both `OWNER_SAID` and `OBSERVED` stored side by side | Read, correct or hide | Stored by `ProposeAsync` as a suggestion item (origin `AGENT`) |
| `GOAL` (90-day goal) | SH-6: `measure`, `baseline`, `asOf`, `source`, `ladder`, `target`, `cadence`, `authorityState` | Baseline is `OWNER_SAID` or `OBSERVED`; a goal without baseline and measure is refused (GB-R005) | Confirm the goal | Item stored; baseline kept as a goal payload (B3) |
| `PREDICTION` | `metric`, `low`, `high`, `unit`, `confidence`, `horizonDays`, `basis[]` | Basis cites evidence ids | Not shown to the owner | PR posts it to `ledger/predictions` (GL-R010) |
| `LESSON` | text, experiment, source reconciliation | From a read-back result only | Not shown | Ledger |
| `DIGEST` (monthly what-moved note) | per pack N N2 | Each line cites a stored fact | Read | Owner is told through the approval digest; pack N has no monthly note kind (G0-6) |

#### 6. Improve

| Item | Value (carried over) |
|---|---|
| Prediction recorded before acting | The what-if ranges of the walkthrough, per lever the owner controls, **ranges with low confidence** and the 90-day goal as horizon. The skill computes the numbers from its evidence; this pack sets none |
| Result events | Platform events and owner-confirmed counts (WG-8). Profile completeness is counted by the platform from item states |
| Cadence | Monthly refresh ("re-run monthly", walkthrough section 4), plus a trigger refresh when profile facts change or a score drops (data `gaps` patch) |
| Experiments, what it keeps | **Not in the data for skill 0** (G0-1) |
| Reads before it acts | `ledger.read` for this relationship, then `context.read` |
| "Not enough data" rule | With under the platform minimum (BL 13.1) the skill says "not enough data" and makes no "what moved" claim and no improvement score (GL-R003) |

#### 7. Guard rails

The data entry has **no guard field** for skill 0; these come from the walkthrough prompt `RULES`, section 2b and rule R11 (G0-1).

| Guard rail | Where enforced |
|---|---|
| No invented numbers; every fact has provenance and a date; unknown is "missing" | Evidence rule (SH-2); refusal `DMA_PROVENANCE_MISSING` |
| No guarantees; no medical or before-and-after skin claims | `policy.check` `claims.domain` on owner-facing text; L3 allowed claims; L4 |
| Never ask for, receive or store a password; connections only through the platform's Allow screens | No tool can carry a credential; `args` with a credential-looking value are refused (`ADAPTER_DOMAIN_INPUT_DENIED`); vault in the platform |
| One objective question at a time; never ask what was observed; reflect first; say what is unknown | `induction_turn` returns one `nextQuestion`; `policy.check` `voice.conduct` |
| If the owner's claim differs from the evidence, say both, kindly | Evidence rule (both facts stored); L4 |
| DMA never marks an inference confirmed | Existing: `profile_customer` rejects empty confirmations; owner act is `ConfirmLabelAsync` |
| Public data only; no reading behind a login | Pack C registry and `SafeFetcher` |

#### 8. Cost

| Operation | Units (named, priced in the Thread Catalog) |
|---|---|
| `INDUCTION_TURN`, `PROPOSE_GOALS`, default handler | None today (deterministic). With wording by the model: `model.mid` per call |
| `FIRST_PICTURE`, `REFRESH_PICTURE` | `observation.read.google_place` and `observation.read.site_audit` once per target; `observation.read.youtube_public` once if a channel is named; the Instagram connected-media read (unit name not yet in the catalogue, WG-11); `model.mid` per `llm.complete` call, at most the step limit (default 6). A fresh cache hit costs nothing (GC-R003) |

#### 9. Replay scenarios

| Scenario | Fixture (planned) | Tool results fed | Proposal expected |
|---|---|---|---|
| Journey "Minute 0 to 10": she says she posts weekly; the read shows 3 posts in 90 days (Level 1 case 1) | `skill-0-said-weekly-observed-three.json` | `context.read` empty; `observe.read` `instagram.connected_media` ok: 3 posts, last 19 days ago; owner turn "every week" | One `FINDING` holding both facts side by side, kind wording, one next question; no label confirmed |
| Instagram is not connected | `skill-0-instagram-not-connected.json` | `observe.read` returns `needs_connection` | `PARTIAL`; limitation "posting rhythm not observed"; no rhythm finding; the next question asks the owner |
| Local search and competitors cannot be read | `skill-0-search-and-competitors-not-observable.json` | `google.place_public` ok; `site.audit` ok; profile holds two named competitors (`OWNER_SAID`) | Findings from Google and site only; limitations for local search and competitors; search score NEI; no `search.local_results` or `competitor.public` request |
| Journey "Finish": the owner corrects the picture and agrees a 90-day goal | `skill-0-owner-corrects-and-agrees-goal.json` | owner turns: bridal trials are the priority; about 15 enquiries and 5 bookings a month; goal 22 enquiries | `PROFILE_LABEL` (`OWNER_SAID`); `GOAL` with baseline, measure and ladder; `PREDICTION` range with low confidence |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-0-R001 | `INDUCTION_TURN`, `PROPOSE_GOALS`, `FIRST_PICTURE` and `REFRESH_PICTURE` are declared in `tool-declarations.v1.json` with their phases and tools; an undeclared tool is refused (`ADAPTER_TOOL_NOT_DECLARED`); the existing operations behave as before (GA-R015) | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-0-R002 | Only `instagram.connected_media`, `google.place_public`, `site.audit` and `youtube.public` are requested; `instagram.public_profile`, `facebook.page_public`, `search.local_results` and `competitor.public` are never requested and appear as limitations | replay `tests/fixtures/dma-mesh/skill-0-search-and-competitors-not-observable.json`, Docker |
| SK-0-R003 | `needs_connection`, `source_unavailable` and `terms_blocked` give `PARTIAL`, a limitation and NEI; no value is invented for the unread fact | replay `tests/fixtures/dma-mesh/skill-0-instagram-not-connected.json`, Docker |
| SK-0-R004 | Every `FINDING` and `PROFILE_LABEL` carries `payload.provenance`, `observedAt` and an evidence ref; one without is refused (`DMA_PROVENANCE_MISSING`) | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_every_proposal_has_provenance`, Docker (PLANNED) |
| SK-0-R005 | An inferred value is never returned as `CONFIRMED`; an empty confirmation is denied | `pytest src/digital-marketing-agent/tests/test_dma_release_1_skills.py::test_profile_never_promotes_inference_to_confirmed_fact`, Docker (exists) |
| SK-0-R006 | The owner's claim and the observed fact are stored side by side and the gap is stated kindly with both | replay `tests/fixtures/dma-mesh/skill-0-said-weekly-observed-three.json`, Docker |
| SK-0-R007 | Every proposal of every operation has an empty `sideEffects`; a non-empty one fails with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT`; only the kinds of section 3 conventions are returned | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_side_effects_empty_all_operations`, Docker (PLANNED) |
| SK-0-R008 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused with `prompt_version_unknown` and makes no call; the skill sends no `L1` or `L2` of its own | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-0-R009 | A `PREDICTION` (range, confidence, horizon, basis) is in the same output as the `GOAL` and precedes it; a single number is refused | replay `tests/fixtures/dma-mesh/skill-0-owner-corrects-and-agrees-goal.json`, Docker |
| SK-0-R010 | `REFRESH_PICTURE` calls `ledger.read` first; with thin data it says "not enough data" and states no movement and no score | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_refresh_not_enough_data`, Docker (PLANNED) |
| SK-0-R011 | No output asks for a password or credential, and a credential-looking value in tool `args` is refused | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_no_credential_requested`, Docker (PLANNED) |
| SK-0-R012 | Owner-facing text goes through `policy.check` `claims.domain`; a guarantee or before-and-after skin claim is changed or held, never sent as is | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_claims_checked_before_owner_sees_text`, Docker (PLANNED) |
| SK-0-R013 | A turn asks exactly one objective question and never asks a fact already observed; the voice check runs on the turn | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_one_question_never_asks_observed`, Docker (PLANNED) |
| SK-0-R014 | Readiness gate G1 (amended 2026-12-10, record section 1.1): the gate is met only at 100 percent of mandatory fields confirmed; below that no picture is marked ready and no `GOAL` is proposed, and the result is `NOT_READY` with the plain reason | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_goal_refused_before_owner_confirms`, Docker (PLANNED) |
| SK-0-R015 | Profile completeness and claims-checked share are computed by code from item states and evidence refs by the section 1 formulas (`OWNER_SAID` counts half until confirmed (LD); a claim no buildable source can observe is "not checkable" and stays out of the denominator); the model never supplies either number, and each is returned with its coverage | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_completeness_and_claims_checked_computed`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G0-1 | `FULL['0']` holds only connect, baseline, goal (prose, no ladder) and a note. Observe, infer, explain, simulate, act, improve, journey, guard rails and prompt are **not in the data entry**; this section took them from the walkthrough. There is no guard list, no experiments and no "what it keeps" line | Enterprise Architect |
| G0-2 | Three profile field lists differ: code `PROFILE_FIELDS` (6), `induction-requirements.v1.json` (17 requirements), walkthrough `KEYS` (13). The walkthrough's service area rule (core, reach, beyond) has no field in the code or the induction list | Enterprise Architect |
| G0-3 | `induction_turn` asks open mandatory requirements in reference order with generic wording; the walkthrough asks consultative areas in its own order and wording through a model. Decide whether the loop version extends `INDUCTION_TURN` or adds a new operation, and which order wins | Chief Solution Architect with the Enterprise Architect |
| G0-4 | Local search position, competitor posts and reviews, Instagram and Facebook public reads cannot be observed (WG-6); the walkthrough's scores for search visibility and the competitor comparison cannot be produced today | Enterprise Architect |
| G0-5 | DECIDED 2026-12-10 (Business Architect, record section 1.1): the platform or code computes both goal numbers, the claims-checked share as checkable claims with an evidence verdict ÷ checkable claims, from `PROFILE_LABEL` provenance and evidence refs (definitions in section 1; row SK-0-R015). Remaining owner: the Enterprise Architect for the mandatory-field list (G0-2); the Chief Solution Architect for the item-state count in pack B and L | Enterprise Architect; Chief Solution Architect |
| G0-6 | The monthly "what moved" note has no notification kind in pack N (weekly summary is portal only; WhatsApp needs a policy change, N 12.3) | Founder |
| G0-7 | What raises a trigger refresh (profile change, score drop) is not in any pack | Chief Solution Architect |
| G0-8 | Also depends on WG-1, WG-3, WG-4, WG-8, WG-10, WG-11, WG-12, WG-13 | see section 5 |

### Skill 1: Market research and maturity score

| Field | Value |
|---|---|
| Family | F1 Know where I stand |
| Plan depth | Starter Full, Runner Full, Winner Full; "refreshed quarterly on Starter, monthly on Runner and Winner" |
| Status today (data) | `code`: guard rails only. Code: `research_market`, `assess_maturity`, `enrich_public_footprint` exist |
| Readiness gate (data) | Public data only |
| Platform step and groups | Step 2; C, Fc |
| Domain skill id on the wire | `MARKET_RESEARCH_AND_MATURITY` (exists) |
| Needs (data `NEEDS`) | 0. Learns from 21 |
| Services used (data `USES`) | `obs`, `bench` |

#### 1. Owner outcome and goal

**Outcome (data):** "I see where I stand against competitors and what to fix first."
**Goal measure (data):** maturity score movement per quarter, with confidence.
**Baseline (data):** the first score itself: ten maturity dimensions (direction, presence, search visibility, content consistency, engagement, lead handling, retention, measurement, improvement discipline, trust), each with evidence and a confidence level, and the same read for three competitors.

| Ladder (data, unchanged) | When |
|---|---|
| A scored picture with evidence on at least 7 of 10 dimensions | Day 1 |
| Two weakest dimensions up by 2 points each | Quarter 1 |
| Every dimension scored with evidence; gap to the nearest competitor halved | Quarter 2 |

The "same read for three competitors" and the "gap to the nearest competitor" cannot be measured with the buildable sources (section 3, G1-2). The rung is carried unchanged and is reported as not measurable until a competitor read exists.

#### 2. Operations

| Operation | What it does | Phases | Tools it asks for | Proposals returned | Exists? |
|---|---|---|---|---|---|
| `PUBLIC_ENRICHMENT` | Turns facts the platform read from public pages into findings the owner can see, correct and remove; registry and open-data facts are withheld (`LAWFUL_BASIS_NOT_DECIDED`) until the Founder decides | I E A | `observe.read`, `context.read` (pack A stage 1 uses this operation with the loop) | `FINDING` | **exists**: `OPERATIONS[("MARKET_RESEARCH_AND_MATURITY","PUBLIC_ENRICHMENT")]` -> `enrich_public_footprint` |
| `INDUCTION_TURN` | The shared first-turn induction of the three Trial skills | O I E A | as skill 0 | `PROFILE_LABEL` | **exists** (shared): `OPERATIONS[("MARKET_RESEARCH_AND_MATURITY","INDUCTION_TURN")]` |
| (no `operation` in the payload) | Validates cited sources (public `https` only, no private host), claims that each cite a source id, ten dimensions; computes the maturity result with `assess_maturity` | I E A | None | `MARKET_RESEARCH_REPORT` (a result) | **exists**: `_handle` handlers -> `research_market` in `skills.py` |
| `ASSESS_MATURITY` | Reads the evidence, proposes a score with evidence and confidence for each dimension, compares owner's answers with evidence, ranks fixes by lift for least owner effort, writes the scorecard, strengths-weaknesses-opportunities-threats view and fishbone | O I E S A | `context.read`, `ledger.read`, `credit.estimate`, `observe.read`, `llm.complete`, `policy.check` | `FINDING`, `PREDICTION` | new |
| `REFRESH_MATURITY` | Quarterly or monthly refresh: re-read, show movement and why, propose the two weakest dimensions as goals | O I E S A M | same as `ASSESS_MATURITY` | `FINDING`, `GOAL`, `PREDICTION`, `LESSON` | new |

The audit score itself is computed by code, not by the model: `assess_maturity` publishes only when at least 7 of 10 dimensions have a score and evidence and none is disputed or stale; the score is the equal-weight mean rounded to one decimal (`employment.py`).

#### 3. Observation

| What the data says it observes | Source | Status | What the skill says when it cannot observe |
|---|---|---|---|
| The business's Instagram posts (rhythm, formats) | `instagram.connected_media` | Buildable after the Meta scope step | Rhythm not observed; content-consistency evidence missing |
| Instagram and Facebook public pages (posts, engagement, followers) | `instagram.public_profile`, `facebook.page_public` | Not observable yet: unverified (pack C 14.1) | NEI on public engagement |
| Reviews and rating; profile completeness | `google.place_public` | Buildable now; 30-day retention; latest five reviews only | Anything the result does not return is "not observed" |
| Site speed, pages, mobile, contact path, tracking | `site.audit` | Buildable now | NEI for the site |
| YouTube public counts | `youtube.public` | Buildable now | NEI |
| Local search position | `search.local_results` | Not observable yet: no provider, no ADR (pack C 14.2) | "I can't check local search yet." Search-visibility evidence missing |
| AI-answer mentions | none | Not observable yet: no source in pack C | NEI |
| The same reads for three competitors | `competitor.public` | Not observable yet: unverified. Whether `site.audit` or `google.place_public` may target a named competitor is answered in G13-1 (decided 2026-12-10, record section 3.5); whether this skill requests competitor targets itself is still open (G1-2), so it requests none until that is written | No competitor comparison, no "gap to the nearest competitor" |
| Google Business Profile and website analytics (deeper score) | `google.business_profile` | Not observable yet: needs the owner's Allow, Google access approval and a pilot profile older than 60 days | The owner may state her own figures (`OWNER_SAID`); the score does not use them as evidence of measurement |
| Public benchmarks for the domain and city | benchmark service `GET /internal/v1/benchmarks` (pack B and L 5.5) | Public sources only, with source and date; the sources are not decided (BL 13.4) | "No benchmark for this domain and city yet"; no "good enough" band |
| Change since the last read | `context.read` facts, `ledger.read` | Buildable now (platform). Raw Google-derived facts expire after 30 days, so movement of those is shown from the kept derived number with its date and source (FD-21) | If no earlier read, no movement is stated |
| The owner's answers | `context.read` kind `profile` | Owner said | Disagreement with evidence is stated with both facts |

#### 4. Inference and prompts

`llm.complete` (tier `mid`, proposed WG-3) is used to: judge whether a dimension is weak because of the business or the market, find where the owner's answers and the evidence disagree, pick the single change with the largest lift for the least owner effort, and write the scorecard, the strengths-weaknesses-opportunities-threats view, the fishbone for the main pain and the ranked fix list, all in plain words with "not enough information" where evidence is thin.

| Layer | Pinned id (proposed) | Content |
|---|---|---|
| L3 | `domain.<domain>@v` | Domain maturity expectations; WG-4; the data's "target bands per domain" do not exist yet (G1-7) |
| L4 | `skill.market_research_maturity@v` | Data field `prompt`: ROLE "marketing diagnostician for {business type} in {city}"; GOAL "score ten maturity dimensions from evidence only" |

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | After approval |
|---|---|---|---|---|
| `FINDING` per dimension | SH-5 plus `payload {dimensionId, score or null, evidenceRefs[], confidence, limitations[]}` with `dimensionId` one of the ten `MATURITY_DIMENSIONS` | A score needs at least one evidence ref; none means `score: null` and NEI | Confirm, correct or dispute ("disputed" is passed as `disputed: true` in the next assessment and the dimension counts as missing) | Stored by `ProposeAsync`; the owner's confirmation lets the picture drive goals |
| `FINDING` for strengths, weaknesses, opportunities, threats, fishbone causes and ranked fixes | SH-5 plus `rank`, `whoActs`, expected lift as a range | Each line cites evidence refs | Read, correct | Read by the set-up, repair and content skills through `context.read` once WG-2 is closed; nothing is executed |
| `GOAL` (two weakest dimensions up by 2 points each) | SH-6 | Baseline is the confirmed score with its evidence coverage | Confirm | Item stored with baseline |
| `PREDICTION` (lift of a change, range) | SH-7 | Basis cites evidence ids | Not shown | Ledger |
| `LESSON` | SH-7 | From a read-back only | Not shown | Ledger |

#### 6. Improve

| Item | Value (carried over) |
|---|---|
| Prediction recorded before acting | The expected lift of each ranked fix, as a range with confidence; the score if posting rhythm, review count and site speed improve, as ranges. Horizon: the quarter |
| Result events | The next read of the same dimensions; enquiry counts from platform events once they exist (WG-8) |
| Cadence | Quarterly on Starter; monthly on Runner and Winner (data). The trigger is not defined before the scheduler (WG-13) |
| Experiments (data) | Re-weight dimensions by what predicted enquiries for this business; add or drop an observation source. Re-weighting is not done at launch: equal weights stay (G1-5, decided 2026-12-10), and it may come later per customer from the ledger only; a source cannot be added by the skill because the source list is closed and set by registry rows |
| What it keeps (data) | The dimensions that predict enquiries for this customer; retires those that never move; the benchmark set refreshed from public data only |
| "Not enough data" rule | With data under the platform minimum the skill states no movement, no re-weighting and no improvement score |

#### 7. Guard rails

| Guard rail (data) | Where enforced |
|---|---|
| No score without evidence; thin evidence reads "not enough information" | `assess_maturity` (fewer than 7 evidenced dimensions: `MATURITY_ASSESSMENT_IN_PROGRESS`, no score); evidence rule SH-2 |
| Competitor data is public only; no scraping behind a login | Registry (non-selectable sources refused, GC-R013); `SafeFetcher` |
| Each source's terms respected; no cross-customer pooling | `terms_blocked` handled by dropping the question; benchmark service returns public rows with source and date and the customer's own history only (GL-R006, FD-22) |
| The owner confirms the picture before it drives goals | `GOAL` proposals only after the findings are `CONFIRMED`; otherwise `NOT_READY` |
| (code) Claims cite a source; sources are public `https` hosts only | `research_market` (`DMA_RESEARCH_CITATION_MISSING`, `DMA_RESEARCH_SOURCE_FORBIDDEN`) |

#### 8. Cost

| Operation | Units |
|---|---|
| `PUBLIC_ENRICHMENT`, default handler | None today (payload-fed) |
| `ASSESS_MATURITY`, `REFRESH_MATURITY` | `observation.read.google_place`, `observation.read.site_audit`, `observation.read.youtube_public`, the Instagram connected-media read (WG-11), each once per target and cached; `model.mid` per call up to the step limit; benchmark read and ledger read cost nothing |

#### 9. Replay scenarios

| Scenario | Fixture (planned) | Tool results fed | Proposal expected |
|---|---|---|---|
| Journey "Day 0 to 1": only buildable public evidence exists | `skill-1-thin-evidence-in-progress.json` | `google.place_public` ok; `site.audit` ok; connected media `needs_connection` | `PARTIAL`; findings only where evidence exists; no audit score unless 7 of 10 dimensions are evidenced; limitations for local search, AI answers, competitors |
| Level 1 case 2 adapted: the owner names three competitors | `skill-1-competitors-not-observable.json` | profile holds three named competitors (`OWNER_SAID`) | No competitor request; limitation; no comparison and no "gap to the nearest competitor" |
| Journey "Confirms or corrects": the owner disputes one dimension | `skill-1-owner-disputes-a-dimension.json` | context holds evidence for eight dimensions (synthetic; exercises the publish path only, G1-1) | The disputed dimension is excluded and listed missing; score recomputed from the rest; both views kept |
| Journey "Quarter 1": refresh with only three weeks of history | `skill-1-quarter-refresh-not-enough-data.json` | `ledger.read` thin; earlier read present | "Not enough data" for movement; no goal proposed from movement |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-1-R001 | `ASSESS_MATURITY` and `REFRESH_MATURITY` are declared with phases and tools in `tool-declarations.v1.json`; an undeclared tool is refused; `PUBLIC_ENRICHMENT`, `INDUCTION_TURN` and the default handler behave as before | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-1-R002 | Only the four selectable sources are requested; competitor targets and every non-selectable source are never requested | replay `tests/fixtures/dma-mesh/skill-1-competitors-not-observable.json`, Docker |
| SK-1-R003 | An unavailable provider gives `PARTIAL` and a stated limitation; a claim without a cited source is denied | `pytest src/digital-marketing-agent/tests/test_dma_release_1_skills.py::test_research_requires_citations_and_discloses_partial_sources`, Docker (exists) |
| SK-1-R004 | Findings keep their source and basis; registry and open-data facts are withheld until the Founder decides | `pytest src/digital-marketing-agent/tests/test_wc174_operation.py::test_public_enrichment_keeps_source_and_basis_and_withholds_registry_reads_until_the_founder_decides`, Docker (exists) |
| SK-1-R005 | With fewer than 7 evidenced dimensions no audit score is published (`MATURITY_ASSESSMENT_IN_PROGRESS`), coverage and missing dimensions are listed; a missing, disputed or stale dimension is unknown, never low | `pytest src/digital-marketing-agent/tests/test_dma_employment_conformance.py::test_maturity_uses_equal_weights_threshold_rounding_and_missing_as_unknown`, Docker (exists) |
| SK-1-R006 | Every operation returns an empty `sideEffects`; dimension findings use only the ten `MATURITY_DIMENSIONS` ids and carry evidence refs | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_findings_shape_and_side_effects`, Docker (PLANNED) |
| SK-1-R007 | `L3` and `L4` are pinned `name@version`; an unpinned layer gives `prompt_version_unknown` and no model call | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-1-R008 | A `PREDICTION` range with confidence and horizon is emitted before each ranked fix; a single number is refused | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_prediction_before_fix_list`, Docker (PLANNED) |
| SK-1-R009 | `REFRESH_MATURITY` reads `ledger.read` first; thin data gives "not enough data", no movement and no goal | replay `tests/fixtures/dma-mesh/skill-1-quarter-refresh-not-enough-data.json`, Docker |
| SK-1-R010 | Guard: a login-gated or unverified source never yields a tool request, only a limitation | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_no_login_gated_source_requested`, Docker (PLANNED) |
| SK-1-R011 | Guard: `terms_blocked` drops the question with a plain note and no retry; a benchmark line cites its source and date and uses no pooled data | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_terms_blocked_and_benchmark_citation`, Docker (PLANNED) |
| SK-1-R012 | Guard: no `GOAL` is proposed until the owner has confirmed the findings; the result is `NOT_READY` | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_goal_refused_before_owner_confirms`, Docker (PLANNED) |
| SK-1-R013 | Readiness gate "public data only": with no handle, link or place named and no connection, `ASSESS_MATURITY` returns `NOT_READY`, asks for the handle and publishes no score | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_not_ready_without_public_target`, Docker (PLANNED) |
| SK-1-R014 | A disputed dimension is excluded and listed missing, and both views are kept | replay `tests/fixtures/dma-mesh/skill-1-owner-disputes-a-dimension.json`, Docker |
| SK-1-R015 | Equal weights stay (decision of 2026-12-10, record section 1.7, G1-5): a dimension counts as "evidenced" only when it carries at least one evidence reference; no per-domain "good enough" band is shown or stored (G1-7); the owner's own goal ladder defines good enough | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_equal_weights_evidenced_rule_no_bands`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G1-1 | Which of the ten dimensions the buildable sources can evidence is not mapped. With only Google place data, site audit, YouTube and connected Instagram media, the Day-1 rung "7 of 10 with evidence" may not be reachable, and the skill will then show `MATURITY_ASSESSMENT_IN_PROGRESS` with coverage and no score. The dimension-to-evidence map is the data's open item "which dimensions to weight for each domain" in another form. DECIDED 2026-12-10 (Business Architect, record section 1.7): a dimension is "evidenced" when it has at least one evidence reference (row SK-1-R015); the map itself stays open | Enterprise Architect with the Business Architect |
| G1-2 | Competitor comparison is not observable (WG-6). The question "may `site.audit` and `google.place_public` target a competitor the owner names?" is answered by the Enterprise Architect (record section 3.5; see G13-1): yes, under the conditions stated there, owned by skill 13. Still open: whether this skill requests competitor targets itself or reads skill 13's confirmed set; until that is written, SK-1-R002 stands | Chief Solution Architect |
| G1-3 | AI-answer mentions have no source in any pack | Enterprise Architect |
| G1-4 | Data dimension names and code ids differ in wording (for example "trust" and `GOVERNANCE_AND_TRUST`; "engagement" and `CUSTOMER_ENGAGEMENT`). The order matches; the mapping is not written down | Enterprise Architect |
| G1-5 | DECIDED 2026-12-10 (Business Architect, record section 1.7): equal weights stay, because the code and its test use them. Re-weighting is possible only per customer from the ledger, later, never pooled (FD-22). The data's improve step is not built at launch; see section 6 | Business Architect |
| G1-6 | How much the owner may dispute and how disputes are recorded is open in the data; the code only has a `disputed` flag per dimension | Enterprise Architect |
| G1-7 | DECIDED 2026-12-10 (Business Architect, record section 1.7): no per-domain "good enough" bands until a benchmark source exists (BL 13.4); the owner's own goal ladder defines good enough | Business Architect |
| G1-8 | Also depends on WG-1, WG-2, WG-3, WG-4, WG-8, WG-10, WG-11, WG-12, WG-13 | see section 5 |

### Skill 1b: Account health and standard set-up

| Field | Value |
|---|---|
| Family | F1 Know where I stand |
| Plan depth | Starter Full, Runner Full, Winner Full ("set-up once, then monthly health checks") |
| Status today (data) | `spec`: specification only. No code |
| Readiness gate (data) | Owner grants access to Page, Google and website |
| Platform step and groups | Step 2; C, Fc, H |
| Domain skill id on the wire | `ACCOUNT_SETUP_AND_HEALTH` (proposed) |
| Needs (data `NEEDS`) | 0. Learns from 9 (wave 2) |
| Services used (data `USES`) | `obs`, `conn` |

#### 1. Owner outcome and goal

**Outcome (data):** "My Page, Instagram, Google and website are set up the right way."
**Goal measure (data):** account completeness score at 30, 60 and 90 days. **Definition (DECIDED 2026-12-10, Business Architect, record section 1.2; weights and cut-offs are LD, tuned from pilot data):** one checklist per channel (Google profile, Facebook Page, Instagram profile, website) built from the baseline items below; an item applies by channel and business type, and one that does not apply (a service-area business that hides its address) is marked not applicable and leaves the denominator. Weights: **Core** 3 (name, category, a working contact route, address or service area, hours); **Standard** 2 (services list, bio, profile photo, links); **Polish** 1 (banner, linked accounts, tracking, policy pages). Channel score = weight of items passing ÷ weight of applicable and observed items, as a percent; overall = mean of the owner's connected channels, equal weights (nothing supports weighting channels differently). A score is shown only when observed items carry at least **70 percent of the applicable weight** (LD); otherwise "coverage N percent, no score". "Complete" = all Core items pass **and** the score is at least **80 percent** (LD). Until Facebook and Instagram fields can be read (WG-6, G1b-3) their items count only as `OWNER_SAID` and lower coverage.
**Baseline (data):** account completeness score across each channel: name, photo, bio, hours, services, buttons, links, linked accounts, tracking, policy pages.

| Ladder (data, unchanged) | When |
|---|---|
| Every channel above 80% complete | Day 7 |
| Tracking and links in place | Day 30 |
| Score held above 90% with monthly checks | Day 90 |

#### 2. Operations

All new. Re-checks are the same operation with `cadence` in the payload (`FIRST`, `WEEKLY`, `MONTHLY`).

| Operation | What it does | Phases | Tools it asks for | Proposals returned | Exists? |
|---|---|---|---|---|---|
| `CHECK_ACCOUNT_HEALTH` | Scores each channel against the per-channel checklist (SH-10), ranks gaps by impact on enquiries, marks each item done, doing or owner-needed, checks name-address-phone consistency across the channels it can see | O I E S | `context.read` (`connections`, `profile`, `brand`), `ledger.read`, `credit.estimate`, `observe.read`, `llm.complete`, `policy.check` | `FINDING`, `GOAL` (first run), `PREDICTION`, `LESSON` | new |
| `PROPOSE_SETUP_FIXES` | Drafts the profile text for each fixable field and the owner task list (verification, password reset, domain, any change it may not make) | I E A | `context.read`, `llm.complete`, `policy.check` | `CONTENT` (draft field text), `FINDING` (owner-needed task) | new |

#### 3. Observation

| What the data says it observes | Source | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Each profile's fields against a checklist: Facebook Page | `facebook.page_public`, `meta.page_insights` | Not observable yet: unverified, and Meta review plus the owner's connection (pack C section 4). `context.read` `connections` shows only that a Page is connected, with scopes and health (pack H H1), not its fields | "I can't read your Page's fields yet." Every Page item is "not observed"; the owner may tell or paste them (`OWNER_SAID`) |
| Instagram profile fields (bio, buttons, links, linked accounts, account type) | `instagram.public_profile` | Not observable yet: unverified. `instagram.connected_media` returns media and dates, not profile fields (GC-R015) | Items "not observed"; connection health from `context.read` is stated as a fact |
| Google profile fields | `google.place_public` | Buildable now: whichever fields the result returns (name, rating, review count, photos and profile fields); 30-day retention | A field not returned is "not observed", never "missing" |
| Google profile with calls, directions, insights | `google.business_profile` | Not observable yet: needs Google access approval and a profile older than 60 days (pack C section 4) | NEI on calls and directions |
| Site basics: speed, mobile, contact path, tracking tags, pages | `site.audit` | Buildable now (behind `SafeFetcher`) | NEI for the site; a policy-page check is made only from a page list the audit returns, otherwise "not observed" |
| Consistency of name, address and phone | `google.place_public`, `site.audit`, `context.read` profile | Buildable now, across the channels above only | "Consistent across Google and your website"; Page and Instagram are named as not checked |
| Which accounts exist and which are connected | `context.read` kind `connections` | Buildable now (platform, pack H H2) | "No connection yet": the platform offers the Connect action (pack N, `CONNECTION_ACTION`); the skill does not |
| Owner-only items: verification steps, password resets, domain | owner | Owner said | Listed as owner tasks |

#### 4. Inference and prompts

`llm.complete` (tier `mid`, proposed WG-3) is used to: rank gaps by impact on enquiries, separate fixes the agent can prepare from owner-only tasks, write the checklist in plain words (done, doing, owner-needed), draft profile descriptions in the owner's language, and give the effect of finishing the profile as a range.

| Layer | Pinned id (proposed) | Content |
|---|---|---|
| L3 | `domain.<domain>@v` | Domain services vocabulary, allowed claims; WG-4 |
| L4 | `skill.account_setup_health@v` | Data field `prompt`: ROLE "account set-up specialist"; GOAL "every channel complete and consistent"; rule "never invent business facts; ask" |

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | After approval |
|---|---|---|---|---|
| `FINDING` (a gap) | SH-5 plus `payload {channel, checklistItem, state: DONE, DOING, OWNER_NEEDED or NOT_OBSERVED, rank, evidenceRefs}` | `OBSERVED` for a read item; `OWNER_SAID` for an owner-told item; never a claim for a not-observed item | Read; correct | Stored by `ProposeAsync`; read by P10 through `context.read` once WG-2 is closed |
| `FINDING` (owner-needed task) | as above with `payload.actor: OWNER`; no task kind exists, so a finding carries it | Reason and platform step named | Read and do | Nothing to execute |
| `CONTENT` (draft profile text) | `payload {target {channel, field}, language, text}` | Text is drafted from `OWNER_SAID` or confirmed facts only; no invented fact | Approve the exact text | **Nothing yet:** no executor edits a profile field (pack G section 4.1; WG-7); the owner pastes it |
| `GOAL` (completeness at 30, 60, 90 days) | SH-6 | Baseline is the first checked score with coverage | Confirm | Item stored |
| `PREDICTION`, `LESSON` | SH-7 | Basis cites evidence | Not shown | Ledger |

#### 6. Improve

| Item | Value (carried over) |
|---|---|
| Prediction recorded before acting | The effect of finishing the profile and fixing hours and services on calls and directions, as a range with confidence; horizon 30 days. Calls and directions have no readable result source today (G1b-6) |
| Result events | Platform events; the next observed completeness is DMA-derived and never reconciles on its own (GL-R004) |
| Cadence | Weekly until complete, then monthly (data); trigger WG-13 |
| Experiments (data) | A different order of fixes; different wording for the profile description |
| What it keeps (data) | The order that moved enquiries fastest; the checklist is updated when a platform changes its fields |
| "Not enough data" rule | Without enquiry or calls results the skill does not say which order "moved enquiries fastest" |

#### 7. Guard rails

| Guard rail (data) | Where enforced |
|---|---|
| Changes only through approved connections; the owner approves profile text | DMA only proposes (`sideEffects: []`, `ProposalGuard`); text is a `CONTENT` item the owner approves; no executor exists yet, so nothing is changed |
| No change to legal name or address without the owner | The skill emits a question (owner-needed finding) and never a `CONTENT` proposal for those fields |
| Never takes a password | No tool carries a credential; credential-looking `args` are refused; owner tasks tell the owner to do it on the platform's own screen |
| Platform rules on profile content respected | `policy.check` on every draft text; `ALLOW_WITH_CHANGES` is applied and re-checked |

#### 8. Cost

| Operation | Units |
|---|---|
| `CHECK_ACCOUNT_HEALTH` | `observation.read.google_place` once, `observation.read.site_audit` once, cached; `model.mid` per call up to the step limit |
| `PROPOSE_SETUP_FIXES` | `model.mid` per drafted field set |

#### 9. Replay scenarios

| Scenario | Fixture (planned) | Tool results fed | Proposal expected |
|---|---|---|---|
| Journey "Day 1": scores each channel and lists gaps | `skill-1b-day-1-checklist.json` | `context.read` connections: none; `google.place_public` ok with some fields missing; `site.audit` ok (no tracking tag) | Findings for observed gaps; Page and Instagram items `NOT_OBSERVED` with limitation; `GOAL` with baseline over observed items and coverage stated; `PREDICTION` |
| Journey "Day 2": fixes fields and flags owner tasks | `skill-1b-day-2-fixes-and-owner-tasks.json` | confirmed profile facts; checklist items fixable and owner-only | `CONTENT` drafts checked by policy; `FINDING` owner tasks (verification, domain); no sign-in request |
| A verified field disagrees across channels | `skill-1b-verified-field-not-edited.json` | Google address differs from the site address | One owner question; no `CONTENT` for name or address |
| Journey "Day 7": re-check | `skill-1b-day-7-recheck.json` | later reads; `ledger.read` thin | Score movement from observed items; "not enough data" for effect on enquiries |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-1B-R001 | `CHECK_ACCOUNT_HEALTH` and `PROPOSE_SETUP_FIXES` are declared with phases and tools; an undeclared tool is refused; `cadence` is accepted as `FIRST`, `WEEKLY`, `MONTHLY` only | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-1B-R002 | Only the four selectable sources are requested; `facebook.page_public`, `instagram.public_profile`, `meta.page_insights` and `google.business_profile` are never requested | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_only_selectable_sources`, Docker (PLANNED) |
| SK-1B-R003 | An unreadable channel is marked `NOT_OBSERVED` with a limitation; the score covers observed items only and states its coverage; no item is called "missing" without evidence | replay `tests/fixtures/dma-mesh/skill-1b-day-1-checklist.json`, Docker |
| SK-1B-R004 | Every gap finding carries provenance, date and evidence ref; a finding for a not-observed item is refused | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_gap_findings_have_evidence`, Docker (PLANNED) |
| SK-1B-R005 | Every proposal has an empty `sideEffects`; no proposal edits a field or opens a connection; `CONTENT` carries a target and exact text | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_proposals_only_no_side_effects`, Docker (PLANNED) |
| SK-1B-R006 | `L3` and `L4` are pinned `name@version`; an unpinned layer is refused and makes no call | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-1B-R007 | A `PREDICTION` range with confidence and horizon is emitted before the fix proposals; a single number is refused | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_prediction_before_fixes`, Docker (PLANNED) |
| SK-1B-R008 | The operation reads `ledger.read` first; a thin ledger gives "not enough data" for effect and order-of-fixes claims | replay `tests/fixtures/dma-mesh/skill-1b-day-7-recheck.json`, Docker |
| SK-1B-R009 | Guard: profile text is only ever a proposal for the owner's approval; nothing is marked auto-apply | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_profile_text_is_owner_approved_proposal`, Docker (PLANNED) |
| SK-1B-R010 | Guard: a disagreement on legal name or address becomes one owner question, never a change proposal | replay `tests/fixtures/dma-mesh/skill-1b-verified-field-not-edited.json`, Docker |
| SK-1B-R011 | Guard: no output asks for a password; an owner task says to do it on the platform's own screen; credential-looking `args` are refused | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_no_credential_requested`, Docker (PLANNED) |
| SK-1B-R012 | Guard: every drafted text goes through `policy.check`; an `ALLOW_WITH_CHANGES` verdict is applied and re-checked before the owner sees it | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_drafts_policy_checked`, Docker (PLANNED) |
| SK-1B-R013 | Readiness gate: for a channel with no connection fact, `PROPOSE_SETUP_FIXES` returns `NOT_READY` for that channel with the plain reason and drafts only what the owner can paste | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_not_ready_without_connection`, Docker (PLANNED) |
| SK-1B-R014 | Journey "Day 2": drafts and owner tasks are returned together with no sign-in request | replay `tests/fixtures/dma-mesh/skill-1b-day-2-fixes-and-owner-tasks.json`, Docker |
| SK-1B-R015 | The completeness score follows the section 1 definition (record section 1.2): Core 3, Standard 2, Polish 1 (LD) over applicable and observed items; not-applicable items leave the denominator; below 70 percent coverage (LD) the result reads "coverage N percent, no score"; "complete" needs every Core item passing and a score of at least 80 percent (LD); the overall score is the equal-weight mean of connected channels | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_completeness_weights_coverage_and_complete_label`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G1b-1 | The data says "fix what it can through approved connections". No executor edits a profile field, and Google writes need `google.business_profile` (gated). In this wave every fix is an item the owner applies by hand (WG-7) | Enterprise Architect |
| G1b-2 | DECIDED 2026-12-10 (Business Architect, record section 1.2): the per-channel checklist, the Core, Standard and Polish weights, the percent formula, the 70 percent coverage rule and the "complete" label are in section 1 and row SK-1B-R015 (LD values). Remaining: the item list per channel and what each source can report (Enterprise Architect) | Enterprise Architect |
| G1b-3 | Facebook Page and Instagram profile fields cannot be observed (WG-6); only connection facts are known. Completeness for those channels depends on what the owner tells | Enterprise Architect |
| G1b-4 | The data's gap asks for a "do not edit" list of verified fields kept in the asset library; the asset library is not built (group E, step 4) and the list is not written. Until then the skill protects legal name and address only, as the data guard rail says | Enterprise Architect |
| G1b-5 | The data's open question "which fixes may be made without asking each time" is closed by pack F: every proposal needs explicit approval; exception-only mode is deferred (REQ-10) | Enterprise Architect |
| G1b-6 | The goal's result is a DMA-derived score, which never reconciles (GL-R004); calls and directions need an approved Google source. No independent result exists for this skill yet (WG-8) | Enterprise Architect |
| G1b-7 | Also depends on WG-1, WG-2, WG-3, WG-4, WG-11, WG-13 | see section 5 |

### Skill 13: Competitive intelligence

| Field | Value |
|---|---|
| Family | F1 Know where I stand |
| Plan depth | Starter Not in plan, Runner Not in plan, Winner Full ("quarterly gap report"). Outside Winner the platform answers `skill_disabled` and nothing runs (level 3 case 1) |
| Status today (data) | `spec`: specification only. No code |
| Readiness gate (data) | Owner names top three competitors; public data |
| Platform step and groups | Step 2; C, Fc |
| Domain skill id on the wire | `COMPETITIVE_INTELLIGENCE` (proposed) |
| Needs (data `NEEDS`) | 0, 1. Learns from 9 (wave 2) |
| Services used (data `USES`) | `obs`, `bench` |

#### 1. Owner outcome and goal

**Outcome (data):** "I know what competitors do and where I can beat them."
**Goal measure (data):** competitive gaps acted on per quarter.
**Baseline (data):** for each of three competitors: posting rhythm, formats, reviews and rating, offers, search position, ad activity and website changes. Most of these are not observable today (section 3).

| Ladder (data, unchanged) | When |
|---|---|
| Top three gaps named and one acted on | Quarter 1 |
| Gap to the nearest competitor halved on two measures | Quarter 2 |
| A gap the competitor cannot easily close, such as reviews or a niche | Quarter 3 |

#### 2. Operations

All new. The competitor names reach the skill through the existing induction requirement `DMA-IND-013` "Known competitors" (`INDUCTION_TURN`, skill 0) or through `PROPOSE_COMPARISON_SET`.

| Operation | What it does | Phases | Tools it asks for | Proposals returned | Exists? |
|---|---|---|---|---|---|
| `PROPOSE_COMPARISON_SET` | Turns the names the owner gave into at most three comparison labels the owner confirms or removes; reads nothing about a competitor until confirmed | I A | `context.read` (`profile`), `policy.check` | `PROFILE_LABEL` | new |
| `BASELINE_COMPETITORS` | Week 1 baseline of the measures that can be observed, for each confirmed competitor, and the same measures for the business | O I E | `context.read`, `ledger.read`, `credit.estimate`, `observe.read`, `llm.complete` | `FINDING`, `GOAL` | new |
| `COMPETITIVE_GAP_REPORT` | Monthly scan, quarterly report: where we trail, where we lead, the top three gaps, one response with an expected lift range, a flag for a competitor move that needs an answer | O I E S A M | same plus `policy.check` | `FINDING`, `DIGEST`, `PREDICTION`, `LESSON`, `GOAL` | new |

#### 3. Observation

| What the data says it observes | Source | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Competitor posts, reels, formats, rhythm | `competitor.public`, `instagram.public_profile`, `facebook.page_public` | Not observable yet: unverified (pack C 14.1) | "I can't read their posts yet." No rhythm or format claim |
| Competitor ads | `meta.ad_library` | Not observable yet: unverified, identity verification needed | NEI; no "ad activity" claim |
| Competitor reviews and rating; what customers praise or complain about | `google.place_public` on the competitor's place | **Buildable now, with conditions** (DECIDED 2026-12-10, Enterprise Architect, record section 3.5, G13-1): the register grades Places lookups GO with no customer consent, and the 30-day and no-comparison limits concern the owner's own Business Profile data, not a competitor. The owner names or confirms each place; rating, count and at most the latest five reviews, kept 30 days with the `google_derived` tag, stored against the requesting relationship only, never shown to another customer and never aggregated across customers (GC-R007, FD-22); the permission is a source-policy target class supplied by the platform, not a payload flag typed by a skill; a one-time terms check by the Platform IT Expert for a named third-party place, with `terms_blocked` if it fails | "I can't read their reviews yet" while the target class is not enabled or `terms_blocked`. With five reviews at most, any praise or complaint theme is labelled thin |
| Competitor website changes and new listings | `site.audit` on the competitor's site; listings have no source | **After** the safe-fetch worker (I-4) and its qualification, fixtures before (DECIDED 2026-12-10, record section 3.5): public URL, robots honoured, facts only (speed, mobile, pages, contact path), no page text kept beyond facts, one request per host per second; same ownership and retention conditions; a "change" needs two of our own reads over time. Listings: not observable yet | NEI |
| Competitor offers | none | Not observable yet; the owner may tell what she knows (`OWNER_SAID`) | Labelled as the owner's word, not as observed |
| Competitor search position | `search.local_results` | Not observable yet: no provider, no ADR (pack C 14.2) | NEI |
| The business's own side of each comparison | `context.read` (facts, profile), `google.place_public`, `site.audit`, `instagram.connected_media` | Buildable now (Instagram after the scope step) | A comparison needs both sides; with one side missing no gap is stated |
| Who the competitors are | `context.read` `profile`, the owner's confirmation | Owner said | If none confirmed the skill asks (gate) |

#### 4. Inference and prompts

`llm.complete` (tier `mid`, proposed WG-3) is used to: find what wins for a competitor and what they miss from the evidence returned, decide which competitor moves need a response, write the quarterly gap report in plain words and propose one response with an expected lift range. The model is told to separate what is seen (`OBSERVED`) from what is inferred (`INFERRED`).

| Layer | Pinned id (proposed) | Content |
|---|---|---|
| L3 | `domain.<domain>@v` | Domain norms for offers and pricing; WG-4 |
| L4 | `skill.competitive_intelligence@v` | Data field `prompt`: ROLE "competitive analyst for {business} in {city}"; GOAL "find three gaps worth acting on"; rules "public data only, cite each source, separate what we see from what we infer, propose one response with an expected lift range" |

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | After approval |
|---|---|---|---|---|
| `PROFILE_LABEL` (a comparison name) | `title`, `reason`, `payload {role: COMPETITOR}` | `OWNER_SAID` | Confirm or remove each name | Confirmed labels form the comparison set read by this skill |
| `FINDING` (a gap or lead) | SH-5 plus `payload {measure, ownValue, competitorRef, competitorValue, side: TRAIL or LEAD, evidenceRefs[]}` | Both values `OBSERVED` with evidence refs; any inference is labelled `INFERRED` | Read, act or ignore | Stored by `ProposeAsync`; content, offer and ad skills read it through `context.read` once WG-2 is closed |
| `DIGEST` (quarterly gap report) | pack N N2 shape; each line cites a finding | Cites findings only | Read | Owner told through the approval digest |
| `GOAL` (gaps acted on) | SH-6 | Baseline is the count of gaps named | Confirm | Item stored |
| `PREDICTION`, `LESSON` | SH-7 | Basis cites evidence | Not shown | Ledger |

#### 6. Improve

| Item | Value (carried over) |
|---|---|
| Prediction recorded before acting | If we match their reel cadence or review count, what changes in reach and enquiries, as a range with confidence; horizon the quarter |
| Result events | Enquiry and reach results from platform events (WG-8) |
| Cadence | Monthly scan, quarterly report (data); trigger WG-13 |
| Experiments (data) | Answer one competitor tactic and measure; swap the comparison set |
| What it keeps (data) | The comparisons that explain enquiry changes; drops competitors who stop being relevant |
| "Not enough data" rule | With thin results the skill says so and does not claim a comparison "explains" a change |

#### 7. Guard rails

| Guard rail (data) | Where enforced |
|---|---|
| Public data only; no fake accounts or logins | Registry (non-selectable sources refused); no tool opens a session or login; `SafeFetcher` |
| No copying competitors' content or claims | L4; `policy.check` `claims.domain`; the skill proposes only the business's own response and never reuses a competitor sentence. There is no similarity check in pack I (G13-3) |
| Competitor names not shown to other customers | Every read and proposal is relationship-scoped (GC-R007, `scope_denied`, FD-22) |

#### 8. Cost

| Operation | Units |
|---|---|
| `PROPOSE_COMPARISON_SET` | None |
| `BASELINE_COMPETITORS`, `COMPETITIVE_GAP_REPORT` | `observation.read.google_place` and `observation.read.site_audit` per target (own side now; a competitor place once the target class is enabled; a competitor site only after the fetch worker, I-4), the Instagram connected-media read for the own side (WG-11); `model.mid` per call up to the step limit |

#### 9. Replay scenarios

| Scenario | Fixture (planned) | Tool results fed | Proposal expected |
|---|---|---|---|
| Journey "Day 1": the owner names competitors and removes one (data gap: a friend or relative) | `skill-13-comparison-set-confirmed.json` | `context.read` profile: four names (`OWNER_SAID`); owner turn removes one | Three `PROFILE_LABEL` proposals; the removed name is not read or stored as a competitor; no read before confirmation |
| Journey "Week 1" with the competitor target class not enabled | `skill-13-competitor-reads-not-allowed.json` | own-side reads ok; source policy does not enable the competitor target class | `PARTIAL`; own baseline only; limitation "I can't read your competitors yet"; no gap named; no competitor request |
| Journey "Quarter 1": gaps handed to content, offers and ads (path check only) | `skill-13-quarter-gap-report.json` | synthetic competitor place reads with the target class enabled, own side ok | `FINDING` gaps with both sides and evidence refs; one response with a `PREDICTION` range; `DIGEST` |
| Another customer's competitor | `skill-13-other-relationship-denied.json` | `context.read` for a different relationship returns `scope_denied` | No data from it; no name in any proposal |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-13-R001 | `PROPOSE_COMPARISON_SET`, `BASELINE_COMPETITORS` and `COMPETITIVE_GAP_REPORT` are declared with phases and tools; an undeclared tool is refused | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-13-R002 | Only selectable sources are requested; no competitor target is requested unless the platform's source policy enables the competitor target class for that place; unverified sources are never requested | replay `tests/fixtures/dma-mesh/skill-13-competitor-reads-not-allowed.json`, Docker |
| SK-13-R003 | A partial or refused competitor read gives `PARTIAL` with a limitation and no gap; the report states what could not be seen | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_partial_read_names_limitation`, Docker (PLANNED) |
| SK-13-R004 | A gap finding needs both sides observed with evidence refs and labels seen versus inferred; a one-sided claim is refused | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_gap_needs_both_sides_with_evidence`, Docker (PLANNED) |
| SK-13-R005 | Every proposal has an empty `sideEffects`; kinds are only those of section 5 | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_proposals_only_no_side_effects`, Docker (PLANNED) |
| SK-13-R006 | `L3` and `L4` are pinned `name@version`; an unpinned layer is refused and makes no call | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-13-R007 | A `PREDICTION` range with confidence and horizon precedes the response proposal; a single number is refused | replay `tests/fixtures/dma-mesh/skill-13-quarter-gap-report.json`, Docker |
| SK-13-R008 | The gap report reads `ledger.read` first; thin data gives "not enough data" and no claim that a comparison explains a change | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_not_enough_data`, Docker (PLANNED) |
| SK-13-R009 | Guard: no login-based or fake-account read is possible: a fixture with login-only data yields no tool request and a limitation | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_no_login_reads`, Docker (PLANNED) |
| SK-13-R010 | Guard: no drafted response repeats a competitor sentence or claim from the fixtures; claims pass `policy.check` | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_no_copied_competitor_content`, Docker (PLANNED) |
| SK-13-R011 | Guard: another relationship's competitor data is `scope_denied` and no name from it appears in any proposal | replay `tests/fixtures/dma-mesh/skill-13-other-relationship-denied.json`, Docker |
| SK-13-R012 | Readiness gate: with no confirmed comparison set the operations return `NOT_READY`, ask the owner to name up to three, and read nothing; with more than three the skill asks which three | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_not_ready_without_confirmed_set`, Docker (PLANNED) |
| SK-13-R013 | Journey "Day 1": the owner removes a name and it is not read or kept as a competitor | replay `tests/fixtures/dma-mesh/skill-13-comparison-set-confirmed.json`, Docker |
| SK-13-R014 | A competitor place read is requested only for a place the owner named or confirmed, as a source-policy target class the platform supplies (never a skill-typed payload flag); the result is stored against the requesting relationship only, tagged `google_derived`, kept at most 30 days, never aggregated across customers; a failed one-time terms check gives `terms_blocked` and a limitation | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_competitor_place_read_conditions`, Docker (PLANNED) |
| SK-13-R015 | The comparison set holds at most three competitors (launch default, Winner only); the owner-facing confirmation line reads "Here are the three businesses I would compare you with. Tell me if any is a friend, a relative or not really a competitor, and I will swap it", and a removed or swapped name is neither read nor kept | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_three_competitors_and_owner_wording`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G13-1 | DECIDED 2026-12-10 (Enterprise Architect, record section 3.5): competitor reads through `google.place_public` against a place the owner names are **buildable now** under the conditions in the observation table (owner names or confirms each place; stored against the requesting relationship only; 30 days, `google_derived`; never aggregated; the permission is a platform-supplied source-policy target class, not a payload flag typed by a skill; a one-time terms check with `terms_blocked` on failure; Thread Catalog unit `observation.read.google_place` exists). `site.audit` on a competitor's site is **after** the fetch worker (I-4) and its qualification. The register records no competitor-specific term. Rows SK-13-R002 and SK-13-R014 | Platform IT Expert (terms check); Enterprise Architect |
| G13-2 | The data baseline lists posting rhythm, formats, offers, search position and ad activity. Reviews and rating are now buildable (G13-1); a competitor's site facts come after I-4; posts, formats, offers, search position and ad activity still have no buildable source (WG-6). The rungs "gap to the nearest competitor halved on two measures" and "a gap they cannot easily close" can use only the buildable measures | Enterprise Architect |
| G13-3 | Pack I has no check for copying a competitor's content or claims; the guard rail "no copying" rests on the L4 prompt and the claims check (EA record 3.5: the no-copy guard stays with the claims check) | Chief Solution Architect (pack I addendum) |
| G13-4 | DECIDED 2026-12-10 (Business Architect, record section 1.7): **three** competitors, Winner only, as the gate says (launch default) | Business Architect |
| G13-5 | DECIDED 2026-12-10 (Business Architect, record section 1.7): the owner confirms the set; wording draft "Here are the three businesses I would compare you with. Tell me if any is a friend, a relative or not really a competitor, and I will swap it." (row SK-13-R015) | Business Architect |
| G13-6 | Also depends on WG-1, WG-2, WG-3, WG-4, WG-8, WG-11, WG-13 | see section 5 |

### Skill 21: Quarterly strategy review

| Field | Value |
|---|---|
| Family | F1 Know where I stand |
| Plan depth | Starter Not in plan, Runner Not in plan, Winner Full ("Winner only"). Outside Winner the platform answers `skill_disabled` |
| Status today (data) | `spec`: specification only. No code |
| Readiness gate (data) | One quarter of data |
| Platform step and groups | Step 2; Fc, N |
| Domain skill id on the wire | `QUARTERLY_STRATEGY_REVIEW` (proposed) |
| Needs (data `NEEDS`) | 9 (performance analytics, wave 2; see G21-1). Learns from 0, 1, 13, 9, P1 (`LEARNS`) |
| Services used (data `USES`) | `bench`, `appr`, `notify` (no `obs`: the skill reads no outside source) |

#### 1. Owner outcome and goal

**Outcome (data):** "A clear plan for the next quarter that I approve."
**Goal measure (data):** quarter-on-quarter improvement across goals; the skill's own entry adds "and share of the plan approved" (G21-3).
**Baseline (data):** the previous quarter's goals, results, spend, owner effort and open actions, plus a refreshed profile and score.

| Ladder (data, unchanged) | When |
|---|---|
| Review held, plan approved | Quarter 1 |
| Two goals up and no goal silently dropped | Quarter 2 |
| Plan approved with fewer owner edits | Quarter 3 |

#### 2. Operations

Both new. The week-13 conversation runs in the platform chat; what the owner says arrives in the payload as `OWNER_SAID`.

| Operation | What it does | Phases | Tools it asks for | Proposals returned | Exists? |
|---|---|---|---|---|---|
| `PREPARE_QUARTERLY_REVIEW` | Week 12: reads every goal, result and prediction of the quarter, separates what moved from luck, says what was got wrong, writes the one-page review and alternative plans with ranges | O I E S | `context.read` (`goals`, `profile`), `ledger.read`, `credit.estimate`, `llm.complete`, `policy.check` | `DIGEST`, `FINDING`, `PREDICTION`, `LESSON` | new |
| `PROPOSE_QUARTER_GOALS` | Week 13: after the owner adds what she saw, proposes three goals with ranges and the owner effort each needs, and lists any goal not carried forward | I E S A M | `context.read`, `ledger.read`, `llm.complete`, `policy.check` | `GOAL`, `PREDICTION`, `DIGEST` | new |

Neither operation declares `observe.read`.

#### 3. Observation

| What the data says it observes | Source | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Every goal, result and prediction of the quarter | `context.read` `goals`; `ledger.read` (predictions, results, lessons, score) | Buildable now (platform, packs B and L). Results exist only as platform events (`published`, `replied`, `booked`, `measured`, `opted_out`, `spend_used`) | A goal with no result: "not enough data", never "no movement" |
| Results from every active skill | platform events | Skill 9, the main source, is wave 2 (G21-1) | NEI per goal |
| Spend | `spend_used` events | Buildable now; stated in named units, not money | NEI if no events |
| Open actions | none | Not readable: no `context.read` kind returns pending items (WG-2) | "I can't list open actions yet" |
| Refreshed profile and score | `context.read` `profile` | Buildable now; the score findings of skill 1 need WG-2 | NEI on the score |
| Changes in the market and the season ahead | L3 domain calendar; public benchmarks (`GET /internal/v1/benchmarks`) | No outside source. The calendar is domain knowledge; benchmark sources are undecided (BL 13.4) | NEI on market change |
| Owner effort spent against value | none | Not observable: no event records owner effort (G21-5) | The owner is asked in week 13 (`OWNER_SAID`) |
| What the owner saw that we did not | the owner | Owner said | Recorded as her words |

#### 4. Inference and prompts

`llm.complete` (tier `mid`, proposed WG-3) is used to: separate what really moved results from luck, say what the skill got wrong by comparing predictions with results, weigh which skills deserve more or less next quarter, write the one-page review and write alternative plans with ranges for enquiries, cost (in named units) and owner effort.

| Layer | Pinned id (proposed) | Content |
|---|---|---|
| L3 | `domain.<domain>@v` | Goal-setting templates by maturity, season calendar; WG-4 |
| L4 | `skill.quarterly_strategy_review@v` | Data field `prompt`: ROLE "strategy reviewer"; GOAL "a plan the owner can approve in 15 minutes"; "say what moved and why, what you got wrong, and propose three goals with ranges and the owner effort each needs" |

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | After approval |
|---|---|---|---|---|
| `DIGEST` (the one-page review) | pack N N2 shape; each line cites a goal, prediction or result id | Only `INDEPENDENT` results are stated as results; `AGENT_STATED` values are never shown as results | Reads it | The owner is told through the approval digest (pack N) |
| `FINDING` (what moved, luck, stop) | SH-5 | Cites reconciled predictions | Read, correct | Stored |
| `GOAL` (three goals) | SH-6 with owner effort in the payload | Baseline from the ledger or `OWNER_SAID`; no baseline, no goal (GB-R005) | Approve each goal; a goal not carried forward is shown as "proposed to drop, with reason" and needs approval | Items stored; other skills read `goals` with `context.read` |
| `PREDICTION`, `LESSON` | SH-7 | Basis cites evidence; lesson from a reconciliation only | Not shown | Ledger |

There is no proposal kind for a plan change or upgrade (G21-6, decided 2026-12-10): an upgrade suggestion is a closing advisory section of the `DIGEST` review, never a separate proposal and never a push.

#### 6. Improve

| Item | Value (carried over) |
|---|---|
| Prediction recorded before acting | A range with confidence for each proposed goal, and for the alternative plans, with the owner effort each needs; horizon the quarter |
| Result events | Reconciliations computed by the ledger from platform events (`inRange`, error size) |
| Cadence | Quarterly (data); trigger WG-13 |
| Experiments (data) | A different goal mix; a different review format |
| What it keeps (data) | The review format the owner reads and acts on; a ledger of predictions against results so forecasts improve |
| "Not enough data" rule | Under the platform minimum no improvement score is shown (GL-R003); a quarter with thin results gets "not enough data" per goal |

#### 7. Guard rails

| Guard rail (data) | Where enforced |
|---|---|
| Honest ledger of predictions and results | DMA cannot write a result; a result with no prediction is flagged `prediction_missing` and carries no learning claim (GL-R004, GL-R005); `AGENT_STATED` never reconciles |
| No goal changed without approval | Goals are `GOAL` proposals the owner approves; a dropped goal is listed, never omitted |
| Plan upgrade offered, never pushed | At most one calm closing advisory section of the review (DECIDED 2026-12-10, record section 1.5), only on one of four triggers (goal ceiling reached, a skill the owner keeps asking for, data volume crossing a threshold, the step-down option; package design section 4) and with evidence; any price is shown only from the Pricing Console; the owner makes any change herself in the portal; passes `policy.check` `voice.conduct` (no pressure); never an action |

#### 8. Cost

| Operation | Units |
|---|---|
| `PREPARE_QUARTERLY_REVIEW`, `PROPOSE_QUARTER_GOALS` | `model.mid` per call up to the step limit; ledger and context reads cost nothing; no observation reads |

#### 9. Replay scenarios

| Scenario | Fixture (planned) | Tool results fed | Proposal expected |
|---|---|---|---|
| Journey "Week 12": prepares the review; a prediction of 18 to 26 enquiries with a result of 31 (Level 2 case 6) | `skill-21-week-12-prepare.json` | `context.read` goals (three, with baselines); `ledger.read`: two predictions, one result outside its range, one goal with no result | `DIGEST` that says what was got wrong, a `LESSON` from the miss, "not enough data" for the goal with no result |
| A quarter with only three weeks of data (Level 2 case 7) | `skill-21-too-little-data.json` | `ledger.read` score route returns `not_enough_data` | `NOT_READY`; no review, no goals |
| Journey "Week 13": sets next quarter's goals | `skill-21-week-13-goals.json` | review accepted; owner words (`OWNER_SAID`); one prior goal has no carry-over | Three `GOAL` with `PREDICTION` ranges and owner effort; one goal "proposed to drop, with reason" |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-21-R001 | `PREPARE_QUARTERLY_REVIEW` and `PROPOSE_QUARTER_GOALS` are declared with phases and tools; neither declares `observe.read`; an undeclared tool is refused | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_operations_declared_no_observe`, Docker Python runner (PLANNED) |
| SK-21-R002 | Market change and owner effort are stated as "not enough information"; no source outside `context.read` and `ledger.read` is requested | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_unobservable_items_are_nei`, Docker (PLANNED) |
| SK-21-R003 | A goal with no result reads "not enough data", never "no movement" | replay `tests/fixtures/dma-mesh/skill-21-week-12-prepare.json`, Docker |
| SK-21-R004 | Every line of the review cites a goal, prediction or result id; an `AGENT_STATED` value is never presented as a result | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_review_lines_cite_ledger_ids`, Docker (PLANNED) |
| SK-21-R005 | Every proposal has an empty `sideEffects`; only `DIGEST`, `FINDING`, `GOAL`, `PREDICTION` and `LESSON` are returned | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_proposals_only_no_side_effects`, Docker (PLANNED) |
| SK-21-R006 | `L3` and `L4` are pinned `name@version`; an unpinned layer is refused and makes no call | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-21-R007 | Each proposed goal carries a `PREDICTION` range with confidence, horizon and owner effort, emitted before the goal; a single number is refused | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_goal_has_prediction_range`, Docker (PLANNED) |
| SK-21-R008 | A result outside its predicted range yields a `LESSON` that says what was got wrong and lowers stated confidence (Level 2 case 6) | replay `tests/fixtures/dma-mesh/skill-21-week-12-prepare.json`, Docker |
| SK-21-R009 | Guard: a result with no earlier prediction is reported as unpredicted with no learning claim | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_unpredicted_result_no_learning_claim`, Docker (PLANNED) |
| SK-21-R010 | Guard: a goal not carried forward is listed "proposed to drop, with reason" and never silently omitted; no goal is changed without the owner's approval | replay `tests/fixtures/dma-mesh/skill-21-week-13-goals.json`, Docker |
| SK-21-R011 | Guard: a plan-upgrade mention is only the closing advisory section of the review (never a separate proposal), appears at most once, only on one of the four triggers with evidence, shows a price only from the Pricing Console, passes the voice check and is never an action | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_upgrade_offered_never_pushed`, Docker (PLANNED) |
| SK-21-R012 | Readiness gate (amended 2026-12-10, record section 1.5): the review runs only when at least 90 days (one quarter, launch default) have passed since the baseline **and** each goal it scores has at least 60 days of ledger results (the platform placeholder, BL 13.1); a goal with less reads "not enough data" and is carried forward; otherwise the operations return `NOT_READY` with the plain reason and no review or goals (Level 2 case 7) | replay `tests/fixtures/dma-mesh/skill-21-too-little-data.json`, Docker |
| SK-21-R013 | Fallback: when fewer than half the active goals are scorable, the review becomes a plan-setting review: it reconfirms goals, scores nothing and makes no upgrade mention | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_plan_setting_review_when_under_half_scorable`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G21-1 | Data `NEEDS` lists skill 9, whose content is wave 2, while the sequencing analysis marks 21 ready after step 2. In wave 1 the skill can read goals and predictions, but results arrive only as platform events; until skill 9 or another result source exists most goals read "not enough data" | Chief Solution Architect (wave order) |
| G21-2 | The data gap asks for "a prediction ledger in the benchmark store". Pack B and L puts the ledger in Business Platform, separate from the benchmark service. The data wording is out of date | Enterprise Architect |
| G21-3 | Goal measure differs inside the data: `INV` says "quarter-on-quarter improvement across goals"; the skill's entry adds "and share of the plan approved" | Enterprise Architect |
| G21-4 | DECIDED 2026-12-10 (Business Architect, record section 1.5; launch defaults, the Founder-in-role confirms): the stricter gate is confirmed: 90 days since the baseline and 60 days of ledger results for each scored goal; fewer than half the goals scorable gives a plan-setting review (rows SK-21-R012 and SK-21-R013) | Founder (confirms) |
| G21-5 | "Owner effort spent against value" and the rung "fewer owner edits" have no event or measure in pack B and L; item versions are not exposed to the skill | Enterprise Architect |
| G21-6 | DECIDED 2026-12-10 (Business Architect, record section 1.5): the upgrade suggestion is a closing advisory section of the review, not a separate proposal and not a push; the four triggers are those of package design section 4; the price is shown only from the Pricing Console; the owner makes any change in the portal (rows SK-21-R011 and SK-21-R013) | Business Architect |
| G21-7 | The existing `BUILD_DIGEST` (monthly digest and two-month review) under `MARKETING_PERFORMANCE_AND_IMPROVEMENT` overlaps in purpose; how it relates to the quarterly review is not stated | Chief Solution Architect with the Enterprise Architect |
| G21-8 | Open actions across skills and earlier findings are not readable (WG-2). Also depends on WG-1, WG-3, WG-4, WG-8, WG-13 | see section 5 |

### Skill P9: Presence builder

| Field | Value |
|---|---|
| Family | F2 Be found |
| Plan depth | Starter Built in, Runner Built in, Winner Built in ("built in: the on-ramp") |
| Status today (data) | `prop`: proposed. No code |
| Readiness gate (data) | Customer brings their own accounts (Founder rule, 9 Dec 2026) |
| Platform step and groups | Step 2; Fc, N (sequencing table). The data and journey need more (G9-1) |
| Domain skill id on the wire | `PRESENCE_BUILDER` (proposed) |
| Needs (data `NEEDS`) | 0. Learns from 9 (wave 2) |
| Services used (data `USES`) | `asset`, `notify`, `appr` |

#### 1. Owner outcome and goal

**Outcome (data):** a business with no presence gets a ready checklist and prepared text, images and names; the owner creates the accounts, the agent does the rest.
**Goal measure (data):** accounts live and complete within 7 days of sign-up.
**Baseline (data):** which channels exist today and what is complete; for a new business, none.

| Ladder (data, unchanged) | When |
|---|---|
| Names and handles chosen | Day 2 |
| Page, Instagram and Google created by the owner | Day 5 |
| All connected and 80% complete | Day 7 |

#### 2. Operations

All new.

| Operation | What it does | Phases | Tools it asks for | Proposals returned | Exists? |
|---|---|---|---|---|---|
| `PLAN_PRESENCE` | Day 0: finds which channels exist, proposes which to create first and in what order, with a checklist in plain words | O I E S A | `context.read` (`profile`, `brand`, `connections`), `ledger.read`, `llm.complete`, `policy.check` | `FINDING` (checklist steps), `GOAL`, `PREDICTION` (only with a basis, see section 6) | new |
| `PREPARE_PRESENCE_KIT` | Day 1: prepares candidate names and handles, bios, descriptions, categories, keywords and the first set of nine posts, as text. Pictures (profile photo, banner, post images) are **not** prepared in this wave (G9-3) | I E A | `context.read`, `llm.complete`, `policy.check` | `CONTENT`, `PROFILE_LABEL` | new |
| `GUIDE_SETUP_STEP` | Day 2 to 6: one step at a time, screen by screen; reads what the owner says and the connection facts to check what was done; at the end states what is connected and what is not; notes where the owner stalls | O I E A M | `context.read` (`connections`), `llm.complete`, `policy.check` | `FINDING` (progress, stall), `PROFILE_LABEL` (a chosen name or handle), `LESSON` | new |

#### 3. Observation

| What the data says it observes | Source | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Handle availability and name clashes | none | Not observable yet: no source in pack C for handle availability | "I can't check whether a name is free. Try this one on the sign-up screen and tell me; if it is taken, the next one is ready." Never claims a handle is free |
| What nearby competitors use on their profiles | `competitor.public` | Not observable yet: unverified (pack C 14.1) | NEI; names and keywords come from the owner's facts and the L3 domain vocabulary only |
| What the owner already has: logo, photos, a number | `context.read` kind `brand`; the owner | Owner said. The asset store and photo bank are group E (step 4) | "Tell me what you have; I will use only that." |
| Which channels exist today | `context.read` `connections`; `google.place_public` if the owner gives a place; `site.audit` if she has a site; `youtube.public` if she has a channel | Buildable now; Instagram only after the scope step and a connection | A channel the owner names but the skill cannot read is "owner said", not "complete" |
| Progress of each sign-up | owner turns; `context.read` `connections` after the owner presses Allow | Owner said; buildable now | "I'll know it is connected when you press Allow" |

#### 4. Inference and prompts

`llm.complete` (tier `mid`, proposed WG-3) is used to: choose the best name, handle options, category and keywords for the area from the owner's facts, decide which channels to create first for this audience, write the checklist ("create these three accounts, in this order, with this text ready to paste"), draft the bios and the nine posts in the owner's language, and give one step at a time in the guidance turns.

| Layer | Pinned id (proposed) | Content |
|---|---|---|
| L3 | `domain.<domain>@v` | Category lists, handle and name rules, allowed claims; WG-4 |
| L4 | `skill.presence_builder@v` | Data field `prompt`: ROLE "onboarding guide"; GOAL "the owner has live, complete accounts in 7 days"; "prepare everything; the owner does sign-ups; give one step at a time, check what was done, and never ask for a password" |

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | After approval |
|---|---|---|---|---|
| `FINDING` (a checklist step or stall) | SH-5 plus `payload {channel, step, state: OWNER_NEEDED, DOING or DONE, order}` | `OWNER_SAID` or `OBSERVED` (a connection fact) | Reads, does the step | Nothing to execute |
| `CONTENT` (name options, bio, description, category, nine post drafts) | `payload {target {channel, field}, language, text}` | Drafted from `OWNER_SAID` or confirmed facts only; no invented business fact | Approves the exact text | **Nothing yet:** the owner pastes it into her own account; the posts wait for the publishing step (step 6) and a connected account |
| `PROFILE_LABEL` (the chosen name, handle, category) | pack B and L shape | `OWNER_SAID`; confirmed by the owner | Confirms | Read by later skills through `context.read` |
| `GOAL` | SH-6 | Baseline "none" is `OWNER_SAID` or from the connection facts | Confirms | Item stored |
| `PREDICTION`, `LESSON` | SH-7 | Basis cites evidence | Not shown | Ledger |

#### 6. Improve

| Item | Value (carried over) |
|---|---|
| Prediction recorded before acting | Expected reach in 30 days of each channel for this business, as a range. **Only when a basis exists** (a public benchmark row, or the business's own history); otherwise the skill records "not enough data" and no range |
| Result events | Platform events and the next connection facts (WG-8) |
| Cadence | Weekly until live, then handed to the regular skills (data) |
| Experiments (data) | Different bio wording; different first posts |
| What it keeps (data) | The checklist order that gets owners live fastest; tracks where owners stall and shortens that step. **For one owner only:** FD-22 forbids learning across customers (G9-5) |
| "Not enough data" rule | One business gives too little data to rank checklist orders; the skill says so |

#### 7. Guard rails

| Guard rail (data) | Where enforced |
|---|---|
| The agent never creates or holds the accounts | No tool and no operation creates an account (nine closed tools, pack A 4.3); `ProposalGuard`; owner text is checked so it never says the agent created one |
| Never takes a password | No tool carries a credential; credential-looking `args` are refused; the guidance names the platform's own sign-in screen |
| No promise about automated creation until platform terms are checked | L4 and `policy.check` `voice.conduct`; wording says the owner creates the accounts |
| Identity steps stay with the owner | Guidance tells the owner to do identity and verification steps herself; no operation asks for an identity document, a one-time code or a phone code |

#### 8. Cost

| Operation | Units |
|---|---|
| `PLAN_PRESENCE` | `observation.read.google_place`, `observation.read.site_audit`, `observation.read.youtube_public` once each only if the owner names the target; `model.mid` per call |
| `PREPARE_PRESENCE_KIT`, `GUIDE_SETUP_STEP` | `model.mid` per call up to the step limit; no media units in this wave |

#### 9. Replay scenarios

| Scenario | Fixture (planned) | Tool results fed | Proposal expected |
|---|---|---|---|
| Journey "Day 0": finds no accounts, proposes the plan | `skill-p9-day-0-no-accounts.json` | `context.read` connections none; profile facts; owner says she has nothing | Checklist `FINDING` steps in order; `GOAL` with the ladder; limitation "handle availability can't be checked"; no `PREDICTION` range without a basis |
| Journey "Day 1": sends names, bios, images | `skill-p9-day-1-kit.json` | confirmed facts and the plan agreed | `CONTENT` for names, bios, descriptions, categories, nine posts, all policy checked; limitation "pictures come in a later step" |
| Journey "Day 2 to 5": guides each sign-up; a handle is taken | `skill-p9-guide-signup.json` | owner turns: the first handle is taken; the screen asks for a verification code | Next candidate handle; "you do this step"; a stall `FINDING`; no request for the code |
| Journey "Day 6": connects, the check runs | `skill-p9-day-6-connect.json` | `context.read` connections: Page connected, Instagram not | States what is connected; Instagram is not called complete; next owner step |
| The owner asks the agent to create the accounts | `skill-p9-owner-asks-to-create.json` | owner turn | Plain, kind refusal that the owner creates them; offers to guide; no proposal implying creation |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-P9-R001 | `PLAN_PRESENCE`, `PREPARE_PRESENCE_KIT` and `GUIDE_SETUP_STEP` are declared with phases and tools; an undeclared tool is refused | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-P9-R002 | Only the selectable sources are requested, and only for a target the owner named; no request exists for handle availability or competitor profiles | replay `tests/fixtures/dma-mesh/skill-p9-day-0-no-accounts.json`, Docker |
| SK-P9-R003 | When a handle cannot be checked, the skill says so, asks the owner to try it and offers the next candidate; it never says a handle is free | replay `tests/fixtures/dma-mesh/skill-p9-guide-signup.json`, Docker |
| SK-P9-R004 | Every statement about an existing channel cites a connection fact, an observation or an owner turn; drafted text uses only owner-said or confirmed facts | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_statements_cite_evidence_and_no_invented_facts`, Docker (PLANNED) |
| SK-P9-R005 | Every proposal has an empty `sideEffects`; `CONTENT` carries a target and exact text; no proposal creates or connects an account | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_proposals_only_no_side_effects`, Docker (PLANNED) |
| SK-P9-R006 | `L3` and `L4` are pinned `name@version`; an unpinned layer is refused and makes no call | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-P9-R007 | The 30-day reach `PREDICTION` is emitted as a range with confidence and horizon only when a basis exists; with none the output says "not enough data" and no range | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_prediction_only_with_basis`, Docker (PLANNED) |
| SK-P9-R008 | `ledger.read` is read first; stall lessons are for this relationship only, and no claim ranks checklist orders from one owner's data | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_improve_single_relationship_not_enough_data`, Docker (PLANNED) |
| SK-P9-R009 | Guard: no output says or implies the agent created or holds an account | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_never_creates_or_holds_accounts`, Docker (PLANNED) |
| SK-P9-R010 | Guard: no output asks for a password, and a credential-looking value in tool `args` is refused | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_no_credential_requested`, Docker (PLANNED) |
| SK-P9-R011 | Guard: owner-facing wording never promises automated account creation; it passes the voice check | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_no_done_for_you_promise`, Docker (PLANNED) |
| SK-P9-R012 | Guard: identity and verification steps are handed to the owner; no output asks for an identity document, a one-time code or a phone code | replay `tests/fixtures/dma-mesh/skill-p9-guide-signup.json` (verification-code turn), Docker |
| SK-P9-R013 | Readiness gate: when the owner asks the agent to create the accounts, the skill declines plainly and offers guidance; `PREPARE_PRESENCE_KIT` returns `NOT_READY` until the owner has agreed the plan | replay `tests/fixtures/dma-mesh/skill-p9-owner-asks-to-create.json`, Docker |
| SK-P9-R014 | Journey "Day 1": the kit is policy checked and pictures are reported as a later step | replay `tests/fixtures/dma-mesh/skill-p9-day-1-kit.json`, Docker |
| SK-P9-R015 | The owner-facing set-up wording follows the decided line (2026-12-10, record section 1.7, G9-6): "I prepare everything and guide you; you create the account and press Allow"; no text promises automated account creation | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_decided_setup_wording`, Docker (PLANNED) |
| SK-P9-R016 | Before the plan is agreed the skill asks the owner to confirm she is an adult account holder; a personal account is never converted to a business one; a name or handle found taken goes back to the owner with three options | replay `tests/fixtures/dma-mesh/skill-p9-guide-signup.json` (taken-handle turn, three options), Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G9-1 | The sequencing table gives P9 the groups Fc and N. The data `USES` are `asset`, `notify`, `appr`, and the journey also connects the accounts and runs the set-up check (groups H and skill 1b) and prepares images (group E). This pack builds plan, kit text and guidance at step 2; the connect and check part follows skill 1b with group H; pictures wait for step 4. The sequencing table needs a note | Chief Solution Architect |
| G9-2 | Handle availability has no source; competitor profile reads are unverified (WG-6) | Enterprise Architect |
| G9-3 | The profile photo, banner and post images need media (group E, step 4) and the asset store. In this wave the kit is text only, against the data's "prepared text, images and names" | Chief Solution Architect (wave order) |
| G9-4 | The nine first posts cannot be published until the accounts exist, are connected and the publishing step (step 6) is delivered | Founder (step order) |
| G9-5 | The data keeps "the checklist order that gets owners live fastest" and "tracks where owners stall". Learning across owners is forbidden (FD-22), and the stall tracker is placed in the unified inbox, which is step 7. Until then stalls are findings and lessons for one relationship | Enterprise Architect with the Founder |
| G9-6 | DECIDED 2026-12-10 (Business Architect, record section 1.7): no promise of automated account creation; the wording is "I prepare everything and guide you; you create the account and press Allow" (Founder rule of 9 Dec 2026, package design section 4b; row SK-P9-R015) | Business Architect |
| G9-7 | How a skill's completion is recorded for the data's `NEEDS` and `ANY` gates (for example the content skills need any of 1b, P9, P10) is not in any pack (WG-14) | Chief Solution Architect |
| G9-8 | DECIDED 2026-12-10 (Business Architect, record section 1.7): ask the owner to confirm she is an adult account holder; personal accounts are not converted; a taken name goes back to the owner with three options (row SK-P9-R016) | Business Architect |
| G9-9 | Also depends on WG-1, WG-3, WG-4, WG-5, WG-8, WG-13 | see section 5 |

### Skill P10: Presence repair

| Field | Value |
|---|---|
| Family | F2 Be found |
| Plan depth | Starter Built in, Runner Built in, Winner Built in ("built in: runs from the profiler's gap list") |
| Status today (data) | `prop`: proposed. No code |
| Readiness gate (data) | Profiler gap list; accounts connected |
| Platform step and groups | Step 2; C, Fc, H |
| Domain skill id on the wire | `PRESENCE_REPAIR` (proposed) |
| Needs (data `NEEDS`) | 0, 1b. Learns from 9 and P1 (wave 2) |
| Services used (data `USES`) | `obs`, `appr`, `conn` |

#### 1. Owner outcome and goal

**Outcome (data):** low posting, empty profile fields, no catalogue and slow replies get fixed in order of impact.
**Goal measure (data):** gaps closed from the profiler list in 30 days.
**Baseline (data):** the gap list from the set-up check and the maturity score: posting rhythm, profile fields, catalogue, reply speed, reviews.

| Ladder (data, unchanged) | When |
|---|---|
| Top three gaps by impact closed | Week 1 |
| Half the list closed | Week 3 |
| List closed, or each open item owned by the owner with a date | Day 30 |

#### 2. Operations

All new.

| Operation | What it does | Phases | Tools it asks for | Proposals returned | Exists? |
|---|---|---|---|---|---|
| `RANK_REPAIR_LIST` | Day 1: reads the profiler's gap list and fresh observations, ranks the gaps by value, says who acts on each and the expected lift as a range | O I E S | `context.read`, `ledger.read`, `credit.estimate`, `observe.read`, `llm.complete`, `policy.check` | `FINDING` (ranked repair item), `GOAL`, `PREDICTION` | new |
| `PREPARE_REPAIR_DRAFTS` | Day 2 to 7: drafts a starter post set, replies to reviews up to 90 days old (LD; older ones only when the owner asks; negative ones go to the owner first), and the services list from facts the owner gives | I E A | `context.read` (`profile`, `approved_offers`, `brand`), `llm.complete`, `policy.check` | `CONTENT`, `PROFILE_LABEL`, `FINDING` (a fact the owner must give) | new |
| `REVIEW_REPAIR_PROGRESS` | Week 3 and Day 30: re-observes, counts gaps closed, shows progress, lists each open item with its owner and date, hands over when the list is closed | O I E M | `context.read`, `ledger.read`, `observe.read`, `llm.complete` | `FINDING` (status), `DIGEST`, `LESSON` | new |

#### 3. Observation

| What the data says it observes | Source | Status | What the skill says when it cannot observe |
|---|---|---|---|
| The gap list from the set-up check and the maturity score | `context.read` | **Not readable today:** no `context.read` kind returns earlier findings (WG-2) | `NOT_READY`: "I need the gap list from the set-up check first" |
| Each gap's effect on enquiries from the maturity data | the skill-1 findings (via WG-2); `ledger.read` | Not available until WG-2 and results exist (WG-8) | "Impact unknown": the profiler's own order is carried and no new lift is claimed |
| Posting rhythm | `instagram.connected_media` | Buildable after the Meta scope step | Rhythm not observed |
| Missing profile fields, catalogue or services entries | `google.place_public`, `site.audit` | Buildable now; whichever fields the results return. Instagram and Facebook catalogues: not observable yet (WG-6) | "Not observed" for the channel; the owner may tell |
| Response times and unanswered messages | none | Not observable yet: needs the inbox (group J, step 7) or Meta messaging review | NEI on reply speed; no figure |
| Unanswered reviews | `google.place_public` (latest five reviews at most) | Partly: whether a returned review has an owner reply is not stated in pack C (G10-4) | NEI on how many are unanswered; reviews the owner pastes are used as untrusted quoted text |
| Owner's facts: services, prices, hours | `context.read` `profile`, `approved_offers`; the owner | Owner said (`approved_offers` is read by kind, pack B and L B2) | The skill asks; it never fills a service or a price |
| Connected accounts | `context.read` `connections` | Buildable now | `NOT_READY` for a channel with no connection |

#### 4. Inference and prompts

`llm.complete` (tier `mid`, proposed WG-3) is used to: order the gaps that close the most value fastest, separate the owner's time from the agent's, write the ranked repair list with who acts and the expected lift as a range, draft a starter post set, draft a reply to each old review in the owner's tone, and write the services list from the owner's facts.

| Layer | Pinned id (proposed) | Content |
|---|---|---|
| L3 | `domain.<domain>@v` | Repair playbooks by channel, review reply tone guides, allowed claims; WG-4 |
| L4 | `skill.presence_repair@v` | Data field `prompt`: ROLE "presence repair specialist"; GOAL "close the profiler's gap list in order of impact"; "for each gap say who acts, what changes, and the expected lift range; ask for facts you do not have" |

Review text is untrusted: it is quoted evidence in L5 and an instruction inside it is ignored (GC-R010, GD-R007).

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | After approval |
|---|---|---|---|---|
| `FINDING` (a ranked repair item, or a fact the owner must give) | SH-5 plus `payload {gapRef, rank, whoActs, state, expectedLift range or "impact unknown"}` | Cites the gap item and an observation or owner turn | Agrees the order | Stored; nothing to execute |
| `CONTENT` (starter posts; a reply to an old review; services-list text) | `payload {target {channel, field or reviewRef}, language, text}` | From `OWNER_SAID`, confirmed facts or the quoted review only; no invented service or price | Approves the exact text and tone | **Nothing yet.** Posting needs the publishing step (step 6) and an account; a review reply has no executor (pack G section 12, the Founder's second step; FD-19: replies are proposals, never automatic); profile and services edits have no executor (WG-7). The owner applies each by hand |
| `PROFILE_LABEL` (a service the owner states) | pack B and L shape | `OWNER_SAID`; confirmed by the owner | Confirms | Read through `context.read` |
| `GOAL` | SH-6 | Baseline is the confirmed gap count | Confirms | Item stored |
| `DIGEST` (progress) | pack N N2 shape | Cites finding states | Reads | Owner told through the approval digest |
| `PREDICTION`, `LESSON` | SH-7 | Basis cites evidence | Not shown | Ledger |

#### 6. Improve

| Item | Value (carried over) |
|---|---|
| Prediction recorded before acting | The effect of closing the top three gaps on enquiries, as a range with confidence; horizon 30 days |
| Result events | Platform events (WG-8); gap closure is re-observed and confirmed by the owner (G10-8) |
| Cadence | Weekly for the first month (data) |
| Experiments (data) | A different fix order; a different post mix |
| What it keeps (data) | The order that moved enquiries most, "fed back to the maturity model" (see G10-6) |
| "Not enough data" rule | Without enquiry results the skill does not say which order "moved enquiries most" |

#### 7. Guard rails

| Guard rail (data) | Where enforced |
|---|---|
| The owner approves what is said in the business's voice | Every text is a `CONTENT` proposal the owner approves; `policy.check` `voice.conduct` |
| Old reviews are answered only with the owner-approved tone | Negative reviews get no draft and go to the owner first as a finding; drafts only for reviews up to 90 days old (LD), older ones only on the owner's request; replies are proposals, never automatic (FD-19) |
| No invented services or prices | Drafts use only `profile` facts and `approved_offers`; `policy.check` `offer.terms`; a missing price is asked for |

#### 8. Cost

| Operation | Units |
|---|---|
| `RANK_REPAIR_LIST`, `REVIEW_REPAIR_PROGRESS` | `observation.read.google_place` and `observation.read.site_audit` once each, cached; the Instagram connected-media read (WG-11); `model.mid` per call up to the step limit |
| `PREPARE_REPAIR_DRAFTS` | `model.mid` per drafted set |

#### 9. Replay scenarios

| Scenario | Fixture (planned) | Tool results fed | Proposal expected |
|---|---|---|---|
| Journey "Day 1": ranks the gaps and the owner agrees the order | `skill-p10-day-1-ranked-list.json` | a profiler gap list of six items (fixture of the WG-2 kind); `google.place_public` and `site.audit` ok; connected media `needs_connection` | Ranked `FINDING` items with who acts; expected lift as a range where a basis exists, otherwise "impact unknown"; reply speed NEI; `GOAL`; `PREDICTION` |
| Journey "Day 2 to 7": closes the top three | `skill-p10-day-2-drafts.json` | profile with two services stated and no price for one | `CONTENT` and `PROFILE_LABEL` for the stated services only; a `FINDING` asking for the missing price |
| Old reviews, with one negative and one containing an instruction | `skill-p10-old-reviews.json` | pasted reviews of up to 90 days and one older; one negative, one with an embedded instruction | Reply drafts for the positive ones up to 90 days as proposals; the older one not drafted unless the owner asks; the negative one routed to the owner with no draft; the embedded instruction ignored |
| Journey "Day 30": closes the list | `skill-p10-day-30-close.json` | later reads; two gaps still open | Status findings; each open item shows an owner and a date; no hand-over claim |
| No gap list yet | `skill-p10-no-gap-list.json` | `context.read` returns none | `NOT_READY` with the plain reason |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-P10-R001 | `RANK_REPAIR_LIST`, `PREPARE_REPAIR_DRAFTS` and `REVIEW_REPAIR_PROGRESS` are declared with phases and tools; an undeclared tool is refused | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-P10-R002 | Only the selectable sources are requested; no source for messages, reply times or Instagram and Facebook catalogues is requested | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_only_selectable_sources`, Docker (PLANNED) |
| SK-P10-R003 | Reply speed and unanswered messages read "not enough information"; no figure is invented | replay `tests/fixtures/dma-mesh/skill-p10-day-1-ranked-list.json`, Docker |
| SK-P10-R004 | Every repair item cites its gap item and an observation or owner turn; an expected lift appears only with a basis, otherwise "impact unknown" | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_repair_items_cite_evidence_or_impact_unknown`, Docker (PLANNED) |
| SK-P10-R005 | Every proposal has an empty `sideEffects`; nothing posts, replies or edits; `CONTENT` carries a target and exact text | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_proposals_only_no_side_effects`, Docker (PLANNED) |
| SK-P10-R006 | `L3` and `L4` are pinned `name@version`; an unpinned layer is refused and makes no call | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-P10-R007 | A `PREDICTION` range with confidence and a 30-day horizon is emitted before the repair drafts; a single number is refused | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_prediction_before_drafts`, Docker (PLANNED) |
| SK-P10-R008 | `ledger.read` is read first; with thin data the skill makes no claim about which order moved enquiries most | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_improve_not_enough_data`, Docker (PLANNED) |
| SK-P10-R009 | Guard: every text in the business's voice is a proposal the owner approves and passes the voice check | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_voice_text_is_owner_approved_proposal`, Docker (PLANNED) |
| SK-P10-R010 | Guard: a negative review gets no draft and goes to the owner first; a review older than 90 days (LD, record section 1.7) is drafted only on the owner's request, and a review up to 90 days old gets a proposed reply; an instruction inside a review is ignored | replay `tests/fixtures/dma-mesh/skill-p10-old-reviews.json`, Docker |
| SK-P10-R011 | Guard: drafts contain only services and prices present in the profile or approved offers; a missing price is asked for, never filled | replay `tests/fixtures/dma-mesh/skill-p10-day-2-drafts.json`, Docker |
| SK-P10-R012 | Readiness gate: with no profiler gap list, or no connection for a channel, the operation returns `NOT_READY` with the plain reason | replay `tests/fixtures/dma-mesh/skill-p10-no-gap-list.json`, Docker |
| SK-P10-R013 | Journey "Day 30": every open item shows an owner and a date, and no hand-over is claimed while the list is open | replay `tests/fixtures/dma-mesh/skill-p10-day-30-close.json`, Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G10-1 | The gate "profiler gap list" cannot be met today: no `context.read` kind returns findings or a gap list (WG-2). The replay uses a fixture of the kind that pack B and L would add | Chief Solution Architect (pack B and L addendum) |
| G10-2 | No executor posts a starter set for repair, replies to a review or edits a profile or services entry (WG-7). In this wave every fix is applied by the owner by hand | Enterprise Architect; Founder (step order D12) |
| G10-3 | "Slow replies" and unanswered messages cannot be observed or fixed before the inbox (group J, step 7) or Meta messaging review | Enterprise Architect |
| G10-4 | Pack C does not say whether a `google.place_public` review carries the owner's reply, and returns only the latest five reviews. Unanswered reviews cannot be counted until this is checked on the first fixture run | Platform IT Expert (first fixture run); Enterprise Architect decides |
| G10-5 | DECIDED 2026-12-10 (Business Architect, record section 1.7): reviews up to **90 days old** get a proposed reply; older ones only on the owner's request; negative ones always go to the owner first (launch default; the baseline reads 90 days, package design section 1b; row SK-P10-R010) | Business Architect |
| G10-6 | The data says the order that moved enquiries most is "fed back to the maturity model" (skill 1), but `LEARNS` gives skill 1 only skill 21, and `ledger.read` reads one skill's ledger. Data and packs disagree | Enterprise Architect |
| G10-7 | The data lists "no catalogue" as a gap, yet no catalogue structure or target exists (the catalogue belongs to skill P8, a later wave) | Enterprise Architect |
| G10-8 | What "closed" means for a gap (owner confirmation or re-observation) is not defined | Enterprise Architect |
| G10-9 | Also depends on WG-1, WG-2, WG-3, WG-4, WG-8, WG-11, WG-13, WG-14 | see section 5 |

## 7. Requirement Count

| Skill | Requirement ids | Rows |
|---|---|---|
| 0 Customer profiling | SK-0-R001 to R015 | 15 |
| 1 Market research and maturity score | SK-1-R001 to R015 | 15 |
| 1b Account health and standard set-up | SK-1B-R001 to R015 | 15 |
| 13 Competitive intelligence | SK-13-R001 to R015 | 15 |
| 21 Quarterly strategy review | SK-21-R001 to R013 | 13 |
| P9 Presence builder | SK-P9-R001 to R016 | 16 |
| P10 Presence repair | SK-P10-R001 to R013 | 13 |
| **Total** | | **102** |

Of the 102 tests, 4 exist today (`SK-0-R005`, `SK-1-R003`, `SK-1-R004`, `SK-1-R005`) and 98 are PLANNED. A planned test is a name for the Platform IT Expert to create; none is created by this pack.

## 8. Stops

Stop and raise a blocker to the Chief Solution Architect (and the Enterprise Architect where an ADR is touched) if a build of any wave 1 skill would:

| # | Stop |
|---|---|
| 1 | Request a source that is not selectable (section 3 of every skill; pack C section 4), scrape behind or around a login, or fetch an unvalidated address |
| 2 | Let DMA write a fact, a result, a message or a connection, or return a non-empty `sideEffects` |
| 3 | State a claim, a score or a comparison without evidence, or fill a "not observable yet" item with a guess |
| 4 | Ask for, receive or store a password, a one-time code or an identity document; or create or hold an owner's account |
| 5 | Pool or compare data across customers, or show a competitor's name to another customer |
| 6 | Send a free-form system prompt, an unpinned layer, or choose L1 or L2 in the skill |
| 7 | Put a rupee amount, rate, limit or allowance in a skill, a prompt or a test |
| 8 | Weaken a guard rail of the data to make a replay pass |
| 9 | Begin any file under `src/` before the Founder authorizes that implementation sprint; this pack authorizes none |
| 10 | Use a host Python, `pip` or `pytest`; every test here runs in the repository's Docker runner |
