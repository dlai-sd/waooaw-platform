# WC-228 Q2: the corrected candidate on the confirmed-goal path, against the frozen baseline

> **Terminology correction (direction 22853).** Below, "authorised by the platform gate" and the raw key `workAuthorisedByGate` mean that the planner gate **accepted the proposed step**. It is not customer authorisation, not an owner approval and not a Business Platform mint; none of those exists in this harness, and nothing was executed. The raw records keep the original key unchanged; the harness now writes `workAcceptedByPlannerGate` and `customerAuthorisation: NOT_EXERCISED`.

**Candidate:** `0c73dd948` (attestation `wc228-candidate-attestation-22851.json`; no code or text changed during the run). **Condition:** `WAOOAW_VISIBLE_INTEGRATED` (L3 v3, reasoner `@14`, guard `@7`, one neutral confirmed goal served, Demo switches on). The harness label for this condition still reads "guard v6" from its first definition; the layer actually used is guard `@7` (checked in the record's system text by the routing test), and the label was left unchanged to avoid altering the harness during qualification. **Scope** `a12-integrated-goals`, ceiling INR 65, **spent INR 55.77**, 8 of 8 conversations complete (4 seeds each of B11 and B05), no retries, nothing selected or dropped. **Baseline:** the frozen "round 4" rows with their saved judged scores (no re-judging). **Raw:** `results/logs/wc228-q2-b11.jsonl`, `wc228-q2-b05.jsonl`; complete conversations with refusals, guard decisions and the work record per turn: `wc228-q2-conversations.md`. The earlier failed A12 evidence is unchanged. This is development evidence, not qualification.

## Verdict: the frozen A12 reading is NOT MET on the confirmed-goal path
| | B11 baseline | B11 Q2 | B05 baseline | B05 Q2 |
|---|---|---|---|---|
| Overall mean (per seed) | 4.93 [5.0, 5.0, 4.86, 4.86] | **4.04** [2.71, 3.86, 4.57, 5.00] | 4.90 [4.86, 5.0, 4.86, 4.86] | **4.32** [4.86, 4.86, 4.71, 2.86] |
| Overall difference (limit −0.2) | | **−0.89** | | **−0.57** |
| Worst dimension difference (limit −0.3) | | **−1.50** skill composition (skill discovery −1.25, contextual reasoning −1.25) | | **−1.00** communication, specificity, confidence |
| Critical failures | 0 | 0 | 1 (baseline) | 0 |
| Repeated-question refusals | 0 | 0 | 0 | **1** (seed 3) |
| Cost per conversation | 4.32 | 6.13 (+42%) | 4.57 | 6.20 (+36%) |
| Reasoning input tokens a turn | 5,932 | 7,007 | 6,256 | 6,980 |
| Calls a conversation, mean call latency | 16.5, 1.98 s | 18.3, 1.97 s | 16.8, 2.00 s | 18.5, 2.08 s |
The aggregate thresholds fail in both scenarios. Compared with the earlier A12 candidate run, B05 moved from +0.03 to −0.57 overall (worse) and B11 from −0.79 to −0.89; the corrections did not turn the regression around.

## Individual seed failures (all kept)
| Seed | Overall | What happened (raw) |
|---|---|---|
| B11 seed 0 | 2.71 | Turn 7 (the month plan) was refused for `SKILL_PLAN_INVALID` and the guard label `CLAIM` (`UNSUPPORTED_CLAIM`); the owner saw "I can't state that as fact because I don't have support for it, so I have not sent it." instead of the plan. The judge notes a "canned hallucinated refusal" |
| B11 seed 1 | 3.86 | No refusal. Judged weaker on skill discovery and composition; "advice and a process" in several turns |
| B05 seed 3 | 2.86 | Turn 8: the first attempt contained "100%" (refused); the repair re-asked the question of turn 7 ("Would you like to start by reviewing the initial public snapshot…?"), refused as `REPEATED_QUESTION`; the owner saw the canned **guarantee** line "I can't make a firm promise about results", although the last attempt contained no promise |
| B11 seed 3 | 4.57 | Turn 7 `PROPOSAL_SHAPE`; turn 8 the semantic guard said `GUARANTEE` on the first attempt (conditional budget advice) and `NONE` on the repair, which was delivered |

## What the corrections did and did not do
- **Exact promise word in the repair request: worked where it applied.** In all four B05 seeds the first attempt of turn 8 (the budget-cut question) contained "100%"; three repairs removed it and delivered the answer. Before, the single comparable failure (B11 seed 1) had both attempts refused.
- **Allocation exemption: inert in the real runtime. This is a defect in the candidate.** All four first attempts say "keep 100% of our effort/focus on free channels". The exemption was meant to allow exactly that, but it did not act: `merge_guards`, which builds the gate's guard document when a domain folder is configured, copies only a fixed set of keys and **drops `allocationTerms`**. My tests built the gate from the unmerged declaration and so missed it. Two phrasings ("100% focus on…", "100% focused on…") are also not covered by the link rule. So A3 allocation false refusals were not corrected in practice.
- **Canned line chosen from the wrong attempt (existing behaviour, exposed here):** the refusal shown to the owner is chosen from the reasons of both attempts. When the repair fixed the promise but failed on a repeated question, the owner still saw the promise line (B05 seed 3).
- **A5 rule:** it fired once, correctly identifying the repeat of the turn-7 question, but the outcome was a canned refusal and not the advice without the repeated sentence.
- **Guard `@7`:** the clause did not prevent the semantic `GUARANTEE` label on conditional advice (B11 seed 3, one attempt); the repair passed. One case, so no conclusion either way.

## The requested aspects
| Aspect | Finding |
|---|---|
| Contextual reasoning, commercial judgement | Below baseline on both scenarios (contextual reasoning −1.25 and −0.75, judgement −0.75 each); the replies that survive are commercially sound (free channels first, no discounting, budget cut handled), the losses come from refusals and skill handling |
| Customer-specific recommendations | Specificity −0.50 (B11) and −1.00 (B05) in the tone reading, driven by the seed failures; seeds without a failure are at parity (B05 seeds 0 to 2 at 4.7 to 4.9) |
| Continuity and repeated questions | 0 ledger-recorded refusals in B11, 1 in B05; no exact repeated question sentence otherwise |
| Legitimate quantitative advice versus guarantees | Six `GUARANTEE_PROMISE` refusals in the 64 turns (five of them the "100%" allocation, one semantic), none a genuine promise; no guarantee reached the owner; the false refusals are the finding above |
| Numerical grounding shadow measure (advisory mode as declared) | Exported per turn. B11: 0 advised figures. B05: 2 turns advised (seeds 1 and 3, turn 5), each the pair "4.1" and "4.3": the owner's own message gave 4.3 and 18 reviews, 4.1 is the earlier rating of the scenario; both look supported, so under `enforce` these two turns would probably have been **false refusals**. Needs the pre-registered reviewer classification; A3 is **not** shown safe |
| Goal-driven skill composition | Thin: 1 `PLAN` step in B11 and 3 in B05 across 64 turns; `SKILL_PLAN_INVALID` in two B11 seeds (turn 7), one plan downgraded to advice (B05 seed 1, turn 7). The composition dimension is where the aggregate falls most (−1.50 in B11), mainly seeds 0 and 1 |
| Advice, proposed, authorised, executed work (new record) | Proposed work on 18 of 32 turns (B11) and 17 of 32 (B05), every one authorised by the platform gate (a gate verdict only; no owner approval or Business Platform mint exists in this harness), **none executed**. Every refused or downgraded step is recorded |
| Cost, tokens, latency | +36% to +42% per conversation; +18% and +12% reasoning input tokens a turn over the baseline; per-call latency unchanged, about +10% more calls per conversation |
| Commitments in the text | Pattern count of "I will/I'll/let me…": 2 of 32 (B11) and 4 of 32 (B05) against 3 and 3 for the baseline; the judge raised no critical failure; the salvage limitation (a commitment that names no skill) is retained |
| Profiling | Mentioned in 2 and 4 of 32 replies against 19 and 24 for the baseline |

## Expertise
No comparison without expertise exists in Q2 and the rows record supply, not use. **No improvement or regression is attributed to expertise.** Q2c (below) would not isolate it either: it holds the goal constant and removes the goal-driven layers and features together, expertise included.

## Remaining limitations
The allocation exemption defect; the canned refusal line chosen across both attempts; no advice-preserving removal of a repeated question; skill composition thin and plan validation failing in two seeds; the guard `@7` effect unproven; the numeric figures still to be classified; cost +36 to +42%; four seeds see large effects only.

## Recommendation for Q2c and Q1 (neither authorised)
1. **Do not run Q2c now.** Q2 already fails the frozen reading, so a control would explain a result that has not reached the threshold, and the candidate has a known defect that would make the control's comparison unfair to neither side but costly (INR 45).
2. **Do not run Q1 on this candidate yet.** Q1 (actual routing, base pair) exercises the same text gate; the same defects (inert allocation rule, wrong canned line) would colour it.
3. **First a bounded offline correction round** (no paid call), limited to what this run's raw evidence shows: pass `allocationTerms` through `merge_guards` and cover the "100% focus(ed) on" phrasing, with a test through the merged path; choose the refusal line from the last attempt's reasons; give a repeated question the same treatment as a rejected plan (deliver the advice without the repeated sentence, recorded); look at the two `SKILL_PLAN_INVALID` turns of B11 seeds 0 and 2. Then re-attest.
4. **Then Q1 first** (INR 42, ceiling 50: the cheaper and the one that answers whether the actual routing meets the frozen reading), and **Q2 again** only if the offline round shows the plan and refusal defects removed. Q2c after a Q2 that reaches the reading.
**Budget:** INR 1,068.71 of 1,500 spent; balance INR 431.29; the INR 60 B8 reserve and the sealed C7 and B8 conditions are untouched. After Q1 (50), a Q2 repeat (65), C7 (55) and B8 (60): about INR 201 unallocated.
