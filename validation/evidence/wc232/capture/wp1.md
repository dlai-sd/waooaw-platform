# WC-232 WP1 contract capture (S01 shell, S02 renderer, S13 rights, S15 base)

## Consumed endpoints (read from source, not inferred)

| Endpoint | Source read | Identity / authority | Idempotency | Codes relied on |
| --- | --- | --- | --- | --- |
| `POST /api/v1/employment/relationships/{id}/conversation/contributions` (ChannelNeutralConversationController.SubmitContributionAsync) | controller lines 389-580; generated `TextConversationContributionRequestV1` / `ReviewedVoice...` | customer bearer, participant of the relationship (404 `not_accessible` otherwise) | required UUID `Idempotency-Key` header (400 otherwise); replay returns 200, first accept 202 `{operationId}` | 423 `stop_active`; 409 `context_stale`; 409 `CONVERSATION_SKILL_SELECTION_REQUIRED` (raw code, via ContextProblem default); 409 `idempotency_conflict`; 404 `not_accessible`; 400 `invalid_request`; 503 `constitutional_governance_unavailable` / `VOICE_UNAVAILABLE` |
| `POST /api/conversations/{id}/contributions` (NEW web route, this package) | files created | same-origin check, session token | forwards header; rejects non-UUID | relays upstream status and code unchanged |
| `PUT /api/identity/workspace-layout` (existing) | route.ts | same-origin, session | none | 400 outside 35-75, 401, 403; used only for conversation width percent |
| `POST /api/emergency-stop` (existing) | route.ts; used through existing `EmergencyStop` component | session | none | relationship stop; component unchanged |
| delegated-autonomy, evidence-export, customer-data-requests, billing, learning-corrections web routes (existing) | route files | session | n/a | reached by link only; not called by WP1 code |

Request body fields: `schemaVersion "1.0"`, `contributionKind TEXT|REVIEWED_VOICE`, exactly one of `text` / `acceptedVoiceContributionReference` (UUID), optional `contextHint {contextKey, subjectReference}`, `contextVersion`, `expectedSourceVersion`, `payloadDigest` (64 lowercase hex).
No `skillId`, `locale` or `relationshipId` body field exists: the skill is a server-resolved mandate pin; text locale is `und` server-side; the relationship is in the path. The web proxy rejects any extra field (so a skill can never be sent).

## Gaps (reported, not worked around)

1. **Envelope `subject {subjectId, subjectVersion}`**: the route has no subject field. WP1 maps `subjectId` to `contextHint.subjectReference` (needs an envelope `contextKey`, otherwise no hint is sent) and `subjectVersion` to `expectedSourceVersion`. Whether the server treats these as the subject for a given context is not verified.
2. **Envelope `locale`** is carried for the client and other channels but is not accepted by the route for TEXT; not sent.
3. **`payloadDigest`**: the server only validates the format (64 hex). WP1 sends SHA-256 hex of the text (or voice reference). No server-side verification of content was found; semantics unverified.
4. **Error code spellings**: the controller maps codes (`stop_active`, `context_stale`, ...) while the raw `CONVERSATION_SKILL_SELECTION_REQUIRED` passes through unmapped. The client accepts both the mapped and raw spellings.
5. **Learning export / selective erasure**: backend routes `GET .../learning-ledger/export` and `POST .../learning-ledger/lessons/{id}/erasure` exist behind `Ledger:OwnerEvidence:Enabled`; the web has only the `learning-corrections` read proxy. The rights dock links to the existing corrections page and reports the right as `UNKNOWN_INTERIM`. No export/erasure web route was added (outside WP1 ownership; ask lead).
6. **Per-right availability from the server** (flags, stop state, strong-auth) is not exposed to the browser; rights default to AVAILABLE for routes that exist and the stop reflects `isStopped(relationship.state)` only.
7. **Delegated autonomy, evidence export, data requests destinations** link to existing pages (`/relationships/{id}`, `/billing`, `/settings`) without deep-link anchors (none verified to exist).
8. **Locale copy**: only English experience chrome is authored; other locales fall back with `translated:false`. M07-A05 (all eleven locales) NOT covered.
9. **DiMaP identity**: `publicIdentity()` returns the disclosed `displayName`; I could not verify the seeded disclosure data actually reads "DiMaP (Digital Marketing Professional)".
10. **Selection / pin / point-to-outcome / reason-for-suggestion (BP03-01..07, M01-03/04)**: the shell hosts outcomes but WP1 has no selection state or suggestion model to drive; left to the packages that supply outcomes.

## Mount (flag defaults OFF)

Server flag `WC232_EXPERIENCE_ENABLED === "true"` (same runtime-env pattern as `WC120_CONVERSATION_ENABLED`; no `NEXT_PUBLIC_` flag pattern exists besides origin/environment). The relationship page body is unchanged; only the default export wraps it in `RelationshipShell` when on. In that mode the application layout's persistent conversation dock is the conversation; the page is the outcome; the rights dock is added.

## Existing files edited

- `web/app/(application)/relationships/[relationshipId]/page.tsx` (extracted body into `RelationshipPageContent`, new flagged default export, 3 imports, 1 header line).
No edit to AppShell.tsx, PanelSlots.tsx or `(application)/layout.tsx`.
