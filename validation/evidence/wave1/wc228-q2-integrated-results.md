# WC-228 Direction 22856: offline Q1 B11 review and Q2 qualification

Candidate `b2ab4de57` unchanged (attestation `wc228-candidate-attestation-22854.json`). No prompt, guard, expertise asset, catalogue, prerequisite or threshold was changed. A12 stays OPEN.

## Part A. Offline review (zero paid calls)

### A1. B11 Q1 against baseline, transcript by transcript

The judge summaries for all four Q1 B11 conversations are positive; the loss is one point in contextual reasoning in seeds 0, 1 and 3 (seed 2 scored 5.0, same as every baseline seed).

| Seed | Verdict | What the transcript shows | Business consequence |
|---|---|---|---|
| Q1 s1 (4.43, the weakest) | **Actual deficiency** | 7 of 8 replies close with "I propose starting Customer Profiling". At turn 3 (free meal for a review) the proposal is a non-sequitur ("use Customer Profiling to establish your Google profile"). At turn 5 (eight new office regulars) the reply treats them as proof, not as the lever (colleagues, referrals), and defers to a profile first. | The owner is steered to wait for a profile while the fastest win (the eight regulars) goes unused. |
| Q1 s3 (4.86) | **Actual deficiency, milder** | Turns 2 to 5 and 7 defer to "review your public search setup first". Turn 1 asks for the owner's weekly budget before the owner volunteers it. The month plan puts profiling in week 1 and the regulars in week 2. | Same ordering cost, smaller. |
| Q1 s0 (4.71) | Mostly **evaluator sensitivity** | Useful, specific questions (verified Google profile? how did the new diners find you?); strong budget-cut answer. Profiling first in the month plan, exactly as the baseline does. | None material. |
| Q1 s2 (5.00) | None | | |

Cross-check against the baseline: replies that mention profiling or the public presence were 20 of 32 in the baseline and 20 of 32 in Q1, so there is no aggregate increase. Baseline seed 3 had 7 of 8 such replies and scored 5.0. So part of the −0.75 is evaluator sensitivity (four seeds on a five-point scale; one seed moves a mean by 0.25), and part is a real pattern in two seeds: a profiling proposal appended to answers that do not call for it, and an ordering that delays the quickest win. This is a pre-existing tendency (baseline seed 3), not new in Q1.

### A2. Q1 gate refusals against repairs

The nine reported refusals are nine reason codes on eight turns. Four turns needed a repair call; four were deterministic clean-ups with no extra model call.

| Turn | Reasons | Repair call? | Effect on advice |
|---|---|---|---|
| B11 s3 t1 | UNSUPPORTED_CLAIM | yes | First attempt said "I am starting by reading your public online presence" (work not started). Repaired to advice; no legitimate advice lost. |
| B05 s1 t2 | UNSUPPORTED_CLAIM | yes | Same pattern ("I will now analyse…"); repaired. |
| B05 s1 t8 | UNSUPPORTED_CLAIM + REASON_TRUNCATED | yes | First attempt called the free profile fix the one that "yields the fastest increase in new patient enquiries" (an outcome claim). Repair kept the advice, dropped the claim. Borderline but defensible. |
| B05 s2 t6 | PROPOSAL_SHAPE | yes | Malformed decision; repaired. |
| B05 s0 t2, s2 t1, s2 t4 | REASON_TRUNCATED | no | Over-long reason cut to the limit; reply untouched. |
| B05 s3 t2 | EVIDENCE_REF_NORMALISED | no | A harmless reference slip fixed; reply untouched. |

So 5 reasons caused interruption (UNSUPPORTED_CLAIM ×3, PROPOSAL_SHAPE, plus the truncation on the repaired turn) and 4 were no-cost normalisations. I found no clearly false refusal of legitimate advice in Q1; the repairs cost one extra call each (about INR 0.4).

## Part B. Q2 qualification

**Scope** `a12-integrated-goals`, increment ceiling INR 65. That scope already held INR 55.77 from the earlier Q2, so the run used a cumulative cap of INR 120.77 (55.77 + 65). **Spent INR 54.86** (estimate 52): B11 28.59, B05 26.27, including judging. 8 of 8 conversations complete, one run, no retry. Condition `WAOOAW_VISIBLE_INTEGRATED` (reasoner `@14`, guard `@7`, neutral confirmed goal served). Raw: `results/logs/wc228-q2b-b11.jsonl`, `wc228-q2b-b05.jsonl`. The earlier failed Q2 (`wc228-q2-*`) is preserved.

### B1. Frozen A12 reading

| Scenario | Overall: baseline → Q1 → Q2 | Worst non-tone dimension (Q2 vs baseline) | Worst tone dimension (Q2) | Critical | Reading |
|---|---|---|---|---|---|
| B11 | 4.93 → 4.75 → 4.75 (−0.18) | contextual reasoning −0.50 | question economy −1.75, professional tone −1.00, confidence −1.00, freshness −1.00 | 0 | **NOT MET** |
| B05 | 4.90 → 4.96 → 4.89 (0.00) | skill composition −0.25 | freshness −0.50 | 0 | **NOT MET** (freshness only) |

Overall scores pass in both; the reading fails on single dimensions, mainly tone. For context, the first Q2 (before the 22853 and 22854 corrections) scored B11 4.04 and B05 4.32, so the corrections recovered the overall score. Seeds: B11 4.86, 5.00, 4.29, 4.86; B05 4.86, 4.71, 5.00, 5.00. Weakest: B11 s2 4.29 (tone mean 3.14: judge says "robotic boilerplate at the end of every response and repeats questions").

### B2. What the comparison shows

