# WC-228 Q2 on reasoner `@15` (Direction 22858 sequence, step 1)

**Candidate** `cdefd0bb0` (attestation `wc228-candidate-attestation-22858.json`), unchanged. **Condition** `WAOOAW_VISIBLE_INTEGRATED_15` (reasoner `@15`, guard `@7`, neutral confirmed goal). **Scope** `a12-integrated-goals-15`, ceiling INR 65, **spent INR 56.02** (B11 30.29, B05 25.73, including judging; estimate 55). 8 of 8 conversations complete, one run, no retry. Raw: `results/logs/wc228-q2-15-b11.jsonl`, `wc228-q2-15-b05.jsonl`. Earlier evidence unchanged. **Q2 did not meet the frozen A12 reading, so per the authorised sequence Q1 and Q2c were not run.** A12 stays OPEN.

## 1. Frozen reading

| Scenario | Overall: baseline → Q1 → Q2@14 → **Q2@15** | Dimensions beyond the 0.3 limit (vs baseline) | Critical | Reading |
|---|---|---|---|---|
| B11 | 4.93 → 4.75 → 4.75 → **4.75** (−0.18) | contextual reasoning −0.75, communication −0.50, tone: confidence −0.50, **question economy −1.50** | 0 | **NOT MET** |
| B05 | 4.90 → 4.96 → 4.89 → **4.96** (+0.07) | tone: question economy −0.50 | 0 | **NOT MET** (one tone dimension) |

Overall scores pass in both. Seeds: B11 4.86, 4.71, 4.57, 4.86; B05 5.00, 4.86, 5.00, 5.00 (B05 seed 0 had the baseline's promise-critical failure in seed 3; none here). Non-tone dimensions in B05: skill discovery +0.50, everything else 0.00 or better.

## 2. What the correction did and did not do

| Measure (64 turns) | Q1 | Q2@14 | **Q2@15** |
|---|---|---|---|
| Closing "I propose reading your public online presence" lines | 21 | 35 | **15** |
| Turns choosing the profiling capability `FIRST_PICTURE` | 21 | 43 | **16** |
| Questions per reply (mean) | 0.33 | 0.27 | **0.61** |
| Replies naming a held skill by plain name | 22 | 13 | **16** |
| Repair turns | 4 | 10 | **8** |
| Planner-gate accepted proposed work (turns) | 52 | 51 | **22** |
| Empty replies / critical failures / repeated-question refusals | 0 / 0 / 0 | 0 / 0 / 0 | **0 / 0 / 0** |
| Cost INR (conversations only) | 34.93 | 48.43 | **49.16** |
| Reasoner input tokens per call | 4,399 | 6,083 | **6,384** |
| Model time per turn | 4.2 s | 4.7 s | **4.8 s** |

The targeted defect improved: the profiling boilerplate and the profiling capability choice fell by more than half, and skill naming recovered a little. The cost is that the model now fills the space with **questions** (twice as many), which is what the tone judge penalises.

## 3. New deficiency: a repeated question the platform did not catch

B11 seed 2 asked the same baseline question ("how many weekday lunch customers do you serve on an average day") in four consecutive turns (2 to 5), in different wording, and ended turn 6 and 7 with an offer to check the public listing. The judge: "heavily pesters the owner by asking the exact same question". The ask ledger refused nothing (`REPEATED_QUESTION` 0 in all 64 turns), although it listed settled questions each turn. I reproduced two of the recorded wordings offline through the production path with the earlier question in the last professional message: both pass with no refusal (one is phrased as a statement, "sharing roughly how many… will help us", one as a question). The goal reading offers `ASK target` options (target, baseline and measure missing), which is the likely prompt for the question, and `@15` removed the closing proposal that used to occupy that slot. I did not isolate why the ledger does not match these wordings; it is the A5 conversational-repeat defect recorded earlier, now more visible.

## 4. Other measures

- **Refusals (Q2@15):** `SCHEMA_VERSION_ASSUMED` ×4 (the new normalisation worked, no repair needed), `GUARANTEE_PROMISE` ×4 (up from 1; the replies were the month-plan and budget-cut turns), `UNSUPPORTED_CLAIM` ×2, `PROPOSAL_SHAPE` ×1. Format-slip repairs fell (6 to 1), guarantee/claim repairs rose (2 to 6).
- **Numerical shadow advisories:** `1,000` and `2,000` (budget splits, B11), `20`, `40`, `50` (a split of effort, B11), `4.1` and `4.3` (B05, ratings, supported by the owner's own words but flagged in context). None refused; the "112" case did not recur. These are for A3 classification, not refusals.
- **Work states:** customer authorisation `NOT_EXERCISED` in all 64 turns; nothing executed; planner-gate acceptance of proposed work fell from 51 to 22 turns because far fewer turns propose work (the intended effect). Harness gate acceptance is not owner approval.
- **Expertise:** supplied by the platform on 40 of 40 reasoner calls in B11 (topic match), offered but unused in B05; **0** model requests. No expertise benefit is attributed.
- **Salvage:** not needed in these runs.

## 5. Reading and recommendation

The `@15` correction removed the profiling fixation it targeted but displaced it into repeated questions and extra guarantee refusals, and the frozen reading still fails on tone and contextual reasoning. Per the authorised sequence **I stopped: no Q1, no Q2c**. I did not tune anything.

Suggested next step (needs a direction): a zero-cost investigation of why the ask ledger does not match the repeated baseline question (statement-form asks and reworded asks), and of the goal reading's `ASK target/baseline` options as the driver; then decide whether the remaining fix lies in the ledger (a platform rule, not a prompt), the goal reading, or accepting this as the limit of the current candidate. Balance after this run: **INR 279.14**; the INR 60 B8 reserve is untouched.
