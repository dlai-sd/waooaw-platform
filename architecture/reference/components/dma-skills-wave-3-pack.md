# DMA Skills Wave 3 Pack: Plan, Offers And Add-Ons

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-skills-wave-3-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 |
| Status | **CANDIDATE.** Documentation only; authorizes no implementation |
| Reader | Platform IT Expert (INST-010), who builds each skill from its section without asking a question |
| Template and rules | [dma-skill-pack-template.md](dma-skill-pack-template.md) (section headings, the nine rules, requirement id `SK-<ID>-R###`) |
| Wave and step | [dma-mesh-sequencing-analysis-and-decision.md](dma-mesh-sequencing-analysis-and-decision.md) sections 5 to 9: wave 3 is "Plan, offers and add-ons", ready after platform step 2 (owner memory and loop); no outside party needed |
| Source of the skill facts | [skills-data.js](../../../strategy/dma-brainstorm/skills-data.js) (`INV`, `NEEDS`, `LEARNS`, `USES`, `INPUTS`, `UNITS`), `FULL` entries of TH and SP in [skills-full-b.js](../../../strategy/dma-brainstorm/skills-full-b.js), OFR in [skills-full-c.js](../../../strategy/dma-brainstorm/skills-full-c.js), 18 and 19 in [skills-full-d.js](../../../strategy/dma-brainstorm/skills-full-d.js); walkthroughs [content-studio](../../../strategy/dma-brainstorm/content-studio-walkthrough.html) (theme, script) and [campaign](../../../strategy/dma-brainstorm/campaign-walkthrough.html) (offer); contract pages [level 1](../../../strategy/dma-brainstorm/mesh-contracts-level-1.html), [level 2](../../../strategy/dma-brainstorm/mesh-contracts-level-2.html), [level 3](../../../strategy/dma-brainstorm/mesh-contracts-level-3.html) and [api-mesh-blueprint.html](../../../strategy/dma-brainstorm/api-mesh-blueprint.html). The data is the Enterprise Architect's; this pack carries it over |
| Mesh packs it stands on | [A](dma-group-a-skill-invocation-build-pack.md) (nine tools, loop), [C](dma-group-c-observation-build-pack.md) section 4 (the only buildable sources), [D](dma-group-d-inference-build-pack.md) (layers, tiers), [B and L](dma-group-bl-context-and-ledger-build-pack.md) (context, provenance, ledger), [F](dma-group-f-approvals-build-pack.md) (proposal to item, approval windows), [K](dma-group-k-scheduler-build-pack.md) (slots are proposals), [M](dma-group-m-credit-guard-build-pack.md) (cost units), [I](dma-group-i-consent-policy-build-pack.md) (policy checks), [H](dma-group-h-connections-build-pack.md) (connections), [decision record](dma-mesh-decision-record.md) (FD-5, FD-22), [MVP plan](dma-mesh-mvp-and-work-contract-plan.md) (tools of later groups answer `not_enabled`) |
| Existing code read | [adapter.py](../../../src/digital-marketing-agent/digital_marketing/adapter.py) (`OPERATIONS`), [operation.py](../../../src/digital-marketing-agent/digital_marketing/operation.py) (`build_plan_level`, `research_calendar_events`, `build_digest`, `GOAL_TEMPLATES`, `SENSITIVE_LAYERS`), [skills.py](../../../src/digital-marketing-agent/digital_marketing/skills.py) (`create_content_strategy`), [content.py](../../../src/digital-marketing-agent/digital_marketing/content.py) (`CustomerContentInput.approved_offer`), [operating_scale.py](../../../src/digital-marketing-agent/digital_marketing/operating_scale.py) (`LocationBinding`), [evaluation.py](../../../src/digital-marketing-agent/digital_marketing/evaluation.py) (`AGENCY_OPERATIONS`, `MULTI_LOCATION_MANAGEMENT` trial recipes), [employment.py](../../../src/digital-marketing-agent/digital_marketing/employment.py) (`STABLE_SKILLS`); Business Platform [AgentOperationModels.cs](../../../src/business-platform/Services/AgentOperation/AgentOperationModels.cs) (closed proposal vocabulary); [paid_demand.py](../../../src/digital-marketing-agent/digital_marketing/paid_demand.py) and [content_service.py](../../../src/digital-marketing-agent/digital_marketing/content_service.py) were read and hold nothing for these five skills |
| Not authorized by this pack | Any file under `src/`, any runnable code, any change to `ROADMAP.md`, a Class 1 document, an ADR or another pack. Building each skill needs its own Work Contract and the Founder's implementation authorization |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([EA](dma-mesh-ea-batch-3-2026-12-10.md) item 16; [BA](dma-mesh-ba-batch-2-2026-12-10.md) PC-9 and PC-19). ADR-069, ADR-070 and ADR-071 are PROPOSED, taken in the Founder's role, pending his confirmation; every BA score, threshold and window is a launch default (LD) the Founder-in-role confirms |

## 2. The Five Skills And Their Platform Step

Platform step, groups and gate class are from the sequencing analysis section 9. Groups are those beyond the always-on A, B, D, L, M. "Today" is the data's status word. Wire ids follow ADR-071 and Enterprise Architect record section 3.4 (PROPOSED, taken in the Founder's role, pending his confirmation): the stable id is the only wire id; catalogue codes (TH, SP, OFR, 18, 19) are labels in `catalogueCodes[]`, never on the wire. Of the five, only `MULTI_LOCATION_OPERATIONS` exists today (in the CDE manifest); the others are working names (proposed) and none exists in `OPERATIONS`, `_handle` or `STABLE_SKILLS`.

| Skill | Name | Family | Plan depth S/R/W | Step | Groups | Gate class | Today | Wire id |
|---|---|---|---|---|---|---|---|---|
| TH | Campaign and theme engine | F3 Stay visible | L/F/F | 2 | C, Fc | owner and public data | spec | `CAMPAIGN_THEME_ENGINE` (proposed) |
| SP | Screenplay and narration writer (**candidate**) | F3 | N/F/F | 2 | Fc | owner and public data | prop | `SCREENPLAY_AND_NARRATION` (proposed) |
| OFR | Offer and pricing advisor (**candidate**) | F4 Get enquiries | N/L/F | 2 | C, Fc | owner and public data | prop | `OFFER_AND_PRICING_ADVISOR` (proposed) |
| 18 | Agency operations | F8 Grow bigger | A/A/A | 2 | Fc, N | owner and public data | spec | `AGENCY_OPERATIONS` (proposed; also a trial recipe key in `evaluation.py`, a different namespace) |
| 19 | Multi-location management | F8 | A/A/A | 2 | Fc, H | owner and public data | spec | `MULTI_LOCATION_OPERATIONS` (exists in the CDE manifest; legacy alias `cde-v1/Skill 15`; the working name `MULTI_LOCATION_MANAGEMENT` is dropped and stays only the trial recipe key) |

Depth letters: F full, L lite, A add-on, N not in plan. Build order inside the wave (data `NEEDS`): TH, OFR and 18 need only skill 0 (TH and OFR also skill 1); SP needs TH and BR (BR is wave 4, gap WG3-1); 19 needs skill 6 (wave 6, gap WG3-1).

## 3. Conventions Used In Every Skill Section

