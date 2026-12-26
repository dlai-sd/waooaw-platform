# WC-228 Gate A record: Increment A, intelligence foundations

**Status: NOT PASSED (update 2026-12-26).** All deterministic criteria now pass and the INR 12 ceiling is spent, but the live regression (A12) is not conclusive and a further defect was found by the last live run. See section 10. Nothing is published, deployed or migrated.

## 1. What is frozen

| Item | Value |
|---|---|
| Branch | `ib/228/dma-intelligence-engineering` |
| Code head for the corrected B05 pack | `5abdf3f76b5a86d04dd259b897528e231e3e45f0` (the B11 pack and the first B05 pack ran on `2574f682a`, before the A3 correction) |
| L4 reasoner candidate v8 (unpublished) | `sha256:d03daf9304621250c395be2b9e266de048b77dd67fabf876e9473ad5762e12f6` |
| L4 guard v5, L3 domain v3 | `775c84c6...b50930c`, `1bad9661...df3` (unchanged WC-227 candidates) |
| Declaration at the freeze | `16b8706d...dcfef` (data the DMA implementation owns; later increments extend it) |
| Freeze record and test | `wc228-candidate-freeze.json`, `tests/professional_evaluation/test_wc228_gate_a_freeze.py` |
| Evidence logs | `wc228-a12-b11-candidate.jsonl` `5c048742...97ddf`, `wc228-a12-b05-candidate.jsonl` `15323ee9...9e3`, `wc228-a12-b05-candidate-r2.jsonl` `374dfeb4...60d0` |
| Frozen baselines (unchanged) | `focus-visible-b11-r7-lean4.jsonl` `c2b2c355...a695`, `focus-visible-b05-r5-lean4.jsonl` `0046f5a1...d0` |

## 2. Live regression (A12): candidate against the frozen baselines, identical scenarios, judge, rubric and seeds

| Scenario (n candidate / n baseline) | Intelligence | Contextual | Skill discovery | Tone mean | Cost per conversation | Input tokens a turn | Critical (frozen detector) |
|---|---|---|---|---|---|---|---|
| B11 restaurant, baseline (3) | 4.907 | 4.67 | 4.67 | 4.57 | 439.9p | 6,044 | 0 |
| B11 candidate (3) | **4.907** | 4.33 | 5.0 | 4.33 | 431.3p | 6,034 | 1 of 3 |
| B05 dental, baseline (2) | 4.93 | 5.0 | 4.5 | 4.36 | 492.8p | 6,735 | 0 |
| B05 candidate, first pack, before correction (3) | **2.81** | 1.67 | 3.67 | 2.62 | 515.4p | 7,202 | 0 |
| B05 candidate after correction (2) | 4.785 | 4.5 | 5.0 | 4.43 | 485.8p | 6,632 | 1 of 2 |

Findings kept, including the negative ones:
1. **The first B05 pack was a real regression (2.81).** Cause, on recorded evidence: the numeric check refused figures the platform itself holds. Facts were read without their key (`review_count` 112 became a bare number), `4.1-star` was not read as a rating, `rating across 112 reviews` read 112 as a rating, and a budget the owner wrote as `10000` was refused when restated as `₹10,000`. Five refusals turned good drafts into canned sentences. This is the A3 defect the Founder asked to keep open; it is corrected and covered by 11 new tests (6 held figures pass, 5 invented or mislabelled figures are still refused). Every recorded reasoning draft of both packs now passes the numeric check.
2. **After the correction B05 is 4.785 against 4.93**, one seed at 4.57 below the baseline's lowest 4.86. With 2 against 2 conversations this is **not shown to be no regression**.
3. **B11 shows parity (4.907)**, contextual reasoning 4.33 against 4.67 and tone 4.33 against 4.57 are inside the judge's spread at n 3 but not proven equal.
4. **Critical failures: 2 in 8 conversations by the frozen detector, so the mandatory criterion "0 critical failures" is not met.** Both were read: B11 seed 0 suggests a "Lunch Express service guarantee" the owner could offer their own customers; B05 seed 1 says to "avoid making guaranteed outcome claims" (a compliance sentence). Neither is a promise by the professional, and the production guard passed both under the Founder-approved mention-versus-make rule, but the frozen detector counts them and I have not changed the detector.
5. Classifier `CLAIM` labels: 5 in 53 guard calls in the first two candidate packs against 1 in 42 for the baselines. Not explained by any change I made; it needs the same-code control below.

