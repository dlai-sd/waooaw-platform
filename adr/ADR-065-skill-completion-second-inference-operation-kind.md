# ADR-065 — A Second Governed Inference Operation Kind, `SKILL_COMPLETION` (REQ-11; ADR-029 Amendment 3)

**Status:** ACCEPTED - Founder, 2026-12-21 (confirmed in conversation; the analysis was delegated to the office on 2026-12-10, WC-211)  
**Date:** 2026-12-10  
**Authority:** C-031 (No significant architectural decision without an ADR — LAW)  
**Deciders:** Yogesh Khandge (Founder, accepted 2026-12-21), Chief Enterprise Architect (INST-004)  
**Work Contract:** WC-211 (pack D; REQ-11; the Founder approved the kind as FD-14 on 2026-12-10)  
**Amends:** ADR-029 as **Amendment 3** (decisions 1 to 5 and Amendment 2 are unchanged); changes a WC-134 candidate contract (the operation kinds the conversation-inference chain admits)  
**Relates to:** ADR-034, ADR-042, ADR-062, ADR-064, ADR-066, ADR-067; C-078  
**Companion record:** `architecture/reference/components/dma-mesh-ea-batch-2-2026-12-10.md`

---

## Context

The governed inference chain (WC-134) is complete for one operation: Business Platform (BP) `resolve` seals a binding (provider, pinned
model, tokenizer or hosted-model identity, tier, Founder-set rates, system prompt with version and digest); `reserve` writes the spend
reservation; AI Runtime (AIR) `generate` runs the model through `GovernedInferenceToolGateway.generate` with an exact permit; `settle`,
`reconcile` and `release` close it. `ConversationInferenceOwner.cs` admits only `Kind == "PROFESSIONAL_RESPONSE"`, which must be a
governed action of the admitted skill and is bound to a conversation id. A skill operation inside the tool loop (ADR-062) is not a
conversation reply, so it has no admitted path. ADR-029 Amendment 2 fixed how a hosted model is identified; the Founder, through the
Models registry (WC-198), chooses provider, pinned model and rates.

## Constitutional Basis

| Claim | Application |
|---|---|
| **C-078** | PII is scrubbed before any prompt leaves the network boundary, for every tier; non-waivable |
| **C-063** | No PII beyond need; none stored in a layer |
| **C-062** | Model output is untrusted until validated; observed text is evidence, not instruction |
| **C-069** | Model selection is conscious: the Founder's registry and binding choose, neither PR nor DMA |
| **C-051 / C-091** | Cost is estimated, reserved and settled against catalogue rates |
| **C-023** | Evidence precedes consequence |

## Decision

1. **A second operation kind `SKILL_COMPLETION` is admitted** beside `PROFESSIONAL_RESPONSE`. It must be a governed action declared by the
   admitted skill version (ADR-064); PR refuses a call otherwise. `PROFESSIONAL_RESPONSE` is unchanged, including its required
   conversation id.
2. **Request shape.** `GenerationRequest` gains `skillCompletion { invocationId, stepNumber, toolRequestId, skillId, skillVersion, operation }`,
   required for the new kind and refused for the old. `conversationId` is optional **only** for `SKILL_COMPLETION` (present when a
   conversation turn started the loop, for correlation). `requestDigest` covers the `skillCompletion` ids so a replay returns the
   original outcome and never a second model call. Idempotency key: `(invocationId, stepNumber, toolRequestId)`.
3. **Composed, versioned layers sealed by BP.** At `resolve`, BP composes the system prompt from L1 and L2 (current published, ADR-064),
   L3 and L4 (pinned by the admitted skill version) and seals it in the binding: `promptVersion` is the ordered `L1@v, L2@v, L3@v, L4@v`;
   `promptDigest` is the SHA-256 of the composed text. AIR and PR cannot change it. An unpinned or unpublished name is refused
   (`prompt_version_unknown`) with **no model call**. L5 (customer context) and L6 (this turn) travel in `input.text` as quoted, delimited
   sections; observed content is marked untrusted and never enters L1 to L4.
