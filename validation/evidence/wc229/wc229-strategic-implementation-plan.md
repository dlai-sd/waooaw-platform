# WC-229, WC-230 and WC-231 strategic implementation plan (EM-1)

Author: Platform IT Expert. Status: **plan authored before productive code**. Implementation is under the Founder's conditional authorisation (`tests/WC-229-230-231-implementation-authorisation.md`), which activated when the Founder merged the preparation PR.

## 1. Authorisation activation and verified baseline

| Item | Value |
|---|---|
| Preparation PR | #768, merged 2026-12-27T11:20:32Z |
| Merge commit on main | `c9dc123400d2b7faf73650ec307ca53ad1cf27b4` (squash) |
| Reviewed head | `410bdaf8d23d3aad1803f51e26ad5606e0feb7ec` |
| Content equivalence | `git diff 410bdaf8d origin/main` is empty: main equals the reviewed head tree |
| Implementation branch | `ib/229/dma-professional-competency-implementation`, created from `origin/main`; the preparation branch is not built on |
| Authority used | The conditional authorisation, effective on the verified merge. It excludes Founder instruments, ADR acceptance, paid inference, vendors, counsel, live prices, real customer data, deployment, publication, admission and activation |
| Numbering | WC-230 and WC-231 were free on main at merge; the Founder merged the PR that carries them. Explicit numbering confirmation is treated as given by the merge and is recorded here for the Founder to correct if wrong |

## 2. What inspection of main found (reconciliation of contract text with code)

Four read-only inspections covered billing, the Business Platform ledger, DMA, runtime and AIR, and Web, CE and CI. They agree with the technical investigation (`wc229-technical-investigation-report.md`).

- **Billing.** Reserve, settle and release exist (`meter/allowance_service.py`), as do credit guard, reservation sweeper, measured trial costs, second-precision pro rata (`payment/prorata.py`) and credit-note hooks. Missing: allowance grant path, per-activity ceilings at reserve time, per-reservation cost events, pooled capacity, lots, pacing, and the lifecycle corrections (period-end default and wallet credit expiry are the current behaviour).
- **Learning ledger.** Lesson text is in `ledger_lessons`; no payload writer, selective erase, consent gate, chain, full-key matching or learning export exists. Whole-relationship erasure exists.
- **DMA and runtime.** Skill manifests, six DRAFT_NOT_REVIEWED expertise entries (not consulted), one employed capability, planner, goal ladder, ask ledger, engagement policy, learning and reasoning contracts, media router and a single image vendor exist.
- **Web, CE, CI.** Owner pages for hire, relationships, alerts, billing and the evaluation harness exist; CE has `REAL_WORK_EXECUTE_STEP` and `RecordErasure`.

**Contract points corrected by inspection (recorded, not silently changed):**
1. WC-231 says the append-only guard is unchanged for runtime roles; the existing trigger refuses every UPDATE. The narrow migration function is therefore a new, role-restricted exception, as the contract already specifies; no runtime role gains UPDATE.
2. WC-231 says "no new service or store" while S01 and S03 need a payload writer and a per-payload eraser. They are added inside the existing Business Platform and the existing `payload_store` schema (a writer and an eraser, not a new store).
3. No restricted migration role exists; a dedicated migration role will be introduced with the migration, not reuse `business_app`.
4. `learning.py` and `reasoning_contract.py` live under `src/professional-runtime/intelligence/`.

No contradiction was found that needs a Founder decision.

## 3. Reconciled workstreams, foundations and waves

The preliminary WS-1 to WS-10, WS-X and SF-1 to SF-6 stand; inspection changed their contents as follows.

| Workstream | Content on actual code | Consolidation |
|---|---|---|
| WS-2 Billing, capacity, cost | P6.8 spike, then P6.1, P6.7, P6.11, P1.4, P6.2 in `src/billing-engine/meter`, `wallet`, `trial`, `config.py` | One cost-event and exposure model serves P6.1, P6.7, P6.11 and WC230-S05/S07; built once (SF-1) |
| WS-3 Employment lifecycle | WC-230 S01 to S10 in `payment/lifecycle*.py`, `prorata.py`, `invoicing/hooks.py`; P6.6 consumes it | One migration and one fenced rollback for the lifecycle |
| WS-4 Learning, memory, consent | WC-231 S01 to S12 plus P4.1 to P4.7, P1.2 in BP ledger services and `infrastructure/postgres/init` | One ordered migration series `99zzzzzzzz-wc231-NN`; shared payload, consent epoch and erasure-event foundation (SF-3) |
| WS-5, WS-9 Planning and professional assets | Planner, capability inventory, composition, expertise infrastructure, shared packs, archetypes, appendices | Expertise infrastructure (lifecycle, applicability, precedence, freshness, refusal) built once for all assets |
| WS-6, WS-7, WS-8 | Creative, media, claims, approval, publication, campaign lifecycle | Format rules and the approval pin are shared; no CE change |
| WS-10 | Qualification harness extension | Deterministic gates only until separately authorised |

