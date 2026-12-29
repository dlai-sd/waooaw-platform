# EA-1 Determination: S05 intent-first ingress, API05, API07 (WC-232)

Office: Chief Enterprise Architect (read-only on code). Branch `ib/232/native-ai-customer-experience`, source baseline `fd68585bb`, working head `463dd94e7`. Static inspection only. No runtime test, no Docker run, no paid call, no deployment. Founder-authorised focused request EA-1.

## 1. Verdict (first)

1. **An admitted server-side entry exists. S05 is not a backbone gap.** The skill id in the mandate is by design a server-resolved pin, not an owner choice. The admitted seam is `ConversationService.ResolveChannelSkillAsync` (WC213-R060, ADR-070). It resolves the skill from the relationship's own accepted, plan-limited, ready skills. WhatsApp already enters through it. Only the neutral route bypasses it.
2. **The defect is an ingress parity defect in one BP controller line**, not a mandate, lineage, storage, reasoning or policy change. `ChannelNeutralConversationController.cs:495` forwards the UI context key (default `"CONVERSATION"`, a presentation context, not a skill) as the skill id.
3. **Ruling: admissible minimal integration (Option A, section 3).** The neutral route calls the existing resolver and holds no D15 trigger **on the condition** that the two verification gates in section 3.4 pass. If either fails, it becomes a Founder D15 decision (Option B).
4. **API05: ADAPT, with a MINIMAL read-only projection** owned by BP over the existing link. PUZZLE, PROFILE and timeline continuity are not established, so show truthful unavailable. Never copy.
5. **API07: artifacts, digest and decision check are REUSE. Asset byte access is BLOCKED.** I found no owner-facing asset read route. Show a truthful "preview unavailable" until BP admits one.

## 2. Step 1: the intended existing entry contract (evidence)

### 2.1 Skill id is a mandate pin, resolved server-side
- `ConversationService.cs:741-855` `ResolveChannelSkillAsync`. It checks access, stop state, replay and the skill set from `ConversationSkillsAsync` (:857-895, `_skillCatalogue.ListAsync`, the trial-aware catalogue). The ADR-052/059 rule at `ConversationSkillRouting`'s catalogue (`ConversationSkillCatalogue.cs:69-72`) says this is "the one rule for which skills a conversation message may name, for every channel".
  - one skill: returned (:816-820)
  - several skills and the router enabled: the router chooses, and the choice must be in the pinned set (:821-850)
  - several skills, no router or no match: the last spoken skill, else `CONVERSATION_SKILL_SELECTION_REQUIRED` (:851-855)
  - replay: the original message's skill is returned (:769-799)
- `ConversationService.cs:896-926` `RequireNamedTrialSkillAsync`: "The client names the skill; the server re-derives the set and refuses anything outside it before any evidence." This is the legacy contract. A client-named skill is validated, never trusted.
- `ConversationSkillRouting.cs:10-47`: `IConversationSkillRouter`. The default `ConfigurationConversationSkillRouter` is deterministic (last spoken, else first pinned) and has no model call. Its comment says "the governed classification of the runtime's router replaces it behind the same seam". It is switched by `SkillEngine:ConversationLayerEnabled`, the Founder switch `dma_conversation_layer_enabled` (`FounderSwitchCatalogue.cs:235-242`), off by default.
- `architecture/reference/components/dma-group-o-conversation-layer-build-pack.md:20,53,69-72` and `WC-213` R060/R061: "an owner on a plan with many skills cannot simply talk to the agent" is the ratified problem. The router at this seam is the ratified remedy, and GO-R002 says it "never asks the owner to name a skill".

