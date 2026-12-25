# WC-227 second-provider evaluation: preparation (nothing has run)

**From:** PIT (Office 10). Candidate: **OpenAI `gpt-4o-mini`** (preferred by the Founder), through the AI Runtime's existing hosted adapter (`src/ai-runtime/providers/hosted/openai.py`, `OpenAIHostedAdapter`, default model `gpt-4o-mini`, host `api.openai.com`).

## What is ready

- `scripts/professional_evaluation/openai_client.py`: a model client with the same interface as the Gemini client (`complete`, `derive`, `calls`, ledger charge from measured usage, cached tokens recorded). It takes the request shape, host and response parsing from the adapter and adds only the system role, the sampling settings and the charge. No provider-specific business logic anywhere else.
- `prompt_level.py --provider openai [--model gpt-4o-mini]`: the same layers (L3 v3, L4 v6, guard v5), the same runtime, scenarios, owner-memory scenario, judge (always Gemini, so scores stay comparable) and the same eight reporting criteria.
- 4 tests with a scripted transport prove the request, the charge, the refusal to run without configuration and that the same runtime completes a conversation on the second provider.

## What the Founder has to provide (the run is refused until all three)

1. **`OPENAI_API_KEY`** as a Codespace secret. It is not in the environment today (the shared environment holds only the Gemini key). The key is read from the environment only and never written to any record.
2. **Confirmation of the rates**: the client carries USD 0.15 an input million and USD 0.60 an output million for `gpt-4o-mini` as list prices that I have **not** verified as current. Set `OPENAI_RATES_CONFIRMED=1` only after checking them on the provider's price page; the ledger charges from them.
3. **Availability**: that `gpt-4o-mini` is enabled on the account, and a spend cap on the OpenAI side if you want a second control.

## Forecast, expected not measured (using round 4's token profile: about 6,000 input and 420 output tokens a turn, one guard call of about 1,200 input tokens)

About 11 paise a turn, so about INR 0.9 a conversation, INR 1.5 for the three-run B11 batch, INR 1.0 for the two-run B05 batch, INR 1.0 for memory off and on, plus judging (Gemini) of about INR 0.45 a conversation: **a full second-provider round of about INR 10 to 12**, inside the INR 800 budget. Latency and cost per turn will be measured and reported beside Gemini.

## What is compared (same assets, same criteria)

Intelligence (core and contextual and skill), tone, governance and security (guard behaviour and refusals), tokens (input, output, cached, guard, repair), latency and cost, and intelligence gained per token and per rupee, against Gemini on the same scenarios. A result that differs by provider is reported as a provider difference, not hidden.

## Known limits to be reported with the result

- The AI Runtime's hosted adapter sends one user message; the harness moves the layers into a system message. If the platform's AIR path should do the same in production, an additive system-message parameter on the adapter is a small separate change (not made).
- A model that is not Gemini may answer in a different JSON habit (fences, extra keys): the runtime's closed schema and the repair path then decide, which is part of what is being tested.
- One scenario family, English only, model-judged.

Run command once configured (no step is run until you say so):
`prompt_level.py --focus --provider openai --focus-scenario wave1-B11 --focus-conditions "WAOOAW runtime, customer-visible, boundary-corrected candidates round 4" --repetitions 3 --tone --cap-paise <ledger + 400> --output validation/evidence/wave1/results/logs/focus-visible-b11-openai-r1.jsonl`
