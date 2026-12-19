# AI-Native Trial Build Pack 6: Trial End, Hire And Handoff

**DRAFT FOR FOUNDER APPROVAL - NOT APPROVED.** Documentation only. No implementation is authorized.

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-17 |
| Work Contract | `work-contracts/WC-220-ai-native-trial.md` (story 0, requirement WC220-R004) |
| Reader | Platform IT Expert (INST-010), after Founder approval |
| Index | [ai-native-trial-implementation-start-here.md](ai-native-trial-implementation-start-here.md) |
| Story served | 5 |

## 2. Purpose

Specify the end of a trial and the hire: where the end date comes from, what happens at expiry, the "what we did together" story,
how a hire starts on the **payment confirmation time** (interpretation I2), how a payment confirmed before expiry is never lost to
expiry, how the grandfather offer is disclosed exactly as the billing rule works (FR-4 stays open), how a goal goes from
`PROPOSED` to `CONFIRMED` only after payment (D4, I1), how the trial picture **carries over** into the hire, and how a no-hire ends
kindly with retention (FR-2 open).

**Three findings from reading the delivered code shape this pack, and each corrects an assumption of the contract.**

1. **The delivered conversion is not wired to the hire.** `convert_to_paid` in `src/billing-engine/trial/service.py` is reached only
   through the ops-token route `POST /convert` in `src/billing-engine/trial/router.py`, which calls it **without** the wallet
   service, so it marks the trial `CONVERTED` and returns a fresh subscription id but **activates nothing**. It accepts only an
   `ACTIVE` trial (an `EXPIRED` one returns 409 `TRIAL_NOT_ACTIVE`). It stamps `converted_at = now()` (the server's clock, not the
   payment's). Nothing in the Business Platform calls it; the Business Platform only reads the status `CONVERTED`
   (`src/business-platform/Workflows/TrialExpiryWorkflow.cs`). The real subscription start is `activate_subscription` in
   `src/billing-engine/wallet/service.py`, which **requires the billing profile to be `FOUNDER_AUTHORIZED`** (C-088; HTTP 403
   `BILLING_PROFILE_NOT_AUTHORIZED` otherwise), is idempotent on the provider payment id, and sets `activated_at = now()` (server time).
   That profile check is the only Founder approval gate found, and it guards the **paid hire**, not the trial start.
2. **A trial relationship cannot go through the delivered hire setup.** `POST .../hire-setup` in
   `src/business-platform/Controllers/EmploymentRelationshipsController.cs` refuses a relationship whose `AcquisitionMode` is not
   `HIRE`, and the mode is fixed at creation (`EmploymentRelationshipService.cs`: `AcquisitionMode = acquisitionEvidence?.Intent`).
   A hire is therefore a **new relationship** created by a `HIRE` acquisition intent, in state `Configuring`. A trial's picture does not
   follow by itself because the ledger and facts are scoped to a relationship (`LedgerScope(TenantId, RelationshipId)`).
3. **The delivered hire setup locks the goal before payment.** The same route saves the goal as `CUSTOMER_CONFIRMED` and `ACCEPTED`
   (`SaveGoalAsync(..., "CUSTOMER_CONFIRMED", "ACCEPTED")`) in `Configuring`, before the contract and the payment. Decision D4 and
   interpretation I1 say goals are locked **after** payment. This is a real conflict, specified below as a decision for the
   Enterprise Architect and the Founder (request ER-5); until it is decided, the Platform IT Expert must not change the hire setup.

## 3. Requirements Traced

| ID | Satisfied in |
|---|---|
| WC220-R031 (days left, end date, stop at expiry, one-step hire) | 6.1, 6.2 |
| WC220-R032 (story, no pressure, no dark pattern) | 6.3 |
| WC220-R033 (hire start = payment confirmation time; offer disclosed exactly) | 6.4, 6.5 |
| WC220-R034 (confirmation turn locks first goals; carry-over; no re-asking) | 6.6, 6.7 |
| WC220-R035 (no-hire, retention, return and hire later) | 6.8 |
| WC220-R051 (a payment before expiry is never lost to expiry) | 6.4 |
| WC220-R057 (the hire setup of a trial-originated hire keeps the goal `PROPOSED`) | 6.6 |

## 4. What Exists Today (verified 2026-12-17)

| Item | Where | Behaviour that matters |
|---|---|---|
| Trial status and units | `src/billing-engine/trial/service.py` `get_status` (flips an overdue `ACTIVE` to `EXPIRED` on read); route `GET` in `router.py` | The single authority for `startedAt`, `expiresAt`, `status` |
| End dates in the Business Platform | `src/business-platform/Services/RelationshipTrialService.cs` `GetAuthoritativeStatusesAsync`, `GetTrialEndDatesAsync` | Reads billing; never computes |
| Expiry saga | `src/business-platform/Workflows/TrialExpiryWorkflow.cs` (reminder 48 hours before expiry; at expiry reconcile and mark `EXPIRED`) | Triggers the end |
| End alert and retention message | `src/business-platform/Services/TrialEndService.cs` (`AlertCategory = "TRIAL"`, `AlertMeaning(retentionDays)`, `TrialEndOptions.RetentionDays = 90` with a comment that the Founder has not decided) | The kind end already speaks of retention |
| Hire acquisition | `AcquisitionController.cs`: `POST hire-quote`, `intents` and `continuations` with intent `HIRE`; `src/business-platform/Services/RelationshipPaymentService.cs` (`CreateCheckoutAsync`, `ReconcileCheckoutAsync`, onboarding order); route `POST .../activation` (`StartPaidActivationAsync`, `_activationDispatch`) | The hire is contract-linked, step-up protected and idempotent |
| Relationship states | `EmploymentRelationshipService.cs` `LegalTransitions`: `Interviewing` to `TrialActive` to `Configuring` to `ContractPendingAcceptance` to `ContractAcceptedPendingPayment` to `ActivationPending` to `Active` | The path of a hire |
| Hire setup | `EmploymentRelationshipsController.cs` `PrepareHireAsync` (`BusinessName`, `Location`, `BusinessNature`, `Goal`, `SuccessMeasure`, `BudgetCeilingInrPaise`, `SelectedSkillIds`, `AuthorityScopeConfirmation`) | Saves context, goal, skills and Decision Space, then composes the contract |
| Goal states and verification | `web/lib/agent-operation.ts` (`NOT_SET`, `PROPOSED`, `PENDING_CONFIRMATION`, `CONFIRMED`, `REJECTED`); web route `web/app/api/relationships/` goal verifications (tests `web/app/api/relationship-goal-verifications.test.ts`); `OperationalMandateResolver.cs` | The path from proposal to a confirmed goal |
| Trial conversion rule | `src/billing-engine/trial/service.py`: `_GRANDFATHER_DAYS = 14`, `grandfather_applied = (converted_at - started_at).days <= 14` | See 6.5: the boundary is "under 15 days", not "within 14 days" |
| Claim C-090 | `knowledge/claims/C-090.md` (a price may not rise during an active contract period; 30 days notice) | The offer must not be described as more than this |
| Retention and erasure | `architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md` section 6 and GB-R021 (an erasure appends a deletion record); `IProviderConnectionPurge` in `EmploymentRelationshipService.cs` | Retention and erasure pattern |
| Alert policy | `AlertPolicy.cs` (`INFORMATION`, `AT_RISK`) | The end alert and the story prompt |

## 5. What Is New

| # | Item | Owner service |
|---|---|---|
| N1 | `fromTrialId` on a `HIRE` intent and a link `carriedFromRelationshipId` on the hire relationship | Business Platform |
| N2 | `paymentConfirmedAt` as an input of conversion and activation; the stored `hireStartedAt` | Billing Engine, Business Platform |
| N3 | Conversion that accepts an expired trial when the payment was confirmed on or before `expiresAt` (R051) | Billing Engine |
| N4 | The conversion call wired into the paid activation workflow | Business Platform, Billing Engine |
| N5 | Carry-over job (facts, previews, philosophy, lessons) with provenance | Business Platform, Professional Runtime |
| N6 | The story output and its pressure-pattern lint data | Professional Runtime, agent data |
| N7 | Post-payment goal confirmation turn; hire setup keeps `PROPOSED` for a trial-originated hire (R057) | Business Platform, Web |
| N8 | Retention marker and purge | Business Platform |

## 6. Component And Interface Contract

### 6.1 End date and days left (R031)

`daysLeft` and `endsAt` are read from billing (`get_status`) through the Business Platform and shown by the journey projection
(pack 1). No component computes a trial date. The scheduler asks the planner to prepare the story when `daysLeft` becomes 4
("around day 10") and again at expiry.

### 6.2 At expiry (R031)

When billing reports `EXPIRED`: (1) `ToolLoopOrchestrator` denies costed tools because the trial is expired (pack 4 section 6.1), so
**no new work starts**; (2) the planner records a final `WAIT` and cancels queued chases; (3) `TrialEndService` raises the delivered
`TRIAL` alert in plain words, including the retention sentence; (4) the workspace shows the story and **one step to hire** (6.4). The
outputs stay readable (read-only) for the retention period. Nothing is charged or committed (R035).

### 6.3 "What we did together" (R032)

A `STORY` output (pack 2) assembled **deterministically from stored records**, not from new model claims: what DMA saw (observations
with source and date), what it prepared (previews, the plan), and what it would do next (tracks, in stage names). Every line carries an
`evidenceRef` or the line is refused (Evidence First). The composer words it in the shared-team voice and the vocabulary linter
runs. **No dark patterns (C-048, C-049):** a data file `pressure-patterns.v1.json` lists banned patterns (countdowns, scarcity or
urgency words such as "only", "last chance", "hurry", loss framing, invented social proof, hidden or buried limits, pre-ticked
upsells); a test runs the story, the end alert and the hire step through it. Limits are stated plainly ("in our first month I would
act on A and watch B"). The Founder reviews the copy (ledger test plan R032).

```json
{
  "componentKind": "STORY",
  "state": "WAITING_ON_YOU",
  "data": {
    "lines": [
      { "text": "I read 62 reviews and found that patients praise how painless we are.", "evidenceRef": "obs_g1" },
      { "text": "I prepared our first week: a calendar and three posts we can read.", "evidenceRef": "out_01J8Z3K9" }
    ],
    "next": [ { "text": "In our first month I would start with getting us found and watch the rest." } ]
  },
  "sources": [ { "label": "Google reviews", "asOf": "2026-12-17", "evidenceRef": "obs_g1" } ]
}
```

### 6.4 Hire, payment confirmation time and the conversion (R033, R051)

**The hire path is the delivered one.** The owner chooses the package that fits (the composer's fit and the packages read of pack 5;
limits stated), which creates a `HIRE` acquisition intent. New: the intent carries `fromTrialId`.

```json
{
  "professionalType": "<type>",
  "professionalVersion": "1.0.0",
  "intent": "HIRE",
  "disclosureRevision": "<rev>",
  "termsVersion": "<terms>",
  "acceptance": "ACCEPT_EMPLOYMENT_CONTRACT",
  "packageCode": "B1",
  "fromTrialId": "2b9d7e3a-0000-4000-8000-000000000002"
}
```

Validation (server): the trial belongs to the same customer and professional type and version; its billing status is `ACTIVE`, or
`EXPIRED` within the retention period; it is not already `CONVERTED`. A mismatch returns the existing 409 family.

**Hire start date = payment confirmation time (I2).** The authority is the signed confirmation of the payment provider, not the
time a callback arrives. The activation workflow passes `paymentConfirmedAt` (the timestamp in the provider's verified confirmation
event; the Platform IT Expert confirms the exact field against the provider's documentation before building: OI-6.1) to billing:

```json
{
  "trialId": "2b9d7e3a-0000-4000-8000-000000000002",
  "paymentReference": "<provider payment id>",
  "bundleTier": "<tier>",
  "paymentConfirmedAt": "2026-12-30T18:21:07Z"
}
```

Billing then, in one transaction and idempotently on `paymentReference`: (a) marks the trial `CONVERTED` with `converted_at` =
`paymentConfirmedAt` (not `now()`); (b) calls `activate_subscription` (so the subscription really starts) and stores `hire_started_at`
= `paymentConfirmedAt` beside the existing server-time `activated_at`, with `hire_started_at_source` of `PROVIDER` or
`SERVER_FALLBACK` (a fallback is never silent and is reported on the board); (c) computes the offer from `paymentConfirmedAt - started_at`
(6.5). A **late call never moves the date.** The hire start date shown to the owner is the India-time date of `hire_started_at`.

**R051 - a payment before expiry is never lost to expiry.** Conversion accepts a trial in `ACTIVE` **or** `EXPIRED` when
`paymentConfirmedAt <= expires_at`, however late the call arrives; a payment confirmed **after** `expires_at` is a **normal hire**
(no trial link, no grandfather offer), and the picture still carries over within retention. The payment reference makes either path
idempotent, so nothing is charged twice and a replay returns the same result. If activation is refused because the billing profile is
not `FOUNDER_AUTHORIZED`, **the hire step is not offered** (it is checked before the step is shown, and the owner is told plainly
"hiring is not open yet"); money is never taken for a hire that cannot activate. The hire is shown only when the billing profile
check passes (C-049).

### 6.5 The offer disclosed exactly (R033, FR-4)

`grandfather_applied` is `(converted_at - started_at).days <= 14`, which is true for any gap **under 15 days**, while the trial is 14
days and a trial can convert only while `ACTIVE`. Disclosed text must state the rule as the code applies it and **no more than
claim C-090 supports** (price protection during a contract period). The disclosure is **data computed by billing**, never free text:

```json
{
  "offerDisclosure": {
    "ruleKey": "offer.trial_conversion_price",
    "appliesIf": "the payment is confirmed within the stated number of days from the trial start",
    "statedDays": 14,
    "computedFrom": { "startedAt": "2026-12-17T09:30:00Z", "paymentConfirmedAt": "2026-12-30T18:21:07Z" },
    "applies": true
  }
}
```

**FR-4 (accepted by the Founder, 2026-12-17):** the rule is offered, worded exactly as billing computes it, and the boundary is "payment confirmed on or before the trial end". The finding behind it is the boundary: as coded it is
"under 15 days", and the owner reads "14". Recommendation: define it as "payment confirmed on or before the trial end", the same
boundary as R051, and change the code to that (a one-line change), then disclose exactly that.

### 6.6 Goals: `PROPOSED` to `CONFIRMED` after payment (R034, R057, I1, D4)

Trial state: the plan's goal is `PROPOSED` (pack 5). In the delivered hire setup the goal is saved as `CUSTOMER_CONFIRMED` and
`ACCEPTED` before the contract and payment (finding 3). To honour D4 **for a trial-originated hire** (the intent has `fromTrialId`):

1. `hire-setup` pre-fills business name, location, nature, the goal and the success measure **from the carried-over trial picture
   and plan** and saves the goal as `PROPOSED` with provenance `INFERRED_PENDING_CONFIRMATION`, not `ACCEPTED`. Skills and the
   Decision Space are saved as today (they are needed for the contract and for the "contract, Decision Space and budget" the owner
   must accept, ADR-059 C.6).
2. Contract acceptance and payment proceed as delivered.
3. After activation (`Active`), the conversation shows **"Approve our 90 days"**: one `PLAN_WITH_RANGE` output with the proposed goal,
   and DMA asks for an explicit **confirmation turn** that names the plan by its digest. Only that turn moves the goal to
   `CONFIRMED` through the existing goal verification route; Operations opens; the weekly rhythm starts (about five minutes).
4. Publishing, boosting and sending remain separate explicit confirmation turns naming the exact item (pack 2 section 6.6).

Whether `Active` and the operational mandate can exist while the goal is `PROPOSED` (the mandate resolver may require a verified
goal) is a question for the Enterprise Architect (ER-5): if the mandate requires a verified goal, the sequence is `Active` with
operations **not yet open** until the confirmation turn, which is consistent with J7. The Platform IT Expert does not change
`PrepareHireAsync` before ER-5 is decided.

### 6.7 Carry-over of the trial picture (R034)

Because the hire is a new relationship (finding 2), a **carry-over job** runs when the hire relationship is created with
`fromTrialId`: it copies **by reference with provenance** the owner-confirmed facts, the observed facts that are still fresh (the
manifest freshness window; older ones are queued for a cheap re-read), the philosophy line, the declined asks, the `ask_saidOnce`
records, the previews and the lessons, from the trial relationship's scope into the hire relationship's scope. Each copied item keeps
its original provenance and date and gains `carriedFrom: {trialRelationshipId, at}`. Raw page text is never copied. DMA then continues
**without redoing the work or asking again what it was told** (a test asserts no already-answered ask is repeated). The copy is
idempotent on `(trialRelationshipId, hireRelationshipId)` and appends to the ledger; the trial scope stays until retention ends.

### 6.8 No hire and retention (R035, FR-2)

When a trial ends without a hire: the kind end of 6.2; the picture and previews are retained until `retainUntil = endsAt +
RetentionDays` (default 90, FR-2 open, the Founder's to set); the owner can return and **hire later** by the standard `HIRE` intent with
`fromTrialId` while `retainUntil` has not passed (no grandfather offer after expiry unless 6.5 is changed); nothing is charged or
committed in trial; after `retainUntil` a purge job erases the trial scope and appends a deletion record (the ledger rule), and the
owner was told this date at the end. The picture is never used for anything else, and no pooled use is made of it (FR-6).

### 6.9 The agency-affiliated path

When the owner says an agency runs their accounts (`AGENCY_AFFILIATED`), the plan proceeds, the composer marks paid-boost tracks
`WATCHING` with the reason `AGENCY_APPROVAL_NEEDED`, and after hire any paid boost waits for the agency's approval through the
delivered approvals flow (`dma-group-f-approvals-build-pack.md`). The exact agency hand-off mechanism is not specified here (OI-6.4).

### 6.10 Payment confirmation mode per environment (R065, D13, amendment A2)

The Founder's direction (2026-12-18): in Demo and lower environments the payment workflow runs end to end but no money moves; in production the
payment provider (Razorpay) confirms. This is one setting, never a code fork.

**Setting.** `PAYMENT_CONFIRMATION_MODE` = `PROVIDER` (default) or `SIMULATED`, read by the Billing Engine settings. Per environment it is the
`feature_settings.payment_confirmation_mode` value of `infrastructure/platform-settings/{demo,uat,prod}.json`, passed by Terraform
(`feature-settings.tf`) and validated before Terraform (`scripts/goal006_deployment_inputs.py`; Production rejects the key). The Business Platform
does not confirm payments and needs no setting: it reads the mode from billing's hire-start record. SIMULATED is refused at four places: the
billing settings (the service will not start with it outside `demo` or `uat`), the creation of the simulated confirmation, the activation and the
conversion; an unset or unknown environment is refused (it fails closed). No demo, uat or prod value is switched on by this change.

**What SIMULATED does.** Order, capture record, conversion, activation, hire start and the `hire_paid` event all run. The provider is not called
for the order or the capture. A labelled record is written to `business.simulated_payment_confirmations` (payment reference `sim_pay_<32 hex>`,
order `sim_order_<32 hex>`, derived from the checkout intent so a replay yields the same pair; its own `confirmed_at`; the environment). It is
never written to `razorpay_captures`, so provider reconciliation never sees it, and no tax invoice is issued for it. The hire start takes that
time with source `SIMULATED`; `hire_starts.confirmation_mode` is `SIMULATED` exactly then (a check enforces it). A simulated hire always takes the
recording path, even with `trial_end_hire_enabled` off, so every simulated hire can be told apart. Idempotency stays on the payment reference.

**What PROVIDER does (unchanged in shape).** The provider's confirmation starts the hire. The recorded provider time now says what it is:
`provider_time_basis` is `PROVIDER_EVENT_TIME` (the webhook event's own `created_at`) or `PROVIDER_PAYMENT_CREATED` (the payment's `created_at`,
used by reconciliation, which has no event); a hire with neither is `SERVER_FALLBACK`. Where the source is `PROVIDER`, the basis is exposed in
billing's hire-start answer.

**Board.** `GET /trial/hire-modes` (billing, operations token) returns the mode of each hire of a trial that started in the window. The board
counts `simulatedHires` apart and uses only real hires for conversion, cost per hire and payback. With only simulated hires it reads
`ONLY_SIMULATED_HIRES`; with the mode view unreadable it reads `HIRE_MODE_NOT_READ`. Payback stays `CONTRIBUTION_NOT_READ`: the package price
net of counted delivery cost is not read by any delivered endpoint (the delivered pricing records are read at quote time, and the measured
monthly delivery cost per hire is WC220-R039's measurement), so no contribution is typed or guessed.

**`hire_paid`.** Raised by the Business Platform after an activation completes the first time (not on replay), by `HirePaidSignal`, only when
the funnel switch is on and billing has recorded the hire start; the same bounded vocabulary event as the rest (no person, reference or amount).
It is raised for either mode.

#### Environment map (found 2026-12-18, before this change)

| Environment | Payment mode | Who confirms | Money moves | Hire start source |
|---|---|---|---|---|
| Production (`prod`) | `RAZORPAY_PAYMENT_MODE=LIVE`, live keys, `READY_LIVE`; the real-money gate (`money_gate.py`) must also be open | Razorpay (webhook `payment.captured`, or the signed checkout return plus `fetch_payment`) | Yes | Provider time (recorded from `created_at`, now the event time when present), else `SERVER_FALLBACK` |
| Demo, UAT (deployed) | `TEST`, `rzp_test_` keys, `READY_TEST` (Terraform), `MAX_DISCOUNT_PCT=100`; `DEMO_PROMOTION_ENABLED` is not set, so no zero-price promotion | Razorpay in test mode (the customer enters a test card on the mock bank page) | No (provider test mode) | Provider time, else `SERVER_FALLBACK` |
| Auth preview (compose) | `WAOOAW_ENVIRONMENT=demo`, `DEMO_PROMOTION_ENABLED=true` | None: the Demo promotion makes the hire fully discounted (`zero-price:` reference) | No | No hire-start record is written on that path (it does not call the conversion) |
| Any environment with `PAYMENT_CONFIRMATION_MODE=SIMULATED` (Demo and UAT only) | no provider call | The labelled simulated confirmation | No | Simulated time, source `SIMULATED` |

`money_mode.py` already refuses a live key outside production and a test key in production at start-up, so a mistaken setting cannot put real
money through a test environment. The SIMULATED mode is additional and independent of it.

#### Razorpay facts checked against the official documentation (2026-12-18)

| Fact | Status | Source (exact sentence) |
|---|---|---|
| The payment entity's `created_at` is when the payment was created, not when it was captured | VERIFIED | https://razorpay.com/docs/api/payments/entity.md: "**created\_at** `integer` Timestamp, in UNIX format, on which the payment was created." |
| The payment entity documents no `captured_at` | VERIFIED (absence in the entity field list) | same page: the fields listed include `captured` (boolean) and `created_at`, and no capture time |
| A captured payment marks its order paid; `payment.captured` carries the payment only, `order.paid` carries order and payment | VERIFIED | https://razorpay.com/docs/webhooks/payments.md: "Once a payment is captured, the order is marked paid. This is reflected in the `order.paid` and `payment.captured` webhook events as well." |
| A webhook payload is a snapshot taken when the event occurred; the event has its own top-level `created_at` | VERIFIED (snapshot), sample shows it | same page: "The payload for a Webhook is a snapshot of the entity when the event occurred." The sample `payment.authorized` payload shows payment `created_at` 1567674599 and the event `created_at` 1567674606 |
| The event `created_at` of `payment.captured` equals the capture time | UNVERIFIED: not documented, so used as the best available proxy and labelled `PROVIDER_EVENT_TIME`, never as the capture time | none |
| Test mode moves no real money | VERIFIED | https://razorpay.com/docs/payments/payments/test-card-details.md: "No real money is deducted due to the usage of test API keys. This is a simulated transaction." (also https://razorpay.com/docs/payments/dashboard/test-live-modes) |
| A webhook payload carries no reliable test or live flag | UNVERIFIED: none documented; the payload structure is the same in both modes | so the mode comes only from trusted configuration, never from the payload |

Consequence: the earlier wave's use of the payment `created_at` as the hire start is correct only as "the time the payment was created", which for
an order-based auto-capture is close to, but not equal to, the confirmation. It is kept as the fallback and is labelled
`PROVIDER_PAYMENT_CREATED`; the event time is preferred when the webhook supplies it.

## 7. Test Plan

| Test | Proves | Where (Docker) | Fixture |
|---|---|---|---|
| T6-01 days left and end date equal billing; no component computes a date | R031 | `tests/business-platform.Tests` | `trial-status-authority` |
| T6-02 at expiry costed tools are denied, chases cancelled, the end alert is raised, one hire step shown, outputs read-only | R031 | PR, BP, web tests | `expiry-stops-work` |
| T6-03 every story line has an evidence reference; the pressure-pattern lint finds none; limits stated | R032 | PR tests plus Founder copy review | `story-lines`, `pressure-patterns` |
| T6-04 conversion records `hire_started_at` = provider time; a call arriving days later does not move it | R033 | `tests/billing-engine` | `late-conversion-call` |
| T6-05 conversion activates the subscription and marks the trial `CONVERTED` in one transaction; replay is idempotent on the payment reference | R033 | same | `convert-activates`, `convert-replay` |
| T6-06 payment confirmed before `expires_at` converts an `EXPIRED` trial; after it, a normal hire with no trial link | R051 | same | `pay-before-expiry`, `pay-after-expiry` |
| T6-07 hire step is not offered when the billing profile is not `FOUNDER_AUTHORIZED` | R051, C-049 | BP and billing tests | `hire-not-open` |
| T6-08 `offerDisclosure` equals the computed rule at the boundary day (14.9 and 15.1 days, start and end of trial) | R033, FR-4 | billing tests | `offer-boundary` |
| T6-09 `fromTrialId` validation: other customer, other type, already converted, past retention all refused | R033 | BP tests | `from-trial-invalid` |
| T6-10 hire setup for a trial-originated hire saves the goal `PROPOSED`; the goal becomes `CONFIRMED` only in the post-payment confirmation turn naming the plan digest; a casual "ok" does not | R034, R057 | BP and web tests (after ER-5) | `goal-confirm-after-payment` |
| T6-11 carry-over copies facts with provenance and dates, previews, lessons; no raw text; idempotent; no answered ask repeated | R034 | BP and PR tests | `carry-over-no-reask` |
| T6-12 no-hire: kept until `retainUntil`, return-and-hire works within it, purge after it with a deletion record, nothing charged | R035 | BP tests | `no-hire-retention` |
| T6-13 each confirmation mode starts the hire and records its mode; a replay changes nothing in either; production and an unknown environment refuse a simulated confirmation; `hire_paid` is raised for either; the board keeps simulated hires out of real payback; the default is the provider | R065 | `tests/billing-engine/test_wc220_payment_mode.py`, `tests/business-platform.Tests/TrialEndHire/TrialPaymentModeTests.cs` | `mode-provider`, `mode-simulated`, `mode-production-refuses` |

## 8. Failure Modes And Handling

| Failure | Handling |
|---|---|
| Late conversion call | The date comes from `paymentConfirmedAt`; replay is idempotent |
| Payment fails or is abandoned | The trial continues until expiry; the intent can be retried; nothing is converted |
| Payment before expiry, call after expiry | R051: converts by confirmation time |
| Provider confirmation time missing | `SERVER_FALLBACK` is recorded and reported; the owner is not told a wrong date |
| Activation refused (profile not authorised) | The hire step is not offered; if it happens after payment, the delivered reconciliation path and an operator alert apply and the owner is told plainly |
| Carry-over fails halfway | Idempotent retry; the hire relationship works without carried items and DMA says what it is re-checking |
| No hire | Kind end, retention, return path |
| Owner changes package after seeing the plan | Ranges and plan recomputed (`PACKAGE_CHANGES`) before the intent |

## 9. Observability

Events (R055): `trial_story_shown`, `hire_step_shown`, `hire_intent_created`, `hire_paid`, `trial_ended_no_hire`, `carry_over_done`.
Counters: `trial.converted{source}`, `trial.expired`, `hire.start_source{PROVIDER|SERVER_FALLBACK}`, `trial.retention.purged`. The board (pack 7
and 8) derives conversion, cost per hire and payback from the acquisition cost view (pack 4) and these.

## 10. Security And Privacy

Payment is idempotent and step-up protected as delivered; the confirmation time comes from a verified signed event; no card data is
stored; the offer is data, not copy; carry-over is by reference within the same customer; raw page text is never carried; retention is
bounded and erasure appends a deletion record; the story shows no contact detail or customer message text.

## 11. Build Order Inside Story 5 (needs story 4)

1. Decisions ER-5 (goal order), FR-2, FR-4 recorded; OI-6.1 verified.
2. `paymentConfirmedAt` in billing, `hire_started_at`, R051 acceptance of an expired trial, wiring of conversion into the activation workflow (T6-04 to T6-09).
3. `fromTrialId` on the intent and the link (T6-09).
4. Story output and pressure-pattern lint (T6-03); expiry behaviour (T6-01, T6-02).
5. Carry-over job (T6-11); goal confirmation turn and the hire-setup change after ER-5 (T6-10); retention and purge (T6-12).

## 12. Gates

Leave story 5 when T6-01 to T6-12 pass in Docker at the recorded head, the delivered billing, acquisition, hire, payment and
activation tests are unchanged except where a requirement changes them (named in the pull request), no trial can publish, send or
spend, and the ratchet passes. No payment is made with real money; the synthetic customer of R040 uses the provider's test lane only
on Demo. Flag `trial_ai_native_enabled`.

## 13. Open Items And Who Decides

| # | Item | Decider | Recommendation |
|---|---|---|---|
| OI-6.1 | Which field of the provider's signed confirmation is the confirmation time | Platform IT Expert verifies against the provider's documentation, Founder informed | Use the signed event timestamp; record the source |
| OI-6.2 | ER-5: hire setup locks the goal before payment; D4 says after | Enterprise Architect, then Founder | Keep `PROPOSED` for a trial-originated hire; confirm after payment (6.6) |
| OI-6.3 | FR-2 retention period | Founder | 90 days |
| OI-6.4 | FR-4 offer and its boundary | Founder | Offer it; boundary "payment confirmed on or before the trial end"; wording from the computed disclosure |
| OI-6.5 | Agency hand-off mechanism for boosts after hire | Founder with the existing approvals pack | Use the delivered approvals flow |
| OI-6.6 | Whether trial-to-hire is a new relationship (as delivered) or the trial relationship continues | Enterprise Architect (ER-5) | Keep the delivered new-relationship model and carry over by reference |

## 14. Review Notes

Author review (Chief Solution Architect, 2026-12-17). Checked against D4, I1, I2, C-048 and C-049. This pack records three findings that correct
the contract (conversion not wired and refuses an expired trial; a trial relationship cannot enter hire setup; hire setup locks the goal
before payment). Choices recorded: keep the delivered new-relationship hire and carry over by reference; the hire start is the provider's
confirmation time; the offer is computed data, not copy; the hire step is not shown when activation cannot succeed. Verified in code:
conversion route and service, `activate_subscription` gate, relationship transitions, hire setup, expiry saga, end alert. Residual: the
provider's time field (OI-6.1), ER-5, FR-2 and FR-4; the exact hook for the conversion inside the activation workflow. No PASS is claimed.
