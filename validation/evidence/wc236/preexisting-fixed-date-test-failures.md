# Pre-existing fixed-date test failures (recorded separately; not part of WC-236 and not repaired here)

Observed 1 January 2027 while running neighbouring tests for the diagnostic batches. They do not import or depend on any `test_wc236_diag_*` or `Wc236Diag*` file, and no product source changed.

| Suite | Failures | Observed cause | Confirmed |
|---|---|---|---|
| `tests/professional-runtime/test_conversation_execution.py -k trial` | 12 failed (HTTP 409 on start), 230 deselected | A fixture carries a fixed mandate `deadline` of `2027-01-01T00:00:00Z` (line 443), which the container clock has now passed. WC-235 fixed the shared fixture of `test_conversation_execution.py` the same way on 31 December; this instance is a further literal | Cause inferred from the literal and the date; not isolated by a run |
| `tests/billing-engine/test_wc220_end_hire.py` | 3 failed, 80 passed, 3 skipped in the same Billing run | Assertions compare a fixed 2026-12-18 date with the real clock | Reported by the batch 3 run; not isolated |

Handling: kept out of WC-236. No repair exercise is started. They should be fixed by making the dates relative to the clock in a separate, small correction when the Founder chooses; they are not a qualification signal for any WC-236 requirement, but they must be green before WC-236's consolidated qualification run, otherwise that run fails for a reason unrelated to the work.
