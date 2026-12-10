# Group A Build Pack: Skill Invocation And The Tool Loop

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-group-a-skill-invocation-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-210 (deliverable 2, batch 1, pack A) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation is authorized |
| Binding condition | The wire changes bind only when the Enterprise Architect records REQ-01 (Professional Runtime is the only caller; DMA asks through a tool loop) as an ADR. The Founder accepted that recommendation on 2026-12-10 |
| Reader | Platform IT Expert (INST-010), who builds from this pack without asking a design question |
| Parent documents | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md) sections 3 to 6, [dma-platform-mesh-adr-requests.md](dma-platform-mesh-adr-requests.md) REQ-01, ADR-049, ADR-059, ADR-046 |
| Machine contract | [agent-runtime-adapter-v1.1-tool-loop.overlay.openapi.yaml](../api-specs/agent-runtime-adapter-v1.1-tool-loop.overlay.openapi.yaml) and [schema](../api-specs/schemas/agent-runtime-adapter-v1.1-tool-loop.schema.json) |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) item 3; ADR-070 and ADR-071, PROPOSED, taken in the Founder's role pending his confirmation). Requirements: 24 (GA-R001 to GA-R024) |

## 1a. Updates After The Office Sessions (2026-12-10, batch 3)

The Enterprise Architect drafted the binding records ([ADR-062](../../../adr/ADR-062-professional-runtime-sole-caller-and-adapter-tool-loop.md) to ADR-068, all PROPOSED). Changes to this pack, in order of importance:

