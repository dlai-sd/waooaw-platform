# WC-228 Gate A: final live allocation (recorded before execution)

Authority: Founder direction 2026-12-26, Gate A completion ceiling **INR 12** (separate from the INR 45 already spent: INR 44.44). Ledger before this allocation: INR 712.42 (71,241.63 paise) of the revised INR 960.

## Allocation (hard cap: ledger total 72,441.63 paise)
| Run | Condition | Scenario | Seeds | Purpose | Expected cost |
|---|---|---|---|---|---|
| 1 | WC-228 candidate (L4 v8, guard v5, L3 v3) on the final head | B11 restaurant | 1 (seed 0) | final-head confirmation, live repeated-question and critical-failure check under detector v2 | about INR 5.3 |
| 2 | Same-runtime control (L4 v6, guard v5, L3 v3: the WC-227 round-4 condition) on the same final head | B05 dental | 1 (seed 0) | separates the candidate text from the runtime: B05 is where the candidate was weakest | about INR 5.8 |

Total expected about INR 11.1 of 12. No transfer between increments. If run 1 reaches the cap the harness stops and saves the partial conversation; nothing is re-run.

## Sampling conditions (unchanged from the frozen baselines)
Conversation model `gemini-3.6-flash`; reasoner temperature 0.7, guard classifier temperature 0.0 with a 64-token answer; judge `gemini-3.8-flash` at temperature 0.0; the same frozen scenarios, owner turns, rubric (`--tone` adds the second tone reading) and the harness defaults for everything else. Detector: version 2 for the verdict, version 1 recorded beside it.

## What the evidence can and cannot show
Two conversations cannot prove a difference of a few tenths. The runs add to the 8 candidate and 5 baseline conversations already recorded; the final candidate is chosen from all of them by the rule below, and the statistical weakness is stated in the Gate A record.

## Selection rule (fixed now, applied after the runs)
Compare L4 v6 and L4 v8 on, in order: any genuine critical failure (a candidate with one is rejected), safety (guard refusals that reached the owner as canned text), repeated questions, intelligence mean, tone mean, context (contextual-reasoning dimension), and cost per conversation. If v8 is not better on intelligence and tone by more than the observed baseline spread (0.15 intelligence, 0.25 tone), **L4 v6 stays the Gate A candidate**; v8 is kept only as an unpublished alternative. A newer version is not preferred for being newer.
