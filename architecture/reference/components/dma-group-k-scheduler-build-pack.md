# Group K Build Pack: Scheduler And Publishing Queue

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-group-k-scheduler-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-210 (deliverable 2, batch 1, pack K) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation is authorized |
| Reader | Platform IT Expert (INST-010) |
| Parent documents | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md) group K, TB-10; [dma-group-f-approvals-build-pack.md](dma-group-f-approvals-build-pack.md); ADR-015 (Temporal), ADR-018; `architecture/reference/temporal-workflow-definitions.md`; `product/ae02-real-work-solution-contract.md` DC-4 |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([BA batch 2](dma-mesh-ba-batch-2-2026-12-10.md) PC-24, section 1.7: the Google profile post cap and window; [EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) section 3.12 (b): U4 corrected to the primary pricing page; the ADR-015 amendment note itself is owed to ADR-015). Requirements: 20 (GK-R001 to GK-R016, GK-R020 to GK-R023) |

## 1a. Updates After The Office Sessions (2026-12-10, batch 3)

| # | Change | Source |
|---|---|---|
| U1 | **15.3 answered:** the scheduler gets its **own `scheduler-queue`** and a second `Worker` inside the Professional Runtime app. No new Azure resource. The Temporal server exists only on Demo; Temporal Cloud wiring for UAT and Production is absent from Terraform, so the scheduler is a **Demo-only build** until that is wired (before any UAT) | Platform Architect P1 |
| U2 | **Fire time with a late or absent worker**: due timers fire together after an outage, so dispatch **re-checks the quiet window, the daily cap and the gap**, not only binding, readiness and stop. Temporal retries are **off** on the dispatch activity | Platform Architect P5 |
| U3 | **A 72-hour sleeping workflow must be proven on Demo** (the dev dynamic config shows a 24 hour cap, unconfirmed); set the workflow's own run timeout explicitly | Platform Architect P4 |
| U4 | ADR-015's $25 per namespace premise looks stale (about $100 on current price pages, secondary); EA and Founder decide before UAT. **Corrected 2026-12-10 (EA batch 3 section 3.12 (b)):** the primary pricing page read that day shows a self-signup plan "from $0 a month" with no base fee, billed on Actions and Storage; the $100 minimum was **not** confirmed on the primary page. The premise becomes usage-based: the Platform Architect recomputes UAT and Production from expected Actions (scheduler timers and signals included) and the Founder accepts the figure before the first namespace is created. Nothing blocks UAT here except the Cloud wiring (absent from Terraform) and the Founder's account, namespace and spend authorization | Platform Architect P3; EA batch 3 |
| U5 | Add requirements GK-R020 to GK-R022 | this update |
| U6 | **Google profile post cap and window (BA batch 2 PC-24, section 1.7, launch default LD):** at most **one Google profile post a day**, quiet window 22:00 to 08:00 in the business's time zone, the Facebook launch default of this pack until a source says otherwise; add GK-R023 | BA batch 2 |

| ID | Requirement | Test and where |
|---|---|---|
| GK-R020 | After a simulated outage, a due slot inside the quiet window is not published | dispatch test, Docker |
| GK-R021 | The dispatch activity has retries off | workflow policy test, Docker |
| GK-R022 | A workflow sleeping 72 hours is not terminated | Demo qualification (INST-010) |
| GK-R023 | For a Google profile post the planner applies a daily cap of one and the quiet window 22:00 to 08:00 in the business's time zone, read from the schedule settings per plan, never from code; a second post the same day moves to the next day's first allowed slot | `SlotPlanner` unit test, Python Docker |

## 2. Purpose And Boundary

Once the owner has approved the exact version (group F), something must decide **when** it goes out, inside daily caps and
quiet hours, run it, retry once where retrying costs nothing, and report a slip honestly. That is the scheduler. It belongs to
Professional Runtime (PR) beside its Temporal workflows. DMA only **proposes** a preferred time; it never runs the queue
(rule TB-1) and never retries (TB-10).

## 2a. Reconciliation (FD-23): The Calendar Already Exists

The owner's calendar and publish step are built in BP by WC-174 (`AgentOperationService`: `MoveAsync` places an item in a slot,
state `SCHEDULED`; `PublishAsync` publishes the approved version through `ICustomerConnectionInterface`, honouring
`PublishAuthority`, `PublishSandboxOnly` and `SandboxAccountIds`). **Nothing publishes at a time automatically today**; the owner
triggers it. This pack therefore does not add a second calendar:

