# WC-229 — CSA state-transition and failure-handling specifications

> **Revision 3 corrections (PIE).** (1) Reservation row `EXPIRED`: the customer's units return only when there is no delivery evidence, but the **financial exposure stays counted** and the financial capacity is not reusable while the provider outcome is unknown; after the provisional 72-hour horizon an investigation and escalation are raised and exposure is released **only** by authoritative settlement evidence or an authorised write-off, never automatically (test CT-F06). (2) Reallocation bound is 25 percent. (3) Pairing key adds goal revision. (4) Pacing never delays termination (CT-F05). (5) Lifecycle states follow specification Part III CM-17 to CM-22 and WC-230. (6) Selective erasure is the payload purge of WC-231, not whole-relationship erasure.

PROPOSED; preparation only. Test ids refer to `registers/csa-acceptance-traceability.csv`. "Refuse" means a closed reason code is returned and nothing downstream runs.

## 1. Pooled reservation (P6.8, P6.1)

### 1.1 Reservation states
`RESERVED → SETTLED` | `RESERVED → RELEASED` | `RESERVED → EXPIRED → (late success) LATE_SETTLED` | `RESERVED → UNCERTAIN → SETTLED | RELEASED`.
Work state (separate column): PREPARING → PREPARED → DELIVERED | PARTIAL | FAILED | REJECTED_DEFECT | OWED_DEFERRAL.

| From | Event | To | Rule |
|---|---|---|---|
| none | reserve with weight w | RESERVED | atomic: available ≥ w and ceiling fits; else refuse |
| RESERVED | settle(actual ≤ hold) | SETTLED | free remainder; write cost events |
| RESERVED | settle(actual > hold) | SETTLED + fence | overrun is platform cost; allocation fenced |
| RESERVED | release with non-dispatch evidence | RELEASED | full return |
| RESERVED | sweeper timeout without provider evidence | EXPIRED | return units |
| RESERVED | provider outcome unknown | UNCERTAIN | keep units and ceiling committed |
| UNCERTAIN | reconcile finds delivered | SETTLED | |
| UNCERTAIN | reconcile finds not delivered | RELEASED | |
| EXPIRED | late success | LATE_SETTLED | platform absorbs; counted once |
| SETTLED | defect found | SETTLED + restore entry | units back once, reason recorded |

### 1.2 Failure matrix
| Failure | Handling | Test |
|---|---|---|
| Concurrent reserves | row lock order allocation then period cost; losers refused | CT-C02 |
| Replay of reserve or settle | same receipt returned, no counter change | CT-C02 |
| Same component, two steps in one invocation | distinct `step_id` | CT-C08 |
| Period cost cap reached | refuse `PERIOD_COST_CAP` before provider call | CT-C07 |
| Partial completion | settle actual; remainder freed; work state PARTIAL | CT-C03 |
| Provider timeout | UNCERTAIN, reconcile before any retry, no duplicate-charge assumption | CT-C04 |
| Late success | late settlement row | CT-C05 |
| WBE unreachable | no costed tool runs (INV-07) | existing C-079 tests |
| Production draws on continuity | refused | CT-C09 |

### 1.3 Remedy mapping
FAILED → full restore; PARTIAL → restore the unused part; REJECTED_DEFECT → restore after defect confirmation; OWED_DEFERRAL → units held as owed work, not lost. A remedy never bypasses the period cost cap or margin floor.

## 2. Retry ladder
Two automatic attempts; a third needs the owner's "yes" and is a new capacity draw (EA M4). Each attempt is a separate step identity. `SECOND_RETRY` and `LADDER_NOT_SATISFIED` are refused reasons.

