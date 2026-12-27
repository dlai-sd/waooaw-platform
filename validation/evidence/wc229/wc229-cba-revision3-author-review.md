# WC-229 CBA revision 3: author review (final commercial reconciliation)

Reviewer: the Chief Business Architect office, as author. Not independent. Reviewed: `wc229-cba-institutional-response.md` (sections 18 to 26 and the in-place amendments), `registers/cba-commercial-model.json`, `registers/cba-r-disposition.csv`, `registers/cba-r-disposition-revision3.csv`, `registers/cba-expertise-authoring-register.csv`, `scripts/professional_evaluation/wc229_cba_model.py`. The revision-2 review stays in `wc229-cba-response-author-review.md`.

## Checks run (Docker `waooaw-platform-test-runner-python:local`)
| Check | Result |
|---|---|
| `wc229_cba_model --write`, then `--check` | model current (including the expertise register) |
| `wc229_cba_model --check-doc` | response agrees with the model: pools, the three D7 top-up prices and contents, every launch row |
| `ruff format`, `ruff check`, `mypy --strict` on the model script | clean |
| Model comparison with revision 2 | only the IMAGE weight changed (5 to 4); pools 81, 270, 678, duties, credits, survival sizing and all earlier stress rows are unchanged; top-up, allocation, workload costing, stress additions, D6 basis, cost accounting and continuity costs are new or recomputed |
| Top-up margin test | 60.26, 60.26, 60.13 percent, all at or above 60 |
| Expertise register | 41 skills: 6 existing entries needing review, 13 skill-specific required, 22 shared-only until gold cases fail; 3 need a domain-neutral default |

## Direction coverage
| Direction item | Disposition |
|---|---|
| M1 | Owner wording rule (18.1); PWU internal only; the "N units" promise withdrawn |
| M2 | D7 derivation replaces the fixed pack; contents derived at purchase |
| M3 | Level split with measurement basis (20); illustration marked not adopted |
| M4 | Two automatic attempts; image ceiling and weight recomputed; every other ceiling assessed |
| M7 | Section 21: three layers, AD-022 tier rule, fallback disclosure, quality floor, cost sensitivity |
| M5 | Not touched, as directed |
| CSA dependencies | Section 22 (consumption against cost, restoration, uncertain, late, clamp, period ceilings, proxy without double counting) |
| Expertise and content authoring | Section 23 with ten acceptance conditions and a rule-based register; L4 is not treated as competence |
| Recalculation | Ceilings, weights, pools, top-up, duties, continuity, remedies, workload costs and stress rerun |
| Founder-reserved recommendations | Section 24 (CFD-1 to CFD-8) |
| PIE amendments and limits | Sections 25 and 26 |

## Defects found and corrected before commit
1. The first model output showed a continuity sensitivity but no break-even; added `maxTierCostFactorPctKeepingFloor` (1.97, 2.09, 2.32) so the section 21 requirement has a number.
2. A statement that the oracle's worst-case cost "falls 1 to 4 percent" was wrong (high-consideration Starter rises about 5 percent); corrected to a range.
3. The revision-2 disposition register still carried the old 13.9 percent and 50 percent fixture figures; corrected in place to 12.6 and about 48 percent, with a separate revision-3 disposition file.
4. The CBA label FD-21 collided with ADR-068 FD-21 (retention); renamed CFD-5.
5. Revision-2 text on the top-up, the conversation tier, the WBE-4 acceptance, the image attempts and the Founder table contradicted the new rules; each is now amended or marked superseded.
6. The CSA design and state specification use 20 percent for delegated reallocation, which is the on-demand reserve figure; the settled value is 25 percent. Recorded as a correction for PIE (section 22) and not edited in the CSA files, which belong to another office.

## Findings stated honestly
- The top-up price per PWU (about INR 17.3) is below the base package's implicit INR 23, so top-ups weaken the package ladder; margin is protected, value is not. A limit of two per period is recommended (CFD-1).
- A Starter pool buys at most about seven posts with pictures; the owner language rule forbids promising a frequency for that reason.
- The combined adverse scenarios still fall below 60 percent (10.2, 8.9, 8.5 percent with a 10 percent overrun); no design here makes a universal floor, and the response says so.

## Residual deficiencies and limits (not corrected)
1. Every unit cost, the payment fee, the infrastructure share, the 45 percent expected-use factor and the 10 percent contingency remain assumptions until the authorised read-back.
2. The claim that call-count ceilings already include at most one controlled retry is an assumption; PIE must verify per activity.
3. The expertise classification is by rule from the committed CSA register; it is not an assessment of competence or of authoring effort.
4. The D6 illustration assumes measured cost equals the 45 percent expected-use factor and is not adopted.
5. I read no `src/` and simulated no other office. M5 is open for the Constitutional Analyst.
6. The contract and its ledger digest are unchanged; the amendments are for PIE integration.

No implementation, expenditure, pricing change, package activation, deployment, publication, admission or activation is authorised.
