# WC-229 / WC-230 / WC-231 consolidated verification and PR readiness report

Bound to closure candidate 3, `719153be7` (tag `wc229-closure-candidate-3`). This report is committed after it as a documentation-only change; the productive tree (`src`, `infrastructure`, `scripts`, `web`) is byte-identical to candidate 2 and, apart from test corrections, to candidate 1.

## 1. Candidate record
| Candidate | Commit | What it is |
|---|---|---|
| Retrospective implementation-closure baseline | `a9a61794c` | recorded by the Founder |
| 1 | `6bb2f41cd` | implementation closure: all authorised, dependency-cleared implementation |
| 2 | `c1ac74280` | 1 plus the test-side corrections of round one |
| 3 | `719153be7` | 2 plus one missing `using` in a new test file (found because candidate 2 did not compile; I tagged it without compiling) |

Rounds: round 1 on candidate 1; final regression on candidates 2 and 3. No productive code changed after candidate 1.

## 2. Results on candidate 3
| Suite | Result | Line / branch coverage (threshold 90 / 80) |
|---|---|---|
| Professional runtime | 2880 passed, 14 skipped, 1 xfailed | 92.3 / 84.8 |
| Digital marketing agent | 1708 passed | 95.8 / 88.6 |
| AI runtime and trust layer | 603 passed | 95.3 / 85.7 |
| Business platform (including real PostgreSQL containers) | 7725 passed | 90.01 / 80.98 (passes, with very little margin) |
| Billing, non-PostgreSQL | 1320 passed, 3 failed | not a gated service |
| PostgreSQL init chain (all migrations, funded reserve and settle, shared-cost exposure) | 32 passed | |
| Parity gates | strict .NET build, both mypy-strict runs except trust layer, both OpenAPI lints, forbidden-responses lint, pipeline contracts, WC-124 gate, web gate (tsc, eslint, jest, coverage): all pass | |

Python suites ran on candidate 2 (identical productive tree); BP and the parity gates ran on candidate 3.

**Baseline comparison.** Measured on `main` only for the professional runtime: 92.2 / 84.5, against 92.3 / 84.8 now. The other services' baselines were not measured. Changed-code coverage was computed for round one (business platform, changed source files, 88.5 percent by raw cobertura line counts, which count nested classes twice and so are indicative only). The professional runtime first came in at 89.6 percent line because four runtime-module test files sat in a directory the gate does not measure; I moved those existing tests into the gated suite and added no low-value tests.

## 3. Defects and dispositions
| Id | Found in | Defect | Disposition |
|---|---|---|---|
| D1 | round 1 | professional runtime line coverage 89.6 percent | corrected: four existing test files moved into the gated directory (92.3 percent) |
| D2 | round 1 | runtime OpenAPI override lacked the reservation `mode` field | corrected earlier in the programme |
| D3 | round 1 | closure-simulation bindings stale after code changes | regenerated (deterministic, no inference) |
| D4 | round 1 | 3 shipped-format tests could not locate the definitions file | corrected (`RepositoryPaths`) |
| D5 | round 1 | existing format test asserted the shipped document had no definitions | corrected: asserts every shipped definition is well formed and fully verified |
| D6 | round 1 | one slot-window test published before its day (G-34) | corrected: the test sets its clock to the slot's day |
| D7 | round 1 | business-platform line coverage 89.93 percent | corrected by running the three format tests that had failed plus new recorder tests (90.01) |
| D8 | candidate 2 | new test file missing a `using`; BP did not compile | corrected in candidate 3 |
| Baseline | all | 2 billing `test_wc220_end_hire` failures; `test_wc172` shared-token test; 4 trust-layer mypy errors; DMA `N818` lint findings | present on `main`, not caused by this work, unchanged |

## 4. Security and governance
- Secret scan (gitleaks) over `origin/main..candidate 1`: no leaks. Bandit: no HIGH or CRITICAL findings in the gated services. Forbidden-responses lint passes (every new route declares 403).
- Dependency scans: .NET clean. Python and TypeScript scans did not run to completion in the local image (`pip-audit` missing; a missing node module in the TypeScript image); they run in CI.
- Process-control digests: `verify_process_control.py --check` printed no differences. Not refreshed because no digest-bound source was edited.
- No paid inference, deployment, activation, price activation or merge. Every gated item remains gated.

## 5. Image digests and reuse
| Image | Digest (first 12) |
|---|---|
| waooaw-platform-test-runner-full:local | `8be98e9136da` |
| waooaw-platform-test-runner-python:local | `d5ebcd43a9bf` |
| waooaw-platform-test-runner-dotnet:local | `da38c3463f09` |
| waooaw-validation-runner-dotnet | `2ccc11220bfd` |
| waooaw-validation-runner-typescript | `df42477e7ddf` |
| waooaw-validation-runner-python | `617dd2deb103` |

All verification used these existing local images. **Zero images were built**; every candidate ran in a throwaway worktree against them, so the cache hit rate was 100 percent. Test-runner Dockerfile fingerprint `855d9ae729104b77`. The PR pre-checks (`prepare_pr_body.sh`, which keys its cache on gate input and runner digests) and CI have not yet run, so cross-stage reuse is designed, not yet demonstrated. I did not rebuild or push images to a registry.

## 6. Efficiency
Round 1: five suites and the PostgreSQL harness started together (about 8 minutes wall clock for the slowest, the business-platform gate), the parity gates 4 minutes. Candidate 3: the BP gate 345 seconds, the parity gates 167 seconds. Full-suite reruns: business platform three times (the third was necessary), Python suites twice. Lesson applied: compile, then the affected tests, then the full gate.

## 7. Story and obligation status
See [wc229-story-reconciliation.md](./wc229-story-reconciliation.md) and its notes. 43 complete, 18 complete with a gated remainder, 7 gated, 1 governance artefact. 15 of 211 obligations traced individually, 196 inherited with source and acceptance bindings, none flagged but the gated P0.3. Judged professional quality (Q) is not shown by any of these tests; it needs the gated paid qualification (G-15, G-17, G-26, G-27).

## 8. Remaining gated or open
G-35 (funding order, recommended plan allowance, then lot, then continuity), declaration of a context definition (G-33), a source stating each undocumented channel limit, G-28, G-29, counsel and tax gates (G-10, G-25), activation and deployment gates.

## 9. PR readiness: not ready
1. `prepare_pr_body.sh --update-pr 769` has not run; it is the single PR-preparation path.
2. One commit subject on the WIP branch fails commitlint (`subject-case`). History is not rewritten; the PR branch needs a way to carry compliant subjects.
3. PR #769's head has 12 commits the WIP branch lacks; they need reconciling.
4. Pre-gates still to run once: platform-state refresh, pnpm audit, jest for touched web directories.