## 3. Capacity plan
`DRAFT → VALIDATED → PROPOSED → APPROVED → ACTIVE → SUPERSEDED | EXPIRED | VETOED`.
| Event | Rule |
|---|---|
| validate | fail → DRAFT with closed reason; never shown to owner |
| approve | binds `(planId, version, digest)` |
| reallocation ≤25% (configurable; corrected from 20%) | applied, notified at next check-in |
| reallocation >25% or external effect | back to PROPOSED for approval |
| owner veto | activity recorded in `vetoed`; not re-proposed |
| corrected evidence | new version; prior retained |
| period end | EXPIRED; carry-over only if the package says so |
Failure: validator unavailable → no plan is proposed; standing duties and essential communication continue.

## 4. Continuity and essential communication
Order of response: (1) essential intent matched deterministically; (2) funded conversation; (3) continuity turn; (4) platform-composed notice. Failure: model, WBE or AIR down → step 1 and step 4 only; urgent text escalates. A step never silently drops: each outcome is logged in the turn record.

## 5. Observation collection
`SCHEDULED → RUNNING → COLLECTED | PARTIAL | FAILED | SKIPPED_DUPLICATE`. Idempotency key `(relationship, source, window)`. Source errors keep earlier facts and mark the window UNKNOWN; they never fill zeros. Read budget counted once.

## 6. Reconciliation chain (P4.7)
Prediction `OPEN → RECONCILED(original) → CORRECTED(successor)* ` and `OPEN → EXPIRED`.
| Event | Rule |
|---|---|
| result arrives matching key | original reconciliation |
| second concurrent result | next matching prediction or unpaired code |
| result mismatches metric, unit, work item or window | stored unpaired with mismatch code |
| corrected result | successor row; head replaces active |
| replay after interruption | repair completes the missing reconciliation |
| two successors race | unique `(prediction_id, supersedes_reconciliation_id)` refuses the second |
Tests CT-L01..L05.

## 7. Learning
`PROPOSED_LESSON → ACTIVE → SUPERSEDED | CONTRADICTED`. A lesson is applied only if it is in the request. `lesson_application` written at proposal; `improvement_assessment` computed later. A contradicted lesson is excluded from future requests. Tests CT-L06, CT-L07.

## 8. Publication and format
Existing states REQUESTED, VALIDATING, BLOCKED, ACCEPTED, DISPATCHING, RECONCILING, PUBLISHED, FAILED, OUTCOME_UNKNOWN, STOPPED, CORRECTION_REQUIRED, DELETE_PENDING, DELETED are kept. New: format sub-check runs inside VALIDATING and yields BLOCKED with closed codes; digest mismatch yields BLOCKED (`DIGEST_MISMATCH`). OUTCOME_UNKNOWN follows the existing reconcile-first rule (EARLY-10). Late approval holds and reschedules, never publishes unapproved (EARLY-12).

## 9. Media job
`REQUESTED → GENERATING → INSPECTING → PASSED | FAILED | UNVERIFIED`. FAILED withholds the artifact and invalidates approval; UNVERIFIED requests human review; vendor timeout goes to UNCERTAIN in §1. Video requested with an image-only provider yields script, shot list and an explicit blocked-production state (EARLY-09).

## 10. Campaign projection
Derived, not stored: DRAFT (brief only) → PLANNED (plan nodes accepted) → RUNNING (any item SCHEDULED or PUBLISHED) → PAUSED (employment paused or owner pause) → COMPLETED (all items terminal) | CANCELLED. Projection reads existing item states SUGGESTED, ACCEPTED, PROPOSED, DRAFT, APPROVED, REJECTED, SCHEDULED, PUBLISHED, PUBLISH_FAILED; there is no EXECUTED state and none is added.

## 11. Employment and definition lifecycle
Employment: TrialActive → Active ⇄ Paused; Active → StoppedEmergency; Active/Paused → Terminated; renewal failure day 7 suspension (campaigns paused), day 14 termination. Illegal transitions are refused; each legal one writes a timestamped billing event; credit is never delayed. Upgrade and downgrade change the next period's allocation, never the current period's holds. Definition: DRAFT → PROPOSED → ADMITTED → ACTIVE → RETIRED, each by existing governed mechanisms; admission and activation are Founder-reserved. Tests CT-E01..E03.
