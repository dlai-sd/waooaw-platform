# AI-Native Trial Build Pack 1: Journey And Entry

**DRAFT FOR FOUNDER APPROVAL - NOT APPROVED.** Documentation only. No implementation is authorized.

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-17 |
| Work Contract | `work-contracts/WC-220-ai-native-trial.md` (story 0, requirement WC220-R004) |
| Reader | Platform IT Expert (INST-010), after Founder approval and current-session authorization |
| Index | [ai-native-trial-implementation-start-here.md](ai-native-trial-implementation-start-here.md) (shared rules, build order, requests to the Enterprise Architect) |
| Stories served | 1 (entry), with the journey projection used by stories 2 to 6 |

## 2. Purpose

Specify how a visitor becomes a registered customer with a running 14-day trial: the journey J0 to J8 as one projection, the ten
paths as data the planner tags, the registration gate, the trial start, the trial disclosure with the model budget, one trial per
identity, the platform-wide daily trial spend ceiling with its queue and the Founder pause switch, and the public-observation
notice. **The finding that shapes this pack:** the delivered acquisition path already refuses a trial without registration and
already starts trials once per customer and agent version. The new work is small and generic: a disclosure field, a stricter
identity setting, a windowed ceiling with a queue, a notice record, and the return-to-card flow.

## 3. Requirements Traced

| ID | Satisfied in |
|---|---|
| WC220-R005, R006 | section 6.1 (the card is a catalogue entry; look and words are in pack 2) |
| WC220-R007 | sections 6.2 and 7.1 |
| WC220-R008 | sections 6.3 and 7.2 |
| WC220-R009 | sections 6.4, 6.5 and 7.3 |
| WC220-R048 | section 6.6 and 7.4 |
| WC220-R055, R056 (shared with every story) | sections 9 and 12 |

## 4. What Exists Today (verified 2026-12-17)

| Item | Where | Behaviour that matters |
|---|---|---|
| Public catalogue and DMA card entry | `web/components/public/PublicCatalogue.tsx`; `web/config/professionals.ts` (entry slug `digital-marketing`); `web/app/(public)/professionals/[slug]/page.tsx` | Professionals are catalogue entries; the detail page renders the disclosure |
| Registration and mobile verification | `web/components/auth/RegistrationFlow.tsx`; `web/components/auth/MobileVerificationFlow.tsx`; `web/components/auth/AuthJourney.tsx` | A register route taking `?professional=<slug>`; a verified mobile is part of registration |
| Acquisition events | `web/lib/acquisition.ts` (bounded vocabulary: `public_page_viewed`, `professional_viewed`, `registration_started`, `registration_completed`, `hire_journey_started` and others); `web/components/public/AcquisitionController.tsx`; `web/app/api/acquisition/events` | Consent-gated, no personal data |
| Acquisition intents | `src/business-platform/Controllers/AcquisitionController.cs`: `POST api/v1/acquisition/intents` (`CustomerIdentityRoute(membershipWhenRegistered: true)`, so it may start **before** registration, idempotent, 24 hour expiry); `POST api/v1/acquisition/continuations` (`requiresMembership: true`, so refused without a registered membership); `POST hire-quote` | The intent is claimed under the actor's own scope after registration. An unresolved disclosure revision or terms version returns 409 `Acquisition disclosure is stale or invalid` |
| Trial admission chain | `AcquisitionController.cs` (intent `TRIAL`) calls `RelationshipTrialService.CompleteAcquisitionAsync`; `src/business-platform/Services/RelationshipTrialService.cs` `StartAsync` (relationship must be `Interviewing`; calls billing, then the Professional Runtime workflow; then moves to `TrialActive`); route `POST api/v1/employment/relationships/{id}/trial` in `EmploymentRelationshipsController.cs` | No Founder approval gate was found anywhere on this path. The only admission conditions are: registered membership, `disclosure.Trial.Available`, trial owners configured, the agent's experience declared (`ExperienceNotDeclared` refuses), relationship `Interviewing` |
| Billing trial start | `src/billing-engine/trial/service.py` `TrialService.start_trial`; route `src/billing-engine/trial/router.py` | Requires `phone_verified` (C-019; BP sends `true` for a verified identity); one trial per customer per exact agent version (`trial_one_per_agent_version`, HTTP 409 `TRIAL_ALREADY_USED`); duration from `agent_trial_policies.duration_days`, else 14; identity binding `TRIAL_IDENTITY_BINDING_MODE` of `OFF`, `RECORD` (**default**) or `ENFORCE` (409 `TRIAL_ALREADY_USED_BY_IDENTITY`) |
| Identity hash | `RelationshipTrialService.cs` `TrialIdentityHash.FromClaims` | The verified WhatsApp identity hash, never the number |
| Trial disclosure | `src/business-platform/Services/ProfessionalCatalog.cs` `ProfessionalTrialDisclosure(Available, DurationDays, PaidApiCallsAllowed, ExternalActionsAllowed)`; data in `src/digital-marketing-agent/integration/business-platform/digital-marketing-local-service.v1.json` (`trial.paidApiCallsAllowed` is `false` today); generated client `web/lib/api/generated/models/ProfessionalTrialDisclosure.ts`; `skills[].applicableInTrial` is `true` for three skills only | The disclosure is **agent-declared data** projected by a generic record |
| Founder switches | `src/business-platform/Services/FounderSwitches/FounderSwitchCatalogue.cs`, `FounderSwitchService.cs`; web `web/lib/founder-switches.ts`; Professional Runtime overlay `src/professional-runtime/runtime_switches.py` | Closed boolean or enum switches with step-up, reason and audit; read live by a 15 second poll |
| Budget versions | `src/billing-engine/wallet/platform_accounts.py` (`effective_budget`, `BudgetCap`, hierarchical `ACQUISITION` caps) and the Founder pricing screens for budgets | A cap is a versioned `BUDGET` record; exposure is summed **since the version's effective date**, not per day |
| Public-observation notice requirement | `src/digital-marketing-agent/contracts/induction-requirements.v1.json` `DMA-IND-011` (`WHEN_SKILL_SELECTED`, `OWNER_BOUND_ASSUMPTION`) | Exists as a skill-selected item, not as a registration step |
| Trial end and alert | `src/business-platform/Services/TrialEndService.cs`; `src/business-platform/Workflows/TrialExpiryWorkflow.cs` | Used by pack 6 |

