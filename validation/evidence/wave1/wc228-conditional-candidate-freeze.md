# WC-228 conditional layer selection — E1 to E5 complete, candidate frozen

**Status:** implemented and tested at the mechanism level (zero spend). **Not published, not deployed, nothing run live.** The original A12 FAIL and the corrected goal-driven PASS stand exactly as recorded; this document does not change either.
**Frozen head (code, layers, tests):** `ffd84be21e3ec677d5a7934fab55807aa9340c2a`. No prompt text changed (digests below are identical to the earlier freeze), no goal lifecycle state was added and no new abstraction was introduced: the existing pin mechanism was extended by two named pins.

## 1. What was implemented
| Where | Change |
|---|---|
| Runtime (`LayerPins`, `wiring.active_goal_served`, `employed_runtime`) | `pair_for(served, relationship, now)` returns the reasoner pin, the guard pin and a flag **as a pair**: the goal-driven pair only when **both** `EMPLOYED_REASONER_GOALS_PIN` and `EMPLOYED_GUARD_GOALS_PIN` are set **and** the served, fresh context for **this relationship** holds an active goal (state CONFIRMED, or APPROVED with the `confirmedAt` the platform serves only for an approved version); otherwise the existing pair. The goal reading is sent only with the goal-driven pair |
| Business Platform (`TrialModelPassService`, `IActiveGoalCheck`, `ContextLinks.IsStanding`) | `professional_reasoner@10` and `professional_guard@6` join the EMPLOYED allowlist and are refused (`LayerNotEnabled`) unless BP's own records show an active goal for that tenant and relationship, by the **same predicate the context read uses to serve `confirmedAt`**, so the two sides cannot disagree. The publication gate is unchanged (an unpublished pin is still refused) |
| Evaluation harness | the goal conditions pass the pair through the same mechanism; no model or scoring change |
Platform-owned and generic: the rule is "an active confirmed goal is served for this relationship". No profession, skill or industry word is in the rule; the pins are platform settings; the DMA supplies only its `goalFocus` data switch.

