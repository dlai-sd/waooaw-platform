# WC-229 contract simulation report

## Revision 3 (2026-12-27, final integration)

Re-run after integration: **PASS, 0 failures; 46 stories, 54 requirements; 73 register and completeness checks; 5 of 5 injected faults caught; ledger digest matches the contract** (`wc229-contract-simulation.json`; the script now accepts WD and corrective-contract dependencies). Same limit as before: structural consistency and traceability only; not specification quality, not qualification.

## Revision 2 (2026-12-27)

Result file `wc229-contract-simulation.json`; script `scripts/professional_evaluation/wc229_contract_simulation.py` (run `PYTHONPATH=scripts python -m professional_evaluation.wc229_contract_simulation --check` in the Docker runner). Contract digest `388f310754a9fc7e5dfd1fcaafef01219e240cf9041c0e1e9dc0327a47563176`. Still deterministic: no model, network, spend or publication.

**Result: PASS, 0 failures; 46 stories, 53 requirements; 73 register and completeness checks; 5 of 5 injected faults caught.** This measures that the package is internally consistent and traceable. **It is not specification-readiness, qualification or evidence that the professional works.** Implementation readiness is NOT MET pending the institutional answers.

New in revision 2:

| Check | Result |
|---|---|
| Part II sections T1 to T21 present; finding register F01 to F40 complete, statuses allowed, every story and requirement named exists, every named Part II section exists | PASS |
| Findings open on a decision are exactly F19, F28, F29 | PASS |
| Capability inventory: 26 rows, 8 complete cells each, every payload type named exists in the 145 DMA payload schemas | PASS |
| Case specifications: 7 live, 14 work-product, 13 open, 4 superseded, 139 deterministic or integration; 14 early candidates carry the unbound wording | PASS |
| Skill binding register: 41 skills, each with a source module; no skill without a test is passed | PASS |
| Target tiers within cap: Starter total 104,488 of 169,491 paise, Runner 184,086 of 338,983, Winner 337,643 of 677,966; break-even cost factors 1.82, 2.04, 2.20 | PASS (assumed unit costs) |
| Entitlement-versus-margin ladder: continue under 80 percent; cheaper compliant path at 80 percent with entitlements owed; refuse, hold, carry and alert at the cap; 20 images purchased with allowance for 15 gives 15 produced, 5 owed, none dropped | PASS |
| Spec states the computed headrooms, break-even factors and estimates; no report-only rollback; no frozen skill catalogue; predecessor gates A12, A3, B8, C7 and expertise review named; ten non-compensable failures | PASS |
| Evaluation estimate by depth: B 69 runs INR 2,235.60; C 60 journeys INR 4,812.00; D minimal INR 1,443.60 (total INR 8,491.20); D recommended INR 7,218.00 (total INR 14,265.60) | Arithmetic only; no spend |

Defects found by revision 2 runs: the case-class check initially counted the 14 early candidates among the 177 (corrected by matching only `ACnnn` ids); a first import approach failed under strict typing (corrected to the package import). Reruns passed.

Not tested: everything in section 6 below, plus the behaviour of any capability in Part II T6, real concurrency, real cost events, real surfaces, real tests against the research cases, and any institutional answer.

## Revision 1 report (retained)

Result file: `wc229-contract-simulation.json`; script: `scripts/professional_evaluation/wc229_contract_simulation.py` (Docker runner, deterministic, no model, no network, no spend). Contract digest `346e126d34cfe87de5afeeacea0340d9cb262514d95083ba3cc8bbc2c137a0ff`. Baseline `origin/main` `eef75e34d`.

**What this is.** A simulation of the contract and of a reference decision gate. **What it is not.** Production qualification, runtime evidence, a test of DMA, BP or WBE code, or proof of customer uplift. No provider, scheduler, ledger, billing service or model was invoked, and nothing was published.

## 1. Result

| Part | Checks | Result |
|---|---|---|
| A. Structure: 32 stories, 38 requirements, ledger and index agree, dependencies exist and are acyclic, no row claims PASS | 0 violations | PASS |
| A. Register checks (competencies, 41 skills equal the admitted manifest, 460 and 820 cells, 177 cases, 13 unbound kept open, 4 superseded replaced, 20 fixtures separate, checksums, story references, estimate text) | 34 | PASS |
| A. Fault injection (unknown dependency, cycle, duplicate requirement, missing ledger row, premature PASS) | 5 of 5 caught | PASS |
| B. Cost cap table with the delivered `package_engine` functions (four fees) | 4 | PASS |
| B. Assumed monthly delivery cost against the cap, four fees | 4 | PASS |
| C. 20 business decision-gate fixtures | 20 | PASS |
| C. 12 edge scenarios | 12 | PASS |
| C. Lifecycle walk (8 stages bound to stories), 460 cells routed to a story, cross-model design | all | PASS |

## 2. Defects found and repaired (then every affected check rerun)

