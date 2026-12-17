# WC-220 - AI-Native Trial: Evaluate The Business, Propose The Plan, Hire On Value

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Enterprise Architect (Office 04), 2026-12-17 |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** (groomed: documents and requirement ledger only; no `src/` file is written by this contract's grooming) |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract and Founder approval of the story 0 specifications |
| Founder assignment | Current conversation, 2026-12-17: "Any registered customer get to do trial mode which does business evaluation and proposes plan. Hiring based on package, Goal settings on paid package is and operation is done after customer pays. Trial is our oppertunity to engage with customer and compelle them for hiring with best worldclass results." |
| Roadmap | Not an item of `ROADMAP.md`. The Founder approved the deviation in writing on 2026-12-17: "Approved: WC-220, AI-native Trial, as a deviation from the roadmap." `ROADMAP.md` is not edited by this contract (as for WC-219) |
| Objective | A registered customer starts a 14-day trial in which DMA learns the business in the customer's own language, shows what it found, and proposes a plan with honest ranges; the customer hires by package; goals are locked and operations begin after payment |
| Customer value | A colleague that already understands my business on day one, shows me my first week before I pay, and never makes me learn marketing words or pick skills |
| Skills enabled | None new. Uses the delivered skills 0, 1, 1b and 13 for the evaluation, and the delivered skills behind the four tracks through the composer |
| Technology stacks clubbed | Web (Next.js), Business Platform (.NET), Billing Engine (Python), Professional Runtime and DMA image (Python), specifications (Markdown) |
| Depends on | WC-219 merged (PR #726) |
| Parallel with | None |
| Brainstorm record | The decisions below were taken in the Founder and Chief Enterprise Architect brainstorm of 2026-12-17; this contract is the durable record |

## Founder Decisions Recorded (2026-12-17)

| # | Decision |
|---|---|
| D1 | This work is approved as a roadmap deviation (WC-220). |
| D2 | A trial costs at most **200 rupees** of model and observation spend. It is customer acquisition cost (sales and marketing). |
| D3 | Alerts default to the web portal, which exists. WhatsApp is optional and configurable by the customer. |
| D4 | Trial evaluates the business and proposes the plan. Hiring is by package. Goal setting on the paid package and operation happen after the customer pays. The hire start date is the payment date. |
| D5 | A visitor must complete registration to start a trial. |
| D6 | Every agent and every customer touchpoint is AI-native and goes beyond the obvious ("the WAOOAW factor"), and reuses what is delivered to the highest degree. |
| D7 | Delegated by the Founder to the Chief Enterprise Architect: the core is one shared bounded planner with the delivered skills as governed capabilities (no base class); knowledge in a domain pack is never a constitutional claim; no new domain-expert role now; one channel of intent (the conversation), with the output window used for pointing. Items touching the Founder's own settings are listed under Founder-reserved decisions. |
| D8 | The AI-Native Design Baseline below is binding on every story of this contract and, once the enforcement gates of story 0B land, on every later contract and pull request that touches a customer touchpoint or an agent skill. |

### Interpretations settled by evidence (the Founder may overrule)

| # | Interpretation and the evidence |
|---|---|
| I1 | "Goal settings on paid package": goals are locked after payment; in trial DMA proposes a goal inside the plan with honest ranges. Evidence: ADR-059 C.4 defines the trial as advisory with no accepted contract, Decision Space or verified goal (`OperationalMandateResolver.cs`), and the workspace already has goal states NOT_SET, PROPOSED, PENDING_CONFIRMATION, CONFIRMED and REJECTED (`web/lib/agent-operation.ts`). Trial uses PROPOSED; payment enables CONFIRMED. |
| I2 | "Start date of hire = payment date": the subscription and the hire start when payment is confirmed. Evidence: `convert_to_paid` takes the payment reference and activates the subscription only then. R033 records the payment provider's confirmation time as the hire start date, so a late conversion call does not move it. |
| I3 | Process-control changes (FR-12) need no separate approval step: they follow the existing procedure (their own pull request, `verify_process_control.py --refresh` bumps the revision, the Founder reviews and merges), as WC-139, WC-154 and WC-212 did. |

## Authority And Scope

In scope, only after authorization and after the story 0 specifications are approved (C-059):
- The public DMA card, registration before trial, trial start, the trial workspace (card transformation, conversation window, output window), the bounded planner for the evaluation, trial-safe tools, the 200-rupee acquisition-cost cap, the business picture, the philosophy line, domain packs for the launch domains, the goal model and per-package ranges, the track composer, the proposed plan and show-ahead previews, trial end and hire, locking the first goals after payment, the Founder acquisition-cost board, the AI-native scorecard, the evaluation set, and the AI-native enforcement gates of story 0B.

Out of scope, each needing its own authority: any real customer, real money, deployment to UAT or Production, provider activation, or customer traffic; publishing, sending or spending on a customer's behalf during trial; the one-button domain upgrade for the Founder (a later contract); any ADR approval, `ROADMAP.md` change, Class 1 change, price or package definition; legal opinions; WhatsApp proactive messages (optional and off by default).

### Known gaps stated honestly

- Calibration of goal ranges is unproven until pilot owners exist; ranges are shown wide and say "still learning".
- The unit costs behind the 200-rupee fit (about 84 rupees for the four on-ramp skills at full monthly depth, 20 to 40 rupees for a first-week preview) are working-paper placeholders and must be measured (R039).
- Competitor and market evidence is public data only; thin evidence reads "not enough information".
- Meta and Google approvals can delay connections; trial works read-only on public data without them.
- Only 2 of 13 domains have a domain layer today (beauty artist, digital marketing agency); the others are written by story 3 for the launch domains only.
- The billing code cites C-090 for a 14-day conversion ("grandfather") rule, while the claim text itself is price protection during a contract period; the exact offer is Founder-reserved (FR-4).
- The Founder approval gate on trial start could not be confirmed in the current code; story 1 verifies it before changing anything.

## Customer Journey Experience

The journey is one story told in two windows: a **conversation window** (DMA talks, asks with a reason, celebrates, explains) and an **output window** (the work appears and is touched, never filled in). Like a keyboard and a monitor: the owner types, speaks or points, DMA's brain and skills stay hidden. Everything the owner does is a turn in the conversation.

| Step | Where | What the customer sees and feels | What DMA does | Rules |
|---|---|---|---|---|
| J0 Discover | Public catalogue and home | The DMA card: a calm dark card with a glowing orb, three phases (get to know us, a plan proposed, work after hire), the four stage names (Getting Us Found, Building Our Trust, Bringing Us Calls, Winning Us Business), a plain promise, honest limits, "Start your free trial" | Nothing yet | No result, figure or guarantee on the card; no jargon (R005, R006) |
| J1 Register | Registration | A short form; each field says why ("so I can keep your work safe and start reading your public pages"); optional fields can wait; a plain notice says DMA will read the owner's public pages and nearby businesses' public pages | Nothing yet | Trial cannot start without registration; no password is ever asked; the notice is recorded before anything is read (R007, R008) |
| J2 Start | Same card, now the workspace | The card unfolds into the customer's business: the orb carries the business name, the stage tiles take the domain's look and words; DMA speaks first with something it already saw ("62 patients have reviewed you and many say 'painless'. Let me show you what I see.") | Begins reading the public pages inside the first tranche of the 200-rupee budget | Within the trial rules: read-only, no external action (R009 to R012, R015) |
| J3 Get to know us (minutes to day 2) | Both windows | The output builds live as "Our business at a glance": what is working for us, what is holding us back, what we can grab, what to watch (never SWOT words), the owner's philosophy in one line, two meters (how well I know us, how likely the goal in words); celebrations when something true is found | Confirms by exception ("tell me what is wrong"), asks only what it cannot see, each ask with its reason, what it unlocks and a skip; chases once a day for 48 hours, then weekly | R016 to R025 |
| J4 The proposal (day 1 to 3) | Both windows | "Our 90 days": one line goal, three or four tracks, ranges in words for each package, what I need from you, and the first week already drafted as previews | Goal model and composer; previews inside the budget | Labelled a proposal; nothing locks in trial (R026 to R030) |
| J5 Trial rhythm (day 3 to 13) | Portal alerts and workspace | A short note: what I noticed, what I prepared, one ask; days left shown truthfully; read-only account connection offered, never required | Refreshes what is worth refreshing; spend follows engagement | Web alerts by default; quiet hours; mute and snooze (R023, R031) |
| J6 The decision (day 10 to 14) | Both windows | "What we did together": what DMA saw, prepared and would do next, with evidence; one clear path to hire the package that fits | Story output; hire through the existing conversion; the subscription starts on the payment date | No countdown pressure, no hiding limits (C-048, C-049) (R032, R033) |
| J7 After payment | Both windows | "Approve our 90 days": the owner confirms the plan as the first locked goals; Operations opens; DMA continues from the trial picture and the previews; the weekly rhythm starts (about five minutes) | Locks goals after the owner's confirmation turn; starts the work within the package | Publishing, boosting and sending need an explicit confirmation turn naming the exact item (R034) |
| J8 No hire | Alert and workspace | A kind end: DMA stops new work, tells the owner what is kept and for how long, and how to return | Keeps the picture and previews for the retention period | Retention set by the Founder (R035, FR-2) |

### Paths (what DMA does differently)

| Path | Trigger | Trial behaviour |
|---|---|---|
| Rich and responsive | history, answers fast | draft picture in minutes, ready picture the same day |
| Thin evidence | few reviews or posts | wide range, says so, asks the one question that narrows most |
| New or no presence | no profile or site | goal is "be found"; the presence builder skills prepare the checklist and text as previews |
| Silent owner | no replies | keeps reading public data, web alerts only, never acts on unconfirmed facts, spends little of the 200 rupees |
| Unrealistic goal | asks for more than evidence allows | reframes into stages, once, without a lecture |
| Package too small | goal needs more than a package gives | shows what fits and what would change, once |
| Agency-affiliated | customer chose an agency | plan proceeds; paid boosts wait for agency approval after hire |
| Connection blocked | platform approval pending | read-only mode on public data |
| Package changes | upgrade or downgrade | ranges and plan recomputed and re-shown |
| Trial ending | day 10 to 14 | the story, then the choice |

### Voice and look

Shared-team voice ("I, we, us, our"), the owner's language and trade words, no statistics or marketing jargon, one big word or number and one plain word per tile, calm colours, reduced motion respected. Celebrations only with evidence.

## AI-Native Design Baseline (binding)

**Definition.** An AI-native WAOOAW agent decides for itself what to observe, ask and do next, within constitutional limits. It explains why, learns from every outcome, and the customer only confirms. It goes beyond the obvious at every interaction (the WAOOAW factor) and reuses what is delivered before building anything new.

**Architecture.** One shared bounded planner (the brain) chooses among the delivered skills, which remain governed capabilities with their contracts, tool declarations and guard rails; there is no base class and no rewrite of the 41 skills. The platform stays generic (ROADMAP section 10, Agent Operation boundaries): the planner contract, the output catalogue, the track names (Getting Us Found and the other three are DMA's declaration), the goal ladder and the domain look are declared by the agent's manifest as data and drawn by shared code, so a second agent reuses them with no change to the shared platform. Five thin layers sit above the skills: the domain pack, the planner, the goal model, the track composer and the expression and chase layer. A constitutional shell surrounds all of it and no agent can switch it off: Decision Space, Evidence First, Emergency Stop (C-001), honest limitation (C-049), non-exploitation (C-048), the credit guard, step and tool limits, and the untrusted-input rule. The customer surface is a conversation window plus an output window; the owner never sees skills, fields or jargon.

**The ten conformance rules** (each is checkable; every story, and every later contract or pull request touching a customer touchpoint or a skill, shows how it meets each or states an exemption with a reason):

| # | Rule |
|---|---|
| 1 | **Reuse first.** Cite the delivered capability, tool, component or policy reused; a new capability states why nothing delivered fits. |
| 2 | **The agent decides.** No fixed form or step list where evidence could settle the next action; the planner or a declared capability chooses within limits. |
| 3 | **Observe before asking.** Ask only what cannot be observed, with the reason, what it unlocks, how little effort, and a skip. |
| 4 | **Speak the owner's language.** The vocabulary linter passes; domain words and the owner's language are used. |
| 5 | **Simulate.** A goal or plan shows what changes if something changes; ranges with basis, never a single-number promise. |
| 6 | **Act inside the Decision Space.** Approvals as designed; an explicit confirmation turn naming the exact item for anything irreversible, costly or customer-facing; trial has no external action. |
| 7 | **Improve.** Every skill records its outcome to the ledger and treats owner edits as learning signals. |
| 8 | **Two windows, one channel.** Outputs come from the vetted catalogue; no model-written code is rendered; no action buttons in the output window; everything the owner does is a conversation turn. |
| 9 | **The WAOOAW factor.** Each touchpoint names its delight moment (noticing, remembering, foreseeing, showing ahead, protecting or celebrating), evidence-backed. |
| 10 | **The constitutional shell holds.** Evidence First, claims check, injection control, step and credit limits, quiet hours, and the Emergency Stop are exercised by a test. |

**How it is enforced for every later build** (requirements R041 to R046, delivered by story 0B before any feature story): a mandatory conformance section in the Work Contract template with a failing validator; a pull request gate (the AI-native ratchet) in CI; a conformance line in the pull request template bound to the exact head; executable fitness checks; a register of delivered capabilities that new work must cite; and the standard loaded by the institution-wide instructions and the relevant office cards. Changes to the process-control files this needs follow the existing procedure (FR-12): their own pull request, a revision bump by the refresh script, and the Founder's review and merge.

## Inputs

| Input | Status | Source |
|---|---|---|
| Delivered skills 0, 1, 1b, 13 and the 42 skill layers | Delivered (WC-212 to WC-219) | `src/digital-marketing-agent/` |
| Tool loop, step limits (6 default, 12 hard), tool declarations (130 operations, 9 tools) | Delivered | `src/professional-runtime/tool_loop.py`; `src/digital-marketing-agent/contracts/tool-declarations.v1.json` |
| Trial rules in the catalogue (`PaidApiCallsAllowed`, `ExternalActionsAllowed`) and the trial service | Exists | `src/business-platform/Services/ProfessionalCatalog.cs`; `RelationshipTrialService.cs`; `TrialEndService.cs` |
| Trial start, expiry and conversion in billing | Exists | `src/billing-engine/trial/service.py` (`start_trial`, `check_expiry`, `convert_to_paid`) |
| Trial-safe tool list and denial in the runtime | Exists; none declared for DMA | `src/professional-runtime/skill_resolver.py`; `session_executor.py` |
| `TRIAL_ADVISORY` operation mode | Exists | `src/professional-runtime/clients/generated/conversation_compatibility/` |
| Induction requirement set (17 items, 9 mandatory) and the confirmed-or-observed rule | Exists | `contracts/induction-requirements.v1.json`; `skill_profiling.py` |
| Domain vocabulary (13 domains), domain layers (2 domains) | Partly exists | `contracts/domain-vocabulary.v1.json`; `contracts/prompt-layers/` |
| Alert policy (classes, quiet hours, monthly allowance, one primary message per period) | Exists | `src/business-platform/Services/Alerts/AlertPolicy.cs`; `dma-group-n-owner-notifications-build-pack.md` |
| Workspace, calendar, item card, goals views, conversation dock | Exists (dock is a next-step guide) | `web/components/operation/`; `web/components/customer-workbench/` |
| Public catalogue and registration | Exists | `web/components/public/PublicCatalogue.tsx`; `web/config/professionals.ts`; `web/components/auth/RegistrationFlow.tsx` |
| Replay fixtures and the synthetic-customer acceptance harness | Exists | `tests/fixtures/dma-mesh/`; `tests/journey-acceptance/` |
| Claims C-048 (non-exploitation), C-049 (honest limitation), C-001 (human override), C-090 (price protection) | Ratified | `knowledge/claims/` |
| Industry practice (workflows with agents, OWASP agentic top 10, MCP and A2A, trajectory evaluation, declarative generative UI) | Researched from web results; verify against primary sources before any ADR cites them | story 0 |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 0 | Specifications, decision records and the AI-native standard proposal (Founder approval gate before any `src/` file) | Founder review | WC220-R001 to WC220-R004 |
| 0B | Enforcement gates for the AI-native design, built before any feature story so that every later build is held to it, with the two measures the gate needs (the vocabulary linter and the AI-native scorecard). | Story 0 approved; the process-control pull request (FR-12) | WC220-R014, WC220-R037, WC220-R041 to WC220-R046 |
| 1 | Public card, registration before trial, trial start, the budget field and the platform-wide trial spend ceiling | Story 0B | WC220-R005 to WC220-R009, WC220-R048 |
| 2 | Trial workspace shell: transformation, two windows, catalogue rendering, single channel, trial mode, trial-safe tools and the generic-platform boundary | Story 1 | WC220-R010, WC220-R012, WC220-R013, WC220-R015, WC220-R017, WC220-R047 |
| 3 | Planner, first observation and conversation, 200-rupee cap, safe observation, confirmation by exception, philosophy, domain packs, chase, delight | Story 2 | WC220-R011, WC220-R016, WC220-R018 to WC220-R023, WC220-R025 |
| 4 | Goal model, meters, per-package ranges, goal ladder and composer, proposed plan, show-ahead previews, the improvement loop | Story 3 | WC220-R024, WC220-R026 to WC220-R030, WC220-R049 |
| 5 | Trial end, story, hire and payment date, goals locked after payment, retention | Story 4 | WC220-R031 to WC220-R035 |
| 6 | Founder board, golden journeys, calibration log, acceptance | Stories 1 to 5 | WC220-R036, WC220-R038 to WC220-R040 |

If the Founder declines the process-control pull request of story 0B, R042, R044, R045 and the two measures proceed as repository tests and the process-control changes (R041, R043, R046) wait.

## Handoff To The Chief Solution Architect (Office 05)

The Chief Solution Architect may decompose the items below into components, contracts and build packs without inventing a boundary, quality attribute, failure mode or owner. Story 0 splits by office: the Chief Enterprise Architect owns the standard and the decision records (R001 to R003); the Chief Solution Architect owns the component specifications, wire contracts and build packs (R004) and checks that this package is decomposable and that the Inputs table is accurate. The institutional review is done only if the Founder requests it.

| Design item | Requirements | Measurable quality attributes | Failure modes to design for | Owner after handoff |
|---|---|---|---|---|
| Trial entry and registration gate | R005 to R009, R048 | A signed-out start is refused every time; no trial exists before registration; the daily ceiling holds | Registration abandoned; repeat identity; ceiling reached | Platform IT Expert |
| Workspace shell and declarative output renderer | R010, R012, R013, R047 | An undeclared component is refused every time; a fixture agent renders with no shared-code change | Script or unknown component sent; invalid manifest | Platform IT Expert |
| Planner contract and trajectory records | R016, R019, R020 | 6 steps by default and 12 at most; declared tools only; every turn recorded | Step cap reached; hostile page; tool denied | Platform IT Expert |
| Trial tool set and spend cap | R017, R018 | At most 200 rupees per trial; no external action in trial | Cap reached mid-run; credit guard unavailable | Platform IT Expert |
| Goal calculator tool and per-package ranges | R026 to R029 | A range with basis, never a single number; monotonic in package capacity; evidence class on every number | Thin evidence; over-claim; missing package units | Platform IT Expert |
| Composer and gating | R028 | Each track is Acting, Watching or Off from counted units | Unit exhausted; entitlement unavailable | Platform IT Expert |
| Chase, delight and the improvement loop | R023 to R025, R049 | The alert policy limits hold; one large moment a day; an owner edit changes the next draft | Allowance exhausted; quiet hours; over-learning from one edit | Platform IT Expert |
| Trial end and hire | R031 to R035 | The end date comes from billing; the hire start is the payment provider's confirmation time | Late conversion call; payment fails; no hire | Platform IT Expert |
| Founder board, scorecard and gates | R036, R037, R041 to R046 | The ratchet blocks a regression; the board hides agency money | Proxy gamed; stale register | Platform IT Expert |
| Evaluation and acceptance | R038 to R040 | 90 percent of golden journeys pass five runs of five | Flaky replays; Demo provider limits | Platform IT Expert |

Not decided here, because each is owner-decided or deferred: launch domains, retention, conversion offer, benchmark sources, chat allowance, languages, counsel review and the cap review thresholds (FR-1 to FR-13). Prohibited until story 0 is approved: any `src/` file. Out of scope: real customers, real money, the Founder's one-button domain upgrade (a later contract), and any tool outside the tool declarations.

## Canonical Requirement Index

| ID | Requirement | Source |
|---|---|---|
| WC220-R001 | The AI-native standard is proposed as one short document: the definition, the six tests (observe, infer, explain, simulate, act, improve), the quality gate and the constitutional shell, with a pass or fail check for each skill and each customer touchpoint; it takes effect only when the Founder approves it | Story 0; D6 |
| WC220-R002 | One architecture decision record proposes the shared bounded planner with the delivered skills as governed capabilities, the alternatives (keep fixed workflows, a base class, a declared interface), the OWASP agentic controls, the step, credit and tool limits, build-versus-adopt evidence and the reversal path | Story 0; D7 |
| WC220-R003 | One decision record chooses the goal calculator method (a funnel with input ranges, updated by the owner's own history; learning across customers deferred) and lists each benchmark source with source, date, cost, licence and consent need; no pooled customer data is used without the Founder's written consent (WC214-R026) | Story 0; FR-5, FR-6 |
| WC220-R004 | The trial journey, the output window with its component catalogue and the single channel of intent, the domain pack format and the trial economics are written as specification sections under `architecture/reference/` and approved by the Founder before any `src/` file for this contract is written (C-059) | Story 0 |
| WC220-R005 | The public DMA card shows the three phases, the four stage names, a plain promise and the honest limits; it states no result, figure, percentage or guarantee, and every line passes the vocabulary linter (R014) | Journey J0 |
| WC220-R006 | The card uses the agreed look (deep dark canvas, the business-core orb, frosted stage tiles), is keyboard and screen-reader usable, respects reduced motion and contrast limits, works on a phone, and its copy exists in English, Hindi and Marathi | Journey J0; FR-11 |
| WC220-R007 | A visitor cannot start a trial without a completed registration; pressing "Start your free trial" while signed out takes the visitor through registration and returns to the same card with the start offered; no trial exists before registration completes | Journey J1; D5 |
| WC220-R008 | Registration asks only for what the trial needs (identity, business name, city, optional website), says beside each field why it is asked, never blocks on an optional field, never asks for a password to any other service, and gives and records the public-observation notice in plain words before DMA reads anything (DMA-IND-011) | Journey J1 |
| WC220-R009 | The trial starts through the existing billing trial start with the duration from the published trial grant (14 days by default) once per customer identity; the catalogue's trial disclosure gains a model budget in rupees beside the existing flags, and the customer is told the trial limits in plain words | Journey J2; D2 |
| WC220-R010 | When the trial starts, the same card transforms into the customer's business workspace: the orb shows the business name or emblem, the stage tiles take the look and words of the business's domain pack, and a general look is used, and said, when the domain is unknown | Journey J2 |
| WC220-R011 | The conversation window opens with DMA speaking first about something it already observed, in the language the owner uses or chooses (English, Hindi or Marathi first); a live strip shows what it is doing (looking, asking, waiting); turns DMA starts are not counted against the chat allowance | Journey J2; FR-3, FR-11 |
| WC220-R012 | The output window draws only components from a vetted catalogue declared as data, never model-written code; each shows its source and date and a one-line "why this fits us" and can be pointed at to ask "why"; an output the catalogue cannot draw falls back to a plain card | Journey J3; D7 |
| WC220-R013 | Everything the owner does is a turn in the conversation: the output window has no action buttons; touching an output attaches it to the conversation; direct moves such as a slider or a calendar drag are echoed as turns; quick answers are chips in the conversation, with batch chips for repeated approvals | Journey J3; D7 |
| WC220-R014 | A vocabulary linter blocks jargon (SWOT, CTR, CPV, ROAS, impressions, regression, negative keywords, OAuth, scope, percentage probabilities) from every owner-facing output and DMA turn, adapts words to the domain and language, and has a failing fixture for each banned term | Journey voice |
| WC220-R015 | Trial runs in the `TRIAL_ADVISORY` mode: no publishing, sending, spending or any external action; connecting an account is offered, never required, read-only and with the owner's consent; anything not yet possible says so on screen | Journey J2; D4 |
| WC220-R016 | One bounded planner chooses each turn among observe, ask, propose, wait and celebrate; it uses only declared tools; it takes 6 steps per run by default and never more than 12; it records each turn (what it saw, concluded, asked and why, what changes if answered, its delight moment) as a replayable trajectory | Journey J3; D7 |
| WC220-R017 | The DMA declares exactly which tools are trial-safe (context.read, observe.read, ledger.read, llm.complete, policy.check, credit.estimate and, once it exists, the goal calculator of R026) and tests show that every other tool is denied in trial | Journey J2; trial rules |
| WC220-R018 | The trial model and observation budget is 200 rupees per trial, enforced by the credit guard; spend follows engagement in tranches (a first slice for the first picture, more released as the owner responds, confirms or opens outputs); 200 is a ceiling and not a target; at the cap DMA says "still learning" and never lowers quality silently; every trial's spend is recorded as acquisition cost | Journey J2; D2 |
| WC220-R019 | Public pages are read only after the public-observation notice is recorded (R008); their text is treated as data and never as instructions, and hostile-page fixtures are refused; DMA proposes the competitors with the reason and the owner confirms them; no pooled customer data is used | Journey J3; OWASP agentic controls |
| WC220-R020 | The business picture is confirmed by exception: observed facts with evidence count as confirmed unless the owner disputes them; DMA asks only for what it cannot observe, each ask giving why, what it unlocks, how little effort and a skip, and a declined ask is never repeated; the picture is marked not ready until every mandatory item is confirmed (WC214-R014) and no goal is proposed before the findings are confirmed (WC214-R027) | Journey J3 |
| WC220-R021 | The philosophy line is inferred from the owner's words and from what customers praise, confirmed by the owner and provisional until then, and used as a fit check (voice, promise, proof) on every output; it never creates a claim, and claims still pass the domain layer's allowed and never-made lists and the claims check | Journey J3 |
| WC220-R022 | A domain pack exists for each launch domain: the domain layer (vocabulary, allowed claims, claims never made, language) plus season calendar, service-area rule, typical ticket and close-rate priors and channel order, each with source and date, approved by the Founder before use | Journey J2; FR-1 |
| WC220-R023 | Chasing follows the platform alert policy: portal first, one ask a day as one digest in the first 48 hours then weekly, quiet hours respected, mute and snooze honoured, and WhatsApp only when the owner turns it on | Journey J3, J5; D3 |
| WC220-R024 | Two meters are shown side by side: how well DMA knows the business and how likely the goal is, the second in words ("fairly sure", "not sure yet") with the number kept internally | Journey J3 |
| WC220-R025 | Celebrating, noticing, remembering, foreseeing, showing ahead and protecting appear only when evidence backs them, scaled to the win, at most one large moment a day, in the domain's flavour, none during a complaint, and the owner can dial them down | Journey J3; D6 |
| WC220-R026 | The goal model gives a range with its basis and horizon and never a single number (WC214-R009); the calculation is a deterministic goal calculator declared in the tool declarations and the tool registry, reachable only through the tool loop and trial-safe; each number carries its evidence class (observed, owner-confirmed, benchmark, assumed); a second model checks for over-claiming before the owner sees it; thin evidence reads "not enough information" | Journey J4 |
| WC220-R027 | For each published package the trial shows what the same method gives within that package's counted units (plans, drafts, assets, publications, boosts, observed accounts); higher packages are never shown inflated ranges; the view says the ranges are still being calibrated | Journey J4; FR-8 |
| WC220-R028 | A goal ladder (found, trusted, enquiries, bookings, revenue) selects the goal DMA can honestly offer; the composer turns it into three or four tracks ordered over the delivered skills, hidden from the owner; each track is Acting, Watching or Off by the counted units, and what is outside the plan is said once without repeated upsell (C-049) | Journey J4 |
| WC220-R029 | The proposed plan output ("Our 90 days") shows the one-line goal, the tracks, the range in words, what DMA needs from the owner and a monthly curve using the domain's season factors; it is labelled a proposal and nothing in trial locks a goal | Journey J4; D4 |
| WC220-R030 | Show-ahead previews of the first week (a calendar and two or three drafts) appear in the output window as previews only, are never published, are produced inside the trial budget and pass the claims and fit checks | Journey J4 |
| WC220-R031 | Days left and the end date come from the billing owner's trial status; at expiry DMA stops new work, an alert says so, and a one-step way to hire is shown | Journey J5, J6 |
| WC220-R032 | A "what we did together" story appears around day 10 and at the end of the trial: what DMA saw, prepared and would do next, all evidence-backed; there is no countdown pressure, hidden limit or dark pattern (C-048, C-049) | Journey J6 |
| WC220-R033 | Hire uses the existing conversion to a paid subscription; the subscription starts on the payment date, and the payment provider's confirmation time is recorded as the hire start date so a late conversion call does not move it; any conversion price offer is disclosed exactly as the billing rule applies it | Journey J6; D4; I2; FR-4 |
| WC220-R034 | After payment the owner confirms the proposed plan as the first locked goals in a confirmation turn, Operations opens, and DMA continues from the trial picture and previews without redoing the work or asking again what it was told | Journey J7; D4 |
| WC220-R035 | When a trial ends without a hire, the picture and previews are kept for the retention period the Founder sets, the owner can return and hire later, and nothing is charged or committed in trial | Journey J8; FR-2 |
| WC220-R036 | A Founder board shows acquisition cost per trial, spend by tranche, trial-to-hire conversion, cost per hire and payback, by domain and journey path; it shows no agency money, credentials or per-customer ad spend | D2 |
| WC220-R037 | An AI-native scorecard reports each skill against the six tests (the declared-tool proxy first, replay tests as they exist) as a monthly trend | D6 |
| WC220-R038 | Golden journeys replay the ten paths for each launch domain with hostile-page and contradictory-owner fixtures; the starting target is that 90 percent of golden journeys pass on five runs out of five, to be set on pilots | Journey paths |
| WC220-R039 | Every stated range and the later real outcome are logged and a calibration report is produced, with no claim of calibration before pilots; measured unit costs replace the placeholder costs in the working papers | Known gaps; FR-9 |
| WC220-R040 | A synthetic customer completes registration, trial start, conversation and output, the proposed plan, hire and the first locked goals in Docker and then on Demo, with the real verdicts read from the results file; no real customer and no real money | Journey J0 to J7 |
| WC220-R041 | The Work Contract template gains a mandatory AI-Native Conformance section for any contract that touches a customer touchpoint or an agent skill, naming for each of the ten rules the requirement that meets it or an exemption with a reason, and the ledger validator fails such a contract without it | Baseline; D8; FR-12 |
| WC220-R042 | A CI gate (the AI-native ratchet) fails a pull request when a skill operation declares a tool outside the allowed set, the AI-native coverage proxy falls below its recorded baseline, a customer-facing string fails the vocabulary linter, an output component outside the catalogue or with an action button is added, or a new skill lacks the observe, ledger and policy declarations it needs without a recorded exemption | Baseline; D8 |
| WC220-R043 | The pull request template and its preparation script carry an AI-Native Conformance line bound to the exact head commit, set to PASS only when the ratchet and the conformance section pass | Baseline; D8; FR-12 |
| WC220-R044 | The architecture fitness checks are executable and listed in one manifest, each mapped to the test that enforces it (planner step limit, declared tools only, trial-safe denial, no model-written code rendered, no single-number promise, no unsourced claim, hostile-page refusal, quiet hours, the budget cap, a reuse citation and the generic-platform boundary); the manifest ships in story 0B and every later story adds the entries for what it builds | Baseline rule 10; Enterprise Architect card |
| WC220-R045 | A machine-readable register lists the delivered capabilities (skills, tools, components, policies) with owner and use; a contract or pull request that adds a capability cites the entry it extends or states why none fits, and the engineering map is regenerated | Baseline rule 1 |
| WC220-R046 | The institution-wide operating instructions and the office cards of the offices that author or implement customer-facing work load the compact AI-native standard section, so every office applies it, and the process-control manifest gains one required control naming the standard, the template and the validator | Baseline; D8; FR-12 |
| WC220-R047 | No agent name, DMA-only endpoint, table or screen is added to the shared platform: the planner contract, output catalogue, track names, goal ladder and domain look are declared by the agent's manifest as data and drawn by shared code, and a declaration-only fixture agent renders the same two-window workspace with no change to the shared platform | Baseline architecture; ROADMAP section 10 |
| WC220-R048 | A platform-wide daily trial spend ceiling set by the Founder, and a Founder pause switch, protect against a flood of trials; when the ceiling is reached new trials are queued with an honest message and never refused silently, and the ceiling and its use appear on the Founder board | Journey J1, J2; D2; FR-10 |
| WC220-R049 | Every turn outcome and every owner edit to a preview is recorded in the improvement ledger and read by the next planner turn; the owner sees what DMA learned in plain words ("What I learned"), and a test shows an owner edit changing the next draft | Baseline rule 7; D6 |

## Founder-Reserved Decisions

| # | Decision needed from the Founder | Architect's recommendation |
|---|---|---|
| FR-1 | Launch domains | Dental clinic, beauty artist, restaurant |
| FR-2 | Retention period for a picture and previews after a trial ends without a hire (today's default is 90 days in `TrialEndOptions.RetentionDays`, which the code says the Founder has not decided) | Keep 90 days |
| FR-3 | Change to the 1,000-chat default so that turns DMA starts are not counted | Approve |
| FR-4 | Whether the 14-day conversion rule is offered to customers and its wording (C-090 itself is price protection during a contract period) | Offer it, worded exactly as the billing rule works |
| FR-5 | Benchmark sources, their cost and licence | From the decision record (R003) |
| FR-6 | Any consent to learn across customers | Not now |
| FR-7 | Counsel review of claims for health-adjacent domains | Before the dental pack is used |
| FR-8 | Showing per-package ranges to a trial customer | Yes, with the same method for every package |
| FR-9 | Pilot owners for calibration | Two or three per launch domain |
| FR-10 | Abuse limits for open trials beyond one trial per identity | From the Founder's risk view |
| FR-11 | Launch languages | English, Hindi, Marathi |
| FR-12 | Procedure, settled (I3): the process-control changes enforcement needs are made in their own pull request in story 0B and reviewed and merged by the Founder. The digest-bound files touched are the Work Contract template, the ledger validator, the pull request preparation script and the institution-wide instructions, plus one new required control for the standard in `validation/process-control.yaml`; the pull request template and the other office cards are not digest-bound. The revision is bumped by `scripts/verify_process_control.py --refresh` | No separate decision needed; the Founder may name a different route |
| FR-13 | The conversion and payback thresholds at which the 200-rupee cap is kept, raised or lowered, and the number of trials after which the first review happens | Review after the first 50 trials; keep the cap while payback is three months or less |

## Definition Of Done

- Story 0 specifications and decision records approved by the Founder, then each story's requirements passed by their named tests in Docker at the head recorded in the pull request, with the ledger result set only from evidence.
- Every story's pull request shows the AI-Native Conformance section with each of the ten rules met or exempted with a reason; from story 0B on, the ratchet passes.
- Golden journeys and fixtures pass (R038); the synthetic customer completes the whole journey in Docker and then on Demo (R040); measured costs and the first calibration report exist (R039).
- Author review bound to the exact head commit; the Founder reviews and merges; nothing is deployed, charged or sent to a real customer.

## Stop Conditions

Stop and raise a blocker if: the Founder has not approved the story 0 specifications; any `src/` file would be written without its approved specification and header (C-059); a requirement needs a real customer, real money, provider activation or UAT or Production; a Founder-reserved decision blocks a requirement; a hostile-page fixture is not refused; any owner-facing output would state a single-number promise, an unsourced claim or an inflated range; the 200-rupee cap cannot be enforced; a trial could publish, send or spend; Docker validation cannot run; or the work would need an ADR, roadmap or Class 1 change the Founder has not made; a story would ship a touchpoint that fails any of the ten conformance rules without a recorded exemption; a shared-platform change would name DMA or add a DMA-only endpoint, table or screen; or a process-control file would change without the Founder's approval (FR-12).

## Author Review And Simulation Record (2026-12-17)

Author review by the authoring office of its own work (no other office was invoked), against the Founder objective, decisions D1 to D8, the inputs and the architecture and design lenses (requirements coverage, assumptions, interfaces, failure modes, security, operability, reversibility, traceability). Findings and repairs:

| # | Finding | Repair |
|---|---|---|
| F1 | "Goal settings on paid package" and "hire start date" were open to two readings | Interpretations I1 and I2 settled by evidence from ADR-059 C.4, the goal states and `convert_to_paid`; I3 settles the process-control route |
| F2 | The story order contradicted the requirements' own dependencies (12 conflicts, for example the card needed a linter two stories later) | Stories resequenced: 0B carries the linter and the scorecard; R011 moved to story 3, R024 to story 4, R015 with R017 in story 2; R010 uses a general look until the domain packs land |
| F3 | The goal calculator had no home in the tool model | R026 makes it a deterministic declared tool, trial-safe (R017) |
| F4 | The roadmap's rule that the shared platform names no agent and has no DMA-only endpoint, table or screen was not stated | R047, a stop condition and the architecture paragraph |
| F5 | Nothing required the public-observation notice before DMA reads pages | R008 and R019 (DMA-IND-011) |
| F6 | Open trials for any registered customer had no platform-wide cost protection | R048 with the Founder pause switch; FR-10 linked |
| F7 | Conformance rule 7 (Improve) had no requirement | R049 |
| F8 | Conversation language was covered only for the card copy | R011 |
| F9 | The 200-rupee cap had no decision rule for keeping, raising or lowering it | FR-13 |
| F10 | No fallback if the process-control pull request is declined | Note under the story table: the repository-test parts proceed, the process-control parts wait |
| F11 | R044 depended on later stories | The fitness manifest ships in 0B and each later story adds its entries |

Simulation. (a) Mechanical, in the Docker runner: stories partition the requirements exactly once; every dependency points to the same or an earlier story; every reference to a requirement or Founder-reserved decision resolves; each of 16 clauses of the Founder objective maps to a requirement; each of journey steps J0 to J8 and each of the ten conformance rules has a requirement; every requirement has Docker, Demo or Founder evidence. Run 1 found 14 problems (12 ordering, 2 missing requirements); run 2 after the repairs passed with 49 requirements. (b) Tabletop scenarios walked through the requirements:

| Scenario | Traced through | Result |
|---|---|---|
| Rich-data owner (dental clinic) from card to first locked goals | R005 to R040 | Covered end to end |
| Silent owner who never replies | R020, R023, R018, R035 | Covered; spend stays small, trial ends kindly |
| Competitor page carrying hostile instructions | R019, R016, R038 | Covered; refused and logged |
| Flood of registrations draining the cost cap | R009, R048 | Gap found, closed by R048 |
| Owner who speaks Marathi | R006, R011, R014 | Gap found (conversation language), closed in R011 |
| Owner who hires on day 12 | R033, R034, R035 | Covered; offer wording is FR-4 |
| Owner demands a guaranteed number of enquiries | R026, R027 | Covered; range only, "not enough information" when thin |
| A second agent reuses the workspace | R047 | Gap found, closed by R047 |
| Owner edits a preview and expects DMA to learn | R049 | Gap found, closed by R049 |
| Platform IT Expert plans the build from the contract | Order of Work, R041 to R046 | Ordering conflicts and the FR-12 fallback closed |

Limits: this is a paper simulation of the contract. Calibration, conversion, tone and real costs can be shown only by the implementation tests and the pilots (R038 to R040). The pull request author review, bound to the exact head commit, is done after the final push.
