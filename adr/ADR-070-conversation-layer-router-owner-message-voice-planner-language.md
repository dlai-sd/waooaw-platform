# ADR-070 — The Conversation Layer: Router, Owner Message, Voice Composer, Journey Planner And Language (REQ-14; Extends ADR-043 And TB-11; ADR-029 Amendment 4)

**Status:** PROPOSED - Founder acceptance required  
**Date:** 2026-12-10  
**Authority:** C-031 (No significant architectural decision without an ADR — LAW)  
**Deciders:** Yogesh Khandge (Founder, acceptance pending), Chief Enterprise Architect (INST-004)  
**Work Contract:** WC-211 (pack O; REQ-14; Founder direction of 2026-12-10); built in WC-212 (engine) and WC-213 (Business Platform part)  
**Extends:** ADR-043 sections 3 and 6 (skill resolution at session open; the intent crystallizer) and rule TB-11 of the mesh reference (one conversational voice)  
**Amends:** ADR-029 as **Amendment 4** (a third governed operation kind; Amendments 2 and 3 and decisions 1 to 5 are unchanged)  
**Relates to:** ADR-062, ADR-064, ADR-065, ADR-066, ADR-067, ADR-068; pack O; pack N (`AlertBodyComposer`)  
**Companion record:** `architecture/reference/components/dma-mesh-ea-batch-3-2026-12-10.md`

---

## Context

`ConversationService.ResolveChannelSkillAsync` picks the skill of a conversation from the skills pinned to the relationship: one skill is used and several raise `CONVERSATION_SKILL_SELECTION_REQUIRED`.
`skill_resolver.py` pins skills at session open and `intent_crystallizer.py` locks an artifact before a tool call (ADR-043). The voice is a prompt layer (L2) plus a late check (`voice.conduct`, pack I); pack N has its own
alert composer; the `lang` service (Marathi, Hindi, English) is in no group (pack O section 2). ADR-065 admits `SKILL_COMPLETION` only for "a governed action declared by the admitted skill version" and carries
`invocationId`, `stepNumber`, `toolRequestId`, `skillId`, `skillVersion` and `operation`. A router chooses the skill and a composer writes for the owner after the skill has returned, so neither has a skill, a skill
version or a tool request of its own. Verified 2026-12-10 from `dma-group-o-conversation-layer-build-pack.md` and ADR-065.

## Constitutional Basis

| Claim | Application |
|---|---|
| **C-049** | Honest limitation: the layer says what is not known; it never asks for what it already holds |
| **C-062, C-078** | Owner text and observed text are untrusted data; every tier is scrubbed before a model call |
| **C-069** | The Founder's registry and the sealed binding choose the model, never PR or a skill |
| **C-001** | A stopped relationship receives no routing decision and no composed message |
| **C-091, C-051** | A routing or composing call is a metered unit estimated before it runs; no rupee value reaches an owner message |
| **C-031** | This is an ADR; it cannot be self-accepted |

## Decision

1. **Accepted as an extension of ADR-043 and TB-11, not a replacement.** BP still owns which skills are pinned to a relationship (the employment contract `skills[]`, ADR-043 section 4); skill resolution at
   session open and the crystallizer lock are unchanged. TB-11 now reads: **every message an owner reads is composed by the platform's conversation layer in one voice; a skill returns structure, never owner prose.** The
   customer-facing draft is a different object (decision 8).
2. **Router (PR).** Per owner turn, deterministic rules first (a pending question goes to the skill that asked; an open approval item goes to its skill; an explicit command), then a governed classification that returns
   `{skillId, operation, mode, reasonCode, confidence}`; low confidence asks **one** plain clarifying question and never "pick a skill". It never selects a skill outside the relationship's plan, a skill whose
   prerequisites are not met, a skill the kill switch holds (ADR-063 section 5), or any skill for a stopped relationship (`EnsureRelationshipNotStopped` unchanged). With `dma_conversation_layer_enabled` off, the
   existing single-skill behaviour and `CONVERSATION_SKILL_SELECTION_REQUIRED` are unchanged. A routing decision is a timeline event with skill, operation, mode and reason code (no model text); it is not authority.
3. **The classification uses its own operation kind, not `SKILL_COMPLETION`.** New kind `CONVERSATION_SERVICE` with a required closed `purpose` (`ROUTE` or `COMPOSE`) and a **required** `conversationId`; it has no
   `skillCompletion` block. It reuses the whole ADR-065 chain and rules: BP `resolve` seals the binding and the composed layers, then the credit estimate (ADR-066), `reserve`, AIR `generate`, `settle`; one-tier
   fallback down only; the scrub step for every tier (**the kind stays disabled until the scrub is confirmed**, C-078); idempotency key `(conversationId, turnId, purpose)`; `requestDigest` covers the purpose. Layers:
   L1 and L2 current published (BP); L3 the relationship's domain layer chosen by BP; **L4 is a platform conversation layer** (`conversation.route@v`, `conversation.compose@v`) pinned by a **conversation layer version**
   published by the Founder, drafted by the Business Architect, released only after its replay set passes (ADR-064 section 4); L5 and L6 as in ADR-065. Reason for a new kind: `SKILL_COMPLETION` requires a skill and a
   tool request by its own rules (ADR-065 decisions 1 and 2) and a synthetic skill would pollute the evidence, the same objection ADR-065 raised against a synthetic conversation id.