## 2. Behaviour (checked)
| Situation | Pair used | Test |
|---|---|---|
| No goal, proposed, suggested, rejected, hidden | existing (reasoner @6, guard @5) | E2 table (12 cases) |
| Pending confirmation (incl. a pending revision on the goal's single item) | existing until the owner confirms | E2, E4, BP unit and PostgreSQL |
| Confirmed, approved (approved version) | **goal-driven (@10, guard @6)**, with the goal reading | E2, E4 |
| Confirmed goal plus a separate pending item | goal-driven | E2, BP |
| **Mid-conversation transition** none, proposed, confirmed, a pending item beside it, confirmed, hidden, none | existing, existing, goal-driven, goal-driven, goal-driven, **existing**, existing; reading sent exactly on the goal-driven turns; reasoner and guard never split in any turn | E4 (real runtime, scripted transport) |
| **Withdrawal of the last confirmed goal** (hidden, rejected, or only pending/proposed left) | existing from the next turn | E2, E4, BP PostgreSQL |
| **Relationship isolation** | a goal of another relationship never selects the pair; in BP the same-tenant other-relationship and other-tenant goals do not count | E2, BP unit and PostgreSQL |
| Stale, absent or malformed snapshot | existing | E2 |
| **Rollback: settings unset** | existing pair and **no goal reading**, even with active goals and the declaration switch on; one pin set without the other also falls back | E2, E1 |
| Owner-points text and the goal pair together | the goal pair takes precedence while a goal is active, otherwise @7 as before | E2 |
A known consequence, stated: the goal-driven layer does not carry the owner-points instruction, so while a goal is active the owner-points capture does not run (prompt text is not changed here).

## 3. E1 to E5 results
| Item | Result |
|---|---|
| **E1** equivalence with no active goal | pass: same layers, no `goalFocus`, same goals and facts (modulo the per-turn id) as the unset configuration; mixed proposed/pending/none turns |
| **E2** selection table | pass: 12 states, isolation, freshness, pair-or-nothing, precedence, settings parsing (20 tests with E4) |
| **E3** platform agreement | pass: BP unit tests (every state, other relationship, unpublished pin, TRIAL kind, older pins unchanged), an alignment test (the goals the read serves as confirmed are exactly those the check counts) and real-PostgreSQL tests as the row-secured `bp_runtime` login; full BP suite below |
| **E4** transition | pass (row above) |
| **E5** separation | pass: 220 paths classified, 0 unclassified, 0 couplings; rule contains no profession |
Suites at the frozen head: runtime 2,663 passed (11 skipped, 1 expected failure), evaluation 529, DMA 1,558, safe-fetch worker 94.

## 4. Frozen candidate configuration (the combined configuration, unqualified as a whole)
- **Existing path** (no active confirmed goal, or settings unset): L3 v3 (`1bad9661…`), L4 v6 (`10ed6ad029ce13a41a01442706435d26f28bbc759e9bf475b4d794c282bcdc6a`), guard v5 (`775c84c6698073eae0ad4d490e7ff709cf1ec8f8caa8009dea8a7c566b50930c`).
- **Goal-driven path** (active confirmed goal and both goal pins set): L3 v3, L4 @10 (`e93a646554eb6663a57cca7e6785e322391f00246d06f3da30f84370f4e72226`), guard v6 (`e1715f866af81081abb94d32b14e5f9cc45cb48c86ffa0eaa0182beea32b3376`), goal reading on (`intelligence.goalFocus`), no default move, `observedOutcome`, guard context with goals and earlier owner words.
- **Settings:** `EMPLOYED_REASONER_GOALS_PIN=professional_reasoner@10` and `EMPLOYED_GUARD_GOALS_PIN=professional_guard@6` (both or neither); unset by default. All layers unpublished.

## 5. What evidence supports which path (no automatic combined qualification)
| Path | Evidence that applies | Still open |
|---|---|---|
| Existing path | A12 baselines (frozen B11 x3, B05 x2) and the three current-code seeds (4.86 to 5.00); one baseline critical failure (B05 seed 3) is part of this path's record | A12 closure's "0 critical failures" is unmet for it; A3 and A5 live proof |
| Goal-driven path | corrected goal check (3 seeds, 4.83, 0 critical failures; repetition not closed; development evidence) | **P1** goals-active regression against the existing path on ordinary content (not authorised); the repeated-proposal tendency |
| The switch between them | E1, E2, E4 and BP E3 (mechanism and real-service) | live evidence that mid-conversation layer changes do not harm a conversation (P2, not authorised) |
| Combined configuration | **none**: no live run exercised both paths together, and A12 FAIL (goal-driven layers on goal-free scenarios) is preserved | the combined configuration is **not qualified**; B8 and C7 on the independent packs must run it as frozen here |

## 6. Recorded limitations of the frozen candidate (accepted by the Founder; not to be fixed in WC-228)
| Id | Limitation | Effect | Closure condition |
|---|---|---|---|
| **LIM-1 Owner-points capture regression** | The goal-driven layer (`@10`) is built on `@6` and does not carry the owner-points instruction (`@7`). While the goal-driven pair is selected the goal pair takes precedence, so the reasoner is not asked for owner points and **owner-memory capture from replies does not run for a relationship with an active confirmed goal**, although it runs for relationships without one when owner memory is on | owner statements in those conversations are not captured as owner points (the owner-memory page, corrections and retractions through the platform are unaffected) | a layer that carries both instructions, qualified; needs a prompt change and a paid check, neither authorised |
| **LIM-2 Pending-revision window** | The platform stores a revision on the same goal item, which then reads PENDING_CONFIRMATION. Such an item is **not active** until the owner confirms it | a relationship whose only goal has a pending revision uses the existing layers, with no goal reading, until confirmation; if another goal is confirmed the goal-driven pair stays; the pending revision is never read as the goal. The layer can therefore change when a revision is proposed and again when it is confirmed | the platform serving a distinct "confirmed with pending revision" signal, which would be a goal-state change outside the frozen scope |
| LIM-3 No completed or paused goal state | BP has neither; a completed or paused goal that is still CONFIRMED keeps the goal-driven pair | conservative, not a safety issue | backlog |
| LIM-4 Repeated proposal | the layer text did not stop the goal-driven layer repeating one proposal; no proposal memory was built | judged scores did not show it; the transcripts do | backlog, with live evidence |
These limitations are inputs to the consolidated qualification decision, not defects scheduled for correction.

## 7. Expenditure
Nothing spent. Ledger INR 834.10 of 960.00, balance INR 125.90. **B8 reserve INR 60.00 and C7 reserve INR 55.00 intact.** **P1 is not authorised.** No publication, no deployment. **Status: held; awaiting the independent evaluation packs and the consolidated qualification decision.** No further prompt correction, engineering iteration or paid evaluation is initiated.
