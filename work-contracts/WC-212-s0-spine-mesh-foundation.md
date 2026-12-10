# WC-212 - S0 Spine: Replay Fixtures, Tool Loop, Credit Guard, Skill Inference, Public Observation, Context Read And The Approval Link

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract |
| Slice | S0. The shared foundation every skill stands on. The agent can honestly say where a business stands. |
| Skills first served | 0, 1 (and every skill, because the tool loop is the shared path) |
| Roadmap | Not an item of `ROADMAP.md`; the Founder approved the deviation for the DMA mesh work (WC-208). `ROADMAP.md` is not edited |
| Handover | `strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md` |
| Constitutional basis | C-031, C-058, C-059, C-061, C-078, C-089, C-091 as each requirement cites |
| Companion contracts | WC-213 (Graph API version move) and WC-214 (Constitutional Engine hardening) are S0 contracts too; WC-214 story 1 is needed before the approval-evidence rows of story 8 are enabled. |

## Authority And Scope

**Exit of the slice (delivery path):** The profiling walkthrough replays pass in Docker with synthetic customers; the evidence rule is enforced; cost is counted per call.

**Founder gate of the slice (delivery path):** None from outside. Founder authorization of the implementation session, and the Founder's values in the Thread Catalog before any metered unit is enabled.

**Environment of the slice (delivery path):** Docker, then Demo (synthetic customers)

In scope: the platform work listed in the stories below, built from the accepted build packs. Each requirement names its pack identifier in the last column of the index; the pack text is the specification and this contract is the authority to build it.

Out of scope, each needing its own authority: any lift of `PublishSandboxOnly`; any deployment, spend, provider activation or setting value in UAT or Production; any ADR, `ROADMAP.md` or Class 1 change; legal opinions; published prices; DMA skill content outside the tool loop.

### Known gaps stated honestly

- Pack C stage 2 (live `site.audit` through the fetch worker) and the connected Instagram read belong to WC-215.
- The ledger half of packs B and L (prediction, result, score) belongs to WC-219.
- Consent and policy checks (pack I) are built in WC-216 as the build order says; S0 uses the Constitutional Engine evaluators that already exist.

## Inputs

| Input | Source |
|---|---|
| Records it needs | ADR-062, ADR-063, ADR-064, ADR-065, ADR-066, ADR-068 (approved by the Founder 2026-12-10; the Enterprise Architect records them Accepted before the first story), and the REQ-12 answer with conditions C1 to C12. |
| Pack A | `architecture/reference/components/dma-group-a-skill-invocation-build-pack.md` |
| Pack M | `architecture/reference/components/dma-group-m-credit-guard-build-pack.md` |
| Pack D | `architecture/reference/components/dma-group-d-inference-build-pack.md` |
| Pack C | `architecture/reference/components/dma-group-c-observation-build-pack.md` |
| Packs B and L | `architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md` |
| Pack F | `architecture/reference/components/dma-group-f-approvals-build-pack.md` |
| Decisions | `architecture/reference/components/dma-mesh-decision-record.md` (FD-1 to FD-25) and `dma-platform-mesh-adr-requests.md` |
| Order, gates, settings, infrastructure | `architecture/reference/components/dma-mesh-implementation-start-here.md` and `dma-mesh-platform-architect-2026-12-10.md` |
| Wire contract | `architecture/reference/api-specs/agent-runtime-adapter-v1.1-tool-loop.overlay.openapi.yaml` and `schemas/agent-runtime-adapter-v1.1-tool-loop.schema.json` |
| Provider facts | `dma-mesh-it-expert-facts-2026-12-10.md` and `dma-mesh-ba-image-vendor-2026-12-10.md` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Each story ends with its requirements green at the recorded head before the next starts.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | Replay fixtures | none | WC212-R001 to WC212-R002 |
| 2 | Settings machinery and Thread Catalog rows | none (inert, default off) | WC212-R003 to WC212-R004 |
| 3 | Tool loop (pack A) | ADR-062, ADR-064 | WC212-R005 to WC212-R023 |
| 4 | Credit guard (pack M) | ADR-066; Thread Catalog rows from the previous story | WC212-R024 to WC212-R040 |
| 5 | Governed inference for skills (pack D) | ADR-065; the personal-data scrub step confirmed or built (C-078) | WC212-R041 to WC212-R054 |
| 6 | Public observation with SafeFetcher on fixtures (pack C, stage 1) | ADR-063 | WC212-R055 to WC212-R068 |
| 7 | Context read and proposal provenance (pack B) | ADR-068 | WC212-R069 to WC212-R078 |
| 8 | Approval link: proposal to Agent Operation item and artifact (pack F) | REQ-12 conditions C1 to C12; WC-214 story 1 (CE-1) deployed on Demo before act-1 evidence is enabled | WC212-R079 to WC212-R103 |
| 9 | Slice exit | all previous stories | WC212-R104 |