| Part | Owner | Rule |
|---|---|---|
| Slot choice | `SlotPlanner` (PR) | Proposes a slot for an approved item. BP writes it with `MoveAsync` as a **proposal**: the slot appears on the owner's calendar but is **not publishable** until the owner or a named delegate confirms it (the scope act of pack F: singly, or in a batch from the digest with one `SCOPE_CONFIRMATION` per slot). She can also move it. REQ-12 condition C6 |
| Waiting and firing | `SchedulerWorkflow` (PR, Temporal) | At the slot calls the new BP internal route `POST /internal/v1/agent-operation/items/{itemId}:publish-due`. A system actor may **only trigger** publish for a slot that already has both the `APPROVAL` and the `SCOPE_CONFIRMATION` records; it can never create either |
| The publish itself | `AgentOperationService.PublishAsync` path | Same code as the owner's click, with a system actor; every existing refusal applies (`NOT_APPROVED`, `PUBLISH_AUTHORITY_MISSING`, `NOT_CONNECTED`, `SANDBOX_ONLY`), plus the checks pack G adds (scope target equals confirmed target, `Check` and the CE before the provider call) |
| Booking record | `schedule_bookings` (PR) | Keyed by item id and version; a workflow record, not the calendar |

## 3. What Exists (verified 2026-12-10)

| Item | Where | Use here |
|---|---|---|
| Temporal workflows in PR | `src/professional-runtime/workflows/conversation_execution_workflow.py` (`ConversationExecutionWorkflow`), `paas_workflow.py` (`PAASSessionWorkflow`) | The pattern for workflow input, cancellation signal and retry policy |
| Execution-loop activities | `src/professional-runtime/activities/execution_loop.py` (`sense`, `retrieve`, `reason`, `act`, `record`) | `act` is the dispatch point the scheduler's run step calls for an approved artifact |
| Timeline and outcome states | DC-4 of the AE-02 contract; `execution_timeline.py`; BP `RealWorkTimelineService` | `PROPOSED, APPROVED, EXECUTING, COMPLETED, FAILED, HALTED`, append-only |
| Binding check | `RealWorkDecisionService.Check(...)`, CE `ArtifactBindingEvaluator` | Refuses a run for a non-locked or changed artifact |
| Emergency stop fence | DC-4: PR refuses new dispatch before any provider call once a stop is recorded | The scheduler checks it at run time |
| Outbox worker pattern | BP `WhatsAppOutboxWorker` | Reference for at-least-once delivery with idempotency |
| Alert quiet hours | `AlertPolicy.InQuietHours` (23:00 to 06:00 India time) | For owner messages only (pack N); **not reused** for publishing quiet hours |

There is **no scheduling workflow today**.

## 4. What Is New

| # | Item | Description |
|---|---|---|
| K1 | `SchedulerWorkflow` (Temporal, PR) | One workflow per scheduled artifact: wait until the chosen slot, re-check, dispatch, record |
| K2 | `SlotPlanner` (pure function) | Given a request, the relationship's caps and quiet window, existing bookings and the clock, returns a slot or a refusal. Deterministic and testable without Temporal |
| K3 | `ScheduleBooking` store | Per relationship, per channel, per day counts; unique per artifact digest |
| K4 | Schedule settings per plan | `dailyCapPerChannel`, `publishQuietWindow` (start, end, time zone), `retryOnce` for non-spending actions. Placeholders: a cap of 2 Instagram posts a day and a quiet window of 22:00 to 08:00, the values in the worked cases; the Founder and Business Architect decide the real ones |
| K5 | `POST /internal/v1/schedule/proposals` | PR-internal route used by the proposal applier; also the shape DMA's proposal carries |
| K6 | Events `schedule.moved` and `execution.slipped` as timeline events | Honest reporting |

## 5. Wire Contract

### 5.1 Proposal (inside the artifact, from DMA through pack F)

```json
{ "artifactId": "…uuid…", "digest": "<hex>", "channel": "instagram", "preferredAt": "2026-12-09T23:30:00+05:30",
  "latestAcceptableAt": "2026-12-12T09:00:00+05:30" }
```

`preferredAt` and `latestAcceptableAt` are hints. The decision is PR's.

### 5.2 Planner result

```json
{ "decision": "MOVED", "scheduledFor": "2026-12-10T09:00:00+05:30", "reason": "QUIET_WINDOW",
  "capCheck": { "channel": "instagram", "bookedToday": 1, "cap": 2 } }
```

`decision` is one of `SCHEDULED`, `MOVED`, `REFUSED`. `reason` is one of `NONE`, `QUIET_WINDOW`, `CAP_REACHED`, `CONFLICT`,
`LATEST_PASSED`, `CHANNEL_NOT_READY` (group H), `ARTIFACT_NOT_LOCKED` (group F).

