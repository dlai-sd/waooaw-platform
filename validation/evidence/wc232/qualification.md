# WC-232 qualification evidence (candidate-bound)

**Candidate code commit:** `f5f1fc5a9259cb1a6769011492a966e3244c2cfb` (branch `ib/232/native-ai-customer-experience`, base `origin/main` `fd68585bba63848e2049d3c3d30b3f37d2a1d253`). Commits after it carry only evidence, the ledger, the register and the platform state refresh. Nothing in this file is a Founder or institutional sign-off.

## 1. Integrated gates (Docker, existing images reused, none rebuilt)

| Gate | Commit it ran on | Result |
|---|---|---|
| Web gate (`tsc --noEmit`, eslint `--max-warnings 0`, jest with coverage thresholds 90/80/90/90) | `f5f1fc5a9259` | Passed: 345 suites, 3,327 tests, 0 failed, 4 skipped; coverage statements 92.01, branches 84.28, functions 90.90, lines 93.78 |
| Business Platform .NET gate (`run_dotnet_test_gate.sh business-platform`) | `9b9ba01a9143` (no Business Platform change since) | Passed: 7,815 tests, 0 failed; line coverage 90.03 percent, branch 81.01 percent (thresholds 90 and 80, unchanged) |
| .NET strict build (`-warnaserror`) | `9b9ba01a9143` | Passed |
| professional-runtime pytest (own invocation) | `4e7fbb6c266e` (no runtime change since) | 2,909 passed, 14 skipped, 1 xfailed |
| Digital-marketing slice pytest (own invocation) | `4e7fbb6c266e` | 1,709 passed |
| mypy strict, ruff format and check (professional-runtime and changed Python) | `9b9ba01a9143` | Passed |
| OpenAPI spec lint, forbidden-responses lint | `9b9ba01a9143` | Passed |
| Pipeline contract and WC-124 pipeline gates | `4e7fbb6c266e` | Passed |
| Static preflight (biome, csharpier, ruff, ledger, commit subjects) | see PR readiness | Run again after the last commit |

Defects found and fixed in qualification (all introduced by this work): the neutral route returned a server error on a stopped relationship (now 423); the skill-selection refusal was mislabelled `not_accessible` (now `context_ambiguous`, an existing published code); the owner media proxy route was missing; test defects with the jsdom `Response`, an S05 demonstration message count, a billing price match across the isolating element; lint findings; coverage 0.08 points short (closed by real tests of the new controllers, the billing source and the skill authority reader).

**Baseline.** No separate run on `origin/main` was made: every gate passed on the candidate, so there are no introduced or inherited failures to classify. The journey acceptance pack with synthetic customers and a real-browser or real-device pass were **not** run (see section 6).

## 2. Acceptance reconciliation (controlling register, 604 rows)

`validation/evidence/wc232/registers/controlling-acceptance-register.csv` (result column), `story-rollup.csv`, `design-process-evidence.csv`, `test-reference-index.csv`, `binding-A/B/C/S05.csv`.

| Result | Rows |
|---|---|
| Automated test passing at the candidate (`PASS_AUTOMATED_AT_f5f1fc5a9259`): 209 bound by control id, 193 existing tests bound, 99 tests added, 14 fixed with a test | 515 |
| Design and process rows evidenced by a recorded artifact or test | 32 |
| Design and process rows author-reviewed, Founder copy rubric not yet issued (D06-01, D06-03, D06-04, J01-02, D12-05) | 5 |
| Pending measurement run with synthetic customers (CSA-A10-01..04, P08-02..09, ADD-35, ADD-41) | 14 |
| Pending Founder agreement of the essential catalogue (ADD-34) | 1 |
| Pending manual assistive-technology review (M07-A16-05) | 1 |
| Not automatable: needs a real browser, device, contrast audit or a live evaluated run | 16 |
| ADD-09 (extra-capacity allocation): no existing read | 1 |
| **Exceptions, not PASS** (section 5) | 17 |
| **Deferred by Founder exception, not PASS** (D12-04, COMP-07: attachment ingestion) | 2 |

