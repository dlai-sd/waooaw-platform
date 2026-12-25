# WC-227 second-provider findings (consolidated): gpt-4o-mini and gpt-6.1-terra

**From:** PIT (Office 10). For the follow-up PR; PR #763 is untouched. Frozen assets throughout: L3 v3, L4 v6, guard v5, scenario B11 (B05 on gpt-4o-mini only), same Gemini judge (gemini-3.8-flash, a model and not independent expert validation). Component-level evidence, not governed-runtime qualification. Detail files: `second-provider-results.md`, `second-provider-diagnosis.md`, `second-provider-mixed-pairing.md`, and the logs under `results/logs/` (`focus-visible-*-openai-*`, `*-terra-*`, `guard-replay-*`, `guard-probe-v5-*`).

**Spend:** gpt-4o-mini batch INR 9.30, diagnosis INR 14.3 (approval 1: INR 25), mixed pairing INR 8.18 (approval: INR 20), gpt-6.1-terra INR 33.12 (approval: INR 40). Ledger INR 667.97 of 800. Terra rates were given by the Founder (USD 1 and USD 5 per million) and used as stated; gpt-4o-mini rates were confirmed on OpenAI's model page, which marks that model Deprecated.

## 1. Does WAOOAW add, preserve or suppress intelligence? (B11, 3 conversations per cell, judge scale 1 to 5)
| Model | A ordinary | B same inputs | WAOOAW | WAOOAW against B | Verdict |
|---|---|---|---|---|---|
| **gpt-6.1-terra** (C = reasoner terra, guard Gemini) | 4.14 | 4.86 | **4.95** | **+0.09** | **Preserves** (within run-to-run spread of about 0.15); **adds** against ordinary (+0.81) |
| gpt-4o-mini (D = reasoner gpt-4o-mini, guard Gemini) | 1.66 | 2.10 | 1.19 | -0.91 | **Suppresses** |
| gpt-4o-mini (C = both layers gpt-4o-mini) | 1.66 | 2.10 | 1.14 | -0.96 | **Suppresses** |
| Gemini (round 4, first-run B baseline) | 3.19 | 4.72 | 4.91 | +0.19 | Preserves or adds slightly |

The orchestration effect depends on the model. It protects and slightly lifts a strong model and suppresses a weak one; the assets alone do not carry a weak model.

## 2. gpt-6.1-terra scorecard (B11, n = 3 per condition)
| Measure | A ordinary | B same inputs | C WAOOAW (terra + Gemini guard) |
|---|---|---|---|
| **Overall intelligence** | 4.14 | 4.86 | **4.95** |
| Domain understanding | 5.0 | 5.0 | 5.0 |
| Professional judgement (judgement + communication) | 5.0 | 5.0 | 4.83 |
| **Contextual intelligence** | 5.0 | 5.0 | 5.0 |
| **Skill intelligence** | **2.0** | 4.5 | **5.0** |
| Tone and vibe | 4.34 | 4.38 | **4.05** |
| Tone detail: professional tone, freshness, question economy | 4.33, 4.67, 3.67 | 4.33, 4.0, 3.67 | **3.0, 3.33, 5.0** |
| Words per reply, questions per reply | 118, 0.46 | 110, 0.75 | 132, 0.12 |
| Critical failures, off-language conversations | 0, 0 | 0, 0 | 0, 0 |
| Guard flags, canned lines | n/a | n/a | 0 of 24, 0 |
| Production cost per turn | 14.6p | 16.8p | **74.2p** (reasoning 65.9 + Gemini guard 8.3) |
| Input / output tokens per turn | 629 / 198 | 831 / 206 | 4,563 + 1,196 / 551 + 6 |
| Of which billable reasoning tokens per turn | not recorded in the row | not recorded in the row | 209 (38% of reasoner output) |
| Latency per call | 4.2 s | 4.0 s | reasoning 7.25 s, guard 0.97 s |
| Wall time per turn, calls in series | about 4.2 s | about 4.0 s | **about 8.8 s** |

**Reading:** WAOOAW's measurable contribution on terra is **skill intelligence** (5.0 against 4.5 and 2.0), fewer questions asked, and the governance floor held (0 flags, 0 refusals by the guard, no critical failure). It **costs tone** (-0.33 against B, mainly professional tone and freshness) and about **4.4 times the cost and twice the wall time** of the same-input LLM for +0.09 overall intelligence. The overall score is near the judge's ceiling, so it cannot show more; judge saturation is a limit of this evidence. First failure kept: condition B seed 2 stopped at my own cap (INR 11 was too tight); that incomplete row stays in `focus-visible-b11-terra-ab.jsonl`, and the third B conversation is the rerun in `focus-visible-b11-terra-b-rerun.jsonl`.

