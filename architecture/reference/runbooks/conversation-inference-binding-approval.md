# Hire chat reply: the Founder inference-binding approval

Status: WC-188 D9, built, not yet exercised on Demo. Constitutional basis: C-023, C-059, C-062, C-063.

A Hire customer's chat message is answered by a model only after the Founder approves, for that one relationship and
one admitted skill, which provider, model, rates and validity may be used. Nothing is seeded from source
(WC-134 section 3 and 9.1). This runbook is the request the Founder, or a Founder console later, sends.

## Preconditions (each is checked; a miss is a named refusal)

| Precondition | Refusal when missing |
|---|---|
| The relationship is running (Active or Trial active, not stopped) with an accepted contract | 409 `RELATIONSHIP_NOT_ACTIVE` |
| The skill is accepted in that relationship, current, and bound (not superseded) to the Active admission | 409 `NO_ACTIVE_ADMITTED_SKILL` |
| The admitted skill declares a `PROFESSIONAL_RESPONSE` conversation operation (a newly accepted admission revision, never a backfill) | 409 `SKILL_HAS_NO_CONVERSATION_OPERATION` |
| The submitted prompt and model policy hash to the digests the admitted skill declares | 422 `ARTIFACT_DIGEST_MISMATCH` |
| The admitted model policy allows the tier, provider, model, region and governed action, has no fallback and stays inside 8192 prompt tokens, 2048 output tokens and 30 seconds | 422 `POLICY_DOES_NOT_ADMIT` |
| The provider is the platform's own active `API_KEY` row (Founder providers screen) with an active credential version | 409 `PROVIDER_NOT_ACTIVE` |
| The caller is the Founder with a fresh strong sign-in (the same step-up as Professional approvals) | 403 `INFERENCE_APPROVAL_STEP_UP_REQUIRED` or `INFERENCE_APPROVAL_FORBIDDEN` |
| Rates are at least 1 and at most 1,000,000,000 paise per million tokens; validity is in the future and at most 90 days | 422 `INVALID_APPROVAL` |

## Request

`POST /api/v1/admin/relationships/{tenantId}/{relationshipId}/inference-bindings` (Business Platform, staff identity
route). `GET` on the same path lists the relationship's bindings with who approved each and when.

```json
{
  "skillId": "CUSTOMER_PROFILING",
  "providerName": "sarvam",
  "model": "sarvam-105b",
  "tier": "MID",
  "region": "IN",
  "languages": ["en", "hi"],
  "inputPaisePerMillion": 0,
  "outputPaisePerMillion": 0,
  "validUntil": "2026-12-31T00:00:00Z",
  "promptPolicy": { "systemPrompt": "<promptPolicies[].systemPrompt>", "wrapper": "RAW_SYSTEM_CANONICAL_HISTORY_V1" },
  "modelPolicy": { "<modelPolicies[].content, verbatim>": "" },
  "reason": "Demo Hire chat"
}
```

`promptPolicy` and `modelPolicy` are copied verbatim from `architecture/reference/prompts/dma-conversation-policies.v1.json`
(the entry whose `skillId` is the skill, and `modelPolicies[0].content`). The rates are the Founder's approved rates: the
platform holds no per-token rate record to derive them from (the billing thread catalogue prices speech and image
threads per 1,000 tokens, not input and output per million), so the zero placeholders above are refused until real
rates are entered.

## What is stored

The Business Platform derives every coordinate the conversation owner matches (admission, revision, contract,
configuration revision, skill, prompt and model-policy references) from the relationship, builds the binding, and calls
`business.approve_conversation_inference_binding` (owned by `bp_owner`, the application role holds no write on the
table). The same transaction appends `business.conversation_inference_binding_approvals`: approver subject, time,
reason, request digest, binding digest and an evidence digest. The approval id is the binding's `approved_evidence_id`.
It is an owner-minted approval record, not a Constitutional Engine evidence record.

- The same request again returns `REPLAYED` and writes nothing.
- A different request against a live (active, unexpired) binding is refused 409 `INFERENCE_BINDING_CONFLICT`.
- An expired or deactivated binding is renewed under the same binding id (`RENEWED`).
- A customer's later skill decision changes the configuration revision the owner matches, so the relationship needs a
  new approval; the earlier binding stays as history and no longer matches.

A hosted provider has no tokenizer or weight artifact. `modelDigest` and `tokenizerDigest` are digests of the pinned
provider-and-model record and the conservative token estimate AI Runtime applies, not digests of weights.

## Web chat and the environment spend authority

A web conversation is not a WhatsApp conversation, so it does not need an active WhatsApp activation. It reserves under
the environment spend authority alone: the environment named by `IdentityEnvironment__Environment`, bounded by
`EnvironmentSpend__HardMaximumInr` and the environment's recorded ceiling, with the customer workspace as the budget
tenant. A WhatsApp-origin conversation still requires the active activation, unchanged.

## AI Runtime

AI Runtime builds its governed generation service when it has `DATABASE_URL` (the `air_runtime` credential through
PgBouncer) and `AIR_CONVERSATION_TOKENIZER_DIRECTORY`. Terraform sets both under the same `persistent_state_enabled`
condition. The directory in the image is empty on purpose: hosted bindings read no tokenizer file and the institutional
Ollama socket stays unavailable until a real, digest-pinned tokenizer artifact is approved.
