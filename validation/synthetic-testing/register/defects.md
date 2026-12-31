# Confirmed defects and independent retests

Classes are explained in `../README.md` (`ACCEPTANCE_DEFECT`, `EXPERIENCE_FINDING`, `INTELLIGENCE_FINDING`, `TESTER_LIMITATION`). Rows are append-only; a correction is a new row naming the one it corrects. A defect is added only when it has numbered reproduction steps. It is never deleted. Statuses, in order: `REPORTED`
(by the Dot or PIE), `CONFIRMED` (PIE reproduced it), `FIXED` (pull request merged and deployed), `RETEST_PASSED` or
`RETEST_FAILED` (independent retest by the Dot in a later run). `PIE_VERIFIED` is a separate column and never replaces the
independent retest. `TESTER_LIMITATION` rows record a limit of the testing tool, not of the application; they trigger no change.

| ID | Found (UTC) | Found by | Class | Repository commit read | Customer | Instruction | Summary | Reproduction steps (numbered) | Expected vs actual | Status | Fix (PR) | PIE_VERIFIED | Independent retest (UTC, run, verdict) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| (none yet) | | | | | | | | | | | | | |

## Known observations that are not yet defects

These come from the WC-234 qualification (`validation/evidence/wc234/qualification-report.md`). They are listed so nobody reports
them as new, not because they are confirmed customer-visible defects.

- A request to start sign-in without a CSRF token answers 503 `IDENTITY_DEPENDENCY_UNAVAILABLE`; the code name is misleading for a missing token. Expected behaviour, recorded as an observation.
- Session idle (30 minutes) and absolute (8 hours) expiry were simulated, not waited for; an independent run that meets a real expiry should record what happens.
