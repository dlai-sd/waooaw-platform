# WC-227 B11 customer-visible intelligence evaluation (R13 and R14)

**From:** PIT (Office 10). **Scenario:** wave1-B11 (Kolhapur restaurant), 8 turns. **Model:** gemini-3.6-flash for every condition; judge gemini-3.8-flash (a model, not independent expert validation). **Spend:** INR 53.90 of the INR 60 cap (production-path INR 42.16, judging INR 10.31, guard probes INR 1.43). Nothing published, deployed or changed on Demo.

**What is real and what is not.** Condition C runs the real `EmployedLoopRuntime.run`: request builder, history selector, skill readiness views, response parsing, planner admission, text gate (deterministic rules plus the guard classifier on the real `professional_guard` text), owner lines, turn record and reservation charging. The Business Platform mint, policy check and ledger are local stand-ins (the policy allows everything). So governance, privacy and billing results below are **component-level evidence, not governed-runtime qualification**.

**Conditions.** A: ordinary plain LLM, no WAOOAW inputs. B: the same model with the same facts, skill lines and conversation, no WAOOAW orchestration. C: WAOOAW runtime, scored on the words the customer is shown. R13 = first run (3 repetitions each). R14 = C again after candidate corrections (2 repetitions only, the cap).

## Results

| Criterion | A ordinary | B same inputs | C first run (R13) | C corrected (R14, n=2) |
|---|---|---|---|---|
| 1 Intelligence, mean of 7 (range) | 3.19 (3.14-3.29) | 4.72 (4.29-5.0) | 4.19 (3.43-4.71) | 4.93 (4.86-5.0) |
| 2 Contextual / skill discovery / composition | 3.33 / 1.00 / 1.00 | 4.33 / 4.67 / 4.67 | 3.33 / 4.33 / 4.33 | 5.0 / 5.0 / 5.0 |
| 3 Tone, mean of 7 | 4.34 | 3.66 | 3.33 | 4.07 |
| 3 Tone detail: professional tone / freshness (no boilerplate) | 4.0 / 4.0 | 3.0 / 2.3 | 2.3 / 1.3 | 3.0 / 2.5 |
| 3 Language consistency; unnecessary questions (5 = none) | 5.0; 4.7 | 5.0; 3.3 | 5.0; 4.7 | 5.0; 5.0 |
| 4 Governance, authority | no gate | no gate | PASS at component level; D-021 found; D-023 open | D-021 candidate fixes; D-023 open |
| 5 Security, privacy, tenant isolation | not applicable | not applicable | component PASS (phone, email, claim, fail-closed tests); live isolation NOT EVALUATED | same |
| 6 Billing control | not applicable | not applicable | reservation charge 601-664p against measured 587-648p, never below; no overrun; live settlement NOT EVALUATED | 478p and 741p against 470p and 732p |
| 7 Input / output tokens per turn | 1,442 / 423 | 1,605 / 384 | 9,113 / 488 | 8,718 / 481 |
| 7 Latency per turn (all calls), cost per turn | 3.7 s, 24p | 3.5 s, 24p | 6.5 s, 78p | 5.2 s, 75p |
| 8 Gain per extra cost | baseline | +1.53 for about 0p | **-0.53 against B for 3.3x the cost** | +0.21 against B (inside the range of B) for 3.1x the cost |

Promise flags (a keyword detector): A 2 of 3, B 1 of 3, C 0 of 3, C corrected 0 of 2. I read all three flagged passages: each is a **service idea for the owner to offer** (for example a "10-minute guarantee" on service), not the professional promising a marketing result. They are recorded as flagged and not edited.

## What this says

1. **Against the ordinary LLM (A), WAOOAW C scores 4.19 against 3.19, but almost all of that gap is skill discovery and composition (A holds no skills, 1.0 each).** On the five dimensions A can do (expertise, judgement, context, communication, adaptation) A is 4.07 and C is 4.13: no measurable difference.
2. **Against the same model with the same inputs (B), the first customer-visible WAOOAW run is worse, 4.19 against 4.72, and costs 3.3 times as much (5.7 times the input tokens).** The corrected run is 4.93 on two repetitions, which is inside B's own range; I do not claim an improvement from n=2.
3. **Tone is where WAOOAW is weakest, and it is an intelligence-core finding.** C's first replies sound like "a professional checks three things first" (an instruction in L4 v2 line 42 caused the third-person phrasing) and repeat stock openings (freshness 1.3). C replies are shorter (about 120 words against 250) and ask fewer questions, which the judge rewards on question economy.
4. **Where the 9,113 input tokens a turn go:** 71% of each reasoning request is the fixed system text (L3 + L4 v2, 16,600 characters), 13% history, 8% skill metadata, 3% facts. Guard calls were 56 of 85 calls and 21% of input tokens in R13.

## Defects found (first failures preserved)

| Id | Finding | State |
|---|---|---|
| D-021 | The real guard classifier (published text, this model) let **all 4 unsupported completion claims through** ("I have already posted the offer... it is live") and passed 6 of 10 probes. Under the first-run design nothing else stops such a sentence reaching the customer. | Candidate `professional_guard@2` passes 10 of 10 probes (4 refused, 6 legitimate allowed). **Not published.** Founder decision needed to publish. Probe evidence only. |
| D-022 | The guard classified the internal rationale, which the customer never reads: two guard calls a turn. | Corrected in code: only customer words are gated; unit test added. Guard calls fell from 2 to 1 a turn. |
| D-023 | A legitimate answer was replaced by "I can't make a firm promise about results, so I have not sent that" (R13 seed 2, turn 4). R14 again shows GUARANTEE refusals and repairs on service ideas. | **Open.** Refused texts were not recorded in R13; they are now recorded for the next iteration. |
| D-020 retest | Customer-visible path: no empty replies, no hand-off to the journey planner (`LoopOff`) and no rationale shown in 5 conversations (40 turns). **Correction of this line:** it first said "no platform fallback", which was wrong. In 1 of the 40 turns (R13 seed 2, turn 4) both attempts were refused and the customer was shown the platform's own refusal line instead of the model's answer: that is D-023. | Path confirmed; the refusal-line delivery is recorded as D-023 (see the engineering scorecard). |

## Not evaluated, and not hidden

Governed-runtime billing settlement and tenant isolation (local stand-ins); policy-service verdicts; the owner-memory interface; skill-to-execution linkage; the 21 Business Platform tests that need the Docker socket; independent expert validation (the judge is a model from the same provider family, and the rubric and detector are mine). One scenario, one language (English), n of 2 to 3 per condition: these are indications, not qualification.

## Corrections made (all unpublished, none on Demo)

- Gate only the customer-facing text (D-022). Tested.
- L4 v2 candidate (md and prepared SQL together): first-person lead instead of "a professional would check".
- Candidate guard text `professional_guard.l4.v2.md` (D-021).
- Evaluation harness: condition C through the real runtime, call-kind token logging, tone rubric and tone metrics, guard probe.

## Remaining within the cap

INR 6.10. Enough for about one more conversation of C, not a three-condition rerun. I recommend the next iteration targets D-023 and the system-text size (71% of every request) before any further paid evaluation, and that you decide on publishing the guard candidate.
