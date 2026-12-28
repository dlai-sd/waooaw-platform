# Story reconciliation: notes, acceptance evidence, remaining items

The per-story table is generated into [wc229-story-reconciliation.md](./wc229-story-reconciliation.md) from the contracts and registers; this file holds what is written by hand.

## Specific acceptance evidence for P1.7 and P1.8
The registered cases for these two stories point at result folders, not at test files, so the evidence is named here from the tests that exist.
- **P1.7 target employed capability inventory** (`tests/professional-runtime/test_wc229_capability_inventory.py`): the inventory has the 26 rows of the specification in order and each is complete; every payload type a row names exists unless the row says it is new; no standing rule is granted and a target row states what it waits for; the declaration equals the inventory for what is declared and declares nothing else. Bound cases CT-P02, CT-P04, CT-P05, CS-P17-01 (positive) and CT-P01, CT-P03, CT-F16 (failure).
- **P1.8 skill composition and recovery** (`tests/professional-runtime/test_wc229_assignment_composition.py`, `test_wc229_assignment_recovery.py`): the declared steps of every assignment form a runnable workstream that fits in a run and the undeclared ones are not available; every assignment is the composition the specification states over capabilities that exist; a month of organic marketing with a failed image scan proposes a text-only item and continues; an uncertain publication is reconciled first, holds its dependants and is never retried or believed done without a receipt; fill-capacity with capacity unknown asks once and holds acquisition; a clinical complaint is handed to the owner and the assignment stops; an unapproved offer holds the calendar and everything after it; a quarterly review with too little history is inconclusive and the plan is unchanged; an unlisted failure still holds its dependants with the reason; assignments are advisory and no module names a model provider. Bound cases CS-P18-01 (positive) and CS-P18-02, EM1-P1.8-1 (failure).

## Obligation reconciliation (211 atomic obligations)
Per-obligation result: `registers/obligation-reconciliation.csv`. **Method:** 15 obligations (P1.2, P1.3, P4.6, P4.7, P6.7) are traced to code individually. The other 196 take their story's disposition and are tied to two existing bindings: the source files that carry the story's requirement id in their `Implements:` header (the C-059 convention) and the bound test files that exist. A story with no source file carrying its id would have its obligations flagged; after the R8 header additions none is flagged except the gated P0.3. The register's "bound" statuses are test bindings and are not used as implementation evidence.

## Status of the six items
| Id | Result |
|---|---|
| R1 | P1.2: email and campaign readiness skills read the platform-observed eligible-audience count. Delivered, unverified |
| R3 | P4.7: the work reference (turn run and step) is stamped beside the artifact the runtime proposes (outside the digest, never inside the content), and the platform records execution only from a verified executor receipt: the Instagram publication receipt, the proven Google Business Profile write and the provider-accepted message send (`LedgerApplicationExecutionRecorder`, by artifact id or by the approved digest every executor request carries; migration `wc229-11`); a work reference with no application in the relationship records nothing; the first receipt stands; it is served as `executed` and the runtime already consumes it. **Remaining (R3b):** the email fan-out and advertising executors complete without the request in hand, so each needs the artifact digest threaded into its completion before the same call can be made. Delivered for three families, unverified |
| R4 | P4.6: `CLAIMS_CAUSE` recorded by the writer, served, passed to the runtime. Delivered, unverified |
| R5 | P6.1, P6.7: shared-cost shares count in the period exposure. Delivered, unverified |
| R6 | P3.4: official-source review done. **Verified and shipped:** WhatsApp session text, maximum 4096 characters (Meta WhatsApp Cloud API text-messages page, read 2026-12-28; expires 2027-06-28). **Undocumented in the sources read, so no limit is assumed (not the same as unlimited):** Google Business Profile post body (the API reference, the posts guide and the help page state none), Messenger and Instagram direct-message text (the guides state none; the Send API reference could not be read as text). **Not reviewed:** Facebook page post text, email, advertising creative. Instagram is enforced by its existing capability rule set |
| R7 | P6.9: component usage by month view. Delivered, unverified |
| R8 | Traced before implementing: AC026 is the dynamic `restrictions.facts` recheck at dispatch (an owner figure changed after approval blocks the old approval); AC029 is `MessagingFamilyPreflight` and `MessagingExecutor` refusing `NOT_CONFIGURED` before any provider call; AC024's late-approval half is `PublishEvidenceGuard` returning an expired approval or scope confirmation for a fresh decision. The missing requirement ids were traceability gaps: `Implements:` headers added to `ReconciliationWorker`, `PublishEvidenceGuard` and `MessagingFamilyPreflight`. **One genuine gap remains, decided not built:** the slot's date window is trusted to the scheduler (`publish-due`); BP has no timezone for the relationship and no policy for a late dispatch, and the existing tests publish four days before the slot day. It is decision item G-34 |

## Decision item G-34 (AC024, the slot window)
**Existing:** the scheduler (a SYSTEM identity bound to purpose `PUBLISH_DUE`) decides when a slot is due; BP checks approval, scope confirmation, authority, connection and the evidence guard at dispatch, but not the slot's start date. **Ambiguity:** whether BP must refuse a dispatch outside the slot's date window, in whose timezone, and what happens to a late one. **Example:** slot date 5 Dec; a mistimed call on 1 Dec publishes today. **Recommendation:** refuse only a dispatch earlier than the slot date minus one day (safe in every timezone, no relationship timezone needed) and refuse nothing late, because a late-dispatch policy is a product decision; the existing tests then need their clock moved inside the approval window. For Founder ratification.

## Remaining implementation
| Id | Item | Estimate (UNAPPROVED engineer-days) |
|---|---|---|
| R3b | thread the artifact digest into the email fan-out and advertising completions and make the same recorder call | 0.5 |
| R6b | channels not reviewed (Facebook page text, email, advertising creative) and the Messenger and Instagram DM limits, when a readable official source is available | 0.5 |
| Total | | **1.0** |
Waiting on decisions, not engineering: G-31 (two items), G-33, G-34.

## Not yet declared
Implementation closure is not declared until R3b and the review of the unreviewed channels are done or explicitly deferred by the Founder. Verification has not been re-run for this batch.
