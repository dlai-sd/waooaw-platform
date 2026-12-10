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
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) items 10 and 17 to 18 as far as they touch this pack, sections 3.3 and 3.11; [BA batch 2](dma-mesh-ba-batch-2-2026-12-10.md) section 2; ADR-071, PROPOSED, taken in the Founder's role pending his confirmation). Requirements: 31 (GF-R001 to GF-R031) |

## 1a. Updates After The Office Sessions (2026-12-10, batch 3)

| # | Change | Source |
|---|---|---|
| U1 | **Exception-only approval (REQ-10) is deferred**, not an ADR. This pack keeps explicit owner approval for every proposal; the EA's conditions S1 to S6 are recorded in the EA batch 2 record section 3 for a later change | EA batch 2 |
| U2 | **Artifact types and approval classes follow the closed list of 18 proposal kinds** (ADR-071): the kind is the artifact type, the payload type travels inside the exact `Content`; section 4.3 gives the class per kind | EA batch 3 item 10, section 3.3 |
| U3 | **A cross-post is two items** (one artifact per platform, account and time, REQ-12 C2 and C5); a batch tap from the digest records one `APPROVAL` and one `SCOPE_CONFIRMATION` per item, never one record for several artifacts. Skill 5's "one approval" is one **tap**, not one record | EA batch 3 items 10 and 18, sections 3.3 and 3.11 (c) |
| U4 | **The window is 24 hours for an offer, for a reply and for every email send** (until the Founder names a window for an offer and an email: batch 3 Q4 routed; BA launch default, to be confirmed by the Founder-in-role); a Winner email sequence plan keeps the 72-hour plan window but **each send is approved separately** and re-checks the offer at dispatch (`offer.terms`). This supersedes the 72-hour working value of wave 4 G15-7 | EA batch 3 item 10; BA batch 2 section 2 (PC-12) |
| U5 | **The stricter reading is confirmed** for skills 2, 5, 11 and 11c: skill 2 "exception-only approval" cannot be built at launch (each post is its own item with both owner acts); skill 11c "wins automatically" cannot be built (a rotation or any budget or creative change is a successor and never eligible for a standing rule); **a pause caused by a stop rule the owner approved inside the artifact, by the kill switch, an Emergency Stop or expiry is the execution of the approved artifact, not a new approval**; a discretionary pause or any budget change a skill proposes is its own approval and a successor | EA batch 3 items 17, 18, 30, section 3.11 |
| U6 | Add requirements GF-R026 to GF-R031 (section 9) | this update |

## 2. The Finding That Shapes This Pack

The mesh blueprint proposed a new approvals service (`POST /internal/v1/approvals`, `ArtifactApprovalService`). **That is
mostly already built.** WC-170 delivered, in Business Platform (BP) and the Constitutional Engine (CE), a locked-artifact
lifecycle with an exact digest, two separate customer decisions, a binding check before execution and an append-only timeline.
This pack therefore **reuses it**, maps a DMA proposal onto it, and adds only what is genuinely missing: an expiry on
approval, a clear event to the dispatcher, and a decision on exception-only mode. The blueprint page's group F row is out of
date and is corrected when the Founder next lets the pages change.

The blueprint page's group F row and the packs F and K as first written assumed the WC-170 lifecycle alone. See decision FD-23 in
[dma-mesh-decision-record.md](dma-mesh-decision-record.md) and the reconciliation addendum in section 2a below.

## 2a. Reconciliation (FD-23 as corrected by REQ-12): The Owner's Record Is The Agent Operation Item, With Two Owner Acts

A second built lifecycle exists: WC-174's Agent Operation items in `src/business-platform/Services/AgentOperation/`
(`AgentOperationService`: `ProposeAsync` (the agent intake: up to 100 `OperationProposal` per call, stored as a suggestion, never applied), `ApproveAsync` with `ApprovedVersionNo`, `MoveAsync`, `PublishAsync`; states
`PROPOSED, DRAFT, APPROVED, SCHEDULED, PUBLISHED, PUBLISH_FAILED`). The owner sees and approves **these**.

**Decided 2026-12-10 by the Enterprise Architect's single-pass session** ([dma-mesh-ea-decisions-2026-12-10.md](dma-mesh-ea-decisions-2026-12-10.md)):
**REQ-12 is ACCEPT WITH CONDITIONS, with the first mapping's scope part REJECTED.** The item approval may be the `APPROVAL`
decision. The standing `PublishAuthority` may **not** be the `SCOPE_CONFIRMATION`: it is a per-relationship boolean set before any
artifact exists, with no digest, Decision Space version, target or evidence. Scope is confirmed by a **separate per-artifact act
of the owner or a named delegate at scheduling (or publish now)**. The corrected mapping (conditions C1 to C12 of the session record):

