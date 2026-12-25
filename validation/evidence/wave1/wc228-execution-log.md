# WC-228 execution log

Append-only. Each entry: date, gate or story, what was done, evidence, status. Statuses: executed-pass, executed-fail, skipped, blocked, not run.

| Date | Item | Result | Evidence |
|---|---|---|---|
| 2026-12-25 | Branch `ib/228/dma-intelligence-engineering` created from `main` after PR #764 merged | done | git history |
| 2026-12-25 | Work Contract, requirement ledger (40 requirements), roadmap deviation row, Author Review | executed-pass | `work-contracts/WC-228-*`, `wc228-contract-author-review.md`, ledger validation in Docker |
| 2026-12-25 | Contract simulation pass 1 | executed-fail (2 defects) | `wc228-contract-simulation-pass1-FAIL.json` |
| 2026-12-25 | Contract simulation pass 2 after correction | executed-pass | `wc228-contract-simulation.json` |
| 2026-12-25 | Architectural separation check implemented (R040) with tests | executed-pass | `tests/professional_evaluation/test_wc228_architectural_separation.py` |
| 2026-12-25 | Ledger at start: INR 667.97 of 800; Increment A ceiling INR 45 authorised; B, C, D not authorised | recorded | `scripts/professional_evaluation/spend_ledger.v1.json` |
| 2026-12-25 | A1, A2, A3 (guard corpus, refusal wording by reason, numeric support); first numeric-support design was too permissive (two-step arithmetic accepted invented figures) and was tightened before commit | executed-pass | commit "guard corpus, refusal wording by reason, numeric support" |
| 2026-12-25 | A5 ask ledger and repeated-question refusal; A4 reconfirmation rule (Runtime side) | executed-pass | commit "ask ledger and repeated-question refusal" |
| 2026-12-25 | A11 Runtime-side identity and isolation tests | executed-pass | `test_wc228_identity_isolation.py` |
| 2026-12-25 | Docker run of tests/professional-runtime and tests/professional_evaluation | 2,888 passed, 11 skipped, 1 expected failure | session log |
| 2026-12-25 | Discipline: three commands in this work used host `python3` (a version check, an empty invocation, a print pipe) and one test file was appended by shell heredoc earlier; none changed any file's intended content; all results re-verified in Docker | recorded breach | this log |
| 2026-12-25 | Gate A: NOT passed. Remaining Increment A stories: A4 (BP part), A6, A7, A8, A9, A10, A12, A13 | open | `results/wc228-story-register.jsonl` |
