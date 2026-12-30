# WC-232 gap resolution: S14 handoff redemption and S05 qualification (capture)

Written, not run. Tests are listed with the exact commands at the end.

## Part A: S14 handoff redemption (RESOLVED by reuse; no new endpoint)

The earlier capture (wp3b.md gap 1) was wrong: a redemption route exists. Trace:

- Mint: `WorkbenchWhatsAppResponder` / `WorkbenchHandoffService.UrlFor` -> `{base}/relationships/{id}?handoff={opaque single-use ref}`.
- Redeem: page `web/app/(application)/relationships/[relationshipId]/page.tsx` -> `HandoffEntry` -> `sendWorkbenchCommand('/handoffs/consume')` -> same-origin catch-all proxy `web/app/api/relationships/[relationshipId]/workbench/[[...path]]/route.ts` -> BP `POST .../workbench/handoffs/consume` (`WorkbenchController.cs:342`, `WorkbenchCommandService.ConsumeHandoffAsync`).
- Answer: 200 `{schemaVersion, purpose, contextRef}`; otherwise 404 `WORKBENCH_REQUEST_INVALID` with one message for expired, already used, wrong participant and wrong relationship (deliberately not distinguished). Token is removed from the address after the single attempt.

Adaptation (presentation only): `decisionFromRedemption` in `web/lib/experience/channels/handoff.ts` maps the answer to the existing `HandoffDecision` (200 OPEN; 404/400/403 FOREIGN so nothing leaks, with recovery link; 401 SIGNED_OUT; anything else null = the old truthful message). `HandoffEntry` renders `HandoffSurface` when given `handoffCopy` (page passes it). `HANDOFF_REDEMPTION_ROUTE_AVAILABLE` is now `true` (truly wired).

Not claimed: STALE and SUPERSEDED cannot be told apart from the uniform 404, and the link carries no subject version, so those two decisions stay unreachable from redemption (they remain valid for callers that hold a server version). This is a design property (non-enumeration), not a limitation needing escalation. Subject-exact links still depend on `contextRef` (wp3b gap 3). No draft sync is claimed.

## Part B: S05 demonstration and gate G1

### What is demonstrated (tests)

- .NET `Wc232S05MultiSkillDemonstrationTests`: a neutral contribution naming no skill, three accepted skills, router enabled -> one server-resolved pin reaches the mandate resolver and the execution gateway (`LastMandate.SkillId`) and is stored; replay reuses the original skill; out-of-set choice, stopped and foreign callers start nothing and never reach router or mandate. The admitted set the kill switch asks about is the admission `skillManifest` (all skills plus the pin).
- Python `test_wc232_multi_capability_reasoning.py`: with a scripted model and an admitted set of three skills (read through `admitted_from_descriptor`), the real `TurnPlanner`/loop selects a NON-anchor capability (`gate.source == MODEL`, no refusals) and executes it; if the admission lists only the anchor, the same proposal is refused `SKILL_INELIGIBLE` and never executed.

### G1 verdict (original): FAILED on authority binding; now RESOLVED, see disposition below

Question: can a non-anchor capability be authorised under the anchor mandate? It can RUN, but no runtime check authorises it.

Evidence:
1. The mandate is per skill: `OperationalMandateV1` (`src/professional-runtime/routers/conversation_models.py:125-126, 141`) carries one `skill_id/skill_version`, the input/output schema digests, `permitted_actions` and `exclusions` of that skill; BP resolves it per skill (`OperationalMandateResolver.cs:391-468, 560-581`, `ResolveAsync(skillId)`).
2. The conversation layer pins exactly one skill per turn (`ConversationService.ResolveChannelSkillAsync`, `ConversationService.cs:741`; default router `ConversationSkillRouting.cs:36-52` is deterministic: last-spoken, else first pinned; no reasoning).
3. Eligibility for the reasoner is the whole descriptor set: `wiring.py:42-55` (`admitted_from_descriptor` returns every listed skill plus the pin), `discovery.py:56-90`, `employed_runtime.py:817-826, 855`.
4. Execution: `adapter_call.py:62-86` builds the envelope with `capability.skill_id` (non-anchor) but the anchor mandate's `ce_decision_ref`, evidence ref, digests and mode; `AdapterCall.run` (`:118-122`) and `adapter_gateway.execute` (`adapter_gateway.py:149-167`) compare nothing to the mandate. The adapter only checks the skill is in its own descriptor (`src/agent-adapters/runtime_contract/adapter.py:438`).
5. `proposal_executor.py:68-70` checks only that the capability declares the action, not that the mandate permits it. Nothing compares `capability.skill_id` or `capability.actions` to `mandate.skill_id`, `permitted_actions` or `exclusions`.

