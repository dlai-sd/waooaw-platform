# Group D Build Pack: Inference For Skills (`llm.complete`)

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-group-d-inference-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-210 (deliverable 2, batch 1, pack D) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation is authorized |
| Reader | Platform IT Expert (INST-010) |
| Parent documents | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md) group D and TB-5, TB-13; [dma-group-a-skill-invocation-build-pack.md](dma-group-a-skill-invocation-build-pack.md) tool `llm.complete`; ADR-029 (Amendment 2, hosted model binding), ADR-042, ADR-034; `api-specs/conversation-generation.openapi.yaml` |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) item 2; ADR-070, PROPOSED, taken in the Founder's role pending his confirmation). Requirements: 20 (GD-R001 to GD-R020) |

## 1a. Updates After The Office Sessions (2026-12-10, batch 3)

| # | Change | Source |
|---|---|---|
| U1 | Binding record for this pack's inference kind is **ADR-065** (PROPOSED, Amendment 3 to ADR-029). The kind stays **disabled until the PII scrub step is confirmed or built** (C-078); a missing layer pin fails closed | EA batch 2 |
| U2 | **BP chooses L1 and L2**; L3 and L4 are pinned by the skill version; an L4 release needs the replay report (ADR-064). Section 4 D3 and the `LlmCompleteArgs` schema follow | ADR-064, EA finding F-1 |
| U3 | Open decision 13.1 (REQ-11) is closed by ADR-065 pending the Founder's acceptance | EA batch 2 |
| U4 | Add requirement GD-R014: a skill that sends `L1` or `L2` different from the BP-chosen versions is refused | this update |
| U5 | **A third operation kind `CONVERSATION_SERVICE` is admitted** (purposes `ROUTE` and `COMPOSE`, conversation id required, no skill block) on the same layers and chain as the second kind; it stays disabled until the scrub is confirmed (ADR-070 decision 3, Amendment 4 to ADR-029; PROPOSED, taken in the Founder's role pending his confirmation). Section 4 D8 to D10 | EA batch 3 item 2, section 3.1 |
| U6 | Add requirements GD-R015 to GD-R020 (section 10) | EA batch 3 item 2 |

## 2. The Finding That Shapes This Pack

The mesh blueprint pictured group D as a new "inference gateway" calling `GovernedInferenceToolGateway.generate`. The repository
already has a **complete governed inference chain**, built for conversation turns (WC-134, candidate contract): Business Platform
(BP) `resolve` seals a binding (provider, pinned model, tokenizer, tier, Founder-set rates, system prompt with version and
digest), `reserve` writes the spend reservation, AI Runtime (AIR) `generate` runs the model through the gateway with an exact
permit, and `settle`, `reconcile` and `release` close it. It is **closed to one operation kind**: `PROFESSIONAL_RESPONSE`,
bound to a conversation id. A skill operation inside the tool loop is not a conversation reply, so it has no admitted path today.

This pack **extends that chain with a second operation kind** (and, under ADR-070, a third, `CONVERSATION_SERVICE`, section 4 D8). It does not build a second gateway.

## 3. What Exists (verified 2026-12-10)

| Item | Where | Behaviour |
|---|---|---|
| Gateway | `GovernedInferenceToolGateway.generate(binding, request, permit, authorize, settle)` in `src/trust-layer/ctg/governed_inference.py` | Refuses unless the permit exactly matches the binding, carries evidence and both reservation ids, the maximum cost equals the conservative bound, and at most 30.5 seconds remain; times out at 30 seconds; records usage even on overrun |
| AIR route | `POST /internal/v1/conversation-generations` (and `reconcile`, `recover-content`) | `GenerationRequest` with `relationshipRef`, `conversationId`, `executionId`, `contributionRef`, `operationalMandate`, `input {text, language}`, `requestDigest` |
| BP owner routes | `POST /internal/v1/conversation-inference/resolve`, `reserve`, `settle`, `reconcile`, `read-content`, `release` | Owner in `ConversationInferenceOwner.cs`; binding approval in `ConversationInferenceBindingApprovalService.cs` |
| Binding | `InferenceBinding` in `src/ai-runtime/conversation_generation.py` | `providerId`, `model`, `modelDigest`, `tokenizerDigest`, `mandatoryTiers` (`LOCAL`, `MID`, `FRONTIER`), `planTiers`, `resolvedPlanTier`, `inputPaisePerMillion`, `outputPaisePerMillion`, `systemPrompt`, `promptVersion`, `promptDigest`, `expiresAt`, `bindingId` |
| Model choice | Founder Models registry (WC-198), ADR-029 Amendment 2 | The Founder sets provider, pinned model and rates; the customer supplies none |
| Operation kinds | `ConversationInferenceOwner.cs` checks `Kind == "PROFESSIONAL_RESPONSE"`; `PROFESSIONAL_RESPONSE` must be a declared governed action of the admitted skill | Only one kind |

## 4. What Changes

| # | Change | Why |
|---|---|---|
| D1 | A second operation kind **`SKILL_COMPLETION`** in the operational mandate, with governed action `SKILL_COMPLETION` declared by a skill that needs it | A tool-loop `llm.complete` is not a conversation reply |
| D2 | `GenerationRequest` gains `skillCompletion` (`invocationId`, `stepNumber`, `toolRequestId`, `skillId`, `skillVersion`, `operation`) and `conversationId` becomes optional **only** for `SKILL_COMPLETION` | Binds each call to the invocation step; idempotency and recovery use these ids |
| D3 | **Prompt layer registry** in BP: layers L1 to L4 are named, versioned records; `resolve` for `SKILL_COMPLETION` composes the sealed `systemPrompt` from the skill's layers and returns `promptVersion` as the layer versions and `promptDigest` as the digest of the composed text | One sealed prompt per call; no free-form prompt reaches a model (level 3 case 4) |
| D4 | L5 (customer context) and L6 (this turn) travel in `input.text` as quoted, delimited sections; observed content is marked untrusted (TB-12) | The model must treat read pages as evidence, not instruction |
| D5 | Tier from the tool request `costClass`: `model_local` to `LOCAL`, `model_mid` to `MID`, `model_frontier` to `FRONTIER`. When the requested tier is unavailable, fall back **one tier down only**, and say so in the result (`modelUsed`, `fallbackFrom`) | Level 3 case 3 |
| D6 | PII scrubbing before dispatch (C-078): the composed input passes the scrub step; the result records which classes were replaced | TB-13 |
| D7 | A **voice hook**: output passes `voice.conduct` in group I before the owner sees it; this is group I's check, called by the orchestrator, not by the model gateway | TB-11 |
| D8 | A third operation kind **`CONVERSATION_SERVICE`** with a required closed `purpose` (`ROUTE` or `COMPOSE`) and a **required** `conversationId`; it has **no** `skillCompletion` block and needs no skill, skill version or tool request. Same ADR-065 chain: BP `resolve` seals the binding and composed layers, then the credit estimate (group M), `reserve`, AIR `generate`, `settle`; one-tier fallback down only; idempotency key `(conversationId, turnId, purpose)`, with `requestDigest` covering the purpose | Router and composer of pack O have no skill (ADR-070 decision 3); a synthetic skill would pollute the evidence |
| D9 | Layers for D8: L1 and L2 current published (BP chooses); L3 the relationship's domain layer chosen by BP; **L4 is a platform conversation layer** (`conversation.route@v`, `conversation.compose@v`) pinned by a **conversation layer version** published by the Founder, drafted by the Business Architect and released only after its replay set passes (ADR-064 section 4); L5 and L6 as for `SKILL_COMPLETION` | ADR-070 decision 3 |
| D10 | The new kind runs through the same scrub step for every tier and **stays disabled until the scrub is confirmed** (C-078) | ADR-070 decision 3 |

D1 and D2 change a WC-134 candidate contract and the owner's accepted operation kinds. That is a decision for the
Enterprise Architect (raised as **REQ-11** below), so nothing in D1 to D3 is built until it is recorded.

REQ-11 (new, to the Enterprise Architect): may the conversation-inference chain admit a second operation kind
`SKILL_COMPLETION`, with optional conversation id, composed layered prompts sealed by BP, and tier fallback of one step?
Amend ADR-029 (Amendment 3) or record it under REQ-02. Which layers are Founder-owned (L1, L2) and which domain or skill owned (L3, L4)?

## 5. The Call, Step By Step

| Step | Who | Call | Notes |
|---|---|---|---|
| 1 | PR `InferenceToolHandler` | `POST /internal/v1/conversation-inference/resolve` with `operation.kind: SKILL_COMPLETION`, skill, version, operation, tier | BP revalidates authority, composes layers, seals the binding |
| 2 | PR | credit estimate (group M `authorize`) then `POST /internal/v1/conversation-inference/reserve` | Cost reservation before any model call |
| 3 | PR | `POST /internal/v1/conversation-generations` on AIR with `skillCompletion` and `requestDigest` | AIR calls `GovernedInferenceToolGateway.generate` with the exact permit |
| 4 | AIR | model call with a 30-second ceiling | scrub first (D6); `LOCAL` tier first when the skill allows |
| 5 | PR | `POST /internal/v1/conversation-inference/settle` with actual tokens | Usage recorded even on overrun |
| 6 | PR | on failure or cancellation `release`; on unknown outcome `reconcile` | Never retried blindly |
| 7 | PR | returns `ToolResultV1` to DMA: `data: {text, modelUsed, fallbackFrom, tokens}`, `costRupees` | `untrusted: false` for generated text |

## 6. Prompt Layers

| Layer | Content | Owner | Stored | Versioned |
|---|---|---|---|---|
| L1 House rules | Constitution in plain instructions | Founder (constitutional process) | BP `prompt_layers` | Yes, immutable versions |
| L2 Marketing doctrine and house voice | Practitioner thinking; the one conversational conduct (TB-11) | Founder | same | Yes |
| L3 Domain pack | Vocabulary, seasons, allowed claims for a domain | Domain owner | same | Yes |
| L4 Skill prompt | Goal, steps, tools, output format, stop rules | Skill owner | same, referenced by the skill manifest | Yes; a change is replayed first |
| L5 Customer context | Facts, history, today's observations | Platform per call | Not stored as a layer | Built from stored facts |
| L6 This turn | The question or instruction | PR | Not stored | n/a |

Data table (BP, row security by relationship where a row is customer-specific; layers themselves are platform-wide):
`prompt_layers(layer_id, layer, name, version, text, text_digest, status, owner, created_at)` with a unique
`(name, version)`, append-only, `status` in `DRAFT, PUBLISHED, RETIRED`. A published version is never edited.

`promptVersion` in the binding is the ordered list `L1@v, L2@v, L3@v, L4@v`; `promptDigest` is the SHA-256 of the composed
system prompt. A skill manifest names its layers by `name@version`; an unpinned name is refused (`prompt_version_unknown`).

## 7. Classes And Files

| Class | File | Change |
|---|---|---|
| `InferenceToolHandler` | `src/professional-runtime/tool_handlers/inference.py` (new, pack A handler) | Steps 1 to 7 above |
| `GenerationRequest`, `GenerationResult` | `src/ai-runtime/conversation_generation.py` (edit) | D2; `skillCompletion`; optional conversation id only for the new kind |
| `GovernedGenerationService` | same (edit) | Accept the new kind; tier fallback rule D5; scrub step D6 |
| `GovernedInferenceToolGateway` | `src/trust-layer/ctg/governed_inference.py` | Unchanged |
| `ConversationInferenceOwner` | `src/business-platform/Services/ConversationInferenceOwner.cs` (edit) | Admit `SKILL_COMPLETION` and `CONVERSATION_SERVICE`; same reservation and settlement code path; the second is refused when it carries a `skillCompletion` block or has no `conversationId` |
| `PromptLayerRegistry`, `PromptComposer` | `src/business-platform/Services/PromptLayers/` (new) | Resolve layers by `name@version`, compose, digest |
| `PromptLayerAdminController` | `src/business-platform/Controllers/` (new) | Founder-only publish and retire, behind the existing Founder access policy |
| Migration | `src/business-platform/` EF migration (new, append-only) | `prompt_layers` table with grants and row-security rules of the repository's data standard |

## 8. Identity, Security And Cost

- PR calls BP and AIR with its own workload identity and the invocation's `ceDecisionRef` (ADR-046). DMA has no part in the call.
- No provider key reaches PR or DMA. Keys are resolved inside AIR from the model registry (WC-198, ADR-014).
- A prompt layer text never contains a credential or personal data; publish refuses a credential-looking value.
- Spend: the Founder-set rates in the binding price the call; the credit guard (group M) estimates first. A binding past `expiresAt` is refused.
- `requestDigest` ties the AIR request to the exact `skillCompletion` ids so replay returns the original outcome and never a second model call.

## 9. Errors

| Code | Meaning | Result to DMA |
|---|---|---|
| `prompt_version_unknown` | A layer name has no pinned published version | `REFUSED`; no model call |
| `model_unavailable` | Requested tier unavailable | One-tier fallback; if none, `REFUSED` |
| `budget_exceeded` | Allowance or ceiling reached | `REFUSED` with `allowance_reached` |
| `context_too_large` | Composed input above the limit (32,000 characters at present) | `REFUSED` |
| `binding_expired` | Binding past `expiresAt` | PR re-resolves once, then `FAILED` |
| `outcome_unknown` | Provider did not confirm | `FAILED` with `unknown_outcome`; `reconcile`, no blind retry |

## 10. Requirements And Tests

| ID | Requirement | Test and where |
|---|---|---|
| GD-R001 | A `SKILL_COMPLETION` call resolves, reserves, generates, settles in that order; an out-of-order call is refused | `tests/ai-runtime/test_conversation_generation.py` extended and BP owner tests, Docker |
| GD-R002 | A call without a pinned layer version is refused with `prompt_version_unknown` and no model call is made | PromptComposer unit test, Docker |
| GD-R003 | The composed prompt digest is stable for the same layers and changes when any layer version changes | PromptComposer unit test, Docker |
| GD-R004 | A published layer version cannot be edited or deleted; retire hides it from new bindings only | BP data test (PostgreSQL in Docker) |
| GD-R005 | Requested tier unavailable falls back exactly one tier down and the result names it; two tiers down is refused | `GovernedGenerationService` test, Docker |
| GD-R006 | A repeated call with the same `(invocationId, stepNumber, toolRequestId)` returns the original result and makes no second model call | generation idempotency test, Docker |
| GD-R007 | Observed content in L5 is delimited and marked untrusted; an instruction inside it does not change the output class in the fixture set | prompt-injection fixture test (C-062), Docker |
| GD-R008 | Personal data classes in the input are scrubbed before dispatch and recorded (C-078) | scrub test with fixtures, Docker |
| GD-R009 | A reservation is released on failure and cancellation, left reserved and reconciled on unknown outcome | existing release and reconcile tests extended, Docker |
| GD-R010 | `conversationId` is optional only for `SKILL_COMPLETION`; a `PROFESSIONAL_RESPONSE` or `CONVERSATION_SERVICE` without it is still refused | request validation test, Docker |
| GD-R011 | The existing conversation reply path is unchanged | existing WC-134 suite stays green, Docker |
| GD-R012 | Layer publish is Founder-only; a credential-looking layer text is refused | BP controller tests, Docker |
| GD-R013 | The inference tool in a replayed profiling walkthrough returns text with a named model and cost, with no live provider (fake provider) | acceptance replay, Docker |
| GD-R014 | A skill that sends `L1` or `L2` different from the BP-chosen versions is refused | prompt layer test, Docker |
| GD-R015 | `CONVERSATION_SERVICE` is admitted with a required closed `purpose` (`ROUTE` or `COMPOSE`) and a required `conversationId`; a request with a `skillCompletion` block, another purpose or no `conversationId` is refused | `ConversationInferenceOwner` request validation test, .NET Docker runner |
| GD-R016 | For `CONVERSATION_SERVICE` BP composes L1 and L2 (current published), L3 (the domain layer BP chose) and L4 (`conversation.route@v` or `conversation.compose@v` from the pinned conversation layer version); an unpinned or unpublished L4 is refused with `prompt_version_unknown` and no model call | PromptComposer unit test, Docker |
| GD-R017 | The `CONVERSATION_SERVICE` kind is disabled until the scrub step is confirmed for every tier; while disabled `resolve` refuses it and no model is called | `ConversationInferenceOwner` test with the kind flag, .NET Docker runner |
| GD-R018 | A repeated `CONVERSATION_SERVICE` call with the same `(conversationId, turnId, purpose)` returns the original result and makes no second model call; a different purpose gives a different `requestDigest` | generation idempotency test, Docker |
| GD-R019 | A `CONVERSATION_SERVICE` call follows resolve, credit estimate, reserve, generate, settle in that order, falls back one tier down only, and releases the reservation on failure | `GovernedGenerationService` and BP owner tests, Docker |
| GD-R020 | A conversation layer version cannot be released until its replay set passes (ADR-064 section 4), and only the Founder publishes it | BP controller and release gate test, Docker |

## 11. Conformance Cases Carried Unchanged

Level 3 case 3 (preferred model unavailable: falls back one tier and says which model was used) is GD-R005. Case 4 (no layer
version: `prompt_version_unknown`, no free-form prompt reaches a model) is GD-R002.

## 12. Rollout And Rollback

Behind a per-environment flag `dma_skill_completion_enabled`, off by default. The `CONVERSATION_SERVICE` kind is also off until the scrub is confirmed and is used only with `dma_conversation_layer_enabled` of pack O. Stage 1 on Demo with a fake provider and then the
Founder's own test account; the Founder starts any live-provider run. Rollback: turn the flag off; the conversation path and its
tables are untouched; `prompt_layers` rows stay and are ignored.

## 13. Open Decisions And Stops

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

## 14. Done Oracle

Pack D is built when GD-R001 to GD-R020 pass in Docker at the recorded head, the WC-134 conversation suite is unchanged, the
flag is off by default, and a Demo replay shows a skill completion with a named model and cost. Nothing is deployed without a
separate Founder start.
