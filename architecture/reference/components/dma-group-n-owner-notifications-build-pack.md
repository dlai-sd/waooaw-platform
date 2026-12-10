# Group N Build Pack: Owner Notifications

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-group-n-owner-notifications-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-210 (deliverable 2, batch 1, pack N) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation is authorized |
| Reader | Platform IT Expert (INST-010) |
| Parent documents | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md) group N, TB-11; [dma-group-f-approvals-build-pack.md](dma-group-f-approvals-build-pack.md); [dma-group-k-scheduler-build-pack.md](dma-group-k-scheduler-build-pack.md); `product/alert-policy-contract.md` (PG-24, WC-171); `api-specs/alerts-oversight.openapi.yaml` |

## 2. The Finding That Shapes This Pack

The mesh blueprint pictured a new notification service with digest batching, urgency and owner hours. **The platform already has
one alert policy** (PG-24, WC-171): a pure, deterministic `AlertPolicy` decides the class, channels, deduplication,
escalation and quiet hours, and `AlertPolicyService.RaiseAsync` is "the one way an alert enters". An agent cannot declare a
class or channel the policy does not allow. This pack therefore **maps the mesh's notification kinds onto that policy**. It does
not add a second one, and it records four places where the mesh's worked examples disagree with the policy so the Founder
decides, not the builder.

## 3. What Exists (verified 2026-12-10)

| Item | Where | Behaviour |
|---|---|---|
| Policy | `src/business-platform/Services/Alerts/AlertPolicy.cs` | Classes `FLOOR`, `ACTION_REQUIRED`, `AT_RISK`, `INFORMATION`, `OPERATIONS`; channel sets; counted or uncounted; mutable or not; `BypassQuietHours`; escalation ladders; `Classify(AlertEvent)`, `DedupKey(AlertEvent)`, `Escalates(...)`, `InQuietHours(TimeSpan)` (23:00 to 06:00 India time) |
| Event shape | `AlertEvent(Source, TenantId, RelationshipId, Signal, Severity, Period, DueMeaning, Category, DestinationSurface, DestinationSubjectId, OutsideServiceWindow)` | The producer states what happened; the policy decides the rest. `Source = "AGENT_DECLARED"` exists |
| Entry point | `AlertPolicyService.RaiseAsync(...)` in `AlertPolicyService.cs` | One primary message per tenant, relationship, event family and period |
| WhatsApp decisions | `WhatsAppDecisions` | `SEND`, `SEND_UNCOUNTED`, `PORTAL_ONLY_GATE_CLOSED`, `_CLASS`, `_NO_CONSENT`, `_STOP_RECEIVED`, `_QUIET_HOURS`, `_MUTED`, `_ALLOWANCE_EXHAUSTED`, `_ALLOWANCE_UNAVAILABLE`, `_SENDER_UNAVAILABLE` |
| Customer controls | `/api/v1/alert-controls/alerts`, `/{alertId}/snooze`, `/categories`, `/categories/{category}` | Mute and snooze, never for floor categories `EMERGENCY_STOP`, `AUTHORITY`, `SAFETY` |
| Owner channels | `NotificationsController` at `/api/v1/notifications/alerts`; WhatsApp outbox (`WhatsAppOutboxService`, `WhatsAppOutboxWorker`); `IOperationAlertSink`, `IOperationConversationNotice` in `AgentOperationPorts.cs` | Portal always; WhatsApp only when all gates allow |
| Limits | Policy contract section 2 | Counted classes use the monthly allowance of 30; floor is uncounted; the proactive WhatsApp gate is off by default and sends to sandbox recipients on Demo |

## 3a. Where The Mesh Examples Disagree With The Policy

| # | Mesh worked example (level 3) | Policy today | Resolution proposed here |
|---|---|---|---|
| 1 | Owner hours 08:00 to 21:00; an urgent message at 22:30 overrides them | Quiet hours 23:00 to 06:00 India time; `FLOOR` bypasses them | **Policy wins.** Owner hours become an optional per-owner preference later; the mesh example is rewritten to quiet hours (decision 12.1) |
| 2 | "Eight approvals pending: one digest, not eight messages" | One primary message per tenant, relationship, family and period; counted classes use 30 a month | One **`APPROVAL_DIGEST`** family per relationship per day, class `ACTION_REQUIRED`, counted once. At most one a day uses 30 a month; the Founder decides whether the digest is counted (decision 12.2) |
| 3 | A weekly note and summaries on WhatsApp | `INFORMATION` goes to the portal only | Weekly summary is `INFORMATION` (portal). A WhatsApp weekly note needs a policy change (decision 12.3) |
| 4 | Messages in the owner's language (Marathi example) | Policy contract does not state language | Language is a delivery property resolved by BP from the owner's preference; the policy is unchanged (decision 12.4) |

## 4. Mapping Of Notification Kinds To The Policy

