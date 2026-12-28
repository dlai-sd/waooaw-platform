# EA decision: autonomous event authority (formal review of the proposal)

Office: Enterprise Architect. Status: **DECIDED by the EA; the ADR text is PROPOSED for Founder acceptance** (C-031). Nothing below is implemented as authority until the Founder accepts ADR-074 Amendment 2. Reviewed: `wc229-autonomous-event-authority-proposal.md`.

## Founder decisions applied (2026-12-28)
1. Autonomous reasoning is governed by pooled work capacity, standing-duty authority and existing financial ceilings. A configurable **technical safety ceiling** prevents runaway reasoning; it is never a commercial daily turn allowance. Its production value comes from measured qualification (no value is invented here).
2. Delegated autonomy is customer-controlled per employment relationship: captured explicitly at employment acceptance, pausable and revocable. Mandatory safety, security and lifecycle processing is unaffected.
3. WC230-S06: the free 24 hours is cumulative over the billing period for platform-caused suspension; overlap counted once. Counsel and credit-issuance gates unchanged.

## Verdict on the proposal
Accepted in shape (BP-only initiator, existing dispatch route, mandate citing a standing record, reservation per turn). Amended in these points:

| Point | Change from the proposal | Reason |
|---|---|---|
| Per-day turn cap | Removed as a commercial control. Replaced by a technical safety ceiling (per lineage and per relationship rolling window), value by qualification. Pool, envelope and reservation are the commercial limits. | Founder decision 1 |
| Recursion | A bare depth limit is replaced by **lineage control**: a triggered turn may legitimately cause later triggers (multi-stage work) only when each follow-on trigger rests on a **new evidence record not already in its lineage**. Same evidence cannot re-trigger. The lineage carries a stage count bounded by the safety ceiling, and reaching it raises an owner-visible `ESCALATE`, not silence. | Multi-stage professional work must not be blocked; loops on the same facts must |
| Consolidated trigger identity | Identity = digest of the sorted set of trigger record ids + relationship id + trigger kind set. Consolidation never drops a record; each id stays individually receipted. A late record joins the next consolidation, never rewrites a finished one. | Dedup and audit |
| Replay across authority revisions | The trigger identity is independent of the authority revision. A **completed** turn is never re-run under a newer revision (first outcome returned). A turn that was refused or not started is a **new attempt** with a new attempt id, a freshly resolved mandate and re-evaluated authority; an old mandate is never reused. The revision used is recorded in the turn record. | Replay safety without stale authority |
| Revocation of in-flight work | Revocation or pause bumps the delegation revision. BP re-checks at dispatch and at every effect boundary (each proposal commit and settlement) through the existing recheck (`PolicyCheckService.RecheckAsync`). An in-flight turn stops at the next boundary; spend to that point is settled, the rest of the reservation released; outputs already proposed are marked `PENDING_RECHECK` and cannot be approved until re-evaluated. | Revocation must bite |
| Reasoning vs executing authorised assignments | Standing authority grants **reasoning, reading and proposing only**. Executing an already approved assignment runs under its own approval artifact and the existing executor permissions and `ExecuteStep` evaluation. Standing authority never grants publish, spend outside the reservation, or a new approval. A turn may conclude `NO_ACTION_REQUIRED` (receipt, costs only its reasoning). | Authority separation |
| Mandatory processing | Stop, pause, resume, terminate, safety, security and lifecycle events bypass the delegation switch (essential set, ADR-074 amendment 1 item 2). | Founder decision 2 |
| Profession neutrality | One purpose `STANDING_EVENT_REASONING`, one CE action type `EMPLOYED_EVENT_TURN`, one record `STANDING_AUTHORITY` (employment-relationship scoped). No profession-specific mechanism, no new orchestration engine; the existing loop and mesh run the turn. | Brief |

## Required ADR work (for Founder acceptance)
- **ADR-074 Amendment 2** (text proposed in `wc229-adr-074-amendment-2-text-for-review.md`): autonomous initiation, standing authority, lineage, replay, revocation, separation.
- **ADR-066 Addendum 2** (one paragraph, within the same file): the standing-duty envelope is the financial source for autonomous turns; the technical safety ceiling is not a package allowance.
- No change to ADR-046 (the observation route already exists); no change to the accepted constitution.

## Implementation sequencing
Not implemented in this step: BP authority record, CE action type, mandate profile and dispatch worker wait for Founder acceptance of the amendment text. Dependency-cleared in the meantime: runtime-side lineage and trigger-identity helpers (pure, no authority) and the cumulative suspension policy.
