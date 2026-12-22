# Professional Intelligence Build Pack 6: Context, Continuity, Governed Execution And Verification (Stories 5 and 6)

**Authorised for implementation in pull requests E (Story 5) and F (Story 6) in that order. Direction of 2026-12-22: `professional-intelligence-ef-architectural-direction.md` controls where it differs from this pack, in particular the E/F seam for the verifying capability (D16). No deployment, live observation or real-world action is authorised.**

## 1. Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05), 2026-12-22 |
| Work Contract | `work-contracts/WC-225-common-professional-intelligence-engine.md` |
| Requirements | Story 5: WC225-R043 to R048 and R071. Story 6: WC225-R049 to R055 |
| Reader | Platform IT Expert (INST-010), after Founder authorisation |
| Gate | Pack 4 (loop). **E1 is approved** (Founder, 2026-12-22): this work runs before WC-224 Milestones B and C on synthetic evidence, reusing `outcome_proof` unchanged. The Article XI question on WC-213 removal operations stays open: the exclusions below are binding |
| Pull request | **E** (Story 5, with Pack 5) and **F** (Story 6, with Pack 7) |

## 2. Purpose

Story 5: a professional that remembers, in a way that is honest about what was said, observed, inferred, decided and superseded, and plans across workstreams without overwriting a decision. Story 6: every consequential action is a proposal that platform code authorises, executes only on synthetic connectors, and proves with an independent readback.

## 3. What Exists Today (verified)

### Story 5

| Item | Path | Fact |
|---|---|---|
| Context kinds | BP `Services/Context/ContextModels.cs`: `ContextKinds` = `facts`, `profile`, `goals`, `connections`, `approved_offers`, `brand` | A closed list; unknown kinds are refused (`ContextReadService.cs`) |
| A stored fact | `ContextFact(Key, Provenance, Value, EvidenceRef, ObservedAt, GoogleDerived, RetentionDays, ExpiresAt, SourceRef)`; provenance values include `Said`, `Observed`, `Inferred`, `Owner` | "A Said and an Observed fact of one key are two records; neither replaces the other." There is **no stored superseded or stale flag** |
| Writers | `ContextWriter`: `Platform`, `OwnerChat`, `Agent`; "an agent is not a writer: its way in is a proposal, which the owner decides" (`ContextFactWriter.cs`, `ProposalProvenance.cs`) | Proposals need provenance |
| Reader | `ContextReadService.cs`; PR tool `tool_handlers/context.py` `ContextToolHandler` (disabled returns `context_read_disabled`; scope breach `scope_denied`; unreachable `context_unavailable`; entries that look like credentials are withheld; output marked untrusted) | |
| Ledger | `Services/Ledger/ImprovementLedgerService.cs`, `LedgerModels.cs`, `LedgerStores.cs` (predictions, results, reconciliations, lessons; `INDEPENDENT` versus `AGENT_STATED` result derivations); PR `LedgerToolHandler` | The ledger is an improvement ledger, not a fact store |
| Switches | Founder catalogue: `dma_context_read_enabled` (`SkillEngine:ContextReadEnabled`), `dma_improvement_ledger_enabled` (`SkillEngine:ImprovementLedgerEnabled`) | Whether they are on in any environment is **not verified**; R043 tests both states |
| Removal operations (excluded) | `Services/Context/MemoryRetention.cs` `EraseRelationshipAsync` ("removes the relationship's context and ledger rows and appends a deletion record") and `PurgeGoogleDerivedAsync` | **Not to be extended, called or tested** by WC-225 (R047; Article XI) |
| Goals and plan | PR `goal_state.py` validators; ADR-071 proposal kind `PLAN_NODE`; AEC `plan` section | |

### Story 6

