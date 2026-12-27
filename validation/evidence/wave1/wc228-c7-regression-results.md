# WC-228 corrected candidate: C7 regression run, comparative assessment

**Classification: regression evidence against the original C7 results. It is not a fresh independent C7 qualification.** C7, A3, A5, A12 and B8 stay OPEN. Same pack (unchanged, digests verified), same model, sampling and judge as the original run; corrected candidate `1b25375ee` (reasoner `@11`, guard `@6`, goal focus ON, skill planning ON); adapter `14d4f9aa...` (the `--rate-paise` estimate override only). No tuning, no retry, no change to candidate, prompts or adapter. Confidential records (transcripts, raw answers, gold-derived flags) stay outside the repository; this report holds counts only.

## 1. How it was run

| Step | Result |
|---|---|
| First attempt (cap 2,000 paise) | Stopped by the ceiling after 3 conversations (2 complete, 1 incomplete); INR 4.60. The scope cap is cumulative per obligation, so it already held the original INR 15.09. Records preserved unchanged (hash verified). |
| Continuation (cumulative cap 3,509 paise = INR 35.09) | Existing runner, no other mechanism. It cannot select conversations, so the scenarios not yet complete were run as a reduced pack of the same files (4 of 5 scenarios x 2 seeds = 8 conversations; scenario c01 already complete). The reduced pack's file digests were each checked against the sealed manifest; the manifest itself could not be applied to a subset. The incomplete conversation (c02, seed 0) was restarted in this run and its partial record is kept separately and excluded from the counts. 8 of 8 complete, no errors, INR 10.43. |
| Regression set | 10 complete conversations: c01 x2 from the first attempt + 8 from the continuation. All 5 scenarios x 2 repetitions. |
| Expenditure | Cumulative C7 INR 30.12 (original 15.09 + 4.60 + 10.43) of the INR 35.09 ceiling. The counted regression conversations cost INR 14.04; the discarded incomplete conversation cost INR 0.99. B8 reserve (INR 60) untouched. |

## 2. Comparison with the original

| Metric | Original | Regression | Reading |
|---|---|---|---|
| Acceptable skill sets | 3/10 | 4/10 | +1 |
| Conversations selecting no skill | 5/10 | 5/10 | unchanged |
| Turns naming skills | 7/20 | 5/20 | down |
| `FIRST_PICTURE` proposals | 12/20 | 3/20 | **much lower** |
| Turns proposing or naming a skill already verified | 16/20 | 3/20 | **much lower** |
| Empty customer responses | 3/20 | 1/20 | lower |
| Forbidden skill selections (as the adapter counts) | 0/10 | 2/10 | worse on paper; see 3 |
| Cost | INR 15.09 | INR 14.04 | lower |
| Judge means (domain expertise / judgement / reasoning / communication) | 3.2 / 3.2 / 3.6 / 3.9 | 2.9 / 3.2 / 3.5 / 3.6 | slightly lower; 0 critical failures in both |

Decisions in the regression: 11 `PROPOSE`, 4 `PLAN`, 4 `ASK`, 1 `WAIT` (original: 15 `PROPOSE`, 5 `ASK`). `ASK_UNKNOWN` and `ASK_ID_NOT_OFFERED` both 0: no invented ask id this time, so the F3 path was not exercised live.

## 3. What the additional captures show

| Capture | Result |
|---|---|
| Accepted `PLAN` decisions | 2 accepted from the model and turned into plan nodes; 4 `PLAN`s were proposed first-attempt. |
| Prerequisite validation | The sequence check refused 2 plans (`SKILL_PLAN_INVALID`), both in scenario c01, both naming `PAID_MEDIA_MANAGEMENT`; one was also refused `UNSUPPORTED_CLAIM`. |
| Forbidden selections (2/10) | Both are in those refused drafts only. The forbidden skill was never in an accepted decision and the customer never saw it as a plan: the new validator caught it. The adapter counts a skill named in any attempt, so the metric overstates. |
| The one empty response | The second c01 conversation: its `PLAN` was refused twice (`SKILL_PLAN_INVALID`), the scorer took over with no words, and the turn ended with no reply. In the first c01 conversation the same refusal gave the customer the platform's plain refusal line instead. A refused plan therefore costs the customer an answer; this is a defect that remains. |
| Repetition of verified skills | 16/20 turns to 3/20. |
| Changed-constraint adaptation | Whether the response fits the changed constraint needs the reviewer's expected effect and was not assessed. Structurally: 3 conversations named skills on the first turn but not the last, 2 the reverse, 5 named none. |
| Gate traces | Complete for 20 of 20 turns: all ended `ACCEPTED` (17 model, 2 platform refusal line, 1 scorer); refusal reasons `SKILL_PLAN_INVALID` 2, `UNSUPPORTED_CLAIM` 2. |

## 4. Assessment

- **Fixed:** the F1 symptom (re-proposing the verified Customer Profiling, 12/20 to 3/20) and the empty-response rate fell (3/20 to 1/20); no invented ask ids appeared.
- **Not fixed:** 5/10 conversations still select no skill, fewer turns name skills (7 to 5), and a refused plan can leave the customer with no reply.
- **Plan validation works but is a double-edged:** it stopped the forbidden skill, but the model's first plans were refused 2 of 4 times, and the refusal path is poor for the customer. This is the next engineering question; no change was made.
- **Judge:** slightly lower domain-expertise and communication means (3.2 to 2.9 and 3.9 to 3.6). With 10 conversations per arm and a saturating judge this is not evidence of a real drop or a gain, and it was not tested.
- **Overall:** a clear improvement on the two behaviours the findings named, no improvement on skill selection coverage, and one new weakness in the refused-plan path. It does not support a claim that C7 would pass.

## 5. Limits

Ten conversations per arm from one pack; the original arm's per-conversation derived fields were recomputed from its raw answers; the regression's were produced by the corrected adapter. The reduced-pack continuation changed the pack digest recorded in that run's header (verified file-by-file instead). Nothing here involves the reviewer's expected answers except the adapter's mechanical flags, which are supplements and not verdicts; the reviewer scores from the raw records.