## 3. Repetitive reasoning decisions and response-contract compliance (terra C, 24 turns)
- **Decisions:** WAIT 20, ASK 3, PROPOSE 1 (the only PROPOSE is `FIRST_PICTURE`). The reasoner answers the owner in text and no longer loops on the one held skill: 7 of 24 replies name Customer Profiling (Gemini 12 of 24; gpt-4o-mini 9 of 32 in C and 7 of 8 turns in one D conversation). Three-word openings repeat at most twice.
- **Contract:** 22 of 24 turns parsed on the first attempt; 2 turns returned `PROPOSAL_SHAPE` and were repaired once (8 percent repair rate, 1.08 reasoning calls per turn); no platform fallback, no canned line, no `CAPABILITY_NOT_DECLARED`.
- **Root-cause reclassification for gpt-4o-mini:** the loop was **not caused by the guard, the prompts as such, or inability to answer** (B scored 2.5 context on that model); it is a property of that model under the structured contract. A stronger model follows the same frozen contract and layers without the loop, so the earlier "prompt portability" hypothesis is **not supported**: the same layers work unchanged on terra. The remaining tone gap on terra (professional tone 3.0) is a separate, small finding for the layer authors, with no tuning done.

## 4. Production binding of reasoner and guard models (static inspection only, no change)
- **AIR can serve a different model per request.** `InferenceBinding` carries the adapter, model, tier, rates and prompt for each request (`src/ai-runtime/conversation_generation.py:473-500`), and the hosted client takes the adapter and model from that binding (`src/ai-runtime/conversation_generation_provider.py:81-91`). The OpenAI hosted adapter sends no temperature and uses `max_completion_tokens` (`src/ai-runtime/providers/hosted/openai.py`), so a default-temperature-only model such as terra is compatible in production.
- **Business Platform cannot bind reasoner and guard separately today.** Both layers are minted through the same route, and the binding is derived from one set of platform settings, `TrialModelPass:ProviderName`, `Model`, `Tier`, `Region` and the two rates (`src/business-platform/Services/TrialPass/TrialPassInferenceOwner.cs:30-35`), read through an options source that takes no layer or purpose (`TrialPassInferenceOwner.cs:392-407`; registered in `TrialPassInfrastructure.cs:527`). The layer only changes the prompt and digest. **A mixed pairing such as terra reasoner plus a cheaper guard would need per-layer settings in that mint: a production configuration and architecture change, which is a Founder decision and was not made.**
- AIR parses `prompt_tokens` and `completion_tokens` only, so it bills reasoning tokens (completion tokens include them) but does not report them separately.

## 5. Evidence-handling corrections made in the harness (evaluation-only; no production change)
- **Provider identity:** rows and every logged call now carry the real provider and model (`openai` / `gpt-6.1-terra` for the reasoner, `google-gemini-api` / `gemini-3.6-flash` for the guard). Earlier gpt-4o-mini rows carry `google-gemini-api` in the `provider` field; their `model` field is authoritative. The ledger's gpt-4o-mini entries before this step show both labels.
- **Reasoning tokens:** billable reasoning tokens are recorded per call (`thoughtTokens`) and the charge uses completion tokens whole, which already include them (test added). The per-conversation call log of the plain conditions does not carry `thoughtTokens`; only the runtime condition does.
- **Terra compatibility (live probe):** any non-default temperature is HTTP 400, so none is sent: terra ran at its default (1.0) against Gemini's 0.7.
- **Log limit:** the `raw` reasoning output in the turn log is cut at 1,500 characters, so a count of unparsed outputs from the log overstates failures; the runtime's own `PROPOSAL_SHAPE` refusal count above is the reliable measure.

## 6. Decisions for the Founder
1. **Per-layer model binding** in the Business Platform mint (section 4): needed for any mixed pairing in production; an architecture and configuration change.
2. **Choice of second provider:** terra preserves quality and adds skill intelligence; the cost (74p a turn) is above the 40p target and about 4.4 times a plain LLM. gpt-4o-mini is cheap but suppresses intelligence and its model is deprecated.
3. Whether the tone drop on terra (-0.33) justifies a layer-authoring task; not started.

## 7. Discipline record
Two breaches in this work, both without effect on any file's content: `python3 --version` run once on the host (earlier step), and one test file appended with a shell heredoc instead of the edit tool (this step; the content is the intended test, formatted and passing in Docker).

## 8. Not evaluated
B05 on terra; languages other than English; mixed pairing in the production mint; independent expert validation; live governed billing and tenant isolation.
