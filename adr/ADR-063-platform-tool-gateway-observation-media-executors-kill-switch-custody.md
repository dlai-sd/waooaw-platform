# ADR-063 — Platform Tool Gateway For The DMA Mesh: Where Observation, Media And Executors Run, The Kill Switch, And Custody (REQ-02)

**Status:** ACCEPTED - Founder, 2026-12-21 (confirmed in conversation; the analysis was delegated to the office on 2026-12-10, WC-211)  
**Date:** 2026-12-10  
**Authority:** C-031 (No significant architectural decision without an ADR — LAW)  
**Deciders:** Yogesh Khandge (Founder, accepted 2026-12-21), Chief Enterprise Architect (INST-004)  
**Work Contract:** WC-211 (packs C, E, G, H; REQ-02; Founder decisions FD-10, FD-11, FD-12)  
**Extends / Amends:** ADR-042 (adds provider kinds, observation source policy and the Business Platform executor path; the library form is unchanged); ADR-021 (records a bounded, reviewed exception to its custody rule)  
**Relates to:** ADR-014, ADR-043, ADR-044, ADR-046, ADR-061, ADR-062, ADR-066; the customer-connection custody decision of 2026-11-26; DMA publication contract invariants 3, 5, 6  
**Companion record:** `architecture/reference/components/dma-mesh-ea-batch-2-2026-12-10.md`

---

## Context

ADR-042 defines the Constitutional Tool Gateway (CTG) as a **Python library** imported by Professional Runtime (PR) and AI Runtime
(AIR), with a per-tenant provider registry in Business Platform (BP). Verified 2026-12-10:

- `ConstitutionalToolGateway.call` (`src/trust-layer/ctg/gateway.py`) already refuses to run unless an offering authorizer returns a
  Billing Engine reservation, then runs `CE.ValidateAction`, writes evidence and translates errors (pack C section 2).
- BP is C#. It already publishes to Facebook through `ICustomerConnectionInterface.PublishAsync` and `MetaGraphClient`, with
  `PublishAuthority`, `PublishSandboxOnly` and `SandboxAccountIds` guards (`AgentOperationService.PublishAsync`). Instagram **media**
  publishing is not built. BP's own constitutional client is `RelationshipConstitutionalGateway.AuthorizeAndRecordAsync`.
- `oauth-vault` (ADR-021) does **not exist** in `src/`. Customer connection keys live in Key Vault as `customer-connection-{id}`, read
  only inside BP at publish time (WC-149; custody decision of 2026-11-26, an experiment).
- The DMA publication contract says invariant 3: PR owns durable external intent and reconciliation; invariant 5: oauth-vault owns
  customer tokens, with a WC-174 note that the Key Vault design is kept for AO-M1 and the invariant is "the document to reconcile".
- The first Solution Architect correction (requests document, 2026-12-10) found executors are not PR tools: they are operations on
  the connection interface called from BP. FD-10 ("executors are gateway tools") is corrected by this ADR.

## Constitutional Basis

| Claim | Application |
|---|---|
| **C-041 / ADR-042** | Every external call is validated before dispatch; structural, not conventional |
| **C-003** | The customer's grant is licensed authority held by WAOOAW; no agent owns, sees or stores it |
| **C-023** | Evidence is recorded before an effect is reported |
| **C-001 / ADR-018** | A kill switch is a Founder control and never replaces or releases the customer's Emergency Stop |
| **C-048, C-062, C-063** | Observation is non-exploitative, untrusted on return and minimal |
| **C-091** | Every read and render is a Thread Catalog unit before it runs |
| **C-079** | CE unavailable: no consequential dispatch |

## Decision

### 1. Form: the gateway stays a library; no sixth service

ADR-042 is unchanged on form. Observation sources, media jobs and executors are **registry rows and operations**, not new services.

### 2. Provider registry additions (additive columns on `provider_configs`)

`provider_kind` (`oauth_tool`, `llm`, `observation`, `content_safety`, `media`; ADR-061 uses the same attribute) and `source_policy`
(JSON): allowed purposes, retention days, source terms reference, cost component id (a Thread Catalog id), target-validation class, daily budget key.
Observation sources are platform-level rows (`tenant_id` NULL, ADR-042 corrigendum) with `auth_method` `API_KEY`. A source with no
row, no Thread Catalog entry or an unverified route is `terms_blocked` or `price_unknown`; it is never called.

### 3. Where each thing runs

| Thing | Runs in | How |
|---|---|---|
| `observe.read` for sources read with the platform key or the owner's connection (`google.place_public`, `youtube.public`, `instagram.connected_media`) | **PR**, `ObservationToolHandler` | Through `ConstitutionalToolGateway.call`; CE validation, evidence and reservation come with the pipeline |
| **Fetch of a customer-named URL** (`site.audit`, a competitor page) | **AIR**, behind a new private AIR route called by PR (registry grant PR → AIR) | AIR already has provider egress and holds no customer token. PR and BP never fetch a customer-named address (SSRF controls of pack C section 7 apply, plus the egress policy). Hosting detail is the Platform Architect's; if AIR cannot host it, it still does not move to PR or BP |
| Media jobs (`media.render`, scan) | **AIR**, beside inference | Library through the gateway; scanner per ADR-061 |
| **Executors** (`instagram.post_content`, `.get_publish_status`, `.delete_content`, Facebook set) | **BP**, as operations on `ICustomerConnectionInterface`, called from the Agent Operation publish path | **Not** PR workflows, **not** gateway tools, **not** callable by DMA or by PR with content |

