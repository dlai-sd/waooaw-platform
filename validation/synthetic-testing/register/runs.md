# Testing run log

One line per run, newest last. A run is one execution of one instruction in `../instructions.v1.yaml` by one tester.
Record it even when it was blocked or stopped; a stopped run with its reason is evidence.

| Run | Date (UTC) | Tester (PIE or Dot) | Instruction | Customer | Start state | End state | Outcome (PASS, FAIL, BLOCKED, STOPPED) | Defects raised or retested | Budget used (model turns, sign-ins) | Evidence |
|---|---|---|---|---|---|---|---|---|---|---|
| R-0001 | 31 Dec 2026 | PIE | sign-in qualification (WC-234, not one of the five instructions) | customer-A, customer-B | A registered, B hire ACTIVE | unchanged | PARTIAL, see report | none | 0 model turns; 5 sign-ins per customer and 1 wrong password (before the 3-per-run limit existed) | `validation/evidence/wc234/qualification-report.md` |
