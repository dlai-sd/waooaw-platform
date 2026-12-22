# Professional Intelligence: Consolidated Implementation Handover To The Platform IT Expert (WC-225, Pull Requests D, E And F)

## 1. Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-22 |
| To | Platform IT Expert (Office 10, INST-010) |
| Work Contract | [WC-225](../../../work-contracts/WC-225-common-professional-intelligence-engine.md), ledger [WC-225-requirements.yaml](../../../work-contracts/WC-225-requirements.yaml). No new Work Contract is created |
| Verified against | `origin/main` `a1a50a10` (PR #751 merged; PR #750 merged as `894be0ad`), read after `git fetch` on 2026-12-22. Open pull requests: #752 only (WC-226, unrelated). No WC-225 pull request for A, D, E or F is open and no WC-225 branch beyond B and C exists |
| Authority | Founder instruction of 2026-12-22 to the Chief Solution Architect; accepted direction [professional-intelligence-ef-architectural-direction.md](professional-intelligence-ef-architectural-direction.md) (AD-1 to AD-10, D11 to D20); ADR-073 and ADR-074 accepted. Nothing here reopens them |
| Precedence | Contract, then the direction record, then **this handover** (it controls detail where it corrects a pack, section 3), then packs [4](professional-intelligence-4-reasoning-contract-and-loop-build-pack.md), [5](professional-intelligence-5-expertise-skills-and-export-build-pack.md), [6](professional-intelligence-6-context-execution-and-verification-build-pack.md), [7](professional-intelligence-7-isolation-qualification-and-release-build-pack.md), then the [start-here index](professional-intelligence-implementation-start-here.md) |
| Not authorised | Deployment, Production or UAT activation, live observation, real-world action, any spend beyond the cumulative INR 5,000, any new credential, any edit of an ADR, `ROADMAP.md`, Class 1 documents or the contract |

Read only: the start-here index, this handover, `constitution/PROJECT_STATE.md`, the engineering map, the contract, and the pack of the batch you are building.

## 2. Verified State And What Is Outstanding

| Pull request | State on main | Outstanding | Requirements |
|---|---|---|---|
| B | Merged (#748) | None | R001 to R010 evidence status mechanism only |
| C | Merged (#749): `scripts/professional_evaluation/`, thresholds service and screen, baseline command, `SpendLedger` (cap `CAP_PAISE = 500_000`) | R014, R018, R020, R021, R024 are `PLANNED` with `NOT_WITNESSED` notes. R014 and R024 need the live baseline A (Founder credential); R018 needs the per-event step-up record; R020 and R021 need F's qualification package | R011 to R013, R015 to R017, R019, R022, R023 are `PASS` |
| A | Not started | Records and reconciliation, including the generated "WC-225 delivered" lines (direction S-9) | R001 to R010 (still `PLANNED`) |
| **D** | **Not started.** `src/professional-runtime/intelligence/` does not exist | Everything in Pack 4 | R025 to R034, R069 (11) |
| **E** | Not started | Packs 5 and 6 (Story 5) | R035 to R048, R070 to R072 (17) |
| **F** | Not started | Pack 6 (Story 6) and Pack 7 | R049 to R068 (20) |

Nothing in D, E or F is duplicated by delivered code. The delivered pieces to build on, unchanged: `trial_planner.py` (1,142 lines), `planner_declaration.py`, `trial_ports.py`, `TrialModelPassService`, the WC-224 `digital_marketing/outcome_proof/` package, the `scripts/professional_evaluation/` harness and the thresholds screen.

## 3. Verification Findings And Resolutions (delegated authority; no accepted decision reopened)

The Chief Solution Architect re-read the code behind the packs. Eight findings; each is resolved here, and the packs are read with these corrections.

| # | Finding (evidence) | Resolution |
|---|---|---|
| V1 | **SD-18 cannot be built as written.** `ContextFactWriter.RecordAsync` refuses every provenance except `SAID` and `OBSERVED` (`observed_write_refused`); `OWNER` is derived at read time from an operation item that is confirmed or customer-owned (`ContextReadService.ProvenanceOf`). `PLAN_NODE` is an approved operation item (`ApprovalClasses.cs`, owner item, 72 hours) but no context kind returns it (`goals` returns only `Goal` items) | A workstream **is** the approved `PLAN_NODE` operation item. Add one additive closed context kind `workstreams` to `ContextKinds`, served from approved `PLAN_NODE` items (provenance `OWNER` through the existing `ProvenanceOf`), with the same scope check; add it to the Professional Runtime `ContextToolHandler` allow-list. A change of state is a new approved item that supersedes. No writer change, no `workstream:` fact, no migration. Task 0 group 3 (a) and (b) become: confirm the kind list is the only change needed |
| V2 | **Key pattern has no colon.** `KeyPattern` is `^[a-z][a-z0-9_.]{1,63}$`; `ext:<block>:<field>` (SD-20) would be refused | Context extension facts use dotted keys `ext.<block_id>.<field>` (at most 64 characters, written as `SAID` or `OBSERVED` by the platform writer). Block ids are declared so the key fits |
| V3 | **The mint already calls a proof interface.** `TrialModelPassService.MintAsync` verifies a reservation through `ITrialReservationProof.HeldPaiseAsync` and refuses `TRIAL_PASS_RESERVATION_UNPROVEN`; the pack wording "without a billing proof call" is stricter than the code | The 4 KiB rule limits Professional Runtime **grants**; this is a Business Platform call. Add an employed implementation of `ITrialReservationProof` for wallet-account reservations the Business Platform itself created at dispatch, selected by `engagementKind`. No new route and no new grant. If the employed proof would need a Professional Runtime grant, stop (Stop S1) |
| V4 | **Employed mode value.** `trial_tools.KNOWN_MODES = {TRIAL_ADVISORY, ACTIVE_BOUNDED}` | `EmployedEngagementPolicy.mode_reason` accepts `ACTIVE_BOUNDED` only. Task 0 check 1d is `TRUE` on this basis; record it |
| V5 | **`outcome_proof/capability.py` is not the verifying-capability seam.** It declares what an observation source can establish (`SourceCapability`). The Professional Runtime image has no DMA code and no `runtime_contract` | Seam placement is decided in section 4 |
| V6 | **Budget rules are not wired.** `budget.py` holds the cap and `SpendLedger`; there is no stage allocation, 120 percent stage halt, complete-identity cache, interim screening N or `cacheHit`; no committed spend ledger file exists. Entry check 8 is therefore incomplete | D batch D0 wires them (section 7) before any live call |
| V7 | **Turn-record schema churn.** Pack 4 writes an `ADMISSION_ONLY` binding in D and F "completes" it | D ships the **full eleven-element `binding` shape** of SD-24 with unavailable elements `null` and `bindingCompleteness: ADMISSION_ONLY`; F fills them and sets `FULL`. No schema version change between D and F. The same applies to `lessons[]`, `corrections[]`, `learnedFrom[]` and the verdict slot (empty-capable in D) |
| V8 | **Switches.** `dma_context_read_enabled` and `dma_improvement_ledger_enabled` default `false` in `feature-settings.tf`; whether any environment file sets them was not checked | R043 tests both states. The environment files are not edited. Report their state in the E pull request (open item, Platform IT Expert reads) |

## 4. The Single Verification Mechanism (R052, AD-6)

One mechanism, built on WC-224 `outcome_proof`, with no competing executor or verifier.

| Piece | Location | Rule |
|---|---|---|
| Common contract | `src/agent-adapters/runtime_contract/verification.py` (new, created in E): the `VerifyingCapability` Protocol, `VerificationRequest` `{executionRef, capabilityId, target, claimRef}`, `VerificationResult` `{verdict, observedAt, evidenceRefs[], note}`, and the `waooaw.verdict/v1` schema with exactly the five values | `runtime_contract` is already copied into the DMA image; it must not import the DMA package |
| DMA instance | `src/digital-marketing-agent/digital_marketing/outcome_proof/verifying.py` (new file) | Calls the existing `outcome_proof` functions and **edits none of** `verdict.py`, `chain.py`, `observation.py`, `compare.py`, `evidence.py`, `target.py`, `scope.py`. A test asserts the five `Verdict` values equal the contract's |
| Declaration | `verifies: <capabilityId>` in the planner declaration capability | A verifying capability is an ordinary skill operation through `adapter.execute`; no protocol change |
| Loop side | `src/professional-runtime/intelligence/verification_gate.py` (E) | Reads only the result; completion only on `VERIFIED`; model text never completes a step. The five verdict values are duplicated here with an equality test (the Professional Runtime image has no `runtime_contract`), the existing duplication pattern |
| Recording | Platform writer (`PLATFORM`) writes the verdict; the professional never does | Unchanged from WC-224 |
| F extensions | `src/agent-adapters/trading/verifier.py` (paper readback), synthetic fixture readbacks under `tests/fixtures/professional-intelligence/`, denial, stop, idempotency and fault suites | Same Protocol, same gate. No new store, executor, workflow or verdict value |
| Execution path | SD-22 unchanged: proposal, WC-215 approval, CE `REAL_WORK_EXECUTE_STEP`, sandbox executor, `PublishSandboxOnly` never lifted | The loop never calls an executor |

Accounting rule: E's use is evidence for R070 only; R049 to R055 pass only in F.

## 5. Consolidated Implementation Strategy

### 5.1 Sequence (fixed by AD-1) and economy

D, then E, then F: three independent pull requests, each cut from fresh `origin/main` after its predecessor merges, never stacked. That is the minimum the accepted direction allows. Savings come from inside each pull request: all stories of a pull request are analysed up front (section 6), related edits are made once, and Docker runs once per slice after each batch, not per story. Pull request A (records, R001 to R010) has no code dependency: **fold it into D as batch D0 if A edits no process-control source** (`validation/process-control.yaml` digests); if it does, it stays one separate record-only pull request. No other intermediate pull request, grooming pass or progress report is authorised.

### 5.2 Files touched by more than one pull request (design once, append only)

| File | D | E | F | Rule |
|---|---|---|---|---|
| `architecture/reference/ai-native/fitness-manifest.v1.yaml` | four `FIT-LOOP-*` | export, portability, no-authority | isolation, verification | Append `ACTIVE` rows with their test; never reorder |
| `src/digital-marketing-agent/contracts/planner-declaration.v1.json` | `schemaVersion 1.1`: `guards`, guard texts, actions subset | `verifies`, capability descriptions | none | Additive; platform code reads it as data |
| `src/professional-runtime/intelligence/turn_record.py` and `reasoning_contract.py` | create, full shape (V7) | fill facts, lessons, corrections | fill binding | One schema version `v1` throughout |
| `src/professional-runtime/intelligence/` package | create | add `discovery.py`, `composition.py`, `fact_classes.py`, `verification_gate.py` | add `binding.py`, `pause.py` | One package, no second loop |
| `FounderSwitchCatalogue.cs`, `scripts/goal006_deployment_inputs.py`, `feature-settings.tf` | `professional_loop_enabled` per type, default off | none | none (pause reuses the loop switch, R063) | UAT and Production files stay `{}` |
| `tests/contract/test_wc174_two_image_conformance.py` copy lists | confirm | add new DMA and `runtime_contract` files | add Trading verifier | Update with the file, not afterwards |
| `validation/engineering-validation.yaml` | none | none | `professional-evaluation` component (SD-27) | One edit; `quality-scripts` fallback if the catalogue contract refuses it |
| `work-contracts/WC-225-requirements.yaml` | update results | update results | update results | One ledger edit per pull request, after validation, then re-validate |

### 5.3 Batches and Docker passes

Each pull request runs: **task 0 (read-only)**, then batches. Within a batch, write tests first, implement all listed stories, run the pass once, fix by requirement id, rerun only the failed slice. Retained mandatory gates in every pull request: entry checks (index 4c), task 0 report in the body, C-059 headers, `ruff`/`csharpier` only on files the preflight names, secret scan, the `test_wc174_modes_and_boundaries.py` no-professional-named test, the no-new-grant registry test, ledger validator, `scripts/run_engineering_map.sh --write`, `scripts/run_platform_state_refresh.sh` before the first push, `scripts/prepare_pr_body.sh ... --update-pr N`, head-bound AI-Native and author-review lines, exact-head CI.

| PR | Batch | Contents | Docker passes (one each) |
|---|---|---|---|
| D | D0 | Task 0 groups 1 and 5; budget stages, complete-identity cache, interim N, committed spend ledger at zero (V6); (A records if folded) | `tests/professional_evaluation`; ledger validator |
| D | D1 | `intelligence/` package: engagement policy and Trial wrapper, schema v2, text gate (both layers, seed, held-out and legitimate sets), request builder, script mirroring, turn record, employed model port, loop factory, declaration 1.1 | professional-runtime slice (includes the whole existing Trial planner suite unchanged); contract slice |
| D | D2 | Business Platform: mint and verify by `engagementKind`, employed reservation proof (V3), dispatch envelope `reasoningReservation`, switch rows and settings keys; AIR generalised verify and leak test | .NET gate (90 percent line, 80 percent branch); ai-runtime slice |
| D | D3 | Fitness rows, C-D deterministic scenarios on scripted models, ledger | evaluation slice; map and state refresh |
| E | E0 | Task 0 groups 2 and 3 (with V1, V2); skill maturity inventory baseline | none |
| E | E1 | Content: L4 deepening of the six, descriptions for all 41, manifest `1.2`, AEC and manifest `1.4.0` additive fields, Trading declaration, synthetic Tutor and Agriculture fixtures | DMA slice; contract slice |
| E | E2 | Runtime: discovery, composition, fact classes, continuity, replan, learning, extension schemas, `workstreams` kind (V1), verifying seam (section 4), no-removal static guard | professional-runtime slice; .NET gate; billing and CE slices only if touched |
| E | E3 | Exporter, validator, committed export index, inventory drift test, deterministic portability on scripted models, four-professional selection proof | DMA slice; evaluation slice |
| F | F0 | Task 0 group 4 | none |
| F | F1 | SQL (additive, numbered, `-- wc177-apply: update`), pins table, upgrade function, binding in dispatch, operator trace route | Postgres and init-chain lint; .NET gate |
| F | F2 | Verifier extensions, denial, stop, idempotency, twelve faults, isolation, pause, competing customers, blast-radius, telemetry | professional-runtime slice; constitutional-engine and billing slices; blast-radius suite |
| F | F3 | Catalogue component, `qualify.py`, three reports, runbook, evidence package | `tests/validation_control`; qualification suite |

## 6. Requirement Ownership And Acceptance (D, E, F)

`Closes` is the ledger result the Platform IT Expert may record at the pull request head. `BLOCKED` rows name their only open item; none is dropped or downgraded.

| Requirement | PR / batch | Closes with | Acceptance oracle |
|---|---|---|---|
| R025 | D1 | `PASS` | Trace in the body: Trial-specific and reusable parts named; the three coupled places are those of Pack 4 section 3 |
| R026, R027 | D1 | `PASS` | `test_wc225_decision_schema.py`: v1 and v2, closed keys, EXPLAIN required, `ESCALATE` closed set, SIMULATE only through the calculator |
| R028 | D1 | `PASS` | Whole existing Trial planner suite unchanged and green; one planner |
| R029, R030 | D1 | `PASS` | `test_wc225_text_guards.py`, `test_wc225_semantic_guard.py`, `test_wc225_failures.py` (six rows); seed 100 percent; legitimate set within `guard_over_refusal_max` |
| R031 | D1 (shape), F2 (`FULL`) | D `PASS` for replay; binding completes in F | `test_wc225_turn_record_replay.py` |
| R032 | D2 | `PASS` | Employed mint through the credit guard; loop off by default; no grant added |
| R033 | D1 | `PASS` | `test_wc174_modes_and_boundaries.py`; four synthetic declarations on one loop |
| R034 | D | `PASS` | ADR-074 accepted 2026-12-22 (cite) |
| R069 | D1, D2 | `PASS` | `test_wc225_pii_minimisation.py`; AIR leak test with seeded identifiers |
| R035, R038 | E1 | `PASS` | `test_wc225_manifest_additive.py`; ADR-064 and ADR-071 tests unchanged |
| R036, R037 | E2 | `PASS` | `test_wc225_discovery.py`, `test_wc225_composition.py` |
| R039, R040 | E3 | `PASS` | 41 of 41 export and validate (`MISSING_DESCRIPTION` fails the build); determinism; no provider name; no `allowed-tools`; drift test |
| R041 | E2 | `PASS` | `test_wc225_mcp_no_authority.py` |
| R042 | E3 | `PASS` | Four-professional selection proof on one engine; Tutor and Agriculture labelled synthetic |
| R043 to R046, R048 | E2 | `PASS` | `test_wc225_context_flags.py` (both states), `test_wc225_fact_classes.py`, `test_wc225_continuity.py`, `test_wc225_replan_proposal.py`, extension fixtures |
| R047 | E2 | `PASS` | `test_wc225_no_removal_ops.py` static guard; scope test; corrections append |
| R070 | E3 | **`BLOCKED`**: live two-provider row, until the Founder's credential is used. Deterministic proof recorded `PASS` in the note | Six qualification skills, scripted parity, valid exports, progressive loading; execution skills run decision to readback on synthetic connectors through the section 4 seam |
| R071 | E2 (behaviour), D (slots only) | `PASS` | `test_wc225_learning_pairs.py`, `test_wc225_learned_from_gate.py`, `test_wc225_lessons_scope.py` |
| R072 | E1, E3 | `PASS` for the six at `INSTRUCTION_COMPLETE` and `EXECUTABLE`; `BEHAVIOURALLY_QUALIFIED` only in F | `test_wc225_skill_maturity.py`; inventory committed; "exports valid: 41/41" and the level distribution printed on separate lines |
| R049 to R055 | F2 | `PASS` | `test_wc225_denials.py` per type, `test_wc225_verifier_capability.py`, `test_wc225_idempotent_replay.py`, `test_wc225_stop_during_workflow.py`; no live side effect; Trading no order path |
| R056, R057 | F1 | `PASS` | `Wc225BindingPinsTests`, `Wc225UpgradeActTests` |
| R058, R064 | F2, F3 | `PASS` | Eight change-class suites; shared-change gate selects the matrix |
| R059, R063 | F2 | `PASS` | `Wc225IsolationTests`, `test_wc225_competing_customers.py`, `test_wc225_pause_isolation.py` |
| R060, R061 | F2 | `PASS` | Twelve faults; rollback restores the previous admitted artifact; migrations additive |
| R062 | F1, F2 | `PASS` | `Wc225TurnTraceTests` (ten answers), `test_wc225_telemetry_no_pii.py` |
| R065, R068 | F3 | `PASS` for deterministic matrix and package | `test_qualify_matrix.py`; incremental table A, B, C-D, C-E, C-F |
| R066 | F3 | **`BLOCKED`**: live provider qualification until credential and cap | `test_provider_parity.py` deterministic |
| R067 | F3 | `PASS` | Three reports never merged; wording check refuses merged claims |
| R014, R024 | Founder credential (D/E/F live stages) | `BLOCKED` until baseline A runs | Section 7 |
| R018, R020, R021 | F3 | `PASS` | Per-event step-up stored; loosening flag and chain head anchored in the package |

Any other state is a defect: `FAIL` and `NOT_WITNESSED` are written as `BLOCKED` or `PLANNED` with a note (ledger enum has neither).

## 7. Evaluation Budget Wiring (INR 5,000 cumulative, unchanged)

Deterministic work never waits for a credential; only a live run does. Before any live call, D0 makes these true and tests them in `tests/professional_evaluation`:

1. `budget.py` gains the stage allocations of the direction record section 5 (probe 250, baselines 700, C-D 500, C-E 750, parity 1,000, C-F 1,500, reserve 300), a hard halt at 120 percent of a stage, reserve draws logged, and `costPaise` per run.
2. A committed spend ledger starts at zero and a missing or malformed ledger refuses a live run (already enforced by `SpendLedger`).
3. A cache keyed by the **complete identity** of the direction record (scenario version and digest, input, prompt, model and provider, seed, threshold snapshot digest and chain head, implementation binding); a cache hit records `cacheHit` and the key digest; C-D, C-E and C-F results are never reused across candidates; an `INTERIM` result is never final.
4. Interim screening `max(1, ceil(N/3))` applies only to C-D and C-E; baselines and C-F run the full `runs_per_scenario`.
5. If the stage 0 probe projects over INR 5,000, stop and report; never reduce final-stage N.

## 8. Escalation Boundaries

**Platform IT Expert decides** (record in the pull request body): file and test names, batch order inside a pull request, fixture content, wording of plain refusal lines, reading the environment settings, cache and stage internals, whether the `quality-scripts` fallback is needed.

**Return to the Chief Solution Architect** (stops): S1 an employed proof, mint or reservation needs a new workload route or grant; S2 a task 0 check is `FALSE` and the pack has no fallback; S3 a context kind or schema change beyond V1 is needed; S4 the catalogue refuses the component and the fallback is not acceptable; S5 an interface in section 4 or the packs is ambiguous. Return to the Chief Enterprise Architect: a need for a new ADR, an accepted decision to change, or an Article XI matter (WC-213 removal operations are never called, extended or tested).

**Escalate to the Founder** (five-part form): the live credential and any spend beyond the cap; any deployment, switch enablement, activation or promotion; naming domain reviewers (E4); an export `license`; any claim of expertise or customer readiness; any change to `ROADMAP.md` or reserved Work Contract numbers; merge.

## 9. Standing Constraints (unchanged, restated for the build)

Docker only; no new internal route or grant; no professional named in shared platform code; every switch default off with no environment value; `PublishSandboxOnly` never lifted; no credential in code, result or log; Trading paper only; Tutor and Agriculture synthetic and never customer-ready; regulated claims `UNVERIFIED` until a reviewer is named; commit subjects end `(WC-225)`; the Copilot trailer is present; never `--no-verify`; never merge; never `git add -A` while scratch files are in `test-results/`.

## 10. Author Review

Re-read against the Founder's seven instructions, the direction record, the ledger (72 ids; D 11, E 17, F 20, A 10, C 14 reconciled) and the repository. Findings repaired in this handover: V1 to V8. Residual limits: the Business Platform `workstreams` kind (V1) and the employed reservation proof (V3) are verified by code reading only and are confirmed by task 0 in the build; provider prices stay unverified until the stage 0 probe; whether A touches a process-control source is decided when A is built. No requirement, threshold, floor, Founder decision, ADR or the contract was changed.