### 4. Executors in BP: the CTG-equivalent obligations

CTG cannot be imported into C#. For a BP-hosted executor, `RelationshipConstitutionalGateway` plays the CTG role, and the executor path
**must** satisfy, in this order: pre-flight (pack G section 3, seven checks), `RealWorkDecisionService.Check`, CE `REAL_WORK_EXECUTE_STEP`
with both evidence ids, provider call, receipt, evidence. A contract test proves that **no code path reaches `MetaGraphClient` without
a prior CE decision id** and that provider calls equal evidence records on reconciliation. The set of executor operations is closed
(publication contract 8.2). A new executor, and any executor whose effect class is spend, an outbound message to a contact or a
deletion, needs a short addendum to this ADR by the Enterprise Architect. Boost executors stay held (ADR-066, session-record memo).

**Reconciling publication contract invariant 3.** The durable provider-facing intent (`publication_intents`, receipts, reconciliation
against the provider) lives in **BP beside custody**, because only BP can read the provider with the credential. PR owns the schedule
trigger (`publish-due`), stop propagation and the read-back of the item outcome; it does not own a credential or a second intent.
Invariant 3 is read this way until the Solution Architect rewrites it. The ownership does not move if custody later changes.

### 5. Kill switch

A **platform setting per skill and per relationship**, owned by BP and toggled from the Founder operations area (Founder only, step-up).
PR checks it before invoking DMA and at every loop step; BP executors check it at pre-flight 6. A toggle takes effect within one
invocation. Rules:

- **Fail closed:** if the setting cannot be read, no DMA invocation starts and no executor dispatches (`kill_switch_unknown`). The
  owner conversation path is unaffected.
- Each set or clear writes a CE evidence record (actor, scope, reason, time) before it takes effect (C-023).
- It is a Founder safety control, not the customer's Emergency Stop: it never releases a stop, and it cannot clear a reportable-content
  halt (ADR-061 allows only the written Founder release).
- Any set value blocks; the most specific scope does not override a broader set one.

### 6. Custody: Key Vault behind `ICustomerConnectionInterface`, through AO-M1 only

This ADR records the exception to ADR-021 and publication invariants 5 and 6, and does not rewrite them.

| Rule | Statement |
|---|---|
| Interface | `ICustomerConnectionInterface` has **no member that returns a key, token or vault path** (contract test GG-R013). Callers receive facts and receipts |
| Reach | The secret `customer-connection-{id}` is read inside BP only, at call time, by BP's managed identity; never by PR, AIR, DMA, a prompt, a log, an evidence record or an event |
| Tenant isolation | One secret per connection; the id is server-derived (ADR-003); BP reads only after relationship and tenant authorization |
| Termination | Contract termination revokes at the provider and deletes **and purges** the secret; tested (the ADR-021 revocation duty is not weakened by the exception) |
| Exit path | Only the implementation behind the interface changes (an `oauth-vault` or other vault implements `ListAsync`, `PublishAsync`, `PublishMediaAsync`, `GetPublishStatusAsync`, `DeleteAsync`); proved by a swap test that leaves callers unchanged |
| **Decision point** | The Enterprise Architect, with the Security Architect, brings keep-or-exit to the Founder **before `PublishSandboxOnly` is lifted for any pilot owner (FA-3)** and in any case on: a second connector family, a Security Architect finding, or Key Vault throttling. Live customer tokens in per-connection platform secrets are a different risk from tester tokens |

Until that decision, invariants 5 and 6 carry the existing WC-174 note; no other ADR or contract is edited.

## Rejected Alternatives

| Option | Reason rejected |
|---|---|
| Standalone gateway service | A hop on every external call and a sixth service for one library (ADR-042 reasoning stands; FD-10) |
| Executors as PR gateway tools | PR would need the customer credential or a second custody path; publication contract says PR owns no credential; the built path is already in BP |
| Observation inside BP | Puts third-party reads and untrusted content next to the customer-data owner, and BP would reimplement the pipeline |
| Fetching customer-named URLs in PR or BP | Server-side request forgery into the platform network |
| Kill switch as an environment variable or flag in config | Needs a redeploy; not evidence; not per relationship |
| Kill switch inside CE | CE holds constitutional state; a Founder operational setting does not belong there (the evidence of its use does) |
| Move custody to oauth-vault now | The service does not exist; building it before the first Demo run is not justified by evidence; the interface already hides the choice |
| Declare the experiment permanent | No evidence yet; invariant 5 and ADR-021 stay the target until the review |

## Consequences

- No new service; one new AIR route; additive registry columns; a closed executor set in BP.
- The executor path is held to CTG's guarantees by a test, not by language.
- The custody exception has an owner, a date-independent trigger and an exit; the first live customer token is a review gate.
- Residual risk: until the review, customer tokens sit in a platform Key Vault, readable by BP's identity. Mitigated by interface rules,
  secret-absence scans and sandbox limit.

## Implementation Prerequisites

1. Founder acceptance. 2. Platform Architect: hosting of the AIR fetch route. 3. Platform IT Expert: registry columns, `ObservationToolHandler`,
   the AIR route, `PublishMediaAsync` and siblings, kill-switch setting and Founder ops toggle. 4. Security Architect: custody review plan and
   termination purge test. 5. Tests (Docker): no provider call without a CE decision id; kill switch fail-closed; interface has no key member;
   secret-pattern scan; swap-custody test. 6. Thread Catalog units registered before each source is enabled (ADR-066).
