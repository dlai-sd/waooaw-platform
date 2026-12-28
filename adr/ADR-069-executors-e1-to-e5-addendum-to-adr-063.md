# ADR-069 — Executors E1 To E5 (Google Profile, Email, Ads And Boost, Booking And Payment, Replies And Messages): Addendum 1 To ADR-063 (Effect Classes, One Execution Action Type, Sandbox Guard, Interfaces Per Family, Safe-Direction Halts, Booking Storage)

**Status:** ACCEPTED - Founder, 2026-12-21 (confirmed in conversation; the analysis was delegated to the office on 2026-12-10, WC-211). Decision 6 is severable and was not separately confirmed, so decision 6 remains PROPOSED.  
**Date:** 2026-12-10  
**Authority:** C-031 (No significant architectural decision without an ADR — LAW)  
**Deciders:** Yogesh Khandge (Founder, accepted 2026-12-21; decision 6 not separately confirmed), Chief Enterprise Architect (INST-004)  
**Work Contract:** WC-211 (executors pack; XD-1, XD-3, XD-4, XD-5, D-ADS-3, D-BKP-3; batch 3 request 2)  
**Extends:** ADR-063 section 4 (a new executor whose effect is spend, a message to a contact or a deletion needs an addendum); ADR-063 section 6 (custody, interface rule)  
**Relies on, does not amend:** ADR-031 and C-079 (fail-safe halt; the Emergency Stop local-halt precedent), ADR-066, ADR-067, ADR-068  
**Relates to:** ADR-021, ADR-042, ADR-062; dma-executors-pack.md; dma-group-g-executors-build-pack.md  
**Companion record:** `architecture/reference/components/dma-mesh-ea-batch-3-2026-12-10.md`

---

## Context

ADR-063 fixed that executors are operations on `ICustomerConnectionInterface` in Business Platform (BP), called from the Agent Operation publish path under CTG-equivalent
obligations, and that a new executor with effect spend, message to a contact or deletion needs a short addendum. The executors pack specifies five executors (E1 Google Business Profile, E2 email,
E3 ads and boost, E4 booking and payment, E5 replies and messages) and leaves five cross-executor questions to this office (XD-1 interface shape, XD-3 sandbox allow-list,
XD-4 the closed set and whether a public reply counts, XD-5 Constitutional Engine (CE) action names, plus D-ADS-3 and D-BKP-3). Verified 2026-12-10:

- `ArtifactBindingEvaluator` binds one action type, `REAL_WORK_EXECUTE_STEP`, to an exact artifact id, digest, a `LOCKED` status and two different evidence ids; for **any other action type it returns
  Allow ("Outside artifact binding scope")** (`src/constitutional-engine/Evaluators/ArtifactBindingEvaluator.cs`). A new action type per executor would therefore run **unbound**.
- Today the sandbox guards are `PublishSandboxOnly` and `SandboxAccountIds` and cover Meta Page publishing only (ADR-063 Context).
- ADR-031 already lets the Emergency Stop halt run locally with no CE call and records it later (`ce_delay_ms`), and C-079 states that queued stop requests are recorded locally and submitted on recovery.
- The demand and search contract section 3 says no generic lead database or booking product may be invented; ADR-068 holds contact, thread and lead rows in BP.

## Constitutional Basis

| Claim | Application |
|---|---|
| **C-041, C-043** | A call is validated before dispatch; spend is bounded by the approved ceiling |
| **C-023, C-079** | Evidence before effect; CE unavailable halts new consequential action; the only carve-out is the halt direction (decision 6) |
| **C-003** | No credential reaches a caller; custody stays behind an interface |
| **C-048, C-049, C-063** | No pooled data; honest limits; minimal data in intents and bookings |
| **C-091** | Every cost line is a Thread Catalog entry before it runs |
| **C-031** | This is an ADR; it cannot be self-accepted |

## Decision

### 1. The admitted set is closed, by operation and by effect class

