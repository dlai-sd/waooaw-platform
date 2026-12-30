# WC-232 WP3 part A contract capture (S05 web intent-first send, S06 mature composer)

## Consumed (read from source)

| Endpoint | Source read | Used for | Notes |
| --- | --- | --- | --- |
| `POST /api/conversations/{id}/contributions` (WP1 web route) via `submitContribution()` | `web/lib/experience/envelope.ts`, route.ts; controller `SubmitContributionAsync` 389-580 | the one send path of the new composer | Body has no skill or model. 202 first accept, 200 replay with same `Idempotency-Key`. 409 `CONVERSATION_CONTEXT_STALE`, 409 `CONVERSATION_SKILL_SELECTION_REQUIRED`, 423 `CONVERSATION_STOPPED`, 404, 400, 401, 5xx all classified by WP1. Server resolves the skill (`ResolveChannelSkillAsync`). |
| `POST /api/voice/{id}` and `GET ...?resource=transcript` (existing reviewed route) via unchanged `VoiceMic` | `route.ts`, `VoiceMic.tsx` | microphone | Dictation: the transcript lands in the box for the owner to edit; the text is then sent as TEXT. Nothing is sent by voice itself, so reviewed transcription before send holds. Languages en, hi, mr only. |
| `POST /api/conversations/{id}` `{action:'cancel', executionId, idempotencyKey}` (existing legacy route) | `ConversationExperience.cancel` | cancel an open request | `operationId` of a contribution is the execution id (or message id when none), so it is passed as `executionId`. If the server does not accept it, the failure is shown (`cancelFailed`). |
| `window` event `waooaw:conversation-activity` | `web/lib/conversation-events.ts` | "there is an update" cue only | Carries `sent`/`done` with no outcome, so it never shows completion. |

The legacy `skillId` route and `ConversationExperience` are untouched and stay the safety path (flag default off).

## Gaps (reported, not worked around)

1. **Context version source.** The route needs `contextVersion`; the only source is `GET .../conversation/contexts` and the stale 409 body carries no fresh version. The web has no proxy for it. The composer takes an injected `contextSource` (required prop). **Lead must supply it** (a small same-origin proxy for `GET /api/v1/employment/relationships/{id}/conversation/contexts`, or a provider already holding the version). Without it no intent-first send is possible and the composer reports a retryable "latest details could not be confirmed".
2. **Operation read proxy.** `GET .../conversation/operations/{operationId}` and `messages/{id}/states` exist in the BP but have no web proxy. The composer therefore takes `processingState` as a prop (the latest contribution message's canonical `processingState` from the timeline/stream the dock already reads). With no state it says only "received, nothing is complete". Not verified against a live stream here.
3. **Pointed subject is not consumed server-side.** `SubmitContributionAsync` reads `ContextHint`/`ExpectedSourceVersion` only for validation (non-empty); it does not use `SubjectReference` for routing or binding. The web sends the pointed subject and its version; M04-A01-01, J05-02/J05-03 and COMP-12 are proven on the client only. Server binding of the subject to the proposal is NOT demonstrated.
4. **Attachments.** No owner-facing attachment/upload route is admitted (only voice audio and the WhatsApp channel route exist), and the envelope has no attachment field. `admittedAttachmentTypes` defaults to `[]`: the paperclip explains the limitation and reads/sends nothing. The "admitted" path (type check, processing, failed-quarantine message) is implemented behind an injected `uploader` but no real uploader exists. COMP-07 ("supported attachments have affordance") is therefore only satisfied as "none supported, said so"; not claimed as delivered.
5. **Voice admission.** There is no per-relationship flag exposed to the browser; `voiceAdmitted` defaults to true and `VoiceMic` shows the route's own problem title when the route refuses. M02-A09-02 covered by the unsupported-language and the explicit `voiceAdmitted=false` path.
6. **Locale.** Composer copy is English only; other locales fall back with no translation (same gap as WP1).
7. **Held capability (R01-I05-01-a), governed routing evidence (R01-I01-02-b), replay across channels (R01-I04-01/02), non-anchor multi-skill planning (EA-1 G1/G2)** are server behaviours; the web only avoids sending a skill and shows the server's refusal. Not provable in web tests.

## Mount (lead)

`import { Composer } from '@/components/experience/composer/Composer'` (also exported types `ComposerProps`). Props: `relationshipId`, `contextSource` (required), `subject` (`PointedSubject | null`), `onClearSubject`, `locale`, `voiceLanguage`, `voiceAdmitted`, `stopped`, `processingState`, `admittedAttachmentTypes`, `uploader`, `onSubmitted`. Logic and copy: `@/lib/experience/composer/composer-logic` (`sendIntent`, `operationLine`, ...) and `composer-copy`. It shares the draft key `waooaw:conversation:{id}:draft` with the legacy composer, so a draft carries over when the flag flips. It reuses existing CSS classes (`conversation-composer`, `composer-commands`, `send-command`, `mic-command`, `composer-notice`); `composer-chip` and `composer-operation` have no style yet (optional).

The Composer replaces the legacy composer only inside the flagged shell (`WC232_EXPERIENCE_ENABLED`); the legacy `ConversationExperience` also renders the timeline/stream, which this component does not, so the lead should keep the dock for the timeline and feed `processingState` from it, or render the new composer in place of its form only under the flag. No existing file was edited.

## Existing shared modules changed

None.
