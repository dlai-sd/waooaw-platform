# WC-214 - Constitutional Engine Hardening CE-1, CE-2, CE-3 And The Publish Evidence Guard

**DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED.** Slice S0, companion of WC-212 (Founder instruction, 2026-12-10: "S0 shall contain Graph version move and Constitutional Engine hardening contracts"). Requirement identifiers were `CEH-` in the reviewed draft and are now `WC214-RNNN`.

## Record Control

| Field | Value |
|---|---|
| Office | Platform IT Expert (Office 10, INST-010), authoring, 2026-12-10 |
| Status | DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED |
| Implementing office | Platform IT Expert, only after current-session Founder authorization. A Constitutional Engine change needs the CE owner's named review before merge, requested by the Founder |
| Upstream | `dma-mesh-ea-decisions-2026-12-10.md` section 4.5 (CE-1, CE-2, CE-3) and conditions C1 to C12 (4.3); `dma-group-f-approvals-build-pack.md` section 2a (GF-R021, GF-R022, GF-R025); ADR-061 (CE-3); REQ-12 |
| Roadmap | Mesh build sequence items 13 and 14 name CE-1 and CE-2 before any live publishing and CE-3 before reportable-class code on Demo. `ROADMAP.md` is not edited by this draft |
| **Binding sentence** | **CE-2 must land before `PublishSandboxOnly` is lifted.** "Land" means: merged, deployed to the environment, its flag on there, WC214-R005 to WC214-R012 green at the recorded head, and the sandbox-lift canary (WC214-R020) passing. This contract does not lift the limit; lifting it is the Founder's act (FD-24, FA-3) |

## Authority And Scope

### What the code does today (read 2026-12-10)

| # | Finding | Where |
|---|---|---|
| 1 | The evaluator allows a decision (`EMPLOYMENT_ACCEPT_ARTIFACT_VERSION`, `EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY`) that names an artifact id and a 64-hex digest. It never reads `ApprovalType`, `DcmCategory` or an actor | `src/constitutional-engine/Evaluators/ArtifactBindingEvaluator.cs` |
| 2 | An execute step (`REAL_WORK_EXECUTE_STEP`) is allowed when the artifact is `LOCKED` and two evidence ids are distinct non-empty GUIDs. Nothing looks them up. The evaluator is stateless and has no database access, so "genuine evidence" is not checked | same file; `RelationshipAdmissionEvaluator.cs` is the pattern for CE-1 (checks `CustomerExplicit` and `DeterministicRequired`) |
| 3 | `ValidateActionRequest` has no actor or evidence field. `ApprovalType` and `DcmCategory` are proto fields; everything else rides in `action_parameters`. The proto needs **no change** for this contract | `src/constitutional-engine/Protos/constitutional_service.proto` |
| 4 | Evidence rows already hold what CE-2 must check: tenant, contract (relationship), action type, state (`APPROVED`, written by the gateway), `ProposedContent` (the JSON the Business Platform sent, with `artifactId`, `artifactDigest`, `actorId`), `DecisionSpaceVersion`, `CreatedAt`. **No migration is needed** | `Data/Entities/EvidenceRecord.cs`, `RelationshipConstitutionalGateway.cs` |
| 5 | The Business Platform already sends `CustomerExplicit`, `DeterministicRequired` and `actorId` for the two decision actions, and `RealWorkDecisionService` is the only caller of those action types. CE-1 is therefore compatible with today's callers | `RelationshipConstitutionalGateway.cs`, `RealWorkDecisionService.cs` |
| 6 | **`REAL_WORK_EXECUTE_STEP` has no caller anywhere in `src/`.** CE-2 is currently unreachable, and `AgentOperationService` never calls `RealWorkDecisionService.Check` | repository search |
| 7 | `RealWorkDecisionService.Check` has no expiry and the approval record carries no Decision Space version; the window needs settings from pack F (`dma_approval_window_hours`, FD-4: 24 hours posts and replies, 72 hours briefs and calendars) | `RealWorkDecisionService.cs` |
| 8 | `AgentOperationService.ApproveAsync` sets state `APPROVED` and `ApprovedVersionNo`; it creates no artifact and no evidence and has no expiry. `PublishAsync` checks, in order: stopped, `NOT_APPROVED` version, `PublishAuthority`, gate, connection, `PublishSandboxOnly`, then calls `connections.PublishAsync`. `SetPublishAuthorityAsync` writes a boolean and no evidence. `SaveSettingsAsync` can set `PublishSandboxOnly` false with no precondition | `Services/AgentOperation/AgentOperationService.cs` |
| 9 | Every other evaluator allows the new action types (C-041 is scoped to `MCP_TOOL_CALL`). Proven by WC214-R012 against the full registry | `C041ToolAuthorizationEvaluator.cs` |
| 10 | `CSAM_DETECTED` does not exist in `src/`. `RecordEvidence` accepts any free-text action type, so CE-3 is validation plus a halt, not a new enum | ADR-061 context section; `ConstitutionalEngineService.cs` |