| Mesh kind | Event `Source` and `Signal` | Class | Channels | Quiet hours | Counted | Family and period |
|---|---|---|---|---|---|---|
| Approval digest | `AGENT_DECLARED`, `APPROVALS_WAITING`, severity `HIGH` | `ACTION_REQUIRED` | portal, WhatsApp | respected | yes | `APPROVAL_DIGEST`, day |
| Urgent safety (for example a skin reaction) | `AGENT_DECLARED`, `SAFETY_CONCERN`, category `SAFETY` | `FLOOR` | portal, WhatsApp | ignored | no | `SAFETY`, event |
| Slipped publish | `AGENT_DECLARED`, `EXECUTION_SLIPPED`, severity `MEDIUM` | `AT_RISK` | portal, WhatsApp | respected | yes | `EXECUTION_SLIP`, artifact |
| Connection repair or scope upgrade | `AGENT_DECLARED`, `CONNECTION_ACTION`, severity `HIGH` | `ACTION_REQUIRED` | portal, WhatsApp | respected | yes | `CONNECTION`, connection id |
| Weekly summary | `AGENT_DECLARED`, `WEEKLY_NOTE`, severity `INFO` | `INFORMATION` | portal | n/a | no | `WEEKLY_NOTE`, week |
| Nudge | `AGENT_DECLARED`, `NUDGE`, severity `MEDIUM` | `AT_RISK` | portal, WhatsApp | respected | yes | `NUDGE`, topic and week |

The classification column is **the policy's output**, shown here so the builder can test it. It is never supplied by the producer.
An unknown signal is refused (policy contract section 3).

## 5. What Is New

