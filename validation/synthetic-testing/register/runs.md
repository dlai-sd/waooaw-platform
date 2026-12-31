# Testing run log

One line per run, newest last. A run is one execution of one instruction in `../instructions.v1.yaml` by one tester.
Record it even when it was blocked or stopped; a stopped run with its reason is evidence.

| Run | Date (UTC) | Tester (PIE or Dot) | Repository commit read at Step 0 (full hash) | Founder's sentence (verbatim) | Instruction | Customer | Start state | End state | Outcome (PASS, FAIL, BLOCKED, STOPPED) | Defects raised or retested | Budget used (model turns, sign-ins) | Evidence |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R-0001 | 31 Dec 2026 | PIE | not applicable (no Step 0 yet) | not applicable | sign-in qualification (WC-234, not one of the five instructions) | customer-A, customer-B | A registered, B hire ACTIVE | unchanged | PARTIAL, see report | none | 0 model turns; 5 sign-ins per customer and 1 wrong password (before the 3-per-run limit existed) | `validation/evidence/wc234/qualification-report.md` |
| R-0002 | 31 Dec 2026 | Dot (reported by the Founder; not PIE-verified) | not recorded | not applicable | supervised authentication (Q01, Q02) | customer-A | registered | unchanged | PASS as reported | none | 0 model turns; sign-ins not reported | Founder's report; no evidence file held by PIE |
