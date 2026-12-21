# ADR-062 — Professional Runtime Is The Only Caller Of The Digital Marketing Adapter; DMA Asks Through A Tool Loop (REQ-01)

**Status:** ACCEPTED - Founder, 2026-12-21 (confirmed in conversation; the analysis was delegated to the office on 2026-12-10, WC-211)  
**Date:** 2026-12-10  
**Authority:** C-031 (No significant architectural decision without an ADR — LAW)  
**Deciders:** Yogesh Khandge (Founder, accepted 2026-12-21), Chief Enterprise Architect (INST-004)  
**Work Contract:** WC-211 (Group A build pack, REQ-01; the Founder accepted the recommendation as FD-1 on 2026-12-10)  
**Extends:** ADR-049 (adapter transport and isolation), ADR-059 (employment channel trust boundary)  
**Amends:** ADR-049 "Version Negotiation", "Deadlines" and "Streaming" (additive minor 1.1, one new route, one new state); ADR-059 section A.5 (the Professional Runtime leg is not widened)  
**Relates to:** ADR-018 (emergency stop), ADR-042 (gateway), ADR-043 (skills), ADR-046 (workload identity), ADR-063, ADR-064, ADR-066, ADR-067  
**Companion record:** `architecture/reference/components/dma-mesh-ea-batch-2-2026-12-10.md`

---

## Context

ADR-049 makes Professional Runtime (PR) the sole ordinary caller of an adapter, denies undeclared egress and keeps working state
ephemeral. ADR-059 makes the adapter trust only PR (and Business Platform on the employment leg) and gives it no credential.
Neither ADR lets the adapter call anybody. Today a skill that needs a read receives the result inside the request payload
(`enrich_public_footprint` gets `facts`), which allows one read per call. A skill that must observe, estimate its cost, reason
and then draft needs several steps inside one operation.

REQ-01 asked how DMA reaches observation, inference, approvals, policy, credit and the other platform groups. The Founder
assignment named ports 8443 and 8444; those are DMA's **inbound** listeners. No accepted ADR permits a DMA-initiated call.

Verified in the repository on 2026-12-10:

- Wire contract candidate: `architecture/reference/api-specs/agent-runtime-adapter-v1.1-tool-loop.overlay.openapi.yaml` (one new route
  `POST /internal/v1/invocations/{invocationId}/tool-results`, state `WAITING_TOOLS`, six new error codes) and
  `.../schemas/agent-runtime-adapter-v1.1-tool-loop.schema.json` (closed `ToolRequestV1`, nine closed argument schemas,
  `ContinuationV1`, `LimitsV1`).
- `src/professional-runtime/adapter_gateway.py` holds `AgentRuntimeAdapterGateway`, `AdapterResolver`, `InvocationStore`;
  the dispatch activity is `activities/execution_loop.py`.
- ADR-059 recorded that the PR leg to the adapter still runs on plain HTTP with a shared bearer: a deviation from ADR-049 that
  ADR-059 neither widens nor closes.

## Constitutional Basis

| Claim | Application |
|---|---|
| **C-002 / C-003** | Authority is licensed, not assumed: DMA cannot acquire reach by asking; PR decides what is done |
| **C-023** | Every tool a request leads to is validated and recorded by its owner before an effect |
| **C-041** | A tool is usable only if the skill version declares it |
| **C-062** | Observed content is untrusted data in a result, never an instruction; DMA's request is untrusted input |
| **C-079** | CE unavailable: no new consequential work; local stop stays executable |
| **C-001 / ADR-018** | Stop and cancel work in every non-terminal state, including `WAITING_TOOLS` |
| **C-031** | This is an ADR; it cannot be self-accepted |

## Decision

1. **PR is the only caller of DMA, and DMA makes no outbound call, for any purpose.** DMA never opens a connection, holds a
   credential or causes an effect. The new route is a PR → DMA call, so the adapter is still not a callback target. ADR-049 and
   ADR-059 stand; this ADR only adds the following to the v1 adapter contract.
2. **Adapter protocol 1.1 (additive).** One new state `WAITING_TOOLS`; one new route `POST /internal/v1/invocations/{id}/tool-results`
   (headers `Idempotency-Key`, `X-Correlation-ID`); capability `tool-loop` and a `1.1.x` entry in `compatibleMinorVersions`.
   No v1.0.0 route, header or schema changes. The overlay and schema above become normative on acceptance; the Solution
   Architect removes "candidate" from them. The wire operation stays the domain operation; observe, infer, explain, simulate,
   plan and improve are internal phases, never wire operations.
3. **The loop.** DMA returns `WAITING_TOOLS` with `stepNumber`, 1 to 8 `toolRequests`, a `continuation` (single-use token,
   `stateDigest`, at most 65,536 bytes of state) and `limits`. PR runs each tool with its own workload identity, then posts
   `tool-results` (same step, same token, results by `id`). DMA answers `WAITING_TOOLS` again, `RUNNING` or a terminal state. The
   terminal answer is the existing `AdapterResultV1`; its `output` holds **proposals** only. DMA keeps no state between calls
   (ADR-049 ephemeral state); every step is a pure function `step(state, results)`, never a generator.
4. **Closed tool catalogue of nine:** `context.read`, `ledger.read` (group B); `observe.read` (C); `llm.complete` (D);
   `media.estimate`, `media.render` (E); `policy.check` (I); `credit.estimate` (M); `contact.read` (J). Each has a closed
   argument schema with `additionalProperties: false`; PR validates every request before any handler runs. **There is no tool to
   write, send, publish, pay or store.** Facts, predictions, messages and posts are proposals that PR applies through the owning
   group after policy, approval and credit checks. Adding, widening or removing a tool is an adapter minor version and an
   addendum to this ADR by the Enterprise Architect, because the catalogue is the platform's attack surface.
