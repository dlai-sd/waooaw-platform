# WC-232 S11 gap resolution: does a standing-event outcome reach the owner through an existing governed channel?

Disposition: **PARTIAL** (in-app governed alert now reaches the owner and is shown on the briefing; WhatsApp push and a no-action/conclusion notice remain; neither is a fundamental limitation of a missing web endpoint). Nothing was run (no Docker, no tests): code and tests are written only.

## What exists (file:line)
- `Services/Autonomous/AutonomousEventDispatcher.cs`: persists the dispatch state only (Completed/NoAction/Refused). The only owner notice it can raise is the safety-ceiling nudge (`AlertAutonomousOwnerNotice.cs:20-55`, line 198 of the dispatcher). That is not an outcome notice.
- `Controllers/RealWorkIngestController.cs` (ARTIFACT_PROPOSAL case): the product of a standing turn is an artifact carrying `OriginDispatchId`, accepted only after `IStandingEffectGate.EvaluateAsync` returns Allowed. `ArtifactView.OriginDispatchId` is now exposed (`RealWorkArtifactService.cs:52`).
- `Services/Alerts/ApprovalDigestBuilder.cs:38-55`: `ArtifactApprovalDigestSource` already lists every PROPOSED artifact of the relationship (autonomous ones included) as "waiting for your approval", with customer-message titles redacted (C-063).
- `Services/Alerts/AgentDeclaredAlertService.cs:297-345` and `OwnerAlertDeclarer.cs:30-75`: the one declare path (`IOwnerAlertDeclarer`) applies `AlertPolicy` (class, mute, WhatsApp consent/quiet rules), folds by `period`, and builds the APPROVALS_WAITING body from BP's own records. Already used by the Inbox hand-over notifier (`Inbox/InboxPorts.cs:54`).
- `Controllers/AlertControlsController.cs:33-60, 186-208`: GET `api/v1/alert-controls/alerts?relationshipId=` returns `category`, `readState`, `destination{surface, subjectId}`; web proxy `web/app/api/alert-controls/[[...path]]` + `lib/oversight-proxy.ts:20-25,55-60` already allow it and forward `relationshipId`, `includeSnoozed`, `limit`.
- `Services/ConversationOutboundContributionService.cs:25-45, 381`: stores `ContextKey` as `SkillId`, system-authored; it has no dispatch/artifact field, so an outbound contribution cannot be tied to a standing event without a schema change.
- `Services/WhatsAppOutbox*.cs`: a delivery queue for WhatsApp contributions; reached by the alert policy's WhatsApp decision (`AgentDeclaredAlertService.cs:325-335`), not called by the dispatcher.
- Professional Runtime: `standing_event_turns.py` raises no alert; `owner_notifications.py` declares only EXECUTION_SLIPPED and CONNECTION_ACTION; no producer of APPROVALS_WAITING for a standing finding existed.

## Reuse verdict
| Capability | Verdict |
|---|---|
| Alert store, policy (mute/consent/fold), inbox read route, web proxy | REUSE as is |
| Approvals-waiting digest body (reads PROPOSED artifacts) | REUSE as is |
| `IOwnerAlertDeclarer` declare path | REUSE; one new caller |
| Outbound contribution / WhatsApp outbox | NOT reusable for this: no origin linkage (needs schema change); reached through the alert policy's WhatsApp decision instead |
| Workbench projection | Not needed: the briefing already reads the artifact projection |
| Web alert reader | ADAPT presentation (new `notices.ts`) |

## Implemented (minimal compatible integration)
- BP `RealWorkIngestController`: after an Allowed standing proposal is stored as PROPOSED, calls the existing `IOwnerAlertDeclarer.DeclareAsync(ApprovalsWaiting, period "standing:{dispatch:N}", subject artifactId)`. Authority is already re-checked in the same call; policy applies mute/consent at declare time; fail-soft (declarer swallows and logs); a refused, revoked or non-standing proposal raises nothing. No new store, engine, policy or route.
- Web: `lib/experience/proactive/notices.ts` (defensive parse of the existing inbox), `artifacts.ts` (joins alert to the artifact's dispatch by `subjectId`, any version), `model.ts`/`copy.ts`/`ProactiveBriefing.tsx` (per-finding "Told to you in your alerts (read / not yet read)" or "No alert was recorded"), `ExperienceOutcome.tsx` (fetches the existing same-origin alerts route). Unreadable inbox: no claim made, the old "not notified automatically" line stays.
- Tests (written, not run): `RealWorkControllerTests.AStandingFindingRaisesTheExistingApprovalsWaitingAlertOnlyAfterTheAuthorityRecheck`; `web/components/experience/proactive-notices.test.tsx`.

## Residual limits (demonstrated, for the lead)
1. **WhatsApp/out-of-app push of a standing finding**: only what `AlertPolicy` decides for APPROVALS_WAITING (consent, quiet hours, budget) applies; the briefing shows the in-app alert state only, not a WhatsApp delivery state. Evidence: `ApprovalDigestBuilder` does not carry channel state, and `CustomerAlertV1` has no delivery field (`web/lib/api/generated/models/CustomerAlertV1.ts`). Impact: owner sees "alerted" but not whether a WhatsApp message went out. Resolution: add an optional read-only `whatsAppDecision` to the alert response (BP projection), then render it; not WC-232 presentation scope.
2. **No-action / "I checked and found nothing material" conclusion**: the dispatcher keeps only the dispatch state, so there is nothing to notify or show (`AutonomousEventDispatcher.cs:309-360`). Impact: by design the briefing shows nothing for a no-action turn, which matches the "no raw log" rule; a customer cannot see that the professional looked. Resolution: if wanted, a later WC persists the conclusion; do not fabricate it.
3. A mute by the customer suppresses the alert; the briefing then says "No alert was recorded (may be muted, or not yet raised)" and does not distinguish the two; it never claims delivery.
4. Findings raised before this change have no alert; they show "No alert was recorded".
5. DI: relies on `IOwnerAlertDeclarer` being registered (it is, via `Wc219ARegistration`/`Wc218I*Registration` `TryAddSingleton`); absent, the ingest behaves exactly as before.
