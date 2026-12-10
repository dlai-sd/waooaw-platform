# DMA Group O Build Pack: The Conversation Layer (Router, Voice, Direction And Language)

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-group-o-conversation-layer-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 (exception 6); built in `WC-212` (engine) and `WC-213` (Business Platform part) |
| Status | **CANDIDATE.** Documentation only; authorizes no implementation |
| Origin | The Founder, 2026-12-10: the conversation layer must be in the engine and built first, so every skill routes, speaks and directs the owner through one common layer and every customer gets a consistent experience |
| Group | **O, new.** The mesh blueprint has 14 groups (A to N). The Enterprise Architect's services map lists "local-language support" (`lang`) as a service most skills use, and it was mapped to **no group**. This pack gives it one and adds the routing and direction that no pack covered |
| Binding records | ADR-043 (skill architecture, the intent crystallizer), ADR-062 and ADR-064 (tool loop, catalogue), TB-11 of the mesh reference (one conversational voice), and **ADR-070** (the conversation layer, REQ-14: accepted as an extension of ADR-043 and TB-11; PROPOSED, taken in the Founder's role pending his confirmation) with ADR-071 (the manifest `prerequisites` block). REQ-14 in `dma-platform-mesh-adr-requests.md` is answered by ADR-070 |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) item 1, section 3.1). Requirements: 25 (GO-R001 to GO-R025) |

## 2. The Finding That Shapes This Pack

| What exists (verified in the code on 2026-12-10) | Consequence |
|---|---|
| `ConversationService.ResolveChannelSkillAsync` (Business Platform) picks the skill of a conversation from the skills pinned to the relationship: **exactly one skill is used; several skills raise `CONVERSATION_SKILL_SELECTION_REQUIRED`** | An owner on a plan with many skills cannot simply talk to the agent. Nothing routes her sentence to the right skill |
| `skill_resolver.py` pins skills at session open; `intent_crystallizer.py` locks an artifact before a tool call (ADR-043) | Routing must extend these, not replace them |
| `trial_induction.py` is a deterministic induction reply (one operation, `INDUCTION_TURN`, replies capped at 1,200 characters) | The one place the profiling tone exists in code is a single special case, not a layer |
| The shared prompt layer L2 carries "marketing doctrine and house voice" (pack D) and the policy check `voice.conduct` (pack I, built in a later contract) verifies it | The voice is a prompt layer plus a late check. Each skill still writes its own prose; there is no common composer |
| Pack N has `AlertBodyComposer` for owner alerts | A second composer for alerts exists; the conversation composer must share its language and length rules, not fork them |
| 42 skills each describe an owner-facing "explain" step; 38 of 42 depend on other skills | With no common layer 42 skills would each pick their own tone and none would know what the owner should do next |

**Design in one line:** skills return **what they want the owner to know and do, as structure**; the platform's conversation layer **routes** the owner's turn to the right skill, **composes** every owner-facing message in one voice and her language, and **directs** her to exactly one next step.

## 3. The Design

| Part | What it does | Runs in | New or extends |
|---|---|---|---|
| `ConversationRouter` | From the owner's turn, the conversation state, her plan's skills and the skill graph, picks the skill and the domain operation. Deterministic rules first (an open question goes to the skill that asked it, an open approval item goes to its skill, an explicit command); then a governed inference classification of the **own operation kind `CONVERSATION_SERVICE`, purpose `ROUTE`** (ADR-070 decision 3) returning `{skillId, operation, mode, reasonCode, confidence}`; if unsure, **one clarifying question in plain words, never "pick a skill"**. It never selects a skill the kill switch holds. A routing decision is a timeline event (skill, operation, mode, reason code; no model text) and is not authority | Professional Runtime | New, extends `ResolveChannelSkillAsync` and `skill_resolver.py` |
| `JourneyPlanner` (expert direction) | Chooses the one next step from the skill prerequisites, her plan depth, her goals and what the ledger says moved. **The prerequisites (`needs[]`, `anyOf[][]` of stable ids) are read from the admitted manifest block `prerequisites` (ADR-071), never from `skills-data.js`; a prerequisite is met only when Business Platform reports the fact `skill_outcome_ready(skillId)`**, computed from item states against the completion rule the skill declares. With no fact the planner says the skill is not ready and offers the one step that makes it ready. Deterministic candidates; the model only words them | Professional Runtime | New |
| `OwnerMessage` (closed schema) | What a skill returns for the owner: `observed[]`, `unknown[]`, `ask` (zero or one question), `nextStep`, `options[]`, `evidenceRefs[]`. **No final prose from a skill**; the schema is `OwnerMessage` in the v1.1 overlay (pack A section 4.7) | DMA image to Professional Runtime | New, extends the closed schema of pack A |
| `VoiceComposer` | Renders an `OwnerMessage` in her language and channel through the pinned layers L1, L2 and the domain layer L3 and the platform conversation layer L4 (`conversation.compose@v`, pinned by a conversation layer version the Founder publishes and the Business Architect drafts), reflecting what was observed before asking, saying plainly what is unknown, asking one thing. Its inference is the **`CONVERSATION_SERVICE` kind, purpose `COMPOSE`**, on the chain of pack D | Professional Runtime (inference through the governed chain, pack D) | New |
| `VoiceConductLinter` | Deterministic checks of the house voice (one question, reflect first, no asking for what is known, length caps, plain words); **the same code** is called by the composer and by pack I's `voice.conduct` | Professional Runtime library | New; pack I wraps it |
| `LanguageService` | Her language preference (en-IN, hi-IN, mr-IN) as an `OWNER_SAID` fact; messages are drafted natively, not translated; a language not yet enabled falls back to English with one honest line | Professional Runtime | New |
| `ContinuityStore` | When the conversation moves from one skill to another, the new skill gets the context (`context.read`) and the owner is never asked again for what she said or the platform observed; the hand-over is a timeline event | Business Platform, Professional Runtime | Extends pack B |

**The house voice** (the profiling tone, Founder D5): consultative; warm plain words; one question at a time; reflect what was observed first; never ask what can be observed; kindly challenge a claim with evidence; say what is not known.

**What stays where it was:** when and how often to message the owner stays with the alert policy (pack N); consent and claims checks stay in pack I; the stop switch and `EnsureRelationshipNotStopped` stay unchanged; no skill sends anything.

**Customer messages are not composed here** (ADR-070 decision 8; wave 7 section 3a, WG7-5). A message to the owner's customer is a skill-authored draft inside a proposal of kind `MESSAGE_REPLY` or `MESSAGE_OUTBOUND` (ADR-071), under the L3 and L4 layers, checked by group I with the same `VoiceConductLinter`, approved by the owner as an exact artifact and sent by an executor. A customer composer is a later addendum only if the replay shows inconsistency. The owner's language never sets the language of a message to her customers. **TB-11 now reads:** every message an owner reads is composed by the platform's conversation layer in one voice, and a skill returns structure, never owner prose.

**Operation kind.** Routing and composing run as the kind `CONVERSATION_SERVICE` (purposes `ROUTE` and `COMPOSE`, `conversationId` required, no `skillCompletion` block), not as `SKILL_COMPLETION`, on the whole ADR-065 chain: BP resolve (layers L1 and L2 current published, L3 the domain layer, L4 the conversation layer version, L5 and L6 as ADR-065), credit estimate, reserve, AIR generate, settle; one-tier fallback downward only; a scrub step for every tier, and **the kind stays disabled until the scrub is confirmed** (C-078); idempotency key `(conversationId, turnId, purpose)`; `requestDigest` covers the purpose. ADR-070 amends ADR-029 (Amendment 4).

## 4. Existing Seams Extended

| Seam | File | How it is extended |
|---|---|---|
| Channel skill resolution | `src/business-platform/Services/ConversationService.cs` `ResolveChannelSkillAsync` | With the flag on, several pinned skills no longer raise `CONVERSATION_SKILL_SELECTION_REQUIRED`; the router chooses. With the flag off, behaviour is unchanged |
| Skill pinning | `src/professional-runtime/skill_resolver.py`, `ConversationSkillCatalogue.cs` | The router reads the pinned skills and their prerequisites; it never routes to a skill outside the plan or not ready |
| Intent crystallizer | `src/professional-runtime/intent_crystallizer.py` | A routed operation that needs a locked artifact still passes the crystallizer first |
| Induction turn | `src/professional-runtime/trial_induction.py`, `adapter.py` `INDUCTION_TURN` | The induction reply goes through the composer; its replay tests must pass unchanged in meaning |
| Prompt layers | pack D (L1, L2, L3) | The composer uses the pinned layers; no free-form prompt |
| Alert body composer | pack N `AlertBodyComposer` | Shares the language and length rules with the composer |
| Skill manifest | `src/digital-marketing-agent/contracts/` (ADR-071) | The planner and router read the `prerequisites` block of the admitted manifest and the BP fact `skill_outcome_ready`; the brainstorm data files are never read at run time |

## 5. Settings

`dma_conversation_layer_enabled` (default off), `dma_languages` (closed word list, default `en-IN`; `hi-IN` and `mr-IN` are added only after native-speaker sampling is accepted). Added under the settings rules S1 to S9.

## 6. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| GO-R001 | The router resolves a turn deterministically, before any model call, when a question is pending (to the skill that asked), an approval item is open (to its skill) or the owner gives an explicit command | router unit tests over replayed walkthrough turns, Docker |
| GO-R002 | When rules do not decide, the router classifies through the governed inference chain as the kind `CONVERSATION_SERVICE`, purpose `ROUTE`, and returns a decision `{skillId, operation, mode, reasonCode, confidence}` with a reason; with low confidence it asks **one** clarifying question and never asks the owner to name a skill | router test with a fake model, Docker |
| GO-R003 | The router never selects a skill outside the relationship's plan, whose prerequisites are not ready or that the kill switch holds; it says plainly that it is not part of her plan or not ready yet, with no rupee amount | router test over the skill graph fixture, Docker |
| GO-R004 | With the flag off, `ResolveChannelSkillAsync` behaves exactly as before; with it on and several skills pinned, no `CONVERSATION_SKILL_SELECTION_REQUIRED` is raised and the router's choice is used | `ConversationService` tests, .NET Docker runner |
| GO-R005 | A skill returns an `OwnerMessage` of a closed schema (`observed`, `unknown`, `ask`, `nextStep`, `options`, `evidenceRefs`); a skill that returns free prose for the owner is refused at the adapter boundary with `ADAPTER_OWNER_PROSE_REFUSED` (pack A GA-R020 and GA-R021) | closed-schema validation test in the overlay schema, Docker |
| GO-R006 | The composer renders an `OwnerMessage` in her language and channel using only the pinned layers L1, L2, L3 and L4 (`conversation.compose@v`); the same input gives the same structure | composer test with a fake model, Docker |
| GO-R007 | A composed message has zero or one question, reflects at least one observed or said fact before the question when one exists, and states each unknown plainly | `VoiceConductLinter` tests, Docker |
| GO-R008 | The layer never asks for a fact that is present in the context (observed or said) | linter test over a context fixture, Docker |
| GO-R009 | Every composed message ends with exactly one next step or one question, except an explicit close | linter test, Docker |
| GO-R010 | The `JourneyPlanner` chooses the next step from the skill prerequisites of the admitted manifest, her plan depth and goals; the same inputs give the same choice; it never proposes a skill whose prerequisite is not ready | planner test over the skill graph, Docker |
| GO-R011 | Her language preference is stored as an `OWNER_SAID` fact; messages are composed natively in en-IN, hi-IN and mr-IN where enabled; a language not enabled falls back to English with one honest line | language service tests, Docker |
| GO-R012 | Channel renderings (portal, WhatsApp) respect the length caps (the induction cap of 1,200 characters stays the maximum reply) and share the language rules of `AlertBodyComposer` | rendering tests, Docker |
| GO-R013 | `VoiceConductLinter` is one implementation: pack I's `voice.conduct` and the composer call the same code | import-identity test, Docker |
| GO-R014 | When a turn moves from one skill to another, the new skill receives the context through `context.read`, the owner is not asked again for what is known, and the hand-over is a timeline event | continuity test with fakes, Docker |
| GO-R015 | The existing induction turn runs through the layer and the profiling walkthrough replay passes with the same meaning | acceptance replay over the walkthrough fixtures, Docker |
| GO-R016 | A stopped relationship receives no composed message and no routing decision (`EnsureRelationshipNotStopped` is preserved) | `ConversationService` test, .NET Docker runner |
| GO-R017 | Routing and composing calls are metered through the credit guard; `credit.estimate` returns units for a turn and no rupee value appears in any message | metering test, Docker |
| GO-R018 | The profiling walkthrough replays end to end through router, skill, composer and planner with fakes and produces messages that satisfy GO-R007 to GO-R009 | acceptance replay, Docker |
| GO-R019 | `CONVERSATION_SERVICE` is a distinct operation kind with a required closed `purpose` (`ROUTE` or `COMPOSE`) and a required `conversationId`; a request with a `skillCompletion` block, without a `conversationId` or with another purpose is refused | `ConversationInferenceOwner` tests, .NET Docker runner |
| GO-R020 | The `CONVERSATION_SERVICE` kind stays disabled until the scrub step is confirmed for every tier (C-078); while disabled neither routing nor composing calls a model | `ConversationInferenceOwner` test with the kind flag, .NET Docker runner |
| GO-R021 | The planner reads prerequisites (`needs[]`, `anyOf[][]`) only from the admitted manifest block `prerequisites`; a prerequisite present only in `skills-data.js` is ignored | planner test with a manifest fixture and a divergent data-file fixture, Docker |
| GO-R022 | A prerequisite is met only when Business Platform reports the fact `skill_outcome_ready(skillId)`; with no fact the planner says the skill is not ready and offers the one step that makes it ready | planner test with and without the fact, Docker |
| GO-R023 | A routing decision is written as a timeline event carrying skill, operation, mode and reason code and no model text, and is never used as authority; with `dma_conversation_layer_enabled` off no event is written | router test over the timeline fake, Docker |
| GO-R024 | A customer-facing draft (a proposal of kind `MESSAGE_REPLY` or `MESSAGE_OUTBOUND`) is never composed or rewritten by the conversation layer; it reaches the owner as an approval item checked by group I with the same `VoiceConductLinter` | composer boundary test over proposal fixtures, Docker |
| GO-R025 | A `CONVERSATION_SERVICE` call is idempotent by `(conversationId, turnId, purpose)`: a replay returns the original answer and makes no second model call; fallback goes down one tier only | inference chain test with a fake model, .NET Docker runner |

## 7. Rollout And Rollback

Default off (`dma_conversation_layer_enabled`). Demo first with synthetic customers; each language is a separate Founder-authorized setting after native-speaker sampling. Rollback: set the flag off; conversations return to the single-skill behaviour and the existing induction reply. No data migration; the language preference is an ordinary fact.

## 8. Open Decisions And Stops

| # | Decision or stop | Owner |
|---|---|---|
| 1 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.1):** REQ-14 is accepted as an extension of ADR-043 and TB-11, recorded as ADR-070 (PROPOSED, taken in the Founder's role pending his confirmation). BP still owns the pinned skills; skill resolution at session open and the crystallizer lock are unchanged | Enterprise Architect (decided); Founder (confirmation of ADR-070) |
| 2 | **Decided by the Chief Solution Architect on the Founder's direction (2026-12-10: the Founder does not write dialogue or translate; expert offices and DMA's own skills do):** the **Business Architect** owns the house voice text (L2 conduct and each L3 domain layer), carrying over the profiling tone the Founder approved. DMA's own skills **draft and translate natively** in Hindi and Marathi. A **second, different model scores each draft against a fixed rubric** (plain words, one question, natural phrasing, no literal translation); the rubric and a fixed test set are part of the fixtures. A language is enabled only after the score passes **and** a pilot owner who speaks it confirms by feedback that it sounds natural. An automated score alone cannot certify native quality, so the pilot-owner confirmation is kept. The Founder is not in this loop | Business Architect (owner), Platform IT Expert (rubric and test set) |
| 3 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.1):** the routing classification does not use `SKILL_COMPLETION`; it has its own operation kind `CONVERSATION_SERVICE` with purposes `ROUTE` and `COMPOSE`, a required conversation id and no skill block, on the same governed chain (ADR-070 decision 3). The kind stays disabled until the scrub is confirmed | Enterprise Architect (decided); Platform IT Expert (admit the kind, confirm or build the scrub) |
| 4 | The exact `OwnerMessage` field limits and the closing phrases per channel | Chief Solution Architect with the Platform IT Expert at plan time |
| Stop | Any design where a skill sends or writes prose to the owner directly, a router that selects a skill outside her plan, or a message that asks for a known fact | stop and raise a blocker |

## 9. Done Oracle

The profiling walkthrough replay passes through the router, an `OwnerMessage`, the composer and the planner with fakes in Docker; every composed message satisfies the voice linter; GO-R001 to GO-R025 pass; with the flag off nothing changes in the existing conversation tests; the two language gates are recorded; and no skill returns free prose.