**Dependency layers** come from the machine-checked graph (`wc229-cross-contract-dependency-graph.md`). In the traceability register the column `dependency_layer` gives each item's layer; items in a layer are independent and run in parallel.

**Waves.** Wave 0: P6.8 synthetic spike (Docker, schema copy, no live data, no paid call) in parallel with read-only WS-1 work and the WC-231 migration design. Wave 1: shared foundations built once (SF-1 cost and exposure, SF-3 payload, consent epoch and erasure events, SF-4 lifecycle state, SF-2 metric identity, SF-5 vocabulary). Wave 2: WS-2 production, WS-3, WS-4, WS-5 and WS-9 in parallel (different components). Wave 3: WS-6, WS-7, WS-8 and P6.6, P6.9. Wave 4: consolidated author review, then the T1 to T4 Docker programme, root-cause fixes, final regression.

## 4. Critical path, parallelism and blocked obligations

- **Critical path:** P6.8 spike, P6.1 and P6.7, P6.11, WC230-S05, WC230-S10, P6.6, P6.9; and WC231-S01/S02, S03/S04, S12, P4.6, P4.7. These two chains run in parallel.
- **Blocked scope (exact, not invented):** see the `blocked_by` column. Counsel-dependent operations (refund period beyond pro rata, credit-claim period, GST on refunds, the keep-to-period-end election, the old-rule remedy, consent wording) report BLOCKED while customer rights proceed. ADR-dependent increments wait for their own ADR acceptance (G-04-066, 068, 069, 074); stories waiting only for an unaccepted ADR are built behind a default-off flag where the ADR text is exact, and are not claimed accepted. Starter stays blocked and no price or quantity is activated. Paid inference, vendors, live publication, admission and activation stay with the Founder.
- **Decision requests prepared for the Founder (none blocks independent work):** ADR acceptance per ADR with the exact texts in `wc229-adr-amendment-texts-for-review.md`; the I-1, I-2, I-3 and I-4a instruments; counsel engagement; reviewer and evaluation authorisations.

## 5. EM-1a: the 42 pending obligations

Authored: every one of the 42 obligations now has an obligation-specific negative case, registered as `EM1-*` rows in `registers/csa-acceptance-traceability.csv` (426 rows) with status `BOUND_FAILURE_SPEC_AUTHORED` in `registers/atomic-obligation-register.csv` (155 BOUND, 42 spec authored, 14 governance evidence). The spec text is in `scripts/professional_evaluation/wc229_failure_specs.py`. These are specifications: no test exists or ran, and no obligation is claimed implemented or verified. Historical unbound (AC001 to AC013) and superseded (AC059 to AC062) cases stay excluded from executable coverage.

## 6. Test strategy and cost

T0 lightweight checks (syntax, ruff, mypy strict, schema and interface checks) during work; no routine per-story Docker cycles. Early Docker only for the authorised P6.8 spike (tests CT-C01 to CT-C09, synthetic schema copy). After the buildable scope is implemented and author-reviewed: T1 component suites (`pytest tests/billing-engine`, `pytest src/digital-marketing-agent/tests`, `dotnet test tests/business-platform.Tests`, web jest), T2 integration, T3 regression across WC-229, WC-230 and WC-231, T4 acceptance on synthetic fixtures; failures classified by root cause; consolidated fixes; affected suites rerun; final regression. T5 qualification only under separate authority. Cost: no paid call, vendor or counsel; Docker compute only. The existing known failure `test_wc220_understanding` offer-key case is recorded as pre-existing.

## 7. Risks

Disk is tight (about 4.6 GB free): image builds are batched and pruned between waves. The business-platform image build can run out of memory; the test-runner dotnet image is used for tests. Migrations touch RLS-forced tables: each is idempotent and tested twice. A ledger rule (append-only) constrains the migration function: it is the highest-risk item and is reviewed first. Consent and rollback safety invariants are fail-closed and are stop conditions if violated.

## 8. First executable work

1. Commit this plan and the traceability register (this commit).
2. Wave 0: P6.8 spike harness and WC-231 migration series; WC-230 lifecycle correction design against `payment/lifecycle.py`.
3. Report milestones in this session; push the implementation branch; prepare implementation PR(s) with coordinated regression evidence. No merge to main.

## 9. Traceability

