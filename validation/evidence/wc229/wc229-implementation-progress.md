# WC-229, WC-230 and WC-231 implementation progress (living register)

Status is requirement-level and honest: code written, verified, qualified, admitted and activated are distinct. Nothing here is qualified, admitted or activated. Consolidated T1 to T4 Docker programme has not yet run.

| Item | Contract | State | Evidence | Notes |
|---|---|---|---|---|
| EM-1 strategic plan and traceability | WC-229 R054 | DONE (plan authored) | `wc229-strategic-implementation-plan.md`, `registers/strategic-plan-traceability.csv` | 69 stories and 77 requirements mapped |
| EM-1a 42 obligation failure specifications | WC-229 R054 | DONE (specifications; tests not built) | `EM1-*` rows in `registers/csa-acceptance-traceability.csv` | not claimed implemented |
| WC230-S01 immediate termination, second-precision pro rata | WC230-R001 | IMPLEMENTED_UNVERIFIED_IN_CONSOLIDATED_PROGRAMME (core), behind `WC230_LIFECYCLE_CONFORMANCE` default off | `payment/lifecycle.py` `_terminate`; `customer_billing_routes.py` preview; `tests/billing-engine/test_wc230_termination.py` (6 cases passed in a scoped Docker run with the existing lifecycle suites: 57 passed) | The scoped run was a T0/T1 dependency check, not the consolidated programme. Customer election API not exposed (continuation election is counsel-gated; absent choice terminates) |
| WC230-S02 election | WC230-R002 | PARTIAL: service parameter `keep_to_period_end` exists; no API field; counsel gate | same | API exposure deferred behind the counsel answer on lawfulness |
| All other stories | all | NOT_STARTED | register | next executable work: WC230-S03/S04/S06/S07, WC-231 migration series, P6.8 spike harness |

Next executable work: WC-230 S03 (credit refund), S04 (skill removal), S06, S07 (credit notes and cost records), S08, S10; WC-231 S01/S02/S12 migrations and payload write path; P6.8 synthetic spike.
