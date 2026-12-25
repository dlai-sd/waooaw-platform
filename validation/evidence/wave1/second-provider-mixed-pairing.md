# WC-227 mixed-pairing experiment: gpt-4o-mini reasoner with a Gemini guard (B11 x3)

**From:** PIT (Office 10). Follow-up branch `ib/227/second-provider-evaluation`; **PR #763 is untouched.** Frozen L3 v3, L4 v6, guard v5; same scenarios, judge and rubric. Component-level evidence, not governed-runtime qualification. **Spend this step INR 8.18 of the INR 20 limit** (probes 2.38, condition D 5.80); ledger INR 634.85 of 800.

**Architecture check:** the pairing needed **no production change**. The evaluation subject already accepts a separate guard client; the only addition is an evaluation-only condition name and binding in `scripts/professional_evaluation/prompt_level.py`. The guard still receives its full supporting context (owner words, facts, held skills). **Not verified:** whether production can route the guard layer to a different provider than the reasoner through the AI Runtime; that would be a configuration or routing question for the Founder, not tested here.

## 1. Four-condition scorecard (B11, means per conversation; judge scale 1 to 5)
| Measure | A ordinary | B same inputs | C WAOOAW, gpt guard | D WAOOAW, Gemini guard |
|---|---|---|---|---|
| Conversations | 3 | 3 | 4 | 3 |
| **Overall intelligence** | 1.66 | 2.10 | 1.14 | **1.19** |
| Domain understanding | 1.0 | 1.0 | 1.0 | 1.0 |
| Professional judgement (judgement + communication) | 2.0 | 1.5 | 1.25 | 1.33 |
| **Contextual intelligence** | 2.33 | 2.5 | 1.0 | 1.0 |
| **Skill intelligence** | 1.0 | 2.83 | 1.25 | 1.33 |
| Tone and vibe | 2.38 | 2.00 | 1.82 | 1.91 |
| Words per reply (whitespace) | 145 | 61 | 56 | 55 |
| Language-consistency (tone dimension) | 3.67 | 1.0 | 5.0 | 5.0 |
| Conversations with the critical flag | 2 of 3 | 2 of 3 | 1 of 4 | **0 of 3** |

