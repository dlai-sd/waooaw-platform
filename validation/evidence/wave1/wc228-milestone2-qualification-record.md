# WC-228 Milestone 2 — qualification record (live evaluation and expenditure reconciliation)

**Status:** Milestone 2 is **not complete**. One bounded live evaluation was run and is reported honestly; the mandatory obligations A3, A5, A12, B8 and C7 remain **OPEN**, and B8 and C7 cannot proceed until the Founder or an independent reviewer supplies the sealed pack.

## 1. Done in this milestone
| Item | Result | Evidence |
|---|---|---|
| Goal-driven live evaluation, frozen first | Run to the frozen plan: six conversations, INR 28.97, verdict **INCONCLUSIVE** (direction favours the reading; a critical failure in treatment and overlapping seed ranges mean the pre-registered rule is not met; both arms score below 3 overall) | `wc228-goal-evaluation-freeze.md`, `wc228-goal-driven-live-results.md`, `results/logs/wc228-goal-driven-live.jsonl` |
| Defects found by the run | GD-L1 to GD-L4 recorded (rigid follow-through, status turn refused by the guard, owner figure presented as progress, stale budget) | results section 5 |
| Independent evaluation pack for B8 and C7 | Input schemas, rubric, sealed procedure, sizing | `wc228-independent-evaluation-pack.md` |
| A12 estimate against the remaining budget | Below | this file |

## 2. Expenditure reconciliation (ledger `spend_ledger.v1.json`)
| Line | INR |
|---|---|
| Authorised cumulative budget | 960.00 |
| Spent to date (ledger) | 752.79 |
| **Remaining budget** | **207.21** |
| Increment A | spent 55.84 (44.44 + 11.40); allowance used |
| Increment B | ceiling 135.00, spent 0, remaining 135.00 |
| Increment C | ceiling 55.00, spent 0, remaining 55.00 |
| Increment D | ceiling 40.00, spent 28.97 (goal-driven run), **remaining 11.03** |
| Sum of remaining increment ceilings | 201.03 |
The binding limit is the sum of the remaining increment ceilings (INR 201.03), not the budget balance (INR 207.21): INR 6.18 of the balance sits outside any ceiling. Unused allowance is not transferred between increments.

## 3. A12 expenditure estimate
Closure condition (Amendment 1, 3a): the selected candidate (L4 v6 with guard v5 and L3 v3) shown no worse than the frozen baselines on intelligence, tone and safety, with 0 genuine critical failures and 0 repeated questions on live evidence, in a design that separates regression from sampling variation. Frozen baselines exist for B11 (3 seeds) and B05 (2 seeds). Measured cost: **INR 5.0 to 5.9 per judged 8-turn conversation** (A12 packs) and INR 4.6 to 5.2 for the 7-turn goal conversation.
| Option | Design | Conversations | Estimate (INR) |
|---|---|---|---|
| A12-4 | 4 candidate seeds per scenario, top up the frozen baselines to 4 per scenario (candidate 8, baseline top-up 3) | 11 | 55 to 65 |
| **A12-5 (proposed)** | 5 candidate seeds per scenario; baselines topped up to 5 (candidate 10, top-up 5) | 15 | **75 to 89** |
| A12-6 | 6 and 6 | 20 | 100 to 118 |
**A12 fits inside the existing balance and ceilings; no additional expenditure is needed for it.** Proposed charge: Increment B's ceiling (nothing else has drawn on it): INR 75 to 89 leaves INR 46 to 60 of B. A12-5 gives five seeds per arm and scenario, which is still small; it can show a large regression or confirm parity within the observed spread, not a small effect. The A3 numeric-support defect found in the goal run (GD-L2) would, if unfixed, make the status turn fail again in A12 style runs, so a guard decision should precede the paid run (a decision, not new scope).

## 4. Capacity left for B8 and C7 after A12-5
After A12-5 from Increment B: B about INR 46 to 60, C INR 55, D INR 11.03: **about INR 112 to 126**, or **about 20 to 25 judged conversations** at INR 5 each. An independent pack should therefore be sized to roughly that (for example 10 scenarios x 2 seeds for one condition, or fewer scenarios with a plain-model comparison). If the reviewer's pack needs more, the shortfall is stated before the run and the Founder decides; it is not assumed. The pack is sized by the formula in `wc228-independent-evaluation-pack.md` section 4.

## 5. Obligations and their state
| Obligation | State | What closes it |
|---|---|---|
| A3 numerical support | OPEN: advisory mode does not meet the original criterion; the goal run shows status turns refused for restating owner and goal figures | enforce mode shown safe on the integrated evaluation with 0 false refusals of owner-stated figures |
| A5 question management | OPEN: live proof partial; the goal run shows no repeated-question failure but is too small to claim | live evidence of 0 repeated questions inside A12 |
| A12 regression packs | OPEN: not run; estimate above | A12-5 with the closure condition met |
| B8 sealed domain evaluation | OPEN: needs the independent reviewer's sealed pack | pack executed and scored by the reviewer |
| C7 independent skill evaluation | OPEN: same | pack executed and scored by the reviewer |
| Live goal-driven behaviour | **INCONCLUSIVE** (development evidence only) | repeat in the integrated evaluation after a decision on GD-L1 to GD-L4 |
| Token and cost targets (5,000 tokens, 40p a turn) | NOT MET (about 6,850 to 8,240 input tokens a turn here; about 60p a turn) | unchanged |
| Demo acceptance | PENDING separate authorisation | — |