## 5. What Is New

| # | New item | Owner service | Reuses |
|---|---|---|---|
| N1 | `journey` projection (derived, no new table) | Business Platform | relationship state, trial binding, billing status |
| N2 | Disclosure field `modelBudgetInrPaise` and the flipped `paidApiCallsAllowed`, both agent-declared | Business Platform (generic record), agent catalogue file | `ProfessionalTrialDisclosure` |
| N3 | Public-observation notice record taken at registration | Business Platform | `AcquisitionIntent` contract-acceptance pattern, `DMA-IND-011` text |
| N4 | `TRIAL_IDENTITY_BINDING_MODE=ENFORCE` for the trial agent type | Billing Engine setting | existing setting |
| N5 | Windowed platform trial ceiling, queue state and Founder pause switch | Billing Engine (window), Business Platform (queue), Founder switches | `effective_budget`, `AcquisitionIntent.Status`, `FounderSwitchCatalogue` |
| N6 | Return-to-card flow after registration | Web | intent idempotency and `resumePath` pattern of `AcquisitionContinuation.tsx` |
| N7 | Funnel events for J0 to J8 | Web, Business Platform | `web/lib/acquisition.ts` vocabulary |

## 6. Component And Interface Contract

### 6.1 The journey as one derived projection (R005, R006, R010)

The journey is **not** a new state machine. It is derived on read from facts the owners already hold, so no two stores can
disagree. The projection is generic: step names and copy keys come from the agent's declared journey (a data file beside the
catalogue manifest), not from shared code.

| Step | Derived when |
|---|---|
| `J0_DISCOVER` | no session, or session without a registered membership |
| `J1_REGISTER` | an intent exists or registration is in progress, membership not yet complete |
| `J2_START` | registered, no relationship in `TrialActive`, and not queued |
| `J2_QUEUED` | the intent status is `QUEUED_CEILING` (section 6.6) |
| `J3_KNOW_US` | relationship `TrialActive` and the picture readiness is not `READY` (pack 3) |
| `J4_PROPOSAL` | picture `READY`, no `ProposedPlan` output accepted for viewing |
| `J5_RHYTHM` | proposal shown, days left greater than 3 |
| `J6_DECIDE` | days left 3 or fewer, or the owner opened the story (pack 6) |
| `J7_AFTER_PAYMENT` | billing trial status `CONVERTED` and relationship `Active` |
| `J8_NO_HIRE` | billing trial status `EXPIRED` and no hire |

```json
{
  "schemaVersion": "1.0",
  "relationshipId": "b1f0c9a2-0000-4000-8000-000000000001",
  "step": "J3_KNOW_US",
  "daysLeft": 12,
  "endsAt": "2026-12-31T09:30:00Z",
  "pathTags": ["RICH_RESPONSIVE"],
  "pictureReadiness": "DRAFT",
  "headlineKey": "journey.j3.headline"
}
```

