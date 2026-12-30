# WC-232 WP2 contract capture (S03 free entry, S04 hire continuity, S07 jigsaw, S08 profile and package fit)

Static work only: nothing was run (no Docker, jest or build; `web/node_modules` is absent so no type check). Code re-read by hand.

## Consumed endpoints (read from source, not inferred)

| Endpoint | Source read | Identity / authority | Idempotency | Codes relied on |
| --- | --- | --- | --- | --- |
| `POST /api/acquisition/continue` (intent `trial` = free profiling) | `web/app/api/acquisition/continue/route.ts` | session bearer; same-site | `idempotencyKey` UUIDv4 in body | 202 `{queuedAdmission{plainMessage,position}}`; 200 + `resumePath`; 401; 409 `REGISTRATION_REQUIRED`; 403/409/422 `title`; anything else is FAILED. Not called by WP2 code: `entry.ts` only reads the outcome (`readStartOutcome`), the existing component still starts it |
| `GET /api/relationships/{hireId}/trial-hire-continuity` | `bp-proj.md` §2.1; `lib/native-conversation/continuity.ts` | customer bearer, participant | idempotent GET, no-store | 200 `switchOn:false` or full body; 404 unreadable. Read through `loadContinuity` |
| `GET /api/relationships/{trialRelationshipId}/workspace/outputs` (existing) | `app/api/relationships/[relationshipId]/workspace/outputs/route.ts`, `lib/api/native-outputs.ts` | customer bearer; the BP returns not-ok unless the participant belongs to that relationship | idempotent GET, no-store | 200 `{outputs,tabs,switchOn}`; 404 (not a member, expired, erased, switch off) = piece unavailable. One read per distinct `sourceRelationshipId` |
| `GET /api/relationships/{id}/package-fit` | `bp-proj.md` §2.2; `lib/native-conversation/package-fit.ts` | customer bearer, participant | idempotent GET | five states; `limitations[HIRED_PACKAGE_IS_THE_ONE_QUOTED_AT_HIRE]` |
| `GET /api/relationships/{id}/workbench/wallet` (existing proxy) | `lib/api/workbench.ts`, generated `WorkbenchWalletV1` (`components[{componentId,label,remaining,quantity}]`) | customer bearer | idempotent GET | unreadable = no capacity shown |
| Tile / dimension selection | no new call. Same-page pointing through the existing `setPointTarget` (dock sends `pointTarget{outputId,targetId}`) plus an `onSelect` callback carrying `{subjectId, subjectVersion}` for S05 | none | n/a | context only; no `skillId` is ever produced |

Hire quote, checkout, plan confirm, trial status and hire-start (`hire-preview`, `hire-checkout`, `hire-plan`, `hire-start`, `trial-status`): REUSED UNCHANGED through the existing components; WP2 adds no call to them.

## Components and modules (all new; no existing component edited)

Edits to existing native-conversation components: **none**. `PuzzleBoard` (and with it `PuzzleSvg`, `PuzzleBox`, `motion.ts`) is mounted as it is; `ProfilePanel` is not used by the new path (see S08).

- `web/lib/experience/induction/{copy,tiles,continuity}.ts`, `web/lib/experience/acquisition/{copy,entry,profile,fit}.ts`
- `web/components/experience/induction/{InductionStage,TileList,InductionWelcome,ContinuityPanel}.tsx`, `useHireContinuity.ts`, `induction.css`
- `web/components/experience/acquisition/{FreeProfilingEntry,ProfileAuthority,PackageFitCard}.tsx`, `usePackageFit.ts`, `acquisition.css`
- tests: `lib/experience/induction/induction.test.ts`, `lib/experience/acquisition/acquisition.test.ts`, `components/experience/induction/induction.test.tsx`, `components/experience/acquisition/acquisition.test.tsx`

## Design decisions

- **S07 selection**: `selectTile(declaration, pieceId)` returns `{subject:{subjectId: pieceId, subjectVersion: outputId}, ...}`; `pointOf` feeds the existing dock; `tileEnvelopeContext(selection, contextKey?)` gives the envelope fragment. A newer declaration of the same component moves the selection to the new version (`followSelection`); an older one is ignored; a vanished tile releases it. No skill anywhere (EA-1).
- **S07 states**: the existing board already draws attentive / brain / graceful fit / one-shot celebration from server facts and honours reduced motion. WP2 adds a words-only status line (`role=status`) saying the same (`attentive`, `clarifying` stays open, `processing`, `enlightenment`, `gracefulFit`, `celebration[All]`), played once per live sequence (`takeLiveOnce`), and an equivalent list (`TileList`) in the declaration's own group and tile order with purpose, status word + glyph and a "please check" marker for seen/check tiles. Tile *purpose* has no declared field: it is the declaration's own category, needed/optional, `sourceLine` and `value` (nothing invented). Status words reuse the jigsaw's own localised `stateWait..stateConfirmed`.
- **S04**: welcome (`InductionWelcome`) once per relationship per browser; thanks, excitement, "our business", three short sentences; the next-step line varies by timing (`hireTiming` from the PUZZLE phase: COVER/OPEN/DONE/unknown) but there is one induction. `ContinuityPanel` shows carried facts with provenance (evidence reference hidden), counts of previews/lessons, the link date and the statement that nothing else was copied; trial PUZZLE/PROFILE/GOALS/PLAN are read from the trial's own outputs (see L2) and never persisted.
- **S08**: `profileView` keeps completeness (declaration `progress`), maturity (declaration `level` range, else UNKNOWN) and fit (separate card) apart; an unrated dimension reads "not clear yet". `fitView` maps the five BP states; a DIFFERS state is an UPGRADE only when the pick sits above the hired package in the price list's own order (`parsePackages` order), otherwise only the hired package's own fit is shown, so no smaller package is ever put to a hired customer. Prices only from the pricing source; capacity only from the wallet read.
- **S03**: `FreeProfilingEntry` draws READY/STARTING/QUEUED/CLOSED/SIGNED_OUT/REGISTER/FAILED with the server's own message; free copy is asserted employment-free (`claimsEmployment`).