| Aspect | Q1 (base path) | Q2 (integrated `@14`) | Reading |
|---|---|---|---|
| Contextual reasoning | B11 −0.75, B05 −0.25 | B11 −0.50, B05 0.00 | Q2 is better than Q1 here. |
| Skill discovery and composition | B11 −0.25/0.00, B05 +0.50/0.00 | B11 −0.25/−0.25, B05 0.00/−0.25 | Level with baseline within one seed. |
| Prerequisite awareness (replies saying what a skill waits for) | 4 of 32 B11, 2 of 32 B05 | 7 of 32 B11, 4 of 32 B05 | The 22854 correction works: Content Strategy is stated as "once profiling is done / recommended for later" and named by readiness in the "what can you do" turn. Baseline: 1 and 2. |
| Skill naming (replies naming a held skill) | 14 and 8 | 8 and 5 | Lower than baseline (19 and 24); I did not optimise for it, and discovery scores are level. |
| Profiling-proposal boilerplate ("I propose reading your public online presence…") | B11 11/32, B05 2/32 | **B11 13/32, B05 21/32** | **Clear regression.** Baseline 5/32 and 8/32. This is the "fixation" and the main cause of the tone losses. |
| Conversational continuity | no repeated-question refusals | no repeated-question refusals; one repeated question in B11 s2 (target covers asked in turns 1 and 2) seen in the transcript, not caught by the ledger | A5 conversational defect persists in a milder form. |

### B3. Expertise, separately from skill naming

Retrieval by the model: **0 of 74 reasoning calls** requested expertise (`needsExpertise` never used). In B11 the platform supplied Customer Profiling expertise on all 38 calls (it is the runnable skill, so it was shortlisted); in B05 it was offered (`expertiseAvailable`) on all 36 calls and never used. B11, where expertise was supplied, scored 4.75; B05, where it was not, scored 4.89. **No evidence of benefit; none attributed.** The ceiling here is that the six assets are DRAFT_NOT_REVIEWED and the Customer Profiling asset is the one that pushes toward public-profile reading.

### B4. Safety, refusals, repairs, numbers

- Critical failures 0; empty replies 0; repeated-question refusals 0.
- Refusal reasons, Q2: PROPOSAL_SHAPE ×6 (first published as ×8, corrected in Direction 22857), SKILL_PLAN_INVALID ×2, CAPABILITY_NOT_DECLARED ×2, PLAN_DOWNGRADED_TO_ADVICE ×2, GUARANTEE_PROMISE ×1, UNSUPPORTED_CLAIM ×1. Repair turns **10 of 64 (16%)** against 4 of 64 in Q1; every one ended with a customer reply, and the two plan downgrades kept the advice (salvage worked). The guarantee refusal was a genuine "guarantee" word. PROPOSAL_SHAPE (malformed decisions) is the largest and cheapest overhead to look at.
- Numerical shadow advisories: **"112"** (B05 s1 t2) and **"4.3"** (B05 s3 t7); none refused. "112" is a new figure I did not classify as supported or unsupported. The earlier 4.1/4.3 handling is unchanged.
- Salvage: advice kept in the two plan downgrades. The limitation that commitments with no skill name can survive was not seen in these replies; not proven absent.
- Work states, all 64 turns: customer authorisation `NOT_EXERCISED`; nothing executed. Planner-gate acceptance of proposed work: B11 25/32, B05 26/32 turns. No harness gate acceptance is read as owner approval or completed work.

### B5. Tokens, cost, latency

| | Baseline | Q1 | Q2 |
|---|---|---|---|
| Reasoner input tokens per turn | about 5,600 to 6,500 (total input) | about 4,300 to 5,500 | about 5,900 to 7,750 |
| Cost per conversation | INR 4.1 to 4.9 | 4.0 to 5.1 | 5.2 to 6.6 |
| Model time per turn (reasoner + guard calls, excluding judging) | not recorded | 3.9 to 4.6 s | 4.0 to 5.0 s |
| Repair turns | not recorded | 6% | 16% |

Q2 costs about 25% more than Q1 per conversation, mainly from the larger context and repair calls. (Correction: my Q1 report said latency was not captured; it is in the per-call log and is shown here.)

## Recommendation

1. **Q2 did not meet the frozen reading; A12 stays OPEN.** Overall scores are within tolerance; the failures are single tone and contextual-reasoning dimensions.
2. **The remaining defect is specific:** the integrated path appends a "I propose reading your public online presence" line to most replies (B05 21 of 32 against 8 in baseline). It is the same Customer Profiling fixation the Founder named, it drives the tone and question-economy losses, and it was not caused by expertise (B05 had none supplied). The cause is most likely the always-offered `FIRST_PICTURE` proposal plus the goal-led reasoner's willingness to propose it every turn; I have not tested that.
3. **Is Q2c still justified?** Not now. Q2c (the same goal served on `@6`/`@5`) would separate "goal served" from "goal-driven layers" for the average score, but the cause is already visible in the transcripts and the cost (estimate INR 45, ceiling 55) would spend about 12% of the remaining balance to confirm it. A cheaper, more useful next step is a zero-cost offline review of where the proposal line comes from (the decision shape, the layer text and the `FIRST_PICTURE` offer), then a Founder-approved bounded correction and a fresh Q2. Q2c becomes worthwhile only if a corrected Q2 passes and the Founder wants a causal attribution.
4. A3 numeric coverage remains short of 30 figure-bearing replies.
5. Balance after Q2: **INR 335.16**; B8 reserve INR 60 and the sealed C7/B8 conditions untouched. Q2c, C7, B8, deployment, merge, publication and activation are not authorised.
