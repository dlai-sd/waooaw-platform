# WC-232 WP3 part B: S14 governed WhatsApp context, media and handoff (capture)

Written, not run. Synthetic provider only; no live message or provider call. D15: the adapter renders and calls back; it runs no professional work.

## Contracts relied on (read from source)

| Route / unit | Method, path | Identity / authority | Idempotency | Codes relied on |
|---|---|---|---|---|
| Prepare handoff | POST `api/v1/employment/relationships/{id}/conversation/handoffs` (`HandoffPrepareRequestV1`: source/target channel, currentSequence, contextVersion, payloadDigest) | `[Authorize]`, membership route, identity participant must equal caller, source channel must equal caller channel | `Idempotency-Key` header, correlation header | 201 receipt (`HandoffReceiptV1`), 400 invalid, 409 `CONVERSATION_CONTEXT_STALE`, 409 `CONVERSATION_HANDOFF_CONFLICT`, 423 `CONVERSATION_STOPPED`, 403 `CONVERSATION_AUTHORITY_DENIED` |
| Activate | POST `.../handoffs/{handoffId}/activate` | Fresh `authentication_reference` must match claim (fixed-time compare) | `Idempotency-Key` | 200, 403 `CONVERSATION_ASSURANCE_REQUIRED`, 404 `CONVERSATION_NOT_ACCESSIBLE`, 409 conflict |
| Revert | POST `.../handoffs/{handoffId}/revert` | Authorised participant; source channel must match checkpoint | `Idempotency-Key` | 200, 404, 409, 403 |
| Message states | GET `.../messages/{messageId}/states` | membership | n/a | `ConversationMessageStatesV1` (delivery, execution, customerDecision, constitutionalEvidence) |
| Profile | GET `.../conversation/profile` | membership | n/a | `ContextProfileV1` items with server `Value`; the renderer shows values, computes none |
| WhatsApp workbench link | `WorkbenchHandoffService.UrlFor` -> `{base}/relationships/{id}?handoff={ref}` | Single-use, TTL clamped 60..3600 s, bound to tenant, relationship and issuing participant; redeemed only by that participant | single use | opaque reference, no subject, no private fact |
| Webhook | POST `api/v1/channels/whatsapp/webhook` | `X-Hub-Signature-256` | provider message id replay | missing/invalid signature -> 403/401 before any processing (`ValidateSignatureAsync` runs before `ReceiveSignatureVerifiedAsync`) |

## Register rows: satisfied by existing code (proved by a written-not-run test) vs changed

Tests: `tests/business-platform.Tests/ConversationWhatsAppFitness/Wc232S14ChannelParityTests.cs`, `web/components/experience/channels/HandoffSurface.test.tsx`.

- **Already satisfied, new proving test**: ADD-22 (opaque single-use reference, no tenant/participant/phone/private fact; see note below), P05-A02-01/-02/-04 and R05-04/M06-A01-02 (expired, wrong participant, wrong relationship, reuse all refused by the store), ADD-25 (outside the 24 h class is proactive; adapter refuses template fields with `PROACTIVE_MESSAGING_DISABLED`, so a proactive message is not sent), ADD-27 (renderer shows supplied text verbatim; no arithmetic exists in it), M06-A13-01 (fallback blocks flatten to text).
- **Already satisfied, existing tests cover**: ADD-29 (controller returns before processing on missing/invalid signature; `CeFit09WebhookIngressTests` asserts `WhatsAppWebhookException` 4xx on invalid signature; no fix needed), M06-A06/P05-A01 replay (provider-id replay, CeFit09), M06-A11/P05-A07 stop and revoked-consent fencing (`CeFit13StopResilienceTests`, outbox lease/eligibility tests), M06-A12 duplicate notification (outbox tests), M05-A11/M06-A03/M06-A09 stale context (`CeFit03ContextStalenessTests`, prepare handoff 409), M06-A10 casual reply cannot publish (renderer never offers consequential buttons; `CustomerChannelApprovalStepUpTests`), neutral and WhatsApp share `ResolveChannelSkillAsync`.
- **Changed**: (1) `WhatsAppJourneyService` SELECTION_REQUIRED reply reworded to plain business language, no "skill": "I need to know which piece of work this is about before I can continue. Open this relationship in the secure portal, pick the piece of work, then return here. Nothing has been started yet." (status `CONTEXT_SELECTION_REQUIRED` unchanged). (2) `ExperienceWhatsAppRenderer`: a block WhatsApp cannot show and that has no text fallback now yields `UnavailableLine` (once) instead of being dropped silently (M06-A07, P05-A05, ADD-28 unavailable path). (3) Web: `lib/experience/channels/{handoff,copy}.ts` and `components/experience/channels/HandoffSurface.tsx`: exact-subject decision (OPEN/STALE/SUPERSEDED/FOREIGN/SIGNED_OUT, foreign decided first), link parser that accepts only `/relationships/{id}?handoff=ref`, draft-not-carried statement (ADD-23), media client-controlled disclosure (ADD-24), plain-language refusals with authenticated recovery (M04-A11-01-b supersession explanation).

## Truthful capability posture (ADD-24, ADD-28)

- The Cloud adapter sends text and approved templates only. No Flow, no media upload/playback and no interactive list is admitted by it. Therefore media/Flow/list rows resolve to the plain-text path and a truthful unavailable line. **ADD-28 (Flow encryption, validation, replay protection, versioning) is conditional and NOT APPLICABLE: no Flow is admitted. It must be re-opened if Flow is ever admitted.** ADD-24 is carried by the web disclosure copy `mediaClientControlled`; no media is sent today.
- ADD-26 quiet time: enforced by `QuietHoursCheck` from rule-set `sendWindows` for marketing/reminder via `MessagingDispatchGate`; WhatsApp proactive sends are disabled in the adapter, so nothing proactive leaves at any hour. No new rule data. Not directly tested here (needs rule-set fixtures); existing policy tests own it.

## Gaps and honest notes (exact)

1. **No web proxy route redeems a handoff** (`web/app/api` has no handoff route; no BP route consumes `WorkbenchHandoffService.TryConsumeAsync` beyond the workbench controller, not inspected for web wiring). `HANDOFF_REDEMPTION_ROUTE_AVAILABLE = false`; the lead/page owner must wire the `/relationships/{id}?handoff=` page to supply `HandoffCurrent` from authoritative reads. Outside my ownership.
2. **ADD-22 interpretation**: the URL carries an opaque single-use, short-lived, participant-bound reference whose hash is stored. It confers no authority without the signed-in participant. If the Founder reads "no bearer secret" as "no token at all", this is a design question, not a code defect I can fix inside the adapter.
3. **Exact subject in the WhatsApp link**: `WorkbenchWhatsAppResponder` passes `contextRef = null`, so the link names the relationship, not a piece/version. Subject-exact links (M05-A11-01, R05-01, M06-A07-02, M06-A08-01, AR-09) need the caller that knows the subject to pass `contextRef`; not changed (D15, no new core). Rows are therefore PARTIAL: relationship-exact and stale/foreign refusal proven; subject-exact link depends on that wiring.
4. Draft sync (M01-02) is satisfied only as "not claimed": no draft transfer exists; the notice says so.
5. The unsupported-block line is English only; other locales fall back (`translated:false` on the web side).
6. Rows not individually proved by a new test and relying on existing behaviour (M06-A16 media delivery cost/reconciliation: no media sent, so cost evidence is vacuous; M06-A05 clarification tile/celebration and M06-A15 early hire are web-tile/commercial behaviours owned by other packages) are NOT verified here.
7. Nothing was run (no dotnet, no jest, no tsc).