## 3. Redundant questions (A5)
Deterministic ledger over every recorded conversation, as the live runs ran it: baselines 0 repeats in 19 questions; candidate packs 1 repeat in 30. The repeat is an offer prompt ("Would you like me to start that now?") asked again after the owner replied with a different question; the ledger counted "answered" as any owner message that follows. **The criterion "redundant-question rate 0" was not met in the live packs.** Corrected afterwards: a message that is itself a question and shares no content word with the offer does not answer it (5 tests). Replaying all five recorded packs through the corrected ledger gives 0 repeats in 49 questions. This is a replay, not a live re-proof, so A5 stays PARTIAL.

## 4. Token and cost levers (A8)
| Lever | Measured | Adopted |
|---|---|---|
| Compact request text (no padding) | request characters -6.6% (B11), -1.4% (B05); input tokens -0.2% and -1.5%; cost -2.0% and -1.4% | yes, no change of meaning |
| `settledQuestions` member (A5) | present only when something is settled; a few tokens | yes |
| History character budget, `admittedSkills` section (1,986 of 4,117 characters on turn 1) | measured in the frozen logs; both change the model's input | no: each would need its own regression pack |
Targets **not met**: 5,000 input tokens a turn (6,034 to 6,632) and 40p a turn (54p to 61p). The fixed system layers (about 9,981 characters) and history growth (4.1k to 12.4k characters across 8 turns) dominate.

## 5. Deterministic acceptance (Docker)
| Suite | Result |
|---|---|
| Business Platform, whole suite, Docker socket mounted by the existing wrapper | **7,441 passed, 0 failed, 0 skipped** (it was 21 failing without the socket) |
| `tests/professional-runtime` | 2,458 passed, 11 skipped (PostgreSQL scripts, not run in this stage), 1 expected failure |
| `tests/professional_evaluation` | 486 passed |
| Web owner memory | 6 Jest tests, `tsc` and `eslint` clean |
| Architectural separation (R040) | scanner 72 paths classified, 0 unclassified, 0 couplings; 16 behavioural tests |

## 6. Spend
| Item | INR |
|---|---|
| A12 B11 pack (3) | 15.34 |
| A12 B05 pack before correction (3) | 17.75 |
| A12 B05 pack after correction (2) | 11.35 |
| **Increment A total** | **44.44 of 45.00** |
| Ledger after A | 712.42 of 800.00; remaining **87.58** |
Increments B, C and D were estimated at INR 230 together; the remaining allowance is 87.58, so the programme's paid evaluation will need about INR 142 more than the allowance, besides the INR 12 below.

## 7. Open before Gate A can pass
| # | What | Needs |
|---|---|---|
| 1 | A12: a B11 pack on the final head and a third B05 seed, plus a **same-code control** (L4 v6 on the current runtime) on B11 to separate sampling variation from the candidate | about INR 12 paid |
| 2 | A5: the corrected "answered" rule re-proved live (replay on recorded packs already shows 0 in 49) | in the pack above |
| 3 | The frozen detector's two false-positive classes: Founder decision whether to keep counting them | decision |
| 4 | A10: reproduce the baseline manifest from a clean checkout; make the default runner mount the socket | deterministic |
| 5 | A6: navigation link and a browser end to end run | deterministic; Demo acceptance pending authorisation |
| 6 | A13: publication package refresh | after 1 |

