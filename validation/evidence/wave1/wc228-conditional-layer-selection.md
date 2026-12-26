# WC-228 conditional layer selection — proposed resolution of the A12 regression

**Status:** PROPOSED. Nothing in this document is implemented, published or run. The recorded results stand exactly as they are: **the corrected goal-driven check PASSED its pre-registered rule** (with the caveats recorded) and **A12 FAILED** for the corrected candidate (`wc228-corrected-candidate-results.md`, `wc228-goal-driven-live-results.md`). No prompt optimisation and no paid run is part of this proposal.

## 1. The proposal in one paragraph
Use the goal-driven reasoner layer (`professional_reasoner@10`) and guard `@6` **only for a relationship that has at least one active, owner-confirmed goal**. Every other conversation keeps the Gate A selected configuration (`professional_reasoner@6` with `professional_guard@5`), which is what the A12 baselines measured. The choice is made per turn by the platform's own layer binding, from what Business Platform serves; the reusable cores never see a profession.

## 2. Mechanisms that already exist and are reused (nothing new is invented)
| Mechanism | Where | How it is reused |
|---|---|---|
| A published pin chosen from what the platform served | `LayerPins.reasoner_for(served)` in the employed runtime: the owner-points text (`@7`) is selected only when the served context says `ownerMemory` | the same shape: two further pins, `reasoner_goal_driven` and `guard_goal_driven`, selected only when the served context carries an active confirmed goal |
| Pins named by platform settings, not by code | `EMPLOYED_REASONER_PIN`, `EMPLOYED_REASONER_OWNER_POINTS_PIN`, `EMPLOYED_GUARD_PIN`; a setting that is not a pin is ignored; rollback is a setting change | `EMPLOYED_REASONER_GOALS_PIN` and `EMPLOYED_GUARD_GOALS_PIN`; unset means no conditional selection and today's behaviour |
| BP serves a pin only once it is allowlisted and published, and refuses a pin that contradicts its own records | `TrialModelPassService.EmployedLayers`; the `@7` pin is refused (`LayerNotEnabled`) unless the platform records owner statements ("the two can never disagree") | `@10` and guard `@6` are added to the allowlist and refused unless BP's own goal records show an active confirmed goal for that relationship, so a runtime that selects wrongly cannot get the goal-driven layer |
| Per-layer model binding and spend (A7) | `TrialPassInferenceOptions.For/AllComplete` | unchanged: each pin is bound like any other layer |
| The professional's switch for the reading | declaration `intelligence.goalFocus` (data) | unchanged: the professional declares that it wants the reading; it routes nothing |
Separation: the selection rule is "an active confirmed goal is served", a platform concept with no profession, skill or industry in it. The DMA contributes only data (the declaration switch and its goals). The pin names are platform settings. The architectural-separation check stays a gate.

## 3. When a goal exists: behaviour through its life
Business Platform's goal item states today are PROPOSED, PENDING_CONFIRMATION, CONFIRMED, APPROVED, REJECTED and HIDDEN, with a revision number and a confirmation time; it has **no goal state for "completed" or "paused"**. The table says what happens, and says plainly where BP has nothing to select on.
| Goal situation | Counts as active? | Layers used | Goal reading |
|---|---|---|---|
| **Proposed** by the agent, owner has not confirmed (PROPOSED, PENDING_CONFIRMATION) | No | v6 with guard v5 | none (a proposed goal is not served with its target; the reasoner may still ask) |
| **Confirmed** by the owner (CONFIRMED, APPROVED) | **Yes** | @10 with guard v6 | on, scoped to the confirmed goal |
| **Changed**: a revision is proposed (agent or owner) and not yet confirmed | **Corrected on implementation:** the platform stores a revision on the same item, which then reads PENDING_CONFIRMATION, so a goal with a pending revision is **not active** until the owner confirms it; if it is the only goal, the turn uses the existing layers until then; if another goal is confirmed, the goal-driven pair stays | v6 with guard v5 (lone item) or @10 with guard v6 (another goal confirmed) | none or on, accordingly; a pending revision is never read as the goal |
| **Changed**: the revision is confirmed | Yes, new revision | @10 with guard v6 | on; outcomes bound to the earlier revision no longer count for it |
| **Changed**: all goals withdrawn, rejected or hidden | No | v6 with guard v5 from the next turn | none |
| **Completed**: the platform has an accepted outcome that meets the target | still CONFIRMED until the owner closes it (the reading shows `TARGET_MET` and the move is to review it with the owner; the agent never declares completion) | @10 with guard v6 while it remains confirmed; v6 with guard v5 once the owner closes it and no other goal is active | on while active |
| **Paused**: the owner wants a goal to rest | **BP has no paused state.** Until it does, a paused goal that is still CONFIRMED keeps @10 selected (a conservative miss, not a safety issue); hiding it, which BP does record, makes it inactive | as above | as above |
Rules common to all rows: the selection is per turn, so when a goal changes state the layer changes at the **next** turn, and a conversation can therefore contain turns on both configurations (a style discontinuity risk to be tested, section 5, E4). Two gaps are not closed by this proposal and are not "fixed" by routing: BP has no completed or paused goal state (adding them is outside the frozen WC-228 scope; backlog), and the repeated-proposal tendency of @10 (the layer text did not stop it; proposal memory was declined).

