# WC-232 S05: existing authority controls remain effective beside per-skill authority (capture)

Verdict: no new authority architecture is needed; no DEMONSTRATED gap. Python run (Docker runner): `test_wc232_authority_controls.py` + `test_wc232_multi_capability_reasoning.py` = 29 passed; ruff format/check clean. .NET not run (lead runs it once); BP tests below are existing and cited, not re-run.

Per-skill authority (`skill_authority.py`, `SkillAuthorityReader.cs`) only ADDS a refusal (`SKILL_INELIGIBLE` / `NOT_AUTHORIZED`) in front of the controls below; it never grants beyond them. A granted non-anchor capability is then subject to every one of them (test column "added" = `test_wc232_authority_controls.py`).

## (a) Operation-level authority

| Control | Where | Test | Result |
|---|---|---|---|
| Capability must be declared; action must be in the capability's actions (`CAPABILITY_NOT_DECLARED`) | `planner_declaration.py`, `trial_planner.py` gate | existing `test_wc225_denials.py::test_an_action_a_capability_is_not_granted_is_refused`, `::test_the_model_cannot_widen_the_decision_space_with_a_capability_the_declaration_does_not_hold`; added `::test_a_granted_non_anchor_skill_cannot_act_outside_its_declared_operation_or_authorise_itself[undeclared-action, undeclared-capability]` (non-anchor, real EmployedLoopRuntime) | PASS |
| Proposal shape: model cannot put approval/verdict into its proposal (`PROPOSAL_SHAPE`) | proposal validator in the loop | existing `test_wc225_denials.py::test_the_model_cannot_authorise_itself_by_putting_authority_into_its_proposal`; added `...[model-authorises-itself]` (non-anchor) | PASS |
| Mandate exclusions (`UNDECLARED_ACTION`) and the skill's own exclusions | `skill_authority.py:50-59` (anchor exclusions passed from the mandate), `engagement_policy.py:221-224`; BP `OperationalMandateResolver.cs:679,968`, `SkillAuthorityReader.cs:38` | existing `test_wc232_multi_capability_reasoning.py::test_an_action_the_skills_exclusions_name_is_refused`; added `test_the_mandates_exclusions_still_bind_a_non_anchor_capability_even_when_its_own_skill_excludes_nothing` | PASS |
| Execution is PROPOSE only; only a declared proposing capability runs | `proposal_executor.py:68-70` | existing `test_wc225_denials.py::test_the_executor_refuses_anything_that_is_not_a_declared_proposing_capability`; added `test_the_executor_runs_a_non_anchor_capability_only_to_propose_never_to_observe_or_wait` | PASS |
| Eligibility vocabulary (`SKILL_INELIGIBLE`, `TOOL_NOT_DECLARED`, NOT_ADMITTED, HELD, NOT_AUTHORIZED) | `engagement_policy.py:219-225`, `discovery.py:60-90` | existing `test_wc225_discovery.py`, `test_wc225_engagement_policy.py::test_the_employed_capability_must_have_declared_tools_and_an_eligible_skill_and_need_not_be_trial_safe` | PASS (existing) |
| Adapter gateway: stop barrier, admitted binding/digests before any call | `adapter_gateway.py:149-167` (`execute`), `adapter_call.py:62-86,118-122` | existing `test_skill_runtime.py`, `test_wc225_stop_during_workflow.py::test_a_barrier_set_before_the_turn_stops_the_first_step_before_anything_is_asked_or_run` | PASS (existing) |

Honest limit (unchanged from gap-handoff-s05): `adapter_gateway.execute` and `AdapterCall.run` still do not compare capability to the mandate; the per-skill check sits in the planner eligibility hook (before dispatch) and `proposal_executor` is reachable only after it. Execution stays PROPOSE-only, so this is containment by design, not a demonstrated bypass.

## (b) Consequential actions

