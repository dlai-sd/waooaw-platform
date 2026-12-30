# WC-232 capture: BP read-only projections for S04 (induction continuity) and S08 (package suitability)

Package: bp-proj. Branch ib/232/native-ai-customer-experience. Static inspection only; nothing run (no Docker, no jest, no dotnet).

## 1. Trace result (S04)

Existing records and reads:
- `TrialHireLink{HireRelationshipId, TrialId, TrialRelationshipId, LinkKind, LinkedAt}`: `TrialEndHirePorts.cs:106-124`, written once by `TrialHireLinkService.LinkAndCarryOverAsync` (`TrialHireLinkService.cs:163-213`).
- Carry-over ledger `ICarryOverStore.ListAsync` -> `(Kind, SourceRef)` for FACT/PREVIEW/LESSON (`TrialEndHirePorts.cs:141-167`, copy loop `TrialHireLinkService.cs:215-315`). Facts are copied once into the hire's own fact store (existing behaviour); previews and lessons are references only.
- Existing reads: `trial-story` (`TrialEndHireController.cs:66`), `hire-plan`, `hire-start`, `trial-status`, `trial-retention`, and `workspace/outputs` (`WorkspaceOutputsService.LatestAsync`, scoped to ONE relationship). None returns the link or the carried references (`ITrialHireLinkStore` is consumed internally at `HireGoalConfirmationService.cs:187,218`, `TrialRetentionService.cs:125`; `IsTrialHireAsync` is a boolean).
- `StorePreviewSource` (`TrialHireLinkService.cs:48-77`) selects only PREVIEW/PLAN components. PUZZLE, PROFILE and GOALS declarations are NOT carried; they stay in the trial relationship's store, so the hire's `workspace/outputs` shows none of them.

Decision: the existing reads do NOT give the hire workspace the carried-over references. Missing fields: link kind/date, trial id, the carried references, and a reference to the trial's PUZZLE/PROFILE declarations. One read-only endpoint added; no table, no copy, no id merge, no change to the link/carry-over/lineage.

## 2. Route contracts added