### 2.2 The planner is multi-capability after the pin
- `professional-runtime/intelligence/wiring.py:30-55` `admitted_from_descriptor`: the admitted set is every skill of the pinned admission plus the mandate pin ("the mandate's own pin is always part of the set").
- `employed_runtime.py:480-492` `_admitted_skills` and `loop.py:51-57, 83-125`: the model sees the admitted skills and the eligible capabilities from the professional's declaration. "Naming a skill gives no authority."
- Held skills are not a binding. `HeldSkillsReader.cs:104-167` is the Founder kill switch over the mandate skill plus `AdmittedSkillCandidates` (every skill of the admission). `HttpConversationExecutionGateway.cs:592-621` attaches it only for a loop turn. There is no conversation-level binding or held-skills capability list to reuse.
- `HttpConversationExecutionGateway.cs:569-621`: reservation, version binding, context snapshot and held skills travel only when the loop switch or a reservation is on (`loopTurn`, SD-24). Otherwise the delivered envelope runs the pinned skill's `conversation_operation` (`conversation_execution.py:390-415`, `EMPLOYMENT_CONTRIBUTION_INTERPRETATION`). That is single-skill.

### 2.3 How each path enters today
| Path | Entry | Cite |
|---|---|---|
| WhatsApp | `ResolveChannelSkillAsync`, then `SendAsync` (selection-required reply "open the portal", no work started) | `WhatsAppJourneyService.cs:1125-1171` |
| Web legacy | client sends `skillId`, server validates it against the set | `web/app/api/conversations/[relationshipId]/route.ts:163`, `ConversationService.cs:896-926` |
| Neutral | forwards context key or `"CONVERSATION"`, skips the resolver | `ChannelNeutralConversationController.cs:490-497`. The registered context list (`ConversationContextProfileService.cs:245`) contains `CONVERSATION` as a presentation context. |
| Trial | same `SendAsync`; `TrialActive` uses the trial-derived set. The trial planner is separate (`trial_planner_runtime.py:1093-1140`) | `ConversationService.cs:905-925` |
| Standing event | BP dispatcher names the skill from the event request, resolves a standing mandate, then reads/proposes only | `AutonomousEventDispatcher.cs:254-262`, `OperationalMandateResolver.cs:237-262, 377-378` |
| Outbound contribution | `ContextKey` is deliberately stored as `SkillId` (system-authored, not owner text) | `ConversationOutboundContributionService.cs:381` |

`ConversationService.cs:1023-1055` and `OperationalMandateResolver.cs:445-500` are consistent with this. Mandate admission needs an exact accepted skill, runtime binding, version, applicability, authority and goal. It cannot be satisfied by `"CONVERSATION"`, so the neutral route would fail today for every relationship. The WC-232 reading is confirmed.

### 2.4 Not found, not assumed
- No admitted multi-skill mandate or conversation-level binding. The mandate carries exactly one skill (`OperationalMandateResolver.cs:445-500`). Held skills are a kill switch.
- The governed `ROUTE` classifier (PR `conversation_layer/router.py`, `layer.py`) has no production caller outside its own package (grep). `IConversationSkillRouter` has one implementation, the deterministic default. So the "replaces it behind the same seam" step is designed but not wired.
- I did not find an ADR sentence that forbids or mandates resolving the skill before the planner. The only design statements are WC213 and ADR-070 (the resolver) and the `wiring.py` and ADR-074 text that the pin is the admission anchor. Nothing in WC-229/230/231 introduced a conversation-level binding (keyword search only, not a line-by-line read of the three specs).

## 3. Step 2: ruling on S05

### 3.1 Demonstrated gap (precise)
The neutral contribution route skips the ratified resolver. Consequence: every neutral contribution is refused (`NoAcceptedSkill`/`NoRuntimeBinding`) or, when a context key happens to equal a skill id, treated as an owner skill choice. WhatsApp and legacy web already have server-validated entry. Separately, the resolver's `IConversationSkillRouter` default picks "last spoken, else first pinned", and the governed classifier is not wired.

