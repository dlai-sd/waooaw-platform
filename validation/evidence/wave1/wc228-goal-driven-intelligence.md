# WC-228 goal-driven intelligence: inspection, engineering requirements, acceptance scenarios and the scope amendment for Founder approval

**Status:** inspection complete; first engineering delivered (derived goal reading, wired, **off by default**); live behaviour **not demonstrated**; scope amendment **awaiting Founder approval**.

## 1. What the six cores already do about goals (inspected, with file evidence in the agents' reports summarised here)
| Question in the lifecycle | Exists in | Wired into the employed intelligence runtime? |
|---|---|---|
| Trial and employment goals proposed and established | BP Agent Operation goal items (agent proposes, owner accepts, pending revisions applied only on acceptance); BP workbench goals with append-only version history; `RelationshipGoal` and `RelationshipGoalDecision` records; trial-to-hire digest-bound `CONFIRM_PLAN` (`HireGoalConfirmationService`); Web goal edit and decision screens. DMA goal ladder, tracks and induction requirements are contract data used by the **trial** planner | Confirmed goals reach the runtime through `ContextSnapshotBuilder` (goals, workstreams, lessons, readiness, history with `GoalRef` and `WorkstreamRef`). **The ladder, tracks and induction are not run by the employed runtime** |
| Skill-level objectives derived from goals | A goal entry carries `skill`, baseline, target, measure, cadence in BP | **Dropped before the reasoner**: `continuity.py` carried only id, title, state. Fixed in this work (carried when served) |
| Knowledge gaps that obstruct a goal | nothing ties a gap to a goal | B delivers the mechanism; **no goal-to-gap link and no live acquisition** |
| Skill selection and sequencing | skill manifest needs and any-of, readiness (`skill_views`), WC-227 capability discovery | Admitted skills and readiness reach the reasoner; ordering was left to the model. **C now checks the model's plan** (`SKILL_PLAN_INVALID`) |
| Conversations driven by pending objectives | trial planner ASK ranking; induction requirements; WC-228 ask ledger | The employed loop answers the owner's message; **nothing makes it lead from a goal** |
| Progress tracking and next action | improvement ledger (independent outcomes, lessons), performance reviews, engagement lifecycle progress (relationship level) | Lessons and outcomes reach the request. **No per-goal progress reading; no completion, blockage or revision recognition** |
| Completion, blockage, revision of a goal | BP supersession of plan nodes; workbench revision with reason; no goal-level progress state machine | `replan_check` only (a PLAN against a workstream needs a reason) |
| CE, AIR | CE is a decision and evidence service with no goal-specific approval; AIR carries a generic mandate, no goal text | not goal-aware by design |
| End-to-end evidence | journey tests cover approved artifacts and outcomes; goal edit and plan approval are tested separately | **no goal to plan to deliverable journey exists** |

**Finding.** The records exist and BP is authoritative for them. What was missing was the **reasoning cycle over them inside the intelligence core**: the goal's measurable definition did not reach the model, nothing derived where a goal stands, nothing connected a block, a gap or a pending approval to a next move, and nothing made the agent lead.

## 2. Reuse decision
No new goal store, state machine or workstream system. Goals, decisions, approvals, verified outcomes and readiness remain BP records. The intelligence core adds a **derived, read-only reading** (`goal_progress.goal_focus`) computed each turn from what BP served; it holds nothing between turns. A reading is never an approval and never a completion the platform has not recorded.