| Convention | Meaning |
|---|---|
| Source status words | **buildable now** = in pack C section 4, first build (`youtube.public`, `google.place_public`, `site.audit`); **buildable after the Meta scope step** = `instagram.connected_media`; **owner said** = the owner's words, `OWNER_SAID`; **not observable yet** = unverified source or needing an outside gate (`competitor.public`, `instagram.public_profile`, `facebook.page_public`, `meta.ad_library`, `search.local_results`, `google.business_profile`, `meta.page_insights`). Never selectable; no scraping behind or around a login |
| Honest phrase | Where a source cannot be read the skill says what it could not see and why, and adds a limitation; it never scores or infers the missing fact. Short form **NEI** = "not enough information". For the ledger the phrase is "not enough data" |
| Provenance | `OWNER_SAID`, `OBSERVED`, `INFERRED`, each with a date. A fact the skill reads from `context.read` keeps the provenance the platform gave it. DMA never writes an observed fact or a result |
| Standard result | Every operation returns `{kind, status, limitations[], proposals[], sideEffects: []}`. `status` is `COMPLETE`, `PARTIAL` (a source or check was missing) or `NOT_READY` (a readiness gate is not met; no proposal). `ProposalGuard` fails the invocation on a non-empty `sideEffects` (GA-R010) |
| Proposal kinds | `ProposeAsync` accepts the closed list `OperationVocabulary.Kinds.AgentProposable`, widened by ADR-071 (PROPOSED, taken in the Founder's role, pending his confirmation) to 18 kinds; BP refuses any other (`DMA_PROPOSAL_KIND_UNKNOWN`). Wave 3 uses `PLAN_NODE` (TH and SP; payload types `MASTER_THEME`, `THEME_LEVEL`, `STORY`), `OFFER` (OFR), `PROFILE_LABEL`, `FINDING`, `DIGEST`; `PREDICTION` and `LESSON` are ledger kinds routed to the ledger, never to the owner's calendar (GL-R010). A new payload type is declared in the skill version's manifest (`proposalTypes[]`) |
| After approval | The owner's record is the Agent Operation item (FD-23). An advisory item is confirmed, edited, hidden or approved by the owner (`ConfirmLabelAsync`, `EditAsync`, `HideAsync`, `ApproveAsync`); nothing is executed. Where the data's "act" is a doing (post, publish, edit an outside profile) no executor exists in this wave: "nothing yet" |
| Tools | `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `policy.check`, `credit.estimate` (pack A 4.3). `media.*` and `contact.read` are not declared by any of the five. Each operation is declared in `src/digital-marketing-agent/contracts/tool-declarations.v1.json` (new) |
| `policy.check` today | Group I is step 5. Until built the tool answers `not_enabled` (MVP plan, tool loop section). A skill then adds the limitation "not checked by the platform yet" and relies on its own deterministic rules; it never reports a check as passed (gap WG3-2) |
| Phases | O observe, I infer, E explain, S simulate, A act (= a proposal), M improve. Internal only; never wire operations |
| Prompt ids | `L3` = `domain.<domain>@<version>`, `L4` = `skill.<name>@<version>`, both working names (gap WG3-5). L1 and L2 are chosen by Business Platform, never by the skill (ADR-064, GD-R014) |
| Tier | `local`, `mid` or `frontier` by cost class; fallback one tier down only (D5). The data names no tier (gap WG3-9) |
| Tests | One test per row, a Docker location. Test files are PLANNED under `src/digital-marketing-agent/tests/` (where the DMA tests live) and run in the DMA Docker Python runner; replay files are PLANNED under `tests/fixtures/dma-mesh/` (start-here section 7; the directory does not exist yet, gap WG3-11). Fixtures are synthetic. No host interpreter |
| Money | No rupee amount, rate, limit or allowance appears here. Costs are named units priced in the Thread Catalog (pack M 4.1). Where a theme or offer needs a price, the skill proposes only the structure and takes every figure from the owner. The walkthroughs show invented rupee figures; they are not carried |
| Scope | Every invocation, tool call and proposal belongs to **one relationship**, taken from the envelope, never from tool arguments (pack B and L B5; GB-R008) |

## 4. Shared Services (Build Once, Use By The Five)

| # | Shared service | Used by | What it is | Rule |
|---|---|---|---|---|
| SH3-1 | **Season and festival calendar source** | TH, OFR (season) | One versioned **L3 domain layer** content block (seasons, festivals, school terms, allowed claims by domain; pack D layer table) read through the pinned layer. The ranking helpers `suggest_layers` and `research_calendar_events` in `operation.py` (skill 2, exist) are reused, not copied. Pack C has **no** festival or city-event source | A sensitive layer (`RELIGION`, `POLITICS`) is used only when the owner switched it on (`SENSITIVE_LAYERS`, exists). Who owns the calendar per city is open (gap WG3-4) |
| SH3-2 | **Prompt layer family** | all five | One L3 per business domain (shared) and five L4 layers (`skill.theme_engine`, `skill.screenplay`, `skill.offer_advisor`, `skill.agency_operations`, `skill.multi_location`; working names) with one structure: ROLE, GOAL, EVIDENCE RULES, OUTPUT, IMPROVE. Registered in BP `prompt_layers`, pinned `name@version` (GD-R002) | An L4 is released only after its replay set passes (FD-14, ADR-064) |
| SH3-3 | **Plan proposal shape** | TH, SP, OFR | Fields of `OperationProposal` (pack B and L section 3: `ProposalKey, Kind, Layer, LevelId, ParentProposalKey, Title, Body, StartDate, EndDate, SourceRef, Reason, Confidence, Payload`) with one `payload` structure: `evidence[] {id, provenance, observedAt}`, `expectedRange?`, `limitations[]`, `alternativesKey?`, `modelUsed`. TH and SP use `PLAN_NODE` (the node shape `_node` in `operation.py`, exists); OFR uses the `OFFER` kind (ADR-071, PROPOSED; gap WG3-3). One builder refuses an empty `evidence[]` | One helper for the node, one validator |
| SH3-4 | **Prediction builder** | all five | `PREDICTION` proposal: `metric, low, high, unit, confidence, horizonDays, basis[]` (GL-R001). Refuses a single number or an empty basis. Written before the act phase. Where no baseline exists the skill states NEI and records none (pack L 5.1: "not enough data" is an allowed answer) | Routed to the ledger, not the calendar |
| SH3-5 | **NEI and limitation renderer** | all five | One function and one wording set: what could not be seen, why, how it could be found out, in the owner's language and the one voice (profiling tone) | Never a default low score |
| SH3-6 | **Readiness-gate check** | all five | One check at the start of every operation: missing gate input gives `NOT_READY`, the plain reason and one objective question; no proposal | The gate text is the data's |
| SH3-7 | **Multi-account scope rule** | 18, 19 | Every tool request and every proposal names exactly one `relationshipId` (from the envelope) and, for 19, exactly one `locationRef` or an explicit approved set, validated with `LocationBinding.require_action` (exists in `operating_scale.py`, wired to no operation). An aggregate over locations uses `LocationBinding.aggregate`: it lists `missingLocations` and never turns missing into zero. **A read across relationships is not built** (decision D-18-1) | Same rule, one code path |
| SH3-8 | **Owner facts asked once** | OFR, 18, 19 | Service list, prices, margin floor, limits (OFR), agency facts (18), location list and per-location facts (19): one question at a time, stored as `OWNER_SAID`, never re-asked, never inferred | Data `INPUTS`: `facts` (and `booking` for OFR) |
| SH3-9 | **Tool-loop step functions, request builder and replay harness** | all five | pack A `OperationStep`, `ToolRequestBuilder`, `ContinuationCodec`; one declarations entry per operation; one harness that loads a fixture, answers each tool request from it, asserts the proposals and fails on any undeclared request | No generator; state fits 65,536 bytes |

## 5. Gaps That Touch Several Skills

Each skill section lists the ones it depends on and adds its own.

| # | Gap | Owner of the decision |
|---|---|---|
| WG3-1 | Data `NEEDS` disagree with the sequencing: SP needs BR (brand kit, wave 4, step 4) and 19 needs skill 6 (wave 6, step 6), yet both are listed as platform-ready at step 2 with gate class "owner and public data". 19's data also names "per-location access, P6 gates" (Google verification) for the Google profile. This pack lets SP read the brand voice through `context.read` kind `brand` and lets 19 work from public reads and owner facts; the rest waits | Enterprise Architect (data), Chief Solution Architect (sequencing) |
| WG3-2 | The guard rails of TH, SP and OFR (claims, discount claims, AI label, language) rely on the policy checker (group I, step 5), but the sequencing lists neither group I nor step 5 for them. Until group I exists these checks cannot run; skills ship with "not checked by the platform yet" limitations. Whether wave 3 may reach an owner before step 5 is open | Founder (release order); Enterprise Architect (enforcement point) |
| WG3-3 | DECIDED 2026-12-10 (Enterprise Architect, ADR-071 PROPOSED, record section 3.3): the closed vocabulary gains the kind `OFFER` ("an offer or price structure; on approval it becomes an `approved_offers` entry, the base of `offer.terms`"); the working name `OFFER_PROPOSAL` is dropped. BP refuses any kind outside the 18 of ADR-071 (`DMA_PROPOSAL_KIND_UNKNOWN`). Remaining: the platform code in the same pull request as its consumer (Platform IT Expert) | Platform IT Expert; Chief Solution Architect |
| WG3-4 | No pack has a festival, season or city-event source; the data's open item "who owns the festival calendar per city" is unanswered. This pack puts seasons in the L3 layer (pack D: domain owner) and says nothing about city events | Founder (L3 owner, pack D 13.2); Business Architect |
| WG3-5 | Layer id spelling: level 3 case 3 writes `domain_beauty@4` and `skill_content_theme@7`; wave 1 and this pack write `domain.<domain>@v` and `skill.<name>@v`. No L3 or L4 layer is registered and `prompt_layers` does not exist yet | Chief Solution Architect (naming); Founder (L3 owner until a domain owner exists, FD-14) |
| WG3-6 | Sources the data wants (statuses per Enterprise Architect record section 3.5, 2026-12-10): `competitor.public`, `instagram.public_profile`, `facebook.page_public` **no** (no verified route; no scraping); `search.local_results` **no** (no provider; vendor evaluation, then a technology-choice ADR); `google.business_profile` (19) and `meta.page_insights` (TH, SP, 19) **after** named steps (the Google connection, OAuth verification, Basic API access, a unit and the custody decision; the Meta scope step and App Review). The one competitor read that is buildable now is `google.place_public` on a place the owner names (skill 13 G13-1); whether TH, SP and OFR request it is not decided here, and none of the three declares `observe.read` | Chief Solution Architect (whether the wave 3 skills use the competitor place read); Platform IT Expert |
| WG3-7 | Results arrive only as platform events (`published, replied, booked, measured, opted_out, spend_used`, pack L 5.3). Before publishing (step 6) and conversations (step 7) the only results are the owner's own counts (data input `booking`). No event exists for "script approved first time" or "offer converted". Whether an owner-reported count is `INDEPENDENT` for scoring (DC-5) is undecided | Enterprise Architect; Chief Solution Architect (pack L addendum) |
| WG3-8 | `context.read` kinds are `facts, profile, goals, connections, approved_offers, brand` (pack B and L B2). None returns **approved plan items** (an approved theme, an approved script), **items pending approval**, a **location list** or a **client list**. TH, SP and OFR hand work to later skills through approved items, so they cannot be read by tool today (skill 2 receives its approved parent in the invocation payload, as `build_plan_level` does). The kinds are closed in `ContextReadArgs`. **Decided 2026-12-10 (Enterprise Architect, record section 3.7):** a new `context.read` kind `locations` is accepted in principle (a pack B and L addendum by the Chief Solution Architect and an ADR-062 addendum for the closed argument schema are owed); no kind for a client list is accepted, because no skill receives another relationship's data. Approved plan items and items pending approval stay open | Chief Solution Architect (pack B and L addendum); Enterprise Architect (ADR-062 addendum) |
| WG3-9 | The data names no model tier. TH: `frontier` for the master-theme call as in level 3 case 3 (carried), `mid` for the rest; the other four propose `mid`. Confirm at the first replay | Platform IT Expert (pack D 13.3); L4 release by the skill owner |
| WG3-10 | Benchmarks (data knowledge: "theme performance benchmarks by domain", "offer patterns by domain") have a route in pack B and L (`GET /internal/v1/benchmarks`) but none of the nine tools carries it; level 2 case 9 names a `benchmarks` operation without a tool | Chief Solution Architect (pack A and B and L); ADR-062 addendum if a tool is added |
| WG3-11 | Wave 3 fixtures do not exist; `tests/fixtures/dma-mesh/` does not exist yet. The scenarios of section 9 are authored from journey rows; only the cases marked "carried" come from a contract page | Platform IT Expert (first Work Component) with Chief Solution Architect |
| WG3-12 | Approval window class: pack F gives 24 hours for posts and replies and 72 hours for a campaign brief or content calendar (FD-4). **Offer: DECIDED (Business Architect, record section 7.1; Enterprise Architect record section 4 item 10):** the 24-hour class, so an old yes does not stand, until the Founder names a window (his question Q4 of record section 5); an offer change is a successor needing a new approval (row SK-OFR-R014). A theme and a script are still not named | Business Architect (theme and script windows, pack F 12.2); Founder (offer window) |
| WG3-13 | "Keep as templates" (TH, OFR) and "a library of the owner's phrases" (SP) have no home: the ledger stores metrics and ids, not message text (pack B and L section 8); the asset library service is `prop` in the data and in no mesh group | Chief Solution Architect (pack B and L); Enterprise Architect |
| WG3-14 | The goal of each wave-3 skill cannot enter the monthly digest: `GOAL_TEMPLATES` in `operation.py` names five other skill ids and `build_digest` refuses an unknown one (`DMA_DIGEST_GOAL_INVALID`). Two `GOAL` payload shapes exist (code `propose_goals`; pack B and L B3) | Chief Solution Architect (pack B and L addendum); Enterprise Architect |
| WG3-15 | Wire skill ids and operation names are working names; the adapter descriptor lists three skills (`skill_versions`) and `STABLE_SKILLS` has three. `tool-declarations.v1.json` does not exist | Platform IT Expert when authorized; Enterprise Architect (manifest) |
| WG3-16 | Tenancy for an agency (18) and for several locations (19): **DECIDED as a rule 2026-12-10 (Enterprise Architect, record section 3.7)**: one relationship per business, never one per location; each agency client business is its own relationship and the agency is a principal holding membership grants in several relationships; a portfolio view is a Business Platform composed view and no skill receives another relationship's data. Sections 18 and 19 state the rule and what stays undecided (D-18-2, D-18-4, D-18-6, parts of D-18-3, D-19-1 to D-19-5) | Founder (FD-5); Enterprise Architect (addendum to ADR-057 once accepted) |

## 6. Skill Sections

### Skill TH: Campaign and theme engine

| Field | Value |
|---|---|
| Family | F3 Stay visible |
| Plan depth | Starter Lite, Runner Full, Winner Full. Data: "Starter: one master theme a month; Runner: weekly sub-themes; Winner: full cascade across organic, ads and email". Which operations a plan reaches is a platform entitlement, not a skill rule (gap GTH-9) |
| Status today (data) | `spec`: specification only. Nearby code in skill 2 (`CONTENT_STRATEGY_AND_CALENDAR`): `BUILD_PLAN_LEVEL` and `RESEARCH_CALENDAR_EVENTS` exist; nothing exists under a TH skill id |
| Readiness gate (data) | Profile and score; the festival and season calendar |
| Platform step and groups | Step 2; C, Fc (sequencing section 9) |
| Domain skill id on the wire | `CAMPAIGN_THEME_ENGINE` (proposed) |
| Links (data) | Needs 0 and 1. Learns from 9, P1, 13, OFR, 21. Feeds skill 2 and SP (their `NEEDS`), and CMP. Uses obs, bench, asset, lang, appr. Owner input: facts, approve |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "A master theme for each campaign, weekly sub-themes and post themes tied to my festivals and offers, agreed before anything is made" |
| Goal measure | Campaign outcome against target and theme-level engagement |
| Baseline | Results by theme over the last 90 days (reach, saves, enquiries), the season ahead, and what competitors are saying |
| Ladder | Month 1: one approved master theme with weekly sub-themes. Month 2: theme-level engagement above baseline. Month 3: a campaign outcome met or explained, and a better theme proposed from the data |

#### 2. Operations

All three are **new**. The cascade is also built, as a template, by skill 2's `BUILD_PLAN_LEVEL` (exists in `OPERATIONS`); the split is decision GTH-2.

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `PROPOSE_MASTER_THEMES` (new) | Reads the profile, the owner's offers and stories, the season and what the ledger holds; proposes **three** master themes, each with its evidence and an expected range (or NEI) | O, I, E, S, A | `context.read` (`profile`, `facts`, `goals`, `approved_offers`, `brand`), `ledger.read`, `llm.complete` (frontier), `credit.estimate` | Three `PLAN_NODE` (`MASTER_THEME`) sharing one `alternativesKey`; a `FINDING` when the evidence is thin |
| `BUILD_THEME_CASCADE` (new) | After the owner approved one master theme: writes the weekly sub-themes and the post themes so organic, ads and email tell one story | E, S, A | `context.read`, `ledger.read`, `llm.complete` (mid), `policy.check`, `credit.estimate` | `PREDICTION` first, then `PLAN_NODE` (`WEEKLY_THEME`, then `INDIVIDUAL_THEME`) each with `parentProposalKey` |
| `REVIEW_THEME_RESULTS` (new) | Weekly read, monthly review: compares results with the prediction, keeps what earned enquiries, proposes the next theme | O, I, E, M | `ledger.read`, `context.read`, `llm.complete` (mid), `credit.estimate` | `LESSON`, `FINDING` (what worked, or NEI); the next master theme is a fresh `PROPOSE_MASTER_THEMES` |

`observe.read` is declared by none of the three: no source of pack C serves the data's observations (section 3). Add it only when a permitted competitor source is verified.

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Which themes earned enquiries, not only likes | Enquiries: platform result events (`booked`, `measured`) and the owner's own weekly count. Likes, saves and reach per theme: `instagram.connected_media` lists posts but pack C names no per-post engagement fields; `meta.page_insights` is the source and needs the owner's connection and Meta App Review | owner said; the rest **not observable yet** (gate: Meta App Review, step 6 and 7 events) | "I can't see yet which themes brought enquiries. Tell me the count each week and I will keep it." Baseline reads NEI |
| The bridal, festival and school-term calendar for this domain and city | None in pack C. Seasons and festivals from the L3 domain layer; the owner's own events from `context.read` `facts` | domain layer (pinned) and owner said; city events **not observable yet** | "I only have the season dates in my domain notes and the dates you told me; I have not checked city events" |
| Competitor themes and gaps | `competitor.public`, `instagram.public_profile`, `facebook.page_public` | **not observable yet**, not selectable (unverified, pack C section 4) | "I can't read competitors yet, so these themes are not compared with theirs." Any competitor finding already stored for this relationship is used only if `context.read` returns it, with its date |
| The owner's own offers and stories | `context.read` kinds `approved_offers`, `facts`, `brand` | owner said | One objective question at a time |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['TH'].prompt`) |
|---|---|---|---|---|
| Three master themes with evidence, ranges and the two what-ifs (theme A against B; starting two weeks earlier) | `frontier` (level 3 case 3), falls back to `mid` and records `modelUsed` | `domain.<domain>@<v>` (seasons, allowed claims) | `skill.theme_engine@<v>` | "ROLE: campaign theme strategist for {business type} in {city}. GOAL: one master theme for the next campaign with weekly sub-themes and post themes." |
| Weekly sub-themes and post themes on the approved master | `mid` | same | same | same |
| Results read-back and what to keep | `mid` | same | same | same |