Impact: a capability of skill B is invoked on authority minted for skill A (constitutional decision, schema digests, permitted actions and exclusions describe A). Containment that does exist: execution is PROPOSE only (registered artifacts need the owner's decision), per-skill kill switch (`discover` HELD), the skill must be in the signed admission, and BP's governed proposal/approval path. So nothing is silently executed to the outside world, but authority for B is asserted, not verified. Test `test_g1_a_non_anchor_capability_runs_under_the_anchor_mandate_with_no_per_skill_authority_check` pins this behaviour and must change when fixed.

### G1 disposition: RESOLVED by reuse (Founder-authorised narrow correction; no new mandate, no per-skill CE decision)

Findings above stand as the pre-correction evidence (items 1-5). The correction does NOT mint per-skill mandates: the authority facts per skill already exist in BP and the refusal vocabulary and hook already exist in the runtime.

Mechanism:
1. BP (`Services/Context/SkillAuthorityReader.cs`, wired in `HttpConversationExecutionGateway` next to `heldSkills`, loop turns only, DI in `Wc213BRegistration`): projects `skillAuthority` into the dispatch envelope, one statement per accepted skill of the admission manifest: `{skillId, skillVersion, authorityState, permittedActions, exclusions}`. `authorityState` is the accepted `RelationshipSkillConfiguration.AuthorityState` (GRANTED/CONSTRAINED) only when the resolver's own conditions hold (APPLICABLE, goal-bound, runtime binding at that version), else NOT_GRANTED; `permittedActions` is the skill's own `constitutionalActions` from the admission manifest (the same source `OperationalMandateResolver` uses); `exclusions` is the mandate's constant `UNDECLARED_ACTION`. Unreadable store: field absent (null). No decision, mandate, storage or lineage change; the CE decision ref still belongs to the anchor.
2. Runtime: `routers/conversation_models.py` accepts optional `skillAuthority` (omitted from canonical form when absent). `intelligence/skill_authority.py` `SkillAuthority.permits(capability)`: anchor skill -> True (judged by the mandate, unchanged); another skill -> true only if stated GRANTED/CONSTRAINED, with a non-empty permitted set, and no exclusion names the capability's operation or planner action; absent/malformed data -> refused (fail closed). It is passed as the existing `skill_eligible` hook (previously no production caller) to `build_employed_planner` and to the eligibility policy, and to `discover(authorized=...)` (new reason `NOT_AUTHORIZED`), only on the employed path. The refusal is the existing typed `SKILL_INELIGIBLE`; the capability is not offered to the reasoner, and a proposal naming it is refused, nothing dispatched, and the planner recovers with another capability in the same turn.
3. The planner stays free: no skill workflow, no customer skill selection, anchor path unchanged.

Limits (honest): a skill's `constitutionalActions` are skill-specific governed names with no declared mapping to planner actions/capabilities, so authority is enforced per skill (state + a non-empty permitted set) and per exclusion, not per individual constitutional action; execution remains PROPOSE-only. A finer capability-to-constitutional-action binding would need an admission-contract extension and is not built or claimed. Not run: .NET tests `Wc232SkillAuthorityProjectionTests` (written only).

Evidence (Python, run): `tests/professional-runtime/test_wc232_multi_capability_reasoning.py` (12 passed): positive (non-anchor GRANTED and CONSTRAINED skills selected and executed; two skills coordinated in one turn), negative (NOT_GRANTED, empty permitted set, skill not stated, data absent, data malformed, excluded operation -> `SKILL_INELIGIBLE`, never executed, planner recovers with the anchor capability), discovery `NOT_AUTHORIZED`, anchor unchanged. The previously pinned G1 test was replaced by these.

(Superseded) Recommended resolution before the correction: BP resolves a mandate per skill for the whole accepted set and passes the set (or a per-skill mandate list) in the dispatch envelope; the runtime then refuses, in `ProposalExecutor.execute`/`AdapterCall.run`, any capability whose skill has no mandate or whose action is outside that skill's `permitted_actions`/`exclusions`. A lighter form of it was adopted (statements, not mandates).

## Commands for the lead (one batch, Docker runners only)

- .NET (add): `FullyQualifiedName~Wc232SkillAuthorityProjectionTests|FullyQualifiedName~Wc225HeldSkillsTests|FullyQualifiedName~HttpConversationExecutionGatewayTests`.
- .NET: the repository's Docker dotnet runner filtered to `FullyQualifiedName~Wc232S05MultiSkillDemonstrationTests|FullyQualifiedName~Wc213ConversationRoutingTests|FullyQualifiedName~ChannelNeutralConversationControllerTests` (tests/business-platform.Tests).
- Python (professional-runtime runner, own pytest invocation): `pytest tests/professional-runtime/test_wc232_multi_capability_reasoning.py tests/professional-runtime/test_wc225_loop_employed.py`
- Web (jest runner): `web/components/customer-workbench/HandoffEntry.test.tsx web/components/experience/channels/HandoffSurface.test.tsx`
- Unverified until run: `REVIEW_DRAFT` (operation READ with action PROPOSE) must pass declaration validation; the controller's non-Accepted result types for stopped/foreign callers are asserted only as "not Accepted".
