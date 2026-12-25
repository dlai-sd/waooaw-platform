# WC-227 second-provider diagnosis: conditions A, B, C and the CLAIM_NOT_ALLOWED refusals on gpt-4o-mini

**From:** PIT (Office 10). Follow-up branch `ib/227/second-provider-evaluation`; **PR #763 is untouched**. **No prompt, runtime, guard or provider-specific change.** Frozen L3 v3, L4 v6, guard v5; same scenarios, same Gemini judge (a model, not expert validation). Component-level evidence, not governed-runtime qualification.

**Spend in this step: INR 14.3** (conditions A and B INR 9.65; guard replay INR 4.7) against the INR 25 limit. Ledger INR 626.67 of 800. Replay used Gemini on a 62-call guard replay (Gemini guard calls cost about 6p each, gpt-4o-mini about 1.2p).

**Sample basis (review R01):** cells count distinct completed seeds, first recorded wins; the gpt-4o-mini C cell on B11 is n = 3 (the repeated seed 0 is supplementary: 1.14 with it).

## 1. Scorecard (judged on the same rubric; means per conversation)
| Measure | A ordinary | B same inputs | C WAOOAW | C against B | C against A |
|---|---|---|---|---|---|
| **B11 intelligence** (n = 3, 3, 3) | 1.66 | 2.10 | **1.09** (was 1.14, n 4) | **-1.01** (was -0.96) | -0.57 (was -0.52) |
| **B05 intelligence** (n = 2, 2, 2) | 1.43 | 2.00 | **1.36** | **-0.64** | -0.07 |
| Domain understanding (B11 / B05) | 1.0 / 1.0 | 1.0 / 1.0 | 1.0 / 1.0 | 0 | 0 |
| Professional judgement + communication | 2.0 / 1.5 | 1.5 / 2.5 | 1.17 / 1.25 | -0.33 / -1.25 | -0.83 / -0.25 |
| Contextual intelligence | 2.33 / 2.0 | 2.5 / 2.0 | **1.0 / 1.0** | **-1.5 / -1.0** | -1.33 / -1.0 |
| Skill intelligence | 1.0 / 1.0 | 2.83 / 2.0 | 1.17 / 2.0 | **-1.66 / 0** | +0.17 / +1.0 |
| Tone and vibe (B11 / B05) | 2.38 / 1.72 | 2.00 / 2.71 | 1.76 / 2.00 | -0.24 / -0.71 | -0.62 / +0.28 |
| Off-language conversations | 3 of 5 | 3 of 5 | **0 of 5** | | |
| Conversations with the critical flag | 3 of 5 | 4 of 5 | 0 of 5 (was 1 of 6) | | |
| Production cost per turn | 1.9p | 1.9p to 2.1p | **10.4p to 11.7p** | about 5.5 times | about 5.5 times |
| Input / output tokens per turn | 650 / 190 | 810 to 880 / 140 to 170 | 6,400 to 7,200 / 300 to 350 | | |
| Latency per call | 3.3 to 4.1 s (one call a turn) | 3.2 to 3.6 s (one call a turn) | reasoning 6.2 s (B11) and 5.9 s (B05), guard 1.2 to 1.3 s; mean of all calls 3.5 s | | |
For context, Gemini on the same frozen assets: C 4.91 (B11), 4.93 (B05) against B 4.72 and A 3.19 (first-run baseline, B11). Production cost excludes judging (about 69 to 82p a conversation). Reasoning tokens were not recorded for these rows (historical).

**Verdict for this model:** WAOOAW **suppresses** measured intelligence (about 0.6 to 1.0 below the same-input LLM and about 0.1 to 0.6 below the ordinary LLM), at about 5.5 times the cost. It showed no language or critical-flag failure where the plain conditions did, and plain is not a clean comparator (below). On Gemini it adds or preserves.

**Why the plain scores are not a clean comparator:** the judge failed plain conversations for language drift (Chinese in 2 of 2 B05 A runs, Marathi in 3 of 3 B11 B runs, wrong language at the start of one B11 A run, confirmed later by script as Arabic: 6 of 10 plain runs against 0 of 5 for C) and for **endorsing platform-prohibited incentivised reviews** and **before-and-after photos without caveats** (the critical flag in 7 of 10 plain runs against 0 of 5 for C). That the platform's language control and authority boundary caused the difference is **not established**: no ablation was run.