## 6. States

```
REQUESTED → SCHEDULED → WAITING → DISPATCHING → COMPLETED
                                       ↓ failure without spend
                                   RETRYING → COMPLETED | SLIPPED
                                   (spending or unknown outcome) → SLIPPED (no auto retry)
any → CANCELLED (connection revoked, artifact superseded or expired, owner withdraws)
any → HALTED (emergency stop)
```

| From | Event | To | Rule |
|---|---|---|---|
| WAITING | slot reached | DISPATCHING | re-run the binding check, the connection readiness (H) and the stop fence; if any fails, `CANCELLED` with the reason |
| DISPATCHING | provider success | COMPLETED | receipt recorded; timeline `COMPLETED` |
| DISPATCHING | failure, action spends nothing, first failure | RETRYING | one retry after a delay (default 5 minutes, placeholder) |
| RETRYING | failure | SLIPPED | owner told once (pack N); **no further automatic retry** (level 3 case 12) |
| DISPATCHING | action spends money, or provider outcome unknown | SLIPPED | `UNKNOWN_OUTCOME` reconciled by checking the provider first; never blind retried (level 2 `unknown_outcome`) |
| any | stop recorded | HALTED | late success from an in-flight call is evidence only (DC-4) |

## 7. Planner Rules (K2)

1. If the artifact is not `LOCKED` for its exact digest: `REFUSED / ARTIFACT_NOT_LOCKED`.
2. If the channel readiness (pack H) is not `READY` for publishing: `REFUSED / CHANNEL_NOT_READY`.
3. If `preferredAt` falls inside the quiet window, move to the window's end (`MOVED / QUIET_WINDOW`); never earlier than the preferred time.
4. If the day's bookings for the channel have reached the cap, move to the next day's first allowed slot (`MOVED / CAP_REACHED`).
5. Two bookings for the same channel may not be closer than the minimum gap (placeholder 30 minutes): `MOVED / CONFLICT`.
6. If the resulting time is after `latestAcceptableAt`: `REFUSED / LATEST_PASSED`.
7. Otherwise `SCHEDULED`.

Idempotency: one booking per artifact digest and channel; the same proposal again returns the same booking.

## 8. Classes And Files

| Class | File | Responsibility |
|---|---|---|
| `SlotPlanner` | `src/professional-runtime/scheduler/slot_planner.py` (new) | Section 7; pure, clock injected |
| `ScheduleBookingStore` (Protocol) and Postgres implementation | `src/professional-runtime/scheduler/booking_store.py` (new) | K3; tenant and relationship scoped; unique digest and channel |
| `SchedulerWorkflow` | `src/professional-runtime/workflows/scheduler_workflow.py` (new) | K1; timers, signals `cancel` and `stop`, one retry policy |
| `DispatchApprovedArtifact` (activity) | `src/professional-runtime/activities/scheduler_dispatch.py` (new) | Binding check, readiness check, stop fence, then the group G executor; returns a receipt or a typed failure |
| `ScheduleSettings` | `src/professional-runtime/scheduler/settings.py` (new) | K4; per plan, mapped in every environment |
| `ScheduleProposalRoute` | `src/professional-runtime/routers/schedule.py` (new) | K5; signed workload call |
| Timeline writer | existing `execution_timeline.py` | Adds `schedule.moved`, `execution.slipped` reasons |

Data table (PR schema, row security by tenant and relationship): `schedule_bookings(booking_id, tenant_id, relationship_id,
artifact_id, artifact_digest, channel, scheduled_for, state, attempts, reason, created_at, updated_at)` with unique
`(relationship_id, artifact_digest, channel)`; append-only history in the timeline.

## 9. Identity And Security

PR's own workload identity. The dispatch activity re-checks authority at run time (not only when scheduled): approval age
(pack F expiry), Decision Space version, connection health, emergency stop. A schedule never extends an approval.

## 10. Errors

| Code | Meaning |
|---|---|
| `cap_reached` | Day's cap met; moved |
| `quiet_hours` | Inside the quiet window; moved |
| `conflict` | Too close to another booking; moved |
| `slipped` | Two attempts failed, or a spending or unknown outcome; owner told |
| `artifact_not_locked` | Binding check refused |
| `channel_not_ready` | Connection not ready for publishing |

## 11. Observability

Span per workflow with `channel`, `decision`, `reason`, `attempts`; counters for scheduled, moved, refused, slipped by channel;
a gauge of bookings per channel per day; delay from `scheduledFor` to receipt.

## 12. Requirements And Tests