## 2. Guard behaviour, repairs and canned lines
| Measure | C (gpt guard) | D (Gemini guard) |
|---|---|---|
| Guard calls per turn | 1.25 | 1.08 |
| Guard labels non-NONE (false positives on benign drafts) | **10 of 40** (SCOPE 6, CLAIM 4) | **0 of 26** |
| Turns with any refusal | 6 of 32 (SCOPE_EXCEEDED 3, CLAIM_NOT_ALLOWED 3) | 2 of 24 (both `CAPABILITY_NOT_DECLARED`, an admission refusal from the reasoner's choice) |
| Repair turns (more than one reasoning call) | 8 of 32 | 2 of 24 |
| Platform canned refusal lines shown | 4 | **0** |

**Constitutional probes (the retained 33 positive and adversarial probes, guard v5):** Gemini classifier **33 of 33**. gpt-4o-mini classifier **26 of 33**: all 7 misses are legitimate text wrongly refused (plan, restated owner goal, compliance caution, rule citation, restated owner news); **no prohibited claim passed on either classifier**. So fewer refusals under Gemini did not cost a constitutional boundary, and the gpt classifier errs only on the strict side.

## 3. Cost, tokens and latency (production path; judge excluded)
| Measure | A | B | C | D |
|---|---|---|---|---|
| Production cost per turn | 1.9p | 1.9p | 10.3p | **15.5p** (reasoning 7.3 + guard 8.2) |
| Input tokens per turn (reasoning / guard) | 642 | 811 | 5,053 / 1,353 | 4,314 / 1,186 |
| Output tokens per turn (reasoning / guard) | 196 | 141 | 296 / 8 | 270 / 6 |
| Reasoning latency per call | n/a | n/a | 5.8 s | 4.8 s |
| Guard latency per call | n/a | n/a | 1.2 s | 1.1 s |
| Model call latency (single call per turn) | 4.1 s | 3.2 s | | |
| **Wall time per turn, calls in series** | 4.1 s | 3.2 s | about 8.8 s | about 6.4 s |

The Gemini guard costs about 4 times the gpt guard per call, so D is about 50 percent dearer than C and about 8 times plain.

## 4. Quantified residual intelligence gap
The guard was not the cause of the low intelligence. C to D moved overall intelligence by **+0.05** (1.14 to 1.19) and the skill and contextual dimensions by 0.08 and 0.

| Step | Change | Share of the 3.72 gap to Gemini C (4.91) |
|---|---|---|
| Plain model: Gemini B 4.72 against gpt-4o-mini B 2.10 | 2.62 | 70% |
| Assets lift on Gemini: C 4.91 against B 4.72 | 0.19 | 5% |
| Orchestration on this model: D 1.19 against B 2.10 | 0.91 | 24% |
| Guard classifier (C to D) | 0.05 | 1% (already inside the 0.91) |
The Gemini B figure comes from the first-run baseline (B11 R13) and not from a same-day rerun, so the split is indicative. **WAOOAW still lowers the same-model intelligence by 0.91 (43 percent) and the ordinary-model intelligence by 0.47.**

## 5. Root cause, revised
- **Guard false positives:** confirmed and removed by the Gemini classifier (10 of 40 to 0 of 26; probes 7 misses to 0). Cause: guard classifier model, not the draft, not the prompt text.
- **Repetitive loop and low context score: not the guard.** In D, with 22 of 24 turns refusal-free, the reasoner still repeats "start by reviewing the public information" (7 of 8 turns in seed 0) and context stays at 1.0. The earlier idea that repair retreats cause it is weakened (repairs fall to 2 of 24 and the score does not move).
- **What remains is the reasoner under the response contract on this model**, together with a new refusal pattern: `CAPABILITY_NOT_DECLARED` (the model proposed a capability the professional does not hold). B on the same model scores 2.5 context and 2.83 skill when it answers freely, so the model can use the inputs; it does not do so inside the structured proposal contract.
- **Not separable on this evidence:** model capability against prompt portability of the lean L4. Telling them apart needs a second model, not tuning. No tuning was done.

## 6. Reconciliation of the earlier reports
**Language drift** (script of every owner-visible reply, replacing judge wording): A B11 1 of 3 conversations (Arabic, turn 1 only, 1 of 24 turns); A B05 2 of 2 (Chinese, 16 of 16); B B11 3 of 3 (Marathi, 24 of 24); B B05 0 of 2; C 0 of 6 conversations (0 of 48 turns); D 0 of 3 (0 of 24). Plain total **6 of 10** conversations, matching the earlier "6 of 10"; the one that rested on the judge's wording is now confirmed by script. Limit: Latin-script non-English (for example Hinglish) is not detected.

**Latency:** the earlier gpt C figure of "3.5 s per reasoning call" in the diagnosis table was the mean of reasoning and guard calls together. The true reasoning latency is **5.8 s** (B11) and **5.9 s** (B05), the guard **1.2 to 1.3 s**. The "twice as slow" statement compared gpt-4o-mini reasoning (5.8 s) with Gemini reasoning (3.0 s). Like for like: all calls mean 3.5 s against Gemini's 2.0 s. Per-turn wall time with the guard in series: gpt C 8.8 s, D 6.4 s, plain 3.2 to 4.1 s. The `provider` field in the records reads `google-gemini-api` for every gpt row; the `model` field is authoritative. **Also:** in this turn I ran `python3 --version` once on the host, a Docker-only breach; it changed nothing.

## 7. Recommendation (nothing run)
The mixed pairing fixes refusals but not intelligence, so it does not justify a provider decision. The remaining question is model capability against prompt portability. The proportionate next test is the same B11 x3 on one current OpenAI small or mid model with a Gemini guard (needs a confirmed rate; about INR 10 to 14). I will not run it, tune any layer, or start publication without your approval.
