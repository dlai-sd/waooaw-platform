# WC-223 stream I note (the pass is sufficient authority for one governed generation, WC223-R001)

Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
Constitutional basis: C-001, C-059, C-063, C-078

Nothing was run (Docker only, by the brief): the new C# and Python tests are unexecuted and nothing was compiled. One empty `python3 -` call was made by mistake on the host while orienting (no script, nothing touched). Someone stashed and restored the whole working tree for about two minutes during the run; every file of this stream came back intact.

## Design (and why not a per-relationship binding row)

A valid, unexpired, unused trial model pass is proof enough for one governed generation, so the inference owner **accepts the pass as an alternative proof** and derives the binding from the pass itself. No `business.conversation_inference_bindings` row is created, approved or needed. A standing or auto-approved row would be per relationship, would outlive the pass and would have to fake the admitted-skill digest the approval service compares, so it is the less safe route; the pass already holds every fact a binding needs.

- **Dispatch.** `ConversationInferenceOwner` hands a request whose operational mandate carries `trialPass` to the new `TrialPassInferenceOwner` (resolve, reserve, settle, release, reconcile; content read is refused). A request without `trialPass` goes the governed way exactly as before. With the pass owner unregistered, or the Founder switches off, every pass request is refused (403).
- **Authority is the stored pass, never the request.** The owner loads the pass row by the mandate id under the signed tenant and relationship, checks the stored digest, the self-digest, scope (kind `SKILL_COMPLETION`, one action `llm.complete`, TRIAL_ACTIVE, not stopped, layer pin, model policy `trial-planner-model@1`), that the named layer is still `PUBLISHED` and that the layer's prompt digest is the one in the pass. The request's mandate must normalise to exactly the stored mandate; any difference is refused.
- **Identity.** One skill-completion step: no conversation (null id), no batch, execution, contribution, relationship, tenant, actor, role and idempotency key equal the signed caller, and the skill block must derive the pass's idempotency identity.
- **Reserve uses the pass up**, in one SQL statement (`state MINTED and not expired`, sets `CONSUMED`, `consumed_execution_id`). Before that, the worst case of one call (8192 in, 2048 out at the configured rates) must fit inside the pass ceiling (the reserved paise); otherwise it is refused and the pass is not used. After it, constitutional evidence `CONVERSATION_MODEL_RESERVATION` is recorded through the same `ConversationInferenceEvidence` as the governed path (so Stop is honoured). The permit is: reservation id = pass id, commercial reservation id = the billing reservation, ceiling as maximum cost, expiry = pass expiry.
- **Resolve** returns the same binding bytes every time (AI Runtime compares them): allowed while the pass is minted, or already used by this same execution. **Settle/release** need exactly the execution that reserved, the pass and billing reservation ids, and a cost at or under the ceiling; they record `CONVERSATION_MODEL_USAGE` / `..._PRE_DISPATCH_RELEASE` evidence and stay possible after the pass expires. **Reconcile** claims no receipt (answers `UNRESOLVED`), so it never permits a second attempt.
- **Spend stays on the billing reservation** the Professional Runtime already holds; the governed per-day model-spend ledgers are not touched.
- **Binding contents.** Provider, model, tier, region and rates come from Business Platform settings (the trial's model policy), and the provider must be the platform's own active API-key row with a credential at the adapter's fixed host, as in the governed owner. Languages `en`, `hi`, `mr`; domain = the mandate's professional type; plan tier `TRIAL`; expiry = pass expiry; system prompt = the layer text; wrapper `RAW_SYSTEM_DOUBLE_NEWLINE`.

## Digest convention (one value, mint and provider)

`prompt digest = sha256(canonical{"schemaVersion":"1.0","systemPrompt":<layer text>,"wrapper":"RAW_SYSTEM_DOUBLE_NEWLINE"})`, compact, keys sorted, UTF-8 not escaped (what Python `canonical()` writes). The mint now puts this value in `promptDigest` and `conversationOperation.promptPolicy.digest` (`TrialModelPassService.ArtifactDigest`, written by hand so every character is escaped as Python escapes it), the binding carries it, and AI Runtime's provider recomputes it (`prompt_artifact_digest`, now the one Python function, also used by the provider). The layer's own `text_digest = sha256(text)` is left as the registry's value and is never the compared one. One golden value with Hindi, `§`, quotes, a newline and a backslash is asserted in both test suites. A pass minted before this change carries the old digest and is refused (it lives 120 seconds).

## Files changed

- `src/business-platform/Services/TrialPass/TrialModelPassService.cs` (digest convention, `AuthorizeInferenceAsync`, `ConsumeForInferenceAsync`, store method, record field)
- `src/business-platform/Services/TrialPass/TrialPassInferenceOwner.cs` (new: options, ports, owner)
- `src/business-platform/Services/TrialPass/TrialPassInferenceInfrastructure.cs` (new: provider registry read)
- `src/business-platform/Services/TrialPass/TrialPassInfrastructure.cs` (store column and consume statement, registrations; `HttpTrialReservationProof` untouched)
- `src/business-platform/Services/ConversationInferenceOwner.cs` (request record: `SkillCompletion` block and a null-able conversation id via a converter that keeps the `Guid` type; dispatch of pass requests; a conversation-less or skill-completion request without a pass is still refused as a conflict)
- `src/business-platform/Services/ConversationService.cs` (`OperationalMandateV1.TrialPass`, written only when present, so every governed mandate digest is unchanged)
- `src/ai-runtime/conversation_generation.py` (`prompt_artifact_digest`, `verify_trial_pass` defence in depth), `src/ai-runtime/conversation_generation_provider.py` (uses it)
- `infrastructure/postgres/init/99zzzzzzzz-wc223-02-trial-pass-execution.sql` (new, `-- wc177-apply: update`, one `ADD COLUMN IF NOT EXISTS consumed_execution_id`, no BEGIN/COMMIT)
- Tests: `tests/business-platform.Tests/TrialPass/Wc223InferencePassTests.cs`, `tests/ai-runtime/test_wc223_trial_pass.py`; one existing assertion updated in `tests/business-platform.Tests/TrialPass/TrialModelPassServiceTests.cs` (the pass's prompt digest is now the artifact digest, not the layer's text digest)

No new route (so no route grant and no OpenAPI change); the pass rides the existing `ai-runtime` to `business-platform` `conversation-inference/*` grants.

## Container App settings (names only)

- AI Runtime: `DMA_SKILL_COMPLETION_ENABLED` = `true` (the only AI Runtime setting; no code gate remains).
- Business Platform (required): `TrialModelPass__ProviderName` (one of the hosted providers: sarvam, openai, anthropic, google), `TrialModelPass__Model`, `TrialModelPass__InputPaisePerMillion`, `TrialModelPass__OutputPaisePerMillion`. Optional: `TrialModelPass__Tier` (default MID), `TrialModelPass__Region` (default `provider-hosted`), `TrialModelPass__MaximumCeilingPaise` (existing). Unset or invalid means every pass request is refused and the rules answer.
- Rates must satisfy: 8192 x input rate + 2048 x output rate (per million) at most the pass ceiling (the planner's 540 paise by default), or the reserve is refused.
- Already named by streams B and P and still needed: the Founder switches `trial_planner_enabled` and `trial_model_pass_enabled`, the `WBE` client settings, `WAOOAW_WORKLOAD_CREDENTIALS` and `ConstitutionalEngine__GrpcUrl` on Business Platform (the evidence call reads both, as the governed path does), an active platform `provider_configs` row with a Key Vault credential for the chosen provider, and the SQL files `99zzzzzzzz-wc223-01` and `-02` applied before the new Business Platform revision.

## Personal-data scrub (C-078), not disabled

AI Runtime scrubs the whole reader input (message and `known` values) before any model sees it; a phone, email, PAN, card, Aadhaar, UPI id or IP address becomes `[PHONE]`, `[EMAIL]`, `[PAN]`, `[CARD]`, `[AADHAAR]`, `[UPI_ID]`, `[IP_ADDRESS]`, and the answer carries `scrubbedClasses`. A model quote of a masked value is therefore never in the raw message, so the agent's quote matching drops that fact. For stream C and the reader prompt: (1) the agent should take phone and email deterministically from the raw message itself (a regular expression on the text it already holds), never from the model; (2) it should treat a `[CLASS]` marker in a quote, or a class listed in `scrubbedClasses`, as "the customer gave a contact detail", not as a missing or unverified fact, and must not ask for it again; (3) the reader layer should say that markers like `[PHONE]` stand for a value the customer did give and are never to be repeated or guessed.

## What remains

- Nothing compiled or run: expect small compile or formatter fixes (csharpier, ruff) on the first Docker pass. The Postgres statements (`consume`, provider read) have no Postgres test; the in-memory store carries the same rules.
- Demo check list: the signed caller role must be one of EMPLOYER, EVALUATOR, OUTCOME_OWNER or RELATIONSHIP_MANAGER and the actor a GUID (the existing conversation-inference validator), which depends on the trial turn's actor (stream P territory); the constitutional engine must accept `CONVERSATION_MODEL_RESERVATION` for a trial relationship.
- Reconcile does not return a financial receipt for a pass; an unknown outcome falls back to the rules and the billing reservation is settled or released by the Professional Runtime.
- The existing `/trial-model-pass/verify` route (AI Runtime has a grant, nothing calls it) still consumes without an execution; it is unused by this design and could be retired.
- The engine map must be regenerated by the office (`scripts/run_engineering_map.sh --write`).
