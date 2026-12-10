# Group G Build Pack: Executors (Instagram Publish First)

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-group-g-executors-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 (batch 2, pack G) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation, provider connection or publication is authorized |
| Reader | Platform IT Expert (INST-010) |
| Scope of this pack | The shared executor frame and the **first** executor, `instagram.post_content`. Owner-approved reply executors and boost executors are named in section 12 and get their own packs |
| Parent documents | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md) section 8.2 to 8.3; [dma-mesh-decision-record.md](dma-mesh-decision-record.md) FD-2, FD-10, FD-12, FD-23, FD-24; DMA publication contract (`dma-content-and-social-publication-solution-contract.md` sections 8.1 to 8.4); packs F, H, I, K, M |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) item 7; ADR-069, PROPOSED, taken in the Founder's role pending his confirmation). Requirements: 31 (GG-R001 to GG-R031) |

## 1a. Updates After The Office Sessions (2026-12-10, batch 3)

Sources: the Platform IT Expert facts record (Meta documentation fetched 2026-12-10, marked verified or secondary there), ADR-063 (PROPOSED), the Enterprise Architect batch 2 record.

| # | Change | Source |
|---|---|---|
| U1 | **The built Meta connection cannot publish or read Instagram.** It requests three Page scopes only; `instagram_basic` and `instagram_content_publish` are never requested or stored, so the statement in section 2 that the interface "already reports `META_INSTAGRAM`" is true of the code but **unreachable**. A **scope-extension step**, owner re-consent and the tester app are a missing build item (new first Work Component of this pack). Needed scopes: `instagram_basic`, `instagram_content_publish`, `pages_read_engagement`, `pages_show_list`, plus `ads_management` or `business_management` when the Page role came through a Business Manager; the user needs `MANAGE` or `CREATE_CONTENT` on the Page | IT Expert facts G2, G3 |
| U2 | **Graph version: target v27.0** (released 2026-11-04; v25.0 the fallback). v21.0 expires **2027-01-21**; Meta then silently re-routes calls. The live pin is a **Terraform literal** (`provider-credentials.tf` about line 51), with two more pins (`web/lib/marketing-server.ts` and the Terraform test) and a silent fallback in `From()`. Draft Work Contract: [the Graph move specification](dma-mesh-spec-graph-version-move.md) (a story of WC-213) (10 requirements). A required key needs Founder-authorized values in all three settings files in the same change | IT Expert facts G15, G17 |
| U3 | **Delivery URL is multi-fetch**, not single use (section 5 corrected) | IT Expert facts G5 |
| U4 | Facts to seed the capability rule set, with the fetch date and a rule-set expiry so a stale limit raises `CAPABILITY_STALE`: images **JPEG only**, 8 MB, aspect 4:5 to 1.91:1, 320 to 1440 px; reel 3 s to 15 min, 300 MB; caption 2,200 characters, 30 hashtags, 20 mentions; carousel up to 20; **50 posts per 24 hours** (Meta's own pages disagree between 50 and 100: use 50 and read the live quota); 400 containers per 24 hours; a container lives 24 hours (after `EXPIRED` a resume creates a **new** container and a new intent step) | IT Expert facts G4, G6 |
| U5 | Status polling once a minute for at most five minutes (statuses `IN_PROGRESS`, `FINISHED`, `ERROR` with subcode, `EXPIRED`, `PUBLISHED`); read status for images too. `media_publish` returns the **media id only**: a follow-up read gets the permalink and time; a `config_issue` (`CAPTION_NOT_ATTACHED`, `USER_TAGGING_FAILURE`) is `RECONCILING` with the reason shown, not plain success | IT Expert facts G7, G9 |
| U6 | **Page Publishing Authorization or two-factor missing** maps to `ACCOUNT_UNSUPPORTED` with the owner message "complete Page Publishing Authorization". **AI disclosure**: set `is_ai_generated=true` on containers whose assets the platform generated (the policy is the Founder's) | IT Expert facts G11, G12 |
| U7 | **Live publishing needs App Review** (`instagram_basic` also needs review) and **Business Verification** for Advanced Access; submissions in progress are limited to three; the screencast must show a photo post published to the feed. Open items for the first Demo proof: token type (Page or User), fetch timing and retries, visibility of a tester's post, idempotency of `media_publish` | IT Expert facts G16, G18 |
| U8 | **Executors are operations on `ICustomerConnectionInterface` in Business Platform, not gateway tools.** No provider call runs without a Constitutional Engine decision id (a contract test); the provider-facing intent is owned by BP (read of the publication contract's invariant 3); pre-flight 6 reads the kill switch fail-closed. **Decision point: keep or exit Key Vault custody before `PublishSandboxOnly` is lifted for any pilot owner** | ADR-063 |
| U9 | Add requirements GG-R021 to GG-R025 | this update |
| U10 | **`SandboxGuard` generalises the sandbox limit.** One `SandboxGuard.Check(family, targetKind, targetRef)` at pre-flight 5 of every executor, refusing with `SANDBOX_ONLY`. Families: `META_PUBLISH` (today's `PublishSandboxOnly` and `SandboxAccountIds`, unchanged and aliased), `GOOGLE_PROFILE` (target kind `GBP_LOCATION`), `EMAIL` (`RECIPIENT_DOMAIN` or address hash), `ADS` (`AD_ACCOUNT`), `PAYMENT` (`PAYEE_ACCOUNT`, test mode only), `MESSAGING` (`ACCOUNT` or `NUMBER`). On by default per family and environment; an absent or unreadable setting means on; entries are opaque ids or hashes; only the Founder changes an entry or lifts a family, each change written as CE evidence; the lift is per family, per relationship and per environment, only after CE-2, the custody keep-or-exit decision and a named pilot owner (FA-3); spend and payment also stay in provider test mode until the Founder starts live | EA batch 3 item 7, section 3.2 (a); ADR-069 decision 3 |
| U11 | **One CE action type for every executor call:** `REAL_WORK_EXECUTE_STEP` with a required, closed `operation` field. No executor mints its own action type, because `ArtifactBindingEvaluator` returns Allow for an unknown type. The admitted operations (ADR-069 decision 1) are `gbp.post.create`, `gbp.profile.update`, `gbp.review.reply`, `email.send`, `meta.ads.boost.create`, `.activate`, `.pause`, `meta.ads.budget.update`, `booking.hold`, `.confirm`, `.cancel`, `payment.link.create`, `instagram.comment.reply`, `facebook.comment.reply`, `meta.private_reply.send`, `instagram.dm.reply`, `facebook.messenger.reply`, `whatsapp.session.reply`, `whatsapp.template.send`, each with one closed effect class (`PUBLIC_POST`, `PUBLIC_RECORD_EDIT`, `PUBLIC_REPLY`, `DIRECT_MESSAGE`, `SPEND`, `MONEY_REQUEST`, `RESERVATION`); a public reply counts. The owner acts keep `EMPLOYMENT_ACCEPT_ARTIFACT_VERSION` and `EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY`. New evidence-only types: `EXECUTOR_PERMISSION_GRANT`, `EXECUTOR_PERMISSION_REVOKE`, `KILL_SWITCH_SET`, `KILL_SWITCH_CLEAR`, `SPEND_HALT_RECORDED`. **CE-4** (Constitutional Engine owner): deny a missing or unlisted `operation` | EA batch 3 item 7, section 3.2 (b); ADR-069 decisions 1 and 2 |
| U12 | **One narrow interface per family over one custody component** (working names `IGoogleProfileConnection`, `IEmailConnection`, `IAdsConnection`, `IBookingPaymentConnection`, `IMessagingConnection`; the Platform IT Expert may rename), so a custody swap is proved family by family. `ICustomerConnectionInterface` of section 4.2 is not grown to cover them. No family member returns a key, token, vault path or webhook secret | EA batch 3 item 7, section 3.2 (d); ADR-069 decision 4 |
| U13 | **Named pause exception (severable; needs the Founder's separate acceptance of ADR-069 decision 6).** While the Constitutional Engine is unavailable only `meta.ads.boost.pause` at the provider and local cancellation of queued sends may run, only when the trigger is already latched in BP (customer Emergency Stop, Founder kill switch, a stop rule inside the approved artifact, approval expiry, revoked connection or access, spend discrepancy, the fail-safe halt itself). The pause cites the CE decision id of the approved create, can only set paused, and a durable `safe_direction_journal` row is written before the call; `SPEND_HALT_RECORDED` goes to CE on recovery, in order, before any other operation. A discretionary owner pause is not included (she has the Emergency Stop). **If the Founder declines, the stricter rule stands:** no provider call without a CE decision id, including a pause | EA batch 3 item 7, section 3.2 (c); ADR-069 decision 6 |
| U14 | Add requirements GG-R026 to GG-R031 and amend GG-R011, GG-R013, GG-R018, GG-R020 and GG-R025 | EA batch 3 item 7 |

| ID | Requirement | Test and where |
|---|---|---|
| GG-R021 | The Meta connect flow requests the extra scopes only through an explicit owner re-consent step; an existing Page-only connection reports no `META_INSTAGRAM` until it is upgraded | connection service tests, .NET Docker runner |
| GG-R022 | The capability rule set carries its fetch date and an expiry; an expired rule set raises `CAPABILITY_STALE` | rule-set test, Docker |
| GG-R023 | After the container is `EXPIRED` a resume creates a new container and a new intent step and never reuses the old id | fake Graph client test, Docker |
| GG-R024 | A missing Page Publishing Authorization maps to `ACCOUNT_UNSUPPORTED` with the owner message; `config_issue` is `RECONCILING` with the reason shown | adapter test, Docker |
| GG-R025 | No provider call runs without a Constitutional Engine decision id (contract test over every provider-facing method); the only exception is the one named safe-direction pause path of U13, present only if the Founder accepts ADR-069 decision 6, and a second test proves no other operation uses it | contract test, Docker |
| GG-R026 | Every executor calls `SandboxGuard.Check(family, targetKind, targetRef)` before any provider client; a missing, absent or unreadable setting means the guard is on, and a lift of one family never lifts another | executor contract test over every family, Docker |
| GG-R027 | `REAL_WORK_EXECUTE_STEP` carries a required closed `operation` field from the admitted list of U11 and each operation maps to exactly one closed effect class; a missing or unlisted `operation` is denied by `ArtifactBindingEvaluator` (CE-4) | CE evaluator tests and an operation registry test, Docker |
| GG-R028 | The evidence-only action types `EXECUTOR_PERMISSION_GRANT`, `EXECUTOR_PERMISSION_REVOKE`, `KILL_SWITCH_SET`, `KILL_SWITCH_CLEAR` and `SPEND_HALT_RECORDED` are written through `RecordEvidence` and execute nothing | CE evidence tests, Docker |
| GG-R029 | Each executor family has its own narrow interface over one custody component, and a reflection test over every type of the connections namespace finds no member that returns a key, token, vault path or webhook secret | reflection test, .NET Docker runner |
| GG-R030 | A safe-direction pause (U13) runs only for `meta.ads.boost.pause` or local cancellation of queued sends, only for a latched trigger, cites the approved create's CE decision id, can only set paused and writes a durable `safe_direction_journal` row before the provider call; a discretionary owner pause is refused while CE is unavailable | pause path test with a fake provider and a fake CE outage, Docker |
| GG-R031 | `SPEND_HALT_RECORDED` is submitted to CE on recovery in journal order before any other operation, with the delay recorded, and a journal row not submitted within the bounded time raises an alert to the platform owner | journal recovery test with a fake clock, Docker |

## 2. The Finding That Shapes This Pack

The executor frame is **already specified and partly built**; the mesh must not redefine it.

- **Specified:** the accepted DMA publication contract (section 8) defines the closed tool operations
  (`instagram.post_content`, `instagram.get_publish_status`, `instagram.delete_content`, and the Facebook and analytics set), the
  `SocialToolContextV1` envelope, the result set (`ACCEPTED`, `PROCESSING`, `PUBLISHED`, `FAILED`, `OUTCOME_UNKNOWN`), the closed
  error set, the publication state machine (`REQUESTED … DELETED`), idempotency and correction rules.
- **Built:** BP publishes an approved Agent Operation item through `ICustomerConnectionInterface.PublishAsync` (text posts to a
  Facebook Page, live for testers), with `PublishAuthority`, `PublishSandboxOnly` and `SandboxAccountIds` guards and
  `ConnectionNeedsRepairException` handling (`AgentOperationService.PublishAsync`, `ProviderCustodyConnectionInterface`).
- **Not built:** Instagram **media** publishing. `InstagramAdapter` only reads media (`ReadInstagramMediaAsync`);
  `IMetaGraphClient.PublishAsync(pageId, token, message)` posts text only; `ProviderCustodyConnectionInterface` already reports
  a `META_INSTAGRAM` connection when the scope `instagram_content_publish` is granted.

So "an executor" here means: **a new operation on the existing connection interface and adapter, called from the existing
publish path**, not a new service. The pre-flight is the sum of checks already owned by packs F, H, I, K and M, run in one order.

**ADR-069 (PROPOSED, taken in the Founder's role pending his confirmation) fixes the frame for the executors that follow** (E1 Google profile, E2 email, E3 ads and boost, E4 booking and payment, E5 replies and messages): one CE action type (`REAL_WORK_EXECUTE_STEP` with a closed `operation`, U11), one `SandboxGuard` for all families (U10), one narrow interface per family over one custody component (U12), and the named pause exception only if the Founder accepts decision 6 (U13). Each executor still has its own pack, flag and fake provider client first.

## 3. Pre-Flight, In Order

Every executor runs these seven checks. A failure stops the action, writes a timeline event and tells the owner once (pack N).

| # | Check | Owner of the rule | Code on failure |
|---|---|---|---|
| 1 | The item version is approved and equals the version being published; `RealWorkDecisionService.Check(...)` is clean for the artifact digest, **with both** the `APPROVAL` and the per-artifact `SCOPE_CONFIRMATION` records (REQ-12), and the CE `REAL_WORK_EXECUTE_STEP` accepts both evidence ids. **`PublishAsync` does not call `Check` or the CE today; it must before `connections.PublishAsync`** (condition C7) | Pack F (FD-23 as corrected) | `NOT_APPROVED`, `DIGEST_MISMATCH`, `APPROVAL_EXPIRED`, `APPROVAL_MISSING`, `SCOPE_CONFIRMATION_MISSING`, `SCOPE_CONFIRMATION_STALE` |
| 2 | A current policy verdict `ALLOW` exists for the digest, and the dynamic checks pass now | Pack I | `policy_blocked`, `window_closed`, `consent_missing` |
| 3 | Any cost has a valid reservation | Pack M | `allowance_reached`, `estimate_expired` |
| 4 | The connection is `READY` for publishing with the `forPublish` scopes | Pack H | `needs_connection`, `scope_missing`, `needs_repair`, `revoked` |
| 5 | The slot is allowed: caps, quiet window, minimum gap, the `SandboxGuard` check for the family and target (U10), **and the scope target equals the confirmed target** (same platform, same connected account id, time inside the confirmed window); `PublishAuthority` is re-read and still granted | Pack K, pack F and FD-24 | `cap_reached`, `quiet_hours`, `conflict`, `SANDBOX_ONLY`, `SCOPE_TARGET_CHANGED`, `PUBLISH_AUTHORITY_MISSING` |
| 6 | No kill switch is set for this skill or relationship (FD-11) and no emergency stop is recorded | Platform setting, DC-4 | `kill_switch`, `STOPPED` |
| 7 | The idempotency key has not already succeeded; a repeat returns the original receipt | This pack | none (returns the receipt) |

The Constitutional Engine validation of ADR-042 runs in the same pipeline and is final (FD-17).

## 4. The Executor Contract

### 4.1 Operations (closed; from publication contract 8.2)

| Operation | Purpose | Result set |
|---|---|---|
| `instagram.post_content` | Create, process and publish one exact Instagram rendering | `ACCEPTED`, `PROCESSING`, `PUBLISHED`, `FAILED`, `OUTCOME_UNKNOWN` |
| `instagram.get_publish_status` | Reconcile the container or media for the original intent; never accepts new content | `PROCESSING`, `PUBLISHED`, `FAILED`, `NOT_FOUND_UNPROVEN`, `OUTCOME_UNKNOWN` |
| `instagram.delete_content` | Delete one exact published object when supported and separately authorized. **Held:** ADR-069 does not admit any deletion (each needs its own addendum), so this operation stays specified and is not enabled | `DELETE_ACCEPTED`, `DELETED`, `DELETE_UNSUPPORTED`, `FAILED`, `OUTCOME_UNKNOWN` |

### 4.2 Connection interface extension (the only place a provider is touched)

`ICustomerConnectionInterface` (`AgentOperationPorts.cs`) gains, with no member that returns a key:

```csharp
Task<PublicationReceipt> PublishMediaAsync(PublicationRequest request, CancellationToken ct);
Task<PublicationStatus> GetPublishStatusAsync(PublicationLookup lookup, CancellationToken ct);
Task<DeleteReceipt> DeleteAsync(DeleteRequest request, CancellationToken ct);
```

`PublicationRequest` carries: `TenantId`, `ActorId` (the system actor for scheduled runs), `ConnectionId`, `ItemId`,
`ItemVersion`, `ArtifactDigest`, `Channel`, `Rendering` (caption, media kind, ordered asset delivery references and digests),
`IdempotencyKey`, `CanonicalRequestDigest`, `Deadline`. `PublicationReceipt` returns only: state, opaque provider correlation,
opaque publication reference, verified published time and receipt digest. A provider payload never leaves the adapter.

### 4.3 Instagram flow (first executor)

1. Validate the rendering against the capability profile (caption length, media kind and size, aspect ratio, account type). The
   limits are **rule-set data re-read from the provider's current documentation at build time**, not constants (open item 13.1).
2. Obtain a time-limited public HTTPS delivery URL for each asset (section 5). The URL expires within 15 minutes and is single use.
3. Create the media container (`POST /{ig-user-id}/media`) and **store the container id before anything else** under the intent.
4. For video, poll the container status until `FINISHED` or a bounded timeout; a timeout enters `RECONCILING`.
5. Publish the container (`POST /{ig-user-id}/media_publish`). Before this call, **read the container status**: if it is already
   `PUBLISHED`, record the receipt and do **not** call publish again.
6. On success record the media id, permalink, verified time and receipt digest, then settle cost (pack M) and write the timeline
   event.
7. On a failure after step 3, resume from the stored container id; the first step is never repeated (level 2 case 12).

## 5. Asset Delivery To The Provider

Instagram fetches media from a URL. The platform therefore needs a **delivery URL service**:

| Rule | Value |
|---|---|
| Source | The asset store of the approved rendering; only the exact asset digests of the approved version |
| URL | HTTPS, random unguessable path, no customer or tenant name in it |
| Lifetime | **Hypothesis to prove on Demo**: Meta states only that the image must be public at the time of the attempt, with no stated fetch count, retry or timing. Build it **multi-fetch**: valid from container creation until the container status is `FINISHED` or `PUBLISHED` or a failure, never past the 24-hour container life, revoked on settle. "Single use, 15 minutes" is not assumed |
| Content check | Type and size match the approved digest before the URL is issued; mismatch refuses publication |
| Logging | The URL is logged by digest only |

It is a small BP service (`MediaDeliveryUrlService`) beside the asset store. It holds no provider credential.

## 6. State

The publication state machine of the publication contract (8.3) applies unchanged:

```
REQUESTED → VALIDATING → BLOCKED | ACCEPTED | CANCELLED
ACCEPTED → DISPATCHING | CANCELLED | STOPPED
DISPATCHING → RECONCILING | PUBLISHED | FAILED | STOPPED
RECONCILING → PUBLISHED | FAILED | OUTCOME_UNKNOWN | STOPPED
PUBLISHED → CORRECTION_REQUIRED | DELETE_PENDING
DELETE_PENDING → DELETED | RECONCILING | FAILED | STOPPED
```

A timeout or disconnect enters `RECONCILING`; blind retry is prohibited. `OUTCOME_UNKNOWN` stays visible to the owner and blocks a
replacement publication unless a non-publication proof exists. A **spending** executor (boost) never retries automatically.
The Agent Operation item keeps its own states (`SCHEDULED`, `PUBLISHED`, `PUBLISH_FAILED`); the mapping is:
`PUBLISHED` to `PUBLISHED`; `FAILED` to `PUBLISH_FAILED`; `RECONCILING` and `OUTCOME_UNKNOWN` leave the item `SCHEDULED` with the
reason shown plainly until reconciled.

Data (BP, row security by tenant and relationship): `publication_intents(intent_id, tenant_id, relationship_id, item_id,
item_version, artifact_digest, channel, connection_id, state, idempotency_key, canonical_request_hash, provider_correlation,
publication_ref, receipt_digest, created_at, updated_at)` with unique `(tenant_id, idempotency_key)` and an append-only
`publication_events` history. First task: check whether the publication contract's intent table already exists in code and reuse it.

## 7. Classes And Files

| Class | File | Responsibility |
|---|---|---|
| `ICustomerConnectionInterface` and `ProviderCustodyConnectionInterface` | `src/business-platform/Services/AgentOperation/AgentOperationPorts.cs` (edit) | Section 4.2; routes by connector |
| `IMetaGraphClient`, `MetaGraphClient` | `src/business-platform/Services/MetaGraphClient.cs` (edit) | `CreateInstagramContainerAsync`, `GetContainerStatusAsync`, `PublishInstagramContainerAsync`, `DeleteMediaAsync`; Graph version from settings |
| `InstagramAdapter` | `src/business-platform/Services/MetaSocialAdapter.cs` (edit) | Implements publish, status and delete using the client |
| `PublicationService` | `src/business-platform/Services/Publication/PublicationService.cs` (new) | Runs the pre-flight, the state machine, idempotency and reconciliation |
| `PreflightChain` | `src/business-platform/Services/Publication/PreflightChain.cs` (new) | The seven checks, in order, each a small class |
| `MediaDeliveryUrlService` | `src/business-platform/Services/Publication/` (new) | Section 5 |
| `AgentOperationService.PublishAsync` | `AgentOperationService.cs` (edit) | Calls `PublicationService` for Instagram; text Facebook path unchanged |
| `PublishDueController` | `src/business-platform/Controllers/` (new) | `POST /internal/v1/agent-operation/items/{itemId}:publish-due` for pack K |
| `ReconciliationWorker` | `src/business-platform/Services/Publication/` (new) | Polls `RECONCILING` intents with backoff; never publishes again |
| Graph version setting | BP settings (new, per environment) | Required; no code default (open item 13.2) |

## 8. Identity, Security And Privacy

- Provider tokens stay in Key Vault behind the interface (FD-12). Callers get receipts, never keys.
- The publish route and `publish-due` are signed workload calls; the owner route keeps its existing authorization.
- Logs and events hold ids, digests and codes, never captions or asset content beyond digests.
- The sandbox limit (FD-24) applies to every executor, through the `SandboxGuard` of its family (U10), until the Founder lifts it for a named pilot owner.
- An executor refuses any content whose digest differs from the approved version.

## 9. Errors

The closed set of the publication contract: `INVALID_REQUEST`, `NOT_ACCESSIBLE`, `AUTHORITY_DENIED`, `ASSURANCE_REQUIRED`,
`VERSION_CONFLICT`, `IDEMPOTENCY_CONFLICT`, `NOT_CONFIGURED`, `CREDENTIAL_EXPIRED`, `SCOPE_INSUFFICIENT`, `ACCOUNT_UNSUPPORTED`,
`CAPABILITY_STALE`, `RATE_LIMITED`, `PROVIDER_UNAVAILABLE`, `OUTCOME_UNKNOWN`, `STOPPED`, plus the pre-flight codes in section 3. Mapping
to the mesh vocabulary: `auth_expired` is `CREDENTIAL_EXPIRED` with `NEEDS_REPAIR` on the connection; `content_rejected` is a
provider refusal returned to DMA for a rewrite and a **new** check; `rate_limited` retries once only for actions that spend nothing.

## 10. Requirements And Tests

| ID | Requirement | Test and where |
|---|---|---|
| GG-R001 | The seven pre-flight checks run in the order of section 3 and the first failure stops the action with its code | `PreflightChain` unit tests, .NET Docker runner |
| GG-R002 | An approved item edited after approval is refused (`NOT_APPROVED` or `DIGEST_MISMATCH`) (level 2 case 10) | existing publish tests extended |
| GG-R003 | The same publish request twice produces one post and returns the same receipt (level 2 case 11) | `PublicationService` test with PostgreSQL in Docker |
| GG-R004 | Same idempotency key with a different request hash is `IDEMPOTENCY_CONFLICT` before any provider call | service test |
| GG-R005 | A failure after container creation resumes from the stored container id and creates exactly one post (level 2 case 12) | fake Graph client test, Docker |
| GG-R006 | If the container is already published, no second `media_publish` call is made | fake Graph client test |
| GG-R007 | An expired connection returns `CREDENTIAL_EXPIRED`, sets `NEEDS_REPAIR`, is not retried and leaves the item approved and waiting (level 2 case 13) | existing and new tests |
| GG-R008 | A timeout enters `RECONCILING`; the worker checks the provider first and never publishes again | worker test with a fake clock |
| GG-R009 | A provider content refusal returns to DMA as a rewrite reason, spends nothing, and requires a new digest and new policy check | integration test with fakes |
| GG-R010 | `MediaDeliveryUrlService` issues URLs only for approved digests, valid from container creation until the container is `FINISHED`, `PUBLISHED` or failed and never past the 24-hour container life, multi-fetch, revoked on settle, and logs them by digest | service test |
| GG-R011 | Publishing to a target outside the allow-list of its family is refused with `SANDBOX_ONLY` while the family's `SandboxGuard` is on; for `META_PUBLISH` this is today's `PublishSandboxOnly` and `SandboxAccountIds`, aliased and unchanged (FD-24) | existing test extended |
| GG-R012 | The kill switch and an emergency stop stop publication; a late success is recorded as evidence only | pre-flight and worker tests |
| GG-R013 | No connection interface or family interface has a member that returns a key (U12); the Graph client never logs a token | interface test and secret-pattern scan |
| GG-R014 | The Graph version comes from settings; start-up fails if it is missing | settings contract test |
| GG-R015 | Item state mapping of section 6 holds for each publication state | state mapping test |
| GG-R016 | Facebook text publishing behaves exactly as before | existing WC-149 and WC-174 tests stay green |
| GG-R017 | On Demo with the tester app and a fake media host: approved post, scheduled slot, one Instagram post, receipt on the timeline, in a replay that reads the results file | acceptance replay in Docker; no live provider without a Founder start |
| GG-R018 | Pre-flight 1 calls `Check` and the CE `REAL_WORK_EXECUTE_STEP` (with its required closed `operation`, U11) with both evidence ids before the provider call; a missing or stale scope confirmation refuses publication (REQ-12 C7); CE denies a missing or unlisted `operation` (CE-4) | `PublicationService` and pre-flight tests, Docker |
| GG-R019 | A changed connected account or a slot outside the confirmed window is refused with `SCOPE_TARGET_CHANGED`; `PublishAuthority` is re-read at dispatch (C5, C8) | pre-flight tests, Docker |
| GG-R020 | Publishing outside the sandbox list stays refused until the Founder lifts the limit for that family, relationship and environment, and the lift is not enabled until CE-2 has landed, the custody keep-or-exit decision is recorded and a pilot owner is named | settings contract test and CE-2 dependency check |

## 11. Conformance Cases Carried Unchanged

Level 2 cases 10 (approved post edited then executed: `hash_mismatch`), 11 (same execute call repeated: one post, same receipt),
12 (Instagram publish fails after the container is created: resumed from the container id, one post) and 13 (connection token
expired: `auth_expired`, NEEDS_REPAIR, owner asked to reconnect) are GG-R002, GG-R003, GG-R005 and GG-R007. Case 14 (a boost
would pass the cap) belongs to the boost pack and is held.

## 12. Not In This Pack

| Executor | Why separate | Prerequisite |
|---|---|---|
| `instagram.comment.reply`, `facebook.comment.reply`, `gbp.review.reply` | Reply executors are the Founder's second step (D12); replies are **proposals the owner approves, never automatic** (FD-19). Admitted as operations with effect class `PUBLIC_REPLY` by ADR-069 | Meta comments permission (second App Review); Google access; pack J for threads |
| `whatsapp.session.reply`, `whatsapp.template.send` | Business number needs the partner route (parked). Admitted as operations (`DIRECT_MESSAGE`) by ADR-069 | Partner decision |
| `meta.ads.boost.*` | Third step (D12) and held for the constitutional confirmation of FD-2. Admitted as operations (`SPEND`) by ADR-069; the pause carve-out is U13 | REQ-05 confirmation, Meta Full access, pack M boost accounting |
| `email.send`, `website.publish`, `media.render` | Not first; render is pack E. `email.send` is admitted by ADR-069 (`DIRECT_MESSAGE`); `website.publish` is not admitted | Sender authentication; owner-owned domain |

## 13. Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| 13.1 | Current Instagram capability limits (caption length, media types and sizes, per-account daily publishing limit) are re-read from Meta's documentation at build time and stored as rule-set data | Platform IT Expert |
| 13.2 | Graph API version: the default in code is `v21.0`, which the handover says expires on 21 January 2027; the version moves under its own Work Contract before this executor is built (REQ-08) | Platform IT Expert, Founder authorization |
| 13.3 | Live Instagram publishing needs `instagram_content_publish` approved through App Review; until then testers only | Founder (long-lead playbook) |
| 13.4 | Whether the publication contract's intent table exists in code | Platform IT Expert, first task |
| 13.5 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.2):** the sandbox allow-list generalises to one `SandboxGuard` (XD-3), no executor gets its own CE action type (XD-5), one interface per family over one custody component (XD-1), a public reply counts for the addendum rule (XD-4); ADR-069, PROPOSED, taken in the Founder's role pending his confirmation. The pause carve-out (decision 6) is severable and needs the Founder's separate acceptance | Enterprise Architect (decided); Founder (acceptance; decision 6 separately); CE owner (CE-4); Security Architect |

Stop and raise a blocker if any design returns a provider token, publishes content whose digest differs from the approved one,
retries a spending action automatically, or publishes outside the sandbox list without the Founder's lift.

## 14. Rollout And Rollback

Flag `dma_instagram_publish_enabled`, off by default, per environment. Stage 1: Docker with a fake Graph client. Stage 2: Demo with the
tester app and the Founder's own test account, started by the Founder. Rollback: flag off; the Agent Operation item keeps
working for Facebook text publishing; `publication_intents` rows are append-only and ignorable.

## 15. Done Oracle

Pack G is built when GG-R001 to GG-R031 pass in Docker at the recorded head (GG-R030 and GG-R031 only if the Founder accepts ADR-069 decision 6; otherwise the stricter rule is tested instead), the Facebook text path and the WC-149 and
WC-174 publish tests are unchanged, no provider token is returned or logged, the Graph version comes from settings, and a replay
shows exactly one Instagram post through a fake host. Nothing is deployed, connected or published live without a separate
Founder start.