Story rollup of automated passes: S02 7 of 7, S09 30 of 30, S10 34 of 34, S11 27 of 29 (2 by record), S12 34 of 34, S05 28 of 30, S06 33 of 36 (2 deferred), S07 33 of 35, S13 40 of 43, S14 72 of 76, S08 32 of 40, S04 45 of 50, S03 7 of 9, S16 5 of 7, S01 28 of 67, S15 60 of 77 (S01 and S15 are mostly measurement and real-browser rows).

## 3. S05 (multi-capability reasoning and authority)

- Positive: the real planner selects a non-anchor capability from an admitted set of three skills and coordinates two in one turn (`tests/professional-runtime/test_wc232_multi_capability_reasoning.py`, 12 tests; the .NET demonstration `Wc232S05MultiSkillDemonstrationTests`: one server-resolved pin, mandate and gateway receive it, the admitted set holds every skill).
- Negative authority: a skill that is not granted, has no permitted actions, is missing or malformed in the envelope, or names an excluded operation is refused as `SKILL_INELIGIBLE`, nothing is dispatched and the planner recovers (same file).
- Existing controls still effective alongside it (`tests/professional-runtime/test_wc232_authority_controls.py`, 18 tests; `capture/s05-controls.md`): operation-level checks, PROPOSE-only execution, owner decision with digest-bound approval, forged approval refused, emergency stop and held-skill switch.
- Limits: enforcement is per skill and per exclusion, not per individual constitutional action; execution is PROPOSE-only. J05-02 and J05-03 (server-side binding of the proposal to the subject version) are exceptions.

## 4. S04 custody and continuity

The original trial customer's continuity is delivered: PUZZLE, PROFILE, GOALS and PLAN are read from the trial's own outputs through the existing membership check, the carried timeline from the existing trial-story read, the unsent draft is carried once to the hire's draft key, and the welcome appears once. A hire participant who was never a member of the trial gets a 404 and a truthful "not shown here yet": that is a custody restriction, not missing continuity, and it is preserved. M02-A05-04 (selected subject through the lineage) is an exception.

## 5. Exceptions (17) and deferrals

| Row | Cause (evidence in the capture records) | Recommended disposition |
|---|---|---|
| J05-02, J05-03 | The neutral contribution route ignores `SubjectReference`; binding a proposal and decision to the subject version needs a backbone change in the contribution/lineage path | Separate Founder-authorised backbone item |
| M07-A08-01 | The neutral contribution request has no locale field (published contract) | Contract amendment, separate item |
| M06-A07-02 | The WhatsApp progress responder has no subject input | Small responder change, separate item |
| P06-02 | No pending-reconciliation state is projected for a stop | Backend projection, separate item |
| P06-08 | No appeal route exists among the direct rights | New right, needs Founder and counsel |
| M02-A05-04 | The outputs contract has no resolver for a subject through the trial lineage | Separate item |
| M03-A05-03, J04-01 | The recommendation declaration carries no evidence references | Producer change in the professional's declaration |
| M03-A07-02, P02-A05-01 | The package-fit declaration carries no priorities | Producer change |
| D04-02 | The profile declaration has no opportunities field | Producer change |
| M01-03, BP03-07 | No server source supplies suggested outcomes or their reasons | New capability |
| ADD-30 | No explicit-translation capability exists | New capability |
| M07-A05-01, M07-A05-02 | Experience chrome is not translated for ten locales (a stated English fallback is shown) | Translation work (AI-written per the Founder's earlier decision) |
| D12-04, COMP-07 | Attachment ingestion: deferred by the Founder to a separate backbone contract | Deferred, never PASS |

## 6. Evidence still to be produced (not exceptions, not run)

Real-browser and real-device checks (320 px reflow, zoom, mobile keyboard, contrast, focus, target size, keyboard-only jigsaw), manual assistive-technology review, the synthetic-customer measurement run for the 2-tap, 30-second and 60-second thresholds (any paid or live element needs separate authority), the journey acceptance pack, live evaluated locale and code-switching runs, provider billing evidence for media delivery cost, and the WP6 parity run that would activate any retirement. Retirement controls are built and inactive; nothing is retired.
