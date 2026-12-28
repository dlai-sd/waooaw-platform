# ADR-074 — The Professional Intelligence Loop: One Shared Planner For Employed Professionals, ESCALATE And PLAN, And A Layered Text Gate (WC-225; Amends ADR-072, Relates To ADR-070)

**Status:** ACCEPTED - Founder, 2026-12-22: "ADR-073 and ADR-074 are accepted. Record their formal acceptance through the established institutional process." Earlier history: prepared as PROPOSED by the Chief Enterprise Architect (Founder, 2026-12-22: "E2 — Prepare the loop ADR as PROPOSED for my acceptance."). Pull request D (the loop) may proceed on the remaining gates of the build packs; the Acceptance Record at the end of this record states the clarifications.  
**Date:** 2026-12-22  
**Authority:** C-031 (No significant architectural decision without an ADR — LAW); C-001 (human override and Emergency Stop); C-041 (tool authorisation); C-048 (non-exploitation); C-049 (honest limitation); C-059 (implementation traceability); C-101 (AI-Native Operation)  
**Deciders:** Yogesh Khandge (Founder, accepted 2026-12-22); Chief Enterprise Architect (INST-004, author); the Chief Solution Architect's specification is `architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md`  
**Work Contract:** WC-225 (R025 to R034, R069, R071); Founder decisions D3, D4, D8, D10 (2026-12-22)  
**Amends:** ADR-072 section 2 (the shared bounded planner: two additive actions, an engagement policy port, employed use, proposal schema v2), additively  
**Relates to:** ADR-062 (tool loop; proposals only), ADR-065 (`SKILL_COMPLETION`, scrubbed, sealed layers), ADR-066 (credit guard), ADR-069 (one CE action type), ADR-070 (the conversation layer and journey planner are kept), ADR-071 (closed vocabularies)

---

## Context

ADR-072 (accepted 2026-12-17) created one shared, bounded, platform-generic planner for the **Trial**: it chooses among OBSERVE, ASK, PROPOSE, WAIT and CELEBRATE, uses declared tools only, runs 6 steps by default and 12 at most, and records a replayable turn record. The Founder wants every employed Digital Professional to reason from evidence in the same way.

Findings (repository, 2026-12-22):

- The employed turn is routed by the deterministic `JourneyPlanner` (ADR-070); the model interprets and completes skills, and does not choose the next step from evidence. The model-backed planner exists only for the Trial.
- `TurnPlanner` (`src/professional-runtime/trial_planner.py`) is tied to the Trial in exactly three places: `AdmissionGate._mode_reason` (`MODE_NOT_TRIAL`, `TRIAL_EXPIRED`), `AdmissionGate._capability` (`capability.trial_safe`, `TrialToolSet.allows`) and `_STOP_PRIORITY`; its constructor takes `trial_tools`.
- Its proposal schema is closed (`_PROPOSAL_KEYS`), so a hijacked model cannot smuggle a field; its model context today holds ids and facts only, no owner text.
- The Trial model pass mints a pass bound to a reservation through `/internal/v1/trial-model-pass/mint`; the generation kind is `SKILL_COMPLETION` (scrubbed). The workload grant secret is within a few bytes of its 4 KiB headroom, so **no new internal route may be added**.
- A text that reaches the owner is checked today only by the vocabulary linter; nothing enforces "no guaranteed promise", "no unsupported or regulated claim", "no out-of-scope advice" or "no disclosure of a named person as a patient". A probe of the deterministic reader showed a guarantee demand read as a plain goal.

## Decision

### 1. One loop: the ADR-072 planner, extended; no second planner

The employed-professional loop **is** `TurnPlanner`. A new port, `EngagementPolicy`, replaces the three Trial-coupled places: `mode_reason`, `capability_reasons`, `stop_priority`. `TrialEngagementPolicy` wraps today's behaviour unchanged, so every Trial caller and test is unchanged; `EmployedEngagementPolicy` requires an active relationship at its pinned professional version, a declared and admitted capability, and tools declared for that professional. No planner code is copied; the loop lives in a small package that builds the same planner.

### 2. Two additive actions; explanation is a field

