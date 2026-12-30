# WC-232 closure batch A: Business Platform and web envelope

## 1. J05-02 / J05-03 contextual subject version and enforcement: RESOLVED-PARTLY

Change (reuse of existing lookups, no new store or endpoint):
- `ChannelNeutralConversationController.VerifySubjectAsync` runs after the context-version check and before skill resolution,
  evidence or dispatch. It acts only when `contextHint.subjectReference` is a GUID and `expectedSourceVersion` is present:
  - the relationship itself: version must equal `contextVersion`, else 409 `context_stale`;
  - an artifact of this relationship (`RealWorkArtifactService.Get`, relationship scoped): version must equal `Version` and the
    artifact must not be `SUPERSEDED`, else 409 `context_stale`;
  - a profile observation (`ConversationContextProfileService.IsCurrentObservationVersionAsync`): must be `Current` with the same
    `SourceVersion`, else 409; unknown or foreign to the relationship gives 404 `not_accessible`.
- The verified subject (`VerifiedSubjectV1`, new optional `Subject` on `SendConversationMessageRequestV1`) is written by
  `ConversationService.SendAsync` into the message's existing `InteractionContextJson` (`SubjectType`, `SubjectReference` and a
  `SUBJECT_<type>` entry in `SourceVersions`).
- Owner decision side unchanged: `RealWorkDecisionService.ApproveAsync/ConfirmScopeAsync` call `BindExactVersion`
  (artifact id plus digest, relationship scoped; `RealWorkDecisionService.cs:428-441`), refuse a non-PROPOSED/LOCKED (superseded)
  version, and record `artifactVersion` in the evidence (`:142`).
Tests: `ChannelNeutralConversationControllerTests` (matching records subject; stale 409; foreign 404; unknown 404; absent and
non-server-held subject unchanged) and `RealWorkTests.ADecisionBindsTheExactVersionAndRefusesASupersededOrForeignOne`.

DEMONSTRATED limitation (why PARTLY): subjects that are not server-held GUIDs (induction tile `pieceId`, acquisition `dimId`) carry
the manifest `outputId` as their version (`web/lib/experience/induction/tiles.ts:97`, `acquisition/profile.ts:85`). The server holds
no authoritative version record for declaration pieces, so these pass through unverified and are not recorded as a verified subject.
Recommended disposition: accept for WC-232 (they are declaration references, not stateful items); if verification is wanted, the
owner of the manifest must expose a read of the admitted output version per relationship (a later work contract, not a redesign).
Also: a reference without `expectedSourceVersion` is treated as unversioned (unchanged behaviour). `web/lib/experience/envelope.ts`
body mapping needed no change.

## 2. M07-A08-01 contribution locale: RESOLVED

The published OpenAPI body is untouched. The web envelope sends `X-Customer-Locale: <lang>-IN` (`localeHeader`, supported list from
`web/lib/preferences.ts`; no header when unsupported); the proxy route forwards it only if it is a supported language-region tag.
The controller reads it (`RequestedLocale`, supported set of the eleven `-IN` tags) and passes it to `SendAsync` instead of `"und"`
(default `"und"` when absent or invalid; reviewed voice keeps its accepted locale). Reaches the professional through the content
block `Language` (`ConversationService.cs` content serialisation) and `ExtractLocale` / `request.Locale` to the execution gateway.
Tests: `ContributionCarriesTheSelectedLocaleToTheMessageAndTheDispatch` (stored content block language and gateway `StartAsync`
locale, for supported, unsupported and absent), `shared.test.ts` (header sent / omitted), `route.test.ts` (forwarded / dropped).
No existing customer-locale header existed; the `waooaw-locale` cookie is web-only.

## 3. M06-A07-02 contextual WhatsApp fallback link: RESOLVED-PARTLY

`WorkbenchWhatsAppResponder.RenderProgressAsync` now issues the handoff with `contextRef = "plan"` when the projection has a current
plan (the progress message reports it), which the web handoff entry already opens (`HandoffEntry.planFocus`); with no plan it stays
`null`. Tests: `RenderProgress_WithACurrentPlan_IssuesAHandoffThatOpensThePlan`, `RenderProgress_WithoutACurrentPlan_...NoContextRef`.
Limitation: the web only understands `plan` and `plan:<item guid>`; milestone ids are not GUIDs
(`WorkbenchMilestone.MilestoneId` string), so the link opens the plan, not one item. Pending decisions/artifacts have no web
handoff context form. Recommended disposition: accept; a per-item link needs the web handoff entry to accept further context forms.

## Test results
`dotnet test` filter Conversation|Wc232|Workbench|RealWorkTests: 2430 passed, 0 failed. Jest: shared.test.ts and
app/api/conversations: 50 passed.