`GET api/v1/employment/relationships/{id}/journey` is added to the existing relationship surface (generic; no agent name in the
route, schema or table). `endsAt` and `daysLeft` come only from billing's `get_status` (R031).

The ten paths are **tags on turn records** (pack 3), chosen by the planner from evidence, never branches in shared code:
`RICH_RESPONSIVE`, `THIN_EVIDENCE`, `NEW_NO_PRESENCE`, `SILENT_OWNER`, `UNREALISTIC_GOAL`, `PACKAGE_TOO_SMALL`,
`AGENCY_AFFILIATED`, `CONNECTION_BLOCKED`, `PACKAGE_CHANGES`, `TRIAL_ENDING`. The behaviour of each is defined where it acts:
`THIN_EVIDENCE` and `UNREALISTIC_GOAL` in pack 5, `SILENT_OWNER` and `CONNECTION_BLOCKED` in packs 3 and 4, `AGENCY_AFFILIATED`
in pack 6, `TRIAL_ENDING` in pack 6, `NEW_NO_PRESENCE` in pack 5 (the composer picks the presence-builder track).

### 6.2 Registration gate and return to the card (R007)

1. A signed-out visitor presses "Start your free trial". The web creates an acquisition intent (`POST api/v1/acquisition/intents`,
   `Idempotency-Key` = a client UUID kept in the session) with `intent: "TRIAL"` and the disclosure revision and terms version it
   saw. This works before registration by design.
2. The web routes to the existing register flow with `?professional=<slug>&resume=<intentId>`.
3. After registration (membership exists) the web returns to `/professionals/<slug>?resume=<intentId>`. The card shows the
   notice (section 6.3) and one button, "Begin". Nothing starts by itself.
4. "Begin" calls `POST api/v1/acquisition/continuations` with the same key. The server refuses it without membership (already
   so), which is the proof that **no trial exists before registration completes**.
5. The server runs the existing chain (`CompleteAcquisitionAsync`, then `POST .../trial`) and the response carries the
   relationship id. The web opens the workspace (pack 2).

A request that arrives signed-out, or with a stale disclosure, returns the existing 401 or 409 and the card says so in plain words
with the one next step. An abandoned registration leaves only an intent that expires in 24 hours (no relationship, no spend).

### 6.3 Registration copy and the public-observation notice (R008)

Registration collects identity (already done by the identity provider), business name, city and an optional website. Each field
has a `whyKey` shown beside it. No optional field blocks; no password to any other service is ever requested (a test scans the
registration schema for credential-like field names).

The notice is recorded **before any read** as an append-only fact:

```json
{
  "schemaVersion": "1.0",
  "factKey": "public_observation_notice",
  "relationshipId": "b1f0c9a2-0000-4000-8000-000000000001",
  "noticeVersion": "2026-12-17.1",
  "textDigest": "sha256:<digest of the displayed notice text>",
  "language": "en-IN",
  "scope": ["OWNER_PUBLIC_PAGES", "NEARBY_BUSINESS_PUBLIC_PAGES"],
  "givenAt": "2026-12-17T09:30:00Z",
  "provenance": "OWNER_BOUND_ASSUMPTION",
  "requirementRef": "DMA-IND-011"
}
```

Stored through the same fact store as other owner-bound items (`context.read` reads it; pack 3 section 7). The planner refuses
`observe` while this fact is absent (pack 3). The agent supplies the text and languages; the platform stores digest and version.

### 6.4 Trial start and duration (R009)

The trial starts through the delivered chain in 6.2. Duration is `agent_trial_policies.duration_days`, default 14 (verified in
`start_trial`); the BP guard rejects an entitlement longer than 90 days. The journey shows `endsAt` from billing, never a computed
date.

### 6.5 Trial disclosure with the model budget (R009)

`ProfessionalTrialDisclosure` gains one optional field. The record stays generic; the **value** is declared in the agent's
catalogue manifest. `paidApiCallsAllowed` becomes `true` for DMA only when the budget is present, and `externalActionsAllowed`
stays `false`.

```json
{
  "trial": {
    "available": true,
    "durationDays": 14,
    "paidApiCallsAllowed": true,
    "externalActionsAllowed": false,
    "modelBudgetInrPaise": 20000,
    "limitsKeys": ["trial.limit.reads_public_pages", "trial.limit.prepares_not_publishes", "trial.limit.no_spending"]
  }
}
```