| Step | Owner-facing (WC-174, built) | CE-binding (WC-170, built) | Rule |
|---|---|---|---|
| DMA proposal arrives | `ProposeAsync(caller, OperationProposal[])` stores the proposal as a suggestion item with origin `AGENT`, a source reference, a reason and a confidence; allowed kinds `EVENT, PLAN_NODE, CONTENT, PROFILE_LABEL, FINDING, DIGEST, GOAL` | none yet | `ProposalApplier` calls a new BP internal route that creates the item; it no longer calls `ARTIFACT_PROPOSAL` first |
| Owner approves (act 1) | `ApproveAsync(itemId, version)`: state `APPROVED`, `ApprovedVersionNo` set | **In the same owner act** BP calls `RealWorkArtifactService.Propose` with `Content` = the canonical JSON of **exactly what the executor will send** (the exact text published, the platform, and every media asset as `{assetId, digest}`), computes the digest itself (`RealWorkDigest.Of`), stores the link `(tenant, relationship, itemId, approvedVersionNo) → (artifactId, digest)`, and records `APPROVAL` through `RealWorkDecisionService` with the real participant as actor (C1 to C4, C11) | The item is not schedulable and not shown as approved until the artifact link and evidence exist; a CE failure leaves a retriable "approval is being recorded" state with deterministic command ids |
| Scope (act 2) | The owner or delegate confirms **this** artifact on **this** platform, account and time (`MoveAsync` or publish now); the card shows "Approved" and "Confirmed to publish on (account) at (time)" as two labelled steps (C12) | `ConfirmScopeAsync` records `SCOPE_CONFIRMATION` bound to artifact id, digest, the server-read Decision Space version, platform, account id and the scheduled window (C4, C5) | A system actor never creates either record; a slot the planner writes is a proposal until confirmed, singly or in a batch from the digest with one record per slot (C6) |
| Permission | `state.PublishAuthority` stays a **permission gate** | Grant and revoke are recorded as CE evidence (actor, Decision Space version, time); re-read at dispatch; revocation halts any pending publish (C8) | Never evidence of scope |
| Publish | `PublishAsync` | **Before the provider call** `RealWorkDecisionService.Check` and CE `REAL_WORK_EXECUTE_STEP` with both evidence ids; today `PublishAsync` calls neither (C7) | New hold reason `SCOPE_TARGET_CHANGED` if the account or window moved (C5) |
| Edit or undo | `EditAsync` creates a new version; undo never reapplies approval | new digest, new artifact, no inherited approval or scope (C10) | Test covers edit, undo and re-approve |
| Expiry | `IsApproved` has no expiry today | `APPROVAL_EXPIRED` for an approval or scope confirmation older than its window (C9; FD-4) | Returns the item to "needs approval" |

Constitutional Engine hardening that the session requires (needs its own Work Contract): **CE-1** `ArtifactBindingEvaluator`
requires `ApprovalType = CustomerExplicit`, `DcmCategory = DeterministicRequired` and a present `actorId` for decision actions;
**CE-2** it looks up both evidence ids in the CE evidence store and checks existence, tenant and contract, action types, digest,
Decision Space version and window; **CE-2 is required before `PublishSandboxOnly` is lifted** (FA-3); **CE-3** a
`CSAM_DETECTED` event type (pack E). Today the evaluator accepts any two distinct GUIDs.

Packs F, K and G now bind on this corrected mapping; the requirement tables carry GF-R014 to GF-R031.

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
| `kind` (one of the 18 closed kinds of ADR-071, for example `CONTENT`, `MESSAGE_REPLY`, `CAMPAIGN_BRIEF`) | `ArtifactType` | The kind, upper snake case, 3 to 64 characters (`^[A-Z][A-Z0-9_]{2,63}$`). The payload type (for example `POST`, `HOLDING_STATEMENT`) travels inside the exact `Content`, so the digest covers it. A kind outside the list is refused (`DMA_PROPOSAL_KIND_UNKNOWN`) and a dormant kind is refused (`KIND_NOT_ENABLED`); a new kind is an addendum to ADR-071 |
| `content` | `Content` | The exact JSON the executor will use. Nothing outside it is executed |
| `summary` | `PlainLanguageSummary` | One plain sentence in the owner's language and the house voice (TB-11) |
| `limitations[]` | `Limitations` | Carries DMA's honest limits and any policy `ALLOW_WITH_CHANGES` notes |
| `authorityBoundary` | `AuthorityBoundary` | What the action is allowed to touch |
| `supersedes` | `SupersedesArtifactId` | Set when DMA rewrites after a policy change or owner edit; the owner approves again |
| hash | Computed by BP | `digest` is computed by `RealWorkDigest.Of(Content)`. DMA never supplies it, so DMA cannot claim an approval it did not get |

