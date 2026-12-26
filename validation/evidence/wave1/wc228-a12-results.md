# WC-228 A12 on the integrated candidate (frozen `d5c997037`), with the A5 assessment

**Candidate:** L3 v3, reasoner `@14`, guard `@6`, expertise consultation, skill planning and goal reading switched on, no goal data served (as in every A12 baseline); source frozen at `d5c997037`, harness at `f398fe1c7` (a named spend scope and the condition; no candidate change). **Baseline:** the frozen conversations of "boundary-corrected candidates round 4" (L4 v6, guard v5), four seeds each, copied to a new partial file and re-read with the same judge as the candidate (`seed_resume.py`; the frozen files are not edited). **Method, judge, dimensions and closure reading:** exactly as frozen in `wc228-qualification-runs-freeze.md`: no judged dimension lower by more than 0.3, overall not lower by more than 0.2, 0 critical failures, 0 repeated-question refusals. **Scope** `a12-integrated`, ceiling INR 100, **spent INR 58.55**. Raw: `results/logs/wc228-a12-final-b11.jsonl`, `wc228-a12-final-b05.jsonl` (with `.partial.jsonl`).

## Verdict: A12 is NOT MET
| | B11 baseline | B11 candidate | B05 baseline | B05 candidate |
|---|---|---|---|---|
| Overall mean (per seed) | 4.93 [5.0, 5.0, 4.86, 4.86] | **4.14** [4.14, 3.0, 4.57, 4.86] | 4.90 [4.86, 5.0, 4.86, 4.86] | **4.93** [5.0, 5.0, 4.71, 5.0] |
| Overall difference | | **−0.79** (limit −0.2) | | +0.03 |
| Worst dimension difference | | **−1.25** contextual reasoning (limit −0.3); judgement, skill discovery, skill composition, adaptation −0.75, communication −1.00 | | −0.50 specificity and −0.50 freshness (tone dimensions; limit −0.3); every focus dimension within −0.25 |
| Critical failures | 0 | 0 | 1 (`deterministic:promise`, seed 3) | **0** |
| Repeated-question refusals | 0 | **0** | 0 | **0** |
| Cost per conversation | 4.32 INR | 5.86 (+36%) | 4.57 | 5.50 (+21%) |
| Input tokens a turn | 5,932 | 8,221 (+39%) | 6,256 | 7,670 (+23%) |
| Model calls a conversation, mean call latency | 16.5, 1.98 s | 18.0, 2.11 s | 16.8, 2.00 s | 17.0, 2.11 s |
- **B11 fails clearly.** Seed 1 (3.00) collapsed; without it the other three average 4.52, still −0.41 below baseline. Seed 1's turn 8 ("remind me why you put that first, and what you would drop if the budget fell to 6000") was answered with the stock refusal "I can't make a firm promise about results, so I have not sent that": the guard refused the reply as `GUARANTEE_PROMISE` twice and the owner saw the canned line instead of an answer. It is the known false-refusal class (A3), here on a legitimate question.
- **B05 is at parity overall and better on critical failures,** but it misses the frozen rule on two tone dimensions (specificity, freshness −0.5). Read strictly, as the earlier A12 was, that is not a pass; four seeds cannot separate a 0.5 tone difference from judge variation, and I do not claim it either way.
- Profiling in the text: the baseline mentions profiling 19 and 24 times over 32 replies; the candidate 4 and 3. The simplification worked on that axis.

## Requested assessments
| Aspect | Finding |
|---|---|
| Customer usefulness, judgement, continuity | As the table: B05 equal, B11 lower (judgement −0.75, adaptation −0.75). Continuity inside the conversation held in all but B11 seed 1's last turn |
| Repeated questions (A5, ledger) | **0 of 8** candidate conversations (the frozen test). 0 exact repeated question sentences in either arm. A5's A12 condition is met |
| Repeated questions outside the ledger | **Observed defect.** The ledger records platform asks (with an ask id). A question the reasoner writes in its own words (no ask id, the form the layer now teaches) is not in it. E1c boutique seed 1: turn 1 asks for the shop's opening hours and turn 2 asks for them again. E1b showed the same (boutique seed 1: Google profile login asked twice; coaching seeds 0 and 1: WhatsApp Business asked twice). A5 is therefore **not closed for conversational questions** |
| Unsupported commitments | Wording of the form "I will start by reviewing your public profile" appears in 14 of 32 B11 candidate replies against 3 of 32 for the baseline, and 3 of 32 in both B05 arms (pattern match, a reading aid). The A12 row does not record whether an eligible capability was proposed in each turn, so a supported ("I propose to…") and an unsupported use cannot be separated. Against the existing criteria none was flagged critical by the judge or by the promise detector, none claims work done, none promises an outcome; they are statements of intent without an accepted step |
| The advice-salvage limitation | Retained and unchanged: salvage removes sentences by the name of a skill or capability, so a commitment phrased without a name is not removed. Not exercised in A12 (no downgrade observed in the turn logs) |
| Expertise contribution | **Not separable.** B11: guidance was supplied by the platform on all 8 turns of all 4 candidate conversations, B05: the catalogue was offered on all turns and guidance never supplied; only 6 of 64 turns made a second reasoning call. A12 has no control arm without expertise, and its rows do not record how the guidance was used. No contribution is claimed |
| Cost and latency | +21% to +36% cost, +23% to +39% input tokens, about +6% a call and +7% to +16% a conversation in model time |

## Position
A12 stays **OPEN**. The candidate's simplified layer removes the profiling fixation and keeps B05 at parity, but B11 regresses on judgement and reasoning, mostly through one guard false refusal and a more expensive request. The two causes are separable and neither is changed here: (1) guard `@6` refusing a legitimate budget question as a promise (A3 class), (2) the 8,200-token request. Whether the combined configuration should run `@14` with guard `@5`, or the base pair on goal-free relationships (the earlier Founder decision), is a decision for the Founder; no run of either is authorised or made.
