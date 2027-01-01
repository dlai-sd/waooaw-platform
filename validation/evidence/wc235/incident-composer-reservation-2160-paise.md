# Incident: composer reservation charge of 2,160 paise (₹21.60), 31 December 2026

Authority: Founder, 1 January 2027, task 4. Work Contract: WC-235. Environment: Demo. Relationship `4629a425-ed72-42e1-8407-de14c9f62b2a` (E1).

## What happened
The reply composer (R005) first reused the reader's step index, so two different requests carried one pass key
(`uuid5("waooaw:skill-completion:{invocation}:{step}:{toolRequestId}")`). AI Runtime refused the second request with
`409 Generation idempotency binding conflict`. The Professional Runtime could not measure the call and recorded outcome `UNKNOWN`,
so it settled the whole reserve (540 paise) for each of four refused calls: 4 × 540 = **2,160 paise**.

## Evidence (Log Analytics, workspace `8604586b-...`, Demo)
| Time (UTC) | Professional Runtime `trial.measure` | AI Runtime | Reserve id |
|---|---|---|---|
| 18:53:06 | composer, UNKNOWN, 0 tokens, 81 ms, paise 540 | 18:53:07.355 `POST /internal/v1/conversation-generations` 409 | `5118a4c0-a7b3-56b3-8ee2-337e4f6edf60` |
| 18:53:49 | UNKNOWN, 0 tokens, 55 ms, 540 | 18:53:51.433 409 | `05f86c18-b2f3-5753-acda-9a60da898f8a` |
| 18:54:37 | UNKNOWN, 0 tokens, 48 ms, 540 | 18:54:38.462 409 | `6f80ea02-71ab-5eaa-b613-ee60b1a5414f` |
| 18:55:21 | UNKNOWN, 0 tokens, 46 ms, 540 | 18:55:22.400 409 | `50f74314-876b-55cd-bbb9-4ac44bb50d00` |

Billing Engine logged `trial-spend/reserve` and `proof` as 200 for the relationship around each call. Later composer calls: one REFUSED at a
60-paise reserve (0 paise, 19:04), four OK at 7 paise each (19:08 to 19:26, 1,935 to 2,021 input tokens, about 1 second each).

## Did provider spend occur?
**Almost certainly not, by the code path.** The 409 is raised in `ConversationGenerationStore._result` (`src/ai-runtime/conversation_generation_store.py:32-34`),
called from `lookup`, which runs before dispatch. The four refused calls took 46 to 81 ms with 0 tokens; every real call took about 1,000 ms
and reports tokens. A provider was not called, so the provider (Google `gemini-flash-lite-latest`) had nothing to bill.
This is an inference from code and timing, not a provider statement.

## What was charged
The ₹21.60 is a **customer-side reserve settlement** in the trial grant (₹50), not a provider cost. It was charged because an unmeasured
call settles at its reserve. That was a second defect, now fixed on this branch: **a generation refused before dispatch settles at 0**.
`trial_model_pass.py` maps the 409 `GENERATION_BINDING_CONFLICT` to a refusal, which the planner already settles at 0
(test `test_a_generation_refused_for_a_binding_conflict_settles_nothing`).

## Reconciliation
| Step | Status |
|---|---|
| Measured spend for the same window (Log Analytics) | Done: composer 6 calls, 2,167 paise, of which 2,160 are the four refusals |
| Ledger settlement per reservation (`business.reservation_lifecycle_evidence`) | Needs a Founder token: `GET /api/v1/founder/reservations/{id}/lifecycle?tenantId=&relationshipId=` for each reserve id above. Not run; this office holds no Founder token |
| Provider dashboard or invoice for the window | Founder only; not readable here. Expect no generation request between 18:53 and 18:56 UTC for the four calls |
| Reversal | Possible only as a Founder-authorised ledger correction on the E1 trial grant (synthetic customer, no real money). Not done; recommended: leave as recorded evidence and do not edit the ledger |

## Mitigation and what it does not prove
The composer now has its own step index (8) and a 70-paise reserve (`TRIAL_COMPOSER_RESERVE_PAISE=70`, live and in the declaration). Four calls
after the fix cost 7 paise each. This removes the collision and the settle-at-reserve on a refusal; it does **not** by itself prove
financial correctness, which needs the ledger and provider checks above.

## Minimum Founder action
1. Call the lifecycle route for the four reserve ids (or authorise a read job) to confirm the ledger settled 540 each.
2. Check the Google billing view for 18:53 to 18:56 UTC on 31 December.
3. Nothing else: the settle-at-0 rule is in this branch and reaches Demo with the formal deployment.
