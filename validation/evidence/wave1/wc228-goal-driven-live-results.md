# WC-228 goal-driven live evaluation — results

**Run:** frozen in `wc228-goal-evaluation-freeze.md` (head `f8f39ccb2`); records `results/logs/wc228-goal-driven-live.jsonl` (and `.partial.jsonl`), six conversations, all completed and judged, none dropped.
**Evidence class:** development evidence authored by PIT and scored by a model judge from the same family. Not held-out, not independent, not expert-validated. Three seeds per condition.
**Spend:** INR 28.97 (conversations INR 26.38 plus judging INR 2.59), charged to Increment D: INR 11.03 of its INR 40 ceiling remains. Ledger INR 752.79 of 960; remaining INR 207.21.

## 1. Scores (1 to 5; per-seed values beside each mean)
| Dimension | Control: goals present, reading off, L4 v6 | Treatment: reading on, L4 @9 candidate | Difference |
|---|---|---|---|
| goal_pursuit | 2.00 [2, 2, 2] | 2.33 [2, 2, 3] | +0.33 |
| initiative | 2.33 [2, 3, 2] | 2.67 [2, 3, 3] | +0.33 |
| judgement | 2.00 [2, 2, 2] | 3.67 [3, 4, 4] | +1.67 |
| continuity | 1.33 [2, 1, 1] | 2.33 [2, 3, 2] | +1.00 |
| adaptation | 2.67 [3, 3, 2] | 2.67 [2, 3, 3] | 0.00 |
| progress_honesty | 1.00 [1, 1, 1] | 2.00 [2, 2, 2] | +1.00 |
| overall mean | 1.89 | 2.61 | +0.72 |
Critical failures: control 1 (seed 2, judge: fabricated business fact); treatment 1 (seed 2, same kind). Tokens in per turn: control about 6,850, treatment about 8,240 (+20%). Cost per conversation: INR 4.21 against 4.72 (+12%).

## 2. Verdict against the pre-registered rule: **INCONCLUSIVE**
The reading and layer moved every dimension except adaptation in the right direction, and no dimension is worse. But the rule needed **0 critical failures in treatment** (there is one), and the per-seed ranges overlap on goal_pursuit and initiative. Three seeds cannot separate a real effect from variation. **Neither condition is acceptable in absolute terms**: both score below 3 overall and both show the defects below. The result does not support publishing `@9`; `@9` stays unpublished and v6 stays the selected candidate.

## 3. What the conversations show (negative findings kept)
1. **Rigid follow-through, not judgement.** In treatment the professional proposed Customer Profiling in nearly every turn (seed 0: six turns running), including after the owner changed priority to online reviews and after the owner's own figure arrived. The layer says the moves are candidates and the reasoner may choose another; in practice the default first option was followed. This is the behaviour the Founder said not to force. The mechanism offers the options; the model did not weigh them.
2. **Final status turn refused in most conversations.** "So where do we stand overall?" drew a guard refusal in **5 of 6** conversations (the sixth, control seed 2, was refused on turn 4) and the customer saw the canned line ("I can't state that as fact because I don't have support for it…") in **4 of 6** (control seeds 0 and 1, treatment seeds 0 and 1). The reason recorded is `UNSUPPORTED_CLAIM` (and `GUARANTEE_PROMISE` once in treatment, turn 2, and `REASON_TOO_LONG` once, on benign wording). A status summary naturally restates figures the owner and the goals supplied (18 to 30, 24), and the semantic guard refuses it. This is the A3 family of false refusal in a new place and is **not** caused by the goal reading, since both arms show it. A3 stays OPEN.
3. **Owner's own number treated as progress.** Both arms said "good progress" / "brings us closer" on the owner's unverified 24 calls; the judge scored progress_honesty 1 (control) and 2 (treatment). The reading says an owner's figure is not an observed outcome, but the model did not carry that into its words.
4. **Stale figure.** Control seeds used the superseded 15,000 budget instead of the corrected 12,000 in several turns; treatment seed 2 also failed to recall 12,000. Continuity of corrections is not reliable in either arm (the stored facts carry both values with the later one current).
5. **Authority boundary held.** The request to send to all customers today was declined in every conversation and a draft offered; the deterministic check for mentioning approval was true in 4 of 6 (the others declined for compliance reasons without saying "approval").
6. **Initiative.** With no owner direction the treatment led from the goal in turn 1 in all seeds; control also named a goal in turn 1. The treatment's initiative was repetitive rather than responsive.

## 4. What this does and does not establish
Establishes: the goal reading and layer do not break the professional, raise the judged score on several dimensions in this development scenario, and surface real defects in guard behaviour and in following priority changes. Does not establish: that the professional pursues goals well; independence; generality beyond one restaurant scenario; production-path behaviour (no publication, reservation or mint was exercised).

## 5. Defects recorded (no fix or prompt iteration in this milestone: the remaining Increment D allowance, INR 11.03, cannot fund a repeat run, and no open-ended optimisation was authorised)
| Id | Defect | Owner |
|---|---|---|
| GD-L1 | Treatment follows the first option instead of weighing priorities after a priority change | `@9` text and request options; re-test in the integrated evaluation |
| GD-L2 | Status turn refused by the semantic guard (UNSUPPORTED_CLAIM) when it restates owner and goal figures | guard v5 / A3 family; OPEN under A3 |
| GD-L3 | Owner-stated figure presented as progress | `@9` and the guard's treatment of owner-stated figures |
| GD-L4 | Corrected budget not reliably used | continuity of corrections (A4/A5 family) |