| Control | Where | Test | Result |
|---|---|---|---|
| Registered artifact needs the owner's decision; runtime writes no approval/digest | `proposal_executor.py:1-12`, `proposal_applier.py` | existing `test_wc225_denials.py::test_the_executor_only_registers_proposals_for_the_owners_decision_and_never_executes`; added `test_a_non_anchor_result_is_only_registered_for_the_owners_decision_and_nothing_is_executed` | PASS |
| Forged approval/digest/approval-evidence refused; dormant/unknown kinds refused | `ProposalApplier` (`DMA_PROPOSAL_DIGEST_FORBIDDEN`, `KIND_NOT_ENABLED`, `DMA_PROPOSAL_KIND_UNKNOWN`) | existing `test_wc225_denials.py::test_approval_cannot_be_claimed_or_bypassed_through_a_proposal`; added `test_a_non_anchor_result_that_claims_approval_or_a_digest_is_refused_and_registers_nothing`, `test_a_non_anchor_result_cannot_register_a_dormant_or_unknown_consequential_kind` | PASS |
| Digest-bound owner decision, exact scope, stale rejection | BP `Services/RealWork/ApprovalArtifactService.cs:161-226,308,338,351` (`decisions.Check(artifactId, digest)`, `MayDecide`); `Controllers/RealWorkController.cs` | existing BP `Messaging/MessagingExecutorTests.cs::OnlyTheExactApprovedTextIsSentAnEditIsANewDigestAndANewCheck`, `::OnlyTheExactApprovedTemplateAndVariableValuesAreSent`, `::AnItemWithoutBothOwnerActsOrWithoutAnApprovalIsRefused`; `MessagingBranchTests.cs` (DigestMismatch); `RealWorkControllerTests.cs::AnArtifactNoAutonomousTurnProducedIsApprovedAsBefore` | NOT RUN here (BP, existing) |
| Constitutional Engine evidence before conversation work; per-operation engine decision before any client call | BP `ConversationService.cs:273` (`EVIDENCE_MISSING`), `OperationalMandateResolver.cs:212-214`, `ConversationInferenceEvidence.cs:57` (ValidateAction); executors | existing `MessagingExecutorTests.cs::EveryOneOfTheSevenOperationsReachesAClientOnlyWithTheEngineDecisionOfItsOwnOperation`, `::WithoutAnEngineDecisionNoClientIsCalledNeitherForAPlainPassNorForADeniedDecision` | NOT RUN here (BP, existing) |
| Spend/reservation within the turn allowance | `employed_spend.py:73-84` (`CapReached`) | existing `test_wc225_fault_injection.py::test_fault_4_a_spend_port_that_answers_cap_reached_is_budget_spent_and_the_costed_step_never_runs`; `test_wc225_pr_f_clients.py::test_the_estimate_is_the_credit_guard_of_the_employed_spend_port` | PASS (existing) |

The consequential decision is not per skill and is not changed: the Constitutional decision ref still belongs to the anchor, and execution of any approved artifact goes through the delivered real-work path (CE REAL_WORK_EXECUTE_STEP), which does not read `skillAuthority`.

## (c) Stop fence and held-skill switch

| Control | Where | Test | Result |
|---|---|---|---|
| Emergency stop beats everything, checked before the model and between steps | `trial_planner.py:392-408` (`StopChecks`), `employed_runtime.py:213-247` | existing `test_wc225_stop_fence.py`, `test_wc225_stop_revocation_active_turn.py::test_an_emergency_stop_between_steps_dispatches_executes_and_verifies_nothing_more`; added `test_an_emergency_stop_before_the_turn_stops_a_granted_non_anchor_capability` | PASS |
| Held skill: StopChecks asks about EVERY skill of the declaration, so a held non-anchor (or any) skill stops the whole turn (`KILL_SWITCH`); stale/unreadable list holds all | `trial_planner.py:405`, `employed_runtime.py:176-210,237-248` | existing `test_wc225_stop_revocation_active_turn.py::test_a_held_list_older_than_its_age_is_refused_and_holds_everything`, `test_wc225_discovery.py::test_a_held_skill_is_held_and_a_switch_that_cannot_answer_holds_too`; added `test_a_held_skill_stops_the_whole_turn_so_a_granted_non_anchor_skill_is_not_a_way_round_it[SECOND,THIRD,ANCHOR]`, `test_a_stale_held_list_holds_every_skill_including_a_granted_non_anchor_one` | PASS |
| BP side: held list in the envelope, unreadable store = unavailable, never empty | `HttpConversationExecutionGateway` | existing `Wc225F/Wc225HeldSkillsTests.cs` (`AHeldSkillIsListedAndAFreeOneIsNot`, `AReadFailureIsUnavailableAndNeverAnEmptyList`), `Conversation/HttpConversationExecutionGatewayTests.cs::TheEnvelopeCarriesHeldSkillsOrTheUnavailableMarkerOnlyForALoopTurn`, `ConversationWhatsAppFitness/Wc232S05MultiSkillDemonstrationTests.cs::AStoppedRelationshipReachesNeitherTheRouterNorTheMandate` | NOT RUN here (BP, existing) |

Not asserted (declared): a stop landing BETWEEN two steps with a non-anchor capability. A PROPOSE step ends the turn, and the synthetic declaration has no non-anchor OBSERVE capability, so the between-step case is covered by the existing generic tests above (the fence is capability-agnostic: `StopChecks` runs before every step).

## Gap assessment
No DEMONSTRATED fundamental gap. Residual (documented earlier, not a bypass): no per-constitutional-action mapping per capability; gateway/adapter do not themselves compare mandate vs capability.

Binding of register rows: `validation/evidence/wc232/registers/binding-S05.csv` (authority-control rows only; bind-c owns group C).
