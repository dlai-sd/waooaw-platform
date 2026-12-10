# DMA Executors Pack: Google Business Profile, Email, Paid Boost, Booking And Payment, Replies And Messages

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-executors-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 (batch 2, executors pack) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation, provider connection, publication, message, payment or spend is authorized |
| Reader | Platform IT Expert (INST-010) |
| Requirement id format | `GX-<EXEC>-R###`, with EXEC one of `GBP`, `EML`, `ADS`, `BKP`, `MSG` |
| Executors | **E1** Google Business Profile (`GBP`), **E2** Email send (`EML`), **E3** Paid advertising and the included boost (`ADS`), **E4** Booking and payment (`BKP`), **E5** Replies and messages on Instagram, Facebook and the business's own WhatsApp number (`MSG`) |
| Model | [Pack G](dma-group-g-executors-build-pack.md) (Instagram publish first). This pack reuses its frame by reference and specifies only what differs per executor |
| Parent documents | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md) sections 3, 8.2, 8.3, 10; [dma-mesh-decision-record.md](dma-mesh-decision-record.md) FD-2, FD-3, FD-5, FD-12, FD-15 to FD-24; [ADR-063](../../../adr/ADR-063-platform-tool-gateway-observation-media-executors-kill-switch-custody.md), [ADR-066](../../../adr/ADR-066-credit-guard-estimate-ladder-expiry-balance-and-top-up.md), [ADR-067](../../../adr/ADR-067-consent-and-policy-checks-before-approval-ce-final-at-execution.md), [ADR-068](../../../adr/ADR-068-contact-book-lead-case-context-and-improvement-ledger.md), [ADR-069](../../../adr/ADR-069-executors-e1-to-e5-addendum-to-adr-063.md) (the addendum this pack follows) and [ADR-071](../../../adr/ADR-071-closed-vocabularies-proposal-kinds-and-stable-skill-ids.md) (all PROPOSED); [IT Expert facts](dma-mesh-it-expert-facts-2026-12-10.md); [EA batch 2](dma-mesh-ea-batch-2-2026-12-10.md) section 4 (the boost memo, REQ-05); [counsel brief draft](dma-mesh-counsel-brief-draft.md); [publication contract](dma-content-and-social-publication-solution-contract.md) section 8; packs [F](dma-group-f-approvals-build-pack.md), [H](dma-group-h-connections-build-pack.md), [I](dma-group-i-consent-policy-build-pack.md), [J](dma-group-j-inbox-contact-build-pack.md), [K](dma-group-k-scheduler-build-pack.md), [M](dma-group-m-credit-guard-build-pack.md), [N](dma-group-n-owner-notifications-build-pack.md) |
| Skill packs that name these gaps | [wave 1](dma-skills-wave-1-pack.md) (WG-7, G1b-1, G10-2), [wave 2](dma-skills-wave-2-pack.md) (G9-2, G-P1-4, G20-6), [wave 3](dma-skills-wave-3-pack.md) (skill 19, TH), [wave 5](dma-skills-wave-5-pack.md) (WG5-2, G4-3, G5-3; skills 4, 5, 11, 11b, 11c). Of waves 4 to 7 only wave 5 existed in the folder when this pack was last checked; skills of waves 4, 6 and 7 are named from the skill inventory in `strategy/dma-brainstorm/skills-data.js` and must be re-checked when those packs land |
| Not covered here | Facebook media posts, events and Page-field updates, audience upload and deletion (skill 11b), conversion upload, Google Ads, and website build and publish (named as having no pack in wave 5 WG5-2): each needs its own pack and, where it spends, messages a contact or deletes, an Enterprise Architect addendum. Not admitted by [ADR-069](../../../adr/ADR-069-executors-e1-to-e5-addendum-to-adr-063.md) decision 1 either: any deletion, refunds, audience upload and deletion, conversion upload, Google Ads, website publish, Facebook media, event and Page-field changes, and hiding or liking comments |
| Outside sources | Provider facts come only from the [IT Expert facts record](dma-mesh-it-expert-facts-2026-12-10.md) (Meta, fetched 2026-12-10) and the [Go / No-Go register](../../../strategy/dma-brainstorm/go-no-go.html) (rows read 2026-12-09, cited by row id, for example `GB2`) and [provider hook design](../../../strategy/dma-brainstorm/provider-hook-design.html). Anything else is **UNVERIFIED** with the check needed. The [Business Architect batch 2 record](dma-mesh-ba-batch-2-2026-12-10.md) adds the email and Razorpay facts of its sections 5 and 6, each with the mark that record gives it (VERIFIED, SECONDARY or UNVERIFIED) |
| Counsel | Not engaged. Legal questions are **collected** in section 11 and not answered. The stricter interim default of each is the one already recorded (FD-19, the counsel brief). Business Architect questions CQ-BA-5 to CQ-BA-8 and CQ-BA-10 extend the executor questions CQ-BKP-1 to CQ-BKP-3, CQ-EML-1 to CQ-EML-3 and CQ-EML-5 (formulated 2026-12-10, not answered) |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records |
| Decision records | [Enterprise Architect batch 3](dma-mesh-ea-batch-3-2026-12-10.md) (section 3.2 and section 4 item 6; [ADR-069](../../../adr/ADR-069-executors-e1-to-e5-addendum-to-adr-063.md), **PROPOSED, taken in the Founder's role** pending his confirmation; decision 6, the safe-direction pause, is severable and needs the Founder separately; sections 3.6, 3.10 and 3.11 for the Google connection, the wallet and the pause reading) and [Business Architect batch 2](dma-mesh-ba-batch-2-2026-12-10.md) (sections 2, 4, 5 and 6; PC-12, PC-16, PC-17, PC-18; launch defaults the Founder-in-role confirms) |

## 2. What Is Reused From Pack G

Nothing in this table is redefined here. Where a row says "per executor", the executor section gives only the difference.

| Item | Where it is defined | What this pack does with it |
|---|---|---|
| Executors are operations on `ICustomerConnectionInterface` in Business Platform (BP), called from the Agent Operation path; not gateway tools, not callable by DMA or by PR with content | Pack G sections 2, 4.2, 7; ADR-063 sections 3 and 4; FD-10 | Every operation below is a new member of a **family interface** behind one custody component (XD-1 decided: ADR-069 decision 4; the working names are in 2.2). No member returns a key, token or vault path (GG-R013) |
| The seven pre-flight checks and their order (approved version and both owner records, policy verdict, reservation, connection readiness, slot and scope target, kill switch, idempotency) | Pack G section 3 | Run unchanged. Each executor lists only the **differences** (rule content, extra checks, target of check 5) |
| Two owner acts: approve the exact version (`APPROVAL`), then confirm scope on this artifact, account and time (`SCOPE_CONFIRMATION`); `PublishAuthority` is a permission gate, never evidence; approval expiry (24 hours for posts and replies, 72 for a brief or calendar) | Pack F section 2a; FD-4, FD-23 | Applies to every executor. The "scope target" of act 2 is named per executor |
| Constitutional Engine decision id: `RealWorkDecisionService.Check` and CE `REAL_WORK_EXECUTE_STEP` with both evidence ids before any provider call; a contract test proves no code path reaches a provider client without it | Pack G GG-R018, GG-R025; ADR-063 section 4 | Each executor has one such contract test over **its own** provider client. The CE action type is always `REAL_WORK_EXECUTE_STEP` with a required, closed `operation` field (XD-5 decided, ADR-069 decision 2, 2.2); no executor mints its own action type |
| Publication state machine `REQUESTED, VALIDATING, BLOCKED, ACCEPTED, DISPATCHING, RECONCILING, PUBLISHED, FAILED, OUTCOME_UNKNOWN, STOPPED, CORRECTION_REQUIRED, DELETE_PENDING, DELETED`; a timeout enters `RECONCILING`; blind retry is prohibited; `OUTCOME_UNKNOWN` stays visible and blocks a replacement | Pack G section 6; publication contract 8.3 | Reused for every effect, with the executor's own meaning of `PUBLISHED` (provider read-back matches the approved content). A **spending** or **customer-contacting** executor never retries automatically |
| Idempotency: unique `(tenant_id, idempotency_key)`, a canonical request hash; same key and hash returns the original receipt; same key and a different hash is `IDEMPOTENCY_CONFLICT` before any provider call | Pack G section 6 (`publication_intents`, `publication_events`) | One intent table with an `operation_family` column (the publication contract 8.3 binds the operation family), or one table per family: open decision XD-2. Intent rows are append-only |
| Reconciliation worker: polls `RECONCILING` intents with backoff, reads the provider first, never writes again | Pack G section 7 (`ReconciliationWorker`) | Same worker, one reader per provider client |
| Error vocabulary: the closed publication set (`INVALID_REQUEST`, `NOT_ACCESSIBLE`, `AUTHORITY_DENIED`, `ASSURANCE_REQUIRED`, `VERSION_CONFLICT`, `IDEMPOTENCY_CONFLICT`, `NOT_CONFIGURED`, `CREDENTIAL_EXPIRED`, `SCOPE_INSUFFICIENT`, `ACCOUNT_UNSUPPORTED`, `CAPABILITY_STALE`, `RATE_LIMITED`, `PROVIDER_UNAVAILABLE`, `OUTCOME_UNKNOWN`, `STOPPED`), the pre-flight codes and the mesh vocabulary (`hash_mismatch`, `kill_switch`, `auth_expired`, `content_rejected`, `partial_failure`, `unknown_outcome`, `cap_exceeded`) | Pack G sections 3 and 9; mesh reference section 13 | Reused. A code marked **NEW** in a section is added by this pack and needs the pack's owner to confirm the name |
| Receipts carry only state, opaque provider correlation, opaque reference, verified time and receipt digest; a provider payload never leaves the adapter | Pack G section 4.2 | Same, for every executor |
| Kill switch: Founder setting per skill and per relationship, fails closed (`kill_switch_unknown`), checked at pre-flight 6; it never releases the customer's Emergency Stop | ADR-063 section 5; FD-11 | Same. Spend has one extra rule (E3: a pause is allowed while the switch is set) |
| Sandbox limit: `PublishSandboxOnly` and `SandboxAccountIds`; no executor bypasses it until the Founder lifts it for a named pilot owner after CE-2 | FD-24; pack G GG-R011, GG-R020 | The same pair of settings is generalised to every connector family by one `SandboxGuard.Check(family, targetKind, targetRef)` at pre-flight 5 (XD-3 decided: ADR-069 decision 3, 2.2) |
| Custody: Key Vault behind the interface; keep-or-exit decision **before** the sandbox limit is lifted for any pilot owner | ADR-063 section 6; FD-12 | Applies to any new connector. **No design here puts a credential in DMA** |
| Dynamic policy rechecks at dispatch (`consent.optin`, `channel.window`, `quiet_hours`) through `POST /internal/v1/policy/rechecks`; `ALLOW_WITH_CHANGES` at execution is never executed | Pack I section 4.4; GI-R011, GI-R021 | Used by E2 and E5 (and by E4 for any message it triggers) |
| Cost: offering-usage reserve, settle, release for metered units; spend chain (`authorize`, `reserve`, `charge`, `reconcile`) for approved customer money; `price_unknown` means no run and no hold | Pack M; ADR-066 | Each executor lists unit **names** only; no rate, price or allowance appears here |
| Scheduling: slot planner, quiet window, daily caps, one retry after a delay for non-spending actions only; `publish-due` runs the same code path as the owner's publish | Pack K | Used by E1 posts, E2 and the start of an E3 boost. Cap values are **from the schedule settings** (no value for these executors is set here) |
| Connection readiness and scope map: `READY`, `NEEDS_CONNECTION`, `SCOPE_UPGRADE_NEEDED`, `NEEDS_REPAIR`; never a silent scope request; `connection.changed` events cancel queued work | Pack H | Each executor names its connector and scopes. **There is no Google connection yet** (E1; it joins the connection interface as a `GOOGLE` family with separate scope groups, 3.2), and no Meta connection carries a comment, message or ads scope (E3, E5) |
| Proposals only: DMA proposes; the platform approves, pays and acts (TB-1, TB-2); replies and comment replies are **proposals the owner approves, never automatic** (FD-19); a standing rule is not available at launch and is never eligible for a first message to a new contact, anything with spend, or a boost change (FD-3) | Mesh reference TB-1 to TB-12; FD-3, FD-19 | Binding on all five executors |
| Rollout shape: flag off by default per environment; stage 1 Docker with a fake provider client; stage 2 Demo with a tester or sandbox account started by the Founder; rollback is flag off with append-only intent rows left in place | Pack G section 14 | Flags proposed: `dma_gbp_executor_enabled`, `dma_email_executor_enabled`, `dma_ads_executor_enabled`, `dma_booking_executor_enabled`, `dma_messaging_executor_enabled` |

### 2.1 Conventions Used In This Pack

| Convention | Rule |
|---|---|
| Provider fact status | **VERIFIED** means read on the provider's own page and recorded in the IT Expert facts (fetched 2026-12-10) or in a register row (read 2026-12-09, row id given). A register row graded secondary is **UNVERIFIED**. Everything else is **UNVERIFIED** with the check and its owner |
| Operation names | "catalogue" means the name is in mesh reference 8.3 or publication contract 8.2. "proposed" means this pack added it; **the closed set is now decided** (XD-4: ADR-069 decision 1, 2.2) and every operation is admitted by name and effect class |
| Shared context of every operation | The pack G 4.2 fields (`TenantId`, `ActorId`, `ConnectionId`, `ItemId`, `ItemVersion`, `ArtifactDigest`, `IdempotencyKey`, `CanonicalRequestDigest`, `Deadline`) plus `CeEvidenceRef` (publication contract 8.2.1). The request column below lists only what is **added** |
| Tests | .NET tests are new files under `tests/business-platform.Tests/Executors/` run by the .NET Docker runner; Python tests are under `tests/billing-engine/` run by the Python Docker runner. Every test uses a **fake provider client** (named per executor) and no live provider. No host Python or other host tooling is used |
| Rupee figures | None. Rates, caps, allowances and grants come from the Thread Catalog, the Pricing records and Founder settings |

### 2.2 Operations, Effect Classes, Action Type, Sandbox Guard And Family Interfaces (ADR-069, PROPOSED, Taken In The Founder's Role)

Decided 2026-12-10 by the Enterprise Architect (record section 3.2, ADR-069 decisions 1 to 4 and 8) and cited from here; the Founder accepts, amends or rejects ADR-069, and decision 6 separately. Nothing here is accepted yet.

**The admitted set is closed, by operation and by effect class** (XD-4 decided). Effect classes (closed): `PUBLIC_POST`, `PUBLIC_RECORD_EDIT`, `PUBLIC_REPLY`, `DIRECT_MESSAGE`, `SPEND`, `MONEY_REQUEST`, `RESERVATION`. **A public reply counts** for the addendum rule (review replies and comment replies are text addressed to a named person in the owner's name), so E1 is included here although its posts alone would not need an addendum. An addendum is needed for any new executor or operation whose class is `DIRECT_MESSAGE`, `SPEND`, `MONEY_REQUEST` or `RESERVATION`, or a deletion. `SPEND` and `MONEY_REQUEST` are never eligible for a standing rule, and nothing is eligible at launch (FD-3).

| Executor | Operation (the closed `operation` value) | Effect class |
|---|---|---|
| E1 | `gbp.post.create` | `PUBLIC_POST` |
| E1 | `gbp.profile.update` (hours and services list only) | `PUBLIC_RECORD_EDIT` |
| E1 | `gbp.review.reply` | `PUBLIC_REPLY` |
| E2 | `email.send` | `DIRECT_MESSAGE` |
| E3 | `meta.ads.boost.create`, `meta.ads.boost.activate`, `meta.ads.boost.pause`, `meta.ads.budget.update` | `SPEND` |
| E4 | `booking.hold`, `booking.confirm`, `booking.cancel` | `RESERVATION` |
| E4 | `payment.link.create` | `MONEY_REQUEST` |
| E5 | `instagram.comment.reply`, `facebook.comment.reply` | `PUBLIC_REPLY` |
| E5 | `meta.private_reply.send`, `instagram.dm.reply`, `facebook.messenger.reply`, `whatsapp.session.reply`, `whatsapp.template.send` | `DIRECT_MESSAGE` |

ADR-069 decision 1 gives the classes per executor ("E3 `SPEND`", "E4 `RESERVATION`, `MONEY_REQUEST`", "E5 `PUBLIC_REPLY`, `DIRECT_MESSAGE`"); the per-operation split above follows the operation's effect (a hold, confirmation or cancellation reserves a slot; a payment link requests money; a comment reply is public; a message to a contact is direct) and the Platform IT Expert confirms it against the ADR text. Read operations (`gbp.get_status`, `email.get_status`, `email.sender.verify`, `meta.ads.get_account_readiness`, `meta.ads.get_status`, `get_spend`, `payment.get_status`, `message.get_status`) are not executors and need no addendum. **A connected read** (Search Console, analytics, Business Profile reviews and insights, Meta insights, connected Instagram media) is a read operation on the family interface run in BP where custody lives, reached by PR's observation handler through a BP internal route and the gateway pipeline; it needs a source row, a Thread Catalog unit and, for Google data, the `google_derived` tag and the 30-day limit, and no addendum (ADR-069 decision 8).

**One CE action type executes every consequential step** (XD-5 decided). It is the existing `REAL_WORK_EXECUTE_STEP` with the required, closed field `operation` (the names above) in the action parameters beside the artifact id and digest, the two evidence ids and the status. **No executor gets its own action type**, because `ArtifactBindingEvaluator` returns Allow ("Outside artifact binding scope") for any action type it does not know. The two owner acts keep `EMPLOYMENT_ACCEPT_ARTIFACT_VERSION` and `EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY`. New **evidence-only** action types, written through `RecordEvidence` and executing nothing: `EXECUTOR_PERMISSION_GRANT` and `EXECUTOR_PERMISSION_REVOKE` (the per-action-type opt-in of Google), `KILL_SWITCH_SET`, `KILL_SWITCH_CLEAR` and `SPEND_HALT_RECORDED` (5.5). **CE-4** (a Constitutional Engine change, owner: the CE owner): when the action type is `REAL_WORK_EXECUTE_STEP`, `ArtifactBindingEvaluator` denies a missing or unlisted `operation`.

**One `SandboxGuard`** (XD-3 decided). `SandboxGuard.Check(family, targetKind, targetRef)` replaces the Meta-only check at pre-flight 5 of every executor and refuses with `SANDBOX_ONLY`.

| Family | Target kind | Used by |
|---|---|---|
| `META_PUBLISH` | today's `PublishSandboxOnly` and `SandboxAccountIds`, unchanged and aliased | Pack G publishing |
| `GOOGLE_PROFILE` | `GBP_LOCATION` | E1 |
| `EMAIL` | `RECIPIENT_DOMAIN` or an address hash | E2 |
| `ADS` | `AD_ACCOUNT` | E3 |
| `PAYMENT` | `PAYEE_ACCOUNT`, test mode only | E4 |
| `MESSAGING` | `ACCOUNT` or `NUMBER` | E5 |

Rules: the guard is **on by default for every family in every environment** and an absent or unreadable setting means on (fail closed); entries are opaque ids or hashes, never contact data; only the Founder changes an entry or lifts a family, through the settings policy (S5), each change written as CE evidence; the lift is per family, per relationship and per environment, only after CE-2, the custody keep-or-exit decision and a named pilot owner (FA-3), and a lift of one family never lifts another; spend and payment also run only in the provider's test or sandbox mode until the Founder starts live (the pattern of `money_mode.py`); a contract test proves every executor calls the guard before any provider client.

**One interface per family over one custody component** (XD-1 decided). `ICustomerConnectionInterface` is not grown to cover everything. Working names (the Platform IT Expert may rename): `IGoogleProfileConnection` (E1), `IEmailConnection` (E2), `IAdsConnection` (E3), `IBookingPaymentConnection` (E4), `IMessagingConnection` (E5), all implemented over one custody component that is the only reader of connection secrets (ADR-063 section 6). A swap of custody is then proved family by family, and a payment or ads credential never shares a type with a social token. **No member of any family interface returns a key, token, vault path or webhook secret**, proved by one reflection test over all types of the connections namespace. The platform's own provider secrets (email provider key, ads system-user token) are platform secrets read by BP only, never by DMA, PR or AIR.

**Proposal kinds that reach an executor** (ADR-071, PROPOSED): `MESSAGE_REPLY` (an answer to an inbound message, comment or review; `PUBLIC_REPLY` or `DIRECT_MESSAGE`; both owner acts; 24-hour class) and `MESSAGE_OUTBOUND` (`DIRECT_MESSAGE`; purpose-specific live consent; never a standing rule), `SPEND_PLAN` (`SPEND`, **dormant** until the E3 flag, the Founder's acceptance of the boost memo and counsel CB-2 and CB-4) and `BOOKING_REQUEST` (`RESERVATION` and `MONEY_REQUEST`, **dormant** until the E4 flag and the merchant-account decision); a profile-field change is a `CONTENT` payload type `PROFILE_FIELD_CHANGE` and a post is `CONTENT` `POST`; a dormant kind is refused (`KIND_NOT_ENABLED`).

## 3. E1: Google Business Profile (Post, Hours And Profile Fields, Review Reply)

### 3.1 Purpose And The Skills That Need It

Change an owner's Google Business Profile **only** with text she approved: publish a Google post, change opening hours or the services list, reply to a review.

| Skill | Need | Source |
|---|---|---|
| 1b Account health and standard set-up, P9 Presence builder, P10 Presence repair | Profile fields and starter posts; today the owner applies every fix by hand | Wave 1 WG-7, G1b-1, G10-2 |
| 6 Google Business Profile, P5 Reputation management | Posts, hours, services, review replies | Skill inventory (wave not yet written) |
| 20 Crisis communications | Post an approved holding statement as a reply | Wave 2 G20-6 |
| 19 Multi-location management | Per-location consistent changes | Wave 3 (applies changes by hand today) |

### 3.2 What Exists And What Is New

| Item | Status | Where |
|---|---|---|
| Interface, custody, `PublishAuthority`, sandbox guards | Exists (Meta Page text and LinkedIn only) | [AgentOperationPorts.cs](../../../src/business-platform/Services/AgentOperation/AgentOperationPorts.cs) (`ICustomerConnectionInterface`, `ProviderCustodyConnectionInterface`), `AgentOperationService.PublishAsync` |
| Google OAuth plumbing | Exists **for YouTube only** | [YouTubeAdapter.cs](../../../src/business-platform/Services/YouTubeAdapter.cs), `SocialPlatformAdapter.cs` (`SocialCapability`) |
| Proposal kinds | `CONTENT` exists (`AgentProposable`); a profile-field change is a `CONTENT` payload type `PROFILE_FIELD_CHANGE` and a post is `CONTENT` `POST` (ADR-071); a review reply is `MESSAGE_REPLY` with `audience PUBLIC`. The payload carries `{target {channel, field or reviewRef}, language, text}` | Wave 1 section 6 |
| Google Business Profile connection, client, scope, executor | **New.** There is no Google Business Profile connection, adapter or scope anywhere in `src/`. **DECIDED 2026-12-10 (Enterprise Architect, record section 3.6, D-GBP-1 closed): Google joins the connection interface** as one connector family `GOOGLE` with **separate scope groups** (Business Profile, Search Console, analytics), each consented on Google's own screen and never silently; token custody is the Key Vault arrangement behind the family interface (ADR-063 section 6, ADR-069 decision 4) with no member that returns a token; `invalid_grant` gives `NEEDS_REPAIR` (register GB8). **The path built is per-customer OAuth** (GB8 is GO; the manager-invitation route, GB3, is unverified). It is **the first part of WC-217 story 2** (the connection: OAuth flow, scope-map rows, family interface, token custody, readiness facts), with WC-213 story 2 keeping the scope map and readiness machinery provider-neutral data so that Google rows are data and no live Google token exists in step 2 | `GoogleBusinessProfileAdapter` and `IGoogleBusinessClient` (new, BP `Services/`); WC-217 story 2 |
| Intent table, pre-flight chain, reconciliation worker | New in pack G; reused | Pack G section 7 |

### 3.3 Connection-Interface Operations

| Operation (interface member) | Request (added to the shared context) | Response | Errors (beyond the shared set) |
|---|---|---|---|
| `gbp.post.create` (catalogue; effect class `PUBLIC_POST`) `CreateGbpPostAsync` | `LocationRef`, rendering (approved text, ordered media references with digests; other post fields per Google's reference, UNVERIFIED), confirmed window | Receipt: state, correlation, opaque post reference, verified time, receipt digest | `content_rejected`, `RATE_LIMITED`, `NOT_ACCESSIBLE`, `ACTION_OPT_IN_MISSING` (NEW) |
| `gbp.profile.update` (admitted, ADR-069; effect class `PUBLIC_RECORD_EDIT`) `UpdateGbpProfileAsync` | `LocationRef`, `Field` from a **closed set** (hours, services list; any other field is `INVALID_REQUEST`), approved value, digest of the approved `before` value | Receipt with digest of the read-back `after` value | `BEFORE_VALUE_CHANGED` (NEW: the live value no longer equals the approved `before`), `ACTION_OPT_IN_MISSING` |
| `gbp.review.reply` (catalogue; effect class `PUBLIC_REPLY`) `ReplyToReviewAsync` | `LocationRef`, `ReviewRef`, approved reply text and language. The review text is read live for display and **not stored** in the artifact | Receipt with opaque reply reference | `VERSION_CONFLICT` when the review already has a reply (provisional, see fact 13), `ACTION_OPT_IN_MISSING` |
| `gbp.get_status` (read-only, not an executor) `GetGbpStatusAsync` | Original context, correlation, receipt digest if present. Never accepts new content | `PROCESSING`, `PUBLISHED`, `FAILED`, `NOT_FOUND_UNPROVEN`, `OUTCOME_UNKNOWN` | none beyond the shared set |

Deleting a post or a reply, and any correction after publication, are **not in this set**. A correction is a new intent with a new digest and new owner acts (publication contract 8.4). Deletion is not admitted by ADR-069 decision 1 and needs its own Enterprise Architect addendum (ADR-063 section 4).

### 3.4 Provider Facts

| # | Fact | Status | Source and date |
|---|---|---|---|
| 1 | Basic API access needs a managed profile verified and active for 60 days or more (it may belong to a client) with a website; apply with an owner or manager email; "requests are reviewed within 14 days"; quota 0 means not approved, 300 means approved. The application form was login-gated and not read | VERIFIED | Register GB2, 2026-12-09 |
| 2 | WAOOAW must not create its own listing; fake or test listings are flagged and suspended | VERIFIED | Register GB1 |
| 3 | Live capabilities: location info and hours, services list (`serviceItems`, patch with `updateMask=serviceItems`), posts (v4 `localPosts`, no product posts), media, reviews list and reply, performance, verification, Pub/Sub notifications | VERIFIED | Register GB6, C2 |
| 4 | Q&A API discontinued 3 Nov 2025; chat and call history discontinued 31 Jul 2024 (never promise them) | VERIFIED | Register GB6 |
| 5 | Edits are limited to 10 per minute per profile | VERIFIED | Register GB6 |
| 6 | The API policy forbids automating or triggering review replies, Q&As, listing creations, listing edits "without the user's prior specific and express consent"; verbal consent is not sufficient | VERIFIED | Register GB4 |
| 7 | No Google page found on disclosing AI-drafted replies | UNVERIFIED | Register GB4 |
| 8 | Reviews: no incentives and no review gating; neutral review links are allowed | VERIFIED | Register GB4 |
| 9 | Google content may not be pre-fetched, cached, indexed or stored except limited amounts, kept at most 30 calendar days and not aggregated; one customer's profile data must not be compared with another's | VERIFIED | Register GB5 |
| 10 | OAuth app verification "can take up to 4 to 6 weeks"; first email within 3 to 5 days; testing-mode tokens expire in 7 days; an unverified app is capped at 100 new users for the life of the project. `business.manage` is reported sensitive | VERIFIED (times and caps, console of 9 Dec 2026); sensitivity UNVERIFIED (secondary; read the console) | Register GB7 |
| 11 | Refresh tokens stop if revoked, unused for 6 months, or beyond 100 per account and client; treat `invalid_grant` as reconnect required. Service accounts for Business Profile: unknown | VERIFIED; service accounts UNVERIFIED | Register GB8 |
| 12 | Pub/Sub notification topics must be verified to the Cloud project by 15 Dec 2026 (relevant only if notifications are used) | VERIFIED | Register GB6 |
| 13 | Request and response shapes of post create, hours patch and review reply; whether a reply can be replaced or removed; post expiry; whether writes are idempotent; which fields a read-back returns for reconciliation; special hours | UNVERIFIED | Check Google's current API reference. Owner: Platform IT Expert |
| 14 | Any Google sandbox for Business Profile writes | UNVERIFIED (none found; fact 2 forbids test listings) | Founder decides the sandbox target, see 3.12 D-GBP-2 |
| 15 | Path: organization account with manager invitation, or per-customer OAuth. A client who invites a personal account may block it from joining the organization. **The path built is per-customer OAuth** (D-GBP-1 decided, EA record 3.6; GB8 is GO); the manager-invitation route is unverified | UNVERIFIED (invitation route; register says unverified) | Register GB3, GB8. Owner: Platform IT Expert (route), Founder |
| 16 | Connection facts to record per Google connection (pack H gains them, EA item 8): the scope groups granted; **review status per scope group** (`NOT_SUBMITTED`, `IN_REVIEW`, `VERIFIED`, `TESTING_ONLY`, because testing-mode tokens expire in 7 days and an unverified app is capped at 100 users, fact 10); **API access** for Business Profile (`QUOTA_0`, `APPROVED`, fact 1); and a location reference per Google location (the `SandboxGuard` target kind `GBP_LOCATION` needs it, and skill 19 needs it) | Decided as facts to record; the values come from Google | EA record 3.6; register GB2, GB7 |

### 3.5 States And Idempotency

States are pack G section 6 unchanged. `PUBLISHED` means a **read-back** shows the post exists, the field equals the approved value or the reply exists; a write response alone is `RECONCILING` until read back. The idempotency key is per intent and per exact content; one intent produces at most one post, one field change or one reply. A timeout enters `RECONCILING`; the worker reads Google first and never writes again. Raw Google-derived content is not kept in intents, receipts or events: they hold ids, references and digests (fact 9; ADR-068 decision 6, tag `google_derived`).

### 3.6 Pre-Flight Differences

| Check | Difference for E1 |
|---|---|
| 1 | Content digest covers the exact text and media digests (post), the field and approved value (edit), the reply text and `ReviewRef` (reply) |
| 2 | Rules: `claims.domain`, `offer.terms` (hours and services text must match the approved list), `voice.conduct`. `consent.optin` does not apply (a public post or reply is not a message to a contact). Whether an AI-drafted public reply needs disclosure is a counsel question (CQ-GBP-2) |
| 4 | Connector `GOOGLE_BUSINESS_PROFILE` (family `GOOGLE`, Business Profile scope group), scope `business.manage` (fact 10), API access `APPROVED` for the Cloud project (quota above 0; `QUOTA_0` is refused), and **a per-action-type opt-in recorded by the owner** (fact 6; register GB4: "auto-post only after the owner explicitly opts in per action type"); missing is `ACTION_OPT_IN_MISSING`. The opt-in is written as CE evidence `EXECUTOR_PERMISSION_GRANT` and `EXECUTOR_PERMISSION_REVOKE` (2.2) |
| 5 | Scope target is the confirmed `LocationRef`, checked by `SandboxGuard.Check(GOOGLE_PROFILE, GBP_LOCATION, LocationRef)`. Posts follow pack K caps and quiet window from schedule settings (no value is set here); edits are paced under the provider limit (fact 5) |
| 6, 7 | Unchanged |

### 3.7 Owner Acts And The Constitutional Engine Decision

Both acts per item (approve the exact text or value, then confirm **this location and time**). The standing opt-in of 3.6 does not replace either act; it is a permission gate like `PublishAuthority`, recorded as CE evidence (`EXECUTOR_PERMISSION_GRANT` and `EXECUTOR_PERMISSION_REVOKE`) and re-read at dispatch. CE `REAL_WORK_EXECUTE_STEP` with the closed `operation` accepts both evidence ids before `IGoogleBusinessClient` is called (GX-GBP-R001). Review replies and edits are never automatic (FD-19).

### 3.8 Stop Switch And Caps

Kill switch and emergency stop per the frame; a late success after a stop is evidence only. Caps: posts per day and the quiet window from schedule settings; edit pacing from fact 5. No cap value is set here.

### 3.9 Cost Units

None proposed for the E1 operations: the register records no per-call Google fee (confirmed by the Business Architect, record section 4: no unit for a Google profile post, hours or reply). If the Thread Catalog finds one, the unit is registered before enablement (`price_unknown` otherwise). The connected read of reviews or insights after Google access approval has its own proposed unit `observation.read.google_business_profile` (value the Founder's; it is a read, not an executor, 2.2). Model calls that draft the text are metered in pack D, not here.

### 3.10 Outside Gate

| Gate | Owner |
|---|---|
| Google Cloud project, OAuth app verification (facts 10, 11), Business Profile API Basic access on a **pilot owner's** verified profile (fact 1). The Founder authorizes the Google Cloud project and the OAuth verification to start when the Google connection is demonstrable on Demo (the verification clock is 4 to 6 weeks; EA record 3.6, Q6) | Founder |
| Google connection and executor built: the connection (OAuth flow, scope-map rows, family interface, token custody, readiness facts) is the first part of WC-217 story 2 | Platform IT Expert |
| Custody keep-or-exit decision **before any live Google token**, not only before the sandbox lift: Google Business Profile is the second connector family that ADR-063 section 6 names as the trigger | Enterprise Architect with the Security Architect, then Founder |
| Thread Catalog unit for the connected read (`observation.read.google_business_profile`, BA record 4; value the Founder's after the Google approval) | Founder |
| Counsel answers CQ-GBP-1 to CQ-GBP-3 | Founder engages counsel |
| CE-2 landed; custody keep-or-exit decided; a named pilot owner chosen (FA-3) before any live write | Enterprise Architect, Security Architect, Founder |

### 3.11 Requirements

| ID | Requirement | Test and where |
|---|---|---|
| GX-GBP-R001 | No Google call runs without a CE decision id; the CE action is `REAL_WORK_EXECUTE_STEP` with a closed `operation` among `gbp.post.create`, `gbp.profile.update`, `gbp.review.reply`, and a missing or unlisted `operation` is denied (CE-4); every method of `IGoogleBusinessClient` is reachable only through the executor path | Contract test with a fake Google client, .NET Docker runner, `GbpExecutorContractTests` |
| GX-GBP-R002 | Only the exact approved content is sent: a changed text, value, media digest or review reference is refused (`DIGEST_MISMATCH`) before any call; the profile field set is closed (hours, services list); any other field is `INVALID_REQUEST` | Executor test with fake client |
| GX-GBP-R003 | The same request twice produces one post, one edit or one reply and the same receipt; the same key with a different hash is `IDEMPOTENCY_CONFLICT` before any provider call | Service test with PostgreSQL in Docker |
| GX-GBP-R004 | A timeout enters `RECONCILING`; the worker reads Google state first and never writes again; an unproven outcome is `OUTCOME_UNKNOWN` and blocks a replacement | Worker test with fake clock and fake client |
| GX-GBP-R005 | A profile edit carries the digest of the approved `before` value; if a read just before the write differs, nothing is written and the owner is shown both values (`BEFORE_VALUE_CHANGED`) | Executor test |
| GX-GBP-R006 | A review that already has a reply produces no second write and tells the owner (provisional until fact 13 is checked) | Executor test with fake client |
| GX-GBP-R007 | Posts, edits and replies are never automatic: an item without both owner acts, or without the per-action-type opt-in, is refused (`SCOPE_CONFIRMATION_MISSING`, `ACTION_OPT_IN_MISSING`); no standing-rule path exists | Pre-flight test |
| GX-GBP-R008 | The kill switch and an emergency stop stop dispatch; an unreadable switch is `kill_switch_unknown` and nothing is sent; a late success is recorded as evidence only | Pre-flight and worker tests |
| GX-GBP-R009 | `SandboxGuard.Check(GOOGLE_PROFILE, GBP_LOCATION, LocationRef)` runs at pre-flight 5 before any client call; while the guard is on (the default, absent or unreadable means on) a location outside the allow-list is refused (`SANDBOX_ONLY`); the client has no create-location method, so a test or fake listing cannot be made (fact 2) | Settings contract test; client surface test |
| GX-GBP-R010 | An `invalid_grant` or expired token returns `CREDENTIAL_EXPIRED`, sets `NEEDS_REPAIR`, is not retried and leaves the item approved and waiting (level 2 case 13) | Executor test |
| GX-GBP-R011 | Writes are paced under the provider edit limit; `RATE_LIMITED` is retried once only (it spends nothing), then slips and tells the owner once | Planner and workflow test with fake clock |
| GX-GBP-R012 | No review text, photo reference or other Google-derived content is stored in intents, receipts or events beyond ids and digests; anything stored carries `google_derived` and a 30-day purge | Storage and purge test |
| GX-GBP-R013 | The interface has no member returning a key; the Google refresh token is never logged; secret-pattern scan is clean | Interface test and secret scan, Docker |
| GX-GBP-R014 | An owner with no Google connection reads `NEEDS_CONNECTION`; a missing scope reads `SCOPE_UPGRADE_NEEDED` with one plain prompt; never a silent request (pack H) | Readiness test |
| GX-GBP-R015 | Pre-flight 4 reads the Google connection facts of pack H: the Business Profile scope group granted, the review status of that group (`NOT_SUBMITTED`, `IN_REVIEW`, `VERIFIED`, `TESTING_ONLY`), the API access (`QUOTA_0`, `APPROVED`) and a location reference for the target; a group not granted gives `SCOPE_UPGRADE_NEEDED` and API access `QUOTA_0` refuses the call; no live Google token is stored or used before the custody keep-or-exit decision | Readiness test with fake connection facts, .NET Docker runner |

### 3.12 Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| D-GBP-1 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.6): per-customer OAuth with the refresh token in Key Vault custody is the path built** (register GB3 and GB8; GB8 is GO; the manager-invitation route is unverified and a client who invites a personal account may block it). Google joins the connection interface as family `GOOGLE` with separate scope groups (see 3.2 and fact 16) | Enterprise Architect (decided); Platform IT Expert (route check) |
| D-GBP-2 | What is a safe "sandbox" target: Google offers none that is verified, and test listings are forbidden. Proposal for the Founder: only a named pilot owner's real profile, after CE-2 and her written consent | Founder |
| D-GBP-3 | Which profile fields beyond hours and the services list may be edited (none other is verified) | Platform IT Expert, then Founder |

**Stop** and report if a design creates a listing, stores raw Google content past 30 days, compares one customer's Google data with another's, sends an unapproved text, or holds a Google token anywhere outside custody.

## 4. E2: Email Send

### 4.1 Purpose And The Skills That Need It

Send one exact approved email to an approved set of the business's own contacts, from the business's own sender identity.

| Skill | Need | Source |
|---|---|---|
| 15 Email marketing | Newsletters and offers | Skill inventory (wave not yet written) |
| 16 Customer lifecycle | Reminders and recalls | Skill inventory |
| B Feedback and referral | Review and referral asks | Skill inventory |
| TH Campaign and theme engine | The theme cascade names email as a channel ("ads and email variants, later waves") | Wave 3 |

### 4.2 What Exists And What Is New

| Item | Status | Where |
|---|---|---|
| Any email sender, provider client or email connection for a business's customers | **None.** A search of `src/` found no email-sending service. Email appears only as an identity-provider id and a lead contact field | `IdentityEnvironmentOptions.cs`, `VisitorConversationService.cs` (contact field) |
| Owner alerts by email | Not found in `src/`; the owner alert policy has portal and WhatsApp (pack N) | Pack N section 3 |
| Contact book, consent ledger, STOP, suppression | Specified (ADR-068, pack J), **not built**. Pack J's identity examples carry Instagram and WhatsApp only; an `email` identity (keyed hash plus masked form) must be added | Pack J sections 4 and 5 |
| Provider, sender-identity connection, executor, unsubscribe route | **New** | `EmailExecutor`, `IEmailProviderClient` (new, BP) |

### 4.3 Connection-Interface Operations

| Operation | Request (added) | Response | Errors (beyond the shared set) |
|---|---|---|---|
| `email.send` (catalogue; effect class `DIRECT_MESSAGE`) `SendEmailAsync` | `SenderIdentityRef`, approved subject and body, media references with digests, **approved recipient set digest**, one recipient reference per call (a send is a fan-out of per-recipient intents) | Receipt: state, opaque provider message reference, accepted time, digest | `consent_missing`, `SUPPRESSED`, `SENDER_NOT_AUTHENTICATED` (NEW), `RECIPIENT_SET_EXCEEDS_APPROVAL` (NEW), `window_closed`, `quiet_hours`, `cap_reached` |
| `email.get_status` (read-only, not an executor) `GetEmailStatusAsync` | Original context and correlation | `PROCESSING`, `PUBLISHED` (provider accepted), `FAILED`, `NOT_FOUND_UNPROVEN`, `OUTCOME_UNKNOWN` | none beyond the shared set |
| `email.sender.verify` (read-only, not an executor) `VerifySenderIdentityAsync` | `SenderIdentityRef` | `READY`, `NEEDS_OWNER_ACTION`, `FAILED` | `NOT_CONFIGURED` |

Delivery, bounce and complaint come back as **provider events**, recorded as observations; provider acceptance, delivery and read are independent states (ADR-053 decision 7) and never rewrite the intent state.

### 4.4 Provider Facts

No provider is chosen by the Founder and nothing about email is recorded in the facts record or the register. The rows below carry what the Business Architect read on 2026-12-10 (record section 5), each with that record's mark; a row not marked otherwise is UNVERIFIED. **RECOMMENDED, not decided (Business Architect, PC-17; the technology choice stays with the Enterprise Architect and the Founder-in-role):** primary **Azure Communication Services Email, India geography**; fallback **Amazon SES, Mumbai (`ap-south-1`)** behind the same `IEmailProviderClient` with its registry row disabled, chosen if the quota or acceptable-use answer is negative or a pilot deliverability test on a real owner domain shows a gap. **The first build stays on a fake client; no account is opened by this pack**, and the account is authorized only at a separate Founder start.

| # | Fact needed | Status | Check and owner |
|---|---|---|---|
| 1 | Which provider, and its terms for marketing email sent for a business. Business Architect comparison: ACS Email offers a custom domain with DKIM and SPF (the managed domain is test only), higher limits by **quota request**, a managed unsubscribe list and suppression per sender address with one-click guidance, India geography for data at rest and content processing in the resource's data location (data "may transit or be processed in other geographies" for global endpoints), one Azure bill and managed identity (ADR-010). SES Mumbai is mature with per-tenant isolation, sandbox 200 messages a day until production access, and suppression and `List-Unsubscribe` left to the sender. MSG91 is an Indian provider whose reputation and multi-tenant sender identities are unverified. **Excluded:** Zoho ZeptoMail (transactional only, its terms ban newsletters and promotions) and Brevo (data hosted in France, Germany and Belgium, a contact-list product) | VERIFIED for the ACS and SES pages read (Microsoft Learn 2026-09-23, 2025-04-16; AWS docs excerpts); SECONDARY for the exclusions, the SES price plans and the SES Mumbai region; third-party marketing terms of ACS **UNVERIFIED, ask Microsoft in writing** | Provider decision (D-EML-1); Platform IT Expert reads the terms; Microsoft's written answer on third-party marketing from owners' domains and the quota |
| 2 | Sender authentication the provider and receiving mailboxes require for the owner's own domain, and the owner steps to set it up. Mailbox rules: Gmail and Yahoo have enforced since February 2024, and Microsoft for Outlook.com senders of more than 5,000 a day since 5 May 2025: SPF and DKIM, then DMARC with alignment, one-click unsubscribe (RFC 8058 headers) on marketing mail, and a user-reported spam rate under 0.3 percent (aim under 0.1). No India-specific email sender registry was found (an absence, UNVERIFIED) | SECONDARY (mailbox rules); owner steps UNVERIFIED | Platform IT Expert; pack G section 12 already names "sender authentication; owner-owned domain" as the prerequisite |
| 3 | Unsubscribe mechanics the provider or mailboxes require (link, header, time to honour). Yahoo asks that unsubscribes be honoured within 2 days (SECONDARY); consent and withdrawal are DPDP matters for counsel (CQ-BA-8) | SECONDARY (Yahoo); the rest UNVERIFIED | Platform IT Expert, then counsel (CQ-EML-3, CQ-BA-8) |
| 4 | Bounce and complaint events: shape, signature, retry, duplicate and ordering behaviour | UNVERIFIED (owed, BA record 5.3) | Platform IT Expert |
| 5 | Message lookup by id (needed for reconciliation) and whether sending is idempotent | UNVERIFIED (owed, BA record 5.3) | Platform IT Expert. If no lookup exists, an unknown outcome is never resent (rule in 4.5) |
| 6 | Rate limits, recipient limits, attachment and size limits; for ACS the **quota and limits** the quota request would grant | UNVERIFIED (owed, BA record 5.3) | Platform IT Expert; values then live in the rule set, never in code |
| 7 | Data location and processor terms of the provider. ACS India geography is described above (fact 1); SES processor terms were **not read**; MSG91 location not found | UNVERIFIED (SES terms, MSG91); ACS VERIFIED as described | Counsel (CQ-EML-5, CQ-BA-10) |
| 8 | Per-message cost. Hand arithmetic by the Business Architect (record section 4, at the FX rate and markup stated there, 0.2 MB a message) puts ACS above SES per thousand and MSG91 between them with a fixed monthly fee; no figure is restated here | UNVERIFIED (hand arithmetic, to be re-run) | Founder registers the Thread Catalog unit (4.9) |

### 4.5 States And Idempotency

States per pack G section 6, applied **per recipient**: the send of one artifact is a parent with one child intent per recipient; the idempotency key is `(artifact digest, recipient hash)`. A duplicate email to a customer cannot be undone, so: a timeout enters `RECONCILING`; the worker looks the message up (fact 5); if the provider offers no lookup the outcome is `OUTCOME_UNKNOWN` and that recipient is **never sent again** for that digest. Recipients at dispatch are a **subset** of the approved set, never a superset (`RECIPIENT_SET_EXCEEDS_APPROVAL`). Partial completion is `partial_failure`, resumed from the stored step, never repeating a recipient that was accepted.

### 4.6 Pre-Flight Differences

| Check | Difference for E2 |
|---|---|
| 1 | Digest covers subject, body, media digests, sender identity and the recipient set digest |
| 2 | All nine checks of ADR-067 apply as relevant (`claims.domain`, `offer.terms`, `ai.label` for generated media, `voice.conduct`). Dynamic rechecks **per recipient** at dispatch: `consent.optin` for channel `email` and purpose marketing, `quiet_hours`; a recipient who fails is dropped, the rest continue |
| 3 | A unit must be registered before the first send (4.9); estimate and reserve before the fan-out |
| 4 | The sender identity is `READY` (owner domain authenticated, `SENDER_NOT_AUTHENTICATED` otherwise); WAOOAW's own domain is never a customer's sender identity |
| 5 | Scope target is the confirmed sender identity and audience digest and the window; frequency caps and quiet window from the rule set and contact preferences (no value set here) |
| 6, 7 | Unchanged; idempotency is per recipient |

### 4.7 Owner Acts And The Constitutional Engine Decision

Act 1 approves the exact subject, body and media; she sees the recipient count and the audience definition. Act 2 confirms the sender identity, the audience digest and the send window. The approval window for an email send was not named in FD-4 (posts and replies 24 hours; briefs and calendars 72). **DECIDED 2026-12-10 (Business Architect, record section 2, PC-12, launch default the Founder-in-role confirms; D-EML-3 closed): the window is 24 hours for every email send.** A Winner sequence plan keeps the 72-hour plan window, but each send is approved separately and re-checks the offer at dispatch (`offer.terms`); this supersedes the 72-hour working value of wave 4 G15-7. CE accepts both evidence ids, under the closed `operation` `email.send`, before the provider client is called (GX-EML-R001). An email to a contact with no prior consent is never eligible for a standing rule (FD-3).

### 4.8 Stop Switch And Caps

Kill switch and emergency stop per the frame; a fan-out in flight stops between recipients; late acceptances are evidence only. STOP or an unsubscribe click revokes marketing consent for that contact within minutes (pack J) and cancels queued items. Caps (recipients per send, per day) come from the rule set and schedule settings; none is set here.

### 4.9 Cost Units

`email.send` is **not** in the unit list of ADR-066 decision 7. A unit must be registered by the Founder (C-091) before enablement; until then the result is `price_unknown`, no run and no hold. **The unit name is `email.message`** (Business Architect, record section 4, PC-16): one email accepted by the provider for one recipient; its value follows the provider choice (4.4) and is the Founder's, from the Pricing Console, with no rupee amount written here. E2's email volume is not in the cost model, so plans need a send allowance before skill 15 is priced (BA record 10.3 point 5). Model calls that draft the email are metered in pack D.

### 4.10 Outside Gate

| Gate | Owner |
|---|---|
| Provider chosen and its account opened | Founder, Enterprise Architect |
| Owner authenticates her sending domain (set-up step per owner) | Each owner, guided by the agent |
| Thread Catalog unit registered | Founder |
| Counsel answers CQ-EML-1 to CQ-EML-6 | Founder engages counsel |
| Packs I and J built (consent, suppression, `email` identity) | Platform IT Expert |
| Addendum to ADR-063 for a new executor that messages a contact: written as ADR-069 (PROPOSED, 2026-12-10); needs the Founder's acceptance | Founder |

### 4.11 Requirements

| ID | Requirement | Test and where |
|---|---|---|
| GX-EML-R001 | No provider call runs without a CE decision id; the CE action is `REAL_WORK_EXECUTE_STEP` with the closed `operation` `email.send` and a missing or unlisted `operation` is denied (CE-4); every method of `IEmailProviderClient` is reachable only through the executor path | Contract test with a fake email client, .NET Docker runner |
| GX-EML-R002 | Only the exact approved subject, body, media and sender are sent; any difference is refused before a call; the recipient set at dispatch is a subset of the approved set (`RECIPIENT_SET_EXCEEDS_APPROVAL`) | Executor test |
| GX-EML-R003 | One email per `(artifact digest, recipient hash)`: a repeat returns the original receipt and sends nothing | Service test with PostgreSQL in Docker |
| GX-EML-R004 | A timeout enters `RECONCILING`; the worker looks the message up first and never resends; with no lookup the recipient is `OUTCOME_UNKNOWN` and is not sent again for that digest | Worker test with fake clock and a fake client with and without lookup |
| GX-EML-R005 | A recipient without a live `consent.optin` for `email` and marketing is dropped at dispatch (`consent_missing`); the others proceed; the result is `partial_failure`, never retried for accepted recipients | Pre-flight and executor tests with pack I fakes |
| GX-EML-R006 | Every marketing email carries a working unsubscribe link with a signed, per-recipient token; a click records STOP in the consent ledger within minutes, idempotently; a STOP arriving between approval and dispatch stops that recipient | Receiver test and recheck test with fake clock |
| GX-EML-R007 | A sender identity that is not authenticated, or is a WAOOAW domain, is refused (`SENDER_NOT_AUTHENTICATED`) | Pre-flight test with a fake verifier |
| GX-EML-R008 | Quiet hours and frequency caps from the rule set apply per recipient; a recipient in the quiet window is held to the next allowed time or dropped, never sent | Recheck test with fake clock |
| GX-EML-R009 | Bounce and complaint events are signed, idempotent by event id, recorded as observations and added to suppression; they never rewrite the intent state | Receiver test (pattern of GJ-R008) |
| GX-EML-R010 | The kill switch and an emergency stop stop the fan-out between recipients; an unreadable switch sends nothing; late acceptances are evidence only | Worker test |
| GX-EML-R011 | `SandboxGuard.Check(EMAIL, RECIPIENT_DOMAIN or address hash, recipient)` runs at pre-flight 5 before any provider call; while the guard is on (the default, absent or unreadable means on) only allow-listed recipient addresses or domains receive mail and others are refused (`SANDBOX_ONLY`); this is the interim stricter default of BA record 2: no email to customers beyond allow-listed pilot contacts | Settings contract test |
| GX-EML-R012 | The provider key never reaches DMA, a prompt, a log or an event; addresses and bodies are logged by hash and masked form only; secret-pattern scan is clean | Interface test, log scan, Docker |
| GX-EML-R013 | A send with no registered Thread Catalog unit returns `price_unknown` with no run and no hold; a costed send reserves before the fan-out and settles from actual accepted count | Catalogue and guard test |
| GX-EML-R014 | An email send is approved for 24 hours: a send past its approval expiry is refused at pre-flight 1; a Winner sequence plan keeps the 72-hour plan window but each send is approved separately and `offer.terms` is rechecked at dispatch (BA record 2, D-EML-3) | Pre-flight test with fake clock |

### 4.12 Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| D-EML-1 | **RECOMMENDED, not decided (Business Architect, record section 5, PC-17):** primary Azure Communication Services Email with the India geography, fallback Amazon SES Mumbai, on condition that Microsoft confirms **in writing** that third-party marketing sending from owners' domains is allowed and grants the quota; the first build stays on a fake client. The executor needs one platform account with many sender identities (the Business Architect's list of needs). **The Founder-in-role chooses the primary and authorizes the provider account at a separate start**, and the Enterprise Architect records the technology choice; registering `email.message` follows. **Facts still owed:** quota and limits, acceptable use for marketing, bounce and complaint event shapes, lookup by message id (facts 4 to 7 above), SES processor terms, MSG91 location. Counsel: CQ-BA-8 and CQ-EML-1 to CQ-EML-6 stand | Founder, Enterprise Architect |
| D-EML-2 | Who is the sender of record, WAOOAW or the business (decides footer text and complaint handling) | Counsel (CQ-EML-2), then Founder |
| D-EML-3 | **DECIDED 2026-12-10 (Business Architect, record section 2, PC-12, launch default the Founder-in-role confirms): the approval window class for an email send is 24 hours for every send** (see 4.7 and GX-EML-R014); a Winner sequence plan keeps the 72-hour plan window with each send approved separately | Business Architect (decided); Founder-in-role (confirms) |

**Stop** and report if a design sends to a contact without a live consent entry, sends from a domain the owner has not authenticated, resends after an unknown outcome, or exposes the provider key to DMA.

## 5. E3: Paid Advertising And The Included Boost (Campaign, Cap, Stop Rules)

### 5.1 Purpose And The Skills That Need It

Create, activate, change and pause **one approved boost or campaign** on a Meta ad account WAOOAW owns for that customer, inside a hard cap, with stop rules the owner approved. **The boost is held**: boost executors are not built until the Founder accepts the reading of REQ-05 (FD-2) and counsel answers CB-2 and CB-4 (EA batch 2 section 4.5). This section specifies the executor so it can be built behind a flag and tested with a fake client only.

| Skill | Need | Source |
|---|---|---|
| 11 Paid advertising (Boost a post) | Create, pause, change a boost or campaign; its spend-plan proposal names the executor it waits for | [Wave 5](dma-skills-wave-5-pack.md) WG5-2, SH5-5; provider hook design step 8 |
| CMP Campaign manager, 11c Dynamic creative | Campaign and creative rotation on the same executor | Skill inventory; wave 5 |
| 4 Instagram content, 5 Facebook Page | "Boost a post that is doing well" | Skill inventory |
| 9 Performance analytics, P1 Revenue attribution | Need `spend_used` events, which have no producer before this executor | Wave 2 G9-2 |

Out of this pack: upload of conversions and first-party audiences (wave 2 G-P1-4, skill 11b), and Google Ads (register G1 to G3), each needing its own addendum.

### 5.2 What Exists And What Is New

| Item | Status | Where |
|---|---|---|
| Paid campaign semantics: states `DRAFT` to `OUTCOME_UNKNOWN`, `account_model` must be `WAOOAW_MANAGED` (else `ACCOUNT_UNSUPPORTED`), `SpendReadiness` (provider amount versus WBE amount within tolerance), material change makes a successor needing new approval | Exists as pure semantics in DMA. The **executor** that acts on them is new and lives in BP | [paid_demand.py](../../../src/digital-marketing-agent/digital_marketing/paid_demand.py); demand contract 7.1 and 7.2 |
| Spend chain `authorize`, `reserve`, `charge`, `reconcile` bound to the approved and scope-confirmed digest; a `DISCREPANCY` blocks new spend; **sandbox only** | Exists | `src/billing-engine/spend_chain/` ([private_routes.py](../../../src/billing-engine/spend_chain/private_routes.py)) |
| Ad Spend Wallet and ledger (`ad_spend_wallets`, `ad_spend_ledger`, bucket `ad_spend`) | Exists in `src/billing-engine/wallet/`; the typed `GRANT_INCLUDED` entry of the EA memo does **not** exist | `src/billing-engine/wallet/` |
| `waooaw-ads-manager` (sub-account create and modify, system-user token, daily reconciliation) of ADR-026 | **Not built** (no `ads-manager` found in `src/`) | ADR-026 section 8 |
| Meta Marketing client, boost executor, spend monitor | **New** | `IMetaAdsClient`, `BoostExecutor`, `SpendMonitor` (new, BP) |
| Meta scopes today | Three Page scopes only; no `ads_management` | `MetaConnectionOptions.Scopes` in [MetaGraphClient.cs](../../../src/business-platform/Services/MetaGraphClient.cs) |

### 5.3 Connection-Interface Operations

Names follow mesh reference 8.3; the provider-neutral names of demand contract 7.3 are given for the mapping.

| Operation (neutral name) | Request (added) | Response | Errors (beyond the shared set) |
|---|---|---|---|
| `meta.ads.get_account_readiness` (`paid_media.get_account_readiness`, read-only, not an executor) | `AdAccountRef` | Facts: account bound to this relationship, funded, account spend cap present and equal to the entitlement, Page and Instagram linked, viewer access present | `needs_connection`, `READ_ACCESS_MISSING` (NEW), `ACCOUNT_CAP_MISMATCH` (NEW) |
| `meta.ads.boost.create` (`paid_media.create_campaign`; effect class `SPEND`) | `AdAccountRef`, object reference (Page post or Instagram media), approved creative digest, budget (total cap and ad-set budget), schedule, targeting, **stop rules**, funding source `ad_spend` | Receipt: campaign reference, state `PAUSED` (created paused), digest | `BOOST_INELIGIBLE` (NEW), `cap_exceeded`, `FUNDING_SOURCE_NOT_ALLOWED` (NEW), `ACCOUNT_UNSUPPORTED`, `SPEND_DISCREPANCY` (NEW name for the existing `DISCREPANCY` block), `price_unknown` |
| `meta.ads.boost.activate` (`paid_media.update_campaign`, state change only; effect class `SPEND`) | Campaign reference, version | Receipt: `ACTIVE` after read-back | as above |
| `meta.ads.boost.pause` (`paid_media.pause_campaign`; effect class `SPEND`; the one operation that may run while CE is unavailable, on the conditions of 5.5) | Campaign reference, reason (stop rule, owner, kill switch, stop, approval expiry, rejection) | Receipt: `PAUSED` after read-back | `PROVIDER_UNAVAILABLE`, `OUTCOME_UNKNOWN` |
| `meta.ads.budget.update` (`paid_media.update_campaign`; effect class `SPEND`) | New budget. **Any change is a material change: a successor version with new owner acts; never an in-place edit** | Receipt | as create |
| `meta.ads.get_status` / `get_spend` (read-only, not executors) | Campaign reference | Provider state and reported spend | `NOT_FOUND_UNPROVEN`, `OUTCOME_UNKNOWN` |

Campaign states are those of `CampaignState` in `paid_demand.py` and demand contract 7.1, unchanged.

### 5.4 Provider Facts

| # | Fact | Status | Source and date |
|---|---|---|---|
| 1 | A boost can be created by API: Facebook post via `object_story_id`; Instagram post via `object_id`, `instagram_user_id`, `source_instagram_media_id`; check `boost_eligibility_info` (Facebook Login family only) and `is_instagram_eligible`. Ineligible: media with copyrighted music or interactive filters, Instagram TV | VERIFIED | Register A1, 2026-12-09 |
| 2 | Create **PAUSED** with ad-set budgets and campaign and account spend caps; send `special_ad_categories` NONE | VERIFIED | Register A1, A8 |
| 3 | Managing other people's ad accounts needs **Full** access: 500 successful calls in 15 days, error rate under 15%, Business Verification, App Review. Limited access is for role holders only and "not for production". Business Verification of DLAI Satellite Data (OPC) Private Limited is already done | VERIFIED | Register A2, B4 |
| 4 | An agency requests access to a Page with permitted tasks `ADVERTISE` and `ANALYZE`; Instagram is assigned as a partner; each client must be managed through a separate ad account; pooling clients in one ad account is barred (Developer Policy 10.5) | VERIFIED | Register A3, A10 |
| 5 | Linking a client's Instagram account to a **WAOOAW-owned** ad account for boosts works in practice | UNVERIFIED (Meta's example covers client-owned accounts) | Register A3, W10. Check: sandbox test with two portfolios, then Meta. Owner: Founder, Platform IT Expert |
| 6 | No API adds a card, UPI or Netbanking payment method; WAOOAW adds its own by hand per portfolio. Without one, ads get no delivery | VERIFIED | Register A5 |
| 7 | A new portfolio starts with 1 ad account, 3 after a confirmed payment and delivery; no published maximum; closed accounts still count; Marketing API creation limited to 5 (the page may be stale). Raise through Meta sales or Business Support | VERIFIED | Register A10 |
| 8 | Payment limits (RBI e-mandate, auto-debit caps, about 10 ad accounts per payment method, a failed payment pauses ads and disables the account, invoicing eligibility) | UNVERIFIED (secondary) | Register A6. Check with Meta. Owner: Founder |
| 9 | Developer Policy 10.6.a (effective 3 Feb 2027): disclose spend separately from fees on request; Self-Serve Ad Terms section 13: WAOOAW warrants authority to bind the advertiser | VERIFIED | Register A11 |
| 10 | Health, beauty and fitness ad rules (age 18 and over for cosmetic content, claim limits). The personal-attributes rule is secondary-sourced | VERIFIED (rest); personal-attributes rule UNVERIFIED | Register A8 |
| 11 | The customer cannot change the account spend cap or ad-set budgets set by WAOOAW | UNVERIFIED (the register infers it from account ownership) | Register section 4. Check on the sandbox portfolio |
| 12 | Marketing API follows the Graph version setting (target v27.0); the v26.0 and v27.0 changelogs were read only for the repository's own calls, **not for ads calls** | UNVERIFIED | IT Expert facts section 1. Owner: Platform IT Expert (draft contract A) |
| 13 | Ad review, delivery and rejection statuses; spend-read fields; Marketing API rate limits; whether create calls are idempotent; a Marketing API sandbox where a boost runs with no spend | UNVERIFIED | Platform IT Expert, with Meta |
| 14 | Whether Meta and Google offer customer viewer access to a partner-managed account (needed for the read-access duty) | UNVERIFIED | EA batch 2 section 4.3 duty 4, CB-4. Owner: Platform IT Expert |

### 5.5 States, Idempotency And The Spend Rules

States are `CampaignState` (demand contract 7.1) on top of the pack G publication states. A **spending** executor never retries automatically (pack G section 6, level 2 `unknown_outcome`): a timeout on create enters `RECONCILING`, the provider is read first, and `OUTCOME_UNKNOWN` blocks a replacement. The idempotency key is per campaign version.

| Rule | Statement | Basis |
|---|---|---|
| Created paused, activated separately | Create is always `PAUSED`; activation is its own intent after readiness and the reservation | Fact 2; `paid_demand.py` |
| Funding source | Spend draws only from the customer's Ad Spend Wallet bucket `ad_spend`: the included grant first (`GRANT_INCLUDED`: a typed WAOOAW-funded entry with no cash value, not refundable, not transferable, lapses at period end, no fee and no invoice), then an ad top-up the owner chose **only if the Founder later enables it: the customer-funded top-up, Invoice 2 and the 10% fee are dormant** (not offered, opened or enabled) until his decision after the chartered accountant's and counsel's advice (EA record 3.10, D-ADS-1), so the wallet record holds no customer money meanwhile. **A credit top-up (units) never funds ad spend and ad spend never buys units**; a reservation from any other bucket is refused (`FUNDING_SOURCE_NOT_ALLOWED`) | ADR-066 decision 8; GM-R022; EA batch 2 section 4.3; EA batch 3 section 3.10 |
| Cap, four layers | A boost may not start or continue if it would pass the least of: (1) the total cap in the approved artifact, (2) the remaining included grant plus ad top-up, (3) the customer's approved monthly ad ceiling, which **counts the grant** (C-043, DC-6), (4) the provider-side account spend cap equal to the package entitlement. Layers 1 to 3 are enforced by the WBE reservation before the provider call (level 2 case 14: refused by the reservation, the owner is asked); layer 4 is the last line if the platform fails | EA batch 2 section 4.4; register section 4 |
| Stop rules | The approved artifact carries the stop rules: cap reached, end date, and any owner-set threshold (for example a cost-per-enquiry limit; the value is the owner's, never typed into a skill). A `SpendMonitor` reads provider spend on a schedule and issues a **pause** the moment any rule, the kill switch, an emergency stop, approval expiry, a revoked connection, a lost viewer access or a provider rejection holds. Spend never continues when the wallet, Decision Space, eligibility, consent, credential, Stop or exact version is not current | Demand contract 7.1, 7.2 |
| Reconciliation | Provider-reported spend and the WBE ledger stay distinct; a difference above the accepted tolerance blocks new spend and opens a reconciliation; DMA cannot compensate | Demand contract 7.2; ADR-066 |
| Pause is the safe direction | A pause reduces spend, is idempotent and is allowed while the kill switch is set. **Default and stricter rule:** a pause needs a CE decision id like any provider call. **DECIDED 2026-12-10 (Enterprise Architect, record section 3.2 and ADR-069 decision 6, PROPOSED; severable, needs the Founder separately; D-ADS-3 closed): while CE is unavailable only `meta.ads.boost.pause` at the provider, and local cancellation of queued sends with no provider call, may run, and nothing else.** (1) *Triggers:* only a condition already latched in BP: the customer's Emergency Stop, the Founder kill switch, a stop rule written into the approved artifact (cap reached, end date, owner threshold), approval expiry, a revoked connection or lost viewer access, a spend discrepancy, or the fail-safe halt itself; a **discretionary** owner pause is not included (she has the Emergency Stop). (2) *Authority:* the pause cites the CE decision id of the approved create (`parentDecisionId`) whose digest carries the stop rules; it can only set the state to paused and never activates or changes a budget or content. (3) *Evidence first, locally:* a **durable** append-only row in the BP table `safe_direction_journal`, in the database and not in memory, with a deterministic id, is written **before** the provider call; `SPEND_HALT_RECORDED` goes to CE on recovery, in order and before any other operation, with the delay recorded; a journal row not submitted within a bounded time alerts the platform owner. (4) The provider-side account spend cap (layer 4) stays the last line, and the owner and the Founder are alerted when a pause could not be sent. (5) The contract test "no provider call without a CE decision id" has exactly one named exception path for these pauses and a test that no other operation uses it (GX-ADS-R015). **If the Founder declines decision 6, the stricter rule stands** (no provider call without a CE decision, including a pause) and the provider-side cap plus the alert bound the exposure | ADR-063 section 5; C-079; ADR-031 (the Emergency Stop local-halt precedent); ADR-069 decision 6 |
| Never a standing rule | Every boost and every budget change is its own owner-approved, scope-confirmed artifact. **Reading confirmed 2026-12-10 (Enterprise Architect, record section 3.11):** a pause caused by a stop rule the owner approved inside the artifact, by the kill switch, an Emergency Stop or approval expiry is the **execution of the approved artifact, not a new approval**; a **discretionary** pause or any budget change proposed by a skill is its own approval and a successor | FD-3; EA batch 2 section 4.4; EA batch 3 section 3.11 |
| Segregation | One WAOOAW-owned sub-ad-account per customer, bound to the relationship; an account bound to another relationship is `ACCOUNT_UNSUPPORTED` | Fact 4; EA memo duty 1 |

### 5.6 Pre-Flight Differences

| Check | Difference for E3 |
|---|---|
| 1 | Digest covers object reference, creative digest, budget, schedule, targeting, stop rules and funding source; no field outside it is executed |
| 2 | `claims.domain` and age rules for health, beauty and fitness (fact 10); `offer.terms` for any price shown; the policy verdict covers the creative |
| 3 | **Strictest of all executors**: a reservation on the spend chain (`authorize`, then `reserve`) tied to the approved and scope-confirmed digest, and the Thread Catalog unit registered; `price_unknown` or an open `DISCREPANCY` refuses |
| 4 | Connector `META_ADS`, scope `ads_management`, Marketing API Full access, readiness from `meta.ads.get_account_readiness`: account bound, funded, cap present, Page and Instagram linked, **viewer access present before the first boost** |
| 5 | Scope target is the confirmed ad account, object and window, checked by `SandboxGuard.Check(ADS, AD_ACCOUNT, AdAccountRef)`; the cap check of 5.5 |
| 6, 7 | Unchanged; the switch blocks create, activate and update but **not pause** (the safe-direction pause while CE is unavailable follows 5.5 only) |

### 5.7 Owner Acts And The Constitutional Engine Decision

Act 1: she approves the exact boost (post, budget, days, audience, stop rules) in plain words and sees "boost used of included". Act 2: she confirms this ad account, this post and this window. Both records exist before `IMetaAdsClient` is called; CE `REAL_WORK_EXECUTE_STEP` accepts both evidence ids (GX-ADS-R001). Approval window: the 24-hour class for a boost; 72 hours for a campaign brief (FD-4).

### 5.8 Stop Switch And Caps

See 5.5. The Founder kill switch and the customer's Emergency Stop both pause running campaigns and block any new spend; neither releases the other.

### 5.9 Cost Units

`boost.included_spend` (platform-absorbed, registered by the Founder when the REQ-05 memo is accepted; it enters the bundle cost floor, C-089); the included boost runs as typed `GRANT_INCLUDED` entries in the customer's wallet record (`ad_spend_ledger`) with no fee and no invoice, and **no customer-funded entry is enabled**: the customer-funded top-up, Invoice 2 and the 10% fee (unit `ads.topup_fee`, the declared fee of C-056 and ADR-026 for a top-up the owner chose, not a free-standing price) are dormant until the Founder decides (D-ADS-1). Model and media units are metered in packs D and E. The monthly grant figures are Founder settings from the Pricing record, **not code**. No figure appears here.

### 5.10 Outside Gate

| Gate | Owner |
|---|---|
| Founder accepts the REQ-05 reading (FD-2); counsel answers CB-1 to CB-6 (GST, partner payment, viewer access, wallet rules, grant lapse) | Founder, Enterprise Architect, counsel |
| Meta Full access: 500 successful calls on WAOOAW's own ad account, then App Review (fact 3) | Founder, Platform IT Expert |
| Per-customer ad account, payment method added by hand, treasury and ad-account capacity (facts 6, 7, 8) | Founder |
| Sandbox proof of the Instagram link to a WAOOAW-owned account (fact 5, W10) | Founder, Platform IT Expert |
| `waooaw-ads-manager` or its replacement built; platform ads credential in Key Vault, never in DMA | Platform Architect, Platform IT Expert |
| `GRANT_INCLUDED` ledger entry and `boost.included_spend` unit | Business Architect, Founder, Platform IT Expert |
| Viewer access route verified (fact 14) | Platform IT Expert |
| CE-2 landed; Founder starts any live spend (FA-4) | Enterprise Architect, Founder |

### 5.11 Requirements

| ID | Requirement | Test and where |
|---|---|---|
| GX-ADS-R001 | No Meta Marketing call runs without a CE decision id, with exactly one named exception: the safe-direction pause of GX-ADS-R015; the CE action is `REAL_WORK_EXECUTE_STEP` with the closed `operation` among `meta.ads.boost.create`, `.activate`, `.pause`, `meta.ads.budget.update`, and a missing or unlisted `operation` is denied (CE-4) | Contract test with a fake ads client, .NET Docker runner |
| GX-ADS-R002 | Only the exact approved boost runs; any change to object, creative, budget, schedule, targeting or stop rules makes a successor version needing new owner acts, never an in-place edit | Executor and version test |
| GX-ADS-R003 | A reservation from any bucket other than `ad_spend` is refused (`FUNDING_SOURCE_NOT_ALLOWED`); a credit top-up never funds ad spend and ad spend never buys units | Guard test (extends GM-R022), Python Docker runner `tests/billing-engine/` and .NET |
| GX-ADS-R004 | A boost that would pass the artifact cap, the remaining grant plus top-up or the approved monthly ceiling is refused by the reservation and the owner is asked (level 2 case 14); a missing Thread Catalog unit is `price_unknown` | Spend-chain and executor test |
| GX-ADS-R005 | Create is always `PAUSED` and refused unless the account spend cap exists and equals the entitlement (`ACCOUNT_CAP_MISMATCH`); activation is a separate intent | Executor test with a fake ads client |
| GX-ADS-R006 | The spend monitor pauses on each stop rule: cap reached, end date, owner threshold, provider rejection; repeating a pause is harmless | Monitor test with a fake spend feed and fake clock |
| GX-ADS-R007 | A spending call is never retried automatically: a timeout on create enters `RECONCILING`, the provider is read first, and the test counts exactly one create call | Worker test |
| GX-ADS-R008 | Provider spend is compared with the WBE ledger each cycle; a difference above tolerance blocks new spend and shows the owner (`SPEND_DISCREPANCY`) | Reconcile test |
| GX-ADS-R009 | With the kill switch, an emergency stop, expired approval or revoked access set: no create, activate or update runs; running campaigns are paused; an unreadable switch blocks creates; if a pause cannot be sent the owner and Founder are alerted | Pre-flight and monitor tests |
| GX-ADS-R010 | A boost or budget change is never accepted through a standing rule; a system actor cannot create either owner record | Pre-flight test |
| GX-ADS-R011 | A campaign runs only in the ad account bound to its relationship; another relationship's account, or an `account_model` other than `WAOOAW_MANAGED`, is `ACCOUNT_UNSUPPORTED` | Executor test (extends `paid_demand.py` rule) |
| GX-ADS-R012 | Before the first boost for a customer, readiness requires viewer access, a funded account, the account cap and linked Page and Instagram; any missing item disables the boost for that customer | Readiness test |
| GX-ADS-R013 | Eligibility is read first; an ineligible object is `BOOST_INELIGIBLE` and spends nothing; `special_ad_categories` is NONE; age and claim rules come from the rule set | Executor test with fake client |
| GX-ADS-R014 | `SandboxGuard.Check(ADS, AD_ACCOUNT, AdAccountRef)` runs at pre-flight 5 before any client call and refuses with `SANDBOX_ONLY` an account outside the allow-list (absent or unreadable setting means on); no live spend runs until the Founder starts it and the provider is in test or sandbox mode; the platform ads token and its mode must match the environment or the service refuses to start (pattern of `money_mode.py`); the token never reaches DMA, a log or an event | Settings contract test; secret scan |
| GX-ADS-R015 | The safe-direction pause (ADR-069 decision 6) runs while CE is unavailable only for `meta.ads.boost.pause` and the local cancellation of queued sends, only for a trigger already latched in BP, citing the `parentDecisionId` of the approved create and only setting the state to paused; a durable `safe_direction_journal` row with a deterministic id is written before the provider call; `SPEND_HALT_RECORDED` is submitted to CE on recovery in order and before any other operation; an unsubmitted row past the bounded time alerts the platform owner; no other operation and no discretionary owner pause uses the path. If the Founder declines decision 6 the path is absent and the pause needs a CE decision id | Contract test with a fake ads client and a fake CE that is unavailable and then recovers, journal row read back after a service restart, .NET Docker runner with PostgreSQL |

### 5.12 Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| D-ADS-1 | **DECIDED in part 2026-12-10 (Enterprise Architect, record section 3.10): one model, contingent on the Founder's acceptance of the batch 2 reading (FF-2).** (1) The customer's Ad Spend Wallet **record** (`ad_spend_wallets`, `ad_spend_ledger`, bucket `ad_spend`) stays as the C-056 segregation instrument. (2) The included boost is typed WAOOAW-funded `GRANT_INCLUDED` entries, spent first, with no fee and no invoice. (3) The customer-funded top-up, Invoice 2 and the 10% fee are **dormant** (neither retired nor offered) until the Founder decides after the chartered accountant's and counsel's advice; ADR-026 sections 2 to 4 stay accepted text and are amended then. (4) Until then the wallet record holds no customer money. (5) The register's "retire the wallet" is read as "retire the **customer-funded** wallet and Invoice 2". (6) A credit top-up never funds ad spend and ad spend never buys units. **ROUTED to the Founder (one question):** confirm that the top-up, Invoice 2 and the 10% fee stay dormant until that advice, with the included boost run as grant entries in the wallet record; if he prefers to retire the top-up outright, ADR-026 sections 2 to 4 are superseded by an amendment and the grant model still stands | Founder (the one confirmation); counsel and the chartered accountant (CB-1 to CB-6) |
| D-ADS-2 | Whether to build `waooaw-ads-manager` of ADR-026 or place its duties in BP | Platform Architect, Enterprise Architect |
| D-ADS-3 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.2 and ADR-069 decision 6, PROPOSED; severable): a pause may run without a fresh CE decision when CE is down, narrowly** (the conditions of 5.5 and GX-ADS-R015). **ROUTED to the Founder:** accept or decline decision 6 separately; if he declines, the stricter rule stands (a pause needs a CE decision id) | Founder (accepts or declines decision 6) |
| D-ADS-4 | Stop-rule thresholds the owner may set and their defaults | Business Architect, Founder |

**Stop** and report if a design retries a spending call automatically, lets a credit top-up fund ad spend, lets one customer's grant or top-up pay for another's, spends outside the sandbox list, puts the platform ads token anywhere DMA can read, or enables the boost before the REQ-05 reading and counsel's CB-2 and CB-4.

## 6. E4: Booking And Payment

### 6.1 Purpose And The Skills That Need It

Hold and confirm a booking on the owner's calendar for an enquirer, and collect an advance payment **to the owner**, only as the owner approved. WAOOAW never sends the customer a message through this executor: the booking confirmation and the payment link go out only through E5 or E2, with their consent and window checks.

| Skill | Need | Source |
|---|---|---|
| P8 Booking, payment and catalogue | Customers book and pay in advance | Skill inventory (wave not yet written) |
| AVL Availability and travel planner | Offers real slots from hours, travel time and bookings | Skill inventory; lead-handling walkthrough gap |
| 7b Lead conversation management | `BOOKING_PENDING` and `BOOKED` lead states | `lead_management.py`; pack J |
| 16 Customer lifecycle; P1 Revenue attribution | Reminders; booking link and booked events (`booked` has no producer today) | Skill inventory; wave 2 G-P1-1 |

The services **catalogue** half of P8 is not an executor: a Meta services catalogue is NO-GO (register C1); the service menu is the platform's own source of truth pushed to Google (E1) and sent by message (register C2).

### 6.2 What Exists And What Is New

| Item | Status | Where |
|---|---|---|
| Lead states `BOOKING_PENDING`, `BOOKED` and the legal transitions | Exists as pure semantics; the enum must be aligned to contract 7.5 (GJ-R001) | [lead_management.py](../../../src/digital-marketing-agent/digital_marketing/lead_management.py) |
| Razorpay client for **WAOOAW's own** account: order, fetch, refund, signature checks; a live key outside production stops start-up | Exists, for hire billing | [razorpay_client.py](../../../src/billing-engine/payment/razorpay_client.py), [money_mode.py](../../../src/billing-engine/payment/money_mode.py) |
| Webhook handler: HMAC and idempotency; it **bypasses signature checks for demo and UAT coupon orders** | Exists, for hire billing. **That bypass must not be copied** | [webhook.py](../../../src/billing-engine/payment/webhook.py) |
| Hire checkout in BP | Exists, for hire billing | [RelationshipPaymentService.cs](../../../src/business-platform/Services/RelationshipPaymentService.cs) |
| Booking storage, slot hold, payment link for a business's customers, the business's merchant account, the receiver for its webhooks | **None. New.** **DECIDED 2026-12-10 (Enterprise Architect, record section 3.2, D-BKP-3 closed; ADR-069 decision 7): booking storage lives in BP inside the ADR-068 Contact Book, per relationship, under the same row security, retention (life of the relationship plus 90 days), erasure and no-pooling rules:** table `booking_holds` (service, slot, state, hold expiry, contact reference, lead case reference, an opaque payment reference and status) with a database constraint of one live hold per owner and slot. A minimal record of what was booked, **not a booking product** (no calendar, no staff scheduling, no rules engine). **The owner's own calendar is not integrated at launch**; a calendar connection would be a later scope group of the Google connection under its own decision | `BookingExecutor`, `IPaymentProviderClient` (new, BP); `booking_holds` in the Contact Book migration |

### 6.3 Connection-Interface Operations

| Operation | Request (added) | Response | Errors (beyond the shared set) |
|---|---|---|---|
| `booking.hold` (admitted, ADR-069; effect class `RESERVATION`) `HoldBookingAsync` | Contact reference, service, slot (from the owner's hours and travel, skill AVL), approved price reference, hold expiry | Receipt: booking reference, state `HELD`, expiry | `SLOT_UNAVAILABLE` (NEW), `offer.terms` hold |
| `booking.confirm` (admitted, ADR-069; effect class `RESERVATION`) `ConfirmBookingAsync` | Booking reference, version | State `CONFIRMED` (lead `BOOKED`) | `SLOT_UNAVAILABLE`, `VERSION_CONFLICT` |
| `booking.cancel` (admitted, ADR-069; effect class `RESERVATION`) `CancelBookingAsync` | Booking reference, reason | State `CANCELLED` | none beyond the shared set |
| `payment.link.create` (admitted, ADR-069; effect class `MONEY_REQUEST`) `CreatePaymentLinkAsync` | Booking reference, **approved amount and currency**, payee account reference | Receipt: opaque payment reference, link reference (never a secret), expiry | `AMOUNT_MISMATCH` (NEW), `PAYMENT_ACCOUNT_NOT_READY` (NEW) |
| `payment.get_status` (read-only, not an executor) `GetPaymentStatusAsync` | Payment reference | `PENDING`, `PAID`, `FAILED`, `EXPIRED`, `NOT_FOUND_UNPROVEN`, `OUTCOME_UNKNOWN` | none beyond the shared set |
| Payment webhook receiver (inbound) | Signed provider event | Observation recorded once | `AUTHORITY_DENIED` (bad signature), `IDEMPOTENCY_CONFLICT` |

Refunds are **not** in this set: a refund moves money; it needs the Enterprise Architect's addendum and counsel (CQ-BKP-4). Until then the owner refunds from her own gateway.

### 6.4 Provider Facts

| # | Fact | Status | Source and date |
|---|---|---|---|
| 1 | Live keys need a live business website with policy pages; website verified "within 3 working days"; per-method approval averages 10 working days; treatment of a one-person company is not stated; Demo or staging acceptance is not stated and must not be relied on | VERIFIED (times); OPC treatment UNVERIFIED | Register RZ1. This is for **WAOOAW's own** merchant account |
| 2 | Prohibited: bulk marketing tools and resellable credits. Terms 2.34: the account holder remains responsible for all actions initiated through an AI agent on its platform | VERIFIED | Register RZ2 |
| 3 | Fees and settlement terms (fee schedule, settlement timing, reserve at Razorpay's discretion, refunds never reverse the fee, a chargeback response deadline) | VERIFIED (page dated May 2026); net UPI rate UNVERIFIED | Register RZ3. Not restated here |
| 4 | **Razorpay (Business Architect, record section 6.1, read 2026-12-10):** (a) **Technology Partner OAuth**: a platform signs up as a Technology Partner (by contacting Razorpay support), registers an application on the Partner Dashboard, asks each business to authorise, and receives a per-business access token to access payments, refunds and disputes on **that business's own Razorpay account**; the business is not asked for key and secret ("the security information remains safe with Razorpay"); tokens expire every 90 days and are refreshed; access can be revoked. **Scopes available to a partner, partner terms and fees were not read.** (b) **Route (marketplace model)**: the platform is the Razorpay merchant, sellers are Linked Accounts, funds are split and settled to them; under the RBI payment-aggregator guidelines of September 2025 a Route user must show a domestic or export turnover above a stated threshold (a GST-3B test) and a payer-payee transparency declaration, and Route access of users who missed the 31 December 2025 deadline was disabled | VERIFIED (Razorpay docs "About OAuth", "Build Integration" and "About Route", fetched 2026-12-10); scopes, partner terms and fees UNVERIFIED | **Razorpay in writing** (D-BKP-1, D-BKP-2): Technology Partner eligibility for a one-person company SaaS; partner terms and fees; the scopes a partner token can hold (create order or payment link, read payment, refund or not); whether a token can be limited to read-and-create without refund; webhook event ids, retries and signature header (fact 5); test-mode behaviour (fact 6); whether an AI-agent product is permitted (Terms 2.34, fact 2); token revocation behaviour. Owner: Platform IT Expert, Founder |
| 5 | Webhook event identifier, retry schedule, duplicate and out-of-order behaviour; the name of the signature header | UNVERIFIED (the existing handler verifies a signature over order and payment ids; read it, then Razorpay's reference) | Platform IT Expert |
| 6 | Test-mode behaviour for orders, links and webhooks | UNVERIFIED (the code shows `rzp_test_` and `rzp_live_` key prefixes only) | Platform IT Expert |
| 7 | Appointments on Facebook and Instagram are owner-set; no official API found, so a booking cannot be pushed there | VERIFIED (absence recorded) | Register C2 |
| 8 | GST service code for bookings and the subscription is unsettled | UNVERIFIED | Register RZ5. Owner: the chartered accountant, through the Founder |
| 9 | Where the booking record lives, and the owner's calendar system. **DECIDED 2026-12-10 (EA record 3.2, ADR-069 decision 7):** the record lives in BP in the Contact Book (`booking_holds`, 6.2); the owner's own calendar is not integrated at launch (the availability skill reads the owner's stated hours, buffers and the holds) | Decided | Wave 2 G9-6; ADR-069 decision 7 |

### 6.5 States And Idempotency

Booking states (executor-owned; lead states stay those of contract 7.5): `REQUESTED`, `HELD`, `CONFIRMED`, `CANCELLED`, `EXPIRED`, `FAILED`, `OUTCOME_UNKNOWN`. Mapping: `REQUESTED` and `HELD` are lead `BOOKING_PENDING`; `CONFIRMED` is `BOOKED`. Payment states: `LINK_ISSUED`, `PAID`, `FAILED`, `EXPIRED`, `RECONCILING`. Intent states are pack G's.

| Rule | Statement |
|---|---|
| Slot uniqueness | One live booking per owner and slot, enforced by a database constraint, so two concurrent holds cannot double-book |
| Hold expiry | An unpaid hold is released at its expiry; a payment arriving after expiry is `RECONCILING` and the owner decides; never a silent double-booking |
| Create idempotency | One order or link per intent; a timeout on create enters `RECONCILING` and the provider is looked up by the intent reference before anything else; no second order blind |
| Webhook idempotency | An event is processed **once**, keyed by the provider's event identifier (UNVERIFIED, fact 5) together with the payment reference. A duplicate is ignored, the same event id with a different digest is `IDEMPOTENCY_CONFLICT`, and an event for a payment not yet recorded is held and re-evaluated, so out-of-order delivery cannot confirm a booking wrongly |
| Signature | The raw body is verified with the HMAC before any parsing; a bad signature changes nothing. **No bypass flag in any environment** |
| Amount check | The captured amount and currency must equal the approved artifact; a mismatch leaves the booking unconfirmed, alerts the owner and enters `RECONCILING`; no automatic refund |
| Sweep | A scheduled reconciliation fetches the status of every open payment, so a lost webhook cannot leave a booking stuck |

### 6.6 Pre-Flight Differences

| Check | Difference for E4 |
|---|---|
| 1 | Digest covers customer reference, service, slot, price reference, amount, currency and payee account reference. A price must equal the owner's approved list (`offer.terms`); DMA never quotes outside it (`PROHIBITED_COMMITMENTS`) |
| 2 | `offer.terms`, `claims.domain`; takeover classes (a large group, a disputed or sensitive case) force hand-over; an apparent minor goes to the owner |
| 3 | No WAOOAW unit for the payment itself (the customer pays the owner's merchant account); units of the messages that carry the link are charged by E5 and E2 |
| 4 | Connector `PAYMENT_ACCOUNT`: the owner's merchant account is ready and **the gateway mode matches the environment** (live only in production; pattern of `money_mode.py`) |
| 5 | Scope target is the confirmed slot, amount and payee account, the payee account checked by `SandboxGuard.Check(PAYMENT, PAYEE_ACCOUNT, ref)`; the slot must still be free |
| 6, 7 | Unchanged; idempotency is per intent and per webhook event |

### 6.7 Owner Acts And The Constitutional Engine Decision

At launch each booking and each payment request is a proposal the owner approves (FD-3: a standing rule is deferred; anything with money is never eligible). Act 1: she approves the customer, the service, the slot and the exact amount. Act 2: she confirms this slot and this payee account. CE accepts both evidence ids before `IPaymentProviderClient` is called and before a booking is confirmed (GX-BKP-R001). Payment secrets are never in DMA: DMA sees a payment reference and a status (GX-BKP-R008).

### 6.8 Stop Switch And Caps

The kill switch and an emergency stop block new holds, confirmations and payment links; payments already captured are recorded as evidence and are never reversed by the platform. Caps: an amount ceiling per payment request and a daily count come from the rule set and the owner's approved list; none is set here.

### 6.9 Cost Units

None for the payment itself. The gateway fee is charged to the owner's merchant account (fact 3). The model calls and the message units of the confirmation are metered elsewhere (packs D, M and E5). If the Thread Catalog finds a WAOOAW-side cost, a unit is registered before enablement.

### 6.10 Outside Gate

| Gate | Owner |
|---|---|
| Whose merchant account takes the customer's money (D-BKP-1); Razorpay's written answer to fact 4 | Founder, Platform IT Expert |
| For WAOOAW's own account: production website, then live keys (fact 1) | Founder |
| Counsel answers CQ-BKP-1 to CQ-BKP-5; GST code (fact 8) | Founder engages counsel and the chartered accountant |
| Security Architect's custody review of the Technology Partner OAuth token (a smaller custody class than an owner's full gateway secret, but still reviewed) and of any owner gateway secret, if one is ever to be held (D-BKP-2) | Security Architect, Enterprise Architect |
| Booking record location is decided (ADR-069 decision 7); lead enum alignment to contract 7.5 is the first task of pack J (EA record 3.8) | Platform IT Expert |
| Addendum to ADR-063 for a money-moving executor: written as ADR-069 (PROPOSED, 2026-12-10); needs the Founder's acceptance | Founder |

### 6.11 Requirements

| ID | Requirement | Test and where |
|---|---|---|
| GX-BKP-R001 | No payment-provider call and no booking confirmation runs without a CE decision id; the CE action is `REAL_WORK_EXECUTE_STEP` with the closed `operation` among `booking.hold`, `booking.confirm`, `booking.cancel`, `payment.link.create`, and a missing or unlisted `operation` is denied (CE-4) | Contract test with a fake payment client, .NET Docker runner |
| GX-BKP-R002 | Only the exact approved slot, price, amount, currency and payee account are used; a price outside the owner's approved list is refused (`offer.terms`); a changed field is refused before any call | Executor test |
| GX-BKP-R003 | The same request twice makes one booking and one hold; two concurrent holds on one slot leave one winner (`SLOT_UNAVAILABLE` for the other) | Service test with PostgreSQL in Docker |
| GX-BKP-R004 | A timeout on payment-link creation enters `RECONCILING`; the provider is looked up by the intent reference; the test counts one order | Worker test with fake clock and fake client |
| GX-BKP-R005 | A webhook with a bad signature is refused and changes nothing; the raw body is verified first; no environment has a bypass | Receiver test |
| GX-BKP-R006 | Each provider event is processed once; a duplicate is ignored; the same id with a different digest is `IDEMPOTENCY_CONFLICT`; shuffled and duplicated event sequences end in the same state | Receiver test with a scripted fake event stream |
| GX-BKP-R007 | A captured amount or currency that differs from the approved artifact leaves the booking unconfirmed, alerts the owner and enters `RECONCILING`; nothing is refunded automatically | Executor test |
| GX-BKP-R008 | No payment key, secret or webhook secret reaches DMA, a prompt, a log, an event or a receipt; the interface has no member returning one; secret-pattern scan is clean | Interface test and secret scan, Docker |
| GX-BKP-R009 | A gateway mode that does not match the environment stops start-up, and the executor refuses to run (pattern of `money_mode.py`) | Settings and start-up test |
| GX-BKP-R010 | An unpaid hold is released at expiry; a payment after expiry is `RECONCILING` and the owner decides; no double booking | Fake clock test |
| GX-BKP-R011 | A scheduled sweep fetches the status of every open payment and settles bookings whose webhook was lost | Sweep test |
| GX-BKP-R012 | The kill switch and an emergency stop block new holds, confirmations and links; an unreadable switch blocks them; a captured payment is recorded as evidence and not reversed | Pre-flight test |
| GX-BKP-R013 | `SandboxGuard.Check(PAYMENT, PAYEE_ACCOUNT, payeeAccountRef)` runs at pre-flight 5 before any provider call; while the guard is on (the default, absent or unreadable means on) only allow-listed payee accounts in the provider's test mode are accepted and others are refused (`SANDBOX_ONLY`) | Settings contract test |
| GX-BKP-R014 | The executor has no message-sending path: the confirmation and the link are queued to E5 or E2 and pass their consent, window and quiet-hours checks | Interface surface test and integration test with fakes |
| GX-BKP-R015 | Bookings are stored only in `booking_holds` inside the Contact Book (ADR-068, ADR-069 decision 7), per relationship, under the same row security, retention (life of the relationship plus 90 days), erasure and no-pooling rules; the table holds service, slot, state, hold expiry, contact reference, lead case reference and an opaque payment reference and status only, with a database constraint of one live hold per owner and slot; the executor reads or writes no other booking store and integrates no owner calendar | Migration and erasure test with PostgreSQL in Docker |

### 6.12 Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| D-BKP-1 | **RECOMMENDED, not decided (Business Architect, record section 6, PC-18): Model A, the owner's own Razorpay account connected by the owner through Razorpay's Technology Partner OAuth** (fact 4). WAOOAW never touches the customer's money, the owner is merchant of record and settlement goes to her bank; WAOOAW is outside the flow of funds. Model B (a WAOOAW-held account that collects and pays out) is **not recommended** and stays a **Stop** (payment-aggregator exposure, CQ-BA-6); Model C (Route) only with counsel and the turnover test (a Founder fact, GST-3B). The first build runs against a fake client, and a pilot only with an owner who already has an **activated** Razorpay account. **Fallback** if Razorpay will not enrol WAOOAW as a Technology Partner or the scope cannot create payment links: skill P8 **without payment** (catalogue and booking, the owner collecting by her own UPI or link, "paid" recorded only on her confirmation). **Needs Razorpay in writing** (the items of fact 4), **counsel** (CQ-BA-5, CQ-BA-6, and CQ-BKP-1 to CQ-BKP-5), and the **Founder**: open the Technology Partner conversation himself, name the pilot owner, confirm Model A | Founder, Enterprise Architect, counsel |
| D-BKP-2 | **DECIDED in part (ADR-069 decision 5, PROPOSED, record 3.2):** no owner payment-gateway secret is held by WAOOAW in any design admitted; the architecture admits only (i) a payment link created in the owner's own account through an approach the gateway confirms **in writing** works with a restricted or partner credential that cannot charge or refund, or (ii) a link the owner supplies; **stop** if the only design needs a full secret and bring a custody class to the Security Architect and the Founder; the signature bypass of the hire flow is never copied. **Business Architect (PC-18):** the OAuth token, not the key secret, is a smaller custody class than this decision feared, though it still needs the Security Architect's review (liability for agent actions on the owner's account: CQ-BA-7, extending CQ-BKP-3). **Still open:** the Security Architect's review and Razorpay's written answer on the scopes | Security Architect, Enterprise Architect |
| D-BKP-3 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.2, ADR-069 decision 7): booking storage is `booking_holds` in the BP Contact Book (6.2, GX-BKP-R015); the owner's own calendar is not integrated at launch** (fact 9) | Enterprise Architect (decided) |
| D-BKP-4 | Whether refunds enter a later set | Enterprise Architect, counsel |

**Stop** and report if a design holds a payment secret in DMA, copies the signature bypass of the hire flow, confirms a booking on an unverified or mismatched payment, has WAOOAW collect a customer's money without counsel, or sends the customer a message outside E5 or E2.

## 7. E5: Replies And Messages On Instagram And Facebook (Comments And Messages) And The Business's Own WhatsApp Number

### 7.1 Purpose And The Skills That Need It

Reply to a comment, send a private reply, answer a direct message, and message a customer on WhatsApp, **only** with text the owner approved, only to someone the platform may contact, and only inside the channel's window.

| Skill | Need | Source |
|---|---|---|
| 7b Lead conversation management | Answer enquiries, send a booking link, hand over | Skill inventory; pack J |
| 7 WhatsApp business engagement | Messages on the business's own number | Skill inventory |
| 4 Instagram, 5 Facebook Page | Comment replies ("reply to comments from approved templates"; no executor and no comment source yet) | [Wave 5](dma-skills-wave-5-pack.md) G4-3, G5-3; provider hook design step 5 |
| P5 Reputation management, 20 Crisis communications | Replies to comments, holding statements | Wave 2 G20-6 |
| E4 booking and E2 email | Carry the confirmation and the payment link | This pack |

Out of this pack: hiding or deleting comments, likes (Facebook comment likes are GO, Instagram likes are NO-GO, register E1 and E2), and the owner's own WhatsApp channel on WAOOAW's numbers (that is the owner channel of pack N, not an executor).

### 7.2 What Exists And What Is New

| Item | Status | Where |
|---|---|---|
| Comment, message or reply scopes on a Meta connection | **None.** Only `pages_show_list`, `pages_manage_posts`, `pages_read_engagement` are requested; no reply, comment, messaging or Instagram scope | [MetaGraphClient.cs](../../../src/business-platform/Services/MetaGraphClient.cs) (`MetaConnectionOptions.Scopes`) |
| Any reply, comment or message write by the Meta adapters | None; Instagram reads media only; Facebook text publish only | [MetaSocialAdapter.cs](../../../src/business-platform/Services/MetaSocialAdapter.cs) |
| WhatsApp dispatch, outbox, template projection, capability gate | Exists for the **owner and guest channel on WAOOAW's own per-environment numbers** (ADR-053). The pattern is reusable; the numbers and credentials are not | [WhatsAppCloudProviderAdapter.cs](../../../src/business-platform/Services/WhatsAppCloudProviderAdapter.cs), [WhatsAppOutboxService.cs](../../../src/business-platform/Services/WhatsAppOutboxService.cs), `WhatsAppCapabilityGate.cs`, `WhatsAppTemplateProjection.cs` |
| Inbound receiver, contact, thread, consent, STOP, mute | Specified (pack J, ADR-068), **not built**; built first against a fake channel | Pack J section 5 |
| A business-owned WhatsApp connection, the partner route, the executors | **New**; the WhatsApp half is held for the parked partner decision | `MessagingExecutor`, `IMetaMessagingClient`, `IWhatsAppBusinessClient` (new, BP) |

### 7.3 Connection-Interface Operations

| Operation | Request (added) | Response | Errors (beyond the shared set) |
|---|---|---|---|
| `instagram.comment.reply` / `facebook.comment.reply` (catalogue; effect class `PUBLIC_REPLY`) `ReplyToCommentAsync` | Comment reference (top-level), approved reply text | Receipt: opaque reply reference | `COMMENT_NOT_REPLYABLE` (NEW: hidden, deleted or not top-level), `content_rejected`, `RATE_LIMITED`, `thread_muted` |
| `meta.private_reply.send` (admitted, ADR-069; effect class `DIRECT_MESSAGE`) `SendPrivateReplyAsync` | Comment reference, approved text | Receipt | `PRIVATE_REPLY_ALREADY_SENT` (NEW), `window_closed` |
| `instagram.dm.reply` / `facebook.messenger.reply` (admitted, ADR-069; effect class `DIRECT_MESSAGE`) `ReplyToMessageAsync` | Thread reference, approved text | Receipt | `window_closed`, `consent_missing`, `SUPPRESSED`, `thread_muted`, `takeover_required` |
| `whatsapp.session.reply` (catalogue; effect class `DIRECT_MESSAGE`) `SendWhatsAppSessionReplyAsync` | Thread reference, approved text (inside the window only) | Receipt | `window_closed`, `consent_missing`, `OWN_NUMBER_NOT_ALLOWED` (NEW) |
| `whatsapp.template.send` (catalogue; effect class `DIRECT_MESSAGE`) `SendWhatsAppTemplateAsync` | Contact reference, approved template (name, locale, variable values matching the schema, purpose, opt-in evidence reference) | Receipt | `TEMPLATE_NOT_APPROVED` (NEW), `consent_missing`, `OWN_NUMBER_NOT_ALLOWED`, `price_unknown` |
| `message.get_status` (read-only, not an executor) | Original context and correlation | `PROCESSING`, `PUBLISHED` (provider accepted), `FAILED`, `NOT_FOUND_UNPROVEN`, `OUTCOME_UNKNOWN` | none beyond the shared set |

Provider acceptance, delivery and read are independent observations and never rewrite the intent state (ADR-053 decision 7).

### 7.4 Provider Facts

| # | Fact | Status | Source and date |
|---|---|---|---|
| 1 | Instagram: reply with `POST /{comment}/replies`; hide and delete exist; top-level comments only; no replies to hidden comments; 4800 times impressions calls per 24 hours; webhooks recommended; Advanced Access for accounts we do not own. Facebook reply: `POST /{object}/comments` with the MODERATE task and `pages_manage_engagement` | VERIFIED | Register E3, 2026-12-09 |
| 2 | Private reply to a comment: only **one** message to the commenter, within 7 days; follow-ups only if the user replies and within 24 hours of the reply; the Human Agent tag gives a separate 7-day window for manual replies; tags cannot carry promotion; three tags return error 100 from 27 April 2026 | VERIFIED | Register E4 |
| 3 | Permissions: `instagram_manage_comments` (comment replies); `pages_manage_engagement`; `instagram_manage_messages`; `pages_messaging`. Advanced Access needs Business Verification (done) and App Review; submissions: 3 in progress, 15 (developer) or 30 (portfolio) per rolling 30 days; combine one use case's permissions in one submission | VERIFIED | IT Expert facts section 4; hook design; register B3 |
| 4 | Webhooks: the app must be Live; HTTPS; verify-token challenge; `X-Hub-Signature-256` HMAC; up to 1000 updates per batch; duplicates possible; no replay | VERIFIED | Register B6 |
| 5 | Automated replies: bots "at very high frequencies" count as spam; where law requires, automated chat must disclose; Meta recommends disclosure and an escalation path; no outright ban on AI replies found | VERIFIED | Register P1 |
| 6 | The standard Instagram and Messenger direct-message window length (outside the private-reply case of fact 2) | UNVERIFIED | Register has no row. Owner: Platform IT Expert; pack I reads the window length from the rule set |
| 7 | WhatsApp: contact only with opt-in that names the business; categories marketing, utility, authentication; mixed content is marketing; conversations start with approved templates; free-form only inside 24 hours | VERIFIED | Register P4, WA3 |
| 8 | WhatsApp AI-provider clause (Terms 4.7): bars AI providers when the AI is the primary functionality "as determined by Meta in its sole discretion"; automation inside the 24-hour window needs prompt, clear and direct escalation; no WhatsApp data to train AI models. Whether a business-scoped multi-business agent is "general-purpose" is open | UNVERIFIED (Meta decides; register verdict "uncertain, leaning allowed") | Register P2, WA4, W3 |
| 9 | A business's own number is connected by Embedded Signup; as a Tech Provider alone each customer must attach a payment method; the route that keeps "customer pays nothing" is a Multi-Partner Solution with an Indian Solution Partner (RFP shortlist in the register); WAOOAW must meter and cap sends in its own gateway because Meta hides cost on credit-line accounts. **Parked by the Founder** | VERIFIED (routes); partner availability and INR terms UNVERIFIED | Register WA1, WA2, W11 |
| 10 | Whether a customer sending only free-tier messages must attach a payment method (Meta's two pages disagree) | UNVERIFIED | Register WA6. Check in a sandbox |
| 11 | Healthcare: WhatsApp policy lists medical and healthcare products as prohibited; appointment and utility messaging only after manual compliance review | VERIFIED (policy text); Meta's position in writing UNVERIFIED | Register P3, W2 |
| 12 | Message prices are on Meta's INR card recorded in register WA5; the platform's figures come **from the Thread Catalog** | VERIFIED (card); platform figures not restated | Register WA5 |
| 13 | Instagram and Messenger direct messages carry no per-message fee | VERIFIED (register text) | Register section 4b, hook design |
| 14 | Request and response shapes, idempotency and status lookup for comment replies, DMs and WhatsApp sends; how to read back a comment's replies for reconciliation | UNVERIFIED | Platform IT Expert, from Meta's current reference |

### 7.5 States And Idempotency

States per pack G section 6. A customer-facing message cannot be taken back, so **no executor here retries a send automatically after a timeout**: the worker reads the provider first (fact 14) and `OUTCOME_UNKNOWN` blocks a replacement. The idempotency key is `(thread or comment reference, artifact digest)`: one reply per approved digest. A template send is **costed**, so it is also a spending action for retry purposes (never automatic) and follows reserve, settle, release (pack M). A comment or direct-message reply that costs nothing may retry once on `RATE_LIMITED` (pack G section 9).

### 7.6 Pre-Flight Differences

| Check | Difference for E5 |
|---|---|
| 1 | Digest covers the target (comment, thread or contact), the exact text or the template name, locale and variable values |
| 2 | All of ADR-067 applies. **Dynamic rechecks at dispatch:** `consent.optin` (a customer-initiated chat covers **replying to that enquiry only**, not marketing; STOP revokes all marketing), `channel.window` (WhatsApp 24 hours from the last inbound message, window length from the rule set; the Instagram private-reply window of fact 2), `quiet_hours`. Also: `ai.disclosure` (the first reply says it is an assistant, with an escalation path), `thread_muted` (the owner typed; pack J), takeover classes (`takeover_required`), apparent minor to the owner, `offer.terms` for any price. `ALLOW_WITH_CHANGES` at execution is never executed |
| 3 | WhatsApp template sends reserve a unit (`whatsapp.template_utility` or `whatsapp.template_marketing`); the category follows the content (mixed is marketing). Comment and direct-message replies carry model units only |
| 4 | Connector and scopes per channel (facts 1, 3); WhatsApp: a **business-owned** connection only. A scope upgrade is never silent (pack H) |
| 5 | Scope target is the confirmed account, thread or comment and window, the account or number checked by `SandboxGuard.Check(MESSAGING, ACCOUNT or NUMBER, ref)`. **WAOOAW's own numbers are never an end-customer channel** (ADR-068 decision 3; ADR-053): a connection whose number is one of the environment numbers is refused (`OWN_NUMBER_NOT_ALLOWED`) |
| 6, 7 | Unchanged; idempotency per reply |

### 7.7 Owner Acts And The Constitutional Engine Decision

Replies and messages are **proposals the owner approves, never automatic** (FD-19). At launch every one needs both acts: act 1 approves the exact text; act 2 confirms **this thread or comment on this account**. A standing rule is deferred (FD-3) and is never eligible for a first message to a new contact. Many replies a day cannot each cost the owner a tap: the daily digest carries them (pack F, pack N), and batch confirmation from the digest records one scope record per item. CE accepts both evidence ids before any Meta or WhatsApp client is called (GX-MSG-R001).

### 7.8 Stop Switch And Caps

Kill switch and emergency stop per the frame; the thread-level mute (pack J) is separate and owner-owned. Send-rate caps per account come from the rule set so the account is never treated as spam (fact 5); WhatsApp metering and caps live in WAOOAW's own send gateway (fact 9). No value is set here.

### 7.9 Cost Units

`whatsapp.template_utility` and `whatsapp.template_marketing` (ADR-066 decision 7). The unit list had **no unit for an in-window WhatsApp service reply**; register WA5 shows service messages are charged after the free allowance. **The unit is named `whatsapp.service_reply`** (Business Architect, record section 4, PC-16): one free-form reply inside the 24-hour window, used by `whatsapp.session.reply` and skill 7b (D-MSG-4); Meta's card is per message, not per conversation. **The Founder decides whether to register it or absorb the cost** before the business number is enabled (value the Founder's; no rupee amount is written here). Instagram and Messenger messages and comment replies have no provider fee (fact 13); model calls are metered in pack D. The monthly per-business WhatsApp cap is a **cost cap, not a count**, enforced in WAOOAW's own sender (BA record 2; the figure is the Founder's, Pricing Console).

### 7.10 Outside Gate

| Gate | Owner |
|---|---|
| Meta App Review, second submission: `instagram_manage_comments`, `pages_manage_engagement`, `instagram_manage_messages`, `pages_messaging`, then Advanced Access; the Live app and webhooks | Founder |
| Scope-extension step and owner re-consent (pack G update U1, pack H) | Platform IT Expert |
| WhatsApp business number: the partner decision (RFP of register WA2), Embedded Signup, Meta's written view on the AI clause (W3, W2), templates for the business number approved | Founder |
| Counsel answers CQ-MSG-1 to CQ-MSG-5 | Founder engages counsel |
| Packs I and J built (consent, STOP, window, mute) | Platform IT Expert |
| Addendum to ADR-063 for a new executor that messages a contact, written as ADR-069 (PROPOSED, needs the Founder's acceptance); an end-customer transport decision before any live channel (ADR-068 decision 3) | Founder (ADR-069); Enterprise Architect (transport) |
| CE-2 landed; custody keep-or-exit decided; Founder lifts the sandbox limit for a named pilot owner | Enterprise Architect, Security Architect, Founder |

### 7.11 Requirements

| ID | Requirement | Test and where |
|---|---|---|
| GX-MSG-R001 | No Meta or WhatsApp provider call runs without a CE decision id; the CE action is `REAL_WORK_EXECUTE_STEP` with the closed `operation` among `instagram.comment.reply`, `facebook.comment.reply`, `meta.private_reply.send`, `instagram.dm.reply`, `facebook.messenger.reply`, `whatsapp.session.reply`, `whatsapp.template.send`, and a missing or unlisted `operation` is denied (CE-4); every method of `IMetaMessagingClient` and `IWhatsAppBusinessClient` is reachable only through the executor path | Contract test with fake clients, .NET Docker runner |
| GX-MSG-R002 | Only the exact approved text, or the exact approved template and variable values, is sent; an edit makes a new digest and a new check; `ALLOW_WITH_CHANGES` at execution is not sent | Executor test (pattern of GI-R021) |
| GX-MSG-R003 | No reply or message is automatic: an item without both owner acts is refused; no standing-rule path exists at launch; a first message to a new contact is never eligible | Pre-flight test |
| GX-MSG-R004 | One reply per `(target, digest)`: a repeat returns the original receipt; a comment that already carries our reply gets none | Service test with PostgreSQL in Docker |
| GX-MSG-R005 | A timeout enters `RECONCILING`; the provider is read first; nothing is resent; an unknown outcome blocks a replacement | Worker test with fake clock |
| GX-MSG-R006 | Without a live `consent.optin`, or after STOP (including a STOP that arrives between approval and dispatch), nothing is sent and queued marketing items are cancelled | Recheck test with fake clock and pack J fakes |
| GX-MSG-R007 | WhatsApp free-form is refused outside the 24-hour window (`window_closed`) and offered as an approved template; the Instagram private reply is one message within its window, with follow-ups only after the customer replies; no promotion in a tag | Window test with fake clock |
| GX-MSG-R008 | Only an approved template (name, locale, variable schema, purpose, opt-in evidence) is sent outside the window; mixed content is classified marketing | Template test (ADR-053 decision 8) |
| GX-MSG-R009 | When the owner types in a thread it is muted before dispatch (`thread_muted`); a takeover class produces `takeover_required`; an apparent minor goes to the owner | Thread test with concurrency |
| GX-MSG-R010 | A sender connection whose number is one of WAOOAW's environment numbers is refused (`OWN_NUMBER_NOT_ALLOWED`); the owner-channel sender is untouched | Settings and executor test |
| GX-MSG-R011 | The first reply to a customer states it is an assistant and offers an escalation path; injected instructions in inbound text change nothing (TB-12) | Disclosure test; injection fixture |
| GX-MSG-R012 | A template send reserves a unit before the call and settles after; it is never retried automatically; a missing Thread Catalog unit is `price_unknown`; a comment or DM reply may retry once on `RATE_LIMITED` | Guard and worker tests |
| GX-MSG-R013 | The kill switch and an emergency stop stop dispatch; an unreadable switch sends nothing; `SandboxGuard.Check(MESSAGING, ACCOUNT or NUMBER, ref)` runs at pre-flight 5 before any client call and, while the guard is on (the default, absent or unreadable means on), only allow-listed accounts and numbers are used (`SANDBOX_ONLY`) | Pre-flight and settings tests |
| GX-MSG-R014 | No Meta or WhatsApp token reaches DMA, a prompt, a log or an event; the interface has no member returning one; the WhatsApp business connection stays on a fake channel until the transport decision and the flag is off by default | Interface test, secret scan, flag test, Docker |

### 7.12 Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| D-MSG-1 | WhatsApp business-number transport: the partner route is parked; until decided the WhatsApp half is built against the fake channel only | Founder |
| D-MSG-2 | Channel order after the fake channel (Instagram and Facebook need the second App Review) | Founder |
| D-MSG-3 | Standard Instagram and Messenger window length (fact 6) | Platform IT Expert, then rule set owner (Founder) |
| D-MSG-4 | **Unit named 2026-12-10 (Business Architect, record section 4, PC-16): `whatsapp.service_reply`** (7.9). **ROUTED to the Founder with the Business Architect:** register the unit or absorb the cost, before the business number is enabled | Founder, Business Architect |

**Stop** and report if a design lets DMA send or retry, sends marketing without a live consent entry, sends from a WAOOAW environment number to an end customer, answers a takeover class, or holds a Meta or WhatsApp credential anywhere DMA can read.

## 8. Requirement Count

| Executor | Prefix | Requirements |
|---|---|---|
| E1 Google Business Profile | `GX-GBP-R001` to `R015` | 15 |
| E2 Email send | `GX-EML-R001` to `R014` | 14 |
| E3 Paid advertising and boost | `GX-ADS-R001` to `R015` | 15 |
| E4 Booking and payment | `GX-BKP-R001` to `R015` | 15 |
| E5 Replies and messages | `GX-MSG-R001` to `R014` | 14 |
| **Total** | | **73** |

Every mandated item has a requirement: no provider call without a CE decision id and a closed `operation` (R001 each; the one named exception is ADS R015, the safe-direction pause); idempotency (GBP R003, EML R003, ADS R002 and R007, BKP R003 to R006, MSG R004); reconcile on timeout (GBP R004, EML R004, ADS R007, BKP R004, MSG R005); the exact approved content only (R002 each); kill switch fail-closed (GBP R008, EML R010, ADS R009, BKP R012, MSG R013); `SandboxGuard` until the Founder lifts it (GBP R009, EML R011, ADS R014, BKP R013, MSG R013); consent and opt-out for E2 and E5 (EML R005, R006; MSG R006); the email approval window (EML R014); the boost cap, stop rules and "a credit top-up never funds ad spend" (ADS R003, R004, R006); payment secrets never in DMA and the webhook idempotency rule (BKP R006, R008); booking storage in the Contact Book (BKP R015); the Google connection facts (GBP R015); WhatsApp 24-hour window, templates and "WAOOAW's own numbers are never an end-customer channel" (MSG R007, R008, R010).

## 9. What Blocks Each Executor In Production

| Executor | What blocks live use | Owner |
|---|---|---|
| E1 GBP | Google OAuth verification (4 to 6 weeks); Business Profile API Basic access on a pilot owner's profile verified 60 days or more (14-day review); the Google connection built (first part of WC-217 story 2); the custody keep-or-exit decision before any live Google token; the sandbox target decision (D-GBP-2); counsel on automated replies and consent (CQ-GBP-1); CE-2 and CE-4; pilot owner named | Founder; Platform IT Expert; Enterprise Architect; Security Architect; counsel |
| E2 Email | Provider not chosen (recommended: Azure Communication Services Email, India geography; fallback Amazon SES Mumbai; Microsoft's written answers owed); owner domain authentication; Thread Catalog unit `email.message`; packs I and J built with an `email` identity; counsel on DPDP consent and unsubscribe; ADR-069 accepted; CE-4 | Founder; Enterprise Architect; each owner; Platform IT Expert; counsel |
| E3 Ads and boost | REQ-05 reading accepted and the wallet confirmation (D-ADS-1) and counsel CB-1 to CB-6; Meta Full access and App Review; per-customer ad account and payment method; sandbox proof of the Instagram link; `waooaw-ads-manager` or replacement; `GRANT_INCLUDED` and `boost.included_spend`; viewer access route; the Founder's decision on ADR-069 decision 6 (the safe-direction pause); CE-2 and CE-4; Founder starts any live spend | Founder; Enterprise Architect; counsel; Platform IT Expert; Platform Architect; Business Architect |
| E4 Booking and payment | Merchant-account decision (recommended: the owner's own Razorpay account through Technology Partner OAuth) and Razorpay's written answers; counsel on payment and tax questions and the chartered accountant on GST; custody review of the OAuth token and of any owner secret; lead enum aligned; `booking_holds` migration in the Contact Book; for WAOOAW's own account the production website and live keys; ADR-069 accepted; CE-4 | Founder; Platform IT Expert; counsel; Security Architect; Enterprise Architect |
| E5 Replies and messages | Meta second App Review and Advanced Access; scope extension and re-consent; WhatsApp partner decision (parked) and Meta's written view on the AI clause; packs I and J built; end-customer transport decision; counsel; ADR-069 accepted; CE-2 and CE-4; the Founder's decision on the `whatsapp.service_reply` unit | Founder; Platform IT Expert; Enterprise Architect; counsel |

Common to all five: CE-2 before the sandbox limit is lifted; the custody keep-or-exit decision before any live customer token; the Founder's named pilot owner (FA-3); and a Founder start for any live provider call, message, payment or spend (FA-4).

## 10. Cross-Executor Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| XD-1 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.2, ADR-069 decision 4): one interface per family over one custody component** (working names in 2.2); a swap of custody is proved family by family, a payment or ads credential never shares a type with a social token, and one reflection test over the connections namespace proves no member returns a key, token, vault path or webhook secret | Enterprise Architect (decided); Platform IT Expert (builds) |
| XD-2 | One intent table with `operation_family`, or one table per family; first task is to check whether pack G's intent table exists in code | Platform IT Expert |
| XD-3 | **DECIDED 2026-12-10 (Enterprise Architect, ADR-069 decision 3): one `SandboxGuard.Check(family, targetKind, targetRef)` at pre-flight 5 of every executor**, families `META_PUBLISH`, `GOOGLE_PROFILE`, `EMAIL`, `ADS`, `PAYMENT`, `MESSAGING` (2.2); on by default per family and environment, absent or unreadable means on, entries opaque ids or hashes, Founder-only changes with CE evidence, the lift per family, per relationship and per environment after CE-2, the custody decision and a named pilot owner | Enterprise Architect (decided); Founder (lifts, settings policy S5) |
| XD-4 | **DECIDED 2026-12-10 (Enterprise Architect, ADR-069 decision 1): the closed set is by operation and effect class** (2.2); **a public reply counts**, so E1 is included; deletion, refunds, audience upload, conversion upload, Google Ads, website publish, Facebook media, event and Page-field changes, and hiding or liking comments are not admitted | Enterprise Architect (decided) |
| XD-5 | **DECIDED 2026-12-10 (Enterprise Architect, ADR-069 decision 2): no executor gets its own action type; every consequential call is `REAL_WORK_EXECUTE_STEP` with a required, closed `operation` field**; new evidence-only names `EXECUTOR_PERMISSION_GRANT`, `EXECUTOR_PERMISSION_REVOKE`, `KILL_SWITCH_SET`, `KILL_SWITCH_CLEAR`, `SPEND_HALT_RECORDED`; CE change CE-4 denies a missing or unlisted `operation`. **ROUTED to the CE owner:** build CE-4 | CE owner (CE-4) |
| XD-6 | Graph and Marketing API version for ads, comment and message calls: the v21.0 to v27.0 move reviewed only the repository's current calls ([the Graph move specification](dma-mesh-spec-graph-version-move.md)) | Platform IT Expert |

Stop and raise a blocker if any design returns a provider or payment credential to a caller, lets DMA call a provider or retry a queue, sends content whose digest differs from the approved one, retries a spending or customer-contacting action automatically, or acts outside the sandbox list without the Founder's lift.

## 11. Questions Collected For Counsel (Not Answered Here)

Counsel is not engaged. These are collected for the Founder's brief ([draft](dma-mesh-counsel-brief-draft.md)); the interim default is the stricter one already in force.

| # | Question | Brief row | Interim default |
|---|---|---|---|
| CQ-GBP-1 | Does the owner's approval of the exact version, plus a per-action-type opt-in, meet Google's "prior specific and express consent" for automated posts, edits and review replies? | 11 | Every item has both owner acts; no automatic action |
| CQ-GBP-2 | Must an AI-drafted public reply be disclosed as such? | 14 | Replies are owner-approved text |
| CQ-GBP-3 | May derived numbers outlive the 30-day Google content limit? | 8 | Raw Google content 30 days; numbers kept with date and source, tagged `google_derived` |
| CQ-EML-1 | DPDP roles (fiduciary or processor), consent wording and children's data for marketing email on a business's behalf | 7 | Live, purposeful, withdrawable consent; an apparent minor goes to the owner |
| CQ-EML-2 | Who is the sender of record, WAOOAW or the business | none (new) | Business's own domain and name |
| CQ-EML-3 | Unsubscribe mechanism, time to honour, and whether it satisfies withdrawal | 7 | A working unsubscribe records STOP within minutes |
| CQ-EML-4 | Transactional versus promotional treatment of reminders and review asks | none (new) | Treated as marketing, needing live consent |
| CQ-EML-5 | Processor terms and data location of the email provider | 7, 9 | No provider chosen |
| CQ-EML-6 | Retention and erasure of email identities and the suppression entry | 8 | Suppression entry survives erasure while the relationship lives (ADR-068) |
| CQ-ADS-1 | Is the included boost inside the agency-model duties; GST and TDS on an included but unbilled boost; return of a platform credit as cash or capacity; viewer access; RBI treatment of the Ad Spend Wallet; lapse or refund of an unused grant | 12 (CB-1 to CB-6 of the EA memo) | Treat as inside C-056; boost disabled; no customer-funded balance is opened in the pilot (the corrected wording of EA batch 3 section 3.10; the earlier text "no wallet is opened" meant no customer-funded balance, not no ledger) |
| CQ-ADS-2 | Which ad claims are restricted in the first domain | 13 | Strict blocklist; borderline wording to the owner |
| CQ-BKP-1 | Does creating payment requests for a business's customers, or holding the owner's gateway credential, bring payment-aggregator or other financial rules to WAOOAW | none (new; the register raises the wallet question) | Owner's own merchant account only; fake client |
| CQ-BKP-2 | GST and TDS on bookings and advance payments; the service code | 15 | No tax treatment implemented |
| CQ-BKP-3 | Responsibility for actions the AI agent takes on the owner's gateway account (register RZ2, Terms 2.34) | none (new) | Every payment request is owner-approved |
| CQ-BKP-4 | Refund liability and consumer terms for advance payments | 15 | Refunds outside the executor |
| CQ-BKP-5 | Customer-facing booking and cancellation terms | 15 | None published |
| CQ-MSG-1 | Consent wording, apparent-minor handling and STOP across channels for a business's own customers | 7 | Reply-only consent for a customer-initiated chat; STOP revokes all marketing |
| CQ-MSG-2 | May a business's own number be used by an AI agent through a partner (Terms 4.7); classification of the owner digest | 10 | Business-number messaging parked |
| CQ-MSG-3 | Automated replies to comments and reviews on the owner's behalf | 11 | Proposals the owner approves |
| CQ-MSG-4 | What the agent must say to disclose it is an AI, and when | 14 | First reply says it is an assistant |
| CQ-MSG-5 | WhatsApp for a healthcare business (dental lead persona) | 10 (register W2) | Appointment and utility messages only after manual compliance review |

## 12. Rollout, Rollback And Done Oracle

| Item | Statement |
|---|---|
| Flags | `dma_gbp_executor_enabled`, `dma_email_executor_enabled`, `dma_ads_executor_enabled`, `dma_booking_executor_enabled`, `dma_messaging_executor_enabled`, each off by default per environment (absent means off) |
| Stages | 1: Docker with a fake provider client. 2: Demo with a tester or sandbox account and the Founder's own test accounts, started by the Founder (E1 has no verified sandbox, D-GBP-2; E3 needs the sandbox proof of fact 5). 3: live with a named pilot owner, only after CE-2, the custody decision and the Founder's lift. No stage is date-driven: a step passes by its cases |
| Rollback | Flag off. Intent rows are append-only and ignorable; a running boost is paused before the flag is turned off; queued messages and emails are cancelled |
| Done oracle | Each executor is built when its requirements pass in Docker at the recorded head, the pack G tests and the Facebook text path are unchanged, no provider or payment credential is returned or logged, and a replay with a fake provider shows exactly one effect per approved item. Nothing is connected, sent, paid or spent live without a separate Founder start |

## 13. Author Review

Read in full: pack G; the mesh reference; ADR-063, ADR-066, ADR-067, ADR-068; the IT Expert facts; the decision record; the EA batch 2 boost memo (section 4); the counsel brief draft; the register rows for Google, Razorpay, ads, WhatsApp and Meta engagement; the publication contract section 8; the demand contract sections 7.1 to 7.3; the key sections of packs F, H, I, J, K, M and N; and wave packs 1 to 3 and the gap lines of wave 5. Code was read, not run: `AgentOperationPorts.cs`, `MetaGraphClient.cs`, `MetaSocialAdapter.cs`, `SocialPlatformAdapter.cs`, the WhatsApp services, `paid_demand.py`, `lead_management.py`, and the Razorpay, webhook, money-mode and spend-chain files in `src/billing-engine`. No credential is placed in DMA by any design here. No price, limit or rupee figure is stated without a basis. Nothing outside this file was edited, and no command that changes repository state or runs host tooling was used.
