# WC-232 gap closure F1 (web)

## Fixed (row -> change -> test)

| Row | Change | Test |
| --- | --- | --- |
| M07-A06-01/02/03 | `<bdi>` around the package price (PackageFitCard), HireBillingCard figures and dates, receipt time and digest and `decidedAt` (DecisionPanel), evidence ids, check ids and observed time (ArtifactView) | `wc232-fix-web.test.tsx` bidi isolation; `creative.test.tsx` evidence ids |
| P06-07 | DelegatedAutonomyControl shows the server `revision` | `DelegatedAutonomyControl.test.tsx` sends the chosen action and shows the new state |
| CSA-A03-03, P06-05 | `consequenceLines` terminate: server `refundFeePaise` shown as returned (formatted only); 0 keeps the server's "no refund"; absent says billing confirms and promises nothing | `billing-format.test.ts` terminate shows the server refund figure |
| M02-A05-03 | `draft-carry.ts` moves the trial draft to the hire key once through the trial-hire link (`useHireContinuity`); never overwrites; Composer re-reads on `waooaw:draft-carried` | `wc232-fix-web.test.tsx` the unsent draft survives the hire |
| D04-01 | `ProfileAuthority` optional `goals` (readGoals) lists declared goals | `wc232-fix-web.test.tsx` goals and opportunities |
| M01-04, BP03-03 | Session-scoped pin (`setPointPinned`) on the composer chip: pinned target survives `sent`; unpin toggle, X and Esc release | `ConversationExperience.test.tsx` keeps a pinned tile pointed |

Existing tests updated only for the markup change (bdi splits text nodes): `BillingOverview.test.tsx`, `creative.test.tsx`.

## Exceptions (evidence)

- M01-03, BP03-07: `focus-resolutions` only resolves a focus token to a focus; no declaration or route supplies suggested outcomes or reasons.
- M02-A05-04: a pointed subject is an `outputId` of the hire relationship resolved by the server; carrying it through the lineage needs a resolver in the outputs contract.
- M03-A05-03, J04-01: `readRecommendation` yields `why`, packages, `tooSmallText`, `disclaimer` only; no evidence refs exist to cite.
- M03-A07-02, P02-A05-01: package-fit and recommendation carry no priorities.
- D04-02: the profile declaration has no opportunities field; the surface states that plainly and invents none.
- Notes: `ProfileAuthority` is not yet mounted in an app route; no native Urdu visual check was run.