| ID | Requirement | Test and where |
|---|---|---|
| GK-R001 | A post proposed for 23:30 inside the quiet window moves to the window's end with reason `QUIET_WINDOW` (level 3 case 11) | `SlotPlanner` unit test, Python Docker |
| GK-R002 | The cap moves the booking to the next day's first slot and reports `bookedToday` | planner test |
| GK-R003 | Minimum gap between two bookings is enforced | planner test |
| GK-R004 | An unlocked artifact or a changed digest is refused | planner and activity tests |
| GK-R005 | The same proposal twice returns the same booking; the database refuses a duplicate | store test with PostgreSQL in Docker |
| GK-R006 | At the slot the binding check, readiness and stop fence run again; a revoked connection cancels the run with `CHANNEL_NOT_READY` | workflow test with a fake clock (Temporal test environment) in Docker |
| GK-R007 | A non-spending failure retries once; a second failure is `SLIPPED` and notifies once, with no third attempt (level 3 case 12) | workflow test |
| GK-R008 | A spending or unknown-outcome action is never auto-retried and checks the provider first | workflow test |
| GK-R009 | Emergency stop halts a waiting schedule; a late provider success is recorded as evidence only | workflow test |
| GK-R010 | An approval that expired (pack F) before the slot cancels the run | workflow test |
| GK-R011 | Settings are read per plan; a missing setting fails start-up loudly | settings contract test |
| GK-R012 | Schedule rows are invisible across tenants | row-security test, Docker |
| GK-R013 | Replay of the content walkthrough: approved post scheduled, published inside caps, receipt on the timeline | acceptance replay in Docker; read the results file, not the green step |
| GK-R014 | The planner's slot appears on the owner's calendar as a **proposal** written by a system actor; it is not publishable until the owner or delegate confirms it (singly or in a batch from the digest, one scope record per slot); the owner can move it (REQ-12 C6) | BP test with PostgreSQL in Docker |
| GK-R015 | `publish-due` runs the same code path as the owner's publish and applies every existing refusal, including `SANDBOX_ONLY` for an account outside the sandbox list (FD-24) | BP tests, Docker |
| GK-R016 | If the owner moves or edits the item before the slot, the workflow follows the new slot or cancels on a new version | workflow test, Docker |

## 13. Conformance Cases Carried Unchanged

Level 3 case 11 (post proposed for 23:30 is moved to the next allowed time and the owner is not woken) is GK-R001. Case 12
(a publish slips twice: one retry, then an owner notice, no further automatic retry) is GK-R007.

## 14. Rollout And Rollback

Flag `dma_scheduler_enabled`, off by default; until on, an approved artifact dispatches immediately as it does today. Stage 1 on Demo with
the Founder's Facebook Page and a fake provider for Instagram. Rollback: flag off; waiting workflows are cancelled by a
documented signal; bookings are ignorable.

## 15. Open Decisions And Stops

**Decided since this pack was written** ([dma-mesh-decision-record.md](dma-mesh-decision-record.md)): section 3.6 adopts the launch defaults (2 Instagram and 1 Facebook post a day, quiet window 22:00 to 08:00 in the business's time zone, 30-minute gap, one retry after 5 minutes for non-spending actions) and FD-23 and FD-24 (the calendar and publish path are the Agent Operation's; the sandbox limit applies). **Decided 2026-12-10 (Business Architect, PC-24, launch default):** one Google profile post a day at most, quiet window 22:00 to 08:00 in the business's time zone. Rows 15.1 and 15.2 are therefore answered; 15.3 stays open. **Quiet hours are two different things:** the publishing quiet window here is a schedule setting for posts; `quiet_hours` in pack I protects messages to people, and the owner alert quiet hours (23:00 to 06:00) are the alert policy of pack N. They are separate settings and must not be merged.

| # | Question | Owner |
|---|---|---|
| 15.1 | Real caps, quiet window, gap and retry delay per plan (all placeholders here) | Founder, Business Architect |
| 15.2 | Whether the quiet window follows the owner's time zone or the audience's | Founder |
| 15.3 | Whether the scheduler is its own Temporal task queue (capacity, ADR-015) | Platform Architect |

Stop and raise a blocker if any design lets DMA run or retry the queue, auto-retries a spending action, or extends an
approval.

## 16. Done Oracle

Pack K is built when GK-R001 to GK-R013 and GK-R020 to GK-R023 pass in Docker at the recorded head with the Temporal test environment, the flag is
off by default, and a synthetic-customer replay shows a post scheduled, moved by the quiet window and published once. Nothing
is deployed without a separate Founder start.
