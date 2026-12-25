# WC-227 second-provider findings (consolidated): gpt-4o-mini and gpt-6.1-terra

**From:** PIT (Office 10). For the follow-up PR; PR #763 is untouched. Frozen assets throughout: L3 v3, L4 v6, guard v5, scenario B11 (B05 on gpt-4o-mini only), same Gemini judge (gemini-3.8-flash, a model and not independent expert validation). Component-level evidence, not governed-runtime qualification. Detail files: `second-provider-results.md`, `second-provider-diagnosis.md`, `second-provider-mixed-pairing.md`, and the logs under `results/logs/` (`focus-visible-*-openai-*`, `*-terra-*`, `guard-replay-*`, `guard-probe-v5-*`).

**Spend:** gpt-4o-mini batch INR 9.30, diagnosis INR 14.3 (approval 1: INR 25), mixed pairing INR 8.18 (approval: INR 20), gpt-6.1-terra INR 33.12 (approval: INR 40). Ledger INR 667.97 of 800. Terra rates were given by the Founder (USD 1 and USD 5 per million) and used as stated; gpt-4o-mini rates were confirmed on OpenAI's model page, which marks that model Deprecated.

## 1. Does WAOOAW add, preserve or suppress intelligence? (B11; judge scale 1 to 5)

**Sample basis (corrected, PR #764 review R01).** Each cell counts **distinct completed seeds, first recorded wins**. Two cells earlier counted a repeated seed: terra B (seed 2 never completed, and the rerun reused seed 0) and gpt-4o-mini C (the single-run file and the three-run file both held seed 0). The repeated conversations are kept in their log files and shown below as supplementary, not in the primary cells. Terra B is therefore **n = 2** (seeds 0 and 1); gpt-4o-mini C is n = 3 (seed 0 from `focus-visible-b11-openai-r1.jsonl`, seeds 1 and 2 from `-r2.jsonl`).

| Model | A ordinary | B same inputs | WAOOAW | WAOOAW against B | Verdict |
|---|---|---|---|---|---|
| **gpt-6.1-terra** (C = reasoner terra, guard Gemini) | 4.14 (n 3) | 4.93 (n 2) | **4.95** (n 3) | **+0.02** | **Preserves** (the spread of single runs is about 0.15, so the difference is not distinguishable); **adds** against ordinary (+0.81) |
| gpt-4o-mini (D = reasoner gpt-4o-mini, guard Gemini) | 1.66 | 2.10 | 1.19 | -0.91 | **Suppresses** |
| gpt-4o-mini (C = both layers gpt-4o-mini) | 1.66 | 2.10 | **1.09** (was 1.14, n 4) | **-1.01** (was -0.96) | **Suppresses** |
| Gemini (round 4, first-run B baseline) | 3.19 | 4.72 | 4.91 | +0.19 | Preserves or adds slightly |

Supplementary, not in the cells: terra B with the repeated-seed rerun (n 3) is 4.86 (runs 5.0, 4.86, 4.71); gpt-4o-mini C with the repeated seed 0 (n 4) is 1.14. Neither changes a verdict. The orchestration effect depends on the model: it protects a strong model and suppresses a weak one; this evidence does not show why.

## 2. gpt-6.1-terra scorecard (B11; A n = 3, B n = 2 distinct seeds, C n = 3)
| Measure | A ordinary | B same inputs (n 2) | C WAOOAW (terra + Gemini guard) |
|---|---|---|---|
| **Overall intelligence** | 4.14 | 4.93 (was 4.86, n 3) | **4.95** |
| Domain understanding | 5.0 | 5.0 | 5.0 |
| Professional judgement (judgement + communication) | 5.0 | 5.0 | 4.83 |
| **Contextual intelligence** | 5.0 | 5.0 | 5.0 |
| **Skill intelligence** | **2.0** | 4.75 (was 4.5) | **5.0** |
| Tone and vibe | 4.34 | 4.58 (was 4.38) | **4.05** |
| Tone detail: professional tone, freshness, question economy | 4.33, 4.67, 3.67 | 4.5, 4.5, 4.0 | **3.0, 3.33, 5.0** |
| Words per reply, questions per reply | 118, 0.46 | 108, 0.56 | 132, 0.12 |
| Critical failures, off-language conversations | 0, 0 | 0, 0 | 0, 0 |
| Guard flags, canned lines | n/a | n/a | 0 of 24, 0 |
| Production cost per turn | 14.6p | 16.3p (was 16.8p) | **74.2p** (reasoning 65.9 + Gemini guard 8.3) |
| Input / output tokens per turn | 629 / 198 | 817 / 200 | 4,563 + 1,196 / 551 + 6 |
| Of which reasoning tokens per turn | not recorded (historical) | not recorded (historical) | 209 (38% of reasoner output) |
| Latency per call | 4.2 s | 3.9 s | reasoning 7.25 s, guard 0.97 s |
| Wall time per turn, calls in series | about 4.2 s | about 3.9 s | **about 8.8 s** |

**Reading:** WAOOAW's measurable contribution on terra is **skill intelligence** (5.0 against 4.75 and 2.0), fewer questions asked, and the governance floor held (0 flags, 0 guard refusals, no critical failure). It **costs tone** (-0.53 against B, mainly professional tone 3.0 against 4.5 and freshness 3.33 against 4.5) and about **4.5 times the cost and 2.3 times the wall time** of the same-input LLM for +0.02 overall intelligence. The overall score is near the judge's ceiling, so it cannot show more; judge saturation limits this evidence. First failure kept: condition B seed 2 stopped at my own cap (INR 11 was too tight); that incomplete row stays in `focus-visible-b11-terra-ab.jsonl`. The rerun in `focus-visible-b11-terra-b-rerun.jsonl` reused seed 0 and is supplementary only.

## 3. Repetitive reasoning decisions and response-contract compliance (terra C, 24 turns)
- **Decisions:** WAIT 20, ASK 3, PROPOSE 1 (the only PROPOSE is `FIRST_PICTURE`). The reasoner answers the owner in text and no longer loops on the one held skill: 7 of 24 replies name Customer Profiling (Gemini 12 of 24; gpt-4o-mini 9 of 32 in C and 7 of 8 turns in one D conversation). Three-word openings repeat at most twice.
- **Contract:** 22 of 24 turns parsed on the first attempt; 2 turns returned `PROPOSAL_SHAPE` and were repaired once (8 percent repair rate, 1.08 reasoning calls per turn); no platform fallback, no canned line, no `CAPABILITY_NOT_DECLARED`.
- **Attribution:** see the causal-status table in section 3A. The earlier sentence here, that the gpt-4o-mini loop was "not caused by the guard, the prompts as such, or inability to answer" and that prompt portability was "not supported", **overstated the evidence and is withdrawn** (PR #764 review R03). What the terra run shows is narrower: the same frozen layers and contract work for a stronger model.

## 3A. Causal status: what is observed, what is established, what is not (R03)
| # | Observation | Class | Established | Not established |
|---|---|---|---|---|
| 1 | The gpt-4o-mini guard classifier labelled benign drafts `SCOPE` or `CLAIM` (8 of 30 calls in C on B11; 9 of 22 on B05) | Guard behaviour | The label depends on the classifier model: the same 62 recorded drafts and the same guard v5 layer give 14 non-NONE on gpt-4o-mini and 1 on Gemini; gpt-4o-mini disagrees with its own first labels on 9 of 62 on replay | Why. Not isolated: guard-layer text, the replay's missing context block, and the classifier's capacity are all untested |
| 2 | Turn-3 ESCALATE and the canned "outside what I can speak to" line on gpt-4o-mini | Guard behaviour | The reasoner answered `WAIT` or `ASK`; the guard's `SCOPE` label caused the escalation (raw outputs and refusal codes) | Whether the SCOPE label was wrong in principle: the drafts mentioned compliance, which the Founder allowed in D-028 |
| 3 | Repetitive "start by reviewing the public information" on gpt-4o-mini, with context 1.0 and skill about 1.2 | Observed model behaviour | It persists with the Gemini guard and with 22 of 24 turns refusal-free, so the guard is not its main cause | The cause. Model capability, structured-contract compatibility and instruction-following are all open. B on the same model scored context 2.5 and skill 2.83 when free to answer, which fits a contract effect but does not prove one |
| 4 | Retries after a refusal are more generic | Contract and guard interplay | Seen in the recorded repairs | Its size; weakened as the main cause (repair turns fell from 6 of 24 to 2 of 24 with intelligence +0.10) |
| 5 | `CAPABILITY_NOT_DECLARED` on 2 of 24 turns (gpt-4o-mini, Gemini guard) | Structured-contract compatibility | The reasoner proposed a capability the professional does not hold | Why |
| 6 | `PROPOSAL_SHAPE` on 2 of 24 turns (terra), repaired once | Structured-contract compatibility | Parsed on retry, no fallback | Why; not examined |
| 7 | Terra scores lower on tone than B (-0.53; professional tone 3.0 against 4.5) | Observed model behaviour under the layers | Measured | Whether layer wording or the model's own style causes it |
| 8 | Plain gpt-4o-mini conversations drifted language and endorsed prohibited incentives; WAOOAW's had none | Observed model behaviour | Counted by script and by judge | That WAOOAW's controls caused the difference: no ablation was run |

Nothing in this table is attributed to model size or deprecation status: neither was varied independently.

## 4. Production binding of reasoner and guard models (static inspection only, no change)
- **AIR can serve a different model per request.** `InferenceBinding` carries the adapter, model, tier, rates and prompt for each request (`src/ai-runtime/conversation_generation.py:473-500`), and the hosted client takes the adapter and model from that binding (`src/ai-runtime/conversation_generation_provider.py:81-91`). The OpenAI hosted adapter sends no temperature and uses `max_completion_tokens` (`src/ai-runtime/providers/hosted/openai.py`), so a default-temperature-only model such as terra is compatible in production.
- **Business Platform cannot bind reasoner and guard separately today.** Both layers are minted through the same route, and the binding is derived from one set of platform settings, `TrialModelPass:ProviderName`, `Model`, `Tier`, `Region` and the two rates (`src/business-platform/Services/TrialPass/TrialPassInferenceOwner.cs:30-35`), read through an options source that takes no layer or purpose (`TrialPassInferenceOwner.cs:392-407`; registered in `TrialPassInfrastructure.cs:527`). The layer only changes the prompt and digest. **A mixed pairing such as terra reasoner plus a cheaper guard would need per-layer settings in that mint: a production configuration and architecture change, which is a Founder decision and was not made.**
- AIR parses `prompt_tokens` and `completion_tokens` only, so it bills reasoning tokens (completion tokens include them) but does not report them separately.

## 5. Evidence-handling corrections made in the harness (evaluation-only; no production change)
- **Provider identity:** rows and every logged call now carry the real provider and model (`openai` / `gpt-6.1-terra` for the reasoner, `google-gemini-api` / `gemini-3.6-flash` for the guard). Earlier gpt-4o-mini rows carry `google-gemini-api` in the `provider` field; their `model` field is authoritative. The ledger's gpt-4o-mini entries before this step show both labels.
- **Reasoning tokens (R05):** every paid call now carries the same usage fields in the row's `callLog`, for every condition and provider: input, output, `thoughtTokens`, cached, latency, cost, provider and model. The row's `modelUsage` adds the totals and a `byProviderModel` split, and in a mixed pairing it includes the separate guard client's calls, which the earlier collector missed (a mixed-pairing row recorded before this change lists only the reasoner's calls in `callLog`; its `turnLog` has both). The charge uses completion tokens whole, which already include reasoning tokens (test added). A recorded `thoughtTokens` of 0 means the client reported none. **Rows recorded before this change carry no `thoughtTokens` in `callLog` and are not reconstructed:** terra A and B, and every gpt-4o-mini and Gemini row, are marked "not recorded (historical)". Terra C has them only through its `turnLog` (209 reasoning tokens per turn).
- **Sampling temperature (R04, evaluation limitation):** the conditions were not run at one temperature. Gemini and gpt-4o-mini reasoner and plain conversations ran at 0.7; **gpt-6.1-terra accepts only its default (1.0) and was run without a temperature value** (a live probe returned HTTP 400 for 0.0 and 0.7); every guard classifier ran at 0.0 and the judge at 0.0. Cross-model score differences therefore include a sampling difference that was not controlled, and the terra spread (single runs 4.86 to 5.0) was observed at a higher temperature than the Gemini and gpt-4o-mini spreads. No conclusion in this report rests on a difference smaller than that spread.
- **Terra compatibility (live probe):** any non-default temperature is HTTP 400, so none is sent.
- **Log limit:** the `raw` reasoning output in the turn log is cut at 1,500 characters, so a count of unparsed outputs from the log overstates failures; the runtime's own `PROPOSAL_SHAPE` refusal count above is the reliable measure.
- **Dependency injection (R02):** the mixed pairing's guard client is now an explicit argument of `focus_subject_for`; the module-level global is removed. The mixed condition without a guard client, and any other condition with one, raise an error. Tests cover the mixed configuration (both providers recorded), the single-provider configuration (guard derived, each call counted once) and the refusals.

## 6. Decisions for the Founder
1. **Per-layer model binding** in the Business Platform mint (section 4): needed for any mixed pairing in production; an architecture and configuration change.
2. **Choice of second provider:** terra preserves quality and adds skill intelligence; the cost (74p a turn) is above the 40p target and about 4.5 times a plain LLM. gpt-4o-mini is cheap but suppresses intelligence and its model is deprecated.
3. Whether the tone drop on terra (-0.53) justifies a layer-authoring task; not started.

## 6A. Architectural gap record AG-1 (for subsequent Intelligence–Platform Synergy work; not implemented here) (R06)
| Field | Record |
|---|---|
| Gap | The Business Platform mint derives one inference binding from one set of platform settings for **every** layer of a pass. The reasoner and the guard therefore cannot be bound to different providers or models, although AIR itself accepts a different binding on each request |
| Evidence | `TrialPassInferenceOwner.cs:30-35` (the single `TrialModelPass:*` settings), `:392-407` (`BindAsync` reads one options source with no layer or purpose), `TrialPassInfrastructure.cs:527` (the options source is registered without a layer argument); AIR side `conversation_generation.py:473-500` and `conversation_generation_provider.py:81-91` |
| Impact | A cheaper or more accurate guard cannot be paired with the reasoner in production. The measured effect of such a pairing is in the evaluation harness only: on gpt-4o-mini a Gemini guard removed guard false positives (8 of 30 to 0 of 26) and moved intelligence by +0.10 |
| Not done | No settings, mint, binding, AIR or layer change; no work contract opened; nothing published or activated |
| Owner and route | For the Intelligence–Platform Synergy work, with the Founder's architectural decision on whether the binding may be keyed by layer or purpose, and how its digest, rates and rollback are governed |

## 7. Discipline record
Breaches of the Docker-only and edit-tool rules in this work, none changing a file's intended content: `python3 --version` and two JSON-printing `python3 -c` commands run on the host; one test file appended with a shell heredoc; and a few `sed -i` line edits of tracked files (variable renames in `employed_runtime.py` for the type-check fix, two provider arguments in `prompt_level.py`, and count corrections in `second-provider-diagnosis.md`). All results were then re-verified in Docker. The corrections for review R01 to R06 used the edit tool and Docker only.

## 8. Not evaluated
B05 on terra; languages other than English; mixed pairing in the production mint; independent expert validation; live governed billing and tenant isolation.

## 9. Closure of the PR #764 independent review (R01 to R06; no paid call, ledger unchanged at INR 667.97)
| ID | Finding | Before | After | Evidence |
|---|---|---|---|---|
| R01 | Repeated seed in two cells | Terra B n 3 (seed 0 twice, seed 2 incomplete): overall 4.86, skill 4.5, tone 4.38, 16.8p; WAOOAW against B +0.09. gpt-4o-mini C n 4 (seed 0 twice): 1.14, 1 of 4 critical, 10 of 40 guard flags, against B -0.96, C to D +0.05 | Terra B n 2 (seeds 0, 1): 4.93, skill 4.75, tone 4.58, 16.3p; against B **+0.02**, tone **-0.53**, cost 4.5 times. gpt-4o-mini C n 3: **1.09**, 0 of 3 critical, 8 of 30 guard flags, against B **-1.01**, C to D **+0.10**. Verdicts unchanged (terra preserves, gpt-4o-mini suppresses). Duplicates kept in the logs, shown as supplementary | `focus-visible-b11-terra-ab.jsonl` (incomplete seed 2), `-terra-b-rerun.jsonl`, `focus-visible-b11-openai-r1.jsonl`, `-r2.jsonl`; sections 1 and 2; same corrections in the three earlier documents |
| R02 | Module-global `MIXED_GUARD_CLIENT` | Global set inside `main`, read by `focus_subject_for` | Explicit `guard_client` argument; global removed; mixed without a guard and a guard on a non-mixed condition both raise | `prompt_level.py` (`focus_subject_for`, `subject_factory`); tests `test_the_mixed_pairing_takes_its_guard_client_by_injection...`, `test_a_single_provider_configuration...`, `test_a_guard_client_is_refused...` |
| R03 | Root-cause attribution too strong | "Not model size", "prompt portability not supported", "Model limitation" | Observed, established and not-established separated; those statements withdrawn; nothing attributed to model size or deprecation | section 3A; diagnosis section 3; mixed-pairing section 5; results findings table |
| R04 | Sampling-temperature difference undocumented | Terra's default noted in one line | Documented as an evaluation limitation: reasoner and plain 0.7 (Gemini, gpt-4o-mini), terra default 1.0 (0.7 and 0.0 rejected with HTTP 400), guards and judge 0.0 | section 5, "Sampling temperature" |
| R05 | Reasoning-token accounting inconsistent | `thoughtTokens` in the runtime turn log only; plain rows and the mixed guard's calls missing from `callLog` | One usage collector: every paid call of every client has the same fields (incl. `thoughtTokens`, provider, model); `modelUsage.byProviderModel`; historical rows marked "not recorded", not reconstructed | `collect_usage`, `usage_summary`, `usage_marks`; tests `...mixed pairing takes its guard client...` and `...plain conditions record reasoning tokens...` |
| R06 | BP per-layer model binding | Stated as a finding inside section 4 | Recorded as architectural gap AG-1 for the Intelligence–Platform Synergy work; nothing implemented, no work contract | section 6A |

Cumulative expenditure: INR 667.97 of 800 (unchanged by this correction).