| # | Item | Description |
|---|---|---|
| N1 | `POST /internal/v1/alerts/declare` (signed workload call, PR to BP) | PR declares an `AGENT_DECLARED` event; BP calls `AlertPolicyService.RaiseAsync`. First task: check `ConversationRuntimeEventIngestion` and the existing agent-declared path; if one exists, reuse it and drop this route (GN-R001) |
| N2 | `ApprovalDigestBuilder` (BP) | Builds the single day's digest body from the PROPOSED artifacts of a relationship (count, minutes estimate, plain list); updates the existing digest instead of raising another |
| N3 | Plain-language body builder | Body and actions follow the house voice (TB-11): one clear next step; actions are `review_all`, and per-item deep links to the artifact view of pack F. `approve_routine` is **not** offered until REQ-10 is decided |
| N4 | Locale resolution | Owner's language from the relationship profile; fallback English; WhatsApp body must match an approved template when outside the service window |
| N5 | Delivery events | `alert.delivered`, `alert.read`, `alert.failed` appended to the timeline; WhatsApp failure falls back to the portal (already the policy's `PORTAL_ONLY_*` decisions) |

## 6. Wire Contract (N1)

```json
POST /internal/v1/alerts/declare
{ "schemaVersion": "1.0.0", "tenantId": "…", "relationshipId": "…",
  "source": "AGENT_DECLARED", "signal": "APPROVALS_WAITING", "severity": "HIGH",
  "period": "2026-12-10", "category": "APPROVALS", "destinationSurface": "ALERTS",
  "destinationSubjectId": null, "context": { "waitingCount": 8, "estimatedMinutes": 3 } }
```

Response: `{ "alertId": "…", "class": "ACTION_REQUIRED", "channels": ["portal","whatsapp"], "whatsappDecision": "SEND",
"deduplicated": false }`. `class`, `channels` and `whatsappDecision` are the policy's answer; the request carries no class or channel
field, and a request that includes one is rejected (400, `ALERT_CLASS_NOT_ALLOWED`). Idempotent by the policy's `DedupKey`.

## 7. States

An alert is `RAISED → DELIVERED (portal, and WhatsApp where allowed) → READ | SNOOZED | ESCALATED → CLOSED`, as the existing alert
tables record it; this pack adds no state. A digest that is updated keeps one `alertId` and one primary message.

## 8. Classes And Files

| Class | File | Change |
|---|---|---|
| `AlertPolicy`, `AlertPolicyService` | `src/business-platform/Services/Alerts/` | **Unchanged** except new known signals added to the classification table |
| `AlertDeclareController` | `src/business-platform/Controllers/` (new, if N1 is needed) | N1; signed workload policy; maps to `AlertEvent` |
| `ApprovalDigestBuilder` | `src/business-platform/Services/Alerts/` (new) | N2 |
| `AlertBodyComposer` | same (new) | N3, N4 |
| `OwnerNotificationClient` | `src/professional-runtime/clients/owner_notifications.py` (new) | PR side of N1 |
| `NotificationDeclarer` | `src/professional-runtime/` (new) | Maps timeline and event triggers to the declarations in section 4 |

## 8a. Operator Alerts Are Not Owner Notifications

Scan events (a blocked or quarantined generated asset, and above all the reportable class of ADR-061) are **operator alerts**: they
go to the designated officer and the Founder operations area through the `OPERATIONS` class of the alert policy (page at once,
operator page only, never a customer channel). They must **never** reach the owner's digest or WhatsApp except the plain sentence
"This request could not be completed and the account is under review" that counsel's interim default allows. The operator
alert path (the operations page and acknowledgement) is the existing one; this pack adds no new route for it.

## 9. Identity, Privacy And Consent

Signed workload calls only. The body never contains a token or a vault path. WhatsApp respects consent, STOP, the proactive gate, mute
and the allowance exactly as `WhatsAppDecisions` records; this pack adds no bypass. Customer contact details are minimised
(C-063): the digest lists artifact titles and counts, not a customer's message text unless the owner opens the item.

## 10. Errors

| Code | Meaning |
|---|---|
| `ALERT_CLASS_NOT_ALLOWED` | The request tried to name a class or channel |
| `ALERT_SOURCE_UNKNOWN` | Source or signal not in the policy table |
| `owner_hours` | Held to quiet-hours end (policy decision `PORTAL_ONLY_QUIET_HOURS` for WhatsApp; the portal still receives it) |
| `channel_failed` | WhatsApp could not send; portal delivery stands |
| `too_many` | Allowance exhausted: portal only (`PORTAL_ONLY_ALLOWANCE_EXHAUSTED`) |

## 11. Requirements And Tests

| ID | Requirement | Test and where |
|---|---|---|
| GN-R001 | A declared event is classified by the policy for each row of section 4; the request cannot choose class or channel | `tests/business-platform.Tests/AlertPolicyTests.cs` extended, .NET Docker runner |
| GN-R002 | A request containing a class or channel is rejected with `ALERT_CLASS_NOT_ALLOWED` | controller test, Docker |
| GN-R003 | Eight waiting approvals produce one primary message per day for the relationship; a ninth updates the same alert | `ApprovalDigestBuilder` test, Docker |
| GN-R004 | `SAFETY` is `FLOOR`, bypasses quiet hours, is uncounted and cannot be muted | existing policy tests stay green; one new row |
| GN-R005 | An `ACTION_REQUIRED` digest at 23:30 India time reaches the portal and is held for WhatsApp (`PORTAL_ONLY_QUIET_HOURS`) | policy test |
| GN-R006 | WhatsApp is not sent without consent, with STOP, with the gate closed, when muted or when the allowance is exhausted; the portal always receives it | existing WhatsApp decision tests extended |
| GN-R007 | The body is composed in the owner's language when known and falls back to English; the text offers one clear next step and no `approve_routine` action | composer test with fixtures (Marathi, Hindi, English), Docker |
| GN-R008 | The digest names counts and titles only; no customer message text or contact detail | composer test |
| GN-R009 | Delivery failure on WhatsApp leaves the portal delivery and appends `alert.failed` | worker test with a failing sender, Docker |
| GN-R010 | The same declaration twice (same dedup key) returns the same alert (`deduplicated: true`) | service test, Docker |
| GN-R011 | PR declares `EXECUTION_SLIPPED` after a scheduler slip and `CONNECTION_ACTION` after a connection event, once each (packs K and H) | PR test with a fake BP client, Docker |
| GN-R012 | An unknown signal is refused (`ALERT_SOURCE_UNKNOWN`), never guessed | policy test |

## 12. Conformance Cases Carried Unchanged, And The Decisions

Level 3 case 13 (eight approvals pending: one digest, not eight messages) is GN-R003. Case 14 (an urgent complaint at 22:30 is
delivered despite owner hours because it is urgent) is GN-R004, **with the times changed to the policy's quiet hours** (decision 12.1).

**Decided since this pack was written** ([dma-mesh-decision-record.md](dma-mesh-decision-record.md)): 12.1 is FD-6 (quiet hours stay 23:00 to 06:00 India time); 12.2 is FD-7 (the digest counts as a normal alert and goes on WhatsApp only on days with a waiting item; the 30 a month does not change); 12.3 is FD-8 (the weekly note stays in the portal and is appended to the digest on digest days); 12.4 is FD-9 (language from the profiling conversation; digest, urgent and repair templates in English, Hindi and Marathi submitted for approval, a Founder action). 12.5 stays with the Founder.

| # | Decision | Owner |
|---|---|---|
| 12.1 | Quiet hours stay 23:00 to 06:00 India time, with owner hours as a later optional preference | Founder |
| 12.2 | Whether the daily approval digest counts against the 30 a month | Founder, Business Architect |
| 12.3 | Whether the weekly note may use WhatsApp (needs `INFORMATION` channel change) | Founder |
| 12.4 | Language source and template approval per language for WhatsApp | Business Architect, Founder |
| 12.5 | The policy contract itself is "proposed" for Founder confirmation of wording and timings; this pack follows it as written | Founder |

Stop and raise a blocker if any design lets a producer choose a class or channel, bypasses consent, STOP, the gate or mute, or
puts personal content in a digest.

## 13. Rollout And Rollback

N1 ships behind the existing proactive WhatsApp gate (off by default) and a flag `dma_agent_declared_alerts_enabled`, off by default. Stage 1
on Demo with sandbox recipients only. Rollback: flag off; the existing alert sources are unaffected.

## 14. Done Oracle

Pack N is built when GN-R001 to GN-R012 pass in Docker at the recorded head, the existing alert and WhatsApp decision tests are
unchanged, no producer can choose a class or channel, and a Demo replay with sandbox recipients shows one digest for eight
approvals. Nothing is deployed without a separate Founder start.
