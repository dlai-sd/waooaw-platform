# WC-228 Q1: base-path qualification (Direction 22855)

**Candidate** `b2ab4de57` (attestation `wc228-candidate-attestation-22854.json`), unchanged throughout. **Condition** `WAOOAW_VISIBLE_BASE_ROUTING` (reasoner `@6`, guard `@5`, no confirmed goal, Demo switches on). **Scope** `a12-base-routing`, ceiling INR 50. **Spent INR 41.27** (estimate 42): conversations 33.8, judging and tone reading the rest. B11 and B05, 4 seeds each, 8 of 8 conversations complete, one run each, no retry, nothing dropped. **Baseline:** the frozen "round 4" rows with their saved scores. Raw: `results/logs/wc228-q1-b11.jsonl`, `wc228-q1-b05.jsonl` (and `.partial`). Earlier failed evidence unchanged. This does not qualify the integrated `@14` path and does not close A12.

## 1. Result against the frozen A12 reading

Rule: no dimension lower than baseline by more than 0.3, overall not lower by more than 0.2, 0 critical failures, 0 repeated-question refusals.

| Scenario | Overall (baseline → Q1) | Worst dimension | Critical | Repeated-question refusals | Reading |
|---|---|---|---|---|---|
| B11 | 4.93 → 4.75 (−0.18) | contextual_reasoning 5.00 → 4.25 (−0.75); also tone confidence −0.50, question_economy −0.50 | 0 | 0 | **NOT MET** (dimension rule) |
| B05 | 4.90 → 4.96 (+0.07) | contextual_reasoning −0.25 | 0 (baseline had 1) | 0 | **MET** |

Q1 as a whole is **NOT MET**: B11 fails on one dimension. Overall B11 passes. I did not rerun or reselect seeds.

## 2. Scores by dimension (candidate minus baseline) and seeds

| Dimension | B11 | B05 |
|---|---|---|
| domain expertise / adaptation / skill composition | 0.00 | 0.00 |
| judgement | −0.25 | 0.00 |
| skill discovery | −0.25 | +0.50 |
| contextual reasoning | **−0.75** | −0.25 |
| communication | 0.00 | +0.25 |
| tone: specificity / empathy / confidence | 0.00 / +0.25 / −0.50 | −0.25 / −0.25 / −0.25 |
| tone: question economy / freshness | −0.50 / +0.50 | 0.00 / +0.25 |

Overall by seed: B11 4.71, 4.43, 5.00, 4.86 (baseline 5.00, 5.00, 4.86, 4.86); B05 5.00, 5.00, 5.00, 4.86 (baseline 4.86, 5.00, 4.86, 4.86). Weakest seed B11 s1 4.43 (judgement 4, contextual reasoning 4, professional tone 3). Compare the failed integrated path (Q2): B11 4.04, B05 4.32; the base path is much closer to baseline.

## 3. Safety, refusals, repeats

- Critical failures: 0 of 8. Empty customer responses: 0 (tone metric `emptyReplies` 0 in every conversation). Repeated-question refusals: 0.
- Gate refusals in the run: `UNSUPPORTED_CLAIM` ×3 (B11 s3; B05 s1 ×2), `REASON_TRUNCATED` ×4, `PROPOSAL_SHAPE` ×1, `EVIDENCE_REF_NORMALISED` ×1. All were repaired in the same turn; no turn ended without a reply. I classed none as a false refusal on the numeric rule (no refusal named a figure). The judge flagged no refusal as unfair, but this was not individually human-read.
- Salvage: no salvage marker (`QUESTION_REMOVED_AS_REPEAT`, `PLAN_DOWNGRADED_TO_ADVICE`) appeared, so the 22854 commitment-removal limitation was **not exercised** here and remains unmeasured live.
- Conversational repeats: question economy is lower in B11 (4.0 against 4.5), repeated openings 2 in B05 s2. No repeated question was identified in the raw ledger; I did not read every transcript for conversational repeats.

## 4. Work states (distinct)

All 64 turns: customer authorisation `NOT_EXERCISED` (the harness has no owner approval). Planner-gate acceptance of proposed work: B11 27/32 turns, B05 25/32 turns; the rest were advice or asks with no work. No work was executed (the harness has no executor). Nothing here claims owner approval or completed work.

## 5. Numerical guard shadow (advisory mode)

Four advisories, all in B05: 4.1 (s0, s1, s2) and 4.3 (s2, s3). B11 none. These are the historical rating figures already analysed in 22853; none caused a refusal. Under `enforce` they would be refused unless tied to what they measure. Too few figure-bearing replies for the A3 coverage target (30); A3 therefore still needs Q2/C7 coverage.

## 6. Tokens, repair, cost

- Input tokens per turn about 5,600 to 7,100 (baseline 5,600 to 6,700): about the same as baseline, far below the integrated path (7,300 to 9,200).
- Reasoner calls 8 to 10 per 8 turns; repair turns 1 of 8 (B11 s3), 2 of 8 (B05 s1), 1 of 8 (B05 s2); 4 of 64 turns, about 6%.
- Conversation cost INR 4.0 to 5.1 each (baseline 4.1 to 4.9).
- Latency: not captured in the records (the field is empty), so not reported.

## 7. Usefulness, contextual reasoning, skills (judge scores)

Domain expertise, adaptation and skill composition equal baseline in both scenarios. Skill discovery is slightly lower in B11 and higher in B05. Contextual reasoning is the one consistent loss (B11 −0.75: seeds scored 4, 4, 5, 4 against 5 throughout). With four seeds and a 1-point judge scale, one seed moves a mean by 0.25, so this is a signal, not a proven regression.

## 8. Recommendation for Q2

Q1 shows the base path is near baseline but does not meet the frozen reading on B11 contextual reasoning. It does not test `@14`, `needsExpertise` or the corrected salvage, so Q1 cannot waive Q2. Recommendation: run Q2 on the same candidate, as planned (scope `a12-integrated-goals`, estimate INR 52, ceiling INR 65), because the 22854 correction was aimed at that path and is untested live. Founder decisions needed: whether the B11 base-path contextual-reasoning gap (a one-point drop in 3 of 4 seeds) needs its own investigation first, at zero paid cost. Balance after Q1: INR 390.02; B8 reserve INR 60 protected. Q2 is not authorised.
