# WC-215 - Trusted Approval For Publishing: Engine Hardening And The Artifact, Evidence And Scope Acts

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
| Evidence status | Authority APPROVED in part; Implementation PARTIAL (PR #722); Verification PARTIAL; deployment not witnessed |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract |
| Objective | The engine verifies the owner's real approval, so no post can be forged and nothing publishes without two recorded owner acts |
| Customer value | Nothing visible; it is the precondition for any real post |
| Skills enabled | none directly (precondition for waves 4 to 7) |
| Technology stacks clubbed | Constitutional Engine .NET and Business Platform .NET |
| Depends on | WC-213 merged (approval core) |
| Parallel with | Can run beside WC-214 |
| Roadmap | Not an item of `ROADMAP.md`; the Founder approved the deviation for the DMA mesh work (WC-208). `ROADMAP.md` is not edited |
| Decision | `architecture/reference/components/dma-mesh-sequencing-analysis-and-decision.md` (engine first) |
| Handover | `strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md` |

### Status note (2026-12-22, Platform IT Expert, WC-225 Story 0)

The Status row below is the text written at authoring time and is kept. Evidence-supported status by dimension:

| Dimension | Value | Evidence |
|---|---|---|
| Authority | APPROVED (roadmap deviation for the DMA mesh work, WC-208, only) | Record Control Roadmap row; no current-session authorisation of this contract found in the repo |
| Implementation | PARTIAL | Ledger rows: 44 PASS, 2 PLANNED |
| Merge | MERGED (PR #722) | Delivery ledger; attribution is rule-derived from commit and branch text, not proof of completion |
| Deployment | NOT_WITNESSED | No Environment Deployment run or read-back named in the contract |
| Verification | PARTIAL | 44 of 46 ledger rows PASS; the rest are open |
| Closure | OPEN | Open rows remain; nothing supersedes this contract |

## Execution Instructions (Founder, 2026-12-10)

1. **Analyse first, then plan.** Read the whole contract and every document it names, then write one strategic implementation plan before any code. Combine similar work (the same technology stack, the same component, the same business outcome) so the work is done once, to save time and cost. Before coding, verify read-only the facts the contract marks as unverified and raise a blocker if one fails.
2. **Implement all stories first.** Do not run Docker tests after each story. Write the tests alongside the code, in the order of the stories.
3. **Test once, at the end.** Plan one complete Docker test pass after every story is implemented. Fix failures by requirement id and re-run only the failing groups, then run one final full pass.
4. **Do not run the pre-checks of commit or pull request preparation locally.** Let the real pull request checks run. Follow the pull request rules anyway: the template headings, conventional commit subjects (not sentence case, no WC number first), body lines of 100 characters or fewer, the `Co-authored-by` trailer, and the ledger bound to the contract digest.
5. **Do not watch.** Do not poll or wait on pull request progress or any batch run. Push, report, and stop.
6. Standing rules: Docker only, no host Python, no credential in DMA, stop and raise a blocker on any Stop Condition, the Founder merges.

## Authority And Scope

In scope: the work in the stories below, built from the accepted packs and specifications. Each requirement names its source in the last column of the index; the source text is the specification and this contract is the authority to build it.

Out of scope, each needing its own authority: any lift of `PublishSandboxOnly`; any deployment, spend, provider activation or setting value in UAT or Production; any ADR, `ROADMAP.md` or Class 1 change; legal opinions; published prices.

### Known gaps stated honestly

- The engine change is reviewed once by the Constitutional Engine owner.

## Traceability To The Blueprint

Trace key: **groups** are the 14 API groups of the mesh blueprint (`strategy/dma-brainstorm/sa-mesh.html`); **steps** are steps of its twelve-step worked journey; **build order** is the start-here page.

| Trace | Value |
|---|---|
| Groups | F (publishing part) and the Constitutional Engine |
| Journey steps | 9, 10 (act 2) |
| Build order | Build order rows 7 (publishing part), 12a |
| ADRs | ADR-061 (CE-3); REQ-12 conditions C1 to C12 |
| Sources | `architecture/reference/components/dma-group-f-approvals-build-pack.md`; `architecture/reference/components/dma-group-g-executors-build-pack.md`; `architecture/reference/components/dma-mesh-spec-ce-hardening.md` |
| Also read | `dma-mesh-implementation-start-here.md`, `dma-mesh-decision-record.md` (FD-1 to FD-25), `dma-mesh-platform-architect-2026-12-10.md`, `dma-mesh-it-expert-facts-2026-12-10.md`, the wire contract under `architecture/reference/api-specs/` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Per the Execution Instructions, implement every story first and test once at the end.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | CE-1: customer-explicit, deterministic decisions only | none | WC215-R001 to WC215-R005 |
| 2 | CE-2: both evidence ids looked up and bound to tenant, relationship, digest and action | story 1 | WC215-R006 to WC215-R013 |
| 3 | CE-3: the `CSAM_DETECTED` event | none | WC215-R014 to WC215-R015 |
| 4 | Approval publishing part: artifact from the approved version, evidence, scope act, expiry, withdraw (pack F) | stories 1 and 2 | WC215-R016 to WC215-R040 |
| 5 | Publish evidence guard and the sandbox-lift canary | stories 1 to 4 | WC215-R041 to WC215-R046 |

## Canonical Requirement Index

One stable `WC215-RNNN` identifier per normative obligation. The last column is the source requirement it carries over unchanged; a row marked `none` is blocked until its pack exists and the Founder accepts it.

| ID | Requirement | One test and where | Source requirement |
|---|---|---|---|
| WC215-R001 | With CE-1 on, a decision action whose `ApprovalType` is Unspecified, Synthetic, CalendarAuthorized or PreAuthorized is denied; `CustomerExplicit` passes this check | `ADecisionNeedsCustomerExplicitApproval` (theory) in `tests/constitutional-engine.Tests/Evaluators/ArtifactBindingEvaluatorTests.cs`; CE, `ArtifactBindingEvaluatorTests` | CEH-R001 (specification) |
| WC215-R002 | With CE-1 on, a decision action whose `DcmCategory` is Unspecified or ConsistentSufficient is denied | `ADecisionNeedsDeterministicRequired` (theory), same file; CE, same | CEH-R002 (specification) |
| WC215-R003 | With CE-1 on, a decision action without `actorId`, with a non-GUID or an all-zero `actorId` is denied; with all three present it is allowed | `ADecisionNeedsAPresentActorId` (theory), same file; CE, same | CEH-R003 (specification) |
| WC215-R004 | With both CE flags off the evaluator behaves exactly as today: the existing `ArtifactBindingEvaluatorTests` pass unmodified and two random distinct GUIDs still allow an execute step | the existing test class, unchanged; CE, `ArtifactBindingEvaluatorTests` | CEH-R004 (specification) |
| WC215-R005 | The three flags are closed `feature_settings` keys, booleans only, default off; an unknown or non-boolean value fails before Terraform; absent means off | `test_ce_hardening_flags_are_closed_boolean_and_default_off`; PY, `tests/pipeline/test_goal006_deployment_inputs.py` | CEH-R013 (specification) |
| WC215-R006 | With CE-2 on, an execute step is denied `EVIDENCE_NOT_FOUND` when either evidence id is unknown, or belongs to another tenant | `ExecutionIsDeniedForUnknownOrOtherTenantEvidence` in new `tests/constitutional-engine.Tests/Evaluators/ArtifactBindingEvidenceVerificationTests.cs`; CE, `ArtifactBindingEvidenceVerificationTests` | CEH-R005 (specification) |
| WC215-R007 | Evidence that belongs to another contract (relationship) is denied `EVIDENCE_CONTRACT_MISMATCH` | `ExecutionIsDeniedWhenEvidenceBelongsToAnotherContract`, same file; CE, same | CEH-R006 (specification) |
| WC215-R008 | Wrong action types (approval id pointing at a scope record, the two swapped, or an unrelated type) are denied `EVIDENCE_ACTION_TYPE_MISMATCH`; a record whose state is not `APPROVED` is denied `EVIDENCE_STATE_INVALID` | `ExecutionIsDeniedForWrongActionTypeOrState`, same file; CE, same | CEH-R007 (specification) |
| WC215-R009 | Evidence whose recorded `artifactId` or `artifactDigest` differs from the step's is denied `ARTIFACT_BINDING_MISMATCH` (one changed hex digit is enough) | `ExecutionIsDeniedWhenEvidenceNamesAnotherArtifactOrDigest`, same file; CE, same | CEH-R008 (specification) |
| WC215-R010 | A scope record whose Decision Space version differs from the request's is denied `SCOPE_CONFIRMATION_STALE` | `ExecutionIsDeniedForAStaleDecisionSpaceVersion`, same file; CE, same | CEH-R009 (specification) |
| WC215-R011 | With a fake clock, an approval or a scope record older than `approvalWindowHours` is denied `APPROVAL_EXPIRED` or `SCOPE_CONFIRMATION_EXPIRED`; a missing window, zero, or more than 72 is denied `APPROVAL_WINDOW_INVALID`; exactly at the window passes | `ExecutionHonoursTheBoundedApprovalWindow` (theory), same file; CE, same | CEH-R010 (specification) |
| WC215-R012 | A failing evidence lookup (exception or timeout) denies with `EVIDENCE_UNAVAILABLE`; the evaluator never allows on failure | `ALookupFailureFailsClosed`, same file; CE, same | CEH-R011 (specification) |
| WC215-R013 | End to end through the CE service with the full evaluator registry as in `Program.cs`: two records written by the real `RecordEvidence` with the exact JSON the Business Platform gateway sends, then `REAL_WORK_EXECUTE_STEP`, is allowed; a tampered digest is denied; no other evaluator denies the new action types | `AGenuineApprovedAndConfirmedPairIsAllowedEndToEnd` in `tests/constitutional-engine.Tests/Services/ArtifactBindingServiceTests.cs` (new); CE, `ArtifactBindingServiceTests` | CEH-R012 (specification) |
| WC215-R014 | A valid `CSAM_DETECTED` (basis contains `C-061`, state `EXECUTED`, whitelisted content) writes the evidence row, the audit-sink record and the relationship stop, and returns the evidence id | `AValidCsamDetectedEventRecordsEvidenceAndHaltsTheRelationship` in new `tests/constitutional-engine.Tests/Services/CsamDetectedEventTests.cs`; CE, `CsamDetectedEventTests` | CEH-R014 (specification) |
| WC215-R015 | A `CSAM_DETECTED` with an extra key, a missing `C-061` basis, a wrong state or content over 2 KB is `INVALID_ARGUMENT` and stores nothing and halts nothing | `AMalformedCsamDetectedEventIsRefusedAndStoresNothing` (theory), same file; CE, same | CEH-R015 (specification) |
| WC215-R016 | A DMA proposal maps field by field per 4.1 and BP computes the digest; the same content gives the same digest regardless of property order | `ProposalApplier` unit test and `RealWorkDigest` test, Docker (Python runner and .NET runner) | GF-R001 (Pack F) |
| WC215-R017 | Registering the same proposal twice returns the same artifact (idempotent) | PR unit test and BP test with PostgreSQL in Docker | GF-R002 (Pack F) |
| WC215-R018 | An edited proposal has a new digest and a new artifact; the old approval does not apply | BP test, Docker | GF-R003 (Pack F) |
| WC215-R019 | `ACCEPT_ARTIFACT_VERSION` with a wrong digest is refused (`REAL_WORK_DIGEST_MISMATCH`) | existing decision tests extended, Docker | GF-R004 (Pack F) |
| WC215-R020 | Scope confirmation before approval is refused | existing test stays green | GF-R005 (Pack F) |
| WC215-R021 | An approval older than the window gives `APPROVAL_EXPIRED` from `Check` and returns the artifact to `PROPOSED`; execution is refused (level 3 case 7) | new BP and CE tests with a fake clock, Docker | GF-R006 (Pack F) |
| WC215-R022 | A policy `ALLOW_WITH_CHANGES` or `BLOCK` verdict keeps the artifact from being shown as ready to approve | BP test with a fake policy service, Docker | GF-R010 (Pack F) |
| WC215-R023 | Walkthrough replay: proposal, owner approval by portal, scope confirmation, dispatch refused before and allowed after, on a synthetic customer | acceptance replay in Docker; the result is read from the results file, not the green step | GF-R013 (Pack F) |
| WC215-R024 | Approving an item version creates, in the same owner act, the WC-170 artifact whose `Content` is the canonical JSON of exactly what the executor will send (text, platform, every media asset as `{assetId, digest}`), computes the digest in BP from the stored approved row (never a client value), stores the link `(tenant, relationship, itemId, approvedVersionNo) → (artifactId, digest)`, and records `APPROVAL` through `RealWorkDecisionService`; changing any byte of text or any media digest changes the digest (C2) | BP test, Docker | GF-R015 (Pack F) |
| WC215-R025 | `SCOPE_CONFIRMATION` comes only from the owner's or delegate's separate per-artifact act, never from `PublishAuthority` and never from a system actor; it binds artifact id, digest, server-read Decision Space version, platform, account id and window (C1, C4, C5) | BP test, Docker | GF-R017 (Pack F) |
| WC215-R026 | Approval and scope are refused for agent, steward and system audiences; `ApprovalType.CustomerExplicit` is sent only for these human acts; an empty, stub-suffixed or unknown evidence id never locks or confirms (C3) | BP and CE gateway tests, Docker | GF-R018 (Pack F) |
| WC215-R027 | A changed account or a moved slot outside the confirmed window gives `SCOPE_TARGET_CHANGED` and needs a fresh owner act; a changed Decision Space version gives `SCOPE_CONFIRMATION_STALE` (C5) | BP test, Docker | GF-R019 (Pack F) |
| WC215-R028 | A slot the planner writes is not publishable until the owner or delegate confirms it, singly or in a batch from the digest with one record per slot; a system actor can only trigger `PublishAsync` for a slot that already has both records (C6) | BP test, Docker | GF-R020 (Pack F) |
| WC215-R029 | `PublishAsync` calls `RealWorkDecisionService.Check` and CE `REAL_WORK_EXECUTE_STEP` with both evidence ids before `connections.PublishAsync`; existing guards stay (C7) | `AgentOperationService` tests extended, Docker | GF-R021 (Pack F) |
| WC215-R030 | `PublishAuthority` grant and revoke are recorded as CE evidence, re-read at dispatch, and revocation halts any pending publish (C8) | BP and CE tests, Docker | GF-R022 (Pack F) |
| WC215-R031 | An approval or a scope confirmation older than its window is refused at publish and returns the item to "needs approval" (C9; FD-4) | fake-clock test, Docker | GF-R023 (Pack F) |
| WC215-R032 | The item is not schedulable and not shown as approved until the artifact link and `APPROVAL` evidence exist; a CE failure leaves a retriable state with deterministic command ids; replay returns the same artifact and evidence (C11); the card shows two labelled steps (C12) | BP test and a screen test, Docker | GF-R024 (Pack F) |
| WC215-R033 | CE-1 and CE-2: the evaluator requires `CustomerExplicit`, `DeterministicRequired` and an `actorId` for decision actions, and for execution looks up both evidence ids and checks existence, tenant, action types, digest, Decision Space version and window | CE tests, .NET Docker runner (required before `PublishSandboxOnly` is lifted) | GF-R025 (Pack F) |
| WC215-R034 | Editing an approved item creates a new version, a new digest and no inherited approval or scope evidence; publish of the old version is refused (`NOT_APPROVED`, existing code) | existing `AgentOperationService` tests extended, Docker | GF-R016 (Pack F) |
| WC215-R035 | `ProposalApplier` maps only the 18 closed kinds of ADR-071 to an `ArtifactType` and carries the payload type inside the exact `Content`; an unknown kind is refused with `DMA_PROPOSAL_KIND_UNKNOWN` and a dormant kind (`SPEND_PLAN`, `BOOKING_REQUEST`) with `KIND_NOT_ENABLED`, creating no artifact | `ProposalApplier` unit test, Python Docker | GF-R026 (Pack F) |
| WC215-R036 | A cross-post is two items, each with its own artifact, digest, account and time; a batch tap from the digest records one `APPROVAL` and one `SCOPE_CONFIRMATION` per item and never one record for several artifacts | BP test over a two-platform fixture, Docker | GF-R027 (Pack F) |
| WC215-R037 | The approval window is 24 hours for `MESSAGE_REPLY`, `MESSAGE_OUTBOUND` (every email send), `OFFER` and `BOOKING_REQUEST` and 72 hours for `CAMPAIGN_BRIEF` and a sequence plan; each send of a sequence is approved separately and re-checks `offer.terms` at dispatch | settings and expiry test with a fake clock, Docker | GF-R028 (Pack F) |
| WC215-R038 | Approving an `OFFER` item makes the platform write an `approved_offers` entry; a skill never writes it, and an offer change needs a fresh approval | BP test, Docker | GF-R029 (Pack F) |
| WC215-R039 | A pause caused by a stop rule inside the approved artifact, the kill switch, an Emergency Stop or approval expiry executes the approved artifact and needs no new approval; a discretionary pause or a budget or creative change proposed by a skill is its own item, a successor with new owner acts | BP and executor pre-flight test, Docker | GF-R030 (Pack F) |
| WC215-R040 | No kind is eligible for a standing rule at launch (FD-3); `MESSAGE_OUTBOUND`, `SPEND_PLAN` and `BOOKING_REQUEST` are never eligible, and a skill 2 calendar post and a skill 11c rotation each need both owner acts | BP approval-class test over the kind table, Docker | GF-R031 (Pack F) |
| WC215-R041 | The Business Platform gateway sends the execute step with the exact envelope (`artifactId`, `artifactDigest`, `artifactStatus`, `approvalEvidenceId`, `scopeEvidenceId`, `approvalWindowHours`), `DcmCategory = DeterministicRequired`, `ApprovalType = CalendarAuthorized`, the server-read Decision Space version and the tenant header, and records no evidence | `TheExecuteStepIsSentWithTheExactEnvelope` in `tests/business-platform.Tests/ConstitutionalGrpcCoverageTests.cs` (existing, extended); BP, `ConstitutionalGrpcCoverageTests` | CEH-R016 (specification) |
| WC215-R042 | With the guard on, `PublishAsync` calls the link lookup, `Check` and the CE execute step in that order **before** `connections.PublishAsync`; each refusal (no link, `APPROVAL_MISSING`, `SCOPE_CONFIRMATION_MISSING`, `SCOPE_CONFIRMATION_STALE`, `DIGEST_MISMATCH`, CE deny, CE unavailable, no window) leaves the fake connection with **zero** calls and the item not published; the existing guards still fire first | `PublishIsRefusedBeforeTheProviderCallUnlessBothEvidenceRecordsVerify` (theory) in `tests/business-platform.Tests/AgentOperation/AgentOperationServiceTests.cs`; BP, `AgentOperationServiceTests` | CEH-R017 (specification) |
| WC215-R043 | With the guard off, `PublishAsync` is unchanged: the existing publish tests (exact approved version, authority, tested connection, sandbox, repair, failure) pass unmodified | the existing publish tests in `AgentOperationServiceTests.cs`, unchanged; BP, `AgentOperationServiceTests` | CEH-R018 (specification) |
| WC215-R044 | `SetPublishAuthorityAsync` records grant and revoke as CE evidence with the real participant as actor and the server-read Decision Space version; a CE denial or outage leaves the stored authority unchanged; a revoke makes a pending `PublishAsync` refuse | `PublishAuthorityChangesAreRecordedAsEvidenceAndFailClosed` in `AgentOperationServiceTests.cs`; BP, `AgentOperationServiceTests` | CEH-R019 (specification) |
| WC215-R045 | `SaveSettingsAsync` refuses `PublishSandboxOnly = false` (`CE_EVIDENCE_VERIFICATION_REQUIRED`) unless the guard is on and a canary execute step with random evidence ids is **denied** by the CE; a CE that allows it, or is unreachable, keeps the limit on | `TheSandboxLimitCannotBeLiftedUntilTheEngineVerifiesEvidence` (theory) in `AgentOperationServiceTests.cs`; BP, `AgentOperationServiceTests` | CEH-R020 (specification) |
| WC215-R046 | The evidence-only action types `EXECUTOR_PERMISSION_GRANT`, `EXECUTOR_PERMISSION_REVOKE`, `KILL_SWITCH_SET`, `KILL_SWITCH_CLEAR` and `SPEND_HALT_RECORDED` are written through `RecordEvidence` and execute nothing | CE evidence tests, Docker | GG-R028 (Pack G) |

## Founder Gates

- Authorize the implementation session.
- **Name the Constitutional Engine reviewer now**: the engine change needs a named review before merge.
- The sandbox lift stays a separate Founder act and is not enabled until the canary passes (CE-2 before `PublishSandboxOnly` is lifted).

## Docker Validation Path

| Stack | Command pattern |
|---|---|
| Python (PR, AIR, DMA, WBE, trust layer) | `docker compose --profile test-python run --rm test-runner-python pytest <path> -v` and `... ruff check src/` |
| .NET (BP, CE) | `docker compose --profile test-dotnet run --rm test-runner-dotnet dotnet test <project> --filter <name>` |
| .NET tests that need PostgreSQL | the Testcontainers `docker run` command in section 4 of the start-here page |
| Requirement ledger | `scripts/validate_requirement_ledger.py` in the Python runner |
| Replay and acceptance | the synthetic-customer harness (`scripts/run_acceptance_with_synthetic_customers.sh`); the verdict is in `OUT/results.jsonl`, not the green tick |
| Pull request | Follow the pull request rules; do not run the local pre-checks (Execution Instructions 4); the Founder merges |

Coverage gates stay at 90% line and 80% branch. Commit subjects follow `validation/commit-message-policy.json`. Every `src/` file starts with the C-059 header naming the pack section it implements.

## Demo, Then UAT, Then Production

1. **Docker:** every row passes in the Docker runners at the head recorded in the pull request.
2. **Demo:** each switch is turned on by a Founder-authorized settings pull request that quotes the authorization (S5, S8) and a Founder-started deployment. Demo runs with synthetic customers unless the story says otherwise.
3. **UAT:** not provisioned for these components. `uat.json` stays `{}` until the Founder authorizes values; any UAT start also needs the items marked UAT in the Production readiness list of the handover memo.
4. **Production:** same rule, after the Founder's gates for this slice and the Production readiness list. Nothing here turns a switch on in Production.

## Rollout And Rollback

Every new key is a default-off `dma_*` setting. Rollback of any story is the same three moves: set the story's switch off through the settings path (a settings change, no image change); if an image is at fault, redeploy the previous image digest; database changes are additive and idempotent update-class files, so nothing is dropped. Each source below adds its own steps.

### Pack F: rollout and rollback

Rollout follows the existing WC-170 real-work gate (`ReadinessV1` shows `enabled` and `rollbackEpoch`). F2 and F3 ship behind
`dma_approval_expiry_enabled`, off by default,
so existing approvals are unaffected until the flag is turned on per environment. Rollback: turn the flag off; no migration
needs undoing because expiry is evaluated, not stored as a status change that older code cannot read (the expiry event is
an appended timeline record).

### Pack G: rollout and rollback

Flag `dma_instagram_publish_enabled`, off by default, per environment. Stage 1: Docker with a fake Graph client. Stage 2: Demo with the
tester app and the Founder's own test account, started by the Founder. Rollback: flag off; the Agent Operation item keeps
working for Facebook text publishing; `publication_intents` rows are append-only and ignorable.

## Definition Of Done

- Every row of the index has its test passing in Docker at the head recorded in the pull request body (one full pass at the end), and `scripts/validate_requirement_ledger.py` passes against the ledger bound to this file's digest.
- Each source's own done oracle is satisfied for the rows this contract carries.
- The exit row is evidenced as its test says; the Founder reads the verdict where the test says so.
- Author review, then the Founder reviews and merges; the implementer does not merge. `PROJECT_STATE.md` is updated at session close.

### Pack F: done oracle

Pack F is built when GF-R001 to GF-R031 pass in Docker at the recorded head, the existing WC-170 decision and binding tests
stay green, the expiry flag is off by default, and a synthetic-customer replay shows dispatch refused before and allowed after
both decisions. Nothing is deployed without a separate Founder start.

### Pack G: done oracle

Pack G is built when GG-R001 to GG-R031 pass in Docker at the recorded head (GG-R030 and GG-R031 only if the Founder accepts ADR-069 decision 6; otherwise the stricter rule is tested instead), the Facebook text path and the WC-149 and
WC-174 publish tests are unchanged, no provider token is returned or logged, the Graph version comes from settings, and a replay
shows exactly one Instagram post through a fake host. Nothing is deployed, connected or published live without a separate
Founder start.

## Stop Conditions

- A pack statement is contradicted by the code or by a provider fact: stop and raise a blocker to the Chief Solution Architect; do not fix it silently.
- A design needs a credential, provider key, token or vault path inside DMA, or in any result, log, prompt, image or database row an agent can read.
- Any tool beyond the nine of pack A, or any write, send, publish or pay tool; DMA returns proposals with empty side effects.
- Any rupee amount, rate, ceiling or allowance in code or in a skill that has no basis in the Thread Catalog or the Pricing records.
- Any publishing outside `SandboxAccountIds` while `PublishSandboxOnly` is set; the lift is the Founder's act (FD-24).
- Behaviour that depends on a legal reading (consent, tax, likeness, reportable material) without a `counsel_status` and the stricter interim default.
- Any change to `ROADMAP.md`, a Class 1 document or an ADR; raise a request instead.
- Any host Python, virtual environment or host runner; if an approved Docker runner is missing or fails before running the check, stop and report.
- Missing current-session Founder authorization for this contract or for a deployment, a spend or a setting value.

### Pack F: open decisions and stops

**Decided since this pack was written** ([dma-mesh-decision-record.md](dma-mesh-decision-record.md)): FD-3 (exception-only approval not at launch; a later standing rule for named low-risk types only, REQ-10 stays with the Enterprise Architect), FD-4 (approval window 24 hours, 72 hours for a brief or calendar), FD-5 (owner plus one named delegate), FD-23 (the Agent Operation item is the owner's record; REQ-12 asks the Enterprise Architect to confirm).

| # | Question | Owner |
|---|---|---|
| 12.1 | REQ-10 exception-only mode (section 5.1). **REQ-12 is answered** (accept with conditions; scope from a per-artifact owner act, not from `PublishAuthority`) in the Enterprise Architect session record. A standing scope grant bound to Decision Space version, platforms, accounts, artifact types and an expiry is the later option and travels with REQ-10 | Enterprise Architect, Founder |
| 12.2 | Approval window default (24 hours) and per-plan values | Business Architect, Founder after the pilot |
| 12.3 | Whether a delegate (staff member) of the owner may approve DMA artifacts by default | Founder; existing Decision Space rules apply until decided |
| 12.4 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.11):** the stricter reading is confirmed for skills 2, 5, 11 and 11c (U5); a stop-rule, kill-switch, Emergency Stop or expiry pause is the execution of the approved artifact | Chief Solution Architect (applies); Enterprise Architect (the data file note, item 30) |
| 12.5 | **ROUTED to the Founder (batch 3 Q4):** name the approval window for an offer and for an email send; the 24-hour class applies until he does | Founder |

Stop and raise a blocker if any design lets DMA supply a digest, lets an artifact execute without both decisions, or lets an
approval cover a changed text.

### Pack G: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 13.1 | Current Instagram capability limits (caption length, media types and sizes, per-account daily publishing limit) are re-read from Meta's documentation at build time and stored as rule-set data | Platform IT Expert |
| 13.2 | Graph API version: the default in code is `v21.0`, which the handover says expires on 21 January 2027; the version moves under its own Work Contract before this executor is built (REQ-08) | Platform IT Expert, Founder authorization |
| 13.3 | Live Instagram publishing needs `instagram_content_publish` approved through App Review; until then testers only | Founder (long-lead playbook) |
| 13.4 | Whether the publication contract's intent table exists in code | Platform IT Expert, first task |
| 13.5 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.2):** the sandbox allow-list generalises to one `SandboxGuard` (XD-3), no executor gets its own CE action type (XD-5), one interface per family over one custody component (XD-1), a public reply counts for the addendum rule (XD-4); ADR-069, PROPOSED, taken in the Founder's role pending his confirmation. The pause carve-out (decision 6) is severable and needs the Founder's separate acceptance | Enterprise Architect (decided); Founder (acceptance; decision 6 separately); CE owner (CE-4); Security Architect |

Stop and raise a blocker if any design returns a provider token, publishes content whose digest differs from the approved one,
retries a spending action automatically, or publishes outside the sandbox list without the Founder's lift.
