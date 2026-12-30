# WC-232 WP4 contract capture (S09 campaign, calendar, media; S10 feedback, approval, scope, receipts)

## Consumed endpoints (read from source)

| Endpoint | Source read | Identity / authority | Idempotency | Relied on |
| --- | --- | --- | --- | --- |
| `GET /api/relationships/{id}/operation/calendar?from&to` (existing web proxy, `operation-proxy.ts` allow-list) -> `GET .../agent-operation/calendar` | `AgentOperationController`, `agent-operation.ts` `CalendarView`, `ItemView` | customer session, relationship participant | n/a (read) | `entries[]` (`kind`, `state`, `startDate`, `platformId`, `sourceRef`, `body`, `payload`) |
| `GET /api/relationships/{id}/real-work` (existing web route) -> BP `real-work/artifacts`, `timeline`, `outcomes` | `RealWorkController.cs`, `real-work/route.ts`, `real-work-types.ts` | participant; any miss answers 404 `EMPLOYMENT_NOT_ACCESSIBLE` (foreign relationship is denied, ADD-13) | n/a | artifact `version`, `digest`, `status`, `limitations`, `content`, `supersedesArtifactId`; `decisions {approval, scopeConfirmation, executable, blockedReason}`; `commandContext`; timeline `events[]` (`artifactDigest`, `evidenceRefs`, `providerReference`, `state`) |
| `POST /api/relationships/{id}/real-work` (existing, reused via exported `decide`) -> `POST .../workspace/employment/commands` | `real-work/route.ts` | participant; 403 means strong sign-in | required UUID `Idempotency-Key`, new key per click, button disabled while busy | two closed kinds `ACCEPT_ARTIFACT_VERSION`, `CONFIRM_SCOPE_BOUNDARY`; the body quotes artifact id, digest and `commandContext`; the acknowledgement text is fixed server-side in the proxy, never taken from the user |
| `POST /api/conversations/{id}/contributions` (WP1 route, via `submitContribution`) | WP1 capture | see wp1.md | required UUID key; 202 accepted, 200 replay | feedback; codes `context_stale`, `stop_active`, `not_accessible` |

`GET .../operation/items/{id}/versions` exists in the allow-list but is not consumed: prior artifact versions come from the real-work list (`supersedesArtifactId`).

## Behaviour grounded in source

- Decision state: `RealWorkDecisionService.Check` returns `blockedReason` `APPROVAL_MISSING`, `SCOPE_CONFIRMATION_MISSING`, `APPROVAL_EXPIRED`, `SCOPE_CONFIRMATION_EXPIRED` (only when `SkillEngine:ApprovalExpiryEnabled`), `SCOPE_CONFIRMATION_STALE`, `DIGEST_MISMATCH`, `ARTIFACT_*`. An expired approval is evaluated, not stored; status reads back `PROPOSED`. The scope confirmation counts only if recorded after the current approval, so a new version (new artifact id, new digest) has no approval or scope: a revision invalidates the stale approval (R06-02, AR-06-01).
- Expiry window hours are not in any owner-facing response, so the web names the expiry state from `blockedReason` and does not compute or show an expiry time (ADD-12 partly: see gaps).
- `DecisionView.Scope {platform, accountId, windowStart, windowEnd}` is serialised by the server but is not in the web `DecisionView` type; it is read defensively through `scopeBindingOf`. The web `decide` proxy sends no scope binding, so whether the server fills it for a command from the web is unverified.

## Gaps (reported, not worked around)

1. **Owner-facing asset bytes (EA-1 API07)**: the only media route is `PublicationMediaController` (anonymous provider token). No authorised, digest-bound owner read exists, so media shows "Preview unavailable" with the asset reference and AI provenance; no URL is built. ADD-13 (foreign asset access denied) is therefore satisfied by absence of any asset route in the web; a positive allow/deny test of an asset read cannot exist until the route does. M04-A04-01 (preview resolves authorised asset) and M04-A04-02 (expired asset shows expiry) are NOT covered; M04-A04-03 and failed retrieval (-04) are covered as unavailable only. BP04-10-a (actual media shown for review) is NOT covered; BP04-10-b (caption) is covered from the calendar item `body`.
2. **No revision-request command exists** in the real-work or employment command set (only the two closed decision kinds). Feedback is routed as a conversation contribution bound to artifact id, version and digest (subject, `expectedSourceVersion`, text header). Whether the server turns it into a new artifact version is a skill/runtime behaviour not verifiable from the web; "pending" is client state (localStorage, keyed by relationship and artifact and compared with the digest, so it stops showing once a newer artifact version appears). M04-A06-01 (persists) is only as durable as the conversation record. `contextKey` is not sent (no registered key known), so the context hint is omitted.
3. **Calendar to artifact link**: no field is documented that joins a calendar item to its real-work artifact. `artifactFor` matches `item.sourceRef`, `payload.artifactId` or `payload.proposalId` to `artifactId` and otherwise shows "no locked version yet". Unverified against seeded data. M04-A02-01/02 (shared work id and current version) therefore depend on that reference.
4. **Brief direction (theme, palette, narrative, tone, objective)**: no schema for a `CAMPAIGN_BRIEF` payload was found; fields are read from likely keys and shown "Not set in the brief" when absent.
5. **Scope timing, channel, account** are shown only when the decision record carries `scope`; before confirming, only the post channel is shown. M04-A09-03/04 depend on the server populating `scope`.
6. **Compare versions** differs summary, limitations, authority and top-level `content` keys; it is not a rich visual diff.
7. **M03-A12 (payment does not approve plan/publication)**: no payment code path is touched; the decision panel states approving does not publish and no payment input exists. No positive test beyond that.
8. English copy only (as WP1); other locales fall back with `translated:false` available from `creativeCopy`.
9. Idempotent duplicate command (M04-A10-02), stale command (-01), revoked/foreign actor (-03/-04) are server behaviours: the web sends a fresh key per click, disables the button while busy, and relays `failed`; not tested end to end here.

## Mount

`import { CreativeWorkspace } from '@/components/experience/creative/CreativeWorkspace'` and render
`<CreativeWorkspace relationshipId={id} locale={locale} stopped={isStopped(state)} />` in the `RelationshipShell` `outcome` slot. It is self-loading (calendar plus real-work). Also exported: `CampaignBrief`, `CalendarProjection` (all from the same file), `ArtifactView`, `MediaPanel` (`ArtifactView.tsx`), `DecisionPanel`, `ExecutionPanel` (`DecisionPanel.tsx`), `FeedbackForm`. The model is in `web/lib/experience/creative/{model,feedback,copy}.ts`.

No existing file was edited. No BP or web-proxy change was needed.