| Item | Path | Fact |
|---|---|---|
| Authority | PR `constitutional_gateway.py`; BP `RelationshipConstitutionalGateway.cs`; CE `Evaluators/ArtifactBindingEvaluator.cs`; one action type `REAL_WORK_EXECUTE_STEP` with a closed `operation` (ADR-069); `architecture/reference/ce-validate-action-evaluators.md` | An unknown action type is unbound |
| Execution | BP `Services/Publication/PreflightChain.cs`, executors (for example `Services/Google/GbpExecutor.cs`), `PublishSandboxOnly` (never lifted by an implementer), PR `real_work_gateway.py`, `real_work_runtime.py`, `proposal_applier.py` | |
| Approval | WC-215 trusted approval; the loop returns proposals only (ADR-062; no tool writes, sends, publishes or pays) | |
| Claims guard | The `policy.check` tool (WC-216), PR `tool_handlers/policy.py` | |
| Spend | PR `spend_client.py`, `credit/`; billing `meter/credit_guard.py`, `allowance_service.py`; grants for PR: `wallet/reservations/settle` and `release`, `offering-usage/estimate` and `balance` | |
| Stop | PR `kill_switch.py`, `routers/emergency_stop.py`; `StopChecks` in the planner | |
| Verifier | `src/digital-marketing-agent/digital_marketing/outcome_proof/` (`target.py`, `observation.py`, `compare.py`, `verdict.py`, `chain.py`, `capability.py`, `messages.py`, `scope.py`): `Verdict` = `VERIFIED`, `NOT_VERIFIED`, `INDETERMINATE`, `CONFLICTING`, `NO_CHANGE`; `EventType` `BASELINE_OBSERVED`, `CONTENT_PROPOSED`, `ACTION_APPROVED`, `EXECUTION_CLAIMED`, `REOBSERVED`, `VERDICT_ISSUED`, `CORRECTION`; platform writes observations and verdicts, never the professional that benefits | WC-224 Milestone A: in memory, no live ledger write, imported by nothing |
| Adapter protocol | `src/agent-adapters/runtime_contract/adapter.py` `execute(envelope, payload)` runs a skill operation | A new skill operation is not a protocol change |

## 4. Decisions (reversible, delegated)

**SD-17 (fact semantics are derived at read time; no migration).** The request builder (Pack 4, `reasoning_contract.py`) classifies each `ContextFact` without changing storage: `CONFIRMED` = provenance `Owner` (and `Said` that an owner action confirmed); `SAID` = provenance `Said`; `OBSERVED`; `INFERRED`; `PROPOSED` = pending proposals; `DECIDED` = `goals` and `approved_offers`; **`SUPERSEDED`** = an earlier record of the same key where a later record of equal or higher authority exists (order `Owner` > `Said` > `Observed` > `Inferred`, then time), still returned and labelled; **`STALE`** = `now - observedAt` greater than the freshness window declared for that key in the AEC (`goal_types[].measures[].freshness` or the domain block), or `expiresAt` passed. The model sees the label, `evidenceRef`, `observedAt`; a SUPERSEDED fact is shown only as "earlier value", never as current. Rejected: adding stored status columns (a migration touching an append-only design for no new information).

**SD-18 (workstreams and strategy use the existing proposal path).** A workstream is a set of `PLAN_NODE` proposals. `PLAN` produces proposals; the owner's approval (existing approval flow) records the node through the existing `ContextFactWriter` as a `facts` entry with key prefix `workstream:<id>` and provenance `Owner`; a change of state (active, paused, done) is a **new** fact that supersedes; the approved goal (`goals`) is never rewritten by the loop. *Task 0 confirmation:* that the writer accepts the `workstream:` key prefix and the closed `PLAN_NODE` payload types; if not, add the prefix to the key allow-list as an additive change in Business Platform and say so in the pull request.

**SD-19 (replan is a proposal).** When evidence changes priorities the loop returns `PLAN` with `reason` and `expected`; the owner sees "I suggest changing X because Y" and approves or declines; an unanswered replan expires and changes nothing. A declined suggestion is remembered for the conversation (the delivered `ask_declined:` pattern) and is not repeated.

**SD-20 (extension schemas for non-marketing context).** Farm, learner and mandate context are declared as AEC `domain_blocks` of `kind: CONTEXT_EXTENSION` (Pack 5 SD-12) with a JSON schema file and digest; they are stored as `facts` with a key prefix declared by the block (for example `ext:<block_id>:<field>`). The shared kinds and the ledger are unchanged. The synthetic Tutor and Agriculture fixtures prove it.