## 4. Which existing qualification evidence remains valid
| Evidence | Under conditional selection | Why |
|---|---|---|
| A12 baselines (frozen B11 x3, B05 x2) and the three top-up seeds on current code (B11 seed 3, B05 seeds 2 and 3: 5.00, 4.86, 4.86) | **Valid, and directly applicable** to every conversation with no active confirmed goal | those conversations run v6 with guard v5, the configuration measured |
| The Gate A baseline's own critical failure (B05 seed 3, detector v2) | Remains a recorded fact about the selected configuration | not caused by this proposal; A12's "0 genuine critical failures" is still unmet for it |
| A12 FAIL of @10 with guard v6 on goal-free scenarios (overall -1.14 and -0.93, one repeated-question refusal) | **Valid as recorded; it no longer describes the shipped behaviour for goal-free conversations**, and it is the reason the layers must not run there | the proposal removes that path |
| Corrected goal-driven check (3 seeds, 4.83, 0 critical failures, repetition not closed) | **Valid for the goals-active path** (the exact configuration that path would use) | same layers, same reading, same guard context; development evidence only |
| Original goal-driven evaluation (INCONCLUSIVE) and the defect root causes | Unchanged | historical record |
| Deterministic suites (BP 7,524; runtime 2,663 and more; evaluation 508; worker 94) and the real-service BP journey | Valid; they test mechanisms, not layer text | unchanged by the proposal |
| A3, A5 | **Remain OPEN.** The guard context additions (`goals`, `earlierOwnerSaid`) are runtime data, present on both paths; guard v5's text does not describe them, so the status-turn false refusal (GD-L2) is closed in text only on the goals-active path | needs the independent evaluation or a live demonstration |
| B8 and C7 independent packs | Run on the **conditional configuration as it would ship**, and the pack's freeze names it (goal-free scenarios on v6/guard v5, scenarios with confirmed goals on @10/guard v6) | otherwise the reviewer would score a configuration that is not the one deployed |

## 5. Incremental evidence required (and only this)
**Deterministic, no spend (can be built within the existing scope once the Founder accepts the proposal):**
- **E1 Equivalence.** With no active confirmed goal the selected pins are v6 and guard v5 and the reasoner request carries no `goalFocus` or `observedOutcome` (a byte-level comparison of the request with the goal-free request today).
- **E2 Selection table.** One test per row of section 3 on the pin chosen, including: proposed, pending revision, confirmed, confirmed revision, withdrawn, hidden, rejected; and an unset setting meaning no conditional selection.
- **E3 Platform agreement.** BP refuses `@10` and guard `@6` for a relationship with no active confirmed goal and refuses any unpublished pin (real-service test, mirroring the `@7` test).
- **E4 Transition.** A conversation in which a goal is confirmed mid-way changes layer at the next turn and the guard does not refuse a continuity-preserving reply (scripted model).
- **E5 Separation.** The separation scan, with the rule expressed without a profession.
**Paid, one run, only after the independent packs are in and the Founder authorises it (not committed now):**
- **P1 Goals-active regression.** The B05 and B11 conversations with a confirmed goal present, both arms (v6 with guard v5 against @10 with guard v6), so the goals-active path is compared with the selected configuration on ordinary content. This is the A12 test for the path the proposal ships, and no existing run covers it. At INR 5 to 6 a judged conversation: 2 seeds x 2 scenarios x 2 arms = 8 conversations, about **INR 44**; 3 seeds about **INR 66**.
- **P2 Transition.** One scripted-goal conversation with a mid-conversation confirmation, 2 seeds, about **INR 11** (can be dropped if E4 is judged enough).
Not needed again: any rerun of the goal-free A12, the goal-driven check, or the baselines.

## 6. Expenditure position (no change)
Ledger INR 834.10 of 960.00; balance **INR 125.90**. **B8 reserve INR 60.00 and C7 reserve INR 55.00 are intact.** Free outside the reserves: INR 4.72 (B 3.39, D 1.33). P1 and P2 together (INR 44 to 77) **cannot be paid from free funds**; they are listed so the Founder can weigh them against the reserves once the independent packs show what they need. **No further qualification expenditure is committed until the packs arrive.**

## 7. What I need from the Founder
Accept or reject conditional layer selection as the resolution. If accepted, E1 to E5 are small zero-spend engineering within WC-228's frozen scope (two pin fields, one settings pair, one BP allowlist and refusal rule, tests); publication of `@10` and guard `@6` remains unauthorised and is part of the separate Demo activation sequence.