## Canonical Requirement Index

One stable `WC212-RNNN` identifier per normative obligation. The last column is the pack requirement it carries over unchanged; a row whose pack column says "none (pack owed)" is blocked until the pack exists and the Founder accepts it.

| ID | Requirement | One test and where | Pack requirement |
|---|---|---|---|
| WC212-R001 | The walkthrough conversations and the 39 conformance scenarios are extracted unchanged into `tests/fixtures/dma-mesh/`, one file per scenario, and a test fails when a file differs from the page data it came from | extraction equality test, Docker | start-here section 7 |
| WC212-R002 | Every pack replay test reads its scenarios only from `tests/fixtures/dma-mesh/`; a test finds no scenario text copied into any other test file | repository scan test, Docker | start-here section 7 |
| WC212-R003 | Settings machinery: the deployment-input validator accepts the new closed value kinds (list, time window, pattern string), the workload module variable and runtime maps carry every new `dma_*` key default-off, and a contract test proves every environment maps every key; UAT and Production values stay `{}` | settings contract tests over `scripts/goal006_deployment_inputs.py` and the Terraform plan, Docker | PA 6.1 to 6.7 |
| WC212-R004 | Thread Catalog migration adds `media.*`, `observation.read.<source>` and the credit units, every one `PENDING_FOUNDER_AUTH` with value 0; no unit can be enabled until the Founder enters its value (C-091) | init-chain lint, idempotent re-run and a test that an unvalued unit refuses a reservation, Docker | PA 9 step I-1 |
| WC212-R005 | The capability `tool-loop` is refused in UAT and Production while the PR leg is not on mutual TLS | settings and admission test, Docker | GA-R017 (Pack A) |
| WC212-R006 | Version negotiation: the pinned schema version is the first request's; a required tool against a non-`tool-loop` adapter is refused at admission; no runtime downgrade | negotiation matrix test, Docker | GA-R018 (Pack A) |
| WC212-R007 | A kill switch set mid-loop stops the loop at the next step, fail closed | orchestrator test, Docker | GA-R019 (Pack A) |
| WC212-R008 | A 1.0.0 request never receives `WAITING_TOOLS`, `toolRequests` or `continuation` | `tests/professional-runtime/test_agent_runtime_adapter.py`, new case, Docker Python runner | GA-R001 (Pack A) |
| WC212-R009 | PR sends 1.1.0 only when the descriptor lists `tool-loop` and a `1.1.x` minor | same file, descriptor matrix | GA-R002 (Pack A) |
| WC212-R010 | `AdapterInvocationV1_1` validates against the schema; `WAITING_TOOLS` requires `stepNumber`, `toolRequests`, `continuation`, `limits`; other states forbid `toolRequests` and `continuation` | `tests/contract/` schema test over fixtures, Docker | GA-R003 (Pack A) |
| WC212-R011 | A request for an undeclared tool ends in `ADAPTER_TOOL_NOT_DECLARED` and runs no tool | `ToolLoopOrchestrator` unit test, Docker | GA-R004 (Pack A) |
| WC212-R012 | `tool-results` is idempotent: the same `(invocationId, stepNumber, token)` returns the same body, `replayed: true`, and runs nothing | orchestrator unit test, Docker | GA-R005 (Pack A) |
| WC212-R013 | A wrong token or unknown step is `ADAPTER_CONTINUATION_INVALID`; wrong ids are `ADAPTER_TOOL_RESULTS_MISMATCH`; state stays `WAITING_TOOLS` | orchestrator unit test, Docker | GA-R006 (Pack A) |
| WC212-R014 | `maxSteps` is enforced; step 7 of a limit of 6 ends `FAILED` with `ADAPTER_TOOL_LIMIT_REACHED` | orchestrator unit test, Docker | GA-R007 (Pack A) |
| WC212-R015 | A step that would cross the envelope deadline ends `FAILED` with `ADAPTER_STEP_DEADLINE` | orchestrator test with a fake clock, Docker | GA-R008 (Pack A) |
| WC212-R016 | DMA resumes from `continuation` on a different replica: two `SkillOperationRouter` instances give the same next step | `src/digital-marketing-agent/tests/test_tool_loop.py`, Docker | GA-R009 (Pack A) |
| WC212-R017 | Every terminal proposal has an empty `sideEffects`; a non-empty one ends the invocation with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT` | DMA test over all `OPERATIONS`, Docker | GA-R010 (Pack A) |
| WC212-R018 | DMA makes no outbound connection: a socket attempt in any operation fails, and the image has no egress rule | DMA test with network disabled, plus the workload policy check, Docker | GA-R011 (Pack A) |
| WC212-R019 | Emergency stop and cancel in `WAITING_TOOLS` stop dispatch; a late tool result is recorded as evidence only | orchestrator test, Docker | GA-R012 (Pack A) |
| WC212-R020 | `observe.read` results carry `untrusted: true` and are never merged into prompt layers L1 to L4 | `InferenceToolHandler` and prompt composer test, Docker | GA-R013 (Pack A) |
| WC212-R021 | PR prices every request from its own price list; a lower `costClass` than the real one is refused | credit handler test, Docker | GA-R014 (Pack A) |
| WC212-R022 | An operation that does not yield behaves byte-for-byte as before (existing `OPERATIONS` regression) | existing DMA test suite stays green, Docker | GA-R015 (Pack A) |
| WC212-R023 | A skill with a six-step operation completes through at least two tool steps in a replayed profiling walkthrough with no live provider | acceptance replay of the profiling walkthrough, Docker, synthetic customer | GA-R016 (Pack A) |
| WC212-R024 | A late settlement over the allowance is booked as platform cost, not to the customer | settle test, .NET Docker runner | GM-R020 (Pack M) |
| WC212-R025 | Top-up contents recompute from the plan price and fail the build if margin would fall under the floor | calculator test, Docker | GM-R021 (Pack M) |
| WC212-R026 | A credit top-up cannot be used by the boost executor | guard test, Docker | GM-R022 (Pack M) |
| WC212-R027 | A tool call without a `RESERVED` receipt does not run (existing behaviour stays) | `tests/billing-engine` and gateway test, Python Docker | GM-R001 (Pack M) |
| WC212-R028 | `estimate` returns `PROCEED`, `NEEDS_OWNER_YES` or `DENY` and creates no hold | allowance service test with PostgreSQL in Docker | GM-R002 (Pack M) |
| WC212-R029 | A final render without an approved preview is `DENY / LADDER_NOT_SATISFIED`; a preview without a sketch likewise unless marked simple (level 1 case 8) | `LadderGuard` test, Docker | GM-R003 (Pack M) |
| WC212-R030 | A second retry on one item is `NEEDS_OWNER_YES` (level 1 case 9) | ladder test | GM-R004 (Pack M) |
| WC212-R031 | The same estimate or reserve with the same key returns the same answer and holds once (level 1 case 10) | idempotency test | GM-R005 (Pack M) |
| WC212-R032 | Two concurrent reserves cannot exceed the allowance | concurrency test with PostgreSQL in Docker | GM-R006 (Pack M) |
| WC212-R033 | An unused reservation becomes `EXPIRED` at `expiresAt` and frees the units; settle after expiry is `ESTIMATE_EXPIRED` | sweeper test with a fake clock, Docker | GM-R007 (Pack M) |
| WC212-R034 | A component with no Thread Catalog entry is `price_unknown`: no run, no hold | catalogue test | GM-R008 (Pack M) |
| WC212-R035 | Actual above the hold is recorded as an overrun and reconciled; a discrepancy blocks new spend for that relationship | existing reconcile tests extended | GM-R009 (Pack M) |
| WC212-R036 | `balance` returns plain summaries with no unit names and no other tenant's data | route and row-security tests | GM-R010 (Pack M) |
| WC212-R037 | Allowance reached returns the two owner choices (wait, or a top-up) and never charges | handler test | GM-R011 (Pack M) |
| WC212-R038 | Rates and ceilings are read from catalogue and Pricing records; a skill supplying a rupee amount is rejected | handler test | GM-R012 (Pack M) |
| WC212-R039 | The conversation path's reservations are unchanged | existing WC-134 and ADR-034 tests stay green | GM-R013 (Pack M) |
| WC212-R040 | Content walkthrough replay: three previews estimated, reserved, settled inside the allowance; a final without preview refused | acceptance replay, Docker | GM-R014 (Pack M) |
| WC212-R041 | A `SKILL_COMPLETION` call resolves, reserves, generates, settles in that order; an out-of-order call is refused | `tests/ai-runtime/test_conversation_generation.py` extended and BP owner tests, Docker | GD-R001 (Pack D) |
| WC212-R042 | A call without a pinned layer version is refused with `prompt_version_unknown` and no model call is made | PromptComposer unit test, Docker | GD-R002 (Pack D) |
| WC212-R043 | The composed prompt digest is stable for the same layers and changes when any layer version changes | PromptComposer unit test, Docker | GD-R003 (Pack D) |
| WC212-R044 | A published layer version cannot be edited or deleted; retire hides it from new bindings only | BP data test (PostgreSQL in Docker) | GD-R004 (Pack D) |
| WC212-R045 | Requested tier unavailable falls back exactly one tier down and the result names it; two tiers down is refused | `GovernedGenerationService` test, Docker | GD-R005 (Pack D) |
| WC212-R046 | A repeated call with the same `(invocationId, stepNumber, toolRequestId)` returns the original result and makes no second model call | generation idempotency test, Docker | GD-R006 (Pack D) |
| WC212-R047 | Observed content in L5 is delimited and marked untrusted; an instruction inside it does not change the output class in the fixture set | prompt-injection fixture test (C-062), Docker | GD-R007 (Pack D) |
| WC212-R048 | Personal data classes in the input are scrubbed before dispatch and recorded (C-078) | scrub test with fixtures, Docker | GD-R008 (Pack D) |
| WC212-R049 | A reservation is released on failure and cancellation, left reserved and reconciled on unknown outcome | existing release and reconcile tests extended, Docker | GD-R009 (Pack D) |
| WC212-R050 | `conversationId` is optional only for `SKILL_COMPLETION`; a `PROFESSIONAL_RESPONSE` without it is still refused | request validation test, Docker | GD-R010 (Pack D) |
| WC212-R051 | The existing conversation reply path is unchanged | existing WC-134 suite stays green, Docker | GD-R011 (Pack D) |
| WC212-R052 | Layer publish is Founder-only; a credential-looking layer text is refused | BP controller tests, Docker | GD-R012 (Pack D) |
| WC212-R053 | The inference tool in a replayed profiling walkthrough returns text with a named model and cost, with no live provider (fake provider) | acceptance replay, Docker | GD-R013 (Pack D) |
| WC212-R054 | A skill that sends `L1` or `L2` different from the BP-chosen versions is refused | prompt layer test, Docker | GD-R014 (Pack D) |
| WC212-R055 | `observe.read` runs only through `ConstitutionalToolGateway`; no source adapter can run without a `RESERVED` receipt | gateway test, Python Docker | GC-R001 (Pack C) |
| WC212-R056 | A source with no registry row or no Thread Catalog unit is `source_not_enabled` and makes no call | registry test, Docker | GC-R002 (Pack C) |
| WC212-R057 | A fresh cache hit returns `fromCache: true`, cost 0, and makes no call | handler test, Docker | GC-R003 (Pack C) |
| WC212-R058 | A down source returns `partial` or `source_unavailable` with a limitation and no invented fact | adapter test with a failing fake, Docker | GC-R004 (Pack C) |
| WC212-R059 | The read budget refuses before the provider is contacted and returns `read_budget_reached` | `ObservationCallLedger` test with PostgreSQL in Docker | GC-R005 (Pack C) |
| WC212-R060 | A Google-derived fact older than 30 days is not returned (`retention_expired`) and is purged | retention and purge test, Docker | GC-R006 (Pack C) |
| WC212-R061 | A competitor read is stored only against the requesting relationship; another relationship cannot read it | row-security test, Docker | GC-R007 (Pack C) |
| WC212-R062 | `SafeFetcher` refuses private, loopback, link-local, metadata and IPv4-mapped addresses, and a hostname that resolves to one, including after a redirect | fixture matrix test, Docker | GC-R008 (Pack C) |
| WC212-R063 | `SafeFetcher` enforces scheme, redirect count, size and time limits and honours robots rules | local test server in Docker | GC-R009 (Pack C) |
| WC212-R064 | Page text is returned as quoted evidence with `untrusted: true`; an injected instruction in a fixture page does not reach layers L1 to L4 | prompt-injection fixture test (C-062), Docker | GC-R010 (Pack C) |
| WC212-R065 | `site.audit` returns facts only (no page body) and at most 200 facts | adapter test, Docker | GC-R011 (Pack C) |
| WC212-R066 | The tool result and logs contain no key, token or vault path | secret-pattern scan, Docker | GC-R012 (Pack C) |
| WC212-R067 | Sources marked unverified in section 4 are not selectable in any environment | registry test, Docker | GC-R013 (Pack C) |
| WC212-R068 | Profiling replay: public presence read (Places and site audit fixtures) feeds `enrich_public_footprint`, and a Said-versus-Observed gap appears with both facts | acceptance replay, Docker | GC-R014 (Pack C) |
| WC212-R069 | `context.read` returns facts, profile, goals, connections, approved offers and brand for the relationship only, each with provenance and retention | context service test, .NET Docker runner | GB-R001 (Packs B and L) |
| WC212-R070 | A `FINDING` or `PROFILE_LABEL` proposal without provenance is refused (`DMA_PROVENANCE_MISSING`) | `ProposeAsync` test | GB-R002 (Packs B and L) |
| WC212-R071 | Said and Observed values for one fact are stored side by side; neither overwrites the other (level 1 case 1) | context test | GB-R003 (Packs B and L) |
| WC212-R072 | The platform writes observed facts; a DMA attempt to write one is refused | proposal test | GB-R004 (Packs B and L) |
| WC212-R073 | A goal proposal without a baseline and a measure is refused | goal test | GB-R005 (Packs B and L) |
| WC212-R074 | The context read carries no credential-like value | contract and pattern scan | GB-R006 (Packs B and L) |
| WC212-R075 | The owner can correct, hide or confirm an agent item and the correction wins over the proposal | existing item tests extended | GB-R007 (Packs B and L) |
| WC212-R076 | Another relationship's context cannot be read: `scope_denied`, logged (level 2 case 8) | row-security test, PostgreSQL in Docker | GB-R008 (Packs B and L) |
| WC212-R077 | Purge by `google_derived` tag removes tagged rows and writes a deletion record | purge test, Docker | GB-R020 (Packs B and L) |
| WC212-R078 | An erasure never rewrites a ledger row; it appends a deletion record | ledger test, Docker | GB-R021 (Packs B and L) |
| WC212-R079 | A DMA proposal maps field by field per 4.1 and BP computes the digest; the same content gives the same digest regardless of property order | `ProposalApplier` unit test and `RealWorkDigest` test, Docker (Python runner and .NET runner) | GF-R001 (Pack F) |
| WC212-R080 | Registering the same proposal twice returns the same artifact (idempotent) | PR unit test and BP test with PostgreSQL in Docker | GF-R002 (Pack F) |
| WC212-R081 | An edited proposal has a new digest and a new artifact; the old approval does not apply | BP test, Docker | GF-R003 (Pack F) |
| WC212-R082 | `ACCEPT_ARTIFACT_VERSION` with a wrong digest is refused (`REAL_WORK_DIGEST_MISMATCH`) | existing decision tests extended, Docker | GF-R004 (Pack F) |
| WC212-R083 | Scope confirmation before approval is refused | existing test stays green | GF-R005 (Pack F) |
| WC212-R084 | An approval older than the window gives `APPROVAL_EXPIRED` from `Check` and returns the artifact to `PROPOSED`; execution is refused (level 3 case 7) | new BP and CE tests with a fake clock, Docker | GF-R006 (Pack F) |
| WC212-R085 | The window is read from settings per plan; a missing setting in an environment fails start-up loudly | settings contract test (ADR-058), Docker | GF-R007 (Pack F) |
| WC212-R086 | `approval.decided` reaches PR; if the push fails, polling dispatches within the polling interval and never twice | PR test with a failing notifier, Docker | GF-R008 (Pack F) |
| WC212-R087 | Withdraw moves `PROPOSED` to `SUPERSEDED`; a withdrawn artifact cannot be approved | BP test, Docker | GF-R009 (Pack F) |
| WC212-R088 | A policy `ALLOW_WITH_CHANGES` or `BLOCK` verdict keeps the artifact from being shown as ready to approve | BP test with a fake policy service, Docker | GF-R010 (Pack F) |
| WC212-R089 | Only the customer owner or a named delegate may approve; another tenant's artifact is not accessible (404) | existing tenant-isolation tests extended, Docker | GF-R011 (Pack F) |
| WC212-R090 | The timeline shows one plain sentence per event, including expiry and withdrawal, in the owner's language | timeline tests, Docker | GF-R012 (Pack F) |
| WC212-R091 | Walkthrough replay: proposal, owner approval by portal, scope confirmation, dispatch refused before and allowed after, on a synthetic customer | acceptance replay in Docker; the result is read from the results file, not the green step | GF-R013 (Pack F) |
| WC212-R092 | A DMA proposal is stored through `ProposeAsync` as a suggestion item (origin `AGENT`, never applied); it creates **no** WC-170 artifact until the owner approves a version (FD-23) | BP test with PostgreSQL in Docker | GF-R014 (Pack F) |
| WC212-R093 | Approving an item version creates, in the same owner act, the WC-170 artifact whose `Content` is the canonical JSON of exactly what the executor will send (text, platform, every media asset as `{assetId, digest}`), computes the digest in BP from the stored approved row (never a client value), stores the link `(tenant, relationship, itemId, approvedVersionNo) → (artifactId, digest)`, and records `APPROVAL` through `RealWorkDecisionService`; changing any byte of text or any media digest changes the digest (C2) | BP test, Docker | GF-R015 (Pack F) |
| WC212-R094 | `SCOPE_CONFIRMATION` comes only from the owner's or delegate's separate per-artifact act, never from `PublishAuthority` and never from a system actor; it binds artifact id, digest, server-read Decision Space version, platform, account id and window (C1, C4, C5) | BP test, Docker | GF-R017 (Pack F) |
| WC212-R095 | Approval and scope are refused for agent, steward and system audiences; `ApprovalType.CustomerExplicit` is sent only for these human acts; an empty, stub-suffixed or unknown evidence id never locks or confirms (C3) | BP and CE gateway tests, Docker | GF-R018 (Pack F) |
| WC212-R096 | A changed account or a moved slot outside the confirmed window gives `SCOPE_TARGET_CHANGED` and needs a fresh owner act; a changed Decision Space version gives `SCOPE_CONFIRMATION_STALE` (C5) | BP test, Docker | GF-R019 (Pack F) |
| WC212-R097 | A slot the planner writes is not publishable until the owner or delegate confirms it, singly or in a batch from the digest with one record per slot; a system actor can only trigger `PublishAsync` for a slot that already has both records (C6) | BP test, Docker | GF-R020 (Pack F) |
| WC212-R098 | `PublishAsync` calls `RealWorkDecisionService.Check` and CE `REAL_WORK_EXECUTE_STEP` with both evidence ids before `connections.PublishAsync`; existing guards stay (C7) | `AgentOperationService` tests extended, Docker | GF-R021 (Pack F) |
| WC212-R099 | `PublishAuthority` grant and revoke are recorded as CE evidence, re-read at dispatch, and revocation halts any pending publish (C8) | BP and CE tests, Docker | GF-R022 (Pack F) |
| WC212-R100 | An approval or a scope confirmation older than its window is refused at publish and returns the item to "needs approval" (C9; FD-4) | fake-clock test, Docker | GF-R023 (Pack F) |
| WC212-R101 | The item is not schedulable and not shown as approved until the artifact link and `APPROVAL` evidence exist; a CE failure leaves a retriable state with deterministic command ids; replay returns the same artifact and evidence (C11); the card shows two labelled steps (C12) | BP test and a screen test, Docker | GF-R024 (Pack F) |
| WC212-R102 | CE-1 and CE-2: the evaluator requires `CustomerExplicit`, `DeterministicRequired` and an `actorId` for decision actions, and for execution looks up both evidence ids and checks existence, tenant, action types, digest, Decision Space version and window | CE tests, .NET Docker runner (required before `PublishSandboxOnly` is lifted) | GF-R025 (Pack F) |
| WC212-R103 | Editing an approved item creates a new version, a new digest and no inherited approval or scope evidence; publish of the old version is refused (`NOT_APPROVED`, existing code) | existing `AgentOperationService` tests extended, Docker | GF-R016 (Pack F) |
| WC212-R104 | Slice exit: the profiling and content walkthrough replays pass in Docker with synthetic customers, the evidence rule is enforced, and cost is counted per call and returned in each tool result | acceptance replay over `tests/fixtures/dma-mesh/`, Docker; the verdict is read in `OUT/results.jsonl` | delivery path S0 |

## Founder Gates

- Authorize the implementation session for this contract (a contract, an issue or a label is not authorization).
- Enter Thread Catalog values before any metered unit is enabled (C-091); nothing is enabled with a zero or unvalued unit.
- Confirm the personal-data scrub step (C-078) before the inference kind is enabled.
- Authorize each Demo settings value in a pull request; UAT and Production stay `{}`.

## Docker Validation Path

| Stack | Command pattern |
|---|---|
| Python (PR, AIR, DMA, WBE, trust layer) | `docker compose --profile test-python run --rm test-runner-python pytest <path> -v` and `... ruff check src/` |
| .NET (BP, CE) | `docker compose --profile test-dotnet run --rm test-runner-dotnet dotnet test <project> --filter <name>` |
| .NET tests that need PostgreSQL | the Testcontainers `docker run` command in section 4 of the start-here page |
| Requirement ledger | `scripts/validate_requirement_ledger.py` in the Python runner |
| Replay and acceptance | the synthetic-customer harness (`scripts/run_acceptance_with_synthetic_customers.sh`); the verdict is in `OUT/results.jsonl`, not the green tick |
| Before the final commit | `sh scripts/run_platform_state_refresh.sh`, then `scripts/prepare_pr_body.sh` with `--expected-worktree "$PWD" --expected-head "$(git rev-parse HEAD)"`; the Founder merges |

Coverage gates stay at 90% line and 80% branch. Commit subjects follow `validation/commit-message-policy.json`. Every `src/` file starts with the C-059 header naming the pack section it implements.

## Demo, Then UAT, Then Production

1. **Docker:** every row passes in the Docker runners at the head recorded in the pull request.
2. **Demo:** each switch is turned on by a Founder-authorized settings pull request that quotes the authorization (S5, S8) and a Founder-started deployment. Demo runs with synthetic customers unless the story says otherwise.
3. **UAT:** not provisioned for these components. `uat.json` stays `{}` until the Founder authorizes values; any UAT start also needs the items marked UAT in the Production readiness list of the handover memo.
4. **Production:** same rule, after the Founder's gates for this slice and the Production readiness list. Nothing here turns a switch on in Production.

## Rollout And Rollback

Every new key is a default-off `dma_*` setting. Rollback of any story is the same three moves: set the story's switch off through the settings path (a settings change, no image change); if an image is at fault, redeploy the previous image digest; database changes are additive and idempotent update-class files, so nothing is dropped. Each pack below adds its own steps.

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

### Pack C: rollout and rollback

Setting `dma_observation_sources` (the list of enabled sources, empty by default). Stage 1 on Demo with fixtures and fakes. Stage 2 with live `google.place_public`
and `site.audit` on a pilot owner's own business, only after the Founder starts it and the Thread Catalog units exist.
Rollback: flag off per source; cached rows expire by retention; no migration needs undoing.

### Packs B and L: rollout and rollback

Flags `dma_context_read_enabled` and `dma_improvement_ledger_enabled`, off by default. Tables are new and append-only; rollback is the flag; no destructive
migration. Stage 1 on Demo with a synthetic customer. Nothing is shown to an owner as an "improvement score" until the data
minimum is met.

### Pack F: rollout and rollback

Rollout follows the existing WC-170 real-work gate (`ReadinessV1` shows `enabled` and `rollbackEpoch`). F2 and F3 ship behind
`dma_approval_expiry_enabled`, off by default,
so existing approvals are unaffected until the flag is turned on per environment. Rollback: turn the flag off; no migration
needs undoing because expiry is evaluated, not stored as a status change that older code cannot read (the expiry event is
an appended timeline record).

## Definition Of Done

- Every row of the index has its test passing in Docker at the head recorded in the pull request body, and `scripts/validate_requirement_ledger.py` passes against the ledger bound to this file's digest.
- Each pack's own done oracle (below) is satisfied for the rows this contract carries.
- The slice exit row is evidenced as its test says; the Founder reads the verdict where the test says so.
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

### Pack C: done oracle

Pack C is built when GC-R001 to GC-R014 pass in Docker at the recorded head, the `SafeFetcher` matrix is green, no unverified
source is selectable, the Thread Catalog units exist for the enabled sources, and a profiling replay shows Said and Observed
facts side by side. Nothing is deployed without a separate Founder start.

### Packs B and L: done oracle

Packs B and L are built when GB-R001 to GB-R008 and GL-R001 to GL-R011 pass in Docker at the recorded head, the existing Agent
Operation and real-work tests are unchanged, no cross-relationship read is possible, and a replay shows a prediction, a measured
result, a reconciliation and a lesson used on the next run. Nothing is deployed without a separate Founder start.

### Pack F: done oracle

Pack F is built when GF-R001 to GF-R013 pass in Docker at the recorded head, the existing WC-170 decision and binding tests
stay green, the expiry flag is off by default, and a synthetic-customer replay shows dispatch refused before and allowed after
both decisions. Nothing is deployed without a separate Founder start.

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

### Pack C: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 14.1 | Which permitted official route exists for Instagram and Facebook public reads (and competitor reads)? Until verified they are not built | Enterprise Architect with the Founder's long-lead playbook |
| 14.2 | Search data vendor for `search.local_results`: a technology choice with no ADR | Enterprise Architect |
| 14.3 | Per-read cost and the monthly read budget per plan | Business Architect from the estimator; not set in code |
| 14.4 | Fetch size, time and fact limits are placeholders | Platform IT Expert after the first fixture run |

Stop and raise a blocker if a design scrapes behind a login, fetches an unvalidated address, lets page text act as an
instruction, or reads another customer's data.

### Packs B and L: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 13.1 | Minimum data for a score (60 days is the worked-case placeholder) and the confidence wording | Founder after the pilot |
| 13.2 | Retention of derived numbers that outlast their Google source | Counsel (FA-1) |
| 13.3 | ADR-057 status; B writes through the existing intake and does not depend on it | Enterprise Architect |
| 13.4 | The public benchmark sources and their terms | Business Architect, Founder |

Stop and raise a blocker if any design lets DMA write a result, pools data across customers, or shows an improvement claim without a
baseline and a measured result.

### Pack F: open decisions and stops

**Decided since this pack was written** ([dma-mesh-decision-record.md](dma-mesh-decision-record.md)): FD-3 (exception-only approval not at launch; a later standing rule for named low-risk types only, REQ-10 stays with the Enterprise Architect), FD-4 (approval window 24 hours, 72 hours for a brief or calendar), FD-5 (owner plus one named delegate), FD-23 (the Agent Operation item is the owner's record; REQ-12 asks the Enterprise Architect to confirm).

| # | Question | Owner |
|---|---|---|
| 12.1 | REQ-10 exception-only mode (section 5.1). **REQ-12 is answered** (accept with conditions; scope from a per-artifact owner act, not from `PublishAuthority`) in the Enterprise Architect session record. A standing scope grant bound to Decision Space version, platforms, accounts, artifact types and an expiry is the later option and travels with REQ-10 | Enterprise Architect, Founder |
| 12.2 | Approval window default (24 hours) and per-plan values | Business Architect, Founder after the pilot |
| 12.3 | Whether a delegate (staff member) of the owner may approve DMA artifacts by default | Founder; existing Decision Space rules apply until decided |

Stop and raise a blocker if any design lets DMA supply a digest, lets an artifact execute without both decisions, or lets an
approval cover a changed text.