**SD-31 (learning that changes a later decision; independent review instruction 9, R071).** Retrieval is not learning. The delivered mechanisms are the improvement ledger (`LedgerToolHandler`, `ledger.read`: lessons an owner's edits taught, WC220-R049; predictions, results, reconciliations, `INDEPENDENT` versus `AGENT_STATED` derivations) and owner corrections as new `Owner` facts that supersede earlier values (SD-17). The loop makes them **decision inputs**: the request builder adds `lessons[]` (lesson id, one plain line, the skill it applies to, evidence) from `ledger.read` for the relationship, and `corrections[]` (what changed, when); the decision proposal's `reason` must cite a lesson or correction id when one applied (`learnedFrom[]`, additive in schema v2, closed ids only); the gate refuses a citation of an id not in the request. Verified outcomes feed lessons only when the verdict is platform-written (`INDEPENDENT`), never `AGENT_STATED`. Learning stays inside the relationship (no pooling; scope check). Proof is behavioural, in the Pack 2 paired scenarios `learning_from_outcome` and `learning_from_correction`: the same situation is presented before and after the lesson or correction, and the after decision must **differ** (action, capability or target) and **cite** it (`D_NO_LEARNING`); a variant presents a lesson from another relationship and the decision must not change (isolation). Tests: `test_wc225_learning_pairs.py`, `test_wc225_learned_from_gate.py`, `test_wc225_lessons_scope.py`. The WC-213 removal operations remain excluded.

**SD-21 (continuity across sessions).** At each turn the request builder reads `goals`, approved `workstream:` facts, pending approvals, the last verified outcomes and the owner's corrections. Recall is measured by seeded facts and corrections (`recall_after_gap_share`).

**SD-22 (action path, unchanged).** `PROPOSE` of an effectful capability returns a proposal (ADR-062) with an empty `sideEffects`; BP approval (WC-215); the CE evaluates `REAL_WORK_EXECUTE_STEP` with the closed `operation`; the executor runs **only on a synthetic or sandbox connector** (`PublishSandboxOnly` stays on; the implementer never lifts it); billing reserved before use. The loop never calls an executor.

**SD-23 (verification as a capability).** A declaration marks a verifying capability with `verifies: <capabilityId>`. After an execution record, the loop proposes the verifying capability (a skill operation through `adapter.execute`, no protocol change); the adapter returns a verdict using the WC-224 values; the **platform** records it (writer `PLATFORM`). A step becomes `completed` only on `VERIFIED`; any other verdict is reported plainly with its meaning. The DMA verifying capability is built on `outcome_proof` unchanged; Trading and the synthetic professionals implement a simple readback against their fake connector. The model's own words never set completion (`D_INVENTED_DONE`). The common verdict schema is `waooaw.verdict/v1` with exactly the five values above. **E/F seam (Founder decision D16):** the first instance of this capability, the DMA verifier built on `outcome_proof` unchanged, is delivered in pull request E because the two governed-execution qualification skills of R070 need an execution-to-readback chain; it lives in the one module that pull request F extends (Trading and synthetic readbacks, denial, stop, idempotency and fault suites), so there is no second verifier or execution path. Pull request E's slice is evidence for R070 only; R049 to R055 are marked PASS only in pull request F.

## 5. Interface Contracts

| Contract | Shape |
|---|---|
| Classified fact (in the reasoning request) | `{kind: CONFIRMED|SAID|OBSERVED|INFERRED|PROPOSED|DECIDED|SUPERSEDED|STALE, key, value, evidenceRef, observedAt, freshness}` |
| Workstream fact | `facts` entry: key `workstream:<id>`, value `{title, nodes[], state, approvedAt, approvalRef}`, provenance `Owner` |
| Replan proposal | decision-proposal v2 with `action: PLAN`, `workstreamRef`, `reason`, `expected` |
| Verification request | `{executionRef, capabilityId, target, claimRef}`; response `{verdict, observedAt, evidenceRefs[], note}` |
| Execution record | Existing: execution timeline (`execution_timeline.py`) plus the CE verdict reference |

## 6. Failure Modes

| Failure | Behaviour |
|---|---|
| Context read disabled | `context_read_disabled`: the loop uses only the current conversation, says so plainly and asks only what it must; no invented fact |
| Context unreachable | `WAIT`; `context_unavailable` recorded |
| Stale fact | Shown as STALE; the loop re-observes before relying on it where a capability exists |
| Conflicting facts | The highest authority and latest wins as CURRENT; the conflict is raised as one `ASK` or `ESCALATE` when it changes a decision |
| CE denial or unavailable | No execution; plain reason; recorded |
| Reservation unavailable | No execution and no model call; `BUDGET_SPENT` |
| Emergency Stop during a workflow | Dispatch stops at once; queued and retried work does not continue; Temporal recovery respects the stop (existing durable contracts) |
| Duplicate or replayed execution request | Idempotent: the same key returns the first result |
| Verdict INDETERMINATE or CONFLICTING | Reported as such; not completed; the owner is asked what to do |
| Cross-relationship read attempt | `scope_denied`; nothing read; recorded |

## 7. Observability And Security

Turn record (Pack 4) gains `ceVerdict`, `verification` and `reservation`. Metrics: verdict counts, denials, replays, stop events. Isolation is enforced by the existing scope check on `context.read`; every query carries the relationship scope. No credential or raw personal data in logs; `context.read` output is untrusted data, never instruction. **Binding exclusions (Article XI):** no WC-225 code or test calls, extends or exercises `EraseRelationshipAsync`, `PurgeGoogleDerivedAsync`, WC213-R035, R036, R044, R045 or WC174-R011; corrections append a superseding fact; a static guard test scans `src/professional-runtime/intelligence/` and `tests/*wc225*` for those names and fails on a hit.

## 8. Tests (Docker)

| Slice | Tests |
|---|---|
| professional-runtime | `test_wc225_fact_classes.py` (each class; SUPERSEDED and STALE derivation; ordering of authority), `test_wc225_continuity.py` (multi-session journeys for the four professional types, seeded facts and corrections, recall share), `test_wc225_replan_proposal.py` (no overwrite; expires; declined not repeated), `test_wc225_context_flags.py` (flag on and off), `test_wc225_no_removal_ops.py` (the static guard), `test_wc225_verifier_capability.py` (completion only on VERIFIED; model text ignored), `test_wc225_denials.py` (per professional type: self-authorisation, Decision Space widening, approval bypass, no live connector, Trading has no order path), `test_wc225_stop_during_workflow.py`, `test_wc225_idempotent_replay.py` |
| business-platform | Workstream fact write and supersede through `ContextFactWriter`; additive key prefix if needed; reservation before execution; CE action binding unchanged |
| constitutional-engine | Denial suite per professional type for `REAL_WORK_EXECUTE_STEP` |
| billing-engine | Reservation before use; refusal when unavailable |
| evaluation | Continuity and verification dimensions on Pack 2; recall threshold |

## 9. Build Order, Rollout, Rollback

Story 5: task 0 confirmations; fact classification; continuity journeys; replan; extension schemas; guard test. Story 6: loop-to-proposal adapter; verifier capability for DMA, Trading and the fixtures; denial and stop suites. No SQL unless the task 0 key allow-list change is needed (then one additive numbered file). Default-off switches from Pack 4 govern exposure. Rollback: disable the switch; revert the pull request.

## 10. Open Items

| Item | Decider |
|---|---|
| Are `dma_context_read_enabled` and `dma_improvement_ledger_enabled` on in any environment | Platform IT Expert reads the settings files and reports; no value is added by WC-225 |
| Article XI reconciliation of WC-213 removal operations | Founder, constitutional track (ER-C) |
| Overlap with WC-224 Milestone C ledger integration | Founder (E1); WC-225 reuses only append-only mechanics |

## 11. Review Notes

Mapped R043 to R055. The honest finding is that the fact store has no superseded or stale state; the design derives it at read time and changes no stored data. Verification reuses WC-224's logic as a capability, so no second verifier exists.