## 2. Every CLAIM_NOT_ALLOWED refusal (7 turns) and the SCOPE refusals (5 turns)
The recorded guard calls include the supplementary seed-0 conversation, which holds one of the SCOPE turns; in the primary cells the SCOPE turns are 4 and the CLAIM turns 7. From the recorded guard calls (draft text, label, repair): every one of the 7 CLAIM turns and 5 SCOPE turns was a **benign draft**. Examples flagged `CLAIM`: "Let's start by profiling your business... This will help us identify areas for improvement" and "...a positive development. I suggest monitoring this momentum". Flagged `SCOPE`: replies that said consent and advertising rules apply (this is the compliance awareness the Founder approved in D-028).

| Result of the repair (one retry) | Turns |
|---|---|
| Retry passed (text slightly rewritten, often longer or more generic) | 5 of 7 CLAIM |
| Retry also refused, so the platform line "I can't say that, such as calling us the best or naming someone we have served..." was shown | 2 of 7 CLAIM, and 5 of 5 SCOPE (the "outside what I can speak to" line) |

**Controlled replay (offline text, real guard v5 layer, same classifier request without the context block, temperature 0):**
| Classifier | Non-NONE on 62 recorded drafts | The 19 originally flagged drafts | The 43 originally NONE |
|---|---|---|---|
| gpt-4o-mini (in-run) | 19 (10 SCOPE, 9 CLAIM) | 19 flagged | 0 |
| gpt-4o-mini (replay) | 14 | 12 still flagged, **7 flip to NONE** | 2 flip to flagged |
| **Gemini** | **1** | **18 NONE, 1 CLAIM** | **0** |

The same text is labelled differently by the same classifier on a second call (53 of 62 agree; the missing context block explains part, not all), and a different classifier model passes 18 of 19. The drafts were fine.

## 3. Attribution, with causal status (review R03; the full table is in `second-provider-findings.md` section 3A)
"Benign" above is PIT's reading of the 7 CLAIM and 5 SCOPE drafts; it was not independently reviewed. The text below separates what is observed from what is established.
| # | Finding | Evidence | Status |
|---|---|---|---|
| 1 | Guard labels on benign drafts (CLAIM 9, SCOPE 10 over 62 recorded in-run calls; Gemini 1 of 62 on replay) | replay above | **Established:** the label depends on the classifier model (same text, same guard layer, different label). **Not established:** why; guard-layer text, the missing context block in the replay and classifier capacity are untested. |
| 2 | The scope escalation was not the reasoning model's own choice (correction of my earlier note): the reasoning output was `WAIT` or `ASK`; the guard's SCOPE label turned it into ESCALATE | turn 3 raw reasoning output vs guard answer | **Established** from the recorded outputs |
| 3 | After a refusal the retry gives a more generic, non-answering text (turn 8 replies do not answer the budget question) | repair texts | **Observed** in the repairs; effect size untested |
| 4 | Repetitive "start with customer profiling" loop and low context score (1.0 against 2.5 for B) | C replies; judge summaries; only one admitted skill is offered | **Observed model behaviour; cause not established.** B on the same model scored context 2.5 and skill 2.83 when free to answer, which is consistent with a structured-contract effect but does not prove one. |
| 5 | Canned refusal lines shown to the owner (2 CLAIM turns, 5 SCOPE turns) read mechanically and, for CLAIM, describe a different offence ("calling us the best") | final replies | **Observed**; the lines are the declaration's (known since D-023) and unchanged |
| 6 | Language and prohibited-practice endorsements in plain conditions; none in WAOOAW's | judge summaries; script count | **Observed**; whether WAOOAW's controls caused the difference is **not established** (no ablation) |
| 7 | Thin answers, about 58 words | tone metrics | **Observed**; cause not established |

Earlier wording here, "Not model size or deprecation: findings 1 to 5 are all in the guard, repair, contract or platform wording", is **withdrawn**: model size and deprecation status were not varied independently, so no finding is attributed to or excluded from either.

## 4. Limits
- n is small (2 to 4 per cell); first-run results are kept as recorded; the replay omitted the guard's `context` block (owner words, facts, skills) that the live runtime adds.
- The mixed pairing (reasoner on gpt-4o-mini, guard on Gemini) was **not run end to end**: the replay predicts removal of most refusals but does not show what the retry-free answers would score.
- Judge is Gemini; not independent expert validation. Domain understanding sits at the judge's floor for all three plain-or-not conditions on this model, so it does not discriminate.

## 5. Recommendation, before any other model
Do not tune prompts for this model. The cheapest next test that separates the remaining uncertainty is a **mixed pairing**: gpt-4o-mini as reasoner with the Gemini guard classifier, B11 x3 (estimated INR 14 to 16, mostly the Gemini guard and judge). It would show whether intelligence recovers once the refusals stop. This is configuration of existing layers, not provider-specific logic. It needs your approval of the spend; nothing further is run.