`registers/strategic-plan-traceability.csv` maps all 69 stories and 77 requirements (69 stories plus 8 rules) to workstream, dependency layer, components, files, shared foundation, migration and rollback, acceptance cases, evidence path, blockers and closure owner. Regenerate with `scripts/professional_evaluation/wc229_strategic_plan.py --write`.

## 10. Engineering execution principles EM1 to EM10 (Founder, 2026-12-28)

Recorded once here so that every later session and every compaction recovers them from the controlling plan.

| ID | Principle |
|---|---|
| EM1 | Plan before implementation. Keep the coordinated sequence across WC-229, WC-230 and WC-231; specify outstanding failure cases before implementing the functionality they affect. |
| EM2 | Shared foundations first. Build reusable cross-core foundations and consume them across dependent stories; no duplicate implementations. |
| EM3 | Engineering efficiency. Optimise engineering time, Docker use, inference consumption and test execution without compromising correctness. |
| EM4 | Continuous traceability. Keep story-level status, acceptance bindings, evidence, dependencies and unresolved gaps current. |
| EM5 | Consolidated verification. Lightweight targeted checks while developing; component, integration, regression and acceptance testing consolidated at milestones, not full Docker suites after every story. |
| EM6 | Dependency-driven early testing. Run early Docker or database tests where a genuine technical dependency or material uncertainty requires them; a blocked dependency never stops unrelated authorised work. |
| EM7 | Consolidated defect resolution. Classify failures, resolve branch-introduced defects, rerun the affected tests, and distinguish pre-existing failures from regressions. |
| EM8 | Professional intelligence qualification. Deterministic platform correctness first; paid inference and external evaluation stay separately gated. |
| EM9 | Honest completion classification. Implemented, unit-verified, integration-verified, professionally qualified, admitted and activated are different states and are never conflated. |
| EM10 | Own the complete outcome. Continue autonomously across authorised stories, integrations and dependencies; working professional capabilities come before isolated modules, documentation or PR administration. |

Standing direction of the same date: pull request 769 stays a draft; no PR preparation, preflight, final author review or history rewriting during implementation; the PR is prepared once, against the final candidate.

## 11. Architectural clarification: the professional intelligence mesh (Founder, 2026-12-28)

Observe, Reason, Plan, Act, Measure and Learn are interconnected professional capabilities, not mandatory sequential stages. The target is an AI-native professional intelligence mesh: free-form, context-driven reasoning with governed execution. Deterministic governance (approval, consent, capacity, financial controls) stays mandatory; the architecture stays profession-neutral and LLM-agnostic; no parallel orchestration engine is introduced.

Assessment of the existing mesh against that requirement (2026-12-28, from the code):

| Requirement | Finding | Disposition |
|---|---|---|
| Dynamic discovery, selection and composition of capabilities from goals, context, evidence, expertise | MET. The model chooses among `eligibleCapabilities` (declared and passing the employed policy); `requires` is only a hard prerequisite; discovery, readiness and expertise selection are data-driven. | None. |
| Capabilities revisited, skipped, combined or invoked independently | MET. The planner steps freely within its step limits; replanning keeps completed work (`skill_planning`, `composition`). | None. |
| Conversations, scheduled observations, execution results, business events and learned evidence can each trigger reasoning | GAP (genuine). The planner's `Wake` already carries a kind, but the employed side constructs only `OWNER_TURN`; `EmployedLoopRuntime.run` requires owner words (`NO_OWNER_WORDS`); the proactive wake is a deterministic cycle and a nudge, not model reasoning. Foundation now added: closed trigger kinds, `employed_event_wake`, and an optional `trigger` (closed kind plus a platform record id) in the reasoning request. | PARTIAL. Open: an employed event entry that reuses `run` rather than a second engine; emitters that raise a wake from the observation result, execution result, business event and learned-evidence records; the reasoner layer text that tells the model what a trigger means (a layer revision, evaluation-gated, paid); the governed way the outcome reaches the owner (proposal for approval, or a platform notice under consent and mute, never a conversational reply). |
| Plans and assignments are products of professional judgement, not substitutes | REFRAMED. `assignments.v1.json` and `assignment_recovery` are now declared advisory (a lens for the recovery rule on steps the professional chose); a test fails if any planner, loop or intelligence module reads them. The capacity plan is governance over a plan the professional proposes. | Done. |
| Deterministic governance remains mandatory | MET. Approval-time and dispatch-time policy, consent checks, capacity and cost ceilings, the stop fence. | None. |
| Profession-neutral and LLM-agnostic | MET for the intelligence package: no module names a model provider (a test now guards it); profession content lives in DMA contracts and the shared engines take data. | Guarded by test. |
