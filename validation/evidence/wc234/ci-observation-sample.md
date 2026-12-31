# CI observation sample (15 pull requests after #774)

Founder instruction, 31 December 2026: observe **15** pull requests after #774 (the first post-WC-233 benchmark) and record the five measures below. Pull requests are
processed concurrently as normal; **no sequential rebasing or merging is required to raise evidence reuse**, no further CI optimisation is authorised, and no security or
validation control is weakened. Nothing new is built to measure this: every figure comes from the GitHub run records. PR #785 is paused and is not counted until it is
authorised and processed.

## What is recorded for each pull request

| Measure | Definition |
|---|---|
| CodeQL | The longest of the three CodeQL jobs, and whether CodeQL finished after every other job of the run (critical path = YES), for the pull request run and the `main` run; the `main` run section also lists the longest jobs |
| Eligible versus actual reuse | Eligible = gates the pull request itself ran (trusted evidence exists); actual = gates `main` reused. A gate the pull request did not run is not eligible ("no successful pull request result") |
| Reasons for invalidation | The verifier's recorded reason for each eligible gate that was not reused |
| Additional validation | Gates run again on `main` because evidence was invalidated (with the job time), and extra pull request CI runs caused by rebases or later pushes (count and wall time) |
| Pre-check and hosted failures | Local preparation failures (reason each) and non-success hosted pull request runs (reason, wall time, cause class), so failures are separated from validation that was necessary |
| Elapsed | Pull request opened to merged (this includes the Founder's review and waiting time, which are not separated in the run records); pull request CI wall time of the run on the merged head; `main` CI wall time |

## Sample

| # | PR | Opened to merged | PR CI (merged head) | PR CI runs (all heads) | `main` CI | CodeQL max, PR run / `main` run | CodeQL on critical path | Eligible / actual reuse | Invalidation reasons | Additional validation on `main` |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | #776 dependency advisories | 29 m 46 s | 10 m 23 s | 1 | 15 m 18 s | 337 s / 277 s | no / no | 1 / 1 (web) | none | none |
| 2 | #777 testing protocol | 51 m 23 s | 8 m 23 s | 4 (success, cancelled, failure, cancelled: 28 min wall; later pushes after rebases) | 6 m 13 s | 293 s / 279 s | no / no | 5 / 5 | none | none |
| 3 | #786 BP race test fix | 31 m 40 s | 7 m 7 s | 1 | 6 m 17 s | 249 s / 286 s | no / no | 3 / 3 (business-platform, professional-runtime, web) | none | none |
| 4 | #779 agent instructions and boundary | 52 m 43 s | 7 m 25 s | 3 (success, cancelled, failure: 19 min wall) | 9 m 16 s | 300 s / 318 s | no / no | 5 / 2 (constitutional-engine, ai-runtime) | "the merged tree changed an input of the gate since the pull request head" for business-platform, professional-runtime, test-web (a Business Platform test file changed on `main` through #786 after the head was built) | business-platform .NET job 6 m 16 s, web 3 m 01 s, professional-runtime 1 m 41 s |
| 5 | #778 synthetic tenant label | open | | | | | | | | |
| 6 | #775 qualification evidence | open | | | | | | | | |
| 7 to 15 | not yet merged | | | | | | | | | |

Notes on rows 1 to 4: all `main` runs succeeded. Gates the pull request did not run were never eligible and are not counted as a loss. The first row's 15 m 18 s `main` run
includes the Business Platform and other gates running in full because #776 changed only web dependencies and ran only the web gate on its pull request.

## Merge (`main`) run

| PR | `main` run | Duration | Longest jobs (seconds) | CodeQL vs the rest |
|---|---|---|---|---|
| #776 | 52913227841 | 15 m 18 s | runner-supply full validation runner 426; .NET business-platform 378; CodeQL python 277 | not the longest job; a dependency change rebuilds the validation runners |
| #777 | 52916583154 | 6 m 13 s | CodeQL csharp 279; CodeQL python 245; CodeQL javascript 222 | **the three longest jobs**, because every eligible test gate was reused; the run still ended 45 s after CodeQL did (release and publish steps) |
| #786 | 52921159922 | 6 m 17 s | CodeQL csharp 286; CodeQL python 228; CodeQL javascript 179 | **the three longest jobs**; the run ended 28 s after CodeQL did |
| #779 | 52922272983 | 9 m 16 s | .NET business-platform 376; CodeQL python 318; CodeQL csharp 275 | not the longest, because invalidated evidence made the .NET gate run |

When evidence is reused, CodeQL becomes the longest compute job of the merge run, but only 28 to 45 seconds of the run is attributable to it, because the release and publish steps follow. That is the measured critical-path contribution; it is recorded, not acted on.

## Pre-check failures (local preparation, before a pull request is opened or updated)

These stop in seconds, before anything expensive starts. The count is per sampled pull request.

| PR | Failures before preparation passed | Reasons |
|---|---|---|
| #776 | 0 | none |
| #777 | 3 | (1) the Python preflight image I had removed during disk clean-up was missing (my error, worked around with `WAOOAW_PREFLIGHT_PYTHON_IMAGE`); (2) commit message footer lacked a leading blank line (commitlint); (3) "delivery ledger lacks merged pull requests #776" (generated state out of date after `main` moved), plus one push refused by the pre-push hook until preparation named `--update-pr` |
| #786 | 0 | none (a later merge conflict after #777 needed a rebase and a state refresh) |
| #779 | 1 | the same stale-state ledger check after #776 merged |

Pre-check reasons seen on the open pull requests so far (not yet counted until they merge): commit subject type `style` refused; commit without a Work Contract reference ("COMMIT_TRACE_MISSING"); csharpier format on 3 files; "tracked worktree changes must be committed before PR preparation"; missing generated-state refresh.

## Hosted pull request CI failures and cancellations

| PR | Non-success runs (wall time) | Reason | Cause class |
|---|---|---|---|
| #776 | none | | |
| #777 | failure, 7 m 36 s (run 52911927837) | Dependency vulnerability scan failed on the new ws and js-yaml advisories, and the QA campaign failed downstream | external (advisories published after #774); fixed by #776 |
| #777 | cancelled, 7 m 19 s and 4 m 53 s (runs 52910312392, 52914871939) | superseded by a newer push; the first was cancelled in "runner-supply / Supply typescript validation runner" | rebase and re-push |
| #786 | none | | |
| #779 | failure, 7 m 31 s (run 52915599882) | `Wc229AutonomousEventTests...RaceForIt` failed (a test used non-hex trigger identities) and the QA campaign failed downstream | flaky test; fixed by #786 |
| #779 | cancelled, 4 m 24 s (run 52920086124) | superseded by a newer push | rebase and re-push |

Added wall time from non-success runs: #777 about 20 minutes, #779 about 12 minutes. None of it was caused by the pull request's own content.

## Reading the data so far (4 of 15; not a distribution)

- **CodeQL** ran 4.2 to 5.6 minutes per run, in parallel, and finished before the end of every run examined (eight runs). In the two merge runs where all eligible test gates were reused it was the longest compute job, yet contributed only 28 to 45 seconds beyond the next step.
- **Reuse** was complete for the eligible gates in three of four merges. The one partial case (#779) is the documented concurrency effect: another pull request merged a change to a gate's input between the head and the merge, so the verifier correctly refused the older evidence. That cost about 6 minutes of added `main` time.
- **Elapsed** time is dominated by review and waiting (opened to merged 30 to 53 minutes) rather than by CI (7 to 10 minutes on the pull request, 6 to 15 on `main`).

The conclusions will be drawn at 15 pull requests, not before.