### Behaviour authorized

**CE-1 (decision actions).** When enabled, the two decision actions are denied unless `ApprovalType = CustomerExplicit`, `DcmCategory = DeterministicRequired` and `action_parameters.actorId` is a non-empty GUID.

**CE-2 (execution).** When enabled, `REAL_WORK_EXECUTE_STEP` is allowed only if both evidence ids are found in the CE evidence store for the request's tenant, belong to the request's contract, have the right action types
(`EMPLOYMENT_ACCEPT_ARTIFACT_VERSION` for approval, `EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY` for scope) and state `APPROVED`, record the same `artifactId` and `artifactDigest` as the step, the scope record's Decision Space version equals
the request's `decision_space_version` (read by the Business Platform on the server, C4; the CE has no independent source for the current version, a stated limit), and both records are inside the approval window
(`action_parameters.approvalWindowHours`, whole number from 1 to 72; the CE refuses anything outside that range or missing; the age is measured from the CE's own `CreatedAt`, never from a Business Platform timestamp). Deny reasons: `EVIDENCE_NOT_FOUND`
(unknown or other tenant, not disclosing which), `EVIDENCE_CONTRACT_MISMATCH`, `EVIDENCE_ACTION_TYPE_MISMATCH`, `EVIDENCE_STATE_INVALID`, `ARTIFACT_BINDING_MISMATCH`, `SCOPE_CONFIRMATION_STALE`, `APPROVAL_EXPIRED`,
`SCOPE_CONFIRMATION_EXPIRED`, `APPROVAL_WINDOW_INVALID`, `EVIDENCE_UNAVAILABLE` (lookup failure: **fail closed**).

**CE-3 (`CSAM_DETECTED`).** `RecordEvidence` accepts action type `CSAM_DETECTED` only as state `EXECUTED` with a constitutional basis that contains `C-061` and executed content limited to the keys `verdictId` (GUID), `scannerRuleSetVersion` (up to 64 characters),
`promptDigest` and `assetDigest` (64 hex, asset optional) and `verdictClass` (`REPORTABLE`), at most 2 KB. Anything else is `INVALID_ARGUMENT` with nothing stored. A valid event, in one unit of work, writes the evidence row, the audit-sink record and the per-relationship dispatch stop through the
existing stop mechanism that `TriggerEmergencyStop` uses (`constitutional.employment_dispatch_stops`). The CE stores no media, forwards nothing and reports nothing externally. **The Constitutional Blocker file and GitHub issue, and any report to an authority,
remain the designated officer's and the Founder's manual procedure** (EA decisions record section 6, L-1 to L-4); this contract writes none and automates none.

**Publish evidence guard (Business Platform, condition C7 and C8).** When enabled, `AgentOperationService.PublishAsync` resolves the approved artifact link, calls `RealWorkDecisionService.Check` for the exact digest, then the CE `REAL_WORK_EXECUTE_STEP` with both evidence ids and the approval window, all before
`connections.PublishAsync`; any refusal publishes nothing and keeps the existing guards. `SetPublishAuthorityAsync` records grant and revoke as CE evidence and fails closed. `SaveSettingsAsync` refuses to set `PublishSandboxOnly` to false unless the guard is enabled and a canary call proves the CE
verifies evidence. The artifact and `APPROVAL` creation at approval time, the scope act, the approval window setting and `SCOPE_TARGET_CHANGED` stay in pack F (GF-R014 to GF-R020, GF-R023, GF-R024); this contract defines two ports they implement (`IApprovedArtifactLinks`, `IApprovalWindows`) and refuses publication when
the guard is on and a port has no answer. The execute step is sent with `DcmCategory = DeterministicRequired` and `ApprovalType = CalendarAuthorized` (assumption A1: `CustomerExplicit` is reserved for the human acts, C3); CE-1 does not constrain the execute step.

### Backward compatibility and flags (settings policy S1, S5, S6)

- All three flags are closed `feature_settings` keys, **default off**, UAT and Production stay `{}` (S5); Demo values need the Founder's authorization in a PR. `ce_artifact_binding_strict_decisions` (CE-1), `ce_artifact_binding_verify_evidence` (CE-2), `real_work_publish_guard_enabled` (guard). CE-3 has no flag: it only accepts one more event type and is unreachable until pack E calls it.
- `EvaluationContext`, the proto and the gRPC surface are unchanged. `ArtifactBindingEvaluator` keeps its parameterless constructor (flags off, today's behaviour, existing tests compile and pass untouched) and gains a second constructor for DI marked `[ActivatorUtilitiesConstructor]`.
- `IRelationshipConstitutionalGateway` gains one **default interface member**, so existing fakes compile. `AgentOperationService` gains one optional last constructor parameter (`IPublishEvidenceGuard? guard = null`), so the existing construction sites compile.
- Evidence written before this change stays verifiable: the lookup reads the JSON the gateway already writes.
- No database migration, no new table, no new Azure resource.

### Files to change (after authorization; none changed by this draft)

| # | File | Change |
|---|---|---|
| 1 | `src/constitutional-engine/Evaluators/ArtifactBindingEvaluator.cs` | Options (`StrictDecisions`, `VerifyEvidence`), `TimeProvider`, `IEvidenceLookup`; CE-1 and CE-2 logic and reasons; keep the parameterless constructor |
| 2 | `src/constitutional-engine/Evaluators/IEvidenceLookup.cs` (new) and `src/constitutional-engine/Data/EfEvidenceLookup.cs` (new) | Read evidence by id inside a tenant-scoped transaction (`set_config('app.current_tenant_id', ...)`, skipped for non-relational test providers) |
| 3 | `src/constitutional-engine/Program.cs` | Bind the `ArtifactBinding` options, register the lookup; `TimeProvider.System` is already registered |
| 4 | `src/constitutional-engine/Services/ConstitutionalEngineService.cs` | CE-3: validation and halt branch in `RecordEvidence` for `CSAM_DETECTED`, reusing the stop code path of `TriggerEmergencyStop` and `WriteAuditSinkRecordAsync` |
| 5 | `src/business-platform/Services/RelationshipConstitutionalGateway.cs` | Default interface member `ValidateExecuteStepAsync` and its implementation (ValidateAction only; records nothing) |
| 6 | `src/business-platform/Services/RealWork/PublishEvidenceGuard.cs` (new) | `IPublishEvidenceGuard`, `IApprovedArtifactLinks`, `IApprovalWindows`; order: link, `Check`, CE execute step |
| 7 | `src/business-platform/Services/AgentOperation/AgentOperationService.cs` | `PublishAsync` (guard before the provider call, after the existing guards), `SetPublishAuthorityAsync` (CE evidence, fail closed), `SaveSettingsAsync` (lift guard). **`ApproveAsync` is not changed here** (pack F GF-R015) |
| 8 | `src/business-platform/Program.cs` | Register the guard and the two ports (fail-closed defaults until pack F supplies them) |
| 9 | `scripts/goal006_deployment_inputs.py`, `infrastructure/terraform/phase2/modules/workload/feature-settings.tf`, `.../main.tf` (constitutional-engine and business-platform environment merges) | Three flags in the closed key list, the workload variable, and a `"constitutional-engine"` entry in `feature_settings_runtime` (S6) |
| 10 | Tests | See the index |

## Inputs

- The EA decisions record section 4 (read in full), group F section 2a, ADR-061, `knowledge/claims/C-061.md`, standards `PLATFORM-SETTINGS-AND-ACCESS-POLICY.md`.
- Founder authorization of this contract, of each Demo flag value in a settings PR, and a named CE owner review. CE-3 also needs the Founder's confirmation of the evidence-content whitelist (assumption A2).
- Docker runners: **CE** = `docker compose --profile test-dotnet run --rm test-runner-dotnet dotnet test tests/constitutional-engine.Tests/constitutional-engine.Tests.csproj --filter "FullyQualifiedName~<class>"`;
  **BP** = the same with `tests/business-platform.Tests/business-platform.Tests.csproj`; **PY** = `docker compose --profile test-python run --rm test-runner-python python -B -m pytest tests/pipeline/test_goal006_deployment_inputs.py -q`. No host tooling.
- CE tests use the in-memory EF provider already in the test project and a hand-written fake `TimeProvider`; Business Platform tests that need PostgreSQL use the pooled builder only (CI Validation Speed Policy V2).
- Pack F deliverables the guard consumes (GF-R014, GF-R015, GF-R017, GF-R023): until they exist, the guard flag stays off in every environment.

### Order of work

| Story | Content | Needs | Gate it satisfies |
|---|---|---|---|
| 1 | CE-1 and the three settings flags (WC214-R001 to R004, R013) | none | CE-1 before the Agent Operation approval is wired to the decision service on Demo |
| 2 | CE-2 (WC214-R005 to R012) | Story 1 | **CE-2 before `PublishSandboxOnly` is lifted** |
| 3 | CE-3 (WC214-R014, R015) | none (parallel with 1 and 2) | CE-3 before any reportable-class code runs on Demo (pack E) |
| 4 | Publish evidence guard (WC214-R016 to R020) | Story 2 deployed; pack F ports | C7 and C8; the canary that enforces the binding sentence |

### Rollout and rollback

1. Image order: Constitutional Engine first (flags off), then the Business Platform (guard flag off). Both are no-ops until a flag is on.
2. Demo only, each step a Founder-authorized settings PR and a Founder-started deployment: enable CE-1; run the existing employment and real-work tests plus a Demo employment walk; enable CE-2; enable the guard; run the canary; record the evidence. Only then may the Founder decide on `PublishSandboxOnly`.
3. UAT and Production stay `{}` until the Founder authorizes values (S5, S8).
4. **Rollback:** set the flag to false through the deployment path; the evaluator returns to today's behaviour. CE-3 evidence and stops are append-only and are **not** undone by rollback (C-027); a halted relationship is cleared only by the Founder or the designated officer.

## Canonical Requirement Index

| ID | Requirement | One test | Docker location |
|---|---|---|---|
| WC214-R001 | With CE-1 on, a decision action whose `ApprovalType` is Unspecified, Synthetic, CalendarAuthorized or PreAuthorized is denied; `CustomerExplicit` passes this check | `ADecisionNeedsCustomerExplicitApproval` (theory) in `tests/constitutional-engine.Tests/Evaluators/ArtifactBindingEvaluatorTests.cs` | CE, `ArtifactBindingEvaluatorTests` |
| WC214-R002 | With CE-1 on, a decision action whose `DcmCategory` is Unspecified or ConsistentSufficient is denied | `ADecisionNeedsDeterministicRequired` (theory), same file | CE, same |
| WC214-R003 | With CE-1 on, a decision action without `actorId`, with a non-GUID or an all-zero `actorId` is denied; with all three present it is allowed | `ADecisionNeedsAPresentActorId` (theory), same file | CE, same |
| WC214-R004 | With both CE flags off the evaluator behaves exactly as today: the existing `ArtifactBindingEvaluatorTests` pass unmodified and two random distinct GUIDs still allow an execute step | the existing test class, unchanged | CE, `ArtifactBindingEvaluatorTests` |
| WC214-R005 | With CE-2 on, an execute step is denied `EVIDENCE_NOT_FOUND` when either evidence id is unknown, or belongs to another tenant | `ExecutionIsDeniedForUnknownOrOtherTenantEvidence` in new `tests/constitutional-engine.Tests/Evaluators/ArtifactBindingEvidenceVerificationTests.cs` | CE, `ArtifactBindingEvidenceVerificationTests` |
| WC214-R006 | Evidence that belongs to another contract (relationship) is denied `EVIDENCE_CONTRACT_MISMATCH` | `ExecutionIsDeniedWhenEvidenceBelongsToAnotherContract`, same file | CE, same |
| WC214-R007 | Wrong action types (approval id pointing at a scope record, the two swapped, or an unrelated type) are denied `EVIDENCE_ACTION_TYPE_MISMATCH`; a record whose state is not `APPROVED` is denied `EVIDENCE_STATE_INVALID` | `ExecutionIsDeniedForWrongActionTypeOrState`, same file | CE, same |
| WC214-R008 | Evidence whose recorded `artifactId` or `artifactDigest` differs from the step's is denied `ARTIFACT_BINDING_MISMATCH` (one changed hex digit is enough) | `ExecutionIsDeniedWhenEvidenceNamesAnotherArtifactOrDigest`, same file | CE, same |
| WC214-R009 | A scope record whose Decision Space version differs from the request's is denied `SCOPE_CONFIRMATION_STALE` | `ExecutionIsDeniedForAStaleDecisionSpaceVersion`, same file | CE, same |
| WC214-R010 | With a fake clock, an approval or a scope record older than `approvalWindowHours` is denied `APPROVAL_EXPIRED` or `SCOPE_CONFIRMATION_EXPIRED`; a missing window, zero, or more than 72 is denied `APPROVAL_WINDOW_INVALID`; exactly at the window passes | `ExecutionHonoursTheBoundedApprovalWindow` (theory), same file | CE, same |
| WC214-R011 | A failing evidence lookup (exception or timeout) denies with `EVIDENCE_UNAVAILABLE`; the evaluator never allows on failure | `ALookupFailureFailsClosed`, same file | CE, same |
| WC214-R012 | End to end through the CE service with the full evaluator registry as in `Program.cs`: two records written by the real `RecordEvidence` with the exact JSON the Business Platform gateway sends, then `REAL_WORK_EXECUTE_STEP`, is allowed; a tampered digest is denied; no other evaluator denies the new action types | `AGenuineApprovedAndConfirmedPairIsAllowedEndToEnd` in `tests/constitutional-engine.Tests/Services/ArtifactBindingServiceTests.cs` (new) | CE, `ArtifactBindingServiceTests` |
| WC214-R013 | The three flags are closed `feature_settings` keys, booleans only, default off; an unknown or non-boolean value fails before Terraform; absent means off | `test_ce_hardening_flags_are_closed_boolean_and_default_off` | PY, `tests/pipeline/test_goal006_deployment_inputs.py` |
| WC214-R014 | A valid `CSAM_DETECTED` (basis contains `C-061`, state `EXECUTED`, whitelisted content) writes the evidence row, the audit-sink record and the relationship stop, and returns the evidence id | `AValidCsamDetectedEventRecordsEvidenceAndHaltsTheRelationship` in new `tests/constitutional-engine.Tests/Services/CsamDetectedEventTests.cs` | CE, `CsamDetectedEventTests` |
| WC214-R015 | A `CSAM_DETECTED` with an extra key, a missing `C-061` basis, a wrong state or content over 2 KB is `INVALID_ARGUMENT` and stores nothing and halts nothing | `AMalformedCsamDetectedEventIsRefusedAndStoresNothing` (theory), same file | CE, same |
| WC214-R016 | The Business Platform gateway sends the execute step with the exact envelope (`artifactId`, `artifactDigest`, `artifactStatus`, `approvalEvidenceId`, `scopeEvidenceId`, `approvalWindowHours`), `DcmCategory = DeterministicRequired`, `ApprovalType = CalendarAuthorized`, the server-read Decision Space version and the tenant header, and records no evidence | `TheExecuteStepIsSentWithTheExactEnvelope` in `tests/business-platform.Tests/ConstitutionalGrpcCoverageTests.cs` (existing, extended) | BP, `ConstitutionalGrpcCoverageTests` |
| WC214-R017 | With the guard on, `PublishAsync` calls the link lookup, `Check` and the CE execute step in that order **before** `connections.PublishAsync`; each refusal (no link, `APPROVAL_MISSING`, `SCOPE_CONFIRMATION_MISSING`, `SCOPE_CONFIRMATION_STALE`, `DIGEST_MISMATCH`, CE deny, CE unavailable, no window) leaves the fake connection with **zero** calls and the item not published; the existing guards still fire first | `PublishIsRefusedBeforeTheProviderCallUnlessBothEvidenceRecordsVerify` (theory) in `tests/business-platform.Tests/AgentOperation/AgentOperationServiceTests.cs` | BP, `AgentOperationServiceTests` |
| WC214-R018 | With the guard off, `PublishAsync` is unchanged: the existing publish tests (exact approved version, authority, tested connection, sandbox, repair, failure) pass unmodified | the existing publish tests in `AgentOperationServiceTests.cs`, unchanged | BP, `AgentOperationServiceTests` |
| WC214-R019 | `SetPublishAuthorityAsync` records grant and revoke as CE evidence with the real participant as actor and the server-read Decision Space version; a CE denial or outage leaves the stored authority unchanged; a revoke makes a pending `PublishAsync` refuse | `PublishAuthorityChangesAreRecordedAsEvidenceAndFailClosed` in `AgentOperationServiceTests.cs` | BP, `AgentOperationServiceTests` |
| WC214-R020 | `SaveSettingsAsync` refuses `PublishSandboxOnly = false` (`CE_EVIDENCE_VERIFICATION_REQUIRED`) unless the guard is on and a canary execute step with random evidence ids is **denied** by the CE; a CE that allows it, or is unreachable, keeps the limit on | `TheSandboxLimitCannotBeLiftedUntilTheEngineVerifiesEvidence` (theory) in `AgentOperationServiceTests.cs` | BP, `AgentOperationServiceTests` |

Before implementation: create `work-contracts/WC-NNN-requirements.yaml` (schema `waooaw.requirement-evidence-ledger/v1`), bind it to this file's SHA-256 and validate it with
`scripts/validate_requirement_ledger.py` in the repository Docker test runner. The contract may not reach `IMPLEMENTATION_AUTHORIZED` before that passes.

## Definition Of Done

- WC214-R001 to WC214-R020 pass in Docker at the recorded head; the whole `constitutional-engine.Tests` project and the Business Platform real-work, employment-coordinator, agent-operation and gRPC coverage tests are otherwise unchanged and green; coverage thresholds hold (V7).
- `scripts/preflight_changed.sh` is clean (V11); the PR body comes only from `scripts/prepare_pr_body.sh --body-file <path> --base origin/main` (V9) on `.github/pull_request_template.md`.
- Assumptions A1 (execute-step approval type) and A2 (CE-3 content whitelist) are confirmed or amended by the Founder in the authorization.
- Author review by the implementing office; the CE owner's review only if the Founder requests it; no other reviewer agent. The PR is not merged by the implementing office: `@dlai-sd Ready for Founder review and merge. PR is complete.`
- Nothing is deployed and no flag is turned on by this contract; each flag is a separate Founder-authorized settings PR (S5, S8).

## Stop Conditions

- Founder authorization or the named CE owner review is missing; or the work would contradict conditions C1 to C12 or the EA decision (for example a standing scope grant, or `PublishAuthority` as scope evidence): stop.
- Any change to the proto, to `EvaluationContext`, to a claim's meaning or to an ADR: stop; that needs an ADR from the Enterprise Architect.
- The evaluator or the guard could fail open, or allow on a lookup failure: stop.
- The CE-3 halt is not observable by `AgentOperationService.PublishAsync` (its `Stopped` check appears to read the relationship state, `StoppedEmergency`, not the dispatch-stop table; confirm in the first story): raise a Constitutional Blocker; do not paper over it in the Business Platform.
- Any design that stores, copies, forwards or inspects media, reports externally, or auto-submits anything for the reportable class.
- A design that lifts `PublishSandboxOnly`, changes its default (true), or turns on a flag in any environment: stop; those are Founder acts.
- Pack F ports (`IApprovedArtifactLinks`, `IApprovalWindows`) are missing when the Demo guard step is reached: leave the guard flag off.
- A database migration, new table or new Azure resource becomes necessary: stop and report.
- Host Python, pip, pytest or any host runtime would be needed; if an accepted Docker runner is missing or fails before executing a check, stop and report.