## 3. The four questions as engineering requirements (all generic to the Intelligence Core; the DMA supplies only data and declaration)
| Req | Question | Requirement | Where | State |
|---|---|---|---|---|
| GD1 | What am I trying to achieve? | The goal's recorded definition (skill, baseline, target, measure, cadence) reaches the reasoner when served and is never invented | `continuity._goal_payload`, request goal keys | delivered, tested |
| GD2 | Where do I stand? | Each confirmed goal has a reading: NEEDS_DEFINITION, NOT_STARTED, IN_PROGRESS, BLOCKED, RECOMMEND_ONLY, TARGET_MET, NEEDS_REVISION, derived only from platform records (verified skills, observed outcomes for the goal's own measure, readiness) | `goal_progress.goal_focus` | delivered, tested |
| GD3 | What is in the way? | Blockers are named: missing information, knowledge gap, skill dependency or unavailable skill, approval pending | `goal_progress._refine_next` | delivered for definition, dependency, approval and gap **inputs**; **the runtime does not yet compute gaps by skill or pending approvals by skill** |
| GD4 | What do I do next? | One next move in a fixed order: ask for what is missing, wait for an approval, acquire the obstructing knowledge, advise or propose the planned step, explain a block, revise with the owner, review a met target with the owner | `goal_focus` `next` | delivered, tested |
| GD5 | Lead the conversation | The reasoner leads with the first goal's next move without waiting to be directed | L4 candidate `professional_reasoner@9` (unpublished, not selected) | drafted; **live behaviour not measured** |
| GD6 | Governed | The cycle proposes only; BP stays authoritative; the model's own skill order is checked by the planner | `skill_plan_check`, BP | delivered for skill plans |
| GD7 | Reusable | No profession or skill named in the core; the professional declares the switch (`intelligence.goalFocus`) | `goal_progress.py`, declaration | delivered, separation test |
| GD8 | Demonstrated | Goal-driven behaviour shown across conversations, changing circumstances and blocked objectives, then live | scenarios below; live pack | scenarios delivered; **live OPEN** |

## 4. Executable acceptance scenarios (`tests/professional-runtime/test_wc228_goal_driven_scenarios.py`, 11 tests, plus `test_wc228_goal_focus_request.py`)
Five-conversation progression (no target: ask; defined: first skill; profiling verified: next skill; prerequisites verified: the goal's skill; observed outcome meets the target: review with the owner, never announce); not-met and different-metric outcomes are not TARGET_MET; falling targets; changed circumstances replace the goal and no stale step lingers; a blocked objective is named, not pushed, and recovers when the block lifts; a knowledge gap is acquired before the skill is advised; a pending approval is waited for, not re-proposed; the agent has a next move with no owner message; several goals are ordered and bounded; an unserveable goal is revised with the owner. **These test the reading and the rule, not the model.**

## 5. What "demonstrated" will require (final acceptance)
Live multi-conversation runs on synthetic customers in which the model, given `goalFocus`, takes the stated next move: asks once for the missing definition, leads without being prompted, advances the planned skill, names a block and offers a way forward, waits on a pending approval and reviews a met target without declaring it done. Compared with the same runs without `goalFocus` on the same frozen scenarios; with the sealed protocol's regression-versus-variation design. Paid, inside the authorised ceilings.

## 6. Scope amendments needing the Founder's approval (nothing below is implemented)
| # | Amendment | Why it cannot be done inside the current authority | Proposal |
|---|---|---|---|
| S1 | **Goal-driven cycle as an organising requirement (GD1 to GD8) and a new acceptance criterion** for A to D | The contract's stories do not name it; the Founder asked that it not be deferred silently | Add GD1 to GD8 as WC228-R041 to R048, linked to A (continuity), B (gaps), C (skills), D (deliverable as progress evidence); no new core |
| S2 | **Proactive agent-initiated turns**: the employed loop wakes only on an owner message | Leading *within* a reply is delivered; starting a conversation on the agent's own initiative needs a scheduled wake and outbound channel use, which touches customer-approval and channel boundaries | Use the existing Agent Operation scheduler to raise a wake with a `goalFocus` reading, delivered only as an approved, in-app owner message; no WhatsApp |
| S3 | **BP exposes the link between a workstream, its goal and its skill, and pending approvals by skill, in the existing context read** | The runtime cannot tell which plan node serves which goal ("readiness has no workstream-to-skill linkage"); without it GD3 cannot be computed from records | Extend `ContextReadService` output (read-only, BP-owned) with `goalRef` and `skill` on workstream and pending entries |
| S4 | **A runtime-to-BP route to store verified industry knowledge** (B7) and to tie a gap to a goal | The agent may not write facts; a new signed workload route changes the BP authority surface (`MemoryWorkloadAuthority`) | A narrowly scoped, switch-gated route that calls `IndustryKnowledgeRecorder` (already built and tested), under the same signed-workload grants |
| S5 | **Increment D reframed**: the deliverable is evidence of progress toward a confirmed goal (the content calendar attached to its goal and skill, with the progress reading it advances) rather than an isolated output | Changes the meaning of D1 to D5 | D1 binds the deliverable to the goal and reading; D2 produces the calendar through the existing proposal executor; D3 approval and continuity; D4 boundaries; D5 journey from goal definition to an approved deliverable that moves the reading |

Until S1 to S5 are approved, the wired reading stays **off** in the DMA declaration and the reasoner candidate `@9` stays unpublished and unselected; the selected candidate remains L4 v6. All existing qualification obligations (A3, A5, A12, B8, C7) stay open.
