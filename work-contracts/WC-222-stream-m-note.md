# WC-222 stream M note (Professional Runtime, WC222-R001)

## What was built

- The trial planner hook builds from the Key Vault credential holder when there is no credentials folder: signed Business Platform posts (state, cancel, ledger, observation, trial model pass mint, owner-notification transport), the billing-engine spend client, and the employment AI Runtime gateway. Each call reads the holder's current snapshot (rotation needs no restart) and checks the answering workload's URI. The folder form is unchanged.
- Fail closed: no snapshot, no `billing-engine` or `ai-runtime` manifest entry, a peer mismatch or an expired key means no request and no model call; the planner then uses its code scorer. Nothing raises into the conversation path.
- Free-text reader (it was missing: nothing in the runtime set `readerResult`): `GatedPlannerHook.read_words` makes one governed `llm.complete` call under the trial's spend reservation and a Business Platform pass, and the router sends the result to the agent as `readerResult` (INDUCT tab only).

## (a) What the office must set on Demo (names only)

Container App settings for Professional Runtime:

- `BP_REAL_WORK_BASE_URL` (Business Platform; also gates the switches poller and the hook)
- `WBE_SPEND_BASE_URL` (billing-engine; no value means no spend, so no model call)
- `AIR_EMPLOYMENT_BASE_URL` (AI Runtime; builds the gateway from the holder; it also enables the existing employment and batch generation paths that use `employment_air_gateway`)
- The Key Vault credential holder settings already used for the switch poller (no `WAOOAW_WORKLOAD_CREDENTIALS` folder); `WAOOAW_WID_KEY_TMPFS` only if `/dev/shm` is not the key tmpfs
- `WAOOAW_ENVIRONMENT`, `TRIAL_PLANNER_DATA_DIR` (optional, the image already has `agent-data/dma`)
- `TRIAL_SPEND_RATES` (optional override of `trial-spend-rates.v1.json`; an unrated component is refused)
- Reader only (opt-in): `TRIAL_READER_PROMPT_LAYER` (for example `skill_understanding_reader@1`); optional `TRIAL_READER_TIER`, `TRIAL_READER_RESERVE_PAISE` (default to the planner's `model` section)

Workload manifest and route grants: `professional-runtime` must have entries for `business-platform`, `billing-engine` and `ai-runtime`, with route grants for the state, cancel, ledger, observation, alert and mint routes and the trial-spend and generation routes.

Founder switches, each exactly `true`: `ai_native_trial_ui`, `trial_planner_enabled`, `trial_model_pass_enabled`, `trial_spend_enabled` (spend and so every model call), `trial_observation_enabled` (reads only).

## (b) Not finished or not possible in this stream

- The reader cannot run on Demo yet. The Business Platform mint accepts only `skill_trial_planner@1` (`TrialModelPassService.LayerPin`, `src/business-platform`), and no reader prompt layer exists in `src/digital-marketing-agent/contracts/prompt-layers`. Needed: a published reader layer that returns an UnderstandingResult, and the mint allowing it (not my paths). Until then the reader makes no call and the agent's rules read the words.
- The brief said to pass a reader failure as `readerFailure` so the adapter falls back to its rules. The adapter does the opposite: `readerFailure` makes a WAIT turn (`understand_turn`, `FailedReader`). So on any failure the runtime sends neither key and the rules answer. If stream A makes `readerFailure` fall back to the rules, the runtime can send it.
- The goal tabs use a different reader contract (`goal_reader`), so the model is not called for them.
- `TrialPassGeneration` still labels the call `operation: TRIAL_PLANNER`; AI Runtime accepts that for the planner layer, and a reader layer may need its own label.
- `AIR_EMPLOYMENT_BASE_URL` with a holder now also makes the employment gateway exist for the conversation paths that read `employment_air_gateway`. That is intended by the brief but changes Demo behaviour if those paths were relying on its absence.
- Nothing was run (Docker only, by the brief). The new tests are unexecuted.

## (c) Files changed

- `src/professional-runtime/holder_client_support.py` (async and sync client helpers)
- `src/professional-runtime/owner_notifications.py` (`SignedBusinessPlatformPost` takes an identity source)
- `src/professional-runtime/trial_spend.py` (`TrialSpendClient.from_holder`)
- `src/professional-runtime/employment_air_gateway.py` (`EmploymentAirGateway.from_holder`)
- `src/professional-runtime/trial_planner_runtime.py` (holder path, reader, `read_words`)
- `src/professional-runtime/trial_induction.py` (`reader_result` sent as `readerResult`)
- `src/professional-runtime/routers/conversation_execution.py` (calls the reader before the agent turn)
- `src/professional-runtime/main.py` (gateway and hook from the holder)
- `tests/professional-runtime/test_wc222_holder_trial_clients.py` (new)
- `work-contracts/WC-222-stream-m-note.md` (this note)

## M2 follow-on (WC222-R001, R004, R008)

### Agent inputs forwarded
- `addressChecks` now reaches the agent inside `planner` (a place the agent reads). Source: each read of an address the owner gave (the pieces' `observation_refs`) is noted in the planner state (`address_checks`, at most 6). The real observation words map as: site answered 404 or 410 -> `NOT_FOUND`; `TIMEOUT` -> `UNREACHABLE`; `BLOCKED_BY_SITE` or `ROBOTS` -> `NOT_READABLE`. `WORKER_DOWN` and `HOST_BUSY` are our side, not the address, so they say nothing. A later good read clears the check.
- `candidates`: there is no source today. The place search returns names only (no address or id), and no other read lists pages. The key is absent; nothing is invented. A future source only needs to put `candidates` into the planner context.
- `openChoice` (the options just offered) is not sent to the reader for the same reason, so `readerResult.choice` only appears once a choice is open.

### Reader prompt and pass
- `skill_trial_reader@1` text: `src/digital-marketing-agent/contracts/prompt-layers/skill_trial_reader.l4.md` (next to the planner's layer; strict UnderstandingResult JSON, optional `choice` {pieceId, pick}). It is a draft until a Business Architect publishes it with its replay set; until it is published the mint answers `TRIAL_PASS_LAYER_UNKNOWN` and the reader makes no call (rules read the words).
- Business Platform mint (`TrialModelPassService`): a closed list of two pins, `skill_trial_planner@1` and `skill_trial_reader@1`; each pass carries its own layer name, version and digest; same reservation proof, ceiling, one-turn life and once-only use. Verify now also requires the pass's prompt policy to name the layer its terms claim. The planner pass is unchanged. Controller and OpenAPI are unchanged, so no digest pin moves.
- Runtime default: `TRIAL_READER_PROMPT_LAYER` now defaults to `skill_trial_reader@1` (no setting needed), still behind `ai_native_trial_ui`, `trial_planner_enabled`, `trial_model_pass_enabled` and `trial_spend_enabled`, and still only built when the AI Runtime gateway exists. An answer that read nothing is dropped so the rules still read the words. The reader is given the pieces of the registered business type's induction pack (general pack otherwise); the image now copies the four `*.induction.v1.json` packs to `agent-data/dma/domain-packs/`.
- Not done: publishing the reader layer in the Business Platform prompt-layer store (admin route, replay gate); the billing reservation proof (`UnconfiguredTrialReservationProof`) still means no pass of either layer mints until billing answers; AI Runtime may also need to know the layer name (planner's is the only one it has been exercised with).

### Files added or changed in M2
- `src/professional-runtime/trial_planner.py`, `trial_induction_planner.py`, `trial_planner_runtime.py`, `routers/conversation_execution.py`, `Dockerfile`
- `src/business-platform/Services/TrialPass/TrialModelPassService.cs`
- `src/digital-marketing-agent/contracts/prompt-layers/skill_trial_reader.l4.md` (new, at your direction)
- `tests/business-platform.Tests/TrialPass/Wc222ReaderPassTests.cs`, `tests/professional-runtime/test_wc222_address_checks.py` (new), `test_wc222_holder_trial_clients.py` (updated)
