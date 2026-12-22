# WC-212 - Skill Engine: Tool Loop, Governed Inference, Credit Guard And Observation

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
| Evidence status | Authority APPROVED in part; Implementation PARTIAL (PRs #719, #718); Verification PARTIAL; deployment not witnessed |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract |
| Objective | The agent can ask the platform for what it needs, the cost is counted, public facts are read honestly, and every skill routes, speaks and directs the owner through one common conversation layer |
| Customer value | Nothing visible alone: every skill runs on this engine and speaks through its one voice, so every customer gets a consistent experience. It is the first of two contracts that make the first nine skills ready |
| Skills enabled | none directly (the shared engine) |
| Technology stacks clubbed | Python (Professional Runtime, DMA image, AI Runtime, Billing Engine), SQL init chain, JSON fixtures, Terraform (fetch worker, default off) |
| Depends on | ADR-062 to ADR-068 recorded Accepted by the Enterprise Architect (approved by the Founder 2026-12-10). Nothing else |
| Parallel with | Can run beside WC-215 only after this contract's settings keys merge; otherwise first |
| Roadmap | Not an item of `ROADMAP.md`; the Founder approved the deviation for the DMA mesh work (WC-208). `ROADMAP.md` is not edited |
| Decision | `architecture/reference/components/dma-mesh-sequencing-analysis-and-decision.md` (engine first) |
| Handover | `strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md` |

### Status note (2026-12-22, Platform IT Expert, WC-225 Story 0)

The Status row below is the text written at authoring time and is kept. Evidence-supported status by dimension:

| Dimension | Value | Evidence |
|---|---|---|
| Authority | APPROVED (ADR-062 to ADR-068 acceptance; roadmap deviation for the DMA mesh work, WC-208) | Record Control Depends on and Roadmap rows; no current-session authorisation of this contract found in the repo |
| Implementation | PARTIAL | Ledger rows: 100 PASS, 10 PLANNED, 1 BLOCKED, 1 FOUNDER_RESERVED |
| Merge | MERGED (PRs #719, #718) | Delivery ledger; attribution is rule-derived from commit and branch text, not proof of completion |
| Deployment | NOT_WITNESSED | No Environment Deployment run or read-back named in the contract |
| Verification | PARTIAL | 100 of 112 ledger rows PASS; the rest are open, blocked or Founder-reserved |
| Closure | OPEN | Open rows remain; nothing supersedes this contract |

## Execution Instructions (Founder, 2026-12-10)

1. **Analyse first, then plan.** Read the whole contract and every document it names, then write one strategic implementation plan before any code. Combine similar work (the same technology stack, the same component, the same business outcome) so the work is done once, to save time and cost. Before coding, verify read-only the facts the contract marks as unverified and raise a blocker if one fails.
2. **Implement all stories first.** Do not run Docker tests after each story. Write the tests alongside the code, in the order of the stories.
3. **Test once, at the end.** Plan one complete Docker test pass after every story is implemented. Fix failures by requirement id and re-run only the failing groups, then run one final full pass.
4. **Do not run the pre-checks of commit or pull request preparation locally.** Let the real pull request checks run. Follow the pull request rules anyway: the template headings, conventional commit subjects (not sentence case, no WC number first), body lines of 100 characters or fewer, the `Co-authored-by` trailer, and the ledger bound to the contract digest.
5. **Do not watch.** Do not poll or wait on pull request progress or any batch run. Push, report, and stop.
6. Standing rules: Docker only, no host Python, no credential in DMA, stop and raise a blocker on any Stop Condition, the Founder merges.

## Authority And Scope

In scope: the work in the stories below, built from the accepted packs and specifications. Each requirement names its source in the last column of the index; the source text is the specification and this contract is the authority to build it.

Out of scope, each needing its own authority: any lift of `PublishSandboxOnly`; any deployment, spend, provider activation or setting value in UAT or Production; any ADR, `ROADMAP.md` or Class 1 change; legal opinions; published prices.

### Known gaps stated honestly

- The skill content is not in this contract: see the skill wave contracts.
- Sources marked unverified in pack C section 4 stay unselectable in every environment.

## Traceability To The Blueprint

Trace key: **groups** are the 14 API groups of the mesh blueprint (`strategy/dma-brainstorm/sa-mesh.html`); **steps** are steps of its twelve-step worked journey; **build order** is the start-here page.

| Trace | Value |
|---|---|
| Groups | A, D, M, C, O (and settings under all) |
| Journey steps | 1 to 6 of the worked journey (invoke, WAITING_TOOLS, observe, results, estimate and infer, proposal) |
| Build order | Build order rows 1 to 5 |
| ADRs | ADR-062, ADR-063, ADR-064, ADR-065, ADR-066; ADR-043 and TB-11 extended by REQ-14; ADR-069, ADR-070, ADR-071 (all PROPOSED, taken in the Founder's role) |
| Sources | `architecture/reference/components/dma-group-a-skill-invocation-build-pack.md`; `architecture/reference/components/dma-group-m-credit-guard-build-pack.md`; `architecture/reference/components/dma-group-d-inference-build-pack.md`; `architecture/reference/components/dma-group-o-conversation-layer-build-pack.md`; `architecture/reference/components/dma-group-c-observation-build-pack.md` |
| Also read | `dma-mesh-implementation-start-here.md`, `dma-mesh-decision-record.md` (FD-1 to FD-25), `dma-mesh-platform-architect-2026-12-10.md`, `dma-mesh-it-expert-facts-2026-12-10.md`, the wire contract under `architecture/reference/api-specs/` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Per the Execution Instructions, implement every story first and test once at the end.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | Replay fixtures | none | WC212-R001 to WC212-R002 |
| 2 | Settings machinery, Thread Catalog rows and registry rows | none (inert, default off) | WC212-R003 to WC212-R005 |
| 3 | Tool loop and the closed tool arguments (pack A) | ADR-062, ADR-064 | WC212-R006 to WC212-R029 |
| 4 | Credit guard: estimate, ladder, expiry, balance (pack M) | ADR-066; the catalogue rows of story 2 | WC212-R030 to WC212-R047 |
| 5 | Governed inference for skills (pack D) | ADR-065; the personal-data scrub step confirmed or built (C-078) before the kind is enabled | WC212-R048 to WC212-R067 |
| 6 | Conversation layer: router, owner message, voice, direction and language (pack O) | pack D layers; a fake context port until WC-213; ADR-043 and TB-11 (REQ-14 raised to the Enterprise Architect) | WC212-R068 to WC212-R090 |
| 7 | Observation with safe fetching, and the fetch worker (pack C) | ADR-063; the fetch worker authentication choice and spend (Founder, Enterprise Architect, Security Architect) | WC212-R091 to WC212-R111 |
| 8 | Engine exit | all previous stories | WC212-R112 |

## Canonical Requirement Index

One stable `WC212-RNNN` identifier per normative obligation. The last column is the source requirement it carries over unchanged; a row marked `none` is blocked until its pack exists and the Founder accepts it.

| ID | Requirement | One test and where | Source requirement |
|---|---|---|---|
| WC212-R001 | The walkthrough conversations and the 39 conformance scenarios are extracted unchanged into `tests/fixtures/dma-mesh/`, one file per scenario, and a test fails when a file differs from the page data it came from | extraction equality test, Docker | start-here section 7 |
| WC212-R002 | Every pack replay test reads its scenarios only from `tests/fixtures/dma-mesh/`; a test finds no scenario text copied into any other test file | repository scan test, Docker | start-here section 7 |
| WC212-R003 | Settings machinery: the deployment-input validator accepts the new closed value kinds (list, time window, pattern string), the workload module variable and runtime maps carry every new `dma_*` key default-off, and a contract test proves every environment maps every key; UAT and Production values stay `{}` | settings contract tests over `scripts/goal006_deployment_inputs.py` and the Terraform plan, Docker | PA 6.1 to 6.7 |
| WC212-R004 | Thread Catalog migration adds `media.*`, `observation.read.<source>` and the credit units, every one `PENDING_FOUNDER_AUTH` with value 0; no unit can be enabled until the Founder enters its value (C-091) | init-chain lint, idempotent re-run and a test that an unvalued unit refuses a reservation, Docker | PA 9 step I-1 |
| WC212-R005 | Provider registry row `provider-google-places` exists with no placeholder secret; the Founder enters the key through the registry screen; the key is never present in a result, log or image | registry and redaction tests, Docker; Founder key entry recorded on Demo | PA 5.1 to 5.4 |
| WC212-R006 | The capability `tool-loop` is refused in UAT and Production while the PR leg is not on mutual TLS | settings and admission test, Docker | GA-R017 (Pack A) |
| WC212-R007 | Version negotiation: the pinned schema version is the first request's; a required tool against a non-`tool-loop` adapter is refused at admission; no runtime downgrade | negotiation matrix test, Docker | GA-R018 (Pack A) |
| WC212-R008 | A kill switch set mid-loop stops the loop at the next step, fail closed | orchestrator test, Docker | GA-R019 (Pack A) |
| WC212-R009 | A terminal result for a 1.1.0 request carries the owner-facing content only as `output.ownerMessage` of the closed `OwnerMessage` schema; a missing field, an unknown field or a second `ask` is refused by the schema | `tests/contract/` schema test over fixtures, Docker | GA-R020 (Pack A) |
| WC212-R010 | A result whose output carries free owner prose outside `ownerMessage` is refused at the adapter boundary with `ADAPTER_OWNER_PROSE_REFUSED` and the owner receives nothing from it | DMA test over all `OPERATIONS` plus a PR adapter-gateway test with a prose fixture, Docker | GA-R021 (Pack A) |
| WC212-R011 | The manifest loader requires the skill block fields `skillId`, `catalogueCodes`, `prerequisites` and `proposalTypes` and validates them against `SkillBlockIdentityV1_1`; `prerequisites` hold stable ids only | manifest loader unit test over the manifests of `src/digital-marketing-agent/contracts/`, Docker | GA-R022 (Pack A) |
| WC212-R012 | The loader refuses an unqualified numeric alias, an alias under two stable ids, two stable ids for one catalogue code and a stable id repeated across manifests; an alias never resolves a skill | manifest loader unit test with collision fixtures (the five colliding CDE aliases), Docker | GA-R023 (Pack A) |
| WC212-R013 | A `proposalTypes[]` entry whose kind is outside the closed list of 18 kinds is refused by the loader; a proposal whose kind and payload type are not declared by the skill version is refused before the result is returned | loader and `ProposalGuard` unit test, Docker | GA-R024 (Pack A) |
| WC212-R014 | A 1.0.0 request never receives `WAITING_TOOLS`, `toolRequests` or `continuation` | `tests/professional-runtime/test_agent_runtime_adapter.py`, new case, Docker Python runner | GA-R001 (Pack A) |
| WC212-R015 | PR sends 1.1.0 only when the descriptor lists `tool-loop` and a `1.1.x` minor | same file, descriptor matrix | GA-R002 (Pack A) |
| WC212-R016 | `AdapterInvocationV1_1` validates against the schema; `WAITING_TOOLS` requires `stepNumber`, `toolRequests`, `continuation`, `limits`; other states forbid `toolRequests` and `continuation` | `tests/contract/` schema test over fixtures, Docker | GA-R003 (Pack A) |
| WC212-R017 | A request for an undeclared tool ends in `ADAPTER_TOOL_NOT_DECLARED` and runs no tool | `ToolLoopOrchestrator` unit test, Docker | GA-R004 (Pack A) |
| WC212-R018 | `tool-results` is idempotent: the same `(invocationId, stepNumber, token)` returns the same body, `replayed: true`, and runs nothing | orchestrator unit test, Docker | GA-R005 (Pack A) |
| WC212-R019 | A wrong token or unknown step is `ADAPTER_CONTINUATION_INVALID`; wrong ids are `ADAPTER_TOOL_RESULTS_MISMATCH`; state stays `WAITING_TOOLS` | orchestrator unit test, Docker | GA-R006 (Pack A) |
| WC212-R020 | `maxSteps` is enforced; step 7 of a limit of 6 ends `FAILED` with `ADAPTER_TOOL_LIMIT_REACHED` | orchestrator unit test, Docker | GA-R007 (Pack A) |
| WC212-R021 | A step that would cross the envelope deadline ends `FAILED` with `ADAPTER_STEP_DEADLINE` | orchestrator test with a fake clock, Docker | GA-R008 (Pack A) |
| WC212-R022 | DMA resumes from `continuation` on a different replica: two `SkillOperationRouter` instances give the same next step | `src/digital-marketing-agent/tests/test_tool_loop.py`, Docker | GA-R009 (Pack A) |
| WC212-R023 | Every terminal proposal has an empty `sideEffects`; a non-empty one ends the invocation with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT` | DMA test over all `OPERATIONS`, Docker | GA-R010 (Pack A) |
| WC212-R024 | DMA makes no outbound connection: a socket attempt in any operation fails, and the image has no egress rule | DMA test with network disabled, plus the workload policy check, Docker | GA-R011 (Pack A) |
| WC212-R025 | Emergency stop and cancel in `WAITING_TOOLS` stop dispatch; a late tool result is recorded as evidence only | orchestrator test, Docker | GA-R012 (Pack A) |
| WC212-R026 | `observe.read` results carry `untrusted: true` and are never merged into prompt layers L1 to L4 | `InferenceToolHandler` and prompt composer test, Docker | GA-R013 (Pack A) |
| WC212-R027 | PR prices every request from its own price list; a lower `costClass` than the real one is refused | credit handler test, Docker | GA-R014 (Pack A) |
| WC212-R028 | An operation that does not yield behaves byte-for-byte as before (existing `OPERATIONS` regression) | existing DMA test suite stays green, Docker | GA-R015 (Pack A) |
| WC212-R029 | A skill with a six-step operation completes through at least two tool steps in a replayed profiling walkthrough with no live provider | acceptance replay of the profiling walkthrough, Docker, synthetic customer | GA-R016 (Pack A) |
| WC212-R030 | A late settlement over the allowance is booked as platform cost, not to the customer | settle test, .NET Docker runner | GM-R020 (Pack M) |
| WC212-R031 | Top-up contents recompute from the plan price and fail the build if margin would fall under the floor | calculator test, Docker | GM-R021 (Pack M) |
| WC212-R032 | A credit top-up cannot be used by the boost executor | guard test, Docker | GM-R022 (Pack M) |
| WC212-R033 | A customer-funded top-up entry, an Invoice 2 line and the 10% fee cannot be created while the Founder has not enabled them; the request is refused and nothing is written | guard test with the dormant setting, Docker | GM-R024 (Pack M) |
| WC212-R034 | A tool call without a `RESERVED` receipt does not run (existing behaviour stays) | `tests/billing-engine` and gateway test, Python Docker | GM-R001 (Pack M) |
| WC212-R035 | `estimate` returns `PROCEED`, `NEEDS_OWNER_YES` or `DENY` and creates no hold | allowance service test with PostgreSQL in Docker | GM-R002 (Pack M) |
| WC212-R036 | A final render without an approved preview is `DENY / LADDER_NOT_SATISFIED`; a preview without a sketch likewise unless marked simple (level 1 case 8) | `LadderGuard` test, Docker | GM-R003 (Pack M) |
| WC212-R037 | A second retry on one item is `NEEDS_OWNER_YES` (level 1 case 9) | ladder test | GM-R004 (Pack M) |
| WC212-R038 | The same estimate or reserve with the same key returns the same answer and holds once (level 1 case 10) | idempotency test | GM-R005 (Pack M) |
| WC212-R039 | Two concurrent reserves cannot exceed the allowance | concurrency test with PostgreSQL in Docker | GM-R006 (Pack M) |
| WC212-R040 | An unused reservation becomes `EXPIRED` at `expiresAt` and frees the units; settle after expiry is `ESTIMATE_EXPIRED` | sweeper test with a fake clock, Docker | GM-R007 (Pack M) |
| WC212-R041 | A component with no Thread Catalog entry is `price_unknown`: no run, no hold | catalogue test | GM-R008 (Pack M) |
| WC212-R042 | Actual above the hold is recorded as an overrun and reconciled; a discrepancy blocks new spend for that relationship | existing reconcile tests extended | GM-R009 (Pack M) |
| WC212-R043 | `balance` returns plain summaries with no unit names and no other tenant's data | route and row-security tests | GM-R010 (Pack M) |
| WC212-R044 | Allowance reached returns the two owner choices (wait, or a top-up) and never charges | handler test | GM-R011 (Pack M) |
| WC212-R045 | Rates and ceilings are read from catalogue and Pricing records; a skill supplying a rupee amount is rejected | handler test | GM-R012 (Pack M) |
| WC212-R046 | The conversation path's reservations are unchanged | existing WC-134 and ADR-034 tests stay green | GM-R013 (Pack M) |
| WC212-R047 | Content walkthrough replay: three previews estimated, reserved, settled inside the allowance; a final without preview refused | acceptance replay, Docker | GM-R014 (Pack M) |
| WC212-R048 | A `SKILL_COMPLETION` call resolves, reserves, generates, settles in that order; an out-of-order call is refused | `tests/ai-runtime/test_conversation_generation.py` extended and BP owner tests, Docker | GD-R001 (Pack D) |
| WC212-R049 | A call without a pinned layer version is refused with `prompt_version_unknown` and no model call is made | PromptComposer unit test, Docker | GD-R002 (Pack D) |
| WC212-R050 | The composed prompt digest is stable for the same layers and changes when any layer version changes | PromptComposer unit test, Docker | GD-R003 (Pack D) |
| WC212-R051 | A published layer version cannot be edited or deleted; retire hides it from new bindings only | BP data test (PostgreSQL in Docker) | GD-R004 (Pack D) |
| WC212-R052 | Requested tier unavailable falls back exactly one tier down and the result names it; two tiers down is refused | `GovernedGenerationService` test, Docker | GD-R005 (Pack D) |
| WC212-R053 | A repeated call with the same `(invocationId, stepNumber, toolRequestId)` returns the original result and makes no second model call | generation idempotency test, Docker | GD-R006 (Pack D) |
| WC212-R054 | Observed content in L5 is delimited and marked untrusted; an instruction inside it does not change the output class in the fixture set | prompt-injection fixture test (C-062), Docker | GD-R007 (Pack D) |
| WC212-R055 | Personal data classes in the input are scrubbed before dispatch and recorded (C-078) | scrub test with fixtures, Docker | GD-R008 (Pack D) |
| WC212-R056 | A reservation is released on failure and cancellation, left reserved and reconciled on unknown outcome | existing release and reconcile tests extended, Docker | GD-R009 (Pack D) |
| WC212-R057 | `conversationId` is optional only for `SKILL_COMPLETION`; a `PROFESSIONAL_RESPONSE` or `CONVERSATION_SERVICE` without it is still refused | request validation test, Docker | GD-R010 (Pack D) |
| WC212-R058 | The existing conversation reply path is unchanged | existing WC-134 suite stays green, Docker | GD-R011 (Pack D) |
| WC212-R059 | Layer publish is Founder-only; a credential-looking layer text is refused | BP controller tests, Docker | GD-R012 (Pack D) |
| WC212-R060 | The inference tool in a replayed profiling walkthrough returns text with a named model and cost, with no live provider (fake provider) | acceptance replay, Docker | GD-R013 (Pack D) |
| WC212-R061 | A skill that sends `L1` or `L2` different from the BP-chosen versions is refused | prompt layer test, Docker | GD-R014 (Pack D) |
| WC212-R062 | `CONVERSATION_SERVICE` is admitted with a required closed `purpose` (`ROUTE` or `COMPOSE`) and a required `conversationId`; a request with a `skillCompletion` block, another purpose or no `conversationId` is refused | `ConversationInferenceOwner` request validation test, .NET Docker runner | GD-R015 (Pack D) |
| WC212-R063 | For `CONVERSATION_SERVICE` BP composes L1 and L2 (current published), L3 (the domain layer BP chose) and L4 (`conversation.route@v` or `conversation.compose@v` from the pinned conversation layer version); an unpinned or unpublished L4 is refused with `prompt_version_unknown` and no model call | PromptComposer unit test, Docker | GD-R016 (Pack D) |
| WC212-R064 | The `CONVERSATION_SERVICE` kind is disabled until the scrub step is confirmed for every tier; while disabled `resolve` refuses it and no model is called | `ConversationInferenceOwner` test with the kind flag, .NET Docker runner | GD-R017 (Pack D) |
| WC212-R065 | A repeated `CONVERSATION_SERVICE` call with the same `(conversationId, turnId, purpose)` returns the original result and makes no second model call; a different purpose gives a different `requestDigest` | generation idempotency test, Docker | GD-R018 (Pack D) |
| WC212-R066 | A `CONVERSATION_SERVICE` call follows resolve, credit estimate, reserve, generate, settle in that order, falls back one tier down only, and releases the reservation on failure | `GovernedGenerationService` and BP owner tests, Docker | GD-R019 (Pack D) |
| WC212-R067 | A conversation layer version cannot be released until its replay set passes (ADR-064 section 4), and only the Founder publishes it | BP controller and release gate test, Docker | GD-R020 (Pack D) |
| WC212-R068 | The router resolves a turn deterministically, before any model call, when a question is pending (to the skill that asked), an approval item is open (to its skill) or the owner gives an explicit command | router unit tests over replayed walkthrough turns, Docker | GO-R001 (Pack O) |
| WC212-R069 | When rules do not decide, the router classifies through the governed inference chain as the kind `CONVERSATION_SERVICE`, purpose `ROUTE`, and returns a decision `{skillId, operation, mode, reasonCode, confidence}` with a reason; with low confidence it asks **one** clarifying question and never asks the owner to name a skill | router test with a fake model, Docker | GO-R002 (Pack O) |
| WC212-R070 | The router never selects a skill outside the relationship's plan, whose prerequisites are not ready or that the kill switch holds; it says plainly that it is not part of her plan or not ready yet, with no rupee amount | router test over the skill graph fixture, Docker | GO-R003 (Pack O) |
| WC212-R071 | A skill returns an `OwnerMessage` of a closed schema (`observed`, `unknown`, `ask`, `nextStep`, `options`, `evidenceRefs`); a skill that returns free prose for the owner is refused at the adapter boundary with `ADAPTER_OWNER_PROSE_REFUSED` (pack A GA-R020 and GA-R021) | closed-schema validation test in the overlay schema, Docker | GO-R005 (Pack O) |
| WC212-R072 | The composer renders an `OwnerMessage` in her language and channel using only the pinned layers L1, L2, L3 and L4 (`conversation.compose@v`); the same input gives the same structure | composer test with a fake model, Docker | GO-R006 (Pack O) |
| WC212-R073 | A composed message has zero or one question, reflects at least one observed or said fact before the question when one exists, and states each unknown plainly | `VoiceConductLinter` tests, Docker | GO-R007 (Pack O) |
| WC212-R074 | The layer never asks for a fact that is present in the context (observed or said) | linter test over a context fixture, Docker | GO-R008 (Pack O) |
| WC212-R075 | Every composed message ends with exactly one next step or one question, except an explicit close | linter test, Docker | GO-R009 (Pack O) |
| WC212-R076 | The `JourneyPlanner` chooses the next step from the skill prerequisites of the admitted manifest, her plan depth and goals; the same inputs give the same choice; it never proposes a skill whose prerequisite is not ready | planner test over the skill graph, Docker | GO-R010 (Pack O) |
| WC212-R077 | Her language preference is stored as an `OWNER_SAID` fact; messages are composed natively in en-IN, hi-IN and mr-IN where enabled; a language not enabled falls back to English with one honest line | language service tests, Docker | GO-R011 (Pack O) |
| WC212-R078 | Channel renderings (portal, WhatsApp) respect the length caps (the induction cap of 1,200 characters stays the maximum reply) and share the language rules of `AlertBodyComposer` | rendering tests, Docker | GO-R012 (Pack O) |
| WC212-R079 | `VoiceConductLinter` is one implementation: pack I's `voice.conduct` and the composer call the same code | import-identity test, Docker | GO-R013 (Pack O) |
| WC212-R080 | When a turn moves from one skill to another, the new skill receives the context through `context.read`, the owner is not asked again for what is known, and the hand-over is a timeline event | continuity test with fakes, Docker | GO-R014 (Pack O) |
| WC212-R081 | The existing induction turn runs through the layer and the profiling walkthrough replay passes with the same meaning | acceptance replay over the walkthrough fixtures, Docker | GO-R015 (Pack O) |
| WC212-R082 | Routing and composing calls are metered through the credit guard; `credit.estimate` returns units for a turn and no rupee value appears in any message | metering test, Docker | GO-R017 (Pack O) |
| WC212-R083 | The profiling walkthrough replays end to end through router, skill, composer and planner with fakes and produces messages that satisfy GO-R007 to GO-R009 | acceptance replay, Docker | GO-R018 (Pack O) |
| WC212-R084 | `CONVERSATION_SERVICE` is a distinct operation kind with a required closed `purpose` (`ROUTE` or `COMPOSE`) and a required `conversationId`; a request with a `skillCompletion` block, without a `conversationId` or with another purpose is refused | `ConversationInferenceOwner` tests, .NET Docker runner | GO-R019 (Pack O) |
| WC212-R085 | The `CONVERSATION_SERVICE` kind stays disabled until the scrub step is confirmed for every tier (C-078); while disabled neither routing nor composing calls a model | `ConversationInferenceOwner` test with the kind flag, .NET Docker runner | GO-R020 (Pack O) |
| WC212-R086 | The planner reads prerequisites (`needs[]`, `anyOf[][]`) only from the admitted manifest block `prerequisites`; a prerequisite present only in `skills-data.js` is ignored | planner test with a manifest fixture and a divergent data-file fixture, Docker | GO-R021 (Pack O) |
| WC212-R087 | A prerequisite is met only when Business Platform reports the fact `skill_outcome_ready(skillId)`; with no fact the planner says the skill is not ready and offers the one step that makes it ready | planner test with and without the fact, Docker | GO-R022 (Pack O) |
| WC212-R088 | A routing decision is written as a timeline event carrying skill, operation, mode and reason code and no model text, and is never used as authority; with `dma_conversation_layer_enabled` off no event is written | router test over the timeline fake, Docker | GO-R023 (Pack O) |
| WC212-R089 | A customer-facing draft (a proposal of kind `MESSAGE_REPLY` or `MESSAGE_OUTBOUND`) is never composed or rewritten by the conversation layer; it reaches the owner as an approval item checked by group I with the same `VoiceConductLinter` | composer boundary test over proposal fixtures, Docker | GO-R024 (Pack O) |
| WC212-R090 | A `CONVERSATION_SERVICE` call is idempotent by `(conversationId, turnId, purpose)`: a replay returns the original answer and makes no second model call; fallback goes down one tier only | inference chain test with a fake model, .NET Docker runner | GO-R025 (Pack O) |
| WC212-R091 | `observe.read` runs only through `ConstitutionalToolGateway`; no source adapter can run without a `RESERVED` receipt | gateway test, Python Docker | GC-R001 (Pack C) |
| WC212-R092 | A source with no registry row or no Thread Catalog unit is `source_not_enabled` and makes no call | registry test, Docker | GC-R002 (Pack C) |
| WC212-R093 | A fresh cache hit returns `fromCache: true`, cost 0, and makes no call | handler test, Docker | GC-R003 (Pack C) |
| WC212-R094 | A down source returns `partial` or `source_unavailable` with a limitation and no invented fact | adapter test with a failing fake, Docker | GC-R004 (Pack C) |
| WC212-R095 | The read budget refuses before the provider is contacted and returns `read_budget_reached` | `ObservationCallLedger` test with PostgreSQL in Docker | GC-R005 (Pack C) |
| WC212-R096 | A Google-derived fact older than 30 days is not returned (`retention_expired`) and is purged | retention and purge test, Docker | GC-R006 (Pack C) |
| WC212-R097 | A competitor read is stored only against the requesting relationship; another relationship cannot read it | row-security test, Docker | GC-R007 (Pack C) |
| WC212-R098 | `SafeFetcher` refuses private, loopback, link-local, metadata and IPv4-mapped addresses, and a hostname that resolves to one, including after a redirect | fixture matrix test, Docker | GC-R008 (Pack C) |
| WC212-R099 | `SafeFetcher` enforces scheme, redirect count, size and time limits and honours robots rules | local test server in Docker | GC-R009 (Pack C) |
| WC212-R100 | Page text is returned as quoted evidence with `untrusted: true`; an injected instruction in a fixture page does not reach layers L1 to L4 | prompt-injection fixture test (C-062), Docker | GC-R010 (Pack C) |
| WC212-R101 | `site.audit` returns facts only (no page body) and at most 200 facts | adapter test, Docker | GC-R011 (Pack C) |
| WC212-R102 | The tool result and logs contain no key, token or vault path | secret-pattern scan, Docker | GC-R012 (Pack C) |
| WC212-R103 | Sources whose status in section 4 is NO, AFTER an unmet step or unverified (including `google.business_profile`, Search Console and analytics, AI-answer sampling, `search.local_results`, directories, `google.place_search`, `instagram.business_discovery`, `instagram.public_profile` and `facebook.page_public`) are not selectable in any environment | registry test, Docker | GC-R013 (Pack C) |
| WC212-R104 | Profiling replay: public presence read (Places and site audit fixtures) feeds `enrich_public_footprint`, and a Said-versus-Observed gap appears with both facts | acceptance replay, Docker | GC-R014 (Pack C) |
| WC212-R105 | `instagram.connected_media` reads only the owner's connected account, returns `needs_connection` without one and `scope_missing` without `instagram_basic`, and returns posting rhythm facts (count and dates) tagged `OBSERVED` | adapter test with a fake Graph client, Docker | GC-R015 (Pack C) |
| WC212-R106 | A connection without the `instagram_basic` scope returns `scope_missing`; the scope-extension step is a prerequisite for any live Instagram read | adapter test, Docker | GC-R016 (Pack C) |
| WC212-R107 | A competitor read through `google.place_public` runs only for a place the owner named or confirmed and only when the platform supplies the source-policy target class; a permission flag typed by a skill is ignored; the result is stored against the requesting relationship with the `google_derived` tag for at most 30 days and is never returned to another relationship | adapter and row-security test, Docker | GC-R017 (Pack C) |
| WC212-R108 | A `site.audit` read of a competitor site returns `source_not_enabled` until the fetch worker and its qualification exist, and then keeps the same ownership and retention rules and the one-request-per-host-per-second limit | registry test and fixture server, Docker | GC-R018 (Pack C) |
| WC212-R109 | A connected read (`google.business_profile`, Search Console, analytics, `meta.page_insights`) runs in Business Platform on the family interface, never in PR or DMA; it needs a source row and a Thread Catalog unit, tags Google data `google_derived`, keeps it at most 30 days and writes nothing | BP read route test with a fake family interface, .NET Docker runner | GC-R019 (Pack C) |
| WC212-R110 | The optional source `google.place_search` is labelled "place search order, not the local pack" in every fact and is not selectable until its registry row, Thread Catalog unit and terms check exist | registry test, Docker | GC-R020 (Pack C) |
| WC212-R111 | Fetch worker for `site.audit`: an always-warm app in its own Container Apps environment, subnet and network security group, reachable only through a one-way private endpoint, with no secret in its environment; independent negative tests prove it cannot reach the platform network or any secret | INST-015 negative tests and Demo qualification; the authentication choice (signed token against mutual TLS) is decided by the Enterprise Architect and Security Architect first | PA 2.1 to 2.6 |
| WC212-R112 | Engine exit: the profiling walkthrough replays pass in Docker with a fake provider and fake observation sources; every tool result carries its cost; a tool outside the nine is refused | acceptance replay over `tests/fixtures/dma-mesh/`, Docker; verdict in `OUT/results.jsonl` | sequencing decision step 1 |

## Founder Gates

- Authorize the implementation session for this contract.
- Enter Thread Catalog values before any metered unit is enabled (C-091).
- Confirm the personal-data scrub step before the inference kind is enabled.
- Authorize the fetch worker spend and its authentication choice; create the Places key and enter it through the registry screen.
- Authorize each Demo settings value in a pull request; UAT and Production stay `{}`.

## Docker Validation Path

| Stack | Command pattern |
|---|---|
| Python (PR, AIR, DMA, WBE, trust layer) | `docker compose --profile test-python run --rm test-runner-python pytest <path> -v` and `... ruff check src/` |
| .NET (BP, CE) | `docker compose --profile test-dotnet run --rm test-runner-dotnet dotnet test <project> --filter <name>` |
| .NET tests that need PostgreSQL | the Testcontainers `docker run` command in section 4 of the start-here page |
| Requirement ledger | `scripts/validate_requirement_ledger.py` in the Python runner |
| Replay and acceptance | the synthetic-customer harness (`scripts/run_acceptance_with_synthetic_customers.sh`); the verdict is in `OUT/results.jsonl`, not the green tick |
| Pull request | Follow the pull request rules; do not run the local pre-checks (Execution Instructions 4); the Founder merges |

Coverage gates stay at 90% line and 80% branch. Commit subjects follow `validation/commit-message-policy.json`. Every `src/` file starts with the C-059 header naming the pack section it implements.

## Demo, Then UAT, Then Production

1. **Docker:** every row passes in the Docker runners at the head recorded in the pull request.
2. **Demo:** each switch is turned on by a Founder-authorized settings pull request that quotes the authorization (S5, S8) and a Founder-started deployment. Demo runs with synthetic customers unless the story says otherwise.
3. **UAT:** not provisioned for these components. `uat.json` stays `{}` until the Founder authorizes values; any UAT start also needs the items marked UAT in the Production readiness list of the handover memo.
4. **Production:** same rule, after the Founder's gates for this slice and the Production readiness list. Nothing here turns a switch on in Production.

## Rollout And Rollback

Every new key is a default-off `dma_*` setting. Rollback of any story is the same three moves: set the story's switch off through the settings path (a settings change, no image change); if an image is at fault, redeploy the previous image digest; database changes are additive and idempotent update-class files, so nothing is dropped. Each source below adds its own steps.

### Pack A: rollout and rollback

1. Stage 0 (Docker): all GA tests green; the v1.0.0 regression green.
2. Stage 1 (Demo, synthetic customer): descriptor lists `tool-loop`; one skill (`MARKET_RESEARCH_AND_MATURITY`, operation
   `PUBLIC_ENRICHMENT`) uses it behind the setting `dma_tool_loop_skills` (the skills allowed to use the loop, empty by default); the replay run records PASS in the acceptance results, not only a green step.
3. Rollback: remove `tool-loop` from the descriptor (or empty `dma_tool_loop_skills`). PR then sends 1.0.0 and passes facts in the
   payload as it does today. No data migration is needed; `ToolLoopState` rows are ignorable.

### Pack M: rollout and rollback

Flags `dma_credit_estimate_enabled`, `dma_credit_ladder_enabled` and `dma_reservation_expiry_enabled`, off by default; the existing reserve, settle and release behave as
today. Stage 1 on Demo with fake providers. Rollback: flags off; the added columns are nullable and ignorable; no migration needs
undoing.

### Pack D: rollout and rollback

Behind a per-environment flag `dma_skill_completion_enabled`, off by default. The `CONVERSATION_SERVICE` kind is also off until the scrub is confirmed and is used only with `dma_conversation_layer_enabled` of pack O. Stage 1 on Demo with a fake provider and then the
Founder's own test account; the Founder starts any live-provider run. Rollback: turn the flag off; the conversation path and its
tables are untouched; `prompt_layers` rows stay and are ignored.

### Pack O: rollout and rollback

Default off (`dma_conversation_layer_enabled`). Demo first with synthetic customers; each language is a separate Founder-authorized setting after native-speaker sampling. Rollback: set the flag off; conversations return to the single-skill behaviour and the existing induction reply. No data migration; the language preference is an ordinary fact.

### Pack C: rollout and rollback

Setting `dma_observation_sources` (the list of enabled sources, empty by default). Stage 1 on Demo with fixtures and fakes. Stage 2 with live `google.place_public`
and `site.audit` on a pilot owner's own business, only after the Founder starts it and the Thread Catalog units exist.
Rollback: flag off per source; cached rows expire by retention; no migration needs undoing.

## Definition Of Done

- Every row of the index has its test passing in Docker at the head recorded in the pull request body (one full pass at the end), and `scripts/validate_requirement_ledger.py` passes against the ledger bound to this file's digest.
- Each source's own done oracle is satisfied for the rows this contract carries.
- The exit row is evidenced as its test says; the Founder reads the verdict where the test says so.
- Author review, then the Founder reviews and merges; the implementer does not merge. `PROJECT_STATE.md` is updated at session close.

### Pack A: done oracle

Pack A is built when GA-R001 to GA-R024 pass in Docker at the recorded head, the v1.0.0 regression is unchanged, the
profiling replay passes in the acceptance results, and the Founder has seen a synthetic-customer run on Demo. Nothing is
deployed without a separate Founder start.

### Pack M: done oracle

Pack M is built when GM-R001 to GM-R014 and GM-R020 to GM-R025 pass in Docker at the recorded head, the existing ADR-034, WC-134 and WC-170 billing
tests are unchanged, every enabled component has a Thread Catalog entry, and a replay shows previews metered and a skipped
ladder rung refused. Nothing is deployed without a separate Founder start.

### Pack D: done oracle

Pack D is built when GD-R001 to GD-R020 pass in Docker at the recorded head, the WC-134 conversation suite is unchanged, the
flag is off by default, and a Demo replay shows a skill completion with a named model and cost. Nothing is deployed without a
separate Founder start.

### Pack O: done oracle

The profiling walkthrough replay passes through the router, an `OwnerMessage`, the composer and the planner with fakes in Docker; every composed message satisfies the voice linter; GO-R001 to GO-R025 pass; with the flag off nothing changes in the existing conversation tests; the two language gates are recorded; and no skill returns free prose.

### Pack C: done oracle

Pack C is built when GC-R001 to GC-R020 pass in Docker at the recorded head, the `SafeFetcher` matrix is green, no unverified
source is selectable, the Thread Catalog units exist for the enabled sources, and a profiling replay shows Said and Observed
facts side by side. Nothing is deployed without a separate Founder start.

## Stop Conditions

- A pack statement is contradicted by the code or by a provider fact: stop and raise a blocker to the Chief Solution Architect; do not fix it silently.
- A design needs a credential, provider key, token or vault path inside DMA, or in any result, log, prompt, image or database row an agent can read.
- Any tool beyond the nine of pack A, or any write, send, publish or pay tool; DMA returns proposals with empty side effects.
- Any rupee amount, rate, ceiling or allowance in code or in a skill that has no basis in the Thread Catalog or the Pricing records.
- Any publishing outside `SandboxAccountIds` while `PublishSandboxOnly` is set; the lift is the Founder's act (FD-24).
- Behaviour that depends on a legal reading (consent, tax, likeness, reportable material) without a `counsel_status` and the stricter interim default.
- Any change to `ROADMAP.md`, a Class 1 document or an ADR; raise a request instead.
- Any host Python, virtual environment or host runner; if an approved Docker runner is missing or fails before running the check, stop and report.
- Missing current-session Founder authorization for this contract or for a deployment, a spend or a setting value.

### Pack A: open decisions and stops

**Decided since this pack was written** ([dma-mesh-decision-record.md](dma-mesh-decision-record.md)): FD-1 (the loop, accepted), FD-10 (gateway form: library, observation in PR, media in AIR), FD-11 (kill switch: platform setting per skill and per relationship, checked before invoking and at dispatch), FD-13 (the adapter manifest is the catalogue source), and the launch defaults of its section 3.6 (6 steps, 65,536 bytes). Rows 12.1 to 12.4 below remain open only for the Enterprise Architect to record as ADRs and for replay to confirm the numbers.

| # | Question | Owner | Effect until decided |
|---|---|---|---|
| 12.1 | ADR for REQ-01 (the loop) | Enterprise Architect | Nothing in sections 4 to 6 is built |
| 12.2 | Where the kill switch lives (REQ-02 d). `skill_disabled` is raised at the door | Enterprise Architect | Case 1 is specified, not built |
| 12.3 | Catalogue authority: BP `skills` table or the adapter manifest (REQ-03) | Enterprise Architect | The "declared tools" list is read from the adapter manifest in this pack |
| 12.4 | Default `maxSteps` of 6 and 65,536 bytes of continuation are placeholders | Platform IT Expert after the first replay | Configurable, no code change |

Stop and raise a blocker if a design needs DMA to hold a credential, open a connection, store state between calls or return a
non-empty side-effects list.

### Pack M: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 12.1 | Per-component allowances, item ceilings and month caps per plan from the reverse estimate plus 50% | Business Architect, Founder after the pilot (FD-16) |
| 12.2 | Top-up purchase flow and contents (deferred in WC-136) | Separate Work Contract |
| 12.3 | Included boost accounting. **DECIDED 2026-12-10 (Enterprise Architect, record section 3.10):** one wallet model (U5), contingent on the Founder's acceptance of the batch 2 reading (FF-2). **ROUTED to the Founder (Q2):** confirm that the customer-funded top-up, Invoice 2 and the 10% fee stay dormant until the accountant's and counsel's advice, with the included boost as grant entries; if he prefers to retire the top-up, ADR-026 sections 2 to 4 are superseded by an amendment and the grant model still stands | Enterprise Architect (decided); Founder (confirmation) |
| 12.5 | **ROUTED to the Founder (C-091):** register the units of section 4.1a and set their values in the Pricing Console; no unit runs before its entry exists | Founder |
| 12.4 | Default hold of 15 minutes | Platform IT Expert after replay |

Stop and raise a blocker if any design lets a skill name a price, runs an unpriced component, or bypasses the reservation.

### Pack D: open decisions and stops

**Decided since this pack was written** ([dma-mesh-decision-record.md](dma-mesh-decision-record.md)): FD-14 (REQ-11 approved: second operation kind, composed versioned layers, one-tier fallback; L1 and L2 the Founder's, L3 the domain owner's, L4 released only after the replay set passes). The Enterprise Architect still has to record it as an ADR before D1 to D3 are built.

| # | Question | Owner |
|---|---|---|
| 13.1 | REQ-11: admit `SKILL_COMPLETION` | Enterprise Architect |
| 13.5 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.1):** REQ-14: the router and composer do not use `SKILL_COMPLETION`; the third kind `CONVERSATION_SERVICE` is admitted (D8 to D10; ADR-070, PROPOSED, taken in the Founder's role pending his confirmation) | Enterprise Architect (decided); Founder (confirmation) |
| 13.2 | Layer ownership and review cadence (L2 quarterly review in the brainstorm is a proposal) | Founder |
| 13.3 | Tier fallback depth of one and the 30-second ceiling are placeholders from today's gateway | Platform IT Expert after replay |
| 13.4 | Whether the scrub layer exists in code today (an interface is in `ai-runtime/skeleton`; its implementation was not verified) | Platform IT Expert, first task: check and report |

Stop and raise a blocker if a design lets DMA or PR choose the model or the rate, lets a free-form prompt through, or sends
unscrubbed personal data to an external model.

### Pack O: open decisions and stops

| # | Decision or stop | Owner |
|---|---|---|
| 1 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.1):** REQ-14 is accepted as an extension of ADR-043 and TB-11, recorded as ADR-070 (PROPOSED, taken in the Founder's role pending his confirmation). BP still owns the pinned skills; skill resolution at session open and the crystallizer lock are unchanged | Enterprise Architect (decided); Founder (confirmation of ADR-070) |
| 2 | **Decided by the Chief Solution Architect on the Founder's direction (2026-12-10: the Founder does not write dialogue or translate; expert offices and DMA's own skills do):** the **Business Architect** owns the house voice text (L2 conduct and each L3 domain layer), carrying over the profiling tone the Founder approved. DMA's own skills **draft and translate natively** in Hindi and Marathi. A **second, different model scores each draft against a fixed rubric** (plain words, one question, natural phrasing, no literal translation); the rubric and a fixed test set are part of the fixtures. A language is enabled only after the score passes **and** a pilot owner who speaks it confirms by feedback that it sounds natural. An automated score alone cannot certify native quality, so the pilot-owner confirmation is kept. The Founder is not in this loop | Business Architect (owner), Platform IT Expert (rubric and test set) |
| 3 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.1):** the routing classification does not use `SKILL_COMPLETION`; it has its own operation kind `CONVERSATION_SERVICE` with purposes `ROUTE` and `COMPOSE`, a required conversation id and no skill block, on the same governed chain (ADR-070 decision 3). The kind stays disabled until the scrub is confirmed | Enterprise Architect (decided); Platform IT Expert (admit the kind, confirm or build the scrub) |
| 4 | The exact `OwnerMessage` field limits and the closing phrases per channel | Chief Solution Architect with the Platform IT Expert at plan time |
| Stop | Any design where a skill sends or writes prose to the owner directly, a router that selects a skill outside her plan, or a message that asks for a known fact | stop and raise a blocker |

### Pack C: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 14.1 | Which permitted official route exists for Instagram and Facebook public reads (and competitor reads)? Until verified they are not built. **DECIDED 2026-12-10 (Enterprise Architect, record section 3.5):** no official no-login route is verified; the one official route found is Instagram Business Discovery through the owner's connected account (source `instagram.business_discovery`, after the Meta scope step and review) | Platform IT Expert verifies a permitted route (decided: status NO until then) |
| 14.2 | Search data vendor for `search.local_results`: a technology choice with no ADR. **DECIDED as process (record section 3.5):** vendor evaluation, then a technology-choice ADR; the optional `google.place_search` row is the narrower substitute. AI-answer sampling and directories follow the same process (section 4) | Platform IT Expert and Business Architect (evidence); Enterprise Architect (ADR) |
| 14.5 | **ROUTED to the Security Architect:** authentication of the safe-fetch worker (U3a): verify the ingress client-certificate route first; else accept JWT-only as a bounded exception. Nothing blocks stage 1 | Security Architect; Platform IT Expert |
| 14.3 | Per-read cost and the monthly read budget per plan | Business Architect from the estimator; not set in code |
| 14.4 | Fetch size, time and fact limits are placeholders | Platform IT Expert after the first fixture run |

Stop and raise a blocker if a design scrapes behind a login, fetches an unvalidated address, lets page text act as an
instruction, or reads another customer's data.
