# ADR-074 Amendment 2: autonomous event reasoning under standing authority (PROPOSED, for Founder acceptance)

**Status: SUPERSEDED by the accepted records `adr/ADR-074-amendment-2-...md` and `adr/ADR-066-addendum-2-...md`, which include the Founder's four corrections (full ADR-066 Addendum 2 text, both safety ceilings, single consumption of trigger records with concurrency safety, revocation preserving uncertain-exposure rules).** Originally PROPOSED. Parent: ADR-074. Related: ADR-066 Addendum 1, ADR-074 Amendment 1, ADR-046. Decision record: `wc229-ea-decision-autonomous-event-authority.md`.

1. **Initiator.** Only the Business Platform starts an autonomous turn, from a stored trigger record. The Professional Runtime never issues a mandate, reservation or approval.
2. **Delegation.** Delegated autonomy is an explicit, customer-controlled setting of the employment relationship, captured at employment acceptance, pausable and revocable. It is recorded as a revisioned `STANDING_AUTHORITY`. The mandate's approval references cite it. Mandatory safety, security and lifecycle processing does not depend on it.
3. **Purpose and action.** Purpose `STANDING_EVENT_REASONING`; CE action type `EMPLOYED_EVENT_TURN`. Permitted actions are read and propose only. Publishing, spending outside the reservation and approving are never granted.
4. **Finance.** BP reserves the turn allowance from the standing-duty envelope inside pooled capacity (ADR-066 Addendum 1) before dispatch; no reservation, no turn. A configurable technical safety ceiling bounds runaway reasoning; it is not a commercial allowance and its production value is set by measured qualification.
5. **Trigger identity.** Digest of the sorted trigger record ids, relationship id and trigger kinds. Dedup by identity; consolidation keeps every record individually receipted.
6. **Lineage.** A follow-on trigger raised by a triggered turn is accepted only on a new evidence record not already in its lineage. Stage count is bounded by the technical safety ceiling; reaching it escalates to the owner.
7. **Replay.** Identity is independent of authority revision. A completed turn is never re-run under a newer revision; a refused or unstarted turn is a new attempt with a fresh mandate. The revision used is recorded.
8. **Revocation.** Revocation or pause is checked at dispatch and at every effect boundary through the existing recheck. In-flight work stops at the next boundary, spend is settled, the rest released, and proposed outputs become `PENDING_RECHECK`.
9. **Execution separation.** Executing an already authorised assignment uses its own approval artifact and executor permissions, never standing authority.
10. **Conclusion.** A turn may conclude `NO_ACTION_REQUIRED` with a receipt.
11. **Reuse.** The existing intelligence mesh, dispatch route and recheck are reused. No orchestration engine and no profession-specific mechanism is introduced.