Observed or quoted text goes to L5 as untrusted evidence, never as instruction (GA-R013). A range is stated only when the ledger or a source gives a basis; otherwise "not enough information". The skill sends no free-form system prompt.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Master theme options | `PLAN_NODE`, `levelId MASTER_THEME` x3; `proposalKey, title, body` (one plain reason), `startDate, endDate` (the theme period), `payload {evidence[], expectedRange?, limitations[], alternativesKey, modelUsed}`; `sideEffects: []` | Each reason cites an evidence entry with provenance and date; `INFERRED` names its evidence; `OBSERVED` cites an `observationId`; no evidence, no option | Picks one (about two minutes, data journey); the others are withdrawn | Exists: `ProposeAsync` stores it, `ApproveAsync` approves, nothing executes. BP refuses `PLAN_NODE` until the profile is complete (WC195-R015) |
| Theme cascade | `PLAN_NODE` `WEEKLY_THEME` (parent = approved master), `INDIVIDUAL_THEME` (parent = its week); same payload | Same; every node chains to the approved master | Approves each level (Day 3) | Same seam. Approved items are what later skills use (hand-off below) |
| Prediction | `PREDICTION`: metrics "theme-level engagement" and "campaign outcome against target", unit from the goal item, horizon 28 days (journey "Week 4"; confirm at replay), confidence word, `basis[]` | Range only; basis cites evidence; none when no baseline (NEI) | Not shown | Ledger records it (pack L, new) |
| Lesson and result note | `LESSON {text, experiment{hypothesis, outcome}, reconciliationId}`; `FINDING` | Cites the reconciliation; never a result DMA wrote | Reads the finding | Ledger / `ProposeAsync` |

**Hand-off between TH and skill 2 (content calendar), exactly.**

| Point | Statement | Source |
|---|---|---|
| What exists | Skill 2 (`CONTENT_STRATEGY_AND_CALENDAR`): `BUILD_PLAN_LEVEL` builds one level (`MASTER_THEME`, `WEEKLY_THEME`, `INDIVIDUAL_THEME`, `STORY`) as `PLAN_NODE` proposals and **only under a parent marked approved** (`DMA_PLAN_PARENT_REQUIRED`, `DMA_PLAN_PARENT_NOT_APPROVED`). Its titles come from event titles, not from evidence. `create_content_strategy` takes a flat `themes` list of strings and returns a 30-day `DRAFT` calendar with `publicationAllowed: False` | `operation.py`, `skills.py` |
| What TH produces | Approved `PLAN_NODE` items at levels `MASTER_THEME`, `WEEKLY_THEME` and `INDIVIDUAL_THEME`, in the same node shape as `_node` (`proposalKey, kind, levelId, parentProposalKey, title, body, startDate, endDate, platformId, payload`) | this pack |
| What skill 2 takes | The approved items as its `parent`. Skill 2 never chooses a theme (data `NEEDS['2']` lists TH). It builds the `STORY` level and the platform drafts, places individual themes on the calendar and sends slots to the scheduler | data `NEEDS`; `operation.py` |
| What TH never does | Writes a `SLOT`, a `CONTENT` draft or a publish time. The dates on a theme node are the theme's intended period, not a slot. A publish slot comes only from pack K's `SlotPlanner`, as a proposal the owner or delegate confirms (GK-R014) | pack K section 2a |
| Timing | TH is step 2 (wave 3); skill 2 is step 6 (wave 6). Skill 2 already runs in code today and keeps working on approved parents. Until WG3-8 is closed the approved parent reaches skill 2 in the invocation payload, as it does now | sequencing section 9 |
| Not decided | Whether TH replaces the title choice inside `BUILD_PLAN_LEVEL` or runs beside it, and the cascade levels (GTH-2, GTH-3) | gaps below |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | A range with confidence and horizon on theme-level engagement and on campaign outcome against target, recorded by `BUILD_THEME_CASCADE` before the cascade is shown; horizon 28 days (journey "Week 4"); confidence "low" while the ledger holds no earlier result for this owner |
| Result events | Platform events mapped to results (`measured`, `booked`); at step 2 only the owner's own weekly count exists (WG3-7). The skill waits for them and never writes one |
| Cadence | Data: weekly read, monthly theme review, quarterly reset |
| Experiments | Data: test two angles on the same theme; shift the theme start date. Each is a proposal the owner approves |
| Keeps | Data: keep themes that earned enquiries as templates for the next season, retire those that did not, learn the owner's voice from edits. Stored as `LESSON`; the template store has no home (GTH-8) |
| Not enough data | `ledger.read` first. Below the platform minimum (60 days, placeholder, BL 13.1) the score route returns `not_enough_data` and the skill says so, records no `LESSON` and claims no improvement |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State in wave 3 |
|---|---|---|
| Theme approved before any content or spend | Skill: `BUILD_THEME_CASCADE` is refused without an approved parent (the rule `build_plan_level` already applies). TH declares no `media.*` tool and emits no `CONTENT` or `SLOT`. Platform: nothing executes without the owner's approval (pack F) | Built with the skill |
| No claims outside the domain's allowed list | `policy.check` `claims.domain` (group I); the L3 allowed-claims list; the skill's own banned-claim patterns (as `UNAPPROVED_CLAIMS` in `operation.py`) | Platform check `not_enabled` until step 5 (WG3-2); skill patterns active |
| Consistent story across organic and paid | Skill: every node's parent chain ends at the approved master; ads and email variants (later waves) read the same tree | Built with the skill |
| Language and cultural check for festivals | Skill: `RELIGION` and `POLITICS` layers only when the owner switched them on (`SENSITIVE_LAYERS`); text in the owner's language. Platform: `policy.check` and a native-speaker check | Layer rule built; cultural and native check has no owner or step (GTH-5) |

#### 8. Cost

| Operation | Named units (priced in the Thread Catalog; counts set at first replay) |
|---|---|
| `PROPOSE_MASTER_THEMES` | `model.frontier` x 1 governed call (`model.mid` on fallback); `credit.estimate` before it |
| `BUILD_THEME_CASCADE` | `model.mid`, one call per level built |
| `REVIEW_THEME_RESULTS` | `model.mid` x 1 |

No observation unit and no media unit. A unit with no Thread Catalog entry gives `price_unknown`: the call does not run (GM-R008).

#### 9. Replay scenarios