Digest format: BP and CE use bare lowercase hex. The adapter envelope uses `sha256:<hex>`. The conversion is
`"sha256:" + hex` and happens only in `ProposalApplier`; nowhere else.

### 4.3 Approval class per kind (ADR-071)

| Kind | Route | Owner acts and class |
|---|---|---|
| `EVENT`, `PLAN_NODE`, `CONTENT`, `PROFILE_LABEL`, `FINDING`, `DIGEST`, `GOAL` | owner item | As today: a post and a reply 24 hours, a content calendar 72 hours (F3) |
| `PREDICTION`, `LESSON` | ledger | None; never on the calendar (ADR-068) |
| `MESSAGE_REPLY` | owner item, then artifact | Both owner acts; 24-hour class |
| `MESSAGE_OUTBOUND` | owner item, then artifact | Both owner acts for every send; 24-hour class (email: until the Founder names the window); purpose-specific live consent; never a standing rule |
| `OFFER` | owner item | Advisory; the owner's figures only; 24-hour class unless the Founder names another; on approval the platform writes an `approved_offers` entry, the base of `offer.terms` |
| `CAMPAIGN_BRIEF` | owner item | Advisory; 72-hour class (FD-4) |
| `SPEND_PLAN` (dormant) | owner item, then artifact | Both owner acts; every change a successor; never a standing rule; dormant until the E3 flag, the Founder's acceptance of the boost memo and counsel CB-2 and CB-4 |
| `BOOKING_REQUEST` (dormant) | owner item, then artifact | Both owner acts; 24-hour class; dormant until the E4 flag and the merchant-account decision |
| `HANDOVER`, `LEAD_TRANSITION`, `CONTACT_FACT` | group J (pack J section 5.2) | No approval class: internal state or an owner alert; closed when the owner acts, validated by `LeadCaseService`, or correctable by the owner |

### 4.2 Policy verdict against the digest

Group I stores its verdict against the artifact digest and the rule-set version. An artifact with no current `ALLOW` is not
shown for approval as ready, and an executor refuses it (group G pre-flight 2). A text change makes a new artifact and a new
digest, so a stale verdict can never cover an edited text.

## 5. What Is New