## Legacy maturity score

`web/lib/workbench/maturity.ts` is not imported by any new module. Remaining consumers (outside WP2 ownership, unchanged): `web/components/customer-workbench/ToolPanels.tsx:14` (renders "Digital marketing maturity: N of 10") and `web/components/customer-workbench/CustomerWorkbench.tsx:16,342-344,518-520` (`saveMaturity`). They must not feed fit or package choice.

## Limitations handled (as reported in bp-proj.md)

- **L1** (current package after a billing plan change unknown): `hiredPackageIsAsQuoted` is surfaced; `PackageFitCard` says "This is the package you hired. If you changed it later in billing, I cannot see that change here." Needs a billing-engine `packageCode` field (not made).
- **L2** (PUZZLE/PROFILE/GOALS are references): `loadTrialPieces` reads the trial's own outputs via the existing workspace outputs route; an exact `outputId` match is shown, else the trial's newest of that kind flagged "latest version". A 404, failure, switch-off, expired or erased trial is `UNKNOWN_INTERIM` = "not shown here yet", never done, with "Check again" (re-reads both) and a line telling the customer they can ask in the conversation to refresh. Nothing is stored or merged.
- **L3** per-item carry date: the link date is shown, not per item.

## Gaps and honest non-coverage

1. **ADD-41** (free-profiling session cost recorded): server-side measurement, no WP2 web work; NOT covered.
2. **ADD-09** (extra capacity allocated within agreed objectives): needs an allocation read; only wallet figures are shown; NOT covered.
3. **M02-A11-05 / M02-A11-03**: locale is server-resolved and replay is the WP1 idempotent submit; no WP2 code or test.
4. **M02-A05-03 / M02-A05-04** (draft and selected subject survive hire): the composer draft is keyed by relationship id and a hire is a new relationship, so a draft does not follow; the selection is not persisted across relationships. NOT covered; needs the dock owner (S05/S01).
5. **Welcome once** is browser-local (no server record exists): a second device can show it again.
6. **Server meaning of `subjectReference`/`expectedSourceVersion`** for a tile is unverified (WP1 gap 1); the registered `contextKey` for the induction context has no web read (the `conversation/contexts` GET has no web route), so `tileEnvelopeContext` takes it from the caller.
7. **Quote, checkout, pending payment, stale quote, duplicate charge, plan digest** (M03-A09/A10, AR-03, P02-A06-01/02/04/05, J03-01/02, J04-04): existing components unchanged; no new code or tests here.
8. **Negative-fact fixture / no mention-count score** (M03-A03-01, R02-01, P02-A04-03): the producer owns it; the web only shows the declared range and tests that no score is derived here.
9. **Only English** authored (other locales fall back, `translated:false`), as in WP1.
10. **DiMaP/PUZZLE fixtures** in tests are synthetic; nothing verified against the real producer output.
11. Visual styling is minimal tokens-only CSS written without a browser; contrast, RTL and reduced motion were not looked at.

## Mount (for the lead; RelationshipShell outcome slot)

CSS is imported by the components themselves (`./induction.css`, `./acquisition.css`).

```tsx
// Jigsaw (replace the PuzzleBoard branch of NativeWorkspace, or mount beside it)
<InductionStage copy={nativeCopy(locale)} xcopy={inductionCopy(locale).copy} declaration={puzzleDeclaration}
  thinking={thinking} live={liveUpdate} approvalReady={approvalReady} connectedIds={connectedIds}
  onSelect={(selection) => /* S05: selection.subject + tileEnvelopeContext(selection, contextKey) */} />
// Welcome (hire pages only)
<InductionWelcome relationshipId={id} copy={inductionCopy(locale).copy} employed={isEmployed(hired, facts)} timing={hireTiming(puzzle?.phase)} />
// Continuity (hire pages)
const { continuity, pieces, refresh } = useHireContinuity(id);
<ContinuityPanel copy={...} xpCopy={experienceCopy(locale).copy} locale={locale} continuity={continuity} pieces={pieces} onRefresh={refresh}
  renderNative={(d) => /* existing native panels by kind, or omit to get the neutral renderer's unavailable block */ null} />
// Free entry (public/owner entry)
<FreeProfilingEntry copy={acquisitionCopy(locale).copy} state={entryState} onStart={...} profileHref={...} />
// Profile + fit
const { fit, capacity } = usePackageFit(id);
<ProfileAuthority copy={acq} view={profileView(readProfile(profileDeclaration), puzzle)} declaration={profileDeclaration}
  pointedId={pointedId} onPoint={point} onSubject={...} />
<PackageFitCard copy={acq} locale={locale} fit={fit ? fitView(fit, packages, profileView.question) : null} capacity={capacity}
  disclaimer={fit?.recommendation?.disclaimer} onAskEvidence={openConversation} />
```

`packages` is the pricing-source list already loaded for `ProfilePanel` (`parsePackages` order). Pass `employed` only for a confirmed employment.