Effect classes (closed): `PUBLIC_POST`, `PUBLIC_RECORD_EDIT`, `PUBLIC_REPLY`, `DIRECT_MESSAGE`, `SPEND`, `MONEY_REQUEST`, `RESERVATION`. The ADR-063 addendum triggers become: any new executor
or operation whose class is `DIRECT_MESSAGE`, `SPEND`, `MONEY_REQUEST` or `RESERVATION`, or a deletion. **XD-4 answered: a public reply counts** (review replies and comment replies are text addressed to a named
person in the owner's name), so E1 is included here for completeness although its posts alone would not need an addendum.

| Executor | Operations admitted (names as in the pack) | Effect class |
|---|---|---|
| E1 | `gbp.post.create`, `gbp.profile.update` (hours, services list only), `gbp.review.reply` | `PUBLIC_POST`, `PUBLIC_RECORD_EDIT`, `PUBLIC_REPLY` |
| E2 | `email.send` | `DIRECT_MESSAGE` |
| E3 | `meta.ads.boost.create`, `.activate`, `.pause`, `meta.ads.budget.update` | `SPEND` |
| E4 | `booking.hold`, `booking.confirm`, `booking.cancel`, `payment.link.create` | `RESERVATION`, `MONEY_REQUEST` |
| E5 | `instagram.comment.reply`, `facebook.comment.reply`, `meta.private_reply.send`, `instagram.dm.reply`, `facebook.messenger.reply`, `whatsapp.session.reply`, `whatsapp.template.send` | `PUBLIC_REPLY`, `DIRECT_MESSAGE` |

Read operations (`gbp.get_status`, `payment.get_status`, `message.get_status`, `meta.ads.get_status`, `get_spend`, `get_account_readiness`) are not executors and need no addendum.
**Not admitted** (each needs its own addendum and, where named in the pack, counsel): any deletion, refunds, audience upload and deletion, conversion upload, Google Ads, website publish, Facebook media, event and Page-field
changes, hiding or liking comments. `SPEND` and `MONEY_REQUEST` are never eligible for a standing rule; nothing is eligible at launch (FD-3).

### 2. One CE action type executes every consequential step (XD-5 answered)

The CE action type for every executor call is the existing `REAL_WORK_EXECUTE_STEP`. The operation is a required, closed field `operation` in the action parameters (the names of decision 1), next to the artifact id and
digest, the two evidence ids and the status. **No executor mints its own action type**, because an unknown type is not bound by `ArtifactBindingEvaluator`. The two owner acts keep their existing types
(`EMPLOYMENT_ACCEPT_ARTIFACT_VERSION`, `EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY`). New **evidence-only** action types (written through `RecordEvidence`, executing nothing): `EXECUTOR_PERMISSION_GRANT` and
`EXECUTOR_PERMISSION_REVOKE` (the per-action-type opt-in of Google, generalising the `PublishAuthority` record), `KILL_SWITCH_SET` and `KILL_SWITCH_CLEAR` (ADR-063 section 5), `SPEND_HALT_RECORDED` (decision 6).
CE change **CE-4**: when the action type is `REAL_WORK_EXECUTE_STEP`, `ArtifactBindingEvaluator` denies a missing or unlisted `operation`.

### 3. The sandbox allow-list generalises to one `SandboxGuard`

`SandboxGuard.Check(family, targetKind, targetRef)` replaces the Meta-only check at pre-flight step 5 of every executor and refuses with `SANDBOX_ONLY`. Families: `META_PUBLISH` (today's `PublishSandboxOnly` and
`SandboxAccountIds`, unchanged and aliased), `GOOGLE_PROFILE` (target kind `GBP_LOCATION`), `EMAIL` (`RECIPIENT_DOMAIN` or address hash), `ADS` (`AD_ACCOUNT`), `PAYMENT` (`PAYEE_ACCOUNT`, test mode only), `MESSAGING`
(`ACCOUNT` or `NUMBER`). Rules: (a) the guard is **on by default for every family in every environment**, and an absent or unreadable setting means on (fail closed); (b) allow-list entries are opaque ids or
hashes, never contact data; (c) only the Founder changes an entry or lifts a family, through the settings policy (S5), each change written as CE evidence; (d) the lift is per family, per relationship and per
environment, only after CE-2, the custody keep-or-exit decision and a named pilot owner (FA-3), and a lift of one family never lifts another; (e) spend and payment additionally run only in the provider's test or sandbox
mode until the Founder starts live (the pattern of `money_mode.py`); (f) a contract test proves every executor calls the guard before any provider client.

### 4. Interfaces per family behind one custody rule (XD-1 answered)

`ICustomerConnectionInterface` is not grown to cover everything. Each executor has **its own narrow family interface** (working names `IGoogleProfileConnection`, `IEmailConnection`, `IAdsConnection`,
`IBookingPaymentConnection`, `IMessagingConnection`; the Platform IT Expert may rename), all implemented over **one custody component** that is the only reader of connection secrets (ADR-063 section 6).
Reasons: a swap of custody (the exit path) is proved family by family; a payment or ads credential is a higher-risk class than a social token and must not share a type with it; a contract test per family keeps
the rule. Every family interface has **no member that returns a key, token, vault path or webhook secret**, proved by one reflection test over all types of the connections namespace. The secrets of the platform's
own provider accounts (email provider key, ads system-user token) are platform secrets read by BP only and never by DMA, PR or AIR.

### 5. A payment credential held by WAOOAW is a stop

No owner payment-gateway secret is held by WAOOAW in any design admitted here (pack D-BKP-1, D-BKP-2). The architecture admits only: (i) a payment link created in the owner's own account through an
approach the gateway confirms **in writing** works with a restricted or partner credential that cannot charge or refund, or (ii) a link the owner supplies. If the only design needs a full secret, stop and
bring a custody class to the Security Architect and the Founder. The signature-bypass of the hire flow (`webhook.py`) is never copied.

### 6. Halts in the safe direction may run while CE is unavailable (XD-5 and D-ADS-3 answered; severable)

C-079 halts new consequential action when CE is unreachable. A **spend pause** and the cancellation of queued sends are the *halt direction*: they remove risk and cannot add effect. Following the Emergency Stop precedent of
ADR-031, the following may run with CE unavailable, and nothing else may:

1. Operations: `meta.ads.boost.pause` at the provider, and local cancellation of queued items (no provider call).
2. Triggers: only a condition already latched in BP: the customer's Emergency Stop, the Founder kill switch, a stop rule written into the approved artifact (cap reached, end date, owner threshold), approval expiry, a
   revoked connection or lost viewer access, a spend discrepancy, or the fail-safe halt itself. A **discretionary** pause by the owner is not on this list while CE is down; she has the Emergency Stop.
3. Authority: the pause cites the CE decision id of the approved create (`parentDecisionId`) whose digest carries the stop rules. It needs no new authority; it executes authority CE already evidenced. It can only
   set the state to paused: never activate, never change a budget or content.
4. Evidence first, locally: a **durable** record in a BP table (`safe_direction_journal`, append-only, in the database, not in memory, because a restart must not lose it) is written **before** the provider call, with a
   deterministic id; the `SPEND_HALT_RECORDED` evidence is submitted to CE on recovery in order, before any other operation (as queued Emergency Stops are), with the delay recorded. A journal row not
   submitted within a bounded time raises an alert to the platform owner.
5. The provider-side account spend cap stays the last line (executors pack 5.5, layer 4). The owner and the Founder are alerted when a pause could not be sent.
6. The contract test "no provider call without a CE decision id" gets exactly one named exception path for these pauses and a test that no other operation uses it.

If the Founder does not accept this decision, the stricter rule stands (no provider call without a CE decision, including a pause) and the provider-side cap plus the alert bound the exposure.

### 7. Booking and payment storage (D-BKP-3 answered)

Bookings made through WAOOAW are stored in BP **inside the Contact Book aggregate of ADR-068**, per relationship, under the same row security, retention (life of the relationship plus 90 days), erasure and no-pooling rules:
`booking_holds` (service, slot, state `REQUESTED`, `HELD`, `CONFIRMED`, `CANCELLED`, `EXPIRED`, `FAILED`, `OUTCOME_UNKNOWN`; hold expiry; contact reference; lead case reference; opaque payment reference and status)
with a database constraint of one live hold per owner and slot. Executor intents and events stay with the other executors' intent rows beside custody (ADR-063 section 4). This is a minimal record of what was
booked, **not a booking product**: no calendar, no staff scheduling, no rules engine, which keeps the demand and search contract section 3 reading intact (the contract line says reuse the accepted record owner; none is
pinned, and `providerAdoptionStops.booking` is `NOT_CONFIGURED`). **The owner's own calendar is not integrated** at launch: the availability skill reads the owner's stated hours, buffers and the holds in this store; a
calendar connection would be a later scope group of the Google connection under its own decision.

### 8. Connected reads are not executors

A read through an owner's connection (Search Console, analytics, Business Profile reviews and insights, Meta insights, connected Instagram media) is a read operation on the family interface, run in BP where custody
lives; PR's observation handler reaches it through a BP internal route and the gateway pipeline (ADR-063 section 3). It needs a source row, a Thread Catalog unit and, for Google data, the `google_derived` tag and
30-day limit; it needs no addendum and writes nothing.

## Rejected Alternatives

| Option | Reason rejected |
|---|---|
| One action type per executor or per operation | Unknown types are Allow in `ArtifactBindingEvaluator`; every new type would need an evaluator change or run unbound |
| One growing `ICustomerConnectionInterface` | A custody swap would be all-or-nothing; payment and ads credentials share a type with social tokens |
| A booking table outside the Contact Book | A second store of end-customer personal data with its own retention and erasure |
| Integrating the owner's calendar at launch | No connector, no source, no decision; the contract forbids inventing a booking product |
| No pause without a CE decision under any condition | Leaves spend running when the platform is least able to say so; the cap alone is a blunt bound |
| Pause under any CE outage including a discretionary owner pause | Stretches the Emergency Stop precedent beyond the halt already latched |

## Accepted amendment (2026-12-27)

Addendum 1 (capability admission procedure) was accepted by the Founder on 2026-12-27: `adr/ADR-069-addendum-1-capability-admission-and-consent-controls.md`. It admits no capability.

## Consequences

- One addendum covers five executors; each still builds behind its own flag with a fake provider client first.
- CE gains one small evaluator change (CE-4) and three evidence action names; no new action type can run unbound.
- The sandbox guard is one component and one test for all families; the Meta publish settings keep working.
- Decision 6 adds a durable journal and one carve-out that the Founder may decline without losing the rest.
- Payments stay on a fake client until the gateway answers in writing and counsel answers CQ-BKP-1.

## Implementation Prerequisites

1. Founder acceptance (decision 6 separately). 2. CE owner: CE-4. 3. Platform IT Expert: `SandboxGuard`, family interfaces and the reflection test, `booking_holds` in the Contact Book migration, `safe_direction_journal`,
the executor contract tests of the pack. 4. Security Architect: custody class review for any payment credential; the family-by-family swap test. 5. Thread Catalog units registered by the Founder before each executor is
enabled (`email.message`, `boost.included_spend`, the WhatsApp units of ADR-066). 6. The pack changes listed in the companion record, section 4.