`modelBudgetInrPaise` is an integer number of paise (20000 is 200 rupees, the Founder's decision D2); absent means no paid calls.
The disclosure revision changes when it is added, so an open intent on the old revision gets the existing stale-disclosure 409 and
re-reads. The OpenAPI file `architecture/reference/api-specs/business-platform.openapi.yaml` and the generated web client are
regenerated by the build. **Whether the rupee figure is shown to the customer is open (OI-1.1)**; this pack makes the field
available and states the plain limits in `limitsKeys`.

### 6.6 One trial per identity, the daily ceiling, the queue and the pause switch (R009, R048)

**One trial per identity.** The existing unique constraint covers customer and agent version. Identity is added by setting
`TRIAL_IDENTITY_BINDING_MODE=ENFORCE` for the trial agent type (the default `RECORD` only warns). Changing a setting is a
Founder-reviewed configuration change, not code (N4).

**Daily ceiling.** The ceiling is a `BUDGET` pricing version at a new platform level `TRIAL_DAILY` (maximum paise per India-time
day), set on the existing Founder pricing screens. It differs from the delivered `ACQUISITION` caps in one way that is new: its
exposure window is the current India-time day instead of "since the version took effect". It gates **new trial starts only**:

```text
remainingToday = ceilingPaise
               - spendToday(all TRIAL accounts, reserved or settled, since 00:00 IST)
               - sum(firstSlicePaise of trials started today and not yet spent)
admit a start  <=>  paused == false  AND  remainingToday >= firstSlicePaise
```

A trial that has started is **never cut by the ceiling**; it keeps its own 200-rupee guarantee (pack 4). `firstSlicePaise` is
tranche T1 of pack 4.

**Queue.** When a start is refused for the ceiling or the pause, the intent moves to status `QUEUED_CEILING` (new value of the
existing intent status) with `queuedAt`; nothing is created and nothing is spent. A hosted service (pattern of
`TrialEndHostedService`) starts queued intents oldest first each time capacity returns, within the intent's validity (extended to
72 hours for a queued intent; the limit is OI-1.2). The owner gets one portal alert (class `INFORMATION`) in plain words and
the card shows the queue position and "we start a limited number of trials a day so each gets full attention"; there is no
countdown, no scarcity claim (C-048). A queued intent past its limit ends with a kind message and an open invitation, never a
silent refusal.

**Pause switch.** `trial_admission_enabled` (boolean, default `true`) is added to `FounderSwitchCatalogue`, in the group
`Safety`. `false` queues every new start with the reason `PAUSED`. Existing trials are unaffected. A second switch
`trial_planner_enabled` (default `true`) lets the Founder stop all planner spend at once (pack 3 section 9).

```json
{
  "queuedAdmission": {
    "intentId": "5d1d3a40-0000-4000-8000-000000000009",
    "status": "QUEUED_CEILING",
    "reason": "CEILING_REACHED",
    "queuedAt": "2026-12-17T10:00:00Z",
    "position": 4,
    "messageKey": "trial.queue.limited_daily_starts"
  }
}
```

## 7. Test Plan

| Test | Proves | Where (Docker) | Fixture or setup |
|---|---|---|---|
| T1-01 signed-out continuation is refused | R007, no trial before registration | `tests/business-platform.Tests` (.NET Docker runner) extends the acquisition controller tests | `signed-out-continuation` |
| T1-02 intent created signed-out, claimed after registration, then started | R007 return to card | web flow test under `web/__tests__` plus BP test | `intent-before-registration` |
| T1-03 registration schema has no credential field, optional fields never block, each field has a why key | R008 | web test beside `RegistrationFlow.test.tsx` | `registration-fields` |
| T1-04 `observe` is refused until the notice fact exists; the fact carries version and digest | R008, DMA-IND-011 | PR planner test (pack 3) and BP fact test | `notice-absent`, `notice-present` |
| T1-05 disclosure projects `modelBudgetInrPaise`, keeps `externalActionsAllowed=false`, and the revision changes | R009 | BP disclosure test | `disclosure-with-budget` |
| T1-06 second trial for the same verified identity is refused with the existing 409 in `ENFORCE` | R009 | `tests/billing-engine` | `identity-twice` |
| T1-07 ceiling: start admitted below, queued above; spend yesterday is ignored; a started trial is never cut | R048 | `tests/billing-engine` (window) and BP queue test | `ceiling-day-boundary-ist` |
| T1-08 pause switch queues new starts only; releasing it drains the queue oldest first | R048 | BP test | `pause-then-release` |
| T1-09 queued message carries no countdown or scarcity word (vocabulary linter, pack 2) | R048, C-048 | web test | `queue-copy` |
| T1-10 journey projection is derived for each of the ten states and never stored | R009, R031 | BP test | `journey-derivation-table` |

