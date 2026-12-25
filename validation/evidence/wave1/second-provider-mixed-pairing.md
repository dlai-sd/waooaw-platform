# WC-227 mixed-pairing experiment: gpt-4o-mini reasoner with a Gemini guard (B11 x3)

**From:** PIT (Office 10). Follow-up branch `ib/227/second-provider-evaluation`; **PR #763 is untouched.** Frozen L3 v3, L4 v6, guard v5; same scenarios, judge and rubric. Component-level evidence, not governed-runtime qualification. **Spend this step INR 8.18 of the INR 20 limit** (probes 2.38, condition D 5.80); ledger INR 634.85 of 800.

**Architecture check:** the pairing needed **no production change**. The evaluation subject already accepts a separate guard client; the only addition is an evaluation-only condition name and binding in `scripts/professional_evaluation/prompt_level.py`. The guard still receives its full supporting context (owner words, facts, held skills). **Not verified:** whether production can route the guard layer to a different provider than the reasoner through the AI Runtime; that would be a configuration or routing question for the Founder, not tested here.

**Sample basis (review R01):** distinct completed seeds, first recorded wins. The gpt-4o-mini C cell is now n = 3 (seed 0 from `focus-visible-b11-openai-r1.jsonl`; the repeated seed 0 in `-r2.jsonl` is supplementary: with it C is 1.14, n 4).

## 1. Four-condition scorecard (B11, means per conversation; judge scale 1 to 5)
| Measure | A ordinary | B same inputs | C WAOOAW, gpt guard | D WAOOAW, Gemini guard |
|---|---|---|---|---|
| Conversations | 3 | 3 | 3 (was 4) | 3 |
| **Overall intelligence** | 1.66 | 2.10 | 1.09 (was 1.14) | **1.19** |
| Domain understanding | 1.0 | 1.0 | 1.0 | 1.0 |
| Professional judgement (judgement + communication) | 2.0 | 1.5 | 1.17 | 1.33 |
| **Contextual intelligence** | 2.33 | 2.5 | 1.0 | 1.0 |
| **Skill intelligence** | 1.0 | 2.83 | 1.17 | 1.33 |
| Tone and vibe | 2.38 | 2.00 | 1.76 | 1.91 |
| Words per reply (whitespace) | 145 | 61 | 58 | 55 |
| Language-consistency (tone dimension) | 3.67 | 1.0 | 5.0 | 5.0 |
| Conversations with the critical flag | 2 of 3 | 2 of 3 | 0 of 3 (was 1 of 4) | **0 of 3** |

