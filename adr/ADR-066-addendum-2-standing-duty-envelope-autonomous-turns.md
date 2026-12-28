# ADR-066 Addendum 2: ACCEPTED

**Status: ACCEPTED by the Founder on 2026-12-28** (C-031), with ADR-074 Amendment 2, subject to the Founder's four corrections. Parent: ADR-066; extends ADR-066 Addendum 1.

## Text: ADR-066 Addendum 2: the standing-duty envelope funds autonomous turns

**Authority:** C-043, C-051, C-088 to C-091, ADR-066 Addendum 1, ADR-074 Amendment 2.
1. **Funding source.** An autonomous reasoning turn (ADR-074 Amendment 2) is funded by the `STANDING_DUTY_ENVELOPE` component inside pooled work capacity (Addendum 1 decision 2). It never draws on the conversation envelope or the continuity reserve, and those never draw on it (Addendum 1 decision 2: one component never draws on another).
2. **Reserve before work.** BP reserves the turn allowance through the existing reserve-and-settle mechanism before dispatch. The reservation reference travels in the dispatch envelope. No envelope balance, no reservation, no turn.
3. **Existing ceilings apply.** The pool, the period cost cap, exposure-based pacing and the margin floor apply unchanged. Autonomous turns are never a bypass of pacing.
4. **Safety ceiling is not an allowance.** The technical safety ceilings of ADR-074 Amendment 2 decision 5 are not package allowances, are never priced, and never appear in a package; their values are set by measured qualification.
5. **Settlement and revocation.** The loop spends inside the reservation and settles through the existing grants. On revocation, stop or failure only confirmed unused capacity and exposure are released; unresolved exposure follows the existing uncertain-exposure and settlement rules (Addendum 1 review closure (b) and (d)). Nothing is counted twice.
6. **Concurrency.** Reservation for a dispatch is idempotent on the dispatch identity; concurrent attempts yield one reservation.