Fixture names are file stems the Platform IT Expert creates (BP and web tests under their own roots; billing under `tests/billing-engine`).
Replays for the journey paths belong to pack 8 (golden journeys under `tests/fixtures/dma-mesh/trial/`).

## 8. Failure Modes And Handling

| Failure | Handling |
|---|---|
| Registration abandoned | Only an intent remains and expires in 24 hours; no relationship, no spend, no chase (the visitor is not yet a customer) |
| Repeat identity | Existing 409; the card says a trial was already used and offers hire (pack 6); never a second trial |
| Ceiling reached or pause on | Queue with the honest message; oldest first on release; never silent refusal |
| Billing, PR or BP owner unavailable at start | The delivered `UNRESOLVED` binding path with a plain message; no relationship is activated; retry is idempotent by the intent key |
| Disclosure revision stale | Existing 409; the card reloads the new disclosure and asks again |
| Time zone edge at 00:00 India time | Window computed in `Asia/Kolkata`; the fixture covers 23:59 and 00:00 |
| Notice text changes after it was given | The fact stores version and digest; a changed notice version requires a new fact before the next read |
| Agent has no declared journey data | The generic default journey copy is used and the card says nothing agent-specific; `ExperienceNotDeclared` still refuses a trial when the experience declaration is missing |

## 9. Observability

Funnel events extend the bounded vocabulary of `web/lib/acquisition.ts`: `trial_start_pressed`, `trial_queued`,
`trial_started`, `notice_given`, plus one event per later step added by its story (R055). No personal data, no business text.
Server counters: `trial.start.admitted`, `trial.start.queued{reason}`, `trial.start.refused{code}`, `trial.ceiling.remaining_paise`.
The Founder board (pack 8) reads these.

## 10. Security And Privacy

Registration is the only gate; the notice precedes any read; the identity hash, never the number, is the binding key; the intent
is idempotent and scoped to the actor; the queue stores no business content; the disclosure field carries no secret; the
ceiling and the pause are Founder-controlled with step-up and audit (existing switch rules). No pooled customer data is involved.

## 11. Build Order Inside Story 1 (needs story 0B)

1. Disclosure field, agent manifest value and regenerated client (N2), behind the flag of section 12.
2. Notice fact and the registration copy (N3), with the vocabulary linter from 0B.
3. Return-to-card flow (N6) and funnel events (N7).
4. Journey projection (N1).
5. Identity `ENFORCE` setting (N4), requested as a Founder-reviewed configuration change.
6. Windowed ceiling, queue state, hosted drain service, the two switches (N5).

## 12. Gates

Flag `trial_ai_native_enabled` (a Founder switch, default off) holds the whole of story 1 to 6 behaviour back; off means the
delivered trial is unchanged (rollback by switch, R056). Gate to leave story 1: T1-01 to T1-10 pass in Docker at the recorded head;
the delivered acquisition and billing trial tests are unchanged; the ratchet of story 0B passes. Nothing is deployed.

## 13. Open Items And Who Decides

| # | Item | Decider | Recommendation |
|---|---|---|---|
| OI-1.1 | Show the rupee budget to the customer, or only the plain limits | Founder (FR-14) | Plain limits only; the field stays in the disclosure record |
| OI-1.2 | Maximum queue wait | Founder | 72 hours, then a kind end and open invitation |
| OI-1.3 | Daily ceiling value and the day-one value of the pause | Founder (FR-10, FR-13) | From the risk view; start low and raise as the measured cost (R039) arrives |
| OI-1.4 | Switch `TRIAL_IDENTITY_BINDING_MODE` to `ENFORCE` | Founder (reviews the configuration) | Yes before any open trial |
| OI-1.5 | Notice wording, counsel review for DPDP | Founder, counsel | Plain words; counsel before launch |

## 14. Review Notes

Author review (Chief Solution Architect, 2026-12-17). Checked against the Founder objective (registration before trial, one trial per
identity, 200-rupee acquisition cost, the card becoming the workspace), the ten rules, the verified paths of section 4, and the quality
lenses. Choices recorded: the journey is a **derived projection** (no second state store); the ceiling gates **new starts only** so a started
trial keeps its guarantee; the queue is honest and unpressured (C-048). Verified in code: no Founder gate on the trial path, the
`RECORD` default of identity binding, the 24-hour intent expiry. Residual: the ceiling value, queue limit and the `ENFORCE` setting are the
Founder's; whether the rupee figure is shown is FR-14; the exact billing and PR behaviour on a retried start after `UNRESOLVED` must be
re-checked when building. No PASS is claimed.