5. **A tool request is never authority.** PR accepts a request only if (a) the admitted skill version declares the tool for that
   operation (ADR-064), (b) the arguments match the schema, (c) no kill switch is set for the skill or relationship (ADR-063,
   checked at the start and at every step), (d) the credit guard allows it (ADR-066), and (e) the owning group's own checks and
   `CE.ValidateAction` pass. `group` and `costClass` in a request are hints; PR derives both and prices the call itself.
6. **Limits.** Steps per invocation 6, hard maximum 12; requests per step 1 to 8; the envelope `deadline` of the first call governs
   the whole loop; a step that would cross it ends the invocation `FAILED` with `ADAPTER_STEP_DEADLINE`. These are launch
   defaults (decision record section 3.6), measured in the replay.
7. **Deadline for the new route.** `tool-results` acknowledgement: 5 seconds, the same maximum as execute acceptance. A step that
   needs longer returns `RUNNING` and PR reads status and result as today.
8. **Idempotency, replay, stop.** `tool-results` is idempotent by `(invocationId, stepNumber, continuationToken)`; a replay returns the
   same body with `replayed: true` and runs no tool again. Cancel and emergency stop work in `WAITING_TOOLS`; PR stops
   dispatching tools at once; a tool already running finishes and its result is recorded as evidence only. Stop never routes
   through the loop.
9. **Where it runs.** Inside the existing dispatch activity (`act` of the execution loop) with a heartbeat between steps. It is not
   a new workflow. A loop longer than one activity needs its own decision.
10. **Negotiation reconciled with ADR-049.** The pinned version of an invocation is the `schemaVersion` of its first request, which
    must lie in the admitted range and in the descriptor. PR requests 1.1.0 only for an operation whose declaration lists tools
    and only to an adapter whose descriptor lists `tool-loop`. A skill version that declares a **required** tool is admitted only
    against an adapter that lists `tool-loop`; therefore there is no runtime downgrade to facts-in-payload for it. An operation
    with no tools, or with tools marked optional, keeps 1.0.0 behaviour unchanged. No silent downgrade (ADR-049) is preserved.
11. **Adapter checks (`ProposalGuard`).** A proposal with a non-empty `sideEffects`, or any attempted outbound call, fails the
    invocation `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT`. Egress denial is proved by test GA-R011.
12. **Untrusted results.** A result with `untrusted: true` is placed only in prompt layer L5 as quoted evidence (ADR-064, ADR-065).
13. **The PR leg is not widened.** The new route is served only on the PR leg, under the same identity rules as `POST /internal/v1/invocations`,
    and creates no Business Platform route. **Because it carries customer facts and observed content, the `tool-loop` capability stays off in UAT and Production until the PR leg is on mutual
    TLS as ADR-049 requires** (closing ADR-059's recorded deviation). It may run on Demo and in Docker before that.

## Rejected Alternatives

| Option | Reason rejected |
|---|---|
| **B. DMA as an mTLS client of platform endpoints** | Needs an ADR-049 callee allow-list and egress exception, an adapter-to-platform route matrix in ADR-046, and gives a model-driven component an identity and a network path into the platform. A prompt-injected request would then reach a platform route directly (confused deputy, C-062). Two authentication directions to maintain for one benefit |
| **Callback or webhook from DMA to PR** | ADR-049 says the adapter is not a callback target; adds an inbound public-ish path and a correlation problem |
| **Keep facts in the payload (v1.0 only)** | One read per call; PR must guess what the skill needs before it knows |
| **Tools as wire operations (six phases on the wire)** | Breaks the `(skill_id, operation)` dispatch of the adapter and makes internal phases a contract |
| **A Temporal workflow per loop** | Heavier than needed for six steps; kept as the escape if a loop outgrows one activity |
| **Python generator for resumption** | Cannot be serialised; DMA must resume on any replica from `continuation.state` |
| **Open tool catalogue discovered at run time** | Moves authority to the skill image |

## Consequences

- TB-1 and TB-2 become structural: DMA cannot reach anything PR does not hand it.
- One resumable protocol to build and prove (token, step, replay, deadline, stop). The cost is PR orchestration code and a larger
  conformance suite; DMA gets simpler (no clients, no credentials).
- A second consequence is deliberate: observation, inference, credit and policy results all pass through PR, so each can be metered
  and evidenced in one place.
- Residual risk: the PR leg deviation (ADR-059) is acceptable on Demo but not in UAT or Production (decision 13).

## Implementation Prerequisites

1. Founder acceptance. No code, route or flag before it.
2. Solution Architect: promote the overlay and schema (remove "candidate"); recommended edits listed in the session record
   (`L1`/`L2` not chosen by DMA, deadline row, kill-switch check in the loop rules, tool-declarations read from the admitted image).
3. Platform IT Expert (own Work Contract): `ToolLoopOrchestrator`, `ToolCatalogue`, handlers, `SkillOperationRouter`,
   `ProposalGuard`; registry grant for the new route on the PR leg; generated client regenerated, not hand-edited.
4. Tests (Docker): GA-R001 to GA-R011 of the Group A pack, plus: declared-tools-only, closed-argument refusal, replay returns the same
   body, stop in `WAITING_TOOLS`, no outbound call from DMA, version-negotiation cases of decision 10, capability off by default
   in UAT and Production.
5. Flag `dma_tool_loop_enabled`, off by default, per environment.