All fixtures are PLANNED under `tests/fixtures/dma-mesh/`.

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Day 1 and 2: reads results, season; proposes three master themes | `th-three-master-themes.json` | `context.read` profile, facts, one approved offer; `ledger.read` `not_enough_data`; `credit.estimate` PROCEED; `llm.complete` text from a fake provider | Three `PLAN_NODE` options with evidence; results and competitors stated as NEI; no range without basis; `sideEffects []` | SK-TH-R014 |
| Level 3 case 3 (carried): frontier unavailable | `th-master-theme-tier-fallback.json` | `llm.complete` ok with `modelUsed` mid and `fallbackFrom` frontier | Same shape; `modelUsed` recorded in `payload` | SK-TH-R005 |
| Day 3: owner picked one; builds the cascade | `th-cascade-after-pick.json` | Approved master in the payload; `ledger.read` thin; `policy.check` `not_enabled`; `llm.complete` text | `PREDICTION` first, then weekly and post `PLAN_NODE`s chained to the master; limitation "claims not checked by the platform yet" | SK-TH-R006 |
| Week 4 and Month 2: reads results | `th-month-2-thin-ledger.json` | `ledger.read` `not_enough_data` (under the minimum) | One `FINDING` saying "not enough data"; no `LESSON`; no new-theme claim | SK-TH-R007 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-TH-R001 | `PROPOSE_MASTER_THEMES`, `BUILD_THEME_CASCADE` and `REVIEW_THEME_RESULTS` are in `OPERATIONS` under `CAMPAIGN_THEME_ENGINE` and declared in `tool-declarations.v1.json` with their phases and tools; `ToolRequestBuilder` refuses an undeclared tool (`observe.read`, `media.*`); no wire operation is named after an internal phase | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-TH-R002 | No source is requested; a request for `competitor.public`, `instagram.public_profile`, `facebook.page_public` or `meta.page_insights` is never built, and the output states NEI for competitor themes and per-theme engagement | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_unavailable_sources_say_nei`, Docker (PLANNED) |
| SK-TH-R003 | Every reason in a theme option cites an evidence entry with provenance and date; an option with none is not emitted; thin evidence gives NEI, never a default score or range | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_option_needs_evidence`, Docker (PLANNED) |
| SK-TH-R004 | Each proposal is a `PLAN_NODE` with the `_node` fields, `parentProposalKey` set for levels below master, and an empty `sideEffects`; a non-empty one fails with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT`; no other kind is emitted | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_node_shape_and_empty_side_effects`, Docker (PLANNED) |
| SK-TH-R005 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent; a tier fallback is recorded as `modelUsed` | replay `tests/fixtures/dma-mesh/th-master-theme-tier-fallback.json`, Docker |
| SK-TH-R006 | `BUILD_THEME_CASCADE` outputs a `PREDICTION` (range, confidence, horizon, basis) before any node; a single number or empty basis is refused | replay `tests/fixtures/dma-mesh/th-cascade-after-pick.json`, Docker |
| SK-TH-R007 | `REVIEW_THEME_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and claims no improvement | replay `tests/fixtures/dma-mesh/th-month-2-thin-ledger.json`, Docker |
| SK-TH-R008 | Guard rail "theme approved before content or spend": the cascade is refused when the parent is missing or not approved (`DMA_PLAN_PARENT_REQUIRED`, `DMA_PLAN_PARENT_NOT_APPROVED`); TH emits no `CONTENT`, `SLOT` or `media.*` request | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_cascade_needs_approved_parent`, Docker (PLANNED) |
| SK-TH-R009 | Guard rail "no claims outside the allowed list": text with a banned claim ("guaranteed", "100%") is never emitted; `policy.check` is called on cascade text, and `not_enabled` becomes the limitation "not checked by the platform yet", never a pass | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_claims_never_emitted_and_policy_not_enabled`, Docker (PLANNED) |
| SK-TH-R010 | Guard rail "consistent story": every weekly and post node has a parent chain ending at the one approved master; a node outside it is not emitted | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_one_story_parent_chain`, Docker (PLANNED) |
| SK-TH-R011 | Guard rail "language and cultural check": a `RELIGION` or `POLITICS` festival layer yields no theme unless the owner enabled it; owner-facing text is in the owner's language | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_sensitive_layer_needs_owner_switch`, Docker (PLANNED) |
| SK-TH-R012 | Readiness gate: without a confirmed profile and a maturity score, or without a calendar in the L3 layer, the result is `NOT_READY` with the plain reason and one question; no `PLAN_NODE` | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_not_ready_without_profile_score_calendar`, Docker (PLANNED) |
| SK-TH-R013 | Hand-off: an approved TH `MASTER_THEME` node is accepted as `parent` by skill 2 `BUILD_PLAN_LEVEL` for level `WEEKLY_THEME` with no change to skill 2; TH never emits `SLOT` | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_node_accepted_by_build_plan_level`, Docker (PLANNED) |
| SK-TH-R014 | Journey Day 1 and 2: the replay yields three master-theme options with evidence, NEI where results and competitors are unread, and empty `sideEffects` | replay `tests/fixtures/dma-mesh/th-three-master-themes.json`, Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| GTH-1 | Festival and season calendar: no source in pack C; the data's open item "who owns the festival calendar per city" is unanswered (WG3-4) | Founder; Business Architect |
| GTH-2 | **Skill boundary.** The theme cascade already exists in skill 2 (`BUILD_PLAN_LEVEL`, code header cites agent spec section 3.21); the data makes TH a separate skill. Open: does TH choose the titles and skill 2 keep the node builder, or does TH have its own operations that emit the same node (this pack's working position)? | Enterprise Architect |
| GTH-3 | Cascade levels disagree: data (master, weekly sub-theme, post theme), code `PLAN_LEVELS` (four, adds `STORY`), agent spec 3.21 (three: master, weekly, platform content variant, 3 to 8 weeks). The data's "ads and email" levels have no level in code | Enterprise Architect |
| GTH-4 | The policy and cultural checks the guard rails name run in group I (step 5); the sequencing gives TH groups C and Fc only (WG3-2) | Founder; Enterprise Architect |
| GTH-5 | Data gap: "no rule for a theme that crosses a sensitive date or festival"; data fix: a cultural check in the domain pack and the policy checker. Neither exists; the only rule in code is `SENSITIVE_LAYERS` | Business Architect (domain pack); Enterprise Architect |
| GTH-6 | Per-theme results (enquiries, saves, reach) are not observable before step 6 and 7 events or `meta.page_insights` (WG3-6, WG3-7); the baseline "results by theme, last 90 days" is NEI at launch | Enterprise Architect |
| GTH-7 | Approved themes cannot be read by `context.read` (WG3-8); approval window class for a theme (WG3-12) | Chief Solution Architect; Business Architect |
| GTH-8 | "Keep as templates" has no store (WG3-13); benchmarks have no tool (WG3-10) | Chief Solution Architect |
| GTH-9 | Which operations Starter, Runner and Winner reach (one master a month; weekly; full cascade) is entitlement, not skill logic; the allowance is not in the skill | Business Architect |
| GTH-10 | Tiers (WG3-9), horizon of 28 days and the confidence wording are working values until the first replay | Platform IT Expert |
| GTH-11 | Also depends on WG3-5, WG3-11, WG3-14, WG3-15 | see section 5 |

### Skill SP: Screenplay and narration writer

**Candidate skill.** The data marks SP "(candidate)" with status `prop` (proposed). Everything below is carried from the data as a **proposal**; building it needs the Founder's acceptance of the skill, which no document records. It is part of the merged unit "Content studio (screenplay, storyboard, preview)" with SB (wave 4). **Business Architect verdict 2026-12-10 (record sections 7 and 7.1): ACCEPT WITH CONDITIONS**, for the Founder-in-role to record (the acceptance is his; until he records it the skill stays unaccepted and ST-6 applies). Plan placement: Runner and Winner, not Starter. Release: WC-218, after BR. Conditions: text scripts only; no avatar or voice script until likeness and voice consent are settled (counsel brief row 6, GSP-7); Marathi and Hindi narration needs a native-speaker check before any voice (GSP-3); the script goes into skill 2's `STORY` node (GSP-2, with the Enterprise Architect).

| Field | Value |
|---|---|
| Family | F3 Stay visible |
| Plan depth | Starter Not in plan, Runner Full, Winner Full. Data: "Runner: reel scripts; Winner: avatar and voice scripts" |
| Status today (data) | `prop`: proposed. Nothing exists in code except the template `STORY` node of skill 2 (`build_plan_level`, three fixed lines) |
| Readiness gate (data) | An approved theme and brand voice |
| Platform step and groups | Step 2; Fc (sequencing section 9) |
| Domain skill id on the wire | `SCREENPLAY_AND_NARRATION` (proposed) |
| Links (data) | Needs TH and BR. Learns from 9 and TH. Feeds SB. Uses asset, lang, appr, credit. Owner input: approve |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "The words for a reel or video: scenes, on-screen text and a narrator script in my language, approved before any clip is made" |
| Goal measure | Scripts approved first time and watch-through of the finished video |
| Baseline | Watch-through and approval rate of past scripts and reels; the owner's edits to past scripts |
| Ladder | Month 1: first-time approval above 50%. Month 2: watch-through above the channel average. Month 3: approval above 80% with fewer owner edits |

#### 2. Operations

All three are **new**. `STORY`-level nodes in skill 2 (`build_plan_level`, exists) carry a three-line template `screenplay`; SP replaces that content with an evidence-based script in the same node (decision GSP-2).

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `WRITE_REEL_SCRIPT` (new) | From one approved post theme and the brand voice, writes a 15-second script: scenes, on-screen text, narrator lines in the owner's language, and a shot list for footage the owner must film; compares two hooks | O, I, E, S, A | `context.read` (`brand`, `profile`, `facts`), `ledger.read`, `llm.complete` (mid), `policy.check`, `credit.estimate` | `PREDICTION` first, then one `PLAN_NODE` (`STORY`) with the script in `payload` |
| `REVISE_SCRIPT` (new) | Revises on the owner's feedback; the old version is superseded, never overwritten | I, E, A | `context.read`, `llm.complete` (mid), `policy.check`, `credit.estimate` | A successor `PLAN_NODE` (`STORY`) |
| `REVIEW_SCRIPT_RESULTS` (new) | After each reel: reads approval and watch-through, notes what to change, keeps hooks that held attention | O, I, E, M | `ledger.read`, `context.read`, `llm.complete` (mid) | `LESSON`, `FINDING` (or NEI) |

No `media.estimate` or `media.render`: SP writes text only. Pictures and clips are wave 4 and 5.

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Hooks and lengths that held attention for this audience | Watch-through is an insights metric: `meta.page_insights` (owner's connection, Meta App Review); `youtube.public` gives public counts only, no watch time | **not observable yet** | "I can't see how long people watched yet, so I won't say which hook held attention." |
| Competitor reels that earned saves | `competitor.public`, `instagram.public_profile` | **not observable yet**, not selectable | NEI; no competitor hook is cited |
| The owner's edits and phrases | The owner's edits are item versions in Agent Operation (`EditAsync` makes a new version); no `context.read` kind returns them or a phrase library (WG3-8, WG3-13) | **owner said** only in the conversation; no tool today | "I only have what you tell me in this conversation about your words" |
| Approved theme and brand voice (the gate) | `context.read` kind `brand`; the approved theme arrives in the invocation payload today (WG3-8) | owner said / platform record | `NOT_READY` and one question |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['SP'].prompt`) |
|---|---|---|---|---|
| Script, shot list and the two-hook comparison | `mid` (proposed, WG3-9) | `domain.<domain>@<v>` (allowed claims, language notes) | `skill.screenplay@<v>` | "ROLE: reel screenwriter. GOAL: a 15-second script that holds attention and keeps the owner's voice." |
| Revision on feedback | `mid` | same | same | same |
| Read-back | `mid` | same | same | same |

The hook comparison is stated as expected watch-through only when the ledger gives a basis; otherwise NEI. The owner's words arrive as `OWNER_SAID` evidence in L5.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Script | `PLAN_NODE`, `levelId STORY`, `parentProposalKey` = the approved post theme; `payload {scenes[], onScreenText[], narration {language, lines[]}, shotList[], durationSeconds, languageCheck, aiLabelPlanned, evidence[], limitations[]}` (payload additions are proposed; `actors`, `screenplay` and `durationSeconds` exist today) | Hook choice cites evidence or says NEI; the owner's phrases are `OWNER_SAID`; `languageCheck` reads "not checked by a native speaker" until a check exists | Reads in about 30 seconds and approves (data journey) | Exists: `ProposeAsync` / `ApproveAsync`. The approved script reaches SB (wave 4) as an approved item; `context.read` has no kind for it (WG3-8) |
| Successor script | A new `STORY` node superseding the earlier version; the owner's note is kept as evidence | Same | Approves again; an old yes never covers a changed text (GF-R003) | Same |
| Prediction | `PREDICTION` on first-time approval (and, once a finished video exists, watch-through); horizon 14 days (journey "Week 2"; confirm at replay) | Range only; NEI without baseline | Not shown | Ledger. No event exists for "approved first time" (WG3-7) |
| Lesson | `LESSON`, `FINDING` | Cites reconciliation | Reads | Ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | A range with confidence and horizon on first-time approval, recorded before the script is shown; horizon 14 days |
| Result events | Approval of the first version and, later, watch-through of the finished video. Neither is an event in pack L 5.3 today (WG3-7); watch-through also needs `meta.page_insights` |
| Cadence | Data: after every reel |
| Experiments | Data: hook line; scene order; narration length |
| Keeps | Data: hooks that held attention; a library of the owner's phrases so the voice sounds like her. No store exists (GSP-5) |
| Not enough data | `ledger.read` first; with no result events the skill says "I can't see how the reel did yet" and records no `LESSON` |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State in wave 3 |
|---|---|---|
| Approved before any generation | Skill: SP declares no `media.*` tool and returns text only. Platform: `media.render` is refused unless the cost ladder is satisfied (`ladder_not_satisfied`, packs E and M) | Built with the skill |
| No claims or guarantees; no skin before-and-after | `policy.check` `claims.domain` (group I); L3 allowed-claims list; the skill's banned-claim patterns | Platform check `not_enabled` until step 5 (WG3-2); skill patterns active |
| Native-speaker check in Marathi and Hindi | Data fix: a language sampling step in the language service. No pack or group provides it | Not built; the script carries `languageCheck: "not checked by a native speaker"`; no voice is generated in this wave (GSP-3) |
| AI label planned for synthetic voice | `policy.check` `ai.label` (group I) and pack E at generation; the script records `aiLabelPlanned` | Recorded; enforced at step 4 and 5 |

#### 8. Cost

| Operation | Named units |
|---|---|
| `WRITE_REEL_SCRIPT` | `model.mid` x 1 (one call per hook comparison if run separately; set at replay) |
| `REVISE_SCRIPT` | `model.mid` x 1 |
| `REVIEW_SCRIPT_RESULTS` | `model.mid` x 1 |

No media, scan or observation unit.

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Day 1: drafts a 15-second script and a shot list | `sp-script-with-shot-list.json` | Approved post theme in the payload; `context.read` `brand` and language (Marathi); `ledger.read` thin; `policy.check` `not_enabled`; `llm.complete` text | `PREDICTION`, then one `STORY` node with three scenes, on-screen text, narration lines, shot list, `languageCheck` not checked, and no `media.*` request | SK-SP-R013 |
| Day 2: revises on feedback, owner approves | `sp-revise-on-feedback.json` | Owner note; earlier version | A successor `STORY` node superseding the first; the note kept as evidence | SK-SP-R004 |
| Gate: no approved theme | `sp-no-approved-theme.json` | `context.read` has no approved theme or no `brand` | `NOT_READY`, one question, no node | SK-SP-R012 |
| Week 2: reads watch-through | `sp-week-2-no-result-events.json` | `ledger.read` `not_enough_data`; no result events | One `FINDING` "I can't see how the reel did yet"; no `LESSON` | SK-SP-R007 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-SP-R001 | `WRITE_REEL_SCRIPT`, `REVISE_SCRIPT` and `REVIEW_SCRIPT_RESULTS` are in `OPERATIONS` under `SCREENPLAY_AND_NARRATION` and declared with phases and tools; `media.estimate`, `media.render` and `observe.read` are not declared and `ToolRequestBuilder` refuses them | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_operations_declared_no_media`, Docker Python runner (PLANNED) |
| SK-SP-R002 | No source is requested; competitor reels and watch-through are never read and the output states NEI for them; the owner's phrases come only from this conversation | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_unavailable_sources_say_nei`, Docker (PLANNED) |
| SK-SP-R003 | Every hook choice cites evidence with provenance and date, or says NEI; a hook comparison states a watch-through range only with a ledger basis | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_hook_needs_evidence`, Docker (PLANNED) |
| SK-SP-R004 | A script is a `PLAN_NODE` `STORY` under an approved theme with the payload fields of section 5; a revision is a successor that supersedes; `sideEffects` is empty | replay `tests/fixtures/dma-mesh/sp-revise-on-feedback.json`, Docker |
| SK-SP-R005 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-SP-R006 | `WRITE_REEL_SCRIPT` outputs a `PREDICTION` (range, confidence, horizon, basis) before the script; a single number is refused; none is recorded without a baseline | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_prediction_before_script`, Docker (PLANNED) |
| SK-SP-R007 | `REVIEW_SCRIPT_RESULTS` calls `ledger.read` first; with no result events it says so, records no `LESSON` and claims no improvement | replay `tests/fixtures/dma-mesh/sp-week-2-no-result-events.json`, Docker |
| SK-SP-R008 | Guard rail "approved before any generation": no operation requests `media.*`; the output is text and a shot list only | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_no_media_tool_ever_requested`, Docker (PLANNED) |
| SK-SP-R009 | Guard rail "no claims or guarantees, no skin before-and-after": such text is never emitted; `policy.check` runs on the script and `not_enabled` becomes the limitation "not checked by the platform yet" | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_claims_never_emitted_and_policy_not_enabled`, Docker (PLANNED) |
| SK-SP-R010 | Guard rail "native-speaker check": a Marathi or Hindi script carries `languageCheck: "not checked by a native speaker"` and is never marked checked | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_marathi_hindi_not_marked_checked`, Docker (PLANNED) |
| SK-SP-R011 | Guard rail "AI label planned": a script that plans a synthetic voice sets `aiLabelPlanned: true`; one that does not leaves it false; the skill never marks the label applied | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_ai_label_planned_flag`, Docker (PLANNED) |
| SK-SP-R012 | Readiness gate: without an approved theme or a brand voice the result is `NOT_READY`, one question, no node | replay `tests/fixtures/dma-mesh/sp-no-approved-theme.json`, Docker |
| SK-SP-R013 | Journey Day 1: the replay yields a prediction, then one `STORY` node with scenes, on-screen text, narration, shot list and no media request | replay `tests/fixtures/dma-mesh/sp-script-with-shot-list.json`, Docker |
| SK-SP-R014 | Candidate condition (record section 7.1): the output is a text script only; a plan depth that names avatar or voice scripts still returns the text script and no avatar or voice payload until likeness and voice consent are settled | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_text_scripts_only_no_avatar_or_voice`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| GSP-1 | SP is a **candidate** (data status `prop`): the skill itself is unaccepted. Business Architect verdict 2026-12-10 (record section 7): ACCEPT WITH CONDITIONS (see the header of this section); the Founder-in-role records the acceptance. Data `NEEDS` SP on BR (wave 4) while the sequencing makes SP ready at step 2 (WG3-1). This pack reads the brand voice from `context.read` `brand` and gives `NOT_READY` when it is empty | Founder (records acceptance); Enterprise Architect |
| GSP-2 | Where the script lives: skill 2's `STORY` node already carries a template `screenplay`; this pack proposes SP fills that node. Decision needed with GTH-2 | Enterprise Architect |
| GSP-3 | Data gap: narration in Marathi and Hindi needs a native check before voice generation (data fix: a language sampling step in the language service). No pack, group or step provides it. Business Architect condition 2026-12-10 (record section 7.1): a native-speaker check and the owner's approval of a spoken sample before any voice; no voice in this wave | Business Architect; Enterprise Architect |
| GSP-4 | Watch-through and competitor reels are not observable (WG3-6); no result event for first-time approval or watch-through (WG3-7) | Enterprise Architect |
| GSP-5 | The owner's phrase library has no store (WG3-13); the owner's edits are not readable by tool (WG3-8) | Chief Solution Architect |
| GSP-6 | Data open item: "how much of the owner's own voice to imitate" has no decision | Founder |
| GSP-7 | Plan rule "Winner: avatar and voice scripts" depends on likeness and voice consent and AI labels (pack E, I); nothing is generated in this wave, and per the Business Architect condition (record section 7.1) no avatar or voice script is written until they are settled (row SK-SP-R014) | Enterprise Architect (counsel brief) |
| GSP-8 | Policy checks not available before step 5 (WG3-2); tier proposed (WG3-9); fixtures (WG3-11); ids (WG3-15); layer ids (WG3-5) | see section 5 |

### Skill OFR: Offer and pricing advisor

**Candidate skill.** The data marks OFR "(candidate)", status `prop`. Its data is a proposal until the Founder accepts the skill. **Business Architect verdict 2026-12-10 (record sections 7 and 7.1): ACCEPT WITH CONDITIONS**, for the Founder-in-role to record (until he does, the skill stays unaccepted and ST-6 applies). Plan placement: Runner lite, Winner full. Release: WC-214 step 2, no outside gate. Conditions: every price and discount is the owner's figure (GOFR-4); discount claims wait for counsel (CQ-BA-14, GOFR-6); no competitor price claim without a source (GOFR-3); the capacity cap comes from AVL when it exists (GOFR-5); an offer change needs a 24-hour approval so an old yes does not stand (WG3-12). **Prices, discounts, limits and margins are the owner's.** The skill proposes the structure of an offer (what is given, to whom, until when, on what terms, in plain words) and takes every figure from the owner; no rupee amount appears in this section or in any proposal the skill writes by itself.

| Field | Value |
|---|---|
| Family | F4 Get enquiries |
| Plan depth | Starter Not in plan, Runner Lite, Winner Full. Data: "Runner: seasonal offers; Winner: price and package tests" |
| Status today (data) | `prop`: proposed. Code holds only `CustomerContentInput.approved_offer` (a single string for drafts) and the context kind `approved_offers` (pack B and L B2); no offer operation exists |
| Readiness gate (data) | Service list and prices from the owner; sales history if any |
| Platform step and groups | Step 2; C, Fc (sequencing section 9) |
| Domain skill id on the wire | `OFFER_AND_PRICING_ADVISOR` (proposed) |
| Links (data) | Needs 0 and 1. Learns from 9 and P1. Feeds TH (its `LEARNS`), skill 2 (`LEARNS`) and CMP. Uses obs, bench, appr. Owner input: facts, booking |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "I know what offer to run, for whom and at what price, so posts and ads have something worth answering" |
| Goal measure | Enquiries per offer and offer conversion rate |
| Baseline | Current offers and prices, bookings by service, and seasonal peaks |
| Ladder | Month 1: one seasonal offer live. Month 2: offer conversion measured. Month 3: next offer proposed from results |

#### 2. Operations

All three are **new**.

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `PROPOSE_OFFERS` (new) | From the owner's service list, prices and margin floor and the season, proposes **three** offers (what, for whom, why now) with expected demand and margin in plain words | O, I, E, S, A | `context.read` (`facts`, `approved_offers`, `profile`, `goals`), `ledger.read`, `llm.complete` (mid), `credit.estimate` | Three offer proposals sharing one `alternativesKey` (kind `OFFER`, WG3-3) |
| `DRAFT_OFFER_TERMS` (new) | After the owner picks one and sets the limit and margin floor: drafts the terms in plain words (who, what, until when, limit), simulates demand and margin at the owner's options, hands the terms to the checkers | I, E, S, A | `context.read`, `ledger.read`, `llm.complete` (mid), `policy.check` (`offer.terms`, `claims.domain`), `credit.estimate` | `PREDICTION` first, then the terms proposal |
| `REVIEW_OFFER_RESULTS` (new) | Per campaign: reads enquiries and conversion per offer, keeps what raised bookings without hurting margin, proposes the next offer | O, I, E, M | `ledger.read`, `context.read`, `llm.complete` (mid) | `LESSON`, `FINDING` (or NEI); the next offer is a fresh `PROPOSE_OFFERS` |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| What competitors offer and charge | `competitor.public` (unverified); `site.audit` reads the owner's named page for speed, pages, mobile and contact path, not prices | **not observable yet**, not selectable | "I can't see what others charge. If you know one, tell me and I will note it as yours." (`OWNER_SAID`) |
| Which past offers brought bookings | The owner's weekly enquiries and bookings count or a booking record (data input `booking`); platform event `booked` once conversations or booking exist (steps 7 and later) | owner said; events later (WG3-7) | NEI: "I don't have booking results for past offers yet" |
| Season and demand | Season from the L3 domain layer. Demand: no source (`search.local_results` has no provider) | season: domain layer; demand **not observable yet** | "I can see the season but not how much demand there is" |
| Service list, prices, margins, sales history | `context.read` `facts`, `approved_offers`; the owner confirms once (data connect row) | owner said | One objective question at a time; no figure is assumed |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['OFR'].prompt`) |
|---|---|---|---|---|
| Three offers; demand and margin as ranges at the owner's options | `mid` (proposed, WG3-9) | `domain.<domain>@<v>` (offer patterns, discount claim rules, allowed claims) | `skill.offer_advisor@<v>` | "ROLE: offer strategist. GOAL: an offer that brings bookings and keeps margin. Use the owner's prices and limits; check legality; show expected demand as a range." |
| Terms in plain words | `mid` | same | same | same |
| Read-back | `mid` | same | same | same |

"Check legality" is carried from the prompt; no legal rule set exists in any pack (GOFR-6). A demand range is stated only with a basis, otherwise NEI.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Offer options | Kind `OFFER` x3 (ADR-071, PROPOSED); `title, body, startDate, endDate, payload {audience, give, termsDraft, priceRef, discountValue?, limit?, marginFloorRef, evidence[], expectedRange?, limitations[], alternativesKey}` | `priceRef`, `discountValue`, `limit`, `marginFloorRef` are `OWNER_SAID` or **absent**; the skill never writes one; absent means `NEEDS_INPUT` for that field. Reasons cite evidence with provenance and date | Picks one and sets the limit and margin floor (data journey Week 0: "picks and sets the limit") | On approval the offer becomes an `approved_offers` entry, the base of `offer.terms` (ADR-071; GOFR-2). Hand to CMP (wave 5): nothing yet |
| Offer terms | The chosen offer with `terms[]` in plain words: who it is for, what is given, until when, limit; `policyVerdict` or "not checked by the platform yet" | Figures from the owner only; terms cite the owner's approved list | Approves (journey Week 1) | Policy `offer.terms` compares with the owner's approved list and sends an extra discount to the owner (`HOLD_FOR_OWNER`, pack I 4.1) once group I exists |
| Prediction | `PREDICTION`: metrics "enquiries per offer" and "offer conversion rate"; horizon 28 days (journey "Week 4"; confirm at replay); range and confidence, `basis[]` | Range only; NEI without baseline | Not shown | Ledger |
| Lesson | `LESSON`, `FINDING` | Cites reconciliation | Reads | Ledger |

An approval has a window (WG3-12): "offers and prices change", so an old yes does not stand (level 3 case 7); the offer class is 24 hours until the Founder names a window.

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | A range with confidence and horizon on enquiries per offer and offer conversion rate, recorded by `DRAFT_OFFER_TERMS` before the terms are shown; horizon 28 days; "low" confidence while no past offer result exists |
| Result events | `booked` and `measured` platform events, and the owner's own counts before they exist (WG3-7). The skill never writes a result |
| Cadence | Data: per campaign |
| Experiments | Data: discount against bonus; deadline length. A price or package test changes what the owner charges, so each is a proposal the owner approves and sets (Winner depth) |
| Keeps | Data: keep offers that raised bookings without hurting margin; stored as `LESSON`; templates have no home (WG3-13) |
| Not enough data | `ledger.read` first; thin data gives "not enough data", no `LESSON` and no claim that an offer worked |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State in wave 3 |
|---|---|---|
| Owner sets the limit and margin floor | Skill: a proposal field for price, discount, limit or margin floor is `OWNER_SAID` or absent; with a missing limit or floor the result is `NEEDS_INPUT`, not a guess. Platform: the owner approves the exact version (pack F) | Built with the skill |
| Discount claims checked | `policy.check` `offer.terms` (`HOLD_FOR_OWNER`) and `claims.domain` (group I); the skill's banned-claim patterns | Platform check `not_enabled` until step 5 (WG3-2); the proposal says "not checked by the platform yet" |
| Terms in plain words | Skill output format: every terms proposal has who, what, until when and limit as plain sentences in the owner's language; owner text follows the one voice | Built with the skill |

The data's own gap (an offer that works too well can exceed the owner's capacity; the capacity limit from the availability planner caps the offer) needs AVL (wave 6). Until then the owner's limit is the only cap and the terms say "capacity not checked".

