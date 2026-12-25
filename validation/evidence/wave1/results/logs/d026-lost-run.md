# D-026: the lost B11 lean run (first failure, preserved)

- Run: B11, lean candidates (L3 v3, L4 v3, guard v2), 3 repetitions, with the tone reading, scope cap INR 441.87 + 17 = 44,186.65 paise.
- What happened: the program kept every conversation in memory and wrote its results only when the whole run finished. At the cap, a judge call (ceiling 80 paise) was refused with `ScopeCapExceeded`; the exception ended the program before anything was written.
- Observed: `professional_evaluation.budget.ScopeCapExceeded: a turn of up to 80.0 paise would pass the pilot cap of 44186.65 paise`; no output file existed.
- Spend recorded by the ledger: 42,486.65 to 44,122.42 paise = **INR 16.36**. No transcript, score, token record or cost split survived.
- Consequence: the expenditure stays on the ledger and counts against the budget; the evidence is unrecoverable; it is a harness failure, not a product result.
- Cause: persistence at the end of the run instead of after each paid conversation, and no resume path.
- Correction (attempt 2): each conversation is appended to `<output>.partial.jsonl` before it is judged, a run can `--resume` from that file, judging cost and tokens are recorded separately, and tests cover interruption at the judge, recovery without paying twice, a fully saved run costing nothing, and the command-line resume path.
