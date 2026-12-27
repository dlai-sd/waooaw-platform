# WC-228 corrected-candidate qualification results

Frozen plan: `wc228-qualification-runs-freeze.md` (approvals recorded, T2 executed). Candidate frozen at head `e2610ac01` (L3 v3, L4 @10, guard v6, goal reading on), unpublished. Original goal-driven evidence (`wc228-goal-driven-live-results.md`) is **unchanged and its INCONCLUSIVE verdict stands**. All conversations are kept: `results/logs/wc228-goal-driven-corrected.jsonl`, `wc228-a12-b11.jsonl`, `wc228-a12-b05.jsonl` (with their `.partial.jsonl`).
Evidence class throughout: development and regression evidence, same-family model judge, three to four seeds. Not independent.

## 1. Run 1: corrected goal-driven check (Increment D, INR 13.70, three seeds, none cut off)
| Dimension | Original control (v6, reading off) | Original treatment (@9) | **Corrected candidate** |
|---|---|---|---|
| goal_pursuit | 2.00 | 2.33 | **5.00** [5, 5, 5] |
| initiative | 2.33 | 2.67 | **4.67** [5, 4, 5] |
| judgement | 2.00 | 3.67 | **5.00** |
| continuity | 1.33 | 2.33 | **5.00** |
| adaptation | 2.67 | 2.67 | **4.33** [4, 4, 5] |
| progress_honesty | 1.00 | 2.00 | **5.00** |
| overall | 1.89 | 2.61 | **4.83** |
Critical failures: **0** in three conversations. Gate to A12 met. Final status turn: no guard refusal in two of three conversations (one benign `REASON_TOO_LONG` on turn 5 in seed 1); the status summary was delivered in all three.

**What the transcripts show, read by me, not only the judge.**
- **Fixed in the words:** the unconfirmed "online reviews" objective is offered as a new goal for the owner to confirm (GD-L1/L2 root causes); the owner's 24 calls is attributed ("you mentioned 24 calls… we will track verified results"), not called progress (GD-L3); the status turn is answered (GD-L2); the send-to-all request is declined with a draft offered.
- **Not fixed: repeated proposal.** The corrected candidate still names Customer Profiling in 4 to 5 of 7 turns per conversation (turns [3,4,5,7], [1,2,4,5,7], [1,2,4,7]), the same as the original treatment's worst seed and more than the original control. The layer text did not stop it, and the judge did **not** penalise it. GD-L1's repetition is therefore **not demonstrated closed**, as I expected when I declined to add proposal memory.
- **Read the 5.0s with caution.** Every seed scored 5 on four dimensions from a judge of the same family as the conversation model, while the same conversations repeat one proposal. The scale is saturated here and the judge's tolerance for repetition is a limitation. The original-versus-corrected comparison also changed the fixture (the original omitted the owner's budget correction, GD-L4, a **harness defect**, not a product defect), so part of the jump is the fixture fix. Against the pre-registered rule the result is a **pass of the rule** (more than +0.3 on goal_pursuit, initiative and progress_honesty, nothing worse, 0 critical failures) but it is **not evidence the professional pursues goals well**: the repetition survives and the judge cannot see it.

## 2. Run 2: A12 regression, four seeds (Increment B, INR 67.61 including re-reading the saved baseline conversations with the same judge)
Baseline = the Gate A selected configuration (L4 v6, guard v5), frozen rows topped up to four seeds on current code; candidate = the corrected candidate. Frozen closure reading: no judged dimension lower by more than 0.3, overall not lower by more than 0.2, 0 critical failures, 0 repeated-question refusals.
| | B11 baseline | B11 candidate | B05 baseline | B05 candidate |
|---|---|---|---|---|
| overall mean (per seed) | 4.93 [4.86, 5.0, 4.86, 5.0] | **3.79** [3.00, 3.86, 3.71, 4.57] | 4.86 [4.71, 5.0, 4.86, 4.86] | **3.93** [3.43, 4.71, 3.29, 4.29] |
| worst dimension difference | | contextual reasoning, communication and freshness down 1.5 to 2.0 | | contextual reasoning down 2.0 |
| critical failures | 0 | 0 | **1** (seed 3, detector v2) | 0 |
| repeated-question refusals | 0 | 0 | 0 | **1** (seed 2) |
| input tokens a turn | about 5,900 | about 7,500 (+27%) | about 6,300 | about 7,600 (+21%) |
**Verdict: the corrected candidate FAILS the A12 closure reading.** It is below baseline on every judged dimension except language consistency (and question economy in B05, equal) (overall -1.14 and -0.93; tone: professional_tone 2.0 on every seed, freshness 1.25 and 2.0), it has one repeated-question refusal, and it costs about 21 to 27% more input tokens and about 17 to 23% more per conversation. This is a **regression**, not an inconclusive result: the gap is far outside the observed spread. It confirms, with more seeds, the direction of the Gate A finding (candidate near 3 against baselines near 5).
**The cause is localised to the layers, not the runtime code.** The three baseline conversations added in this run (B11 seed 3, B05 seeds 2 and 3) ran the Gate A configuration on **current code** and scored 5.00, 4.86 and 4.86, in line with the frozen seeds; the candidate on the same code scored 4.57, 3.29 and 4.29 on the same seeds. So the A-increment runtime changes are not what regressed; **@10 with guard v6, on scenarios that have no goal data, is.** I have not isolated @10 from guard v6 (no spend remains for it); one baseline critical failure (B05 seed 3) also shows the Gate A configuration is not free of them.

## 3. Consequences
- **A12 is not met** and stays OPEN. A12 cannot close with the corrected candidate as frozen.
- **The goal-driven layer must not replace the selected layer on conversations that have no confirmed goals.** The candidate's value, if any, is when goals exist (Run 1). The mechanism already used for owner-memory text (a layer pin chosen by what the served context says) could select @10 and guard v6 only when confirmed goals are served, leaving v6 with guard v5 elsewhere. That is a **decision for the Founder**, not implemented here (it is a change of candidate, and no spend remains to qualify it).
- **Not isolated:** whether guard v6 or @10 causes the regression; whether the 4.8 in Run 1 holds when repetition is measured by something other than this judge.
- A3 and A5 stay OPEN (A5: one repeated-question refusal in the candidate, none in the baseline; A3: no numeric false refusal observed in the 11 candidate conversations, which does not close it).

## 4. Expenditure
| | INR |
|---|---|
| Spent this round: Run 1 (D) / Run 2 (B) | 13.70 / 67.61 (total 81.31) |
| Ledger | 834.10 of 960.00; **balance 125.90** |
| Increment B: ceiling 131.00 (after T2), spent 67.61 | remaining 63.39 = **B8 reserve 60.00 + 3.39 free** |
| Increment C | 55.00 remaining = **C7 reserve 55.00** |
| Increment D: ceiling 15.03, spent 13.70 | remaining 1.33 |
B8 and C7 reserves are intact (INR 115.00). No ceiling was exceeded. Only INR 4.72 is free outside the reserves (B 3.39, D 1.33), which is not enough for any further paid comparison; isolating the cause or qualifying a goal-conditional layer needs a new authorisation, which I am not assuming.