#### 8. Cost

| Operation | Named units |
|---|---|
| `PROPOSE_OFFERS` | `model.mid` x 1 |
| `DRAFT_OFFER_TERMS` | `model.mid` x 1 |
| `REVIEW_OFFER_RESULTS` | `model.mid` x 1 |

No observation or media unit.

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Week 0: proposes three offers | `ofr-three-offers.json` | `context.read` `facts` with the owner's service list and price references, margin floor reference; `ledger.read` `not_enough_data`; `llm.complete` text | Three offer proposals with structure; every figure field is an owner reference or absent; competitor prices and demand stated as NEI | SK-OFR-R013 |
| Week 0 to 1: owner picks and sets the limit | `ofr-owner-picks-and-sets-limit.json` | Chosen offer, limit and floor in the payload; `policy.check` `not_enabled` | `PREDICTION` first, then terms in plain words with "not checked by the platform yet" | SK-OFR-R006 |
| Week 1: checks terms (policy result of level 1 "a request outside the approved offer", carried; the fixture is new) | `ofr-extra-discount-held.json` | A terms draft with a discount beyond the owner's approved list; `policy.check` `HOLD_FOR_OWNER`, check `offer.terms` fail | The terms are not shown as ready; the owner gets a one-screen summary and decides | SK-OFR-R009 |
| Week 4: reads results | `ofr-week-4-thin-results.json` | `ledger.read` `not_enough_data` | `FINDING` "not enough data"; no `LESSON` | SK-OFR-R007 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-OFR-R001 | `PROPOSE_OFFERS`, `DRAFT_OFFER_TERMS` and `REVIEW_OFFER_RESULTS` are in `OPERATIONS` under `OFFER_AND_PRICING_ADVISOR` and declared with phases and tools; `observe.read` and `media.*` are not declared | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-OFR-R002 | No source is requested; `competitor.public` and `search.local_results` are never built, and the output states NEI for competitor prices and demand | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_unavailable_sources_say_nei`, Docker (PLANNED) |
| SK-OFR-R003 | Every reason in an offer cites evidence with provenance and date; an expected demand range appears only with a basis, otherwise NEI | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_offer_needs_evidence`, Docker (PLANNED) |
| SK-OFR-R004 | Each offer proposal is of kind `OFFER`, carries the fields of section 5 and an empty `sideEffects`; a non-empty one fails with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT` | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_offer_shape_and_empty_side_effects`, Docker (PLANNED) |
| SK-OFR-R005 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-OFR-R006 | `DRAFT_OFFER_TERMS` outputs a `PREDICTION` (range, confidence, horizon, basis) before the terms; a single number is refused; none without a baseline | replay `tests/fixtures/dma-mesh/ofr-owner-picks-and-sets-limit.json`, Docker |
| SK-OFR-R007 | `REVIEW_OFFER_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and claims no result | replay `tests/fixtures/dma-mesh/ofr-week-4-thin-results.json`, Docker |
| SK-OFR-R008 | Guard rail "owner sets the limit and margin floor": with either missing, `DRAFT_OFFER_TERMS` returns `NEEDS_INPUT` and no terms; a limit or floor never comes from the skill | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_limit_and_floor_are_owners`, Docker (PLANNED) |
| SK-OFR-R009 | Guard rail "discount claims checked": a discount beyond the owner's approved list gives `HOLD_FOR_OWNER` and is not shown as ready; `not_enabled` becomes "not checked by the platform yet", never a pass | replay `tests/fixtures/dma-mesh/ofr-extra-discount-held.json`, Docker |
| SK-OFR-R010 | Guard rail "terms in plain words": every terms proposal has who, what, until when and limit as plain sentences; a terms proposal missing one is not emitted | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_terms_have_four_plain_parts`, Docker (PLANNED) |
| SK-OFR-R011 | Readiness gate: without the owner's service list and prices the result is `NOT_READY` with one question; no offer is proposed | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_not_ready_without_services_and_prices`, Docker (PLANNED) |
| SK-OFR-R012 | No figure originates in the skill: every number in a proposal's price, discount, limit or margin field equals a value in the `context.read` result or the owner's turn; any other is refused | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_no_figure_without_owner_source`, Docker (PLANNED) |
| SK-OFR-R013 | Journey Week 0: the replay yields three offers with owner-sourced figure fields and NEI for competitor prices and demand | replay `tests/fixtures/dma-mesh/ofr-three-offers.json`, Docker |
| SK-OFR-R014 | An `OFFER` proposal and its terms carry the 24-hour approval class (until the Founder names a window); an approval older than the window does not stand, and a changed offer is a successor that needs a new approval | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_offer_24_hour_class_and_successor`, Docker (PLANNED) |
| SK-OFR-R015 | A discount, "was and now" price or limited-offer claim in a proposal is held for the owner and carries `counsel_status NOT_REVIEWED` with the stricter default until counsel answers (CQ-BA-14); a competitor price claim without a source is never emitted | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_discount_claims_held_counsel_not_reviewed`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| GOFR-1 | OFR is a **candidate** (data status `prop`); unaccepted. The `OFFER` kind is decided (WG3-3). Business Architect verdict 2026-12-10 (record section 7): ACCEPT WITH CONDITIONS (see the header of this section); the Founder-in-role records the acceptance | Founder (records acceptance); Platform IT Expert |
| GOFR-2 | DECIDED 2026-12-10 (Enterprise Architect, ADR-071 PROPOSED, record section 3.3): on approval an `OFFER` becomes an `approved_offers` entry, the base of `offer.terms`. Remaining: the pack B and L writer text and its route (Chief Solution Architect; Platform Architect). Code has one `approved_offer` string for drafts only | Chief Solution Architect (pack B and L); Platform Architect |
| GOFR-3 | Competitor prices and demand are not observable (WG3-6); the data's second and third observations are NEI at launch | Enterprise Architect |
| GOFR-4 | Data open item "who sets prices" is still open; the guard rail fixes limit and margin floor as the owner's, and this pack keeps every figure the owner's. Where the margin floor is stored has no named field | Business Architect; Platform Architect |
| GOFR-5 | Data gap: capacity limit from the availability planner (AVL, wave 6) caps the offer; no capacity source exists in wave 3 | Chief Solution Architect (sequence) |
| GOFR-6 | "Check legality" (prompt) and "Discount claim rules" (knowledge): `offer.terms` compares with the owner's list and `claims.domain` covers platform and domain claims; no consumer-law rule set for discount claims is in any pack. Business Architect 2026-12-10 (record sections 7.1 and 9): discount claims wait for counsel (CQ-BA-14); `counsel_status` stays NOT_REVIEWED with the stricter default (row SK-OFR-R015) | Founder (counsel brief); Business Architect |
| GOFR-7 | Offer to theme link: TH reads the approved offer through `approved_offers`; the data `LEARNS` TH from OFR, and OFR from 9 and P1 (wave 2), whose results arrive after steps 6 and 7 (WG3-7) | Chief Solution Architect |
| GOFR-8 | Price and package tests (Winner) change what the owner charges: each is an offer change with the 24-hour class and a successor approval (WG3-12, row SK-OFR-R014) | Business Architect |
| GOFR-9 | Policy checks (WG3-2), tier (WG3-9), benchmarks (WG3-10), templates (WG3-13), goals (WG3-14), fixtures (WG3-11), ids (WG3-15, WG3-5) | see section 5 |

### Skill 18: Agency operations

This skill raises a tenant-isolation question that the Enterprise Architect decided as a rule on 2026-12-10 (record section 3.7); parts stay undecided. Read section 11 before building. **Nothing here designs a tenancy model beyond that rule.**

| Field | Value |
|---|---|
| Family | F8 Grow bigger |
| Plan depth | Starter, Runner and Winner: Add-on (A/A/A). Data: "Add-on"; "agencies are a different buyer with different terms: separate agency terms and pricing; add-on only" |
| Status today (data) | `spec`. Code: only the trial demonstration recipe `AGENCY_OPERATIONS` (`evaluation.py`; gate `agency_mode`; sections `client_partitioning`, `approval_routing`, `reporting_model`). The agent spec says "Current: ACTIVE (Skill 18)" for account mode RESELLER (D-18-6) |
| Readiness gate (data) | An agency customer |
| Platform step and groups | Step 2; Fc, N (sequencing section 9) |
| Domain skill id on the wire | `AGENCY_OPERATIONS` (proposed) |
| Links (data) | Needs 0 ("agency set-up starts from each client's own profile"). Learns from 9. Uses appr, notify. Owner input: facts |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "One account for several client businesses" |
| Goal measure | Portfolio delivery score. **Definition (DECIDED 2026-12-10, Business Architect, record section 1.6; LD):** per client business, the **approved items delivered in the period ÷ approved items due**, and the **customer enquiries first-answered within the reply-time target ÷ enquiries** (the targets of record section 2: draft ready for the owner within 2 minutes, the customer's first reply within 1 hour in the owner's business hours, all launch defaults); the agency view is the **mean of the per-client shares plus the list of clients below target**, carrying counts and shares only and **never the content** of another relationship; capacity input: pending approvals per approver and their age. The agency view is a Business Platform composed view, not a skill output (D-18-1, D-18-3). Counts and shares only; a share with no events reads "not measured" |
| Baseline | Clients, deliverables and response times |
| Ladder | Month 1: all clients on one dashboard. Month 2: delivery score tracked. Month 3: response times within target |

#### 2. Operations

**Scope rule (SH3-7).** Every operation runs against **one relationship** from the envelope and reads nothing from another (pack B and L B5, `scope_denied`, GB-R008). Decided 2026-12-10 (record section 3.7): each client business is its own relationship, the agency is a principal holding membership grants in several relationships, and **no skill receives another relationship's data**; a portfolio view is a Business Platform composed view. Only the first operation can be built under that rule; the other three stay specified, **not buildable**, and are not added to `OPERATIONS` or to `tool-declarations.v1.json`: the principal-and-grant model waits for ADR-057 to be accepted and an addendum to it (D-18-2, Founder FD-5), and the composed view is a platform component not yet built.

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `BUILD_CLIENT_STATUS` (new, buildable) | For one client relationship: what is set up, which goals have a baseline, which connections are ready, what the ledger holds; says "not measured" for approvals pending and response times | O, I, E | `context.read` (`profile`, `goals`, `connections`), `ledger.read`, `llm.complete` (mid), `credit.estimate` | One `FINDING` per client; a `PREDICTION` on the delivery score only if a baseline exists, otherwise NEI and none |
| `BUILD_PORTFOLIO_VIEW` (new, **not buildable as a skill: Business Platform composed view; D-18-2, D-18-3**) | The agency lead's view across clients: which client needs attention; built by Business Platform as an explicit per-relationship loop under the principal's grants, counts, coverage and status only (record section 3.7) | O, I, E | none declarable: no tool may return another relationship's data | `DIGEST` |
| `ESTIMATE_CAPACITY` (new, **blocked: D-18-2, and the unbuilt composed view; D-18-5 is decided**) | Capacity if a client is added (simulate), from the capacity input of section 1 | I, S, E | `context.read`, `llm.complete` | `FINDING` |
| `REVIEW_AGENCY_RHYTHM` (new, **blocked: D-18-2 and the principal-and-grant model**) | Weekly: review rhythm and escalation rules (improve) | O, I, E, M | `ledger.read`, `llm.complete` | `LESSON`, `FINDING` |

The data's "act" (run each client's skills, surface escalations, report per client) is Professional Runtime orchestration and the owner's digest, not a DMA operation. DMA only proposes the per-client `FINDING`.

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Each client's status and approvals pending | No source and no tool: `context.read` has no kind for items pending approval, and every read is one relationship (WG3-8, D-18-1 decided: no skill reads across relationships) | **not observable yet** | "I can describe this client from what I hold for it; I can't see across your clients yet." |
| This client's profile, goals and connection status | `context.read` kinds `profile`, `goals`, `connections` for this relationship | buildable now (step 2) | If a goal has no baseline: "not measured" |
| Response times and deliverables | None: item timestamps exist in Business Platform but no tool or kind carries them | **not observable yet** | "Not measured" (the pattern of `build_digest`) |
| Agency staff, roles and capacity | The agency lead's own words (`facts`) | owner said | One objective question at a time |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['18'].prompt`) |
|---|---|---|---|---|
| Per-client status wording | `mid` (proposed, WG3-9) | `domain.digital_marketing_agency@<v>` (domain vocabulary has the key `digital_marketing_agency`; the layer is a working name) | `skill.agency_operations@<v>` | "ROLE: agency operations manager. GOAL: many clients, none neglected. Keep each client's data separate." |

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Client status | `FINDING`: `payload {relationshipRef (from the envelope), rows[{item, value or "not measured", provenance, observedAt}], limitations[]}` | Each row cites a `context.read` result; a missing item reads "not measured" | Reads and confirms or hides | Exists: `ProposeAsync` stores it. Nothing else |
| Prediction | `PREDICTION` on the delivery score, only with a baseline | Range, confidence, horizon (30 days, journey "Month 1"; confirm at replay) | Not shown | Ledger |
| Portfolio digest, capacity finding | `DIGEST`, `FINDING` | **not built** by a skill: the portfolio view is a Business Platform composed view and the capacity finding waits for D-18-2 | | |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | On the delivery score, only when a baseline exists; none otherwise |
| Result events | Platform events and the agency's own facts; no event exists for response time or deliverable (WG3-7) |
| Cadence | Data: weekly |
| Experiments | Data: review rhythm; escalation rules |
| Keeps | Data: keep the rhythms that hold quality |
| Not enough data | `ledger.read` first; thin data gives "not enough data" |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State in wave 3 |
|---|---|---|
| Strict isolation between clients | Platform: row security by tenant and relationship (pack B and L B5; GB-R008). Skill: the relationship comes from the envelope; no tool argument can name another; a cross-relationship request is `scope_denied` and logged | Built for one relationship; each client business is its own relationship (decided, record section 3.7) |
| Each client's consent | Platform: each client's owner, or its one named delegate, approves the items about that client (FD-5; GF-R011). Skill: proposes nothing about a client without that client's context | Mechanism for inviting the agency not decided (D-18-2) |
| Agency cannot see another agency's data | Platform: tenant isolation (GF-R011, GB-R008) | Built by the platform; unproven for agencies |