### 3.2 Option A (recommended, admissible minimal integration)
- **Owner:** BP (`ChannelNeutralConversationController`, `ConversationService`). Web and WhatsApp stay adapters.
- **Contract:**
  1. After the existing stop, idempotency and context-version checks, the neutral route calls `ResolveChannelSkillAsync(tenantId, participantId, relationshipId, ct, idempotencyKey)`. It passes that result to `SendAsync`.
  2. `ContextHint.ContextKey` is an optional hint only. It is used as the skill id only if it is a member of the server-derived skill set. It never overrides the resolver and never defaults to `"CONVERSATION"`. `SubjectReference` is context, never permission.
  3. Resolution failure keeps the existing code `CONVERSATION_SKILL_SELECTION_REQUIRED` (409). The client falls back to the legacy composer path or one business-language clarification. There is no skill menu as the target.
  4. The skill id used is persisted on the message as today, so replay reuses it. The routing reason is recorded in existing evidence.
  5. The rest of the chain is unchanged: CE decision, then `ResolveAsync` mandate, then reservation, then gateway, then PR loop.
- **No change to:** mandate resolver, CE, reservation, lineage, storage, PR loop, WBE, prompts, any policy. No new route, schema or engine. No frontend routing. No arbitrary default: the choice is the delivered, Founder-switch-governed seam and is evidenced.
- **Rollback:** a one-line neutral-route revert, plus the existing Founder switch `dma_conversation_layer_enabled` off, which restores `SELECTION_REQUIRED` for multi-skill relationships. The legacy route stays until parity.

### 3.3 Option B (Founder D15 decision, only if a gate in 3.4 fails)
Wire the governed `ROUTE` classification (PR `ConversationRouter`) behind `IConversationSkillRouter`, or define a conversation-scoped mandate. Both touch reasoning/mandate/policy and require a Founder decision under D15. I do not recommend them now.

### 3.4 Conditions (verify before the slice ships; these decide A or B)
- **G1 anchor behaviour.** With several pinned skills and the Founder switch on, the default router takes last-spoken else first-pinned. I judge that acceptable only because the planner reasons over all admitted skills and the pin is the mandate anchor. This must be proven with the positive multi-capability fixture: an owner intent for a non-anchor skill reaches the real loop, never the fallback, and any step outside the anchor's authority is refused or proposed under that skill's own authority.
  I could not verify whether a non-anchor capability can be proposed or executed under an anchor-skill mandate. `skill_eligible` has no production caller. If the fixture shows the anchor wrongly limits or widens authority, this is Option B.
- **G2 loop-turn dependence.** Multi-capability planning needs the loop switch and a reservation (`HttpConversationExecutionGateway.cs:586-621`). Without them the turn is the pinned skill's single-skill interpretation. Where the loop is off for a professional type, S05 must return the existing `SELECTION_REQUIRED` and not claim intent-first.
- The Founder switch `dma_conversation_layer_enabled` is an existing operational switch, off by default. Turning it on for Demo is a Founder switch action, not a D15 decision.

## 4. Step 3: API05 and API07

### API05 trial/hire lineage projection: ADAPT, MINIMAL read adapter
- **Owner:** BP. State owner is `ITrialHireLinkStore` (`TrialEndHirePorts.cs:106-124`: `TrialHireLink{HireRelationshipId, TrialId, TrialRelationshipId, LinkKind, LinkedAt}`, one row per hire, written once by `TrialHireLinkService.cs:163-215`). Facts, previews and lessons are linked by reference (`:215-315`). Payment and plan confirmation stay separate (`HireGoalConfirmationService.cs`).
- **Evidence for the gap:** the store's consumers are internal services (`HireGoalConfirmationService.cs:187,218`, `TrialRetentionService.cs:125`, `EmploymentRelationshipsController.cs:1145-1147` uses `IsTrialHireAsync` as a boolean). `TrialEndHireController.cs:66` exposes `trial-story`. I did not find a route that returns the link or carried-over references to the hire workspace, and `StorePreviewSource` selects only PREVIEW/PLAN components (`:48-66`). I did not read every controller, so the absence of a read route is "not found", not proven.
- **Rule:** reuse the existing link and the existing read routes. A MINIMAL read-only BP projection (link kind and date, carried references with provenance) is admissible only if the exact missing field is evidenced in S04. No new table, no lineage or storage change, no blanket copy, no ID merge. PUZZLE, PROFILE and timeline continuity: render `unavailable` and ask for professional refresh through the supported path. Any storage or carry-over scope change is a Founder decision (D15).

