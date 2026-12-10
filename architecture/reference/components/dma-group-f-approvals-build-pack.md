# Group F Build Pack: Approvals Of The Exact Version

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-group-f-approvals-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-210 (deliverable 2, batch 1, pack F) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation is authorized |
| Reader | Platform IT Expert (INST-010) |
| Parent documents | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md) TB-4 and section 5, `product/ae02-real-work-solution-contract.md` DC-2 to DC-4, `api-specs/real-work.openapi.yaml`, `api-specs/conversational-employment-business-platform.openapi.yaml` |
| Companion | [dma-group-a-skill-invocation-build-pack.md](dma-group-a-skill-invocation-build-pack.md) (where proposals come from) |

## 2. The Finding That Shapes This Pack

The mesh blueprint proposed a new approvals service (`POST /internal/v1/approvals`, `ArtifactApprovalService`). **That is
mostly already built.** WC-170 delivered, in Business Platform (BP) and the Constitutional Engine (CE), a locked-artifact
lifecycle with an exact digest, two separate customer decisions, a binding check before execution and an append-only timeline.
This pack therefore **reuses it**, maps a DMA proposal onto it, and adds only what is genuinely missing: an expiry on
approval, a clear event to the dispatcher, and a decision on exception-only mode. The blueprint page's group F row is out of
date and is corrected when the Founder next lets the pages change.

The blueprint page's group F row and the packs F and K as first written assumed the WC-170 lifecycle alone. See decision FD-23 in
[dma-mesh-decision-record.md](dma-mesh-decision-record.md) and the reconciliation addendum in section 2a below.

## 2a. Reconciliation Addendum (FD-23): The Owner's Record Is The Agent Operation Item

A second built lifecycle exists: WC-174's Agent Operation items in `src/business-platform/Services/AgentOperation/`
(`AgentOperationService`: `ProposeAsync` (the agent intake: up to 100 `OperationProposal` per call, stored as a suggestion, never applied), `ApproveAsync` with `ApprovedVersionNo`, `MoveAsync`, `PublishAsync`; states
`PROPOSED, DRAFT, APPROVED, SCHEDULED, PUBLISHED, PUBLISH_FAILED`). The owner sees and approves **these**. The mapping:

| Step | Owner-facing (WC-174, built) | CE-binding (WC-170, built) | Rule |
|---|---|---|---|
| DMA proposal arrives | `ProposeAsync(caller, OperationProposal[])` stores the proposal as a suggestion item with origin `AGENT`, a source reference, a reason and a confidence; allowed kinds `EVENT, PLAN_NODE, CONTENT, PROFILE_LABEL, FINDING, DIGEST, GOAL` | none yet | `ProposalApplier` calls a new BP internal route that creates the item; it no longer calls `ARTIFACT_PROPOSAL` first |
| Owner approves | `ApproveAsync(itemId, version)`: state `APPROVED`, `ApprovedVersionNo` set | BP then calls `RealWorkArtifactService.Propose` with the approved version's content, and records `APPROVAL` evidence bound to `RealWorkDigest.Of(content)` | One owner act; the digest binds the exact version |
| Publish authority | `state.PublishAuthority` granted once by the owner | BP records `SCOPE_CONFIRMATION` evidence bound to the Decision Space version and the same digest, from that grant | The two decisions stay two owner acts (DC-3) |
| Schedule and publish | `MoveAsync`, `PublishAsync` | `Check(...)` before the provider call | Pack K and G drive the same path |
| Edit after approval | `EditAsync` creates a new version | new digest, new artifact, no inherited approval | Same as pack F section 4.1 |

REQ-12 asks the Enterprise Architect to confirm the mapping. Until then packs F, K and G are candidates on this mapping. Their
requirement tables carry the extra tests GF-R014 to GF-R016 below.

## 3. What Exists (verified 2026-12-10)