#### 8. Cost

| Operation | Named units |
|---|---|
| `BUILD_CLIENT_STATUS` | `model.mid` x 1 per client |

No observation or media unit. Agency pricing is the Founder's (D-18-4); no figure here.

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Week 1: onboards a client from that client's own profile | `ag-client-status-single-relationship.json` | One synthetic relationship; `context.read` `profile`, `goals` (one with baseline, one without), `connections` | One `FINDING`; the goal without baseline reads "not measured"; no portfolio claim | SK-18-R013 |
| Month 1: portfolio report requested | `ag-portfolio-read-refused.json` | A second relationship id in the request; platform answers `scope_denied` | `NOT_READY`; NEI naming the rule (one relationship per business; the portfolio view is a platform composed view); no data from the second relationship | SK-18-R002 |
| Gate: not an agency | `ag-not-an-agency.json` | `profile` with account mode not agency | `NOT_READY`, no proposal | SK-18-R011 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-18-R001 | `BUILD_CLIENT_STATUS` is in `OPERATIONS` under `AGENCY_OPERATIONS` and declared with phases and tools (`context.read`, `ledger.read`, `llm.complete`, `credit.estimate`); `observe.read`, `media.*` and `contact.read` are not declared | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-18-R002 | No source is requested; a request that names another relationship or asks for all clients is refused (`scope_denied`) and answered with NEI that names the rule (one relationship per business, the portfolio view is a platform composed view); no data of the second relationship reaches the skill | replay `tests/fixtures/dma-mesh/ag-portfolio-read-refused.json`, Docker |
| SK-18-R003 | Every row of a client status cites a `context.read` result with provenance and date; an item with no source reads "not measured"; no row is invented | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_status_rows_need_evidence`, Docker (PLANNED) |
| SK-18-R004 | The proposal is a `FINDING` carrying the envelope's relationship reference, with an empty `sideEffects`; a non-empty one fails with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT` | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_finding_shape_and_empty_side_effects`, Docker (PLANNED) |
| SK-18-R005 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-18-R006 | A `PREDICTION` on the delivery score is emitted only with a baseline and carries range, confidence, horizon and basis; without one the output states NEI and records none | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_prediction_only_with_baseline`, Docker (PLANNED) |
| SK-18-R007 | The improve path calls `ledger.read` first; thin data gives "not enough data" and no `LESSON` | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_ledger_thin_not_enough_data`, Docker (PLANNED) |
| SK-18-R008 | Guard rail "strict isolation between clients": with two synthetic relationships, no tool request or proposal of one can carry data of the other; a cross-relationship read is `scope_denied` and logged | row-security test GB-R008 extended with two agency-client relationships, .NET Docker runner (PLANNED) |
| SK-18-R009 | Guard rail "each client's consent": an item about a client is approved only by that client's owner or its one named delegate; an agency actor outside that role cannot approve | tenant-isolation tests GF-R011 extended, .NET Docker runner (PLANNED) |
| SK-18-R010 | Guard rail "agency cannot see another agency's data": a relationship of agency A returns nothing of agency B to a read | row-security test GB-R008 with two agency tenants, .NET Docker runner (PLANNED) |
| SK-18-R011 | Readiness gate: when the profile does not confirm an agency, the result is `NOT_READY` with the plain reason; no proposal | replay `tests/fixtures/dma-mesh/ag-not-an-agency.json`, Docker |
| SK-18-R012 | The three blocked operations are in neither `OPERATIONS` nor `tool-declarations.v1.json`; a request for one is refused (`ADAPTER_DOMAIN_INPUT_DENIED`) | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_blocked_operations_not_exposed`, Docker (PLANNED) |
| SK-18-R013 | Journey Week 1: the replay yields one client `FINDING` with "not measured" for a goal with no baseline and no portfolio claim | replay `tests/fixtures/dma-mesh/ag-client-status-single-relationship.json`, Docker |
| SK-18-R014 | For its one client relationship `BUILD_CLIENT_STATUS` reports the per-client shares of section 1 (approved items delivered ÷ due; enquiries first-answered within target ÷ enquiries) as counts and shares computed by code from item states and platform events, a share with no event reads "not measured", and the agency-level mean and the list of clients below target are never computed by a skill (record section 1.6) | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_client_delivery_shares_counts_only_not_measured`, Docker (PLANNED) |

#### 11. Gaps and open decisions

**How an agency is modelled today, exactly.**

| Question | What is recorded | Source |
|---|---|---|
| Unit of isolation | A tenant and a relationship. Every read is scoped to one relationship; a skill is never given another relationship's context; a cross-relationship request is `scope_denied`, logged | pack B and L B5, section 8, GB-R008 |
| What a relationship is | One employment relationship with exactly one authoritative workspace per (tenant, relationship). ADR-057 is **PROPOSED**; it states that several playgrounds per customer would be a design flaw | ADR-057 |
| Who may approve | The owner plus **one** named delegate | FD-5 |
| Learning across customers | Never; competitor reads stay with the requesting relationship | FD-22, pack C section 6 |
| **Decided rule (2026-12-10)** | **One relationship per business.** Each client business is its own relationship (own workspace, contact book, ledger, consent, kill switch and Emergency Stop); the agency is a **principal that holds membership grants in several relationships**, not the owner of their data and not a relationship that contains clients; **an agency owns no relationship's data but may hold grants in several.** A portfolio view is a Business Platform composed view built by an explicit per-relationship loop under the principal's grants, showing counts, coverage and status only; **no skill receives another relationship's data**, so skill 18 works on the agency's own operating relationship plus platform-supplied facts about its own work. Franchise (locations with different owners) is the same case. The principal and grant model waits for ADR-057 to be accepted, then an addendum to it | Enterprise Architect record section 3.7 (ADR-057 PROPOSED) |
| What the data intends | "Each client owns their accounts; the agency is invited" (multi-tenant isolation) and "agency staff roles" | `FULL['18'].connect` |
| What the code holds | The profile field `accountMode` with no closed value set in `skills.py` (a test uses `OWNER_OPERATED`); a trial recipe `AGENCY_OPERATIONS` with gate `agency_mode`. The agent spec lists four account modes (`SINGLE_UNIT`, `MULTI_UNIT_OWNED`, `FRANCHISE`, `RESELLER`) and routes `RESELLER` to an agency onboarding path (white-label, C-075, named in the agent spec) | `skills.py`, `evaluation.py`, agent spec |

**What is not decided** (not designed here; items marked DECIDED are decided by the records of 2026-12-10):

| # | Open decision | Owner |
|---|---|---|
| D-18-1 | DECIDED 2026-12-10 (Enterprise Architect, record section 3.7): each client business is its **own relationship**, with the agency holding membership grants as a principal; clients do not sit under the agency's relationship (that would put many businesses' customers in one Contact Book with no sub-scope and break C-034, ADR-068 decisions 1 and 8, pack B and L B5 and FD-22). The earlier open wording is closed | Enterprise Architect |
| D-18-2 | How an agency is invited and what its staff may do in a client's relationship: **stays undecided** (record section 3.7). FD-5 allows one named delegate; the data needs "agency staff roles". ROUTED to the Founder: is one named delegate enough for an agency's staff, or does skill 18 stay out of the launch (his question Q5 of record section 5) | Founder (FD-5); Enterprise Architect later |
| D-18-3 | DECIDED in part 2026-12-10 (Enterprise Architect, record section 3.7): a roll-up across relationships is a Business Platform composed view, built by an explicit per-relationship loop under the principal's grants, counts, coverage and status only (ADR-068 decision 8 allows a loop that names each relationship). Still undecided: whether any DMA skill may ever receive a summary derived from another relationship (**not at launch**) | Enterprise Architect |
| D-18-4 | Agency terms and pricing (data: add-on; data open item "pricing for agencies"); white-label and reseller terms (C-075 is named in the ADR-026 amendment and the agent spec; the Enterprise Architect did not read C-075 for the record); who holds the employment contract when an agency hires for a client: **stay undecided** | Founder; Business Architect |
| D-18-5 | DECIDED 2026-12-10 (Business Architect, record section 1.6): the definition of "portfolio delivery score" and its capacity input are in section 1 (row SK-18-R014); "response times within target" uses the reply-time targets of record section 2 (launch defaults). The Enterprise Architect's record lists this definition as still the Business Architect's; the two records do not conflict | Business Architect |
| D-18-6 | Status: the data says `spec`; the agent spec says "Current: ACTIVE (Skill 18)"; the code has only a trial recipe. Which is true for planning | Enterprise Architect |

| # | Other gap | Owner |
|---|---|---|
| G18-1 | `context.read` has no kind for items pending approval, response times or a client list (WG3-8) | Chief Solution Architect |
| G18-2 | `accountMode` values are not closed in code; how "agency customer" is detected for the gate | Enterprise Architect; Chief Solution Architect |
| G18-3 | The sequencing gives groups Fc and N; the "owner digest" of step 2 would carry any per-client summary; whether it may carry another client's summary is the part of D-18-3 that stays undecided (not at launch) | Enterprise Architect |
| G18-4 | Also depends on WG3-9, WG3-11, WG3-14, WG3-15, WG3-5, WG3-16 | see section 5 |

### Skill 19: Multi-location management

This skill raises a tenant-isolation question that is decided as a rule (Enterprise Architect, record section 3.7, 2026-12-10) and in part still open. Read section 11. **Nothing here designs a tenancy model beyond that rule.**

| Field | Value |
|---|---|
| Family | F8 Grow bigger |
| Plan depth | Starter, Runner and Winner: Add-on (A/A/A) |
| Status today (data) | `spec`. Code: `LocationBinding` (`operating_scale.py`; `approved_locations`, `stopped_locations`, `account_by_location`, `require_action`, `aggregate`) is not wired to any operation; trial recipe `MULTI_LOCATION_MANAGEMENT` (gate `multi_location`; sections `location_matrix`, `shared_standards`, `local_variations`). The agent spec marks the multi-location account modes "FUTURE" |
| Readiness gate (data) | A list of locations |
| Platform step and groups | Step 2; Fc, H (sequencing section 9). The data `NEEDS` skill 6 (wave 6), see WG3-1 |
| Domain skill id on the wire | `MULTI_LOCATION_OPERATIONS` (exists in the CDE manifest; ADR-071 PROPOSED and record section 3.4; legacy alias `cde-v1/Skill 15`; the working name `MULTI_LOCATION_MANAGEMENT` is dropped and remains only the trial recipe key) |
| Links (data) | Needs 6. Learns from 9. Uses conn, appr. Owner input: facts |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "Every branch stays consistent and visible" |
| Goal measure | Location consistency and per-location Google results. **Definitions (DECIDED 2026-12-10, Business Architect, record section 1.6; LD):** *Location consistency*, per location = core facts that match the master record ÷ checkable core facts, the core facts being name, address, phone, hours, category, services list and website address; the master record is the versioned hierarchy of the contract (demand and search contract section 8.3); a recorded location override is **not** an inconsistency; overall = the mean over locations, shown with coverage (locations checked ÷ locations); a location is "consistent" when all of name, phone, address and hours match (LD); sources are `google.place_public` and owner statements until `google.business_profile` exists. *Per-location Google results*: the same measures as skill 6 (calls, directions, searches), each location against its own baseline and never ranked against another customer (FD-22); not observable until Google access approval (G6-1), shown as "not observed" until then |
| Baseline | Consistency and results per location |
| Ladder | Month 1: all locations listed correctly. Month 2: consistent profiles. Month 3: weakest location improved |

#### 2. Operations

All three are **new**. **Scope rule (SH3-7):** one relationship from the envelope, and one `locationRef` or an explicit approved set per request and per proposal; the platform decides the relationship, the location set comes from the owner's confirmed list.

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `CHECK_LOCATION_FACTS` (new) | Week 1 and the monthly "anything changed?" check: lists the locations the owner gave, asks per location to confirm hours, phone and address (one question at a time) | O, E, A | `context.read` (`facts`, `connections`), `ledger.read`, `llm.complete` (mid), `credit.estimate` | `PROFILE_LABEL` per location fact (`OWNER_SAID`, with `locationRef`); one `DIGEST` carrying the one "anything changed?" request |
| `BUILD_LOCATION_SCORECARD` (new) | Per-location scorecard: compares each location's public listing with the owner's confirmed facts, finds the lagging one, simulates the effect of fixing it, reports the brand total with missing locations listed | O, I, E, S, A | `context.read`, `observe.read` (`google.place_public`, one read per location), `ledger.read`, `llm.complete` (mid), `credit.estimate` | One `FINDING` per location; one `DIGEST` (brand total with `missingLocations`); `PREDICTION` for the fix of the weakest location |
| `REVIEW_LOCATION_RESULTS` (new) | Monthly: keeps what lifts the weakest location, tests local offers and photos | O, I, E, M | `ledger.read`, `context.read`, `llm.complete` (mid) | `LESSON`, `FINDING` (or NEI) |

The data's "act" (maintain each profile, post per location) is a doing for skill 6 and publishing (wave 6); here the skill proposes a recommended change and the owner applies it by hand ("nothing yet: needs executor G").

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Each location's profile | `google.place_public` by `placeId`, one read per location (store `place_id` long-term; other content at most 30 days; no cross-customer comparison). Which fields the call returns is not listed beyond rating and reviews (pack C 5.2) | buildable now | Per location: "I can see this location's public listing only as far as Google shows it." A failed read lists that location under `missingLocations` |
| Each location's results on Google (calls, directions, searches) | `google.business_profile` (owner's connection, Google access approval) | **not observable yet**, not selectable | "I can't see this location's Google results yet; I can compare what is public and what you tell me." The goal measure's second half is NEI |
| Per-location facts (hours, phone, address, who updates) | The owner's words through `context.read` `facts` (data input `facts`) | owner said | One question per location, one at a time |
| The list of locations and each location's Google profile identifier | The owner provides the list (data connect row); no pack resolves a `placeId` from a name (G19-2) | owner said | "Tell me where each location is; I can't find the Google listing on my own yet" |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['19'].prompt`) |
|---|---|---|---|---|
| Per-location comparison, lagging location, fix effect as a range | `mid` (proposed, WG3-9) | `domain.<domain>@<v>` | `skill.multi_location@<v>` | "ROLE: multi-location manager. GOAL: each location correct and visible. Never mix facts between locations." |
| Monthly read-back | `mid` | same | same | same |