| # | Change | Source |
|---|---|---|
| U1 | **Binding record is ADR-062** (PROPOSED). The pinned schema version is the first request's `schemaVersion`; "required tool" means admission only against a `tool-loop` adapter; **no runtime downgrade**. The closed nine-tool catalogue changes only by an ADR-062 addendum; a tool request is never authority | EA batch 2, ADR-062 |
| U2 | **`tool-loop` stays off in UAT and Production** until the Professional Runtime leg is on mutual TLS (ADR-059's recorded deviation) | ADR-062 condition 1 |
| U3 | `llm.complete`: **L1 and L2 are chosen by Business Platform, not by the skill.** `LlmCompleteArgs.promptLayers.L1` and `L2` become optional echoes that BP must equal; L3 and L4 are pinned by the skill version | ADR-064, EA finding F-1 |
| U4 | Declared tools are read from `tool-declarations.v1.json` **inside the admitted image** through the manifest, never from repository text | ADR-064 |
| U5 | The **kill switch is checked at the start and at every step**, fail closed; `tool-results` acknowledgement deadline 5 seconds | ADR-063, ADR-062 |
| U6 | Add requirements GA-R017 to GA-R019 (below) | EA batch 2 |
| U7 | **`OwnerMessage` in the terminal result.** A skill speaks to the owner only through the closed `OwnerMessage` object (`observed[]`, `unknown[]`, `ask`, `nextStep`, `options[]`, `evidenceRefs[]`); the conversation layer composes the words (pack O). A skill result that carries free owner prose is refused at the adapter boundary with `ADAPTER_OWNER_PROSE_REFUSED`. Field length limits and closing phrases per channel are not yet set (pack O open decision 4) | EA batch 3 item 3, ADR-070 decisions 1 and 4 (PROPOSED, taken in the Founder's role) |
| U8 | **The skill block gains** `catalogueCodes[]`, `prerequisites` (`needs[]` and `anyOf[][]` of stable ids, read by the planner and the router, never from the brainstorm data files) and `proposalTypes[]` (kind, payload type, schema digest, kinds from the closed list of 18); `legacyAliases` are scheme-qualified (`<scheme>/<label>`) and never resolve a skill. One stable id per deployable unit; skills 4 and 5 share `SOCIAL_CONTENT_CREATION_AND_PUBLISHING` | EA batch 3 items 3 and 22, ADR-071 B (PROPOSED, taken in the Founder's role) |
| U9 | Add requirements GA-R020 to GA-R024 (below) | EA batch 3 item 3 |

| ID | Requirement | Test and where |
|---|---|---|
| GA-R017 | The capability `tool-loop` is refused in UAT and Production while the PR leg is not on mutual TLS | settings and admission test, Docker |
| GA-R018 | Version negotiation: the pinned schema version is the first request's; a required tool against a non-`tool-loop` adapter is refused at admission; no runtime downgrade | negotiation matrix test, Docker |
| GA-R019 | A kill switch set mid-loop stops the loop at the next step, fail closed | orchestrator test, Docker |
| GA-R020 | A terminal result for a 1.1.0 request carries the owner-facing content only as `output.ownerMessage` of the closed `OwnerMessage` schema; a missing field, an unknown field or a second `ask` is refused by the schema | `tests/contract/` schema test over fixtures, Docker |
| GA-R021 | A result whose output carries free owner prose outside `ownerMessage` is refused at the adapter boundary with `ADAPTER_OWNER_PROSE_REFUSED` and the owner receives nothing from it | DMA test over all `OPERATIONS` plus a PR adapter-gateway test with a prose fixture, Docker |
| GA-R022 | The manifest loader requires the skill block fields `skillId`, `catalogueCodes`, `prerequisites` and `proposalTypes` and validates them against `SkillBlockIdentityV1_1`; `prerequisites` hold stable ids only | manifest loader unit test over the manifests of `src/digital-marketing-agent/contracts/`, Docker |
| GA-R023 | The loader refuses an unqualified numeric alias, an alias under two stable ids, two stable ids for one catalogue code and a stable id repeated across manifests; an alias never resolves a skill | manifest loader unit test with collision fixtures (the five colliding CDE aliases), Docker |
| GA-R024 | A `proposalTypes[]` entry whose kind is outside the closed list of 18 kinds is refused by the loader; a proposal whose kind and payload type are not declared by the skill version is refused before the result is returned | loader and `ProposalGuard` unit test, Docker |

## 2. Purpose

DMA is a separate private image. Professional Runtime (PR) is its only caller. Today the platform reads what a skill needs
(public pages, profile facts) and passes the result in the invocation payload; `enrich_public_footprint` receives `facts`
this way. That works for one read per call. A skill that must observe, reason, estimate its cost and then draft needs several
steps inside one operation. The tool loop lets DMA say what it needs, PR do it with its own identity, and DMA continue, without
DMA ever opening a connection, holding a credential or causing an effect (rules TB-1, TB-2, TB-8, TB-12).

## 3. What Exists And What Changes (verified 2026-12-10)

| Item | Exists | Change |
|---|---|---|
| Routes | `POST /internal/v1/invocations`, `GET .../{id}`, `.../events`, `:cancel`, `.../result`, relationship `:emergency-stop` and `:resume` in `agent-runtime-adapter-v1.openapi.yaml` | None to a v1.0.0 route. One new route `POST /internal/v1/invocations/{id}/tool-results` |
| Envelope | `AdapterInvocationEnvelopeV1` with identity, `ceDecisionRef`, `payloadDigest`, `deadline`, `mode` (`TRIAL`, `LIVE`, `PLANNING`) | None. The envelope of the first call governs the whole loop |
| Payload dispatch | `_handle` in `digital_marketing/adapter.py` selects a handler by `(skill_id, operation)` from `OPERATIONS` (for example `("MARKET_RESEARCH_AND_MATURITY", "PUBLIC_ENRICHMENT")`) | The **wire operation stays the domain operation**. The six steps observe, infer, explain, simulate, plan and improve are internal phases of an operation, not wire operations. The mesh blueprint page wrote them as wire operations; this pack corrects that |
| States | `RECEIVED, VALIDATING, ACCEPTED, RUNNING, SUCCEEDED, FAILED, PARTIAL, CANCEL_REQUESTED, CANCELLED, STOP_REQUESTED, STOPPED` | One new state `WAITING_TOOLS` |
| Versioning | Descriptor lists `compatibleMinorVersions` (`^1\.[0-9]+\.[0-9]+$`) and `capabilities` (`planning, streaming, cancellation, stop, resume, result-replay`) | Add capability `tool-loop` and a `1.1.x` minor. An adapter without them stays on 1.0.0 |
| Caller | `AgentRuntimeAdapterGateway`, `AdapterResolver`, `InvocationStore`, `WorkflowDispatcher` in `src/professional-runtime/adapter_gateway.py` | Add `ToolLoopOrchestrator` beside it |
| Proposals | `skills.py` and `operation.py` return proposals; `sideEffects` is empty | Make that a checked invariant at the adapter boundary (GA-R010) |

## 4. Wire Contract

### 4.1 Negotiation

1. PR reads the descriptor. If `capabilities` contains `tool-loop` and `compatibleMinorVersions` contains a `1.1.x` value, PR
   may send `schemaVersion: "1.1.0"` in the request it builds. Otherwise it sends 1.0.0 and passes any facts in the payload.
2. The adapter answers in the schema version the request used. A 1.0.0 request never receives `WAITING_TOOLS`.

### 4.2 The loop

| Step | Direction | Call | Body |
|---|---|---|---|
| 1 | PR → DMA | `POST /internal/v1/invocations` (header `Idempotency-Key`, `X-Correlation-ID`) | Existing `AdapterOperationRequestV1` |
| 2 | DMA → PR | Response 200 or 202 | `AdapterInvocationV1_1` with `state: WAITING_TOOLS`, `stepNumber`, `toolRequests[1..8]`, `continuation`, `limits` |
| 3 | PR | Runs each tool (section 6) | Tool handlers, one per group |
| 4 | PR → DMA | `POST /internal/v1/invocations/{id}/tool-results` | `ToolResultsRequestV1`: same `stepNumber`, `continuationToken`, the `continuation` unchanged, `toolResults[1..8]` in any order, each by `id` |
| 5 | DMA → PR | Response | `WAITING_TOOLS` again (back to step 3), or `RUNNING`, or a terminal state; the result is read from the existing `.../result` route as today |

The terminal answer is the existing `AdapterResultV1`. Its `output` holds the proposals. For a request that negotiated 1.1.0 the result is `AdapterResultV1_1` (same fields, `schemaVersion` 1.1.0) and its `output` may also carry `ownerMessage`, the closed `OwnerMessage` object, which is the only way a skill speaks to the owner (section 4.7). The loop itself adds nothing else to the terminal shape.

### 4.3 Tool catalogue (closed, v1.1)

| Tool | Group | Cost class | What it does | Handler in PR |
|---|---|---|---|---|
| `context.read` | B | `none` | Reads stored facts for this relationship, with provenance | `ContextToolHandler` |
| `ledger.read` | B | `none` | Reads this skill's predictions, results and lessons | `ContextToolHandler` |
| `observe.read` | C | `read` | Reads a registered public or connected source | `ObservationToolHandler` |
| `llm.complete` | D | `model_local`, `model_mid`, `model_frontier` | Calls a model with named, versioned prompt layers through the governed inference chain of pack D (BP resolve and reserve, AIR generate, BP settle), not through the generic provider call | `InferenceToolHandler` |
| `media.estimate` | E | `none` | Prices a media job before it is asked for | `MediaToolHandler` |
| `media.render` | E | `media_image`, `media_clip`, `media_avatar` | Produces a draft asset on the cost ladder (no external effect) | `MediaToolHandler` |
| `policy.check` | I | `none` | Checks a draft against consent and policy | `PolicyToolHandler` |
| `credit.estimate` | M | `none` | Estimates only (pack M `estimate`, no hold). Reservation is **not** a tool: every costed tool is reserved inside its own handler through the gateway's offering authorizer or the inference chain | `CreditToolHandler` |
| `contact.read` | J | `none` | Reads one contact card of this relationship | `ContactToolHandler` |

There is **no tool for writing, sending, publishing, paying or storing**. Facts DMA wants stored, predictions it wants
recorded and messages it wants sent are **proposals** in the terminal `output`. PR applies them through the owning group
after policy, approval and credit checks.

### 4.4 Rules for the loop

| Rule | Value | Source of the value |
|---|---|---|
| Declared tools only | A request is refused unless the skill version declares the tool in `src/digital-marketing-agent/contracts/tool-declarations.v1.json` (new; one entry per skill version and operation listing the tool names it may request). The employment manifest has no home for this today (it carries operating cycles and work item types, not tool lists), and ADR-043 puts `tools` in the skill definition, so this file is the DMA copy of that list. A contract test keeps PR admission and DMA's `ToolRequestBuilder` reading the same file | ADR-043 skill definition; GA-R004 |
| Step limit | `limits.maxSteps` from PR configuration, default 6, hard maximum 12 | Configuration; placeholder default, to be fixed after the first replay run |
| Requests per step | 1 to 8 | Schema |
| Deadline | The envelope `deadline` governs the whole loop. A step that would cross it ends the invocation `FAILED` with `ADAPTER_STEP_DEADLINE` | Envelope |
| Spend | DMA states a `costClass`; PR prices it and never trusts DMA's figure. PR refuses a request when the credit guard says `DENY`, and returns `REFUSED` with `errorCode: allowance_reached` | Group M |
| Untrusted content | A result from `observe.read` has `untrusted: true`. DMA must treat it as evidence in prompt layer L5, never as instruction (TB-12) | C-062 |
| Idempotency | `tool-results` is idempotent by `(invocationId, stepNumber, continuationToken)`. A replay returns the same body with `replayed: true` and runs no tool again | Contract |
| Continuation | Single use for progress; replay-safe. DMA keeps no state between calls, so `continuation.state` (at most 65,536 bytes) carries it and PR stores it unchanged | ADR-049 (working state is ephemeral) |
| Cancellation and stop | `:cancel` and `:emergency-stop` work in `WAITING_TOOLS`. PR stops dispatching tools at once; a tool already running finishes and its result is recorded as evidence only | ADR-018, DC-4 of AE-02 |

### 4.5 Where the loop runs

The loop runs **inside the existing dispatch activity** that today calls `AgentRuntimeAdapterGateway.execute` (the `act` step of the execution loop in `activities/execution_loop.py`, called from `ConversationExecutionWorkflow`). Each step is a synchronous call and a bounded set of tool calls, with a Temporal activity heartbeat between steps. The envelope `deadline` bounds the activity; the step limit and the deadline end a loop that does not finish. It is **not** a new workflow. If a later operation needs a loop longer than one activity, it moves to a child workflow under a separate decision.

### 4.6 Per-tool arguments

The `args` of each tool have a closed JSON schema in the v1.1 schema file (`ObserveReadArgs`, `LlmCompleteArgs`, `MediaEstimateArgs`, `MediaRenderArgs`, `PolicyCheckArgs`, `CreditEstimateArgs`, `ContextReadArgs`, `LedgerReadArgs`, `ContactReadArgs`). `ToolCatalogue` validates every request against them before any handler runs; an unknown property is refused.

### 4.7 The owner message and the skill block

**`OwnerMessage`** (schema `OwnerMessage`; ADR-070 decisions 1 and 4, PROPOSED, taken in the Founder's role pending his confirmation). A skill never writes prose for the owner. It returns `output.ownerMessage` with `observed[]`, `unknown[]`, `ask` (zero or one question, else null), `nextStep` (the one step, else null), `options[]` and `evidenceRefs[]`. Each statement is a code plus values, not a sentence. The conversation layer of pack O (router, composer, linter, planner) composes the words in her language and channel. The adapter refuses any other owner-facing prose in the output with `ADAPTER_OWNER_PROSE_REFUSED` (409, no retry). Customer-facing drafts are not owner messages: they are skill-authored proposals of kind `MESSAGE_REPLY` or `MESSAGE_OUTBOUND` (ADR-071), checked by group I. Field length limits and closing phrases per channel stay open (pack O open decision 4) and are recorded in the schema file when set.

**The skill block fields** (schema `SkillBlockIdentityV1_1`; ADR-071 B, PROPOSED, taken in the Founder's role pending his confirmation; one source, the admitted manifest, ADR-064): `skillId` (the stable id, UPPER_SNAKE, 3 to 64 characters, unique across all manifests); `catalogueCodes[]` (labels from the catalogue, never on the wire, never aliases; skills 4 and 5 share one id and list `"4"` and `"5"` with a required `channel`); `prerequisites` (`needs[]` and `anyOf[][]` of stable ids, read by the planner and router of pack O; a prerequisite is met only on the BP fact `skill_outcome_ready`); `proposalTypes[]` (kind, payload type, schema digest; kinds from the closed list of 18 of ADR-071; a payload type is switched on only after the replay set passes); `legacyAliases` as `<scheme>/<label>` only (for example `cde-v1/Skill 12`). The loader refuses an unqualified numeric alias, an alias under two ids and two ids for one catalogue code. An id is not changed in place once a relationship holds it. The manifests under `src/digital-marketing-agent/contracts/` are changed by the Platform IT Expert after this specification (EA batch 3 item 22).

## 5. State Machine

```
RECEIVED → VALIDATING → ACCEPTED → RUNNING ⇄ WAITING_TOOLS → SUCCEEDED | FAILED | PARTIAL
RUNNING | WAITING_TOOLS → CANCEL_REQUESTED → CANCELLED
RUNNING | WAITING_TOOLS → STOP_REQUESTED → STOPPED
```

| From | Event | To | Condition |
|---|---|---|---|
| RUNNING | DMA needs tools | WAITING_TOOLS | `toolRequests` valid and `stepNumber` ≤ `maxSteps` |
| WAITING_TOOLS | valid `tool-results` | RUNNING | token, step and ids match |
| WAITING_TOOLS | `stepNumber` would exceed `maxSteps` | FAILED | `ADAPTER_TOOL_LIMIT_REACHED` |
| WAITING_TOOLS | `tool-results` after the deadline | FAILED | `ADAPTER_STEP_DEADLINE` |
| WAITING_TOOLS | `tool-results` with a wrong token or ids | stays | 409 `ADAPTER_CONTINUATION_INVALID` or 422 `ADAPTER_TOOL_RESULTS_MISMATCH` |
| WAITING_TOOLS | required tool REFUSED or FAILED | RUNNING | DMA decides: continue partial if `required: false`, else PARTIAL or FAILED with its own reason |
| any non-terminal | cancel, stop | CANCEL_REQUESTED, STOP_REQUESTED | existing rules |

`stateVersion` increases by one on every transition. Events follow the existing `AdapterEventV1` (`STATE_CHANGED`) and the
new state appears as the `state` value.

## 6. Classes And Files

Paths are where the Platform IT Expert creates or edits code. Each new file starts with the C-059 header naming this pack.

### 6.1 Professional Runtime (Python)

| Class or function | File | Responsibility |
|---|---|---|
| `ToolLoopOrchestrator` | `src/professional-runtime/tool_loop.py` (new) | Drives steps 2 to 5; owns step count, deadline, replay and stop checks |
| `ToolLoopState`, `ToolLoopStore` (Protocol) | same | Persists `continuation`, `stepNumber`, per-step results and spend through the existing `ExecutionStateBackend` protocol of `src/professional-runtime/execution_state_persistence.py` (same unit of work, same tenant isolation) |
| `ToolCatalogue` | `src/professional-runtime/tool_catalogue.py` (new) | The closed catalogue of 4.3; validates `args` against a schema per tool; maps tool to group and cost class |
| `ToolHandler` (Protocol) and the six handlers of 4.3 | `src/professional-runtime/tool_handlers/` (new) | One handler per group. Each runs through `ConstitutionalToolGateway` (observation, inference, media) or calls the owning BP or WBE route (context, policy, credit, contact), always as PR's workload |
| `AgentRuntimeAdapterGateway.submit_tool_results` | `src/professional-runtime/adapter_gateway.py` (edit) | The new call, using the existing resolve and verify path |
| `ProposalApplier` | `src/professional-runtime/proposal_applier.py` (new) | Takes terminal `output.proposals`; sends each to its group in order: policy, approval, credit, execution (packs for those groups) |

### 6.2 DMA image (Python)

| Class or function | File | Responsibility |
|---|---|---|
| `SkillOperationRouter` | `src/digital-marketing-agent/digital_marketing/tool_loop.py` (new) | Wraps `_handle`: starts an operation, and on `tool-results` resumes it from `continuation` |
| `ToolRequestBuilder` | same | Builds a valid `ToolRequestV1`; refuses an undeclared tool at build time |
| `OperationStep` (explicit step functions) | `digital_marketing/operation.py` (edit) | An operation that needs tools is written as a pure function `step(state, results) -> StepOutcome` where `StepOutcome` is either `NeedsTools(state, toolRequests)` or `Done(output)`. **Not a Python generator**: a generator cannot be serialized, and DMA must resume on any replica from `continuation.state`. Operations that need no tools behave exactly as today |
| `ContinuationCodec` | same | Serializes and verifies `continuation.state` and its `stateDigest`; rejects a state over 65,536 bytes |
| `ProposalGuard` | `digital_marketing/adapter.py` (edit) | Fails the invocation with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT` if any proposal carries a non-empty `sideEffects` or any outbound call was attempted |
| Egress denial | `src/digital-marketing-agent/Dockerfile`, workload policy | No outbound network from DMA, proven by test GA-R011 |

### 6.3 Schemas and generated clients

The v1.1 schema and overlay are the source. The generated PR client under `src/professional-runtime/clients/generated/`
is regenerated from them, not edited by hand.

## 7. Identity And Security

- Mutual TLS and the delegated-context envelope are unchanged (ADR-046, ADR-049, ADR-059). The first call's envelope is the
  authority for the whole loop. `tool-results` carries the same relationship, deadline and idempotency family; a mismatch
  is `ADAPTER_CONTINUATION_INVALID`.
- DMA holds no credential and cannot reach a provider, a model, BP or WBE.
- Each tool handler authorizes with PR's own workload identity and the `ceDecisionRef` of the invocation. `CE.ValidateAction`
  runs inside the gateway for every tool that crosses to a provider.
- Tool `args` and `data` are size-limited (request body at most the descriptor's `maximumRequestBytes`) and logged by digest,
  never in full. No credential-looking value is accepted in `args`; it is refused (`ADAPTER_DOMAIN_INPUT_DENIED`).
- Text sent to a model passes PII scrubbing in `InferenceToolHandler` (C-078, TB-13).

## 8. Errors

| Code | HTTP | Meaning | Retry |
|---|---|---|---|
| `ADAPTER_TOOL_NOT_DECLARED` | 422 | Request names a tool the skill version does not declare | No |
| `ADAPTER_TOOL_LIMIT_REACHED` | 409 | Step or request limit passed | No |
| `ADAPTER_CONTINUATION_INVALID` | 409 | Token unknown, already advanced, or state digest wrong | No |
| `ADAPTER_TOOL_RESULTS_MISMATCH` | 422 | Result ids do not match the requests of that step | No |
| `ADAPTER_STEP_DEADLINE` | 409 | The envelope deadline would be crossed | No |
| `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT` | 409 | A proposal carried an effect | No |
| `ADAPTER_OWNER_PROSE_REFUSED` | 409 | A result carried owner-facing prose outside the closed `ownerMessage` object | No |
| Tool-level `errorCode` (inside a result) | 200 | The tool codes of the group packs: `source_unavailable`, `terms_blocked`, `allowance_reached`, `prompt_version_unknown`, `ladder_not_satisfied`, `policy_service_unavailable` | By DMA's rule |

All errors are RFC 9457 problem details with `code`, `correlationId` and `retryable`, as in v1.0.0.

## 9. Observability

One OpenTelemetry span per step, child of the invocation span, with `tool`, `group`, `costClass`, `status`, `costRupees`,
`stepNumber`. A counter per tool and status; a histogram of steps per invocation and of loop time. Cost per invocation is
attributed to relationship, skill, operation and plan (rule TB-3). Evidence for each tool call is the gateway's audit record
(ADR-044); no payload is stored there.

## 10. Requirements And Tests

Every requirement has one test. "Docker" means the repository's Docker runner for that stack; no host interpreter.

| ID | Requirement | Test and where |
|---|---|---|
| GA-R001 | A 1.0.0 request never receives `WAITING_TOOLS`, `toolRequests` or `continuation` | `tests/professional-runtime/test_agent_runtime_adapter.py`, new case, Docker Python runner |
| GA-R002 | PR sends 1.1.0 only when the descriptor lists `tool-loop` and a `1.1.x` minor | same file, descriptor matrix |
| GA-R003 | `AdapterInvocationV1_1` validates against the schema; `WAITING_TOOLS` requires `stepNumber`, `toolRequests`, `continuation`, `limits`; other states forbid `toolRequests` and `continuation` | `tests/contract/` schema test over fixtures, Docker |
| GA-R004 | A request for an undeclared tool ends in `ADAPTER_TOOL_NOT_DECLARED` and runs no tool | `ToolLoopOrchestrator` unit test, Docker |
| GA-R005 | `tool-results` is idempotent: the same `(invocationId, stepNumber, token)` returns the same body, `replayed: true`, and runs nothing | orchestrator unit test, Docker |
| GA-R006 | A wrong token or unknown step is `ADAPTER_CONTINUATION_INVALID`; wrong ids are `ADAPTER_TOOL_RESULTS_MISMATCH`; state stays `WAITING_TOOLS` | orchestrator unit test, Docker |
| GA-R007 | `maxSteps` is enforced; step 7 of a limit of 6 ends `FAILED` with `ADAPTER_TOOL_LIMIT_REACHED` | orchestrator unit test, Docker |
| GA-R008 | A step that would cross the envelope deadline ends `FAILED` with `ADAPTER_STEP_DEADLINE` | orchestrator test with a fake clock, Docker |
| GA-R009 | DMA resumes from `continuation` on a different replica: two `SkillOperationRouter` instances give the same next step | `src/digital-marketing-agent/tests/test_tool_loop.py`, Docker |
| GA-R010 | Every terminal proposal has an empty `sideEffects`; a non-empty one ends the invocation with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT` | DMA test over all `OPERATIONS`, Docker |
| GA-R011 | DMA makes no outbound connection: a socket attempt in any operation fails, and the image has no egress rule | DMA test with network disabled, plus the workload policy check, Docker |
| GA-R012 | Emergency stop and cancel in `WAITING_TOOLS` stop dispatch; a late tool result is recorded as evidence only | orchestrator test, Docker |
| GA-R013 | `observe.read` results carry `untrusted: true` and are never merged into prompt layers L1 to L4 | `InferenceToolHandler` and prompt composer test, Docker |
| GA-R014 | PR prices every request from its own price list; a lower `costClass` than the real one is refused | credit handler test, Docker |
| GA-R015 | An operation that does not yield behaves byte-for-byte as before (existing `OPERATIONS` regression) | existing DMA test suite stays green, Docker |
| GA-R016 | A skill with a six-step operation completes through at least two tool steps in a replayed profiling walkthrough with no live provider | acceptance replay of the profiling walkthrough, Docker, synthetic customer |

## 11. Conformance Cases Carried Unchanged

From the level 3 contract: case 1 (skill switched off: `skill_disabled`, nothing runs, owner told) and case 2 (any skill result
is a proposal, side effects empty). They belong to GA-R010 and the kill switch task (open decision 12.2).

## 12. Open Decisions And Stops

**Decided since this pack was written** ([dma-mesh-decision-record.md](dma-mesh-decision-record.md)): FD-1 (the loop, accepted), FD-10 (gateway form: library, observation in PR, media in AIR), FD-11 (kill switch: platform setting per skill and per relationship, checked before invoking and at dispatch), FD-13 (the adapter manifest is the catalogue source), and the launch defaults of its section 3.6 (6 steps, 65,536 bytes). Rows 12.1 to 12.4 below remain open only for the Enterprise Architect to record as ADRs and for replay to confirm the numbers.

| # | Question | Owner | Effect until decided |
|---|---|---|---|
| 12.1 | ADR for REQ-01 (the loop) | Enterprise Architect | Nothing in sections 4 to 6 is built |
| 12.2 | Where the kill switch lives (REQ-02 d). `skill_disabled` is raised at the door | Enterprise Architect | Case 1 is specified, not built |
| 12.3 | Catalogue authority: BP `skills` table or the adapter manifest (REQ-03) | Enterprise Architect | The "declared tools" list is read from the adapter manifest in this pack |
| 12.4 | Default `maxSteps` of 6 and 65,536 bytes of continuation are placeholders | Platform IT Expert after the first replay | Configurable, no code change |

Stop and raise a blocker if a design needs DMA to hold a credential, open a connection, store state between calls or return a
non-empty side-effects list.

## 13. Rollout And Rollback

1. Stage 0 (Docker): all GA tests green; the v1.0.0 regression green.
2. Stage 1 (Demo, synthetic customer): descriptor lists `tool-loop`; one skill (`MARKET_RESEARCH_AND_MATURITY`, operation
   `PUBLIC_ENRICHMENT`) uses it behind the setting `dma_tool_loop_skills` (the skills allowed to use the loop, empty by default); the replay run records PASS in the acceptance results, not only a green step.
3. Rollback: remove `tool-loop` from the descriptor (or empty `dma_tool_loop_skills`). PR then sends 1.0.0 and passes facts in the
   payload as it does today. No data migration is needed; `ToolLoopState` rows are ignorable.

## 14. Done Oracle

Pack A is built when GA-R001 to GA-R024 pass in Docker at the recorded head, the v1.0.0 regression is unchanged, the
profiling replay passes in the acceptance results, and the Founder has seen a synthetic-customer run on Demo. Nothing is
deployed without a separate Founder start.
