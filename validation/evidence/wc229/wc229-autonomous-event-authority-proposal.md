# Autonomous event reasoning: authority finding and UNAPPROVED proposal

Status: PROPOSAL ONLY. Nothing here is approved or implemented. It needs an architectural decision (EA office) and the Founder. The runtime has no new route, grant, mandate or reservation from this document.

## 1. Finding: the existing mechanism does not cover it

| Question | Evidence | Result |
|---|---|---|
| Can a mandate exist without a person's act? | `OperationalMandateResolver.ResolveAsync` takes a `participantId`, an `idempotencyKey` and a `constitutionalEvidenceId`. Every caller obtains that evidence from a CE action raised by a person's act (`SEND_CONVERSATION_MESSAGE`, retries, cancellation). `OperationalMandateV1` requires `approvalRefs` (min 1) from a contract acceptance and a goal decision. | Not supported without an owner command. |
| Is there a standing or delegated mandate profile? | Profiles in the resolver: conversation and Trial advisory only. `grep` finds no BP-initiated dispatch. | Absent. |
| Is the standing financial envelope built? | ADR-066 addendum 1 lists `STANDING_DUTY_ENVELOPE` as a package component; no code names it. | Specified, unimplemented. |
| Does the reserve-and-settle path work for a non-owner trigger? | ADR-074 section 4: BP reserves the turn allowance at dispatch from the relationship account and carries the reference. The reservation shape (`ReasoningReservation`) is trigger-neutral. | Reusable once BP dispatches. |
| Does CE policy cover it? | CE evaluators key on action type (C-041 authorised/always-ask/prohibited lists). No action type exists for an agent-initiated turn. | New action type needed. |

Conclusion: a genuine authority gap. The runtime must not fill it (it can never issue its own mandate or reservation).

## 2. Smallest proposal (for decision)

1. **Initiator.** Only the Business Platform raises an autonomous turn. The runtime only exposes the trigger types already coded (`reasoning_contract.TRIGGER_KINDS`) and receives a dispatch.
2. **Route.** Reuse the existing BP-to-runtime dispatch route. No new runtime route. BP adds an internal worker that creates a dispatch from a stored trigger record (the observation, result, business-event or evidence record already accepted on `internal/v1/real-work/events`).
3. **Purpose.** One new `operationalPurpose`, `STANDING_EVENT_REASONING`, plus one CE action type `EMPLOYED_EVENT_TURN`. Permitted actions are the already-admitted read and propose set; no publish, no spend outside the reservation.
4. **Authority.** A `STANDING_AUTHORITY` record created by an explicit owner act (the accepted contract plus the delegated-autonomy setting from the Decision Space). The mandate's `approvalRefs` cite that record, not a fresh message. It carries scope, engagement mode, the per-day turn cap, and an expiry.
5. **Financial enforcement.** BP reserves the reasoning allowance per turn (ADR-074 section 4) inside the standing-duty envelope (ADR-066 addendum 1). A turn with no reserve, or an exhausted envelope, is refused with a closed code before dispatch. Engagement mode bounds apply unchanged.
6. **Replay protection.** The idempotency identity is the trigger record id plus the authority revision; a duplicate returns the first outcome. The mandate deadline stays at 5 minutes.
7. **Revocation and fences.** The owner revokes the standing authority, or termination, pause, emergency stop or suspension, ends it at once. BP re-checks authority, relationship state and policy at dispatch (the existing recheck), so the fence is evaluated per turn, not at grant time.
8. **Event controls.** Dedup by trigger record id. Consolidation: triggers for one relationship inside a window become one turn carrying the list of record ids. Recursion: a turn that is itself the result of a triggered turn carries `depth`; BP refuses depth above 1 and a per-day cap. Termination: no turn after the end state. A turn may conclude `NO_ACTION_REQUIRED`, which is recorded as a receipt and costs only the reasoning allowance.

## 3. What is implemented now and stays inside current authority

The runtime side only: closed trigger kinds, an optional `trigger` in the request, `EmployedLoopRuntime.run(..., trigger=...)` (same loop, same reservation), and the daily observation route (ADR-046). Nothing starts a turn without BP.

## 4. Decisions needed

- EA: approve or amend sections 2.3 to 2.8 (new purpose, CE action type, STANDING_AUTHORITY record).
- Founder: the daily turn cap, and whether delegated autonomy needs an explicit switch beyond the accepted contract.

## 5. WC230-S06 free allowance: question recorded, not decided

The accepted wording is "a platform suspension beyond 24 hours is credited" (WD-03, WC230-R006, CM-20, instrument I-1). It does not say whether the 24 hours is per incident or cumulative over the period. Both readings are implemented in `platform_suspension.credit_due_paise` and the mode is a required argument with no default, so no commercial policy is set silently. Question for the Founder (counsel for the customer-facing wording): per incident, or cumulative over the billing period? Until answered, no caller may issue a credit.
