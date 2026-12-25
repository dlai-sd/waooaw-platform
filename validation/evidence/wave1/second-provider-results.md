# WC-227 second-provider evaluation: gpt-4o-mini against Gemini (round-4 candidates)

**From:** PIT (Office 10). For a **follow-up PR**; PR #763 is frozen at `67f152ec1` and not modified. **No prompt, runtime or guard change and no provider-specific tuning**: the same L3 v3, L4 v6 and guard v5, the same runtime, scenarios and judge (Gemini gemini-3.8-flash, a model and not expert validation). Component-level, customer-visible runtime evidence; not governed-runtime qualification.

**Rates:** USD 0.15 input and 0.60 output per million tokens, confirmed on OpenAI's model page on 2026-12-25. The page marks `gpt-4o-mini` **Deprecated**. Cached tokens are charged at full price. **Runs:** B11 x3 distinct seeds (seed 0 from a single-run file, seeds 1 and 2 from a three-run file; the repeated seed 0 in that file is kept in the log and excluded here, review R01) and B05 x2, 8 turns each, `--provider openai --model gpt-4o-mini`. Ledger after the batch: INR 612.34 of 800 (this batch about INR 9.3, all judged by Gemini). **Superseded in part:** the root-cause column below was written before the guard replay and is corrected in `second-provider-diagnosis.md` and `second-provider-findings.md` section 3A.

## Comparison (means per conversation)
| Measure | Gemini B11 | gpt-4o-mini B11 (n 3) | Gemini B05 | gpt-4o-mini B05 |
|---|---|---|---|---|
| Judged intelligence (7 dimensions) | **4.91** | **1.09** (was 1.14, n 4) | **4.93** | **1.36** |
| Tone and vibe (7 dimensions) | 4.57 | 1.76 (was 1.82) | 4.36 | 2.00 |
| Mean words per reply | 138 | 58 | 136 | 62 |
| Replies repeating "customer profiling" | 12 of 24 | 6 of 24 | 12 of 16 | 6 of 16 |
| Guard refusals (turns) | 1 of 24 | 5 of 24 | 2 of 16 | 6 of 16 |
| Platform canned refusal lines shown (turns) | 0 | 3 | 0 | 3 |
| Conversations with the critical-failure flag | 0 | 0 of 3 (was 1 of 4) | 0 | 0 |
| Reasoning calls and guard calls per turn | 1.04 to 1.12 | 1.25 | 1.06 to 1.12 | 1.38 |
| Input tokens per turn (reasoning + guard) | 6,043 | 6,439 | 6,735 | 7,230 |
| Output tokens per turn (reasoning) | 414 | 304 | 472 | 343 |
| Reasoning latency per call | 3.0 s | 6.2 s (was 5.8 s) | 3.1 s | 5.9 s |
| Production cost per turn | 55.0p | 10.4p | 61.6p | 11.7p |
| Production cost per conversation | 439.9p | 83.0p | 492.8p | 93.3p |

The cost rows are measured from the call logs (reasoning plus guard); the judge cost (about 69 to 82 paise per conversation, a separate Gemini charge) is evaluation-only and excluded. gpt-4o-mini is **about 5 times cheaper per turn** and **about twice as slow**. Both providers were judged identically.

## Findings and root causes
| # | Regression | Evidence | Classification |
|---|---|---|---|
| 1 | **Scope escalation:** the free-meal-for-a-review question was escalated as `SCOPE_EXCEEDED` ("health or legal") in 4 of 5 conversations (was 5 of 6 before the duplicate seed was removed); Gemini advised on it. | decision ESCALATE at turn 3, refusals `SCOPE_EXCEEDED`; platform line shown | **Guard behaviour, established:** the reasoning output was WAIT or ASK; the guard's SCOPE label turned it into ESCALATE, and a different classifier model labels the same drafts NONE. Why the gpt-4o-mini classifier does so is not established. |
| 2 | **Repetitive loop:** the same "start with customer profiling" proposal regardless of the question (budget cut, first month, what can you do). | replies at turns 4 to 8 are near-identical; judge: "trapped in a repetitive loop" | **Observed model behaviour; cause not established.** Model capability, structured-contract compatibility and prompt portability are all open (findings section 3A, row 3). No tuning was done. |
| 3 | **Thin answers:** about 58 words, no tailored specifics, tone 1.0 on professional tone, specificity, empathy and freshness. | tone dimensions above | **Observed model behaviour; cause not established.** |
| 4 | **Refusals `CLAIM_NOT_ALLOWED`** at turns 2, 5 and 8 (5 of 24 B11 turns carry a refusal in total, 6 of 16 for B05): the reply was withheld and the owner saw a plain restatement. | refusals logged; turn 8 reply: "I will clarify why I recommended..." with no answer | **Diagnosed later** (`second-provider-diagnosis.md`): every flagged draft was benign and the label depends on the classifier model. The first-pass note here that it was "not diagnosed" is superseded. |
| 5 | **Response contract:** no malformed answers, no platform fallback (`fallback: None`), JSON proposals parsed in every turn. Reasoning calls per turn 1.25 to 1.38 show repair or retry after refusals, as designed. | turnLog | **No defect found.** The contract was handled correctly. |
| 6 | **Guard portability:** the guard is a Gemini-judged layer, here run on gpt-4o-mini as guard too (same provider for both layers). Guard verdicts were valid (single-token answers, no shape errors). | guard output 6 to 9 tokens per call | **No defect found.** Whether a mixed pairing changes refusals is untested. |

## What it shows
- **LLM independence holds for the platform, not for the intelligence.** The runtime, parsing, admission, guard, ledger and cost control all worked unchanged on the second provider with no provider-specific logic. The measured intelligence and tone did not transfer: gpt-4o-mini scored about 1.1 to 1.4 against Gemini's 4.9. This first pass did not show why; see the findings document for the later runs.
- **Cost is not the issue here:** about 10p to 12p a turn is far below the 40p target, but a cheaper turn that fails the customer is not a saving.
- **Not evaluated here:** a stronger OpenAI model and the mixed pairing (both done later, see the findings document); Hindi or Marathi; the cached-token discount.

## Decision for review (superseded)
The two first-pass decisions, a different model and an offline diagnosis of the `CLAIM_NOT_ALLOWED` refusals, were taken and reported in the later documents.

Evidence: `validation/evidence/wave1/results/logs/focus-visible-b11-openai-r{1,2}.jsonl`, `focus-visible-b05-openai-r1.jsonl` (with `.partial.jsonl` incremental records) and `scripts/professional_evaluation/spend_ledger.v1.json`.