| Capability | Where | Behaviour |
|---|---|---|
| Artifact proposal | `RealWorkArtifactService.Propose(tenantId, relationshipId, ArtifactProposal)`; ingest route `POST /internal/v1/real-work/events` with `type: ARTIFACT_PROPOSAL` (201) | Creates a version with `ArtifactType`, `Content`, `PlainLanguageSummary`, `Limitations`, `AuthorityBoundary`, `SupersedesArtifactId`, `Draft` |
| Digest | `RealWorkDigest.Of(JsonElement)` in `RealWorkLedger.cs` | SHA-256, lowercase hex, over canonical JSON. Property order and whitespace never change it; array order does |
| Status | `RealWorkArtifactService`, `ArtifactView` | `DRAFT, PROPOSED, LOCKED, SUPERSEDED`; a locked artifact is never edited; a change makes a successor that does not inherit approval |
| Approval | `RealWorkDecisionService.ApproveAsync(...)`, employment command `ACCEPT_ARTIFACT_VERSION` | Customer owner or named delegate approves artifact id plus digest; evidence record `APPROVAL`; stub evidence is refused |
| Scope confirmation | `ConfirmScopeAsync(...)`, command `CONFIRM_SCOPE_BOUNDARY` | Separate decision bound to the Decision Space version and the artifact digest; refused with `REAL_WORK_APPROVAL_REQUIRED_FIRST` if no approval yet |
| Binding check | `RealWorkDecisionService.Check(...)`; CE `ArtifactBindingEvaluator` (`REAL_WORK_EXECUTE_STEP`) | Reasons: `ARTIFACT_NOT_FOUND`, `ARTIFACT_<status>`, `DIGEST_MISMATCH`, `APPROVAL_MISSING`, `SCOPE_CONFIRMATION_MISSING`, `SCOPE_CONFIRMATION_STALE` |
| Reads | `GET /api/v1/employment/relationships/{id}/real-work/artifacts` and `/{artifactId}`, `/timeline`, `/outcomes` | Tenant-scoped projections |
| Timeline | `RealWorkTimelineService`, DC-4 | Six states `PROPOSED, APPROVED, EXECUTING, COMPLETED, FAILED, HALTED`, append-only, one sentence per event |
| Errors | `RealWorkConflictException` codes `REAL_WORK_ARTIFACT_STATE_CONFLICT`, `REAL_WORK_ARTIFACT_NOT_FOUND`, `REAL_WORK_DIGEST_MISMATCH`, `REAL_WORK_APPROVAL_REQUIRED_FIRST` | 409 |

## 4. How A DMA Proposal Becomes An Approvable Artifact

```
DMA terminal output.proposals[i]
   → ProposalApplier (PR)                       maps to ArtifactProposal
   → POST /internal/v1/real-work/events         type ARTIFACT_PROPOSAL        → 201, artifactId, digest, PROPOSED
   → (group I) policy verdict stored against the digest
   → owner is told once (group N, a digest of items)
   → owner: ACCEPT_ARTIFACT_VERSION             → APPROVAL recorded
   → owner: CONFIRM_SCOPE_BOUNDARY              → SCOPE_CONFIRMATION recorded → LOCKED
   → PR dispatches only when Check(...) is clean for the exact digest
```

### 4.1 Mapping table (the one rule the implementer needs)

| DMA proposal field | `ArtifactProposal` field | Rule |
|---|---|---|
| `kind` (for example `POST`, `MESSAGE_REPLY`, `CAMPAIGN_BRIEF`) | `ArtifactType` | Upper snake case, 3 to 64 characters (`^[A-Z][A-Z0-9_]{2,63}$`). New kinds are added to the skill manifest first |
| `content` | `Content` | The exact JSON the executor will use. Nothing outside it is executed |
| `summary` | `PlainLanguageSummary` | One plain sentence in the owner's language and the house voice (TB-11) |
| `limitations[]` | `Limitations` | Carries DMA's honest limits and any policy `ALLOW_WITH_CHANGES` notes |
| `authorityBoundary` | `AuthorityBoundary` | What the action is allowed to touch |
| `supersedes` | `SupersedesArtifactId` | Set when DMA rewrites after a policy change or owner edit; the owner approves again |
| hash | Computed by BP | `digest` is computed by `RealWorkDigest.Of(Content)`. DMA never supplies it, so DMA cannot claim an approval it did not get |

Digest format: BP and CE use bare lowercase hex. The adapter envelope uses `sha256:<hex>`. The conversion is
`"sha256:" + hex` and happens only in `ProposalApplier`; nowhere else.

### 4.2 Policy verdict against the digest

Group I stores its verdict against the artifact digest and the rule-set version. An artifact with no current `ALLOW` is not
shown for approval as ready, and an executor refuses it (group G pre-flight 2). A text change makes a new artifact and a new
digest, so a stale verdict can never cover an edited text.

## 5. What Is New

| # | Change | Why it is needed | Owner |
|---|---|---|---|
| F1 | `ProposalApplier` mapping and idempotent `ARTIFACT_PROPOSAL` call (section 4.1) | Joins pack A to the existing lifecycle | PR |
| F2 | **Approval expiry.** An approval older than its window does not authorize execution. `Check(...)` returns `APPROVAL_EXPIRED`; the artifact returns to `PROPOSED` for a fresh decision | Level 3 case 7: an old yes is not a new yes. Offers and prices change | BP, CE |
| F3 | Approval window setting: `approvalWindowHours`, per plan, platform default 24 (the value used in the worked case; a placeholder until the pilot) | Needed for F2 | BP settings (per-environment settings policy) |
| F4 | `approval.decided` notification to the dispatcher. PR already reads the timeline; this adds a push so dispatch starts within seconds, with a polling fallback | Speed for the owner's "approved, now live" moment | BP → PR |
| F5 | Withdraw: owner or system may move a `PROPOSED` artifact to `SUPERSEDED` without a successor (for example when the policy check later fails) | Keeps the approval queue clean | BP |

