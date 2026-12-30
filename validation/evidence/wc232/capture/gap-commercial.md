# WC-232 gap resolution: S08 current entitlement and package suitability, S04 trial-to-hire continuity

Static work only; nothing run (no Docker, jest, dotnet). Branch ib/232/native-ai-customer-experience, uncommitted.

## S08 - where the CURRENT package is authoritatively held

| Record / read | Where | Verdict |
|---|---|---|
| Billing period (`RelationshipPeriod.package_version_id`, updated on an applied upgrade/downgrade; `scheduled_package_version_id` for a deferred change) | `src/billing-engine/payment/lifecycle.py:123-136,302-337,1342,1424` | The authoritative current plan. |
| Customer billing summary `GET customer-billing/relationships/{id}` returns `plan{packageCode,displayName,...}` of the CURRENT period, `state` (`NOT_STARTED` when no period) | `src/billing-engine/customer_billing_routes.py:100-110,136-175,506` | EXISTS: already carries `packageCode`. L1 of bp-proj.md ("billing lacks packageCode") was wrong: it looked at the wallet projection, not this summary. No billing change needed. |
| BP reader of that summary | `ICustomerBillingGateway.GetBillingAsync` (`CustomerBillingGateway.cs:41`), signed workload identity, used by `CustomerBillingService.OverviewAsync` / `CommercialLifecyclesAsync` (`CustomerBillingService.cs:107-204`) | REUSED as is. |
| Quote locked at hire (`BundleTier`) | `EmploymentContractService.GetQuotedTermsAsync` | Stale after a plan change; now used only when billing says `NOT_STARTED`. |
| `relationship_commercial_authorities.bundle_profile_id` (pin) | `payment/package_pin.py` | The hire-time pin, not updated by a plan change; not used. |

Reuse verdict: REUSE. No billing-engine change, no new field, no commercial logic touched.

### Implemented
- `src/business-platform/Services/TrialEndHire/TrialHireContinuityService.cs`: `IHiredPackageSource` now returns `HiredPackage(Code, Basis)`; `QuotedHiredPackageSource` replaced by `BillingCurrentPackageSource` (role check via `GetActiveRoleAsync`, then `GetBillingAsync`, reads `plan.packageCode`). Basis: `BILLING_CURRENT`, `QUOTED_BEFORE_BILLING_STARTS` (billing `NOT_STARTED` only), `NONE_ON_RECORD`, `BILLING_UNREADABLE`. An unreadable billing answer is never replaced by the quote and yields `HIRED_PACKAGE_NOT_ASSESSED`. `PackageFitService.ReadAsync` takes a `CustomerBillingAccess`. Producer recommendation untouched; only string equality, no arithmetic, no downgrade nudge.
- `TrialEndHireRegistration.cs` registration swapped; `TrialHireContinuityController.cs` builds the access (sub, correlation) and answers `hiredPackageBasis`; `limitations: ["HIRED_PACKAGE_IS_THE_ONE_QUOTED_AT_HIRE"]` only for `QUOTED_BEFORE_BILLING_STARTS`.
- Web: `package-fit.ts` reads `hiredPackageBasis`; copy `fitHiredAsQuoted` and `fitNotAssessed` now describe the current-plan source.

### Residual
- A deferred (scheduled) change is not the current plan until billing applies it; correct by design.
- BP depends on billing reachability for the check; when billing is down the card says it cannot confirm (truthful, not a pass).
- The `/package-fit` route is behind `trial_end_hire_enabled` like its neighbours (unchanged).
- Not tested: `BillingCurrentPackageSource` itself (needs `EmploymentRelationshipService`, a concrete EF-backed class); the service behaviour over its port is tested.

## S04 - trial-to-hire presentation continuity

| Need | Existing record / read | Verdict |
|---|---|---|
| PUZZLE, PROFILE, GOALS, PLAN pieces | references from `trial-hire-continuity`; content via `GET relationships/{trialRelId}/workspace/outputs` (`RelationshipWorkspaceOutputsController.cs:31-58`) read by `web/lib/experience/induction/continuity.ts loadTrialPieces` | REUSED. Rule verified: the route requires `[CustomerIdentityRoute(requiresMembership)]` and `IsActiveParticipantAsync(tenant, trialRelationshipId, participant)` (`EmploymentRelationshipService.cs:714`). The participant who ran the trial and hires from it is an active member of both, so the read is legitimate. |
| Timeline | existing `trial-story` (`TrialEndHireController.cs:66`) with the same active-participant rule, now read for the trial relationship id | Implemented: `loadTrialTimeline`, hook `timeline`, panel section "What we did together in free profiling" (story lines, evidence references hidden); unreadable shows `UNKNOWN_INTERIM`, never done. |

No BP projection was added for payloads: the rule does not forbid the real flow, and no storage/lineage change was needed.

### Files (S04)
`web/lib/experience/induction/continuity.ts` (+`loadTrialTimeline`), `web/components/experience/induction/{useHireContinuity.ts,ContinuityPanel.tsx,induction.css}`, `web/components/experience/ExperienceHirePanels.tsx`, `web/lib/experience/induction/copy.ts`.

### Residual
- A DIFFERENT active participant of the hire who was never a member of the trial relationship gets 404 from both reads: pieces and timeline show "not shown here yet" with a refresh path. Fixing it needs a link-authorised payload read (new BP projection of declaration payloads) and is a Founder-visible access rule; not needed for the owner flow, not built.
- An expired or erased trial stays unavailable by design.
- The membership rule was verified by reading code, not by an integration run.

## Tests added (written, not run)
- .NET `tests/business-platform.Tests/TrialEndHire/TrialHireContinuityAndPackageFitTests.cs`: current billing plan compared; unreadable billing is not assessed; quote basis before billing starts; existing S08 tests moved to the new signature.
- Web: `package-fit.test.ts` (basis, quoted-before-billing, unreadable), `induction.test.ts` (timeline read/unavailable), `induction.test.tsx` (timeline panel).