4. **`OwnerMessage` is a closed schema** in the adapter result: `observed[]`, `unknown[]`, `ask` (zero or one), `nextStep`, `options[]`, `evidenceRefs[]`. A skill result with free owner prose is refused at the adapter
   boundary. Field limits and closing phrases per channel are set by the Chief Solution Architect with the Business Architect at plan time and recorded in the schema file, not in code.
5. **Voice composer and linter.** `VoiceComposer` (PR) renders an `OwnerMessage` in the owner's language and channel from the pinned layers only. `VoiceConductLinter` is **one implementation** called by the composer
   and by group I's `voice.conduct` (ADR-067), so the two cannot disagree. The composer shares the language and length rules of `AlertBodyComposer`; when and how often to message the owner stays with the alert policy (pack N).
6. **Journey planner (PR).** Chooses the one next step from the skill prerequisites, the plan depth, the goals and what the ledger shows, **deterministically**; a model only words the candidates. The prerequisites are read
   from the **admitted manifest** (a `prerequisites` block of the skill unit, ADR-071), never from the brainstorm data files. A prerequisite is met only when BP reports the platform fact `skill_outcome_ready(skillId)`
   (computed from item states against the completion rule the skill declares); with no fact the planner says it is not ready and offers the one step that makes it ready. The planner never proposes a skill that is not ready.
7. **Language.** The owner's language is an `OWNER_SAID` fact (en-IN, hi-IN, mr-IN). Messages are composed natively, not translated; a language not enabled falls back to English with one honest line. A language is enabled
   by a Founder-authorized setting (`dma_languages`) only after (a) a second, different model scores the drafts against the fixed rubric and (b) a pilot owner who speaks it confirms by feedback (pack O decision 2). The owner's
   language never sets the language of a message to her customers; customer languages have their own gate.
8. **Customer messages are not composed here.** A message to the owner's customer is a skill-authored draft inside a proposal (ADR-071 kind `MESSAGE_REPLY` or `MESSAGE_OUTBOUND`), under the L3 and L4 layers, checked by group I
   (the shared linter included), approved by the owner as an exact artifact, and sent by an executor. A customer composer is a later addendum if the replay shows inconsistency; no customer-facing voice is decided by this ADR
   beyond TB-11 and the first-reply disclosure of ADR-067 decision 9.
9. **Continuity.** When a turn moves from one skill to another the new skill receives the context through `context.read` and the owner is not asked again for what she said or the platform observed; the hand-over is a
   timeline event. `context.read` kinds stay closed (ADR-062); a needed new kind is an addendum there.
10. **Flags and rollback.** `dma_conversation_layer_enabled` (default off) and `dma_languages` (closed word list). Rollback is the flag; no data migration.

## Rejected Alternatives

| Option | Reason rejected |
|---|---|
| Route and compose as `SKILL_COMPLETION` | Needs a skill block and tool request the router and composer do not have; a synthetic skill muddies layer ownership and evidence |
| Reuse `PROFESSIONAL_RESPONSE` | Owner reply kind bound to one governed skill action; no router purpose |
| Let each skill write its own owner prose | Forty-two skills, forty-two tones and no common next step (pack O section 2) |
| Router in BP | BP does not call models or hold the skill tool loop; the chain is PR and AIR (ADR-065) |
| Prerequisites read from the brainstorm files | Mutable repository text at run time; breaks the one-source rule of ADR-064 |
| A customer composer now | Different audience, consent, language and risk; no evidence yet that it is needed |

## Consequences

- One more operation kind on an existing chain; no new service, no second money path.
- The router and composer are metered; `credit.estimate` returns units for a turn and the owner sees none.
- The Business Architect owns the conversation layer text; the Founder publishes it; the replay gate guards it.
- The skill manifest gains `prerequisites` (ADR-071), which the planner and the router both read.

## Implementation Prerequisites

1. Founder acceptance. 2. BP: admit `CONVERSATION_SERVICE` in `ConversationInferenceOwner`; conversation layer version store; `skill_outcome_ready` fact. 3. AIR and PR: request shape, router, composer, linter, planner, language
service; scrub confirmed or built. 4. Tests (Docker) GO-R001 to GO-R018 of pack O, plus: the kind refuses a skill block; one-tier fallback; replay returns the original. 5. Thread Catalog units `model.*` registered
(ADR-066). 6. The pack changes listed in the companion record, section 4.
