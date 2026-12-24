# Professional Intelligence: Implementation Start Here (Specification Index, Build Order And Requests)

**After pull request E: the authoritative entry point is [professional-intelligence-closure-and-qualification.md](professional-intelligence-closure-and-qualification.md) (2026-12-24).** It holds the engineering closure register EC-01 to EC-12, the implementation stories, the Gate 2 configuration sequence, the qualification scenarios and the INTERIM simulation, the expenditure projection, the five gates and the handover. Where it differs from this index, it controls for the items it names.

**Authorised for pull requests B, A and C; pull request D is authorised now and E and F follow in order after their predecessors merge (ADR-073 and ADR-074 accepted by the Founder, 2026-12-22). The consolidated direction of 2026-12-22 is `professional-intelligence-ef-architectural-direction.md`. No deployment, live observation or real-world action is authorised.**

**Pull requests A, D, E and F: build from [professional-intelligence-implementation-handover.md](professional-intelligence-implementation-handover.md) (2026-12-22), which carries the verified corrections V1 to V8, the batch plan, requirement ownership and escalation boundaries.**

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/professional-intelligence-implementation-start-here.md` |
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-22, one pass requested by the Founder |
| Work Contract | `work-contracts/WC-225-common-professional-intelligence-engine.md`, ledger `work-contracts/WC-225-requirements.yaml` (72 requirements, R001 to R072; nine stories, 0 to 8, covered by seven build packs; see the review sections of the contract) |
| Reader | Platform IT Expert (INST-010), who owns implementation, Docker validation, regression testing, requirement evidence and pull request readiness |
| Prohibited | Anything outside the gates in section 3 and the Founder decisions D3 to D10 in the contract; every `src/` file keeps its C-059 header |
| Read first | `architecture/reference/ENGINEERING-MAP.md`, `constitution/PROJECT_STATE.md`, `architecture/reference/implementation-working-patterns.md`, the contract, then the pack you are building. Find code with `scripts/run_engineering_map.sh --find <term>` |

## 2. The Package

Seven build packs and this index. Each pack has: purpose, requirements traced, what exists today (verified paths), decisions, interface contracts, failure modes, observability, security, tests, build order and rollback, open items, review notes.

| Pack | File | Stories | Requirements | Pull request |
|---|---|---|---|---|
| 1 Records and process control | `professional-intelligence-1-records-and-process-control-build-pack.md` | 0 | R001 to R010 | **B** (process control, merged first) then **A** (records) |
| 2 Evaluation and baselines | `professional-intelligence-2-evaluation-and-baselines-build-pack.md` | 1 | R011 to R016 | **C** |
| 3 Quality thresholds and Founder screen | `professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md` | 2 | R017 to R024 | **C** |
| 4 Reasoning contract and loop | `professional-intelligence-4-reasoning-contract-and-loop-build-pack.md` | 3 | R025 to R034, R069 | **D** |
| 5 Expertise, skills and export | `professional-intelligence-5-expertise-skills-and-export-build-pack.md` | 4 | R035 to R042, R070, R072 (R039 firm) | **E** |
| 6 Context, execution, verification | `professional-intelligence-6-context-execution-and-verification-build-pack.md` | 5, 6 | R043 to R055, R071 | **E** (Story 5), **F** (Story 6) |
| 7 Isolation, qualification, release | `professional-intelligence-7-isolation-qualification-and-release-build-pack.md` | 7, 8 | R056 to R068 | **F** |

## 3. Gates (what you may and may not start; updated for the Founder's decisions of 2026-12-22)

| Pull request | May start when | Blocked by |
|---|---|---|
| B | **Now** (Founder D3), after the entry checks of section 4c | nothing else |
| A | B merged | nothing else |
| C | **Now** (Founder D3), after the entry checks; the real-provider run waits for the second credential | A is not required; the second provider credential is arranged by the Founder (D5) |
| D | E1 approved (D4); ADR-074 **accepted (Founder, 2026-12-22)**; C merged (it supplies the C-D measurement) | nothing else; the entry checks of section 4c apply |
| E | D merged; ADR-073 **accepted (Founder, 2026-12-22)** | nothing blocks deterministic work; only R070's live two-provider row needs the Founder's credential (D12) and stays BLOCKED, never deferred, until it is used; M3 does not close without it unless the Founder defers it in writing |
| F | E merged | The credential for full two-provider final qualification (R066); any deployment is the Founder's act. F starts only after E merges and is never developed stacked on E |

## 4. Founder Decisions (status after the Founder's confirmation of 2026-12-22)

| # | Decision | Status |
|---|---|---|
| E1 | Stories 3 to 8 before WC-224 Milestones B and C, synthetic only, reusing `outcome_proof` | **Approved** (D4) |
| E2 | Loop decision record | **Accepted** (Founder, 2026-12-22; ADR-074) |
| E3 | Second provider and evaluation budget | **Approved**: INR 5,000 cumulative, unchanged (D13); the Founder arranges the credential before the live-provider qualification and deterministic work is not blocked (D12). Staged spend plan: direction record, section 5 |
| E4 | Domain reviewers | **Retained as candidate**: `CANDIDATE - NOT EXPERT VALIDATED` and the activation restrictions stay (D6) |
| E5 | `ROADMAP.md` corrections | Open: after the Story 0 audit |
| E6 | Skill export decision record | **Accepted** (Founder, 2026-12-22; ADR-073) |
| D-20 | WC-224 Milestone B authority | **Confirmed by the Founder** with the quoted words; limited to the observer, driver and Docker tests on synthetic pages; no deployment, no live observation (D9). Story 0 records it in WC-224 as an additive entry |
| Refusal threshold | `guard_over_refusal_max`, legitimate-text cases, entry checks | **Approved** (D10) |

## 4a. The Design Decisions Made By This Office (all reversible; each is in its pack)

| Id | Decision | Pack |
|---|---|---|
| SD-1 | An `Evidence status` row is read by the state generator (process-control change, pull request B) | 1 |
| SD-2 | No validator enum change; failures recorded as BLOCKED or PLANNED with a `note` | 1 |
| SD-3 | Extend, do not fork, `scripts/visitor_simulation` for evaluation | 2 |
| SD-4 | Threshold tables are separate from the switch tables; the Founder gate, step-up and pattern are reused | 3 |
| SD-5 | Snapshot provenance: hash-chained audit, replayed by the harness, chain head anchored in committed evidence, Founder-authenticated export; a signature is a reserved optional upgrade that needs a Founder-authorised key | 3 |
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
| SD-16 | Portability proof on the six-skill qualification set (simple, observation-dependent, composed, multi-step execution) on two providers, each with a valid, loadable export | 5 |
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
| SD-29 | The owner-facing text gate is layered: deterministic phrases and policy, plus a restrictive-only semantic classifier that fails closed; seed and held-out multilingual adversarial sets | 4 |
| SD-30 | A skill maturity inventory of all 41 skills on five levels; the six qualification skills must be instruction-complete and executable before E closes | 5 |
| SD-31 | Learning is proved by paired scenarios in which a lesson or correction changes a later, cited decision | 6 |

## 4c. Implementation Entry Checks (approved, D10; run before pull request B starts, record in its body)

The independent reviewer did not inspect the revised package; these checks replace another consultation cycle. Stop and report a failure to the Chief Solution Architect.

| # | Check | How |
|---|---|---|
| 1 | The branch tip and the package are what was reviewed | `git log` shows `docs(wc): resolve the independent review findings ...` and later commits; `git status` clean except unrelated untracked files |
| 2 | The ledger is bound to the contract and complete | `docker compose --profile test-python run --rm test-runner-python python scripts/validate_requirement_ledger.py --ledger work-contracts/WC-225-requirements.yaml --contract work-contracts/WC-225-common-professional-intelligence-engine.md` passes with 72 requirements |
| 3 | Every requirement is in one story and one pack | The partition check in the contract's review section reproduces (72, none missing, none extra) |
| 4 | The branch is current | `origin/main` is an ancestor of the implementation branch (cut `ib/225/b-...` from fresh `origin/main`); `validation/process-control.yaml` digests match the working tree |
| 5 | Authority matches | The contract Record Control and decisions D3 to D10 cover the pull request being started; anything outside stays Founder-reserved |
| 6 | Task 0 groups for the pull request are reported | Section 5, in the pull request body |
| 7 | Docker runners exist | `docker images` lists `waooaw-platform-test-runner-python:local` and the .NET and web runners; the disk check of `implementation-working-patterns.md` passes |
| 8 | The budget is tracked | A cumulative evaluation spend record exists (starts at zero) and the INR 5,000 cap is wired into `RunBudget` before any real-provider run |

## 4b. Four Delivery Checkpoints (adopted from the independent review)

Each checkpoint needs **working software and measured intelligence improvement on the same customers, model and inputs**; infrastructure alone is not evidence of success.

| # | Checkpoint | Pull requests | Working software | Measured proof |
|---|---|---|---|---|
| 1 | Establish the truth | B, A, C | Reconciled records; the evaluation harness; the Founder thresholds screen with replayable provenance | Baselines A and B for the four professionals, Mulund sets included: precisely how good or bad WAOOAW is today |
| 2 | Make the professional think | D | The employed loop behind a default-off switch, the text gate, the turn record | C-D against A and B: same customer, same model, better judgement and fewer guarantees and unsupported claims (INTERIM) |
| 3 | Make the professional knowledgeable | E | Declarations, discovery, composition, context and learning, the six qualification skills with real instructions, the generated export | C-E against C-D: relevant expertise applied, continuity across sessions and providers, decisions changed by lessons and corrections (INTERIM); portability on two providers (needs E3, E6) |
| 4 | Make the professional dependable | F | Governed execution, independent verification, full version binding, upgrade and rollback, operator trace, the matrix gate and qualification | C-F, the complete implementation with a FULL binding, is the final qualification; core, expertise and customer activation are reported separately |

## 5. Task 0 Confirmations (five groups, fourteen read-only checks; reconciled after independent review IR-09)

Task 0 is a **formal first step of each affected pull request**: the Platform IT Expert records, in the pull request body, each check as `TRUE` or `FALSE` with the file or command that shows it. **No implementation of the work a group blocks starts until that group's report is complete.** A `FALSE` stops that work and returns it to the Chief Solution Architect (no invented route, grant or schema).

| Group | Pack | Checks | Blocks |
|---|---|---|---|
| 1 | 4 | (a) the dispatch envelope can carry `reasoningReservation` additively; (b) `TrialModelPassService.MintAsync` can verify a wallet-account reservation BP holds; (c) AIR `verify` accepts the generalised pass; (d) `trial_tools.KNOWN_MODES` lists the employed operating modes | pull request D |
| 2 | 5 | (a) the AEC schema in `agent-experience-workbench.openapi.yaml` and the admission validator accept the additive fields after a version bump; (b) `test_wc174_two_image_conformance.py` copy lists cover every new DMA file | the manifest and export work in E |
| 3 | 6 | (a) `ContextFactWriter` accepts the `workstream:` prefix; (b) it accepts the `PLAN_NODE` payload types; (c) the state of the two context switches in each settings file; (d) the DMA experience manifest declares a `freshness` per measure (else add it additively) | the Story 5 work in E |
| 4 | 7 | (a) `admission_content_digest` covers the AEC, tool registry and domain blocks; (b) the validation catalogue accepts a component with no service image (else use the `quality-scripts` fallback) | the binding and catalogue work in F |
| 5 | 2, 7 | (a) how `tests/visitor_simulation` is (not) run in CI (finding F-CSA-1); (b) where a new named gate is registered | the gate wiring in C and F |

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
