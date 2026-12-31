# Dot testing expenditure

A separate record for what the Dot's testing spends, so it is never mixed with the engineering evaluation ledger
(`scripts/professional_evaluation/spend_ledger.v1.json`, which the Dot's Demo turns are **not** written to). It reuses what the platform already
measures instead of adding a meter: every model turn in Demo runs through the platform's own metering and per-customer allowances (billing-engine
credit guard and usage records), so **the platform's usage figure for the synthetic customer is the authority for cost**; the Dot's turn count is the control.

## Rules

1. **Ceilings are maxima, not targets** (Founder, 31 December 2026, provisional, recalibrated after five independent testing activities): exploration 5, DMA trial and profiling 25, direct hiring and induction 25, trial-to-hire 15, professional intelligence and active employment 40, targeted defect retest 10 model turns per run. They are set in `instructions.v1.yaml`; no runtime limit is changed.
2. **The Dot counts and reports every model turn it sends** in each run (the final report in `START-HERE.md` step 8). A run that reaches its ceiling stops.
3. **PIE adds one row per run below** from the Dot's report, and reconciles it with the platform's usage figure for that customer where the app shows it (billing and usage views of the customer; the Founder's screens). A difference of more than one turn is recorded as a finding, not corrected silently.
4. **Programme cap.** The Founder sets one INR figure for the Dot's testing; until it is recorded here (**AWAITING FOUNDER**) the only cap is the turn ceilings above. At the recorded evaluation rate (about INR 0.6 to 0.75 per turn including a judge Demo does not run; an unmeasured upper estimate) one pass of every instruction at its ceiling is 120 turns, roughly INR 75 to 90. PIE replaces this estimate with the platform's measured cost after the first five runs.
5. **Stop rule.** When cumulative recorded cost reaches 80% of the programme cap, PIE tells the Founder before the next run; at 100% no run starts.

## Cap and cost basis

| Item | Value | Source |
|---|---|---|
| Programme cap (INR) | AWAITING FOUNDER | to be written here by PIE on the Founder's written figure |
| Measured cost per turn in Demo | not yet measured | platform usage record for the synthetic customer, after the first run |
| Estimated cost per turn (upper) | INR 0.6 to 0.75 | `validation/evidence/wave1/wc228-expenditure-reservation.md`, section 1 |

## Ledger (append-only)

| Run | Date (UTC) | Instruction | Customer | Turns reported by the Dot | Ceiling | Platform usage figure (turns or INR) | Difference | Cumulative turns | Cumulative cost (INR) | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| (none yet) | | | | | | | | 0 | 0 | |
