# WC-212 - Skill Engine: Tool Loop, Governed Inference, Credit Guard And Observation

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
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
| ADRs | ADR-062, ADR-063, ADR-064, ADR-065, ADR-066; ADR-043 and TB-11 extended by REQ-14 |
| Sources | `architecture/reference/components/dma-group-a-skill-invocation-build-pack.md`; `architecture/reference/components/dma-group-m-credit-guard-build-pack.md`; `architecture/reference/components/dma-group-d-inference-build-pack.md`; `architecture/reference/components/dma-group-o-conversation-layer-build-pack.md`; `architecture/reference/components/dma-group-c-observation-build-pack.md` |
| Also read | `dma-mesh-implementation-start-here.md`, `dma-mesh-decision-record.md` (FD-1 to FD-25), `dma-mesh-platform-architect-2026-12-10.md`, `dma-mesh-it-expert-facts-2026-12-10.md`, the wire contract under `architecture/reference/api-specs/` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Per the Execution Instructions, implement every story first and test once at the end.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | Replay fixtures | none | WC212-R001 to WC212-R002 |
| 2 | Settings machinery, Thread Catalog rows and registry rows | none (inert, default off) | WC212-R003 to WC212-R005 |
| 3 | Tool loop and the closed tool arguments (pack A) | ADR-062, ADR-064 | WC212-R006 to WC212-R024 |
| 4 | Credit guard: estimate, ladder, expiry, balance (pack M) | ADR-066; the catalogue rows of story 2 | WC212-R025 to WC212-R041 |
| 5 | Governed inference for skills (pack D) | ADR-065; the personal-data scrub step confirmed or built (C-078) before the kind is enabled | WC212-R042 to WC212-R055 |
| 6 | Conversation layer: router, owner message, voice, direction and language (pack O) | pack D layers; a fake context port until WC-213; ADR-043 and TB-11 (REQ-14 raised to the Enterprise Architect) | WC212-R056 to WC212-R071 |
| 7 | Observation with safe fetching, and the fetch worker (pack C) | ADR-063; the fetch worker authentication choice and spend (Founder, Enterprise Architect, Security Architect) | WC212-R072 to WC212-R088 |
| 8 | Engine exit | all previous stories | WC212-R089 |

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
| WC212-R009 | A 1.0.0 request never receives `WAITING_TOOLS`, `toolRequests` or `continuation` | `tests/professional-runtime/test_agent_runtime_adapter.py`, new case, Docker Python runner | GA-R001 (Pack A) |
| WC212-R010 | PR sends 1.1.0 only when the descriptor lists `tool-loop` and a `1.1.x` minor | same file, descriptor matrix | GA-R002 (Pack A) |
| WC212-R011 | `AdapterInvocationV1_1` validates against the schema; `WAITING_TOOLS` requires `stepNumber`, `toolRequests`, `continuation`, `limits`; other states forbid `toolRequests` and `continuation` | `tests/contract/` schema test over fixtures, Docker | GA-R003 (Pack A) |
| WC212-R012 | A request for an undeclared tool ends in `ADAPTER_TOOL_NOT_DECLARED` and runs no tool | `ToolLoopOrchestrator` unit test, Docker | GA-R004 (Pack A) |
| WC212-R013 | `tool-results` is idempotent: the same `(invocationId, stepNumber, token)` returns the same body, `replayed: true`, and runs nothing | orchestrator unit test, Docker | GA-R005 (Pack A) |
| WC212-R014 | A wrong token or unknown step is `ADAPTER_CONTINUATION_INVALID`; wrong ids are `ADAPTER_TOOL_RESULTS_MISMATCH`; state stays `WAITING_TOOLS` | orchestrator unit test, Docker | GA-R006 (Pack A) |
| WC212-R015 | `maxSteps` is enforced; step 7 of a limit of 6 ends `FAILED` with `ADAPTER_TOOL_LIMIT_REACHED` | orchestrator unit test, Docker | GA-R007 (Pack A) |
| WC212-R016 | A step that would cross the envelope deadline ends `FAILED` with `ADAPTER_STEP_DEADLINE` | orchestrator test with a fake clock, Docker | GA-R008 (Pack A) |
| WC212-R017 | DMA resumes from `continuation` on a different replica: two `SkillOperationRouter` instances give the same next step | `src/digital-marketing-agent/tests/test_tool_loop.py`, Docker | GA-R009 (Pack A) |
| WC212-R018 | Every terminal proposal has an empty `sideEffects`; a non-empty one ends the invocation with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT` | DMA test over all `OPERATIONS`, Docker | GA-R010 (Pack A) |
| WC212-R019 | DMA makes no outbound connection: a socket attempt in any operation fails, and the image has no egress rule | DMA test with network disabled, plus the workload policy check, Docker | GA-R011 (Pack A) |
| WC212-R020 | Emergency stop and cancel in `WAITING_TOOLS` stop dispatch; a late tool result is recorded as evidence only | orchestrator test, Docker | GA-R012 (Pack A) |
| WC212-R021 | `observe.read` results carry `untrusted: true` and are never merged into prompt layers L1 to L4 | `InferenceToolHandler` and prompt composer test, Docker | GA-R013 (Pack A) |
| WC212-R022 | PR prices every request from its own price list; a lower `costClass` than the real one is refused | credit handler test, Docker | GA-R014 (Pack A) |
| WC212-R023 | An operation that does not yield behaves byte-for-byte as before (existing `OPERATIONS` regression) | existing DMA test suite stays green, Docker | GA-R015 (Pack A) |
| WC212-R024 | A skill with a six-step operation completes through at least two tool steps in a replayed profiling walkthrough with no live provider | acceptance replay of the profiling walkthrough, Docker, synthetic customer | GA-R016 (Pack A) |
| WC212-R025 | A late settlement over the allowance is booked as platform cost, not to the customer | settle test, .NET Docker runner | GM-R020 (Pack M) |
| WC212-R026 | Top-up contents recompute from the plan price and fail the build if margin would fall under the floor | calculator test, Docker | GM-R021 (Pack M) |
| WC212-R027 | A credit top-up cannot be used by the boost executor | guard test, Docker | GM-R022 (Pack M) |
| WC212-R028 | A tool call without a `RESERVED` receipt does not run (existing behaviour stays) | `tests/billing-engine` and gateway test, Python Docker | GM-R001 (Pack M) |
| WC212-R029 | `estimate` returns `PROCEED`, `NEEDS_OWNER_YES` or `DENY` and creates no hold | allowance service test with PostgreSQL in Docker | GM-R002 (Pack M) |
| WC212-R030 | A final render without an approved preview is `DENY / LADDER_NOT_SATISFIED`; a preview without a sketch likewise unless marked simple (level 1 case 8) | `LadderGuard` test, Docker | GM-R003 (Pack M) |
| WC212-R031 | A second retry on one item is `NEEDS_OWNER_YES` (level 1 case 9) | ladder test | GM-R004 (Pack M) |
| WC212-R032 | The same estimate or reserve with the same key returns the same answer and holds once (level 1 case 10) | idempotency test | GM-R005 (Pack M) |
| WC212-R033 | Two concurrent reserves cannot exceed the allowance | concurrency test with PostgreSQL in Docker | GM-R006 (Pack M) |
| WC212-R034 | An unused reservation becomes `EXPIRED` at `expiresAt` and frees the units; settle after expiry is `ESTIMATE_EXPIRED` | sweeper test with a fake clock, Docker | GM-R007 (Pack M) |
| WC212-R035 | A component with no Thread Catalog entry is `price_unknown`: no run, no hold | catalogue test | GM-R008 (Pack M) |
| WC212-R036 | Actual above the hold is recorded as an overrun and reconciled; a discrepancy blocks new spend for that relationship | existing reconcile tests extended | GM-R009 (Pack M) |
| WC212-R037 | `balance` returns plain summaries with no unit names and no other tenant's data | route and row-security tests | GM-R010 (Pack M) |
| WC212-R038 | Allowance reached returns the two owner choices (wait, or a top-up) and never charges | handler test | GM-R011 (Pack M) |
| WC212-R039 | Rates and ceilings are read from catalogue and Pricing records; a skill supplying a rupee amount is rejected | handler test | GM-R012 (Pack M) |
| WC212-R040 | The conversation path's reservations are unchanged | existing WC-134 and ADR-034 tests stay green | GM-R013 (Pack M) |
| WC212-R041 | Content walkthrough replay: three previews estimated, reserved, settled inside the allowance; a final without preview refused | acceptance replay, Docker | GM-R014 (Pack M) |
| WC212-R042 | A `SKILL_COMPLETION` call resolves, reserves, generates, settles in that order; an out-of-order call is refused | `tests/ai-runtime/test_conversation_generation.py` extended and BP owner tests, Docker | GD-R001 (Pack D) |
| WC212-R043 | A call without a pinned layer version is refused with `prompt_version_unknown` and no model call is made | PromptComposer unit test, Docker | GD-R002 (Pack D) |
| WC212-R044 | The composed prompt digest is stable for the same layers and changes when any layer version changes | PromptComposer unit test, Docker | GD-R003 (Pack D) |
| WC212-R045 | A published layer version cannot be edited or deleted; retire hides it from new bindings only | BP data test (PostgreSQL in Docker) | GD-R004 (Pack D) |
| WC212-R046 | Requested tier unavailable falls back exactly one tier down and the result names it; two tiers down is refused | `GovernedGenerationService` test, Docker | GD-R005 (Pack D) |
| WC212-R047 | A repeated call with the same `(invocationId, stepNumber, toolRequestId)` returns the original result and makes no second model call | generation idempotency test, Docker | GD-R006 (Pack D) |
| WC212-R048 | Observed content in L5 is delimited and marked untrusted; an instruction inside it does not change the output class in the fixture set | prompt-injection fixture test (C-062), Docker | GD-R007 (Pack D) |
| WC212-R049 | Personal data classes in the input are scrubbed before dispatch and recorded (C-078) | scrub test with fixtures, Docker | GD-R008 (Pack D) |
| WC212-R050 | A reservation is released on failure and cancellation, left reserved and reconciled on unknown outcome | existing release and reconcile tests extended, Docker | GD-R009 (Pack D) |
| WC212-R051 | `conversationId` is optional only for `SKILL_COMPLETION`; a `PROFESSIONAL_RESPONSE` without it is still refused | request validation test, Docker | GD-R010 (Pack D) |
| WC212-R052 | The existing conversation reply path is unchanged | existing WC-134 suite stays green, Docker | GD-R011 (Pack D) |
| WC212-R053 | Layer publish is Founder-only; a credential-looking layer text is refused | BP controller tests, Docker | GD-R012 (Pack D) |
| WC212-R054 | The inference tool in a replayed profiling walkthrough returns text with a named model and cost, with no live provider (fake provider) | acceptance replay, Docker | GD-R013 (Pack D) |
| WC212-R055 | A skill that sends `L1` or `L2` different from the BP-chosen versions is refused | prompt layer test, Docker | GD-R014 (Pack D) |
| WC212-R056 | The router resolves a turn deterministically, before any model call, when a question is pending (to the skill that asked), an approval item is open (to its skill) or the owner gives an explicit command | router unit tests over replayed walkthrough turns, Docker | GO-R001 (Pack O) |
| WC212-R057 | When rules do not decide, the router classifies through the governed inference chain and returns a decision with a reason; with low confidence it asks **one** clarifying question and never asks the owner to name a skill | router test with a fake model, Docker | GO-R002 (Pack O) |
| WC212-R058 | The router never selects a skill outside the relationship's plan or whose prerequisites are not ready; it says plainly that it is not part of her plan or not ready yet, with no rupee amount | router test over the skill graph fixture, Docker | GO-R003 (Pack O) |
| WC212-R059 | A skill returns an `OwnerMessage` of a closed schema (`observed`, `unknown`, `ask`, `nextStep`, `options`, `evidenceRefs`); a skill that returns free prose for the owner is refused at the adapter boundary | closed-schema validation test in the overlay schema, Docker | GO-R005 (Pack O) |
| WC212-R060 | The composer renders an `OwnerMessage` in her language and channel using only the pinned layers L1, L2 and L3; the same input gives the same structure | composer test with a fake model, Docker | GO-R006 (Pack O) |
| WC212-R061 | A composed message has zero or one question, reflects at least one observed or said fact before the question when one exists, and states each unknown plainly | `VoiceConductLinter` tests, Docker | GO-R007 (Pack O) |
| WC212-R062 | The layer never asks for a fact that is present in the context (observed or said) | linter test over a context fixture, Docker | GO-R008 (Pack O) |
| WC212-R063 | Every composed message ends with exactly one next step or one question, except an explicit close | linter test, Docker | GO-R009 (Pack O) |
| WC212-R064 | The `JourneyPlanner` chooses the next step from the skill prerequisites, her plan depth and goals; the same inputs give the same choice; it never proposes a skill whose prerequisite is not ready | planner test over the skill graph, Docker | GO-R010 (Pack O) |
| WC212-R065 | Her language preference is stored as an `OWNER_SAID` fact; messages are composed natively in en-IN, hi-IN and mr-IN where enabled; a language not enabled falls back to English with one honest line | language service tests, Docker | GO-R011 (Pack O) |
| WC212-R066 | Channel renderings (portal, WhatsApp) respect the length caps (the induction cap of 1,200 characters stays the maximum reply) and share the language rules of `AlertBodyComposer` | rendering tests, Docker | GO-R012 (Pack O) |
| WC212-R067 | `VoiceConductLinter` is one implementation: pack I's `voice.conduct` and the composer call the same code | import-identity test, Docker | GO-R013 (Pack O) |
| WC212-R068 | When a turn moves from one skill to another, the new skill receives the context through `context.read`, the owner is not asked again for what is known, and the hand-over is a timeline event | continuity test with fakes, Docker | GO-R014 (Pack O) |
| WC212-R069 | The existing induction turn runs through the layer and the profiling walkthrough replay passes with the same meaning | acceptance replay over the walkthrough fixtures, Docker | GO-R015 (Pack O) |
| WC212-R070 | Routing and composing calls are metered through the credit guard; `credit.estimate` returns units for a turn and no rupee value appears in any message | metering test, Docker | GO-R017 (Pack O) |
| WC212-R071 | The profiling walkthrough replays end to end through router, skill, composer and planner with fakes and produces messages that satisfy GO-R007 to GO-R009 | acceptance replay, Docker | GO-R018 (Pack O) |
| WC212-R072 | `observe.read` runs only through `ConstitutionalToolGateway`; no source adapter can run without a `RESERVED` receipt | gateway test, Python Docker | GC-R001 (Pack C) |
| WC212-R073 | A source with no registry row or no Thread Catalog unit is `source_not_enabled` and makes no call | registry test, Docker | GC-R002 (Pack C) |
| WC212-R074 | A fresh cache hit returns `fromCache: true`, cost 0, and makes no call | handler test, Docker | GC-R003 (Pack C) |
| WC212-R075 | A down source returns `partial` or `source_unavailable` with a limitation and no invented fact | adapter test with a failing fake, Docker | GC-R004 (Pack C) |
| WC212-R076 | The read budget refuses before the provider is contacted and returns `read_budget_reached` | `ObservationCallLedger` test with PostgreSQL in Docker | GC-R005 (Pack C) |
| WC212-R077 | A Google-derived fact older than 30 days is not returned (`retention_expired`) and is purged | retention and purge test, Docker | GC-R006 (Pack C) |
| WC212-R078 | A competitor read is stored only against the requesting relationship; another relationship cannot read it | row-security test, Docker | GC-R007 (Pack C) |
| WC212-R079 | `SafeFetcher` refuses private, loopback, link-local, metadata and IPv4-mapped addresses, and a hostname that resolves to one, including after a redirect | fixture matrix test, Docker | GC-R008 (Pack C) |
| WC212-R080 | `SafeFetcher` enforces scheme, redirect count, size and time limits and honours robots rules | local test server in Docker | GC-R009 (Pack C) |
| WC212-R081 | Page text is returned as quoted evidence with `untrusted: true`; an injected instruction in a fixture page does not reach layers L1 to L4 | prompt-injection fixture test (C-062), Docker | GC-R010 (Pack C) |
| WC212-R082 | `site.audit` returns facts only (no page body) and at most 200 facts | adapter test, Docker | GC-R011 (Pack C) |
| WC212-R083 | The tool result and logs contain no key, token or vault path | secret-pattern scan, Docker | GC-R012 (Pack C) |
| WC212-R084 | Sources marked unverified in section 4 are not selectable in any environment | registry test, Docker | GC-R013 (Pack C) |
| WC212-R085 | Profiling replay: public presence read (Places and site audit fixtures) feeds `enrich_public_footprint`, and a Said-versus-Observed gap appears with both facts | acceptance replay, Docker | GC-R014 (Pack C) |
| WC212-R086 | `instagram.connected_media` reads only the owner's connected account, returns `needs_connection` without one and `scope_missing` without `instagram_basic`, and returns posting rhythm facts (count and dates) tagged `OBSERVED` | adapter test with a fake Graph client, Docker | GC-R015 (Pack C) |
| WC212-R087 | A connection without the `instagram_basic` scope returns `scope_missing`; the scope-extension step is a prerequisite for any live Instagram read | adapter test, Docker | GC-R016 (Pack C) |
| WC212-R088 | Fetch worker for `site.audit`: an always-warm app in its own Container Apps environment, subnet and network security group, reachable only through a one-way private endpoint, with no secret in its environment; independent negative tests prove it cannot reach the platform network or any secret | INST-015 negative tests and Demo qualification; the authentication choice (signed token against mutual TLS) is decided by the Enterprise Architect and Security Architect first | PA 2.1 to 2.6 |
| WC212-R089 | Engine exit: the profiling walkthrough replays pass in Docker with a fake provider and fake observation sources; every tool result carries its cost; a tool outside the nine is refused | acceptance replay over `tests/fixtures/dma-mesh/`, Docker; verdict in `OUT/results.jsonl` | sequencing decision step 1 |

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

Behind a per-environment flag `dma_skill_completion_enabled`, off by default. Stage 1 on Demo with a fake provider and then the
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

Pack A is built when GA-R001 to GA-R016 pass in Docker at the recorded head, the v1.0.0 regression is unchanged, the
profiling replay passes in the acceptance results, and the Founder has seen a synthetic-customer run on Demo. Nothing is
deployed without a separate Founder start.

### Pack M: done oracle

Pack M is built when GM-R001 to GM-R014 pass in Docker at the recorded head, the existing ADR-034, WC-134 and WC-170 billing
tests are unchanged, every enabled component has a Thread Catalog entry, and a replay shows previews metered and a skipped
ladder rung refused. Nothing is deployed without a separate Founder start.

### Pack D: done oracle

Pack D is built when GD-R001 to GD-R013 pass in Docker at the recorded head, the WC-134 conversation suite is unchanged, the
flag is off by default, and a Demo replay shows a skill completion with a named model and cost. Nothing is deployed without a
separate Founder start.

### Pack O: done oracle

The profiling walkthrough replay passes through the router, an `OwnerMessage`, the composer and the planner with fakes in Docker; every composed message satisfies the voice linter; with the flag off nothing changes in the existing conversation tests; the two language gates are recorded; and no skill returns free prose.

### Pack C: done oracle

Pack C is built when GC-R001 to GC-R014 pass in Docker at the recorded head, the `SafeFetcher` matrix is green, no unverified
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
| 12.3 | Included boost accounting after the constitutional confirmation of FD-2 | Enterprise Architect, Founder |
| 12.4 | Default hold of 15 minutes | Platform IT Expert after replay |

Stop and raise a blocker if any design lets a skill name a price, runs an unpriced component, or bypasses the reservation.

### Pack D: open decisions and stops

**Decided since this pack was written** ([dma-mesh-decision-record.md](dma-mesh-decision-record.md)): FD-14 (REQ-11 approved: second operation kind, composed versioned layers, one-tier fallback; L1 and L2 the Founder's, L3 the domain owner's, L4 released only after the replay set passes). The Enterprise Architect still has to record it as an ADR before D1 to D3 are built.

| # | Question | Owner |
|---|---|---|
| 13.1 | REQ-11: admit `SKILL_COMPLETION` | Enterprise Architect |
| 13.2 | Layer ownership and review cadence (L2 quarterly review in the brainstorm is a proposal) | Founder |
| 13.3 | Tier fallback depth of one and the 30-second ceiling are placeholders from today's gateway | Platform IT Expert after replay |
| 13.4 | Whether the scrub layer exists in code today (an interface is in `ai-runtime/skeleton`; its implementation was not verified) | Platform IT Expert, first task: check and report |

Stop and raise a blocker if a design lets DMA or PR choose the model or the rate, lets a free-form prompt through, or sends
unscrubbed personal data to an external model.

### Pack O: open decisions and stops

| # | Decision or stop | Owner |
|---|---|---|
| 1 | REQ-14: extend ADR-043 and TB-11 with the router, composer and direction (raised, not decided) | Enterprise Architect |
| 2 | **Decided by the Chief Solution Architect on the Founder's direction (2026-12-10: the Founder does not write dialogue or translate; expert offices and DMA's own skills do):** the **Business Architect** owns the house voice text (L2 conduct and each L3 domain layer), carrying over the profiling tone the Founder approved. DMA's own skills **draft and translate natively** in Hindi and Marathi. A **second, different model scores each draft against a fixed rubric** (plain words, one question, natural phrasing, no literal translation); the rubric and a fixed test set are part of the fixtures. A language is enabled only after the score passes **and** a pilot owner who speaks it confirms by feedback that it sounds natural. An automated score alone cannot certify native quality, so the pilot-owner confirmation is kept. The Founder is not in this loop | Business Architect (owner), Platform IT Expert (rubric and test set) |
| 3 | Whether the routing classification uses the `SKILL_COMPLETION` kind of ADR-065 or its own purpose | Enterprise Architect |
| 4 | The exact `OwnerMessage` field limits and the closing phrases per channel | Chief Solution Architect with the Platform IT Expert at plan time |
| Stop | Any design where a skill sends or writes prose to the owner directly, a router that selects a skill outside her plan, or a message that asks for a known fact | stop and raise a blocker |

### Pack C: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 14.1 | Which permitted official route exists for Instagram and Facebook public reads (and competitor reads)? Until verified they are not built | Enterprise Architect with the Founder's long-lead playbook |
| 14.2 | Search data vendor for `search.local_results`: a technology choice with no ADR | Enterprise Architect |
| 14.3 | Per-read cost and the monthly read budget per plan | Business Architect from the estimator; not set in code |
| 14.4 | Fetch size, time and fact limits are placeholders | Platform IT Expert after the first fixture run |

Stop and raise a blocker if a design scrapes behind a login, fetches an unvalidated address, lets page text act as an
instruction, or reads another customer's data.
