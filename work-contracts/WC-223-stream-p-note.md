# WC-223 stream P note (prompt layers, AI Runtime path, Professional Runtime reader; WC223-R001 part, R002, R003 model side)

Nothing was run (Docker only, by the brief). The new tests are unexecuted. One stray host `python3 -c print(...)` was run by mistake while orienting; it touched nothing.

## What was built

- **Layers published durably.** One new update-class init file publishes `skill_trial_planner@1` and `skill_trial_reader@1` as `L4`, `PUBLISHED`, with `text_digest = sha256(text)` computed in SQL (the same value `PromptLayerRules.Digest` gives). Inserts are `ON CONFLICT (name, version) DO NOTHING`. It bypasses the admin route and so the replay gate (FD-14); the office must record that decision. The SQL text of each layer equals its `.l4.md` file (checked with a script during authoring and by a new test).
- **AI Runtime: no code change was needed.** `operation` on the generation binding is a free label that nothing checks, and the layer and model come from the pass, so the reader layer is not refused by AI Runtime. The runtime now labels reader generations `TRIAL_READER` (planner keeps `TRIAL_PLANNER`). See "Blockers found" for what AI Runtime still needs.
- **Reader layer rewritten** (name, kind, place, services, customers, reasons, competitors, price, channels; en/hi/mr; summaries, never raw echo; never invent). It returns the DMA UnderstandingResult plus, inside it, `concerns: [{pieceId, kind, reason, suggestion}]` (at most 3) and `answeredPieceId`. This matches what stream C's validator accepts (top-level optional keys, reason at most 200 characters).
- **Runtime reads every message.** `GatedPlannerHook.read_words` now builds a bounded input (message capped at the 2000 characters the agent reads, `language`, `pointedPieceId`, `openQuestion`, state words, short `known` values, the piece catalogue), calls the model in a small worker pool with a deadline, rebuilds the answer as a closed result (`sanitise_reading`), and sends it as `readerResult`. Any failure, timeout, or unreadable answer sends nothing, so the rules answer. A late call is never started after its deadline.
- **Fixed on the way:** the piece catalogue ignored `extends`, so restaurant and beauty readers only saw 5 pieces; the whole piece-state map (up to 98 KB) went to the model; a fenced or chatty JSON answer was discarded.

## Files changed

- `src/professional-runtime/trial_reader.py` (new: input, sanitiser, catalogue, JSON parse)
- `src/professional-runtime/trial_planner_runtime.py`, `trial_model_pass.py` (operation label), `trial_induction.py` (header and comment only: `readerResult` already forwards `concerns` and `answeredPieceId` whole)
- `src/digital-marketing-agent/contracts/prompt-layers/skill_trial_reader.l4.md` (the one agent file)
- `infrastructure/postgres/init/99zzzzzzzz-wc223-01-trial-prompt-layers.sql` (new)
- `tests/professional-runtime/test_wc223_reader_live.py` (new), `test_wc222_holder_trial_clients.py` (one expectation updated for the new reader input)

## Demo settings and Founder switches (names only)

- Professional Runtime: `BP_REAL_WORK_BASE_URL`, `WBE_SPEND_BASE_URL`, `AIR_EMPLOYMENT_BASE_URL`, `PR_WORKLOAD_URI` and `DMA_ADAPTER_BASE_URL` (the agent turn needs both), `WAOOAW_ENVIRONMENT`, the Key Vault holder settings. Optional: `TRIAL_READER_TIMEOUT_SECONDS` (default 8, kept 1 to 20), `TRIAL_READER_TIER`, `TRIAL_READER_RESERVE_PAISE` (default the planner's `mid`, 540 paise reserved per call; a reader call is smaller, so a lower reserve is reasonable), `TRIAL_PLANNER_DATA_DIR`.
- AI Runtime: `DMA_SKILL_COMPLETION_ENABLED` must be exactly `true` (the `SKILL_COMPLETION` kind is refused without it).
- Route grants: `professional-runtime` to `business-platform` (trial-model-pass mint, planner state), `billing-engine` (trial spend), `ai-runtime` (`generateConversation`).
- Founder switches, each exactly `true`: `ai_native_trial_ui`, `trial_planner_enabled`, `trial_model_pass_enabled`, `trial_spend_enabled`.

## Blockers found (not in my paths; Business Platform side, for the office or stream B)

1. **No inference binding exists for a trial pass.** AI Runtime resolves every generation through `ConversationInferenceOwner`, which needs an active, Founder-approved `business.conversation_inference_bindings` row per relationship for `(skill, prompt_ref skill_trial_reader, prompt_digest = layer text_digest, model_policy trial-planner-model@1)`. Nothing creates one: the approval service compares the submitted prompt with the admitted skill's own declared digest, so it would answer `ARTIFACT_DIGEST_MISMATCH`. Until Business Platform creates or special-cases this binding, AI Runtime refuses the call and the rules answer. A static SQL file cannot seed it (it is per relationship).
2. **Prompt digest shape.** The provider recomputes `sha256(canonical{schemaVersion, systemPrompt, wrapper})` and requires it to equal the binding's `prompt_digest`, while the mint puts `layer.text_digest = sha256(text)` in the pass. Whoever fixes (1) must make these one value (for example store the artifact digest as the layer digest, with wrapper `RAW_SYSTEM_DOUBLE_NEWLINE`). I kept the existing digest convention.
3. The binding's `languages` must include `en`, `hi` and `mr` or Hindi and Marathi reads are refused by AI Runtime.
4. AI Runtime scrubs personal data (C-078) from the input, so a phone number or email in the message reaches the model masked and its quote will not be found by the agent; the agent drops that fact.

## What remains

- The web does not yet send the pending question as `pointedPieceId` for a typed reply; without it `answeredPieceId` is only set when exactly one piece is in state `ASKING`.
- The goal tabs still use their own reader; the model is not called for them.
- A live check on Demo (a real pass, binding and call) is still needed after blockers 1 to 3.