4. **Tier and one-tier fallback.** `costClass` maps `model_local`→`LOCAL`, `model_mid`→`MID`, `model_frontier`→`FRONTIER`, never above the plan tier the
   relationship resolved (`resolvedPlanTier`). If the requested tier is unavailable, the call falls back **exactly one tier down** to a binding
   sealed in the same `resolve`, never up and never sideways; the result states `modelUsed` and `fallbackFrom`. Two tiers down is
   refused. The reservation stays at the requested tier's conservative bound and settles at actual cost. No silent model
   substitution; no change to the Provider Selection Engine layers, the Sarvam override or the host allowlist of Amendment 2.
5. **PII scrubbing before dispatch (C-078).** The composed input passes the scrub step inside AIR before any model call, for every tier,
   and the result records which classes were replaced. **If the scrub step does not exist or fails, the call is refused** and the kind
   stays disabled; there is no unscrubbed fallback. (Whether the scrub implementation exists in code was not verified; pack D 13.4.)
6. **Order and cost.** `resolve`, then the credit estimate (ADR-066), then `reserve`, then `generate`, then `settle`; failure or
   cancellation `release`; unknown outcome `reconcile`, never a blind retry. An out-of-order call is refused. The 30-second ceiling,
   binding `expiresAt` and the 32,000-character input limit are launch placeholders from today's gateway, measured in the replay.
7. **Who chooses.** Provider, pinned model, tokenizer family and rates come from the Founder's Models registry and the sealed binding.
   A tool request, PR and DMA never name a model or a rate.
8. **Content and recovery.** Input and output use the same recovery store and window as the conversation path; no new store, no new
   retention rule. A layer text, a binding and a log hold no credential or personal data.
9. **Voice and policy are separate.** `voice.conduct` is group I's check (ADR-067) called by the orchestrator on the output before the owner
   sees it; it is not part of the model gateway.
10. **Flag.** `dma_skill_completion_enabled`, off by default per environment.

## Rejected Alternatives

| Option | Reason rejected |
|---|---|
| A second inference gateway for skills | The chain already prices, reserves, seals and settles; a second one doubles the money path |
| Reuse `PROFESSIONAL_RESPONSE` with a synthetic conversation id | Pollutes the conversation store, mislabels the evidence and lets a skill act as a reply |
| Generic `llm.call` through the Provider Registry | Bypasses binding, reservation and the sealed prompt (the evidence gap ADR-042 closed) |
| Free-form prompt from the skill | No layer ownership, no replay, no injection boundary |
| Fallback up or sideways, or two tiers | Silent cost or provider change the Founder did not bind |
| Scrub optional for the `LOCAL` tier | C-078 applies to all tiers; a local model's output still reaches stored artifacts |

## Consequences

- Skills can use models inside a loop on the existing spend and evidence path; the conversation reply path and its WC-134 suite do not change.
- Two kinds share one owner, one reservation code path and one settlement code path.
- A binding for the fallback tier is sealed with the primary one, slightly increasing `resolve` work.
- Disabled until the scrubber is confirmed.

## Implementation Prerequisites

1. Founder acceptance. 2. Business Platform: admit the kind in `ConversationInferenceOwner`; `PromptLayerRegistry`, `PromptComposer`, Founder-only publish, `prompt_layers` migration (ADR-064).
   3. AIR: `GenerationRequest`/`GovernedGenerationService` changes; scrub confirmed or built. 4. Tests (Docker) GD-R001 to GD-R013 of the Group D pack: order, pinned layers, digest stability, immutability,
   one-tier fallback, replay returns the original, injection fixtures, scrub, release/reconcile, optional conversation id only for the new kind, WC-134 suite unchanged. 5. Thread Catalog units
   `model.local`, `model.mid`, `model.frontier` registered before enablement (ADR-066).