### 5.1 Decision needed, not designed here: exception-only mode

The plans promise an owner approving only exceptions. Today DC-3 says a consequential step runs only when **both** the
approval and the scope confirmation exist for the exact artifact, recorded by the customer owner or a named delegate, and CE
re-checks. An automatic approval would change what CE accepts as approval evidence. That is a constitutional and
Enterprise Architect decision (stop condition), so this pack does **not** specify it. It is raised as REQ-10 (below). Until it is
decided, every consequential DMA artifact needs the owner's two decisions, with the digest (group N) keeping the load light.

REQ-10 (new, to the Enterprise Architect): may a Decision Space delegate approval and scope confirmation to a standing rule
for named low-risk artifact types, with `APPROVAL` evidence marked `STANDING_RULE` and bound to the rule version? What would CE
`ArtifactBindingEvaluator` require? Which artifact types are never eligible (spend, first message to a new contact, anything
with a claim)?

## 6. States

Artifact status (existing) with the new transition:

```
DRAFT → PROPOSED → (approval) → (scope confirmation) → LOCKED → SUPERSEDED
PROPOSED → SUPERSEDED            (withdraw, F5)
LOCKED (approval older than window) → PROPOSED   (expiry, F2: fresh decisions required)
```

| From | Event | To | Rule |
|---|---|---|---|
| PROPOSED | `ACCEPT_ARTIFACT_VERSION` with matching id and digest | approval recorded | idempotent by command id |
| PROPOSED | `CONFIRM_SCOPE_BOUNDARY` before approval | refused | `REAL_WORK_APPROVAL_REQUIRED_FIRST` |
| approval recorded | `CONFIRM_SCOPE_BOUNDARY` | LOCKED | scope bound to the Decision Space version |
| LOCKED | window passes | PROPOSED | event `APPROVAL_EXPIRED`; evidence kept |
| LOCKED | Decision Space version changes | scope stale | existing `SCOPE_CONFIRMATION_STALE` |
| any | successor proposed | SUPERSEDED | successor never inherits approval |

## 7. API Surface (all but F4 exist)

| Method and route | Use | New? |
|---|---|---|
| `POST /internal/v1/real-work/events` (`ARTIFACT_PROPOSAL`) | PR registers a proposal | No |
| `GET /api/v1/employment/relationships/{relationshipId}/real-work/artifacts[/{artifactId}]` | Owner views the artifact, its decision state and the command context to quote back | No. Adds `expiresAt` and `approvalWindowHours` to the view |
| Employment commands `ACCEPT_ARTIFACT_VERSION`, `CONFIRM_SCOPE_BOUNDARY` via `submitEmploymentCommand` | Owner decides | No |
| `POST /internal/v1/real-work/artifacts/{artifactId}:withdraw` | F5 | New |
| `POST /internal/v1/real-work/events` (`TIMELINE_EVENT`, reason `APPROVAL_EXPIRED`) | Records expiry | New reason code, no new route |
| Notification `approval.decided` from BP to PR | F4 | New, ADR-046 signed workload call |

Identity, rate and tenant rules are those of the existing routes (tenant-scoped reads, signed workload calls for internal routes).

## 8. Classes And Files

| Class | File | Change |
|---|---|---|
| `ProposalApplier` | `src/professional-runtime/proposal_applier.py` (new, pack A) | Section 4.1 mapping; idempotency key `proposal:{invocationId}:{index}` |
| `RealWorkArtifactService` | `src/business-platform/Services/RealWork/RealWorkArtifactService.cs` | `Withdraw(...)`; expiry fold in `Fold(...)` |
| `RealWorkDecisionService` | `.../RealWorkDecisionService.cs` | `Check(...)` returns `APPROVAL_EXPIRED` when `now > approvedAt + window` |
| `ArtifactBindingEvaluator` | `src/constitutional-engine/Evaluators/ArtifactBindingEvaluator.cs` | Accept and surface `APPROVAL_EXPIRED` |
| `ApprovalWindowSettings` | `src/business-platform/` settings (new) | `approvalWindowHours` per plan, default 24, mapped in every environment (the ADR-058 rule, proposed) |
| `ApprovalDecidedNotifier` | `src/business-platform/Services/RealWork/` (new) | F4 push with retry and polling fallback |