### API07 artifact and asset access: REUSE artifacts, BLOCKED for assets
- **Reuse:** `RealWorkController.cs:34-123` (artifacts list and get, timeline, outcomes), `commandContext` (workspace, manifest, decision-space versions) and `decisions.Check(..., artifact.Digest)`. Artifact digest binding already exists. `ApprovalArtifactService.cs:356-377` canonicalises media as `{assetId, digest}`. The web proxy is `web/app/api/relationships/[relationshipId]/real-work/route.ts`.
- **Blocked:** a grep of `src` and `web/app/api` for an owner-facing asset route found none (AIR `media/` holds `assetId` internally; no BP or web read route). A media brief or `assetId` is not a displayable asset. Until BP admits an authorised, scope-checked, digest-bound asset read (owner BP, with AIR as producer), S07 and the creative panel show "preview unavailable" and never a fabricated URL. Adding that read is MINIMAL only if it creates no storage or media-rights change. Media rights go to CA-1.

## 5. Exact contract text for WC-232

**S05 (replace the BLOCKED disposition):**
> S05 submits natural owner text and an optional versioned subject reference through the existing neutral contributions route. The Business Platform resolves the skill id server-side through `ConversationService.ResolveChannelSkillAsync` (WC213-R060), as WhatsApp does today, from the relationship's accepted, ready skills. `ContextHint.ContextKey` is used only if it is a member of that server-derived set and is never defaulted to `CONVERSATION`. No frontend routing, no arbitrary default skill, no change to mandate, CE, reservation, lineage, storage or reasoning. On `CONVERSATION_SKILL_SELECTION_REQUIRED` the composer uses the legacy path or one business-language clarification. The slice ships behind a flag and the legacy route stays until parity. Evidence chain: canonical message, CE decision, admitted mandate, reservation, PR turn record, response. Gates G1 and G2 (EA-1 section 3.4) must pass; if either fails, stop and request a Founder D15 decision for Option B.

**R005:** "S05 intent-first contribution through the admitted server-side channel skill resolution only; the UI never names or invents a skill; legacy route kept until parity; claim of intent-first is limited to relationships where the loop turn runs."

**S07 (contextual part):** "Tile selection sends a versioned subject reference as context only. It never sets the skill id and never grants permission. Asset previews render only from an authorised BP asset read; until one is admitted the tile shows 'preview unavailable'."

**S14 (neutral part):** "Neutral and WhatsApp contributions share one resolution path (`ResolveChannelSkillAsync`). WhatsApp keeps its portal fallback for `SELECTION_REQUIRED`. Subject binding is exact and stale or foreign targets are refused. No parallel processing in the channel adapter."

**Acceptance additions:** neutral route with one pinned skill (resolved, accepted); several pinned skills with the switch on (anchor evidenced, non-anchor intent reaches the real loop, not the fallback); switch off (`SELECTION_REQUIRED`, no work started); context key equal to a foreign skill id (ignored or refused); replay with the same key reuses the original skill; stopped, stale, held and no-reservation negatives; no `CONVERSATION` skill ever reaches the mandate resolver.

## 6. Residual Founder decisions
- **None required for Option A** if G1 and G2 pass. Enabling `dma_conversation_layer_enabled` for Demo is an existing Founder switch action.
- **Required (D15) only if** G1 fails (anchor authority issue), or a governed `ROUTE` classifier or conversation-scoped mandate is wanted, or API05 needs new storage or carry-over scope.
- **Implementation authorisation** remains separate. No `src/` or `web/` file may be touched until the Founder grants it.

## 7. What I could not verify
- Whether the loop and the flag are active on Demo (source presence only).
- Whether kill-switch-held skills are excluded from `ConversationSkillCatalogue.ListAsync` (the build pack says so; I did not read the filter).
- Whether a non-anchor capability proposal is authorised or executable under the anchor mandate (G1).
- Absence of an API05 read route and of an asset read route is "not found by grep and spot reads", not exhaustive.
- WC-229/230/231 specs were keyword-searched, not read line by line. No tests were run.
