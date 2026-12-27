# WC-228 expenditure reservation — B8 and C7 first, then A12 and the corrected-candidate check

**Status:** recorded for the Founder. Nothing below is spent; no transfer is made. One transfer (T2) is requested for explicit approval.

## 1. Where the money stands (ledger `spend_ledger.v1.json`)
| | INR |
|---|---|
| Authorised budget / spent / balance | 960.00 / 752.79 / **207.21** |
| Increment ceilings remaining: B / C / D | 135.00 / 55.00 / 11.03 (**201.03**; INR 6.18 of the balance sits outside any ceiling) |
Measured rates: INR 5.0 to 5.9 per judged 8-turn conversation (regression scenarios); INR 4.6 to 5.2 per judged 7-turn goal conversation.

## 2. Reserved first (nothing else may draw on these)
| Reserve | Amount | Conversations it funds | From |
|---|---|---|---|
| **B8** independent domain evaluation (five businesses including an unseen one, two seeds each is the planning figure) | **INR 60.00** | about 11 to 12 | Increment B |
| **C7** independent skill evaluation | **INR 55.00** (all of C) | about 10 to 11 | Increment C |
| **Total reserved** | **INR 115.00** | about 21 to 23 | |
The reviewer's pack decides the real size. If it needs more than the reserve, the shortfall is stated before the run and the Founder decides; it is not assumed.

## 3. What is left to commit after the reserves
| Line | INR |
|---|---|
| Increment B after the B8 reserve | 75.00 |
| Increment D | 11.03 |
| **Available for A12 and the corrected-candidate check** | **86.03** |

## 4. Proposed commitments (after the reserves are recorded, as asked)
| Run | Design | Estimate (INR) | Charged to |
|---|---|---|---|
| **A12-4** | the corrected candidate on B05 and B11, 4 seeds each; frozen baselines topped up to 4 each (candidate 8, baseline top-up 3) | 55 to 65 | B (75.00 available; slack 10 to 20) |
| **Corrected-candidate goal check, 2 seeds** | the frozen goal scenario, corrected condition only (the original run's records stay the comparison, with the fixture change stated) | 9.2 to 10.4 | D (11.03; slack about 1) |
Total 64 to 75, inside the ceilings with **no transfer**. A12-5 (INR 75 to 89) would exceed B's available INR 75 by up to INR 14 and is **not** proposed unless the Founder approves a transfer that reduces a reserve; I do not recommend that.
A 4-seed A12 can show a large regression or parity within the observed spread, not a small effect; that limit is stated in the result, not hidden.

## 5. Transfer requested for explicit approval (not executed)
**T2: INR 4.00 from Increment B to Increment D**, so the corrected goal check can run three seeds (INR 13.8 to 15.6) instead of two. B's slack (INR 10 to 20 after A12-4 at its upper estimate) covers it without touching the B8 reserve. If not approved, the check runs two seeds within D and nothing moves. No other transfer is needed or requested.

## 6. Order of work once approved
1. Founder confirms the reserves (section 2) and decides T2.
2. Corrected goal check (D). If it shows a new critical failure, stop and report before A12.
3. A12-4 (B), on the frozen corrected candidate (`wc228-goal-defects-root-cause.md`), with the closure condition and the spread reported.
4. B8 and C7 on the reviewer's sealed pack, from the reserves.