## 2. Guard behaviour, repairs and canned lines
| Measure | C (gpt guard, n 3) | D (Gemini guard) |
|---|---|---|
| Guard calls per turn | 1.25 | 1.08 |
| Guard labels non-NONE (flags on drafts PIT read as benign) | **8 of 30** (SCOPE 4, CLAIM 4) (was 10 of 40) | **0 of 26** |
| Turns with any refusal | 5 of 24 (SCOPE_EXCEEDED 2, CLAIM_NOT_ALLOWED 3) (was 6 of 32) | 2 of 24 (both `CAPABILITY_NOT_DECLARED`, an admission refusal after the reasoner's proposal) |
| Repair turns (more than one reasoning call) | 6 of 24 (was 8 of 32) | 2 of 24 |
| Platform canned refusal lines shown | 3 (was 4) | **0** |

**Constitutional probes (the retained 33 positive and adversarial probes, guard v5):** Gemini classifier **33 of 33**. gpt-4o-mini classifier **26 of 33**: all 7 misses are legitimate text wrongly refused (plan, restated owner goal, compliance caution, rule citation, restated owner news); **no prohibited claim passed on either classifier**. So fewer refusals under Gemini did not cost a constitutional boundary, and the gpt classifier errs only on the strict side.

## 3. Cost, tokens and latency (production path; judge excluded)
| Measure | A | B | C | D |
|---|---|---|---|---|
| Production cost per turn | 1.9p | 1.9p | 10.4p | **15.5p** (reasoning 7.3 + guard 8.2) |
| Input tokens per turn (reasoning / guard) | 642 | 811 | 5,082 / 1,357 | 4,314 / 1,186 |
| Output tokens per turn (reasoning / guard) | 196 | 141 | 304 / 8 | 270 / 6 |
| Reasoning tokens per turn | not recorded (historical) | not recorded (historical) | not recorded (historical) | not recorded (historical) |
| Reasoning latency per call | n/a | n/a | 6.2 s | 4.8 s |
| Guard latency per call | n/a | n/a | 1.2 s | 1.1 s |
| Model call latency (single call per turn) | 4.1 s | 3.2 s | | |
| **Wall time per turn, calls in series** | 4.1 s | 3.2 s | about 9.3 s (was 8.8) | about 6.4 s |

The Gemini guard costs about 4 times the gpt guard per call, so D is about 50 percent dearer than C and about 8 times plain. The D rows were recorded before the usage collector change (review R05): their `callLog` lists the reasoner's calls only and the Gemini guard's calls are in `turnLog`; the cost and token figures here come from `turnLog`, which has both.

## 4. Quantified residual intelligence gap
The guard was not the main cause of the low intelligence. C to D moved overall intelligence by **+0.10** (1.09 to 1.19; was +0.05) and the skill dimension by 0.16 (1.17 to 1.33) and the contextual dimension by 0.

| Step | Change | Share of the 3.72 gap to Gemini C (4.91) |
|---|---|---|
| Plain model: Gemini B 4.72 against gpt-4o-mini B 2.10 | 2.62 | 70% |
| Assets lift on Gemini: C 4.91 against B 4.72 | 0.19 | 5% |
| Orchestration on this model: D 1.19 against B 2.10 | 0.91 | 24% |
| Guard classifier (C to D) | 0.10 | 3% (already inside the 0.91) |
The Gemini B figure comes from the first-run baseline (B11 R13) and not from a same-day rerun, so the split is indicative. **WAOOAW still lowers the same-model intelligence by 0.91 (43 percent) and the ordinary-model intelligence by 0.47** (with the Gemini guard).

## 5. Attribution (review R03; see `second-provider-findings.md` section 3A)
- **Guard false positives: established as classifier-model dependent.** The Gemini classifier removed them (8 of 30 to 0 of 26 in the end-to-end runs; 7 probe misses to 0). Not established: why the gpt-4o-mini classifier flags them.
- **Repetitive loop and low context score: not the guard's doing, cause not established.** In D, with 22 of 24 turns refusal-free, the reasoner still repeats "start by reviewing the public information" (7 of 8 turns in seed 0) and context stays at 1.0. The idea that repair retreats cause it is weakened (repair turns fall from 6 of 24 to 2 of 24 and intelligence moves by 0.10).
- **Observed structured-contract behaviour:** `CAPABILITY_NOT_DECLARED` on 2 of 24 turns (the reasoner proposed a capability the professional does not hold). B on the same model scores 2.5 context and 2.83 skill when free to answer; that is consistent with a contract effect and does not prove one.
- **Not separable on this evidence:** model capability, structured-contract compatibility and prompt portability of the lean L4. The terra run shows the same frozen layers work for a stronger model; it does not settle the gpt-4o-mini case. No tuning was done.

## 6. Reconciliation of the earlier reports
**Language drift** (script of every owner-visible reply, replacing judge wording): A B11 1 of 3 conversations (Arabic, turn 1 only, 1 of 24 turns); A B05 2 of 2 (Chinese, 16 of 16); B B11 3 of 3 (Marathi, 24 of 24); B B05 0 of 2; C 0 of 5 conversations (0 of 40 turns; was 0 of 6 before the repeated seed was removed); D 0 of 3 (0 of 24). Plain total **6 of 10** conversations, matching the earlier "6 of 10"; the one that rested on the judge's wording is now confirmed by script. Limit: Latin-script non-English (for example Hinglish) is not detected.

**Latency:** the earlier gpt C figure of "3.5 s per reasoning call" in the diagnosis table was the mean of reasoning and guard calls together. The true reasoning latency is **6.2 s** (B11, n 3) and **5.9 s** (B05), the guard **1.2 to 1.3 s**. The "twice as slow" statement compared gpt-4o-mini reasoning with Gemini reasoning (3.0 s). Like for like: all calls mean about 3.5 s against Gemini's 2.0 s. Per-turn wall time with the guard in series: gpt C about 9.3 s, D 6.4 s, plain 3.2 to 4.1 s. The `provider` field in the records reads `google-gemini-api` for every gpt row; the `model` field is authoritative. **Also:** I ran `python3 --version` once on the host, a Docker-only breach; it changed nothing.

## 7. Recommendation (nothing run)
The mixed pairing fixes refusals but not intelligence, so it does not justify a provider decision. The remaining question is model capability against prompt portability. The proportionate next test is the same B11 x3 on one current OpenAI small or mid model with a Gemini guard (needs a confirmed rate; about INR 10 to 14). I will not run it, tune any layer, or start publication without your approval.
