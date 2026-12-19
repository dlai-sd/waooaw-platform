# Proposal: the trial model pass (a trial-only mandate for planner thinking)

**Status:** PROPOSAL for the Enterprise Architect. Not an ADR and not decided. Drafted by the Platform IT Expert (INST-010) for WC-220 amendment A4 (D15), gap 8B.
**Implements:** WC220-R016, WC220-R018, WC220-R067. **Setting:** `TRIAL_MODEL_PASS_ENABLED` (Founder switch `trial_model_pass_enabled`, BP key `TrialModelPass:Enabled`), default false.

## Context

The trial planner may ask the model to propose its next step (ADR-072, decision 3: the model proposes in a closed schema, code disposes, the code scorer is the fallback). AI Runtime accepts a generation only under a Business Platform operational mandate, and the delivered kinds are a professional response (a conversation reply) and, in AI Runtime, `SKILL_COMPLETION` and `CONVERSATION_SERVICE`. A trial turn carries only the `TRIAL_ADVISORY` mandate (ADR-059 C.4), which names no model operation. So `llm.complete` has no mandate to travel under in a trial, the Professional Runtime builds no `llm_tool_handler`, and planner thinking cannot use the model inside the 200 rupees (R018). The Business Platform inference owner today also resolves a generation only against a conversation message and the `PROFESSIONAL_RESPONSE` kind.

## Decision proposed

Add one narrow, trial-only mandate, the **trial model pass**, minted by Business Platform and used once:

1. Minted only when `trial_planner_enabled` and `trial_model_pass_enabled` are both exactly true, for a relationship whose turn mandate is `TRIAL_ACTIVE` and not stopped, and only when a spend reservation for this relationship exists and holds at least the requested paise (the Business Platform reads that from billing; it never takes the caller's word).
2. Scoped to one governed action (`llm.complete`), one prompt layer (`skill_trial_planner@1`, published), one relationship and one turn. Its ceiling is the reserved paise, never above a Founder-set maximum, and it lives 120 seconds.
3. Shaped and digested like the delivered operational mandates (same fields, `conversationOperation.kind: SKILL_COMPLETION`, a `mandateDigest`), parented on the turn's `TRIAL_ADVISORY` mandate by id and digest, and stored once per turn.
4. Accepted once: Business Platform verifies a presented pass (digest, store row, scope, expiry, ceiling, not used) when AI Runtime resolves and again as it dispatches, and marks it used. A replay, an expired or altered pass, another relationship's pass and a call above the ceiling are refused.
5. The Professional Runtime reserves first, asks for the pass, calls AI Runtime through the delivered employment gateway under it, and settles on the measured cost. Any missing piece means no model call and the code scorer chooses.

## Alternatives

| Alternative | Why not |
| --- | --- |
| Keep the planner on the code scorer only | Safe, but thinking quality then never improves and the 200 rupees buy reading only; R016 asks for a model proposal with code disposing |
| Mint a full `SKILL_COMPLETION` mandate for trial skills the owner has not accepted | Would extend `TRIAL_ADVISORY` with a model operation for every skill and reopen ADR-059 C.2 and C.5 broadly |
| A static trial service key held by the Professional Runtime | A standing credential that can spend without a reservation, a turn or a ceiling; breaks the ceiling-by-reservation design (R018) |
| Let AI Runtime generate on the Professional Runtime's signed call alone | Removes Business Platform as the one issuer of generation authority (ADR-065) |

## Safeguards

- Default off at three places: the Founder switch, the setting, and the missing reservation lookup (no pass is minted until billing can answer "does this reservation exist and what does it hold").
- The ceiling is a reservation already made against the bounded trial grant, so the 200-rupee cap holds even if every other check failed.
- Single use per turn, a 120-second life, row-level security by tenant and relationship, no secret and no message text in the stored pass.
- Only the planner's own published prompt layer can be named; the planner's input holds facts and identifiers, never page text or owner text (R019).
- Every call records measured paise, tokens and latency against its reservation (R068).

## Reversal

Turn `trial_model_pass_enabled` off (live, within one switch poll): no pass is minted or accepted, the planner reverts to the code scorer, nothing else changes. Remove the `99zzzzzzzz-wc220-08-trial-model-pass.sql` table and the mint and verify routes in a later change if the decision is refused; no other component depends on them.

## What the Enterprise Architect is asked to decide

1. Whether a trial-only `SKILL_COMPLETION` pass is an acceptable additive amendment to ADR-059 C.5 and ADR-062 section 4.
2. Whether Business Platform's inference owner should accept the pass directly (resolve, reserve and settle against the trial lot without a conversation message), which is the remaining build before the switch can be tried on Demo.
3. The Founder maximum ceiling per call (default 1000 paise) and the pass lifetime (default 120 seconds).