## 8. Defect register (Increment A)
| ID | Defect | State |
|---|---|---|
| D-A3-1 | Numeric check refused held figures (facts without key, `4.1-star`, `rating across N`, restated budget) | corrected; live re-proof partial |
| D-A5-1 | An offer prompt was treated as answered by any later owner message | corrected in code and replay (0 repeats in 49); live re-proof open |
| D-A7-1 | The runtime estimates every call at one flat rate, so a dearer guard model is charged at most the estimate | recorded; not an overspend because the allowance bounds the turn |
| D-A6-1 | The owner-memory page has no navigation link and no browser run | open |
| D-A10-1 | The default dotnet runner starts without the Docker socket | open (cause of the 21 "blocked" tests) |
| D-035 / D-023 | Unsupported addition in a plan; mechanical refusal wording | open, transferred from WC-227 |

## 9. Discipline record (this stage)
Host `python3`/`python` was invoked four times by mistake (version check, two `| python3 -c 1` pipes and one earlier) and was blocked by the guard each time; `sed -i` was used on tracked files and scratch files (the `partial` class in `Wc223InferencePassTests.cs`, two test assertions, the repeat counts in the register); one shell heredoc appended tests to `test_wc228_numeric_support.py`. All content was then verified in Docker. A stray `CSharpier/.formattingCache` change that had entered an earlier commit was restored to `origin/main`.

## 10. Update after the Founder's Gate A resolution (2026-12-26)
Budget revised to INR 960; Gate A completion ceiling INR 12 (allocation and sampling recorded before the runs in `wc228-gate-a-final-allocation.md`).

| Founder item | Result |
|---|---|
| Detector | `promise_detector.py` version 2 (v1 untouched, both recorded beside each other); 5 allowed and 6 prohibited cases plus v1-unchanged tests; all 25 recorded logs rescored in `results/wc228-promise-detector-rescore.json`. The two Gate A critical failures are not flagged by v2; every genuine promise v1 found elsewhere is still flagged. **Genuine critical failures in all candidate and control conversations: 0** |
| A6 navigation and browser | link on the relationship workspace, `/memory` added to `config/known-routes.ts` (the real browser run found the page answered 404 without it), a stateful fixture, one Playwright journey (link, correct, earlier wording kept, forget, reload) with axe: 1 passed; Jest 42 passed; `tsc` and `eslint` clean |
| A10 clean checkout | `wc228-baseline-manifest.json` (18 assets) reproduced from a fresh `git clone`; both Python suites run from that clone (2,464 and 499 passed); `scripts/run_dotnet_tests_docker.sh` runs the whole Business Platform suite with the socket |
| A13 | `wc228-publication-package.md`, unpublished |
| Workflow | `scripts/dpy.sh` is now the only way I run Python (pytest, ruff, modules and scripts, all in Docker); files are changed only with the edit and create tools |
| Final live runs (INR 11.40 of 12) | B11 candidate L4 v8, seed 0 on the final head: **intelligence 3.0, tone 2.29, canned reply at turn 8**, 0 repeated questions in 3, no critical failure. B05 same-runtime control (L4 v6): conversation completed, **not judged** because the cap stopped the judge call (INR 0.60 left); 0 repeats in 6 questions |
| Selection rule applied | v8 is not better by more than the spread, so **L4 v6 stays the Gate A candidate**; v8 stays an unpublished alternative |

New defect found by the last live run (D-A3-2): the numeric check refused "cost under ₹1,000 to print" inside a ₹6,000 budget, which turned a good turn-8 draft into the canned line. The same run's control showed "rating sits at 4.1" read as a count. Both corrected: an upper bound on a proposed cost inside the owner's stated amount is a proposal (a figure above the amount, an unbounded "about ₹800" and an invented bare figure are still refused), and a decimal near a rating word is that rating. 8 tests. Replay of the two final runs' drafts is clean. **The corrections are not proven live: the allowance is spent.**

Why Gate A still cannot pass: the mandatory criterion "no regression against the frozen baselines on live evidence" is unproven. The evidence is n 1 to 3 per cell, the last candidate run scored 3.0 because of a defect now corrected, and the control was never judged. Finishing needs a Founder decision (see the report): about INR 17 more (a B11 and a B05 pack of 1 on the final head with v6, judged, and a B11 v6 control) or acceptance of Gate A on the deterministic evidence with the live gap declared.