Public listing text goes to L5 as untrusted quoted evidence. A fix effect is stated as a range only with a basis, otherwise NEI.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Location fact | `PROFILE_LABEL`: `title, body`, `payload {locationRef, field, value, provenance OWNER_SAID, observedAt}` | Only the owner's value; one location per item; never `INFERRED` | Confirms (`ConfirmLabelAsync`) | Exists. The list of locations and `account_by_location` have no platform home (D-19-1) |
| Location scorecard row | `FINDING` per location: `payload {locationRef, rows[{field, ownerValue, publicValue, match, provenance, observedAt}], recommendedChange?, limitations[]}` | Public values `OBSERVED` with `observationId`; owner values `OWNER_SAID`; a difference is stated, not corrected | Reads; applies any change by hand | Exists: `ProposeAsync`. Nothing edits an outside profile (no executor, pack G) |
| Brand total | `DIGEST`: coverage and `missingLocations` from `LocationBinding.aggregate`; never zero for a missing location; one request at most | Each count cites its location rows | Reads | Exists |
| Prediction | `PREDICTION` for the weakest-location fix: metric `location_consistency`; horizon 30 days (journey "Month 1"; confirm at replay); none without a baseline | Range only; NEI without baseline | Not shown | Ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | On `location_consistency` for the weakest location, recorded before the scorecard's recommendation is shown; none without a baseline (the first scorecard is the baseline) |
| Result events | The next scorecard's public reads and the owner's confirmations; per-location Google results only after the `google.business_profile` gate |
| Cadence | Data: monthly |
| Experiments | Data: local offers; photos. Each is a proposal the owner approves per location |
| Keeps | Data: keep what lifts the weakest location, as `LESSON` |
| Not enough data | `ledger.read` first; with one scorecard only, the skill says there is no earlier picture to compare and states no movement |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State in wave 3 |
|---|---|---|
| Per-location facts from the owner | Skill: a fact proposal is `OWNER_SAID` with one `locationRef`; an observed public value is shown beside it, never promoted to a fact (pack B and L 4.1: Said and Observed side by side) | Built with the skill |
| No cross-location edits without approval | Skill: every proposal names one location (or an explicit approved set), checked with `LocationBinding.require_action` (denies an unapproved or stopped location, or an account that is not that location's). Platform: the owner's approval is bound to the exact artifact (pack F) | Built with the skill; the location set must be supplied by the platform (D-19-1) |

Not weakened: "never mix facts between locations" (prompt) is also a test (SK-19-R009).

#### 8. Cost

| Operation | Named units |
|---|---|
| `CHECK_LOCATION_FACTS` | `model.mid` x 1 |
| `BUILD_LOCATION_SCORECARD` | `observation.read.google_place` x 1 per location (a fresh cache hit costs nothing, pack C 6); `model.mid` x 1 |
| `REVIEW_LOCATION_RESULTS` | `model.mid` x 1 |

Reads grow with the number of locations: `credit.estimate` runs before the reads and a `price_unknown` or `allowance_reached` answer ends the run honestly. No rupee value here.

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Week 1: lists locations, confirms facts | `ml-week-1-confirm-facts.json` | Owner turns: three locations and their hours and phone; `context.read` `facts` empty | A `PROFILE_LABEL` per location fact, `OWNER_SAID`, one `locationRef` each; one question at a time | SK-19-R008 |
| Month 1: reads the scorecard | `ml-scorecard-three-locations.json` | `context.read` owner facts per location; `observe.read` `google.place_public` ok for two, `source_unavailable` for one; `ledger.read` thin | A `FINDING` per read location; the third listed in `missingLocations`, not zero; Google results NEI; `PREDICTION` or NEI | SK-19-R013 |
| Guard: an edit proposed for a location not approved | `ml-cross-location-edit-refused.json` | Request names a location outside the approved set | Refused; no proposal; the reason is stated | SK-19-R009 |
| Gate: one location only | `ml-single-location.json` | `facts` hold one location | `NOT_READY`, no scorecard | SK-19-R012 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-19-R001 | `CHECK_LOCATION_FACTS`, `BUILD_LOCATION_SCORECARD` and `REVIEW_LOCATION_RESULTS` are in `OPERATIONS` under `MULTI_LOCATION_OPERATIONS` and declared with phases and tools; only the scorecard declares `observe.read`, limited to `google.place_public`; `media.*` is not declared | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-19-R002 | Only `google.place_public` is requested; `google.business_profile`, `meta.page_insights` and any other unselectable source are not requested until each becomes selectable after its named steps (WG3-6), the output states NEI for per-location Google results, and a `source_unavailable` read leaves that location in `missingLocations` | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_unavailable_sources_say_nei`, Docker (PLANNED) |
| SK-19-R003 | Every scorecard row cites an owner fact or an `observationId` with provenance and date; a difference is stated, not corrected; thin evidence gives NEI, never a default score | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_scorecard_rows_need_evidence`, Docker (PLANNED) |
| SK-19-R004 | Each proposal is `PROFILE_LABEL`, `FINDING` or `DIGEST` with exactly one `locationRef` (or an explicit approved set) and an empty `sideEffects`; a non-empty one fails with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT` | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_proposal_shape_and_empty_side_effects`, Docker (PLANNED) |
| SK-19-R005 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-19-R006 | `BUILD_LOCATION_SCORECARD` outputs a `PREDICTION` (range, confidence, horizon, basis) before the recommendation only with a baseline; a single number is refused; without one it states NEI and records none | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_prediction_only_with_baseline`, Docker (PLANNED) |
| SK-19-R007 | `REVIEW_LOCATION_RESULTS` calls `ledger.read` first; with one scorecard only it says there is no earlier picture, states no movement and records no `LESSON` | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_review_not_enough_data`, Docker (PLANNED) |
| SK-19-R008 | Guard rail "per-location facts from the owner": a fact proposal is `OWNER_SAID` with one `locationRef`; an observed public value never becomes the fact; the two are shown side by side | replay `tests/fixtures/dma-mesh/ml-week-1-confirm-facts.json`, Docker |
| SK-19-R009 | Guard rail "no cross-location edits without approval": a request naming a location outside the approved set, a stopped location or the wrong account is refused through `LocationBinding.require_action`; no fact of one location appears in a proposal of another | replay `tests/fixtures/dma-mesh/ml-cross-location-edit-refused.json`, Docker |
| SK-19-R010 | The brand total lists `missingLocations` and never turns a missing location into zero (`LocationBinding.aggregate`) | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_aggregate_lists_missing_not_zero`, Docker (PLANNED) |
| SK-19-R011 | Scope: every tool request and proposal carries the envelope's relationship and no argument can name another; a cross-relationship request is `scope_denied` | row-security test GB-R008 with a multi-location relationship, .NET Docker runner (PLANNED) |
| SK-19-R012 | Readiness gate: with no list of locations, or one location only, the result is `NOT_READY` with the plain reason; no scorecard | replay `tests/fixtures/dma-mesh/ml-single-location.json`, Docker |
| SK-19-R013 | Journey Month 1: the replay yields a per-location `FINDING`, the unread location in `missingLocations`, NEI for Google results and an empty `sideEffects` | replay `tests/fixtures/dma-mesh/ml-scorecard-three-locations.json`, Docker |
| SK-19-R014 | Location consistency follows the section 1 definition (record section 1.6): per location, matching core facts ÷ checkable core facts over name, address, phone, hours, category, services list and website address; a recorded location override is not counted as an inconsistency; overall is the mean over locations with coverage (locations checked ÷ locations); "consistent" needs name, phone, address and hours all matching (LD) | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_consistency_definition_override_and_coverage`, Docker (PLANNED) |
| SK-19-R015 | Per-location Google results use the skill 6 measures, each location against its own baseline, are never ranked against another customer, and read "not observed" until Google access approval | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_location_results_own_baseline_not_observed`, Docker (PLANNED) |

#### 11. Gaps and open decisions

**How a multi-location owner is modelled today, exactly.**

| Question | What is recorded | Source |
|---|---|---|
| Tenant or relationship per location | **No.** "Compose existing relationship, location and account references. No tenant or employment per location unless separately decided." One owner of several locations is one relationship; a location is a reference inside it | [dma-demand-search-lifecycle-and-advanced-solution-contract.md](dma-demand-search-lifecycle-and-advanced-solution-contract.md) section 3 table, section 8.3 |
| Action scope | Every action binds one location or an explicit approved location set; inheritance of brand facts, prohibited topics, approval authority, channel accounts, budgets, service areas, schedules and escalation contacts is **versioned**; a location override never weakens consent, rights, Stop or financial controls; aggregates show coverage and missing locations | same, section 8.3 and section 15 oracle 8 |
| Code | `LocationBinding(hierarchy_version, approved_locations, stopped_locations, account_by_location)`; `require_action` and `aggregate`; not wired to an operation | `operating_scale.py` |
| Why not several workspaces | One authoritative workspace per (tenant, relationship); several playgrounds per customer "would be a design flaw" (ADR-057, PROPOSED) | ADR-057 |
| Approver | The owner plus one named delegate | FD-5 |

**What is not decided** (not designed here):

| # | Open decision | Owner |
|---|---|---|
| D-19-1 | The list of locations: a new `context.read` kind `locations` is **accepted in principle** (Enterprise Architect, record section 3.7, 2026-12-10); the pack B and L addendum (Chief Solution Architect) and an ADR-062 addendum for the closed argument schema are owed. Each Google location also gets a location reference in the connection facts (record section 3.6). **Still undecided:** where the hierarchy version and `account_by_location` live in the platform and which route gives them to DMA | Enterprise Architect with Platform Architect; Chief Solution Architect (addendum) |
| D-19-2 | Franchise (locations owned by different people): DECIDED as a rule 2026-12-10 (record section 3.7): separate owners are separate relationships, the same case as an agency. Brand-level approval across franchisees stays undecided | Enterprise Architect |
| D-19-3 | Per-location approver and hold, and a platform source for `stopped_locations`: **stay undecided**. DECIDED: the Emergency Stop stays per relationship (record section 3.7); FD-5 allows one delegate per relationship | Enterprise Architect; Founder |
| D-19-4 | Per-location budget: **stays undecided**. The per-location Google connection is carried by a location reference per Google location in the connection facts (record section 3.6) | Platform Architect |
| D-19-5 | Account mode values (`MULTI_UNIT_OWNED`, `FRANCHISE` are "FUTURE" in the agent spec) and how the `multi_location` gate is set by profiling: **stay undecided** | Enterprise Architect |

| # | Other gap | Owner |
|---|---|---|
| G19-1 | Data `NEEDS` skill 6 (wave 6; Google verification) but the sequencing makes 19 ready at step 2 with gate "owner and public data". The data's "maintain each profile, post per location" waits for skill 6; this pack covers the advisory half (WG3-1) | Enterprise Architect; Chief Solution Architect |
| G19-2 | No pack resolves a `placeId` for a location from the owner's list; `google.place_public` takes a place id | Platform Architect; Platform IT Expert |
| G19-3 | DECIDED 2026-12-10 (Business Architect, record section 1.6): "location consistency" and "per-location Google results" are defined in section 1 (rows SK-19-R014 and SK-19-R015; LD values). Per-location Google results still need `google.business_profile` (WG3-6, after named steps) | Business Architect |
| G19-4 | Data gap: staff change hours or numbers without telling the head office; data fix: a one-tap monthly "anything changed?" check per location. Carried as `CHECK_LOCATION_FACTS`; the owner-facing request is a `DIGEST` `request` (pattern of `build_digest`); owner channel wording is pack N's | Chief Solution Architect |
| G19-5 | Data open item "who updates hours" is undecided (also the owner of the per-location fact) | Business Architect |
| G19-6 | Also depends on WG3-8, WG3-9, WG3-11, WG3-14, WG3-15, WG3-5, WG3-16 | see section 5 |

## 7. Requirement Count

| Skill | Rows | IDs |
|---|---|---|
| TH | 14 | SK-TH-R001 to SK-TH-R014 |
| SP | 14 | SK-SP-R001 to SK-SP-R014 |
| OFR | 15 | SK-OFR-R001 to SK-OFR-R015 |
| 18 | 14 | SK-18-R001 to SK-18-R014 |
| 19 | 15 | SK-19-R001 to SK-19-R015 |
| **Total** | **72** | Identifiers are unique across all skill packs |

## 8. Stops

Stop and raise a blocker (to the Enterprise Architect, then the Founder) if any design:

| # | Stop condition |
|---|---|
| ST-1 | gives a skill another relationship's data, or builds a read across relationships by a skill (the agency portfolio is a Business Platform composed view under the principal's grants, record section 3.7); or creates a tenant or employment per client or per location without a decision |
| ST-2 | puts a rupee amount, price, discount, limit, margin floor or allowance in a skill, a prompt layer, a proposal the skill writes by itself or a test fixture; every offer figure comes from the owner |
| ST-3 | selects an unverified source (`competitor.public`, `instagram.public_profile`, `facebook.page_public`, `meta.ad_library`, `search.local_results`, `google.business_profile`, `meta.page_insights`) or scrapes behind or around a login |
| ST-4 | weakens a guard rail: reports a `not_enabled` policy check as passed, marks a Marathi or Hindi script as checked, lets a theme reach content or spend before approval, or lets an offer figure come from the skill |
| ST-5 | lets a skill send a free-form prompt, choose its model, name `L1` or `L2`, hold a credential, write a result, an observed fact or a non-empty `sideEffects`, or call a tool outside the nine |
| ST-6 | releases SP or OFR to an owner before the Founder accepts them as skills, or releases TH, SP or OFR to an owner before the policy checks of step 5 exist without the decision of WG3-2 |
| ST-7 | adds an operation, kind or `context.read` kind outside the closed lists (`OPERATIONS`, the 18 `AgentProposable` kinds of ADR-071, `ContextReadArgs`) without the decision named in WG3-3, WG3-8 or WG3-15 |