## 9. Requirements And Tests

| ID | Requirement | Test and where |
|---|---|---|
| GF-R001 | A DMA proposal maps field by field per 4.1 and BP computes the digest; the same content gives the same digest regardless of property order | `ProposalApplier` unit test and `RealWorkDigest` test, Docker (Python runner and .NET runner) |
| GF-R002 | Registering the same proposal twice returns the same artifact (idempotent) | PR unit test and BP test with PostgreSQL in Docker |
| GF-R003 | An edited proposal has a new digest and a new artifact; the old approval does not apply | BP test, Docker |
| GF-R004 | `ACCEPT_ARTIFACT_VERSION` with a wrong digest is refused (`REAL_WORK_DIGEST_MISMATCH`) | existing decision tests extended, Docker |
| GF-R005 | Scope confirmation before approval is refused | existing test stays green |
| GF-R006 | An approval older than the window gives `APPROVAL_EXPIRED` from `Check` and returns the artifact to `PROPOSED`; execution is refused (level 3 case 7) | new BP and CE tests with a fake clock, Docker |
| GF-R007 | The window is read from settings per plan; a missing setting in an environment fails start-up loudly | settings contract test (ADR-058), Docker |
| GF-R008 | `approval.decided` reaches PR; if the push fails, polling dispatches within the polling interval and never twice | PR test with a failing notifier, Docker |
| GF-R009 | Withdraw moves `PROPOSED` to `SUPERSEDED`; a withdrawn artifact cannot be approved | BP test, Docker |
| GF-R010 | A policy `ALLOW_WITH_CHANGES` or `BLOCK` verdict keeps the artifact from being shown as ready to approve | BP test with a fake policy service, Docker |
| GF-R011 | Only the customer owner or a named delegate may approve; another tenant's artifact is not accessible (404) | existing tenant-isolation tests extended, Docker |
| GF-R012 | The timeline shows one plain sentence per event, including expiry and withdrawal, in the owner's language | timeline tests, Docker |
| GF-R013 | Walkthrough replay: proposal, owner approval by portal, scope confirmation, dispatch refused before and allowed after, on a synthetic customer | acceptance replay in Docker; the result is read from the results file, not the green step |
| GF-R014 | A DMA proposal is stored through `ProposeAsync` as a suggestion item (origin `AGENT`, never applied); it creates **no** WC-170 artifact until the owner approves a version (FD-23) | BP test with PostgreSQL in Docker |
| GF-R015 | Approving an item version creates the WC-170 artifact for that version's content with `APPROVAL` evidence bound to its digest; granting publish authority creates `SCOPE_CONFIRMATION` evidence bound to the same digest; neither is created without the owner's act | BP test, Docker |
| GF-R016 | Editing an approved item creates a new version, a new digest and no inherited approval or scope evidence; publish of the old version is refused (`NOT_APPROVED`, existing code) | existing `AgentOperationService` tests extended, Docker |

## 10. Conformance Cases

Level 3 case 7 (approval arrives after it expired: `expired`, execution refuses) is GF-R006; the code is `APPROVAL_EXPIRED`
here because the repository's decision vocabulary is uppercase and closed. Level 3 case 8 (exception-only auto-approval) is
**deferred** to REQ-10. Level 2 case 10 (approved post edited, then executed: `hash_mismatch`) is group G's pre-flight 1 and uses
`DIGEST_MISMATCH` from the binding check.

## 11. Rollout And Rollback

Rollout follows the existing WC-170 real-work gate (`ReadinessV1` shows `enabled` and `rollbackEpoch`). F2 and F3 ship behind
`approvalExpiry`, off by default,
so existing approvals are unaffected until the flag is turned on per environment. Rollback: turn the flag off; no migration
needs undoing because expiry is evaluated, not stored as a status change that older code cannot read (the expiry event is
an appended timeline record).

## 12. Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| 12.1 | REQ-10 exception-only mode (section 5.1) | Enterprise Architect, Founder |
| 12.2 | Approval window default (24 hours) and per-plan values | Business Architect, Founder after the pilot |
| 12.3 | Whether a delegate (staff member) of the owner may approve DMA artifacts by default | Founder; existing Decision Space rules apply until decided |

Stop and raise a blocker if any design lets DMA supply a digest, lets an artifact execute without both decisions, or lets an
approval cover a changed text.

## 13. Done Oracle

Pack F is built when GF-R001 to GF-R013 pass in Docker at the recorded head, the existing WC-170 decision and binding tests
stay green, the expiry flag is off by default, and a synthetic-customer replay shows dispatch refused before and allowed after
both decisions. Nothing is deployed without a separate Founder start.