| # | Change | Why it is needed | Owner |
|---|---|---|---|
| F1 | `ProposalApplier` mapping and idempotent `ARTIFACT_PROPOSAL` call (section 4.1) | Joins pack A to the existing lifecycle | PR |
| F2 | **Approval expiry.** An approval older than its window does not authorize execution. `Check(...)` returns `APPROVAL_EXPIRED`; the artifact returns to `PROPOSED` for a fresh decision | Level 3 case 7: an old yes is not a new yes. Offers and prices change | BP, CE |
| F3 | Approval window setting: `dma_approval_window_hours` per plan, **24 for posts, replies, offers and every email send, 72 for a campaign brief, a content calendar or a sequence plan** (FD-4; BA batch 2 section 2). The 24-hour class for an offer and an email holds until the Founder names a window (batch 3 Q4) | Needed for F2 | BP settings (per-environment settings policy) |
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
| GF-R015 | Approving an item version creates, in the same owner act, the WC-170 artifact whose `Content` is the canonical JSON of exactly what the executor will send (text, platform, every media asset as `{assetId, digest}`), computes the digest in BP from the stored approved row (never a client value), stores the link `(tenant, relationship, itemId, approvedVersionNo) → (artifactId, digest)`, and records `APPROVAL` through `RealWorkDecisionService`; changing any byte of text or any media digest changes the digest (C2) | BP test, Docker |
| GF-R017 | `SCOPE_CONFIRMATION` comes only from the owner's or delegate's separate per-artifact act, never from `PublishAuthority` and never from a system actor; it binds artifact id, digest, server-read Decision Space version, platform, account id and window (C1, C4, C5) | BP test, Docker |
| GF-R018 | Approval and scope are refused for agent, steward and system audiences; `ApprovalType.CustomerExplicit` is sent only for these human acts; an empty, stub-suffixed or unknown evidence id never locks or confirms (C3) | BP and CE gateway tests, Docker |
| GF-R019 | A changed account or a moved slot outside the confirmed window gives `SCOPE_TARGET_CHANGED` and needs a fresh owner act; a changed Decision Space version gives `SCOPE_CONFIRMATION_STALE` (C5) | BP test, Docker |
| GF-R020 | A slot the planner writes is not publishable until the owner or delegate confirms it, singly or in a batch from the digest with one record per slot; a system actor can only trigger `PublishAsync` for a slot that already has both records (C6) | BP test, Docker |
| GF-R021 | `PublishAsync` calls `RealWorkDecisionService.Check` and CE `REAL_WORK_EXECUTE_STEP` with both evidence ids before `connections.PublishAsync`; existing guards stay (C7) | `AgentOperationService` tests extended, Docker |
| GF-R022 | `PublishAuthority` grant and revoke are recorded as CE evidence, re-read at dispatch, and revocation halts any pending publish (C8) | BP and CE tests, Docker |
| GF-R023 | An approval or a scope confirmation older than its window is refused at publish and returns the item to "needs approval" (C9; FD-4) | fake-clock test, Docker |
| GF-R024 | The item is not schedulable and not shown as approved until the artifact link and `APPROVAL` evidence exist; a CE failure leaves a retriable state with deterministic command ids; replay returns the same artifact and evidence (C11); the card shows two labelled steps (C12) | BP test and a screen test, Docker |
| GF-R025 | CE-1 and CE-2: the evaluator requires `CustomerExplicit`, `DeterministicRequired` and an `actorId` for decision actions, and for execution looks up both evidence ids and checks existence, tenant, action types, digest, Decision Space version and window | CE tests, .NET Docker runner (required before `PublishSandboxOnly` is lifted) |
| GF-R016 | Editing an approved item creates a new version, a new digest and no inherited approval or scope evidence; publish of the old version is refused (`NOT_APPROVED`, existing code) | existing `AgentOperationService` tests extended, Docker |
| GF-R026 | `ProposalApplier` maps only the 18 closed kinds of ADR-071 to an `ArtifactType` and carries the payload type inside the exact `Content`; an unknown kind is refused with `DMA_PROPOSAL_KIND_UNKNOWN` and a dormant kind (`SPEND_PLAN`, `BOOKING_REQUEST`) with `KIND_NOT_ENABLED`, creating no artifact | `ProposalApplier` unit test, Python Docker |
| GF-R027 | A cross-post is two items, each with its own artifact, digest, account and time; a batch tap from the digest records one `APPROVAL` and one `SCOPE_CONFIRMATION` per item and never one record for several artifacts | BP test over a two-platform fixture, Docker |
| GF-R028 | The approval window is 24 hours for `MESSAGE_REPLY`, `MESSAGE_OUTBOUND` (every email send), `OFFER` and `BOOKING_REQUEST` and 72 hours for `CAMPAIGN_BRIEF` and a sequence plan; each send of a sequence is approved separately and re-checks `offer.terms` at dispatch | settings and expiry test with a fake clock, Docker |
| GF-R029 | Approving an `OFFER` item makes the platform write an `approved_offers` entry; a skill never writes it, and an offer change needs a fresh approval | BP test, Docker |
| GF-R030 | A pause caused by a stop rule inside the approved artifact, the kill switch, an Emergency Stop or approval expiry executes the approved artifact and needs no new approval; a discretionary pause or a budget or creative change proposed by a skill is its own item, a successor with new owner acts | BP and executor pre-flight test, Docker |
| GF-R031 | No kind is eligible for a standing rule at launch (FD-3); `MESSAGE_OUTBOUND`, `SPEND_PLAN` and `BOOKING_REQUEST` are never eligible, and a skill 2 calendar post and a skill 11c rotation each need both owner acts | BP approval-class test over the kind table, Docker |

## 10. Conformance Cases

Level 3 case 7 (approval arrives after it expired: `expired`, execution refuses) is GF-R006; the code is `APPROVAL_EXPIRED`
here because the repository's decision vocabulary is uppercase and closed. Level 3 case 8 (exception-only auto-approval) is
**deferred** to REQ-10. Level 2 case 10 (approved post edited, then executed: `hash_mismatch`) is group G's pre-flight 1 and uses
`DIGEST_MISMATCH` from the binding check.

## 11. Rollout And Rollback

Rollout follows the existing WC-170 real-work gate (`ReadinessV1` shows `enabled` and `rollbackEpoch`). F2 and F3 ship behind
`dma_approval_expiry_enabled`, off by default,
so existing approvals are unaffected until the flag is turned on per environment. Rollback: turn the flag off; no migration
needs undoing because expiry is evaluated, not stored as a status change that older code cannot read (the expiry event is
an appended timeline record).

## 12. Open Decisions And Stops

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

## 13. Done Oracle

Pack F is built when GF-R001 to GF-R031 pass in Docker at the recorded head, the existing WC-170 decision and binding tests
stay green, the expiry flag is off by default, and a synthetic-customer replay shows dispatch refused before and allowed after
both decisions. Nothing is deployed without a separate Founder start.