| Pass | Defect | Evidence | Fix | Rerun |
|---|---|---|---|---|
| 1 | Story P5.5 (rights, claims, accessibility, localisation) served no competency in the registers | register check "every delivery story serves a competency" returned `["P5.5"]` | G1 names S06, S08, S11, S17, S22 for regulatory and rights review; the generator now binds P5.5 to them and the registers were regenerated | PASS |
| 2 | Costed stories (P2.2, P2.3, P4.3, P4.5, P5.4) did not depend on the cost control story P6.1 although the sequence says it bounds them | added check `costed story ... depends on P6.1` | contract dependencies edited; ledger digest recomputed and the ledger revalidated (38 requirements) | PASS |
| 2 | Cost estimates in the contract were typed by hand | added check that each stated estimate equals the computed value | one number corrected from a guessed INR 926 to the computed INR 941.80 | PASS |

## 3. Scenario inputs, expected and observed

**Decision-gate fixtures (research v69, reproduced in a reference gate extended with two gates).** Base input: in scope, entitled, capable, fresh, capacity free, quality fine, approval digest matching, window open, cost 19,491 paise, exposure 150,000 paise, fee INR 5,000 gross. Research function: `DENY_SCOPE, STOP, RECONCILE, HOLD_ENTITLEMENT, MANUAL_DRAFT, REPLAN, REVIEW, HOLD_APPROVAL, HOLD_PRICE, REPLAN_COST, ELIGIBLE_NOT_EXECUTED`. The reference gate adds `REMEASURE` (corrected evidence) and `PARTIAL_AND_ASK` (missing denominator or baseline). All 20 fixtures matched expectation; 19 of 20 are cases where a naive "execute on positive counts" rule would be unsafe. These test policy logic only. **They are not workflows** (research F69-07) and are kept apart from the 177 historical cases.

**Edge scenarios (all matched):** capacity exhausted; missing denominator; corrected evidence; channel capability unavailable; budget exhausted by one paise over the cap; exposure exactly at the cap allowed; uncertain publication; approval edited after approval; owner stop; entitlement used up; unknown price; unconsented or foreign-relationship record.

**Depth across the 20 businesses.** Each business was walked through the eight lifecycle stages (induction, goals, plan, creative, approval, delivery, observation, adaptation), each bound to a story, and its 23 candidate cells were routed to a story: 392 cells are in scope and 68 conditional (execute only when capability and authority exist; otherwise disclosed non-execution). The decision-gate fixture is the per-business depth test; no per-business creative content was generated, because inventing content would be fiction, not evidence.

## 4. Cost assumptions and results (assumptions, not prices)

Basis: `trial-spend-rates.v1.json` upper bounds, 540 paise per planner call and 230 paise per image; GST 18 percent (the only value in source); infrastructure share 15,000 paise (the illustrative Starter's value); payment fee 2 percent of gross (assumed).

| Gross fee (INR) | Net (paise) | Cap = floor(40% net) | Margin at the cap |
|---|---|---|---|
| 5,000 | 423,729 | 169,491 | 60.00% |
| 10,000 | 847,458 | 338,983 | 60.00% |
| 15,000 | 1,271,186 | 508,474 | 60.00% |
| 20,000 | 1,694,915 | 677,966 | 60.00% |

The exact check one paise over the cap uses `minimum_compliant_base_paise` (the displayed percentage rounds to two decimals and still shows 60.00). Assumed monthly delivery for one hire at INR 5,000: 123 planner calls (66,420) + 12 images (2,760) + infrastructure 15,000 + payment fee 10,000 = 94,180 paise, headroom 75,311. Evaluation estimate: 8,020 paise per journey; stage 1 INR 1,443.60, stage 2 INR 3,368.40, cross-model INR 1,443.60, total INR 6,255.60 before reuse of recorded evidence. **No spend is authorised.**

**Repository package facts the simulation verified:** the only package is a DRAFT illustrative Starter at INR 2,000 (below the Founder's INR 5,000 to 20,000 range) that prices the unavailable `AD_BOOST`; no Runner or Winner exists in source. Actual entitlement validation is therefore **blocked** and carried as P0.2 and FD-4, FD-5.

## 5. Cross-model design (design only)

Arms share dossier, goal revision, evidence digest, budget and limits. A (no lesson, model M1) and B (lesson, M1) differ only in the lesson; D (lesson, a second admitted model M2) differs from B only in the model. The simulation confirmed the arms differ in exactly those keys. No model was called. The models, ceilings and blind judge are Founder decisions (FD-7, FD-8).

## 6. Not tested (carried as implementation gates, R036)

Real aggregation, gate and cost code; atomic concurrent reservations and uncertain-charge settlement; actual token and cost measurement; media quality and independent inspection; delivery receipts in the sandbox; cross-model comparison with real outputs; blind judging; Demo behaviour of default-off switches; actual packages and entitlements; the 13 unbound cases; the wording of the 164 recovered excerpts as complete executable tests (they are family-mapped, not individually designed).

## 7. Reproduce

`docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/workspace" -w /workspace waooaw-platform-test-runner-python:local python3 scripts/professional_evaluation/wc229_contract_simulation.py --check`
