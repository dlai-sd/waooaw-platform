# Pre-existing fixed-date test failures (recorded separately; not part of WC-236 and not repaired here)

Observed 1 January 2027 while running neighbouring tests for the diagnostic batches. They do not import or depend on any `test_wc236_diag_*` or `Wc236Diag*` file, and no product source changed.

| Suite | Result | Cause | Confirmed |
|---|---|---|---|
| `tests/professional-runtime/test_conversation_execution.py -k trial` | 12 failed on the stale branch; **12 passed after merging main** (PR 802's fixture fix) | A fixed mandate `deadline` of `2027-01-01T00:00:00Z` in the fixture, passed at midnight. The branch had forked before PR 802 made the fixture relative to the clock | Confirmed by re-running on the merged tree, 1 January 2027 |
| `tests/billing-engine/test_wc220_end_hire.py` | 3 failed, 26 passed on the merged tree (`test_r056...[False]`, `test_t4_10...`, and one more) | Assertions compare a fixed 2026-12-18 date with the real clock | Reported by batch 3 and reproduced on the merged tree; cause not isolated |

Correction note: the first version of this record, and `diag-batch4-profiling-conversation.md` item 10, attributed the 12 Professional Runtime failures to a fixed-date literal still present on main. That was wrong: the tests were failing only because the branch lacked main's fix. The diagnostic tests ran against a tests directory that was behind main, but `src/` and `infrastructure/` were identical to main, so the diagnostic findings are unaffected.

Handling: the 3 Billing failures are kept out of WC-236 and not repaired here. They must be green before WC-236's consolidated qualification run, otherwise that run fails for a reason unrelated to the work.