### 2.1 GET `/api/v1/employment/relationships/{relationshipId:guid}/trial-hire-continuity` (BP)
- Controller `TrialHireContinuityController` (new file), same attributes as `TrialEndHireController`: `[Authorize]`, `[CustomerIdentityRoute(requiresMembership: true)]`, tenant from `TenantIsolationMiddleware`, participant must be an active participant and the relationship must exist.
- Authority: customer identity, tenant-scoped. Idempotent GET, `Cache-Control: no-store`, no write of any kind, deterministic ordering (kind then ref ordinal; max 200 items).
- Errors: foreign or unknown relationship, or no tenant/participant: 404 `application/problem+json`, code `TRIAL_END_HIRE_NOT_ACCESSIBLE` (the neighbouring family's code; the same shape as `TrialEndHireController.Refusal`).
- Founder switch `trial_end_hire_enabled` off: 200 `{schemaVersion, relationshipId, switchOn:false}` (same as neighbours).
- Success 200:
```
{ schemaVersion:"1.0", relationshipId, switchOn:true, trialHire:bool,
  link: null | { kind:"TRIAL_CONVERSION"|"RETURN_WITHIN_RETENTION", linkedAt, sourceTrialId, trialRelationshipId },
  carried: [ { kind:"FACT"|"PREVIEW"|"LESSON", ref, sourceTrialId } ],
  pieces:  [ { kind:"PUZZLE"|"PROFILE"|"PLAN"|"GOALS", state:"REFERENCED_FROM_TRIAL", outputId, declaredAt, sourceTrialId, sourceRelationshipId } ] }
```
- A hire with no trial: 200 with `trialHire:false, link:null, carried:[], pieces:[]` (empty, not an error).
- Provenance: the fact `ref` is the carry-over source ref `key:provenance:evidenceRef` as stored; `pieces` are the latest stored declaration of each kind in the trial relationship, referenced (never copied) with `outputId` and `declaredAt`.
- Services: `TrialHireContinuityService`, `IStoredDeclarationReader` (EF, AsNoTracking, `OutputDeclarations`), registered in `TrialEndHireRegistration`.
- Web proxy: `web/app/api/relationships/[relationshipId]/trial-hire-continuity/route.ts` (GET, Bearer from session, 401 without token, 404 when unreadable, no-store). `TrialRead` union in `web/lib/api/native-trial.ts` gained the literal.
- Typed client/parser: `web/lib/native-conversation/continuity.ts` (`parseContinuity`, `loadContinuity`, `carriedOf`, `pieceOf`, `noContinuity`).

### 2.2 GET `/api/v1/employment/relationships/{relationshipId:guid}/package-fit` (BP)
Same controller, access, switch, errors and caching as 2.1.
Success 200:
```
{ schemaVersion:"1.0", relationshipId, switchOn:true,
  state:"RECOMMENDED"|"CONSISTENT"|"DIFFERS"|"HIRED_PACKAGE_NOT_ASSESSED"|"NO_RECOMMENDATION_YET",
  hiredPackageCode: string|null,
  recommendation: null | <producer object as stored: recommendedCode, pickText, fits[{packageCode,name,fitWord,fitText,coverageWord,coverageText,isPick}], why[], tooSmall, tooSmallText, disclaimer>,
  hiredFit: null | <the producer's fits[] entry for the hired package>,
  source: null | { componentKind, outputId, declaredAt, relationship:"SELF"|"TRIAL", sourceTrialId|null },
  limitations: [] | ["HIRED_PACKAGE_IS_THE_ONE_QUOTED_AT_HIRE"] }
```
- Producer chain (unchanged): `goal_outputs.build_recommendation` (`goal_outputs.py:492-531`) -> stored in the PROFILE/PLAN declaration `data.recommendation` (`goal_outputs.py:199,228,630,683`) -> `OutputDeclarations`. The projection reads the newest such declaration of the relationship itself, else (via the existing trial link) of the trial relationship.
- Hired package: `EmploymentContractService.GetQuotedTermsAsync` (`EmploymentContractService.cs:79-123`; package code is `BundleTier`, `LEGACY`/empty means none).
- The ONLY comparison is string equality of the hired package code and `recommendedCode`. No score, price, capacity, direction or nudge is computed. `DIFFERS` is shown with the producer's own `why`.
- Entitlement and capacity are NOT re-joined here: Web reads the existing `workbench/wallet` route (`WorkbenchProjectionService.GetWalletAsync`, components remaining/quantity) and renders those server figures.
- Web proxy `web/app/api/relationships/[relationshipId]/package-fit/route.ts`; typed reader `web/lib/native-conversation/package-fit.ts` (`parsePackageFit`, `loadPackageFit`, `pickedFit`, `reasonsToShow`); it reuses `readRecommendation` and `wordOnly` (drops fit words that carry a digit).

## 3. Demonstrated limitations (reported, not worked around)

L1 (S08, billing-owned, needs a commercial decision): no existing read returns the CURRENT package of a relationship after a billing plan change. `CustomerBillingService.PlansAsync` (`CustomerBillingService.cs:431-474`) lists packages on sale only; the billing commercial projection parsed by `AuthenticatedWorkbenchCommercialReader.Parse` (`WorkbenchCommercialReader.cs:349-420`) carries wallet components and no package code. The only package record is the quote locked at hire (`EmploymentRelationshipDbContext.cs:449-451,466-475`). Impact: for an early hire (the target of S08) the quote is the current package, so the check is accurate; after a later upgrade/downgrade the page would compare the old package. The response states `HIRED_PACKAGE_IS_THE_ONE_QUOTED_AT_HIRE` and Web must say "the package you hired". Recommended resolution: billing-engine adds `packageCode` to its commercial projection (read-only, a field), then BP swaps `QuotedHiredPackageSource` for it. That is a billing owner change and is not made here.

L2 (S04, scope decision, D15): PUZZLE, PROFILE and GOALS declarations are not carried by the delivered carry-over (`StorePreviewSource` keeps only PREVIEW/PLAN components; facts are copied but the puzzle/profile declarations are not). The projection therefore exposes them as `REFERENCED_FROM_TRIAL` (a pointer with provenance) and not as content of the hire's own outputs. Rendering the PROFILE of the trial inside the hire workspace needs either a read of the trial relationship's `workspace/outputs` by the hire owner (allowed only while the same participant belongs to both; Web may try it and degrade to unavailable) or a carry-over scope change (Founder D15). The ratified wording of EA-1 §4 matches ("render unavailable and ask for refresh through the supported path").

L3 (S04): `ICarryOverStore.ListAsync` returns `(Kind, SourceRef)` with no per-item timestamp, so a per-item `carriedAt` is not exposed. The carry happens when the link is written, so `link.linkedAt` is the carry date; per-item dates would need a store method (no table change, a new select) and are not added.

L4 (S04, timeline): the trial timeline reference is `link.trialRelationshipId`, readable through the existing `GET relationships/{id}/timeline` only by an active participant of that relationship; no BP change.

## 4. S08 consumers and the legacy maturity score

- Package list: `web/lib/native-conversation/packages.ts` + `web/lib/api/native-packages.ts` (marketplace `.../packages`; hire preview `app/api/acquisition/hire-preview`). Server-priced; unchanged.
- `web/lib/workbench/maturity.ts` (`scoreMaturity`, keyword-count regex score) is still consumed by `web/components/customer-workbench/ToolPanels.tsx:14` (imports `scoreMaturity`, renders "Digital marketing maturity: N of 10", `MaturityReport`) and `CustomerWorkbench.tsx:16,342-344,518-520` (`saveMaturity` persists it through `operationApi.saveMaturity`). It is a legacy client-side score and MUST NOT be an authority for fit, maturity or package choice; WP2 should not feed it into package-fit and should present the producer's PROFILE rating instead. Negative facts never raise maturity: in the producer, maturity is a PROFILE range from the profiler; Web must not derive one from counts of facts. Removing the legacy panel is outside this package (web/components/** is not mine).
- No proactive downgrade nudge: `parsePackageFit` exposes no direction; `reasonsToShow` returns reasons only for DIFFERS and RECOMMENDED; `DIFFERS` text is the producer's reasons.

## 5. Tests written (not run)
- `tests/business-platform.Tests/TrialEndHire/TrialHireContinuityAndPackageFitTests.cs` (S04: link and carried references with provenance, trial-less hire empty, foreign tenant denied, replay-safe and no mutation; S08: unhired pick, consistent, differs with server reasons, not-assessed and no-recommendation are not a pass, foreign tenant).
- `web/lib/native-conversation/continuity.test.ts`, `web/lib/native-conversation/package-fit.test.ts`.
- Not covered by a test: the controller access check (identical code to `TrialEndHireController.AccessAsync`; the neighbouring tests also do not construct it) and the EF reader (needs the Postgres integration lane).
- Type check skipped (`web/node_modules` absent); code re-read.

## 6. Wiring for the lead
- `TrialEndHireRegistration.AddTrialEndHire` has 4 new registration lines (done). `Program.cs` already registers `EmploymentContractService`, which `QuotedHiredPackageSource` needs.
- `ENGINEERING-MAP` regeneration (`scripts/run_engineering_map.sh --write`) is for the lead's final commit.