The closed action set becomes OBSERVE, ASK, PROPOSE, WAIT, CELEBRATE, **ESCALATE** (to the OWNER, a GUARDIAN or the OPERATOR through the delivered alert policy; no new queue) and **PLAN** (returns `PLAN_NODE` proposals, never writes state). A declaration lists the subset it supports, so the DMA Trial declaration is unchanged. EXPLAIN is a mandatory `reason` field (at most 240 characters, passing the vocabulary linter in the owner's language and script); SIMULATE stays a tool pattern (`goal.calculate`).

### 3. Proposal schema v2 is additive and closed

v1 stays valid for the Trial. v2 adds `reason`, `expected`, `uncertainty`, `evidenceRefs`, `learnedFrom`, `candidateSkills`, `workstreamRef`, `escalateTo`. An unknown key or action is refused. **The model proposes; authority, entitlement and permission are never fields**: they are computed by platform code and the Constitutional Engine.

### 4. Spend and pass for employed turns without a new route

Business Platform reserves a turn reasoning allowance from the relationship's account when it dispatches the turn and carries the reservation reference in the dispatch envelope (additive). The loop spends inside it, tracks the remainder, and settles or releases through the **existing** wallet settle and release grants. The pass is minted through the **existing** mint operation, generalised additively with `engagementKind`. This depends on three read-only confirmations (WC-225 task 0 group 1); if any is false the work stops and returns for a decision, and no route or grant is invented.

### 5. What the model sees

An allow-listed, minimised, typed request: the owner's current words (scrubbed), classified facts (CONFIRMED, SAID, OBSERVED, INFERRED, PROPOSED, DECIDED, SUPERSEDED, STALE with evidence reference and time), goals, decisions, workstreams, lessons and corrections, the eligible capabilities with one plain line each, and limits. No contact-book entries, no third-party names or numbers, no raw page text. It travels as `SKILL_COMPLETION` (scrubbed, ADR-065); the AI Runtime scrubber runs again. If the delivered kinds prove unable to carry the loop, a new closed kind needs an addendum to ADR-065, not a silent addition.

### 6. A layered text gate before the owner sees any text

Layer 1 is deterministic: a closed guarantee-phrase table per language and script, the delivered `policy.check` verdicts, and a per-professional out-of-scope topic table. Layer 2 is a **restrictive-only** semantic classifier that can add a refusal and never remove one, and **fails closed**. A refusal produces one plain line with a compliant alternative, never a silent wait; scope ends in ESCALATE. The Founder tunes `guard_paraphrase_recall` (recall on a held-out multilingual adversarial set) and `guard_over_refusal_max` (wrongful refusals of a legitimate-text set); the live refusal rate is a monitored counter.

### 7. Default off, per professional type

The loop is enabled per professional type by a Founder switch that defaults off; no environment value is set in UAT or Production files. Without the reservation reference the delivered journey planner runs as today.

### 8. Replayable turn record with a version binding

Each turn is recorded with the professional version, adapter and manifest digests, skill versions, prompt layer pins, model route, request and proposal digests, gate verdict, CE verdict, reservation, tools, verification and a `binding` marked `FULL` or `ADMISSION_ONLY`; evidence with an incomplete binding is INTERIM and never final qualification.

### 9. Learning changes later decisions

Lessons from the improvement ledger and owner corrections are decision inputs; a decision must cite the lesson it used; learning stays inside the relationship.

### 10. Non-goals

No new service, route or grant; no second planner; no generic multi-agent framework; no agent-to-agent protocol; no cross-customer learning; no real-world side effects; no use or extension of the WC-213 removal operations (the Article XI question stays open).

## Alternatives Considered

| Alternative | Decision |
|---|---|
| A1. A separate employed-professional planner | Rejected: duplicates the accepted planner, doubles the safety surface and invites drift |
| A2. Keep the deterministic `JourneyPlanner` and add a model to the reader only | Rejected: it does not choose the next step from evidence; the Founder's AI-native objective is unmet |
| A3. Adopt an external agent framework (a graph or multi-agent library) | Rejected: a second runtime and a second authority model outside the Professional Runtime and the Constitutional Engine; no reuse of the pass chain, credit guard or stop fence; evaluated as a build-versus-adopt option and declined |
| A4. Let the model execute tools and grant itself permission | Rejected: violates C-001, C-041, ADR-062, ADR-069 |
| A5. Reuse the Trial lot for employed spend | Rejected: wrong account; starves the Trial |
| A6. A new employed mint route | Rejected: needs a workload grant; blocked by the 4 KiB headroom |
| A7. A model-only text gate | Rejected: a single model check is bypassable and non-deterministic; used only as a restrictive second layer |
| A8. A phrase-only text gate | Rejected: misses paraphrase, code-mixing and obfuscation (independent review IR-05) |
| A9. Add actions by editing ADR-072 in place | Rejected: an accepted record is amended by a new ADR |

## Accepted amendment (2026-12-27)

Amendment 1 (continuity mode, urgent advisory and plan validation; amends decisions 1 and 4) was accepted by the Founder on 2026-12-27: `adr/ADR-074-amendment-1-capability-planning-continuity-and-engagement.md`. Where it differs from the text above, the Amendment controls.

Amendment 2 (autonomous event reasoning under standing authority; amends decisions 1 and 4) was accepted by the Founder on 2026-12-28: `adr/ADR-074-amendment-2-autonomous-event-reasoning-standing-authority.md`, with ADR-066 Addendum 2.

## Consequences

- **Security:** the OWASP agentic controls adopted by ADR-072 carry over (page text is data; allow-listed tools; step, credit and time bounds; replayable records; no autonomous irreversible action); minimised, scrubbed requests; closed proposal schema; fail-closed gate; Emergency Stop fence covers the loop's model step.
- **Operability:** turn records, a Founder-only trace route, counters by action, refusal reason, provider and language; the refusal rate monitored (review trigger at three times the qualification rate).
- **Cost:** one extra small model call per owner-facing text for Layer 2, included in `turn_cost_paise_mean`; total evaluation spend bounded by the Founder's INR 5,000 cumulative cap (D5).
- **Lifecycle maturity:** the Trial planner is live on Demo (WC-223 evidence, not re-verified here); employed use is new and ships behind a default-off switch with incremental measurement at three checkpoints.
- **Interoperability:** MCP stays a tool-connectivity boundary; A2A is deferred.
- **Exit and reversibility:** switch off per professional type (immediate); the port keeps the Trial independent; revert the pull request; the new proposal keys are additive.
- **Risks accepted:** extracting the Trial lifecycle could break the live Trial (mitigated by running the unchanged Trial suites as the gate); a restrictive classifier can over-refuse (mitigated by the over-refusal threshold and monitoring).
- **Build versus adopt:** reuse the accepted planner and delivered ports; build only the policy port, the request builder, the employed model port and the gate layers.

## Tests And Gates

Specified in WC-225 build pack 4: Trial suites unchanged; schema v1 and v2; text-gate suites on seed, held-out and legitimate-text sets in English, Hindi and Marathi, native and romanised; failure injection; PII minimisation; stop fence; replay of the turn record; the four-professional loop test; condition C-D on the evaluation harness.

## Acceptance Record (2026-12-22)

Accepted by the Founder without change to the decision above. Clarifications resolved by the Chief Enterprise Architect under the Founder's delegated authority of the same date (detail in `architecture/reference/components/professional-intelligence-ef-architectural-direction.md`):

1. **Requirement ownership.** This decision covers R025 to R034 and R069 (pull request D). The header's mention of R071 means only the **slots** that pull request D ships: `lessons[]` and `corrections[]` in the reasoning request and `learnedFrom[]` in proposal schema v2, empty-capable and closed-id. The behaviour and proof of learning (R071) are delivered and verified in pull request E (build pack 6, SD-31); D claims no learning outcome.
2. **Evaluation spend.** The loop is evaluated deterministically with scripted models at every merge. Live-provider runs stay inside the INR 5,000 cumulative cap under the staged plan in the direction record; no loop code decides spend.
3. **Learning stays relationship-scoped.** Nothing here adds cross-customer learning, autonomous retraining or a memory right; the WC-213 removal operations remain excluded.
