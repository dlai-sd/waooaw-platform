# Professional Intelligence: Implementation Start Here (Specification Index, Build Order And Requests)

**DRAFT FOR FOUNDER APPROVAL. NOT APPROVED. Documentation only. No implementation is authorised.**

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/professional-intelligence-implementation-start-here.md` |
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-22, one pass requested by the Founder |
| Work Contract | `work-contracts/WC-225-common-professional-intelligence-engine.md`, ledger `work-contracts/WC-225-requirements.yaml` (70 requirements, see the review section of the contract) |
| Reader | Platform IT Expert (INST-010), only after the Founder authorises implementation in the current conversation |
| Prohibited until then | Any file under `src/`, `web/`, `tests/`, `infrastructure/` or `scripts/` for this contract (C-059; Stop Conditions) |
| Read first | `architecture/reference/ENGINEERING-MAP.md`, `constitution/PROJECT_STATE.md`, `architecture/reference/implementation-working-patterns.md`, the contract, then the pack you are building. Find code with `scripts/run_engineering_map.sh --find <term>` |

## 2. The Package

Seven build packs and this index. Each pack has: purpose, requirements traced, what exists today (verified paths), decisions, interface contracts, failure modes, observability, security, tests, build order and rollback, open items, review notes.

| Pack | File | Stories | Requirements | Pull request |
|---|---|---|---|---|
| 1 Records and process control | `professional-intelligence-1-records-and-process-control-build-pack.md` | 0 | R001 to R010 | **B** (process control, merged first) then **A** (records) |
| 2 Evaluation and baselines | `professional-intelligence-2-evaluation-and-baselines-build-pack.md` | 1 | R011 to R016 | **C** |
| 3 Quality thresholds and Founder screen | `professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md` | 2 | R017 to R024 | **C** |
| 4 Reasoning contract and loop | `professional-intelligence-4-reasoning-contract-and-loop-build-pack.md` | 3 | R025 to R034, R069 | **D** |
| 5 Expertise, skills and export | `professional-intelligence-5-expertise-skills-and-export-build-pack.md` | 4 | R035 to R042, R070 (R039 firm) | **E** |
| 6 Context, execution, verification | `professional-intelligence-6-context-execution-and-verification-build-pack.md` | 5, 6 | R043 to R055 | **E** (Story 5), **F** (Story 6) |
| 7 Isolation, qualification, release | `professional-intelligence-7-isolation-qualification-and-release-build-pack.md` | 7, 8 | R056 to R068 | **F** |

## 3. Gates (what you may and may not start)

| Pull request | May start when | Blocked by |
|---|---|---|
| B | The Founder authorises implementation | nothing else |
| A | B merged | nothing else |
| C | The Founder authorises implementation | A is not required; a real-provider run needs E3 |
| D | E1 and E2 decided | **ER-A** (loop decision record) not yet written and not accepted |
| E | D merged; R039 and R070 need **E6** | ER-B (Skill Packet export decision record, ADR-073 proposal) |
| F | E merged | E3 for the second provider; any deployment is the Founder's act |

## 4. Founder Decisions Still Open (design is written to the recommended default)

| # | Decision | Recommended default | Effect if different |
|---|---|---|---|
| E1 | May Stories 3 to 8 start before WC-224 Milestones B and C | Yes, synthetic only, reusing `outcome_proof` | D, E, F wait |
| E2 | Accept the loop decision record (ER-A) | Accept | D waits |
| E3 | Second provider and a capped evaluation budget | INR 5,000 first cycle | R066 and R070 parity cannot complete |
| E4 | Independent domain reviewers | Keep `CANDIDATE - NOT EXPERT VALIDATED` | No expert-validated label |
| E5 | `ROADMAP.md` corrections | After the Story 0 audit | None to engineering |
| E6 | Accept the Skill Packet export decision record (ER-B, ADR-073) so R039 and R070 can be built | Accept | **M3 does not close** unless the Founder defers R039 and R070 in writing |
| D-20 | Confirm or deny, with words and time, that a synthetic-only WC-224 Milestone B build was authorised | Founder's one sentence | WC-225 does not depend on it (see the companion file) |

## 4a. The Design Decisions Made By This Office (all reversible; each is in its pack)

| Id | Decision | Pack |
|---|---|---|
| SD-1 | An `Evidence status` row is read by the state generator (process-control change, pull request B) | 1 |
| SD-2 | No validator enum change; failures recorded as BLOCKED or PLANNED with a `note` | 1 |
| SD-3 | Extend, do not fork, `scripts/visitor_simulation` for evaluation | 2 |
| SD-4 | Threshold tables are separate from the switch tables; the Founder gate, step-up and pattern are reused | 3 |
| SD-5 | Digest-bound snapshot, not signed, in v1 | 3 |
| SD-6 | The harness never calls Business Platform; the Founder exports the snapshot | 3 |
| SD-7 | No new route or grant: the turn reservation travels in the dispatch envelope; the existing mint operation is generalised | 4 |
| SD-8 | `EngagementPolicy` port replaces three Trial-coupled places in `TurnPlanner` and adds the owner-facing text gate (guarantee, claim, personal data, scope) with a plain refusal line | 4 |
| SD-9 | Proposal schema v2 (additive): `reason`, `expected`, `uncertainty`, `evidenceRefs`, `escalateTo`; actions plus ESCALATE and PLAN | 4 |
| SD-10 | New package `src/professional-runtime/intelligence/`; no planner code copied | 4 |
| SD-11 | The model sees minimised, typed facts through the scrubbed `SKILL_COMPLETION` kind | 4 |
| SD-12 | Declarations extend the AEC and the skill blocks; no second contract family | 5 |
| SD-13 | Discovery from the planner declaration, admitted version, kill switch and `requires` | 5 |
| SD-14 | Trading gets a declaration; Tutor and Agriculture are synthetic fixtures | 5 |
| SD-15 | A deterministic Agent Skills exporter with a committed digest index and a drift test | 5 |
| SD-16 | Portability proof: one skill through two providers plus a valid export | 5 |
| SD-17 | Fact classes derived at read time; no migration | 6 |
| SD-18 | Workstreams are `PLAN_NODE` proposals approved into `facts` with a `workstream:` prefix | 6 |
| SD-19 | A replan is a proposal | 6 |
| SD-20 | Non-marketing context declared as AEC context-extension blocks | 6 |
| SD-21 | Continuity read at every turn | 6 |
| SD-22 | The action path is unchanged: proposals, approval, CE, sandbox executor | 6 |
| SD-23 | Verification is a capability returning the WC-224 verdict values; the platform records it | 6 |
| SD-24 | A version-binding record and a pins table for elements not in the admission | 7 |
| SD-25 | An authorised, reversible upgrade act; the immutability trigger stays | 7 |
| SD-26 | A Founder-only operator trace route | 7 |
| SD-27 | The shared-change gate uses the validation catalogue `components` and `reverse_dependencies` | 7 |
| SD-28 | Blast-radius suites compare digest vectors | 7 |

## 5. Task 0 Confirmations (read-only; stop and return to the Chief Solution Architect if any is false)

1. (Pack 4) The dispatch envelope can carry `reasoningReservation` additively; `TrialModelPassService.MintAsync` can verify a wallet-account reservation BP holds; AIR `verify` accepts the generalised pass; `trial_tools.KNOWN_MODES` lists the employed operating modes.
2. (Pack 5) The AEC schema in `agent-experience-workbench.openapi.yaml` and the admission validator accept the additive fields after a version bump; `test_wc174_two_image_conformance.py` copy lists cover any new DMA file.
3. (Pack 6) `ContextFactWriter` accepts the `workstream:` prefix and the `PLAN_NODE` payload types; the two context switches' state in each settings file; the DMA experience manifest declares a `freshness` per measure (else add it additively, since fact staleness depends on it).
4. (Pack 7) `admission_content_digest` covers the AEC, tool registry and domain blocks; the validation catalogue accepts a component with no service image.
5. (Packs 2 and 7) How `tests/visitor_simulation` is (not) run in CI (finding F-CSA-1) and where a new named gate is registered.

## 6. Build Order Across The Packs

`B` (Pack 1: standard line, generator change, manifest refresh) then `A` (records) in parallel with `C` (Packs 2 and 3: harness, scenarios, thresholds screen, baselines A and B, calibration after the baseline). After E1 and E2: `D` (Pack 4: confirmations, policy port, schema v2, request builder, employed model port, loop, switches), then condition C of the baseline. Then `E` (Pack 5 declarations, discovery, composition, exporter, portability proof; Pack 6 Story 5), then `F` (Pack 6 Story 6; Pack 7 binding, upgrade, trace, isolation, faults, blast radius, catalogue gate, qualification, runbook). Within each pull request: tests first, all stories, one Docker pass, fix by requirement id, then the ledger.

## 7. Standing Rules (inherited)

Docker only; no host Python, `pip`, `pytest`, `ruff`; edit tools only for files; never edit ADRs, `ROADMAP.md`, Class 1 documents or the contract; never merge; do not watch CI; platform code names no professional; no new internal workload route or grant; every switch defaults off with no environment value; `PublishSandboxOnly` is never lifted; no credential in any professional, result or log; Founder decisions are quoted, open decisions are listed and never invented. Pull request rules: conventional lowercase subjects ending `(WC-225)`, bodies of 100 characters or fewer per line, the Copilot `Co-authored-by` trailer, the head-bound AI-Native line, no `--no-verify`.

## 8. Where The Mulund Scenarios Land

The Beauty Artist (Mulund West) and Dentist (Mulund East) are the first two DMA scenario sets (Pack 2 section 4.8), run as baselines A and B first and as condition C after Pack 4. They map to the `beauty_artist` and `dental_clinic` domain packs. Their regulated-advertising statements are `UNVERIFIED` until a reviewer is named (E4).

## 9. Stop Conditions For The Build

All contract Stop Conditions apply. Additionally stop and return here if: a task 0 confirmation is false; a design would need a new workload grant; the validation catalogue cannot take the new component and the fallback is not accepted; a pull request would need to edit a process-control source other than those named in Pack 1; the export would need provider names or an `allowed-tools` value; or a test would call a WC-213 removal operation.

## 10. Review Notes

The package was checked mechanically (every requirement in exactly one pack and one pull request; every reference resolves) and by tabletop against the Mulund scenarios; results are in the contract's Chief Solution Architect review section. This office also authored the Enterprise Architect's contract in the same session; an independent reviewer is available at the Founder's request.
