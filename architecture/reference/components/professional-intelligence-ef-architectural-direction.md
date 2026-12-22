# Professional Intelligence: Consolidated Architectural Direction For Pull Requests E And F (Handover To The Chief Solution Architect)

## 1. Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Enterprise Architect (Office 04, INST-004), 2026-12-22 |
| To | Chief Solution Architect (Office 05, INST-005); then Platform IT Expert (Office 10, INST-010) |
| Work Contract | `work-contracts/WC-225-common-professional-intelligence-engine.md`, ledger `work-contracts/WC-225-requirements.yaml` |
| Authority | Founder decisions D11 to D20 (contract, second set of 2026-12-22) and the delegated authority to resolve remaining architectural matters inside them |
| Repository state verified | `origin/main` = `23c1b1ca5ea7d8e016acbf5a87fafda1a58381ed` (PR #749 merged), read from GitHub on 2026-12-22. This direction is cut from that commit. Pull request C is merged (#749); pull request B is open (#748); pull requests A, D, E, F are not open |
| Precedence | Where this record differs from build packs 4 to 7 or the index, this record controls; the packs were corrected in the same change for the items in section 7. Do not reopen completed grooming without a material reason |
| Grants | No implementation, deployment, spend or credential authority beyond the contract. UAT, Production, customer traffic, live observation and real-world action remain unauthorised |

## 2. Direction In One Paragraph

Extend the six existing cores; add no intelligence platform, orchestrator, skill registry or memory system. Professional knowledge, skills, vocabulary and constraints come only from admitted declarations; the model supplies intelligence and never authority. Pull request E makes the professional **knowledgeable** (declaration, discovery, composition, portable export, context continuity, learning). Pull request F makes it **dependable** (governed execution, independent verification, version binding, isolation, recovery, qualification, release readiness). Deterministic engineering never waits on the second-provider credential; only the live two-provider evidence does.

## 3. The Ledger Partition (independently validated, D14)

Method: the ledger has 72 requirement ids, R001 to R072, contiguous with no gap and no duplicate; ids were partitioned by the packs and the index and re-counted from the ledger file at the verified commit.

| Pull request | Pack | Requirements | Count |
|---|---|---|---|
| B then A | 1 | R001 to R010 | 10 |
| C | 2, 3 | R011 to R024 | 14 |
| D | 4 | R025 to R034, R069 | 11 |
| **E** | 5, 6 | R035 to R048 (Pack 5: R035 to R042; Pack 6 Story 5: R043 to R048) and R070, R071, R072 | **17** |
| **F** | 6, 7 | R049 to R055 (Pack 6 Story 6), R056 to R068 (Pack 7) | **20** |
| Total | | | 72 |

E plus F is 37, disjoint and complete: 10 + 14 + 11 + 17 + 20 = 72. The Founder's 37 is confirmed.

Discrepancies found and resolved:

| # | Finding | Resolution |
|---|---|---|
| P-1 | ADR-074's header listed R071 beside the loop (D); Pack 6 and the index place R071 in E | R071 is E. Pull request D ships only the closed, empty-capable slots `lessons[]`, `corrections[]`, `learnedFrom[]`; E delivers and proves the behaviour. ADR-074's Acceptance Record states this. D must not claim R071 |
| P-2 | R070 (E) needs execution and verification, which Story 6 (F) owns | Section 6 |
| P-3 | Pack 5's own header listed "R035 to R042, R070 and R072" while the E total is 17 | Not an error: Pack 6 Story 5 supplies R043 to R048 and R071. The index table already shows it; no requirement is unowned |

## 4. Architectural Decisions (all reversible, none needs the Founder)

| Id | Decision | Basis |
|---|---|---|
| AD-1 | **Gates.** ADR-073 and ADR-074 are accepted (D11). D may start now (C, its measurement harness, is merged); E starts after D merges; F starts after E merges. The independent pull request sequence D, E, F is fixed: F is not developed stacked on E and no pull request is opened or built ahead of its predecessor's merge | Index section 3, corrected |
| AD-2 | **Credential isolation.** Work is split by a single rule: anything runnable with scripted models, fakes and fixtures is **deterministic** and is never blocked; only a run that calls a real second provider is **live**. Live rows (R070 live parity, R066 provider qualification, the live part of F7) are reported `BLOCKED` with the reason until the Founder's credential is used, never omitted, never downgraded to an evaluation. The Platform IT Expert gives the Founder one notice, in the pull request body, when the live step becomes the only open item (no polling) | D12; R070 text |
| AD-3 | **One source of skill truth.** The admitted manifest stays authoritative. The export reads the **existing repository L4 layers** (about 45 drafts of 16 to 38 lines exist in `src/digital-marketing-agent/contracts/prompt-layers/`; Pack 5's "2 of 41" was wrong). A Business Platform published layer that differs from the repository file is reported as `DRIFT` in task 0 and never silently preferred; no second manually edited library | D15; ADR-073 |
| AD-4 | **Two separate gates, never merged.** (a) *Structure*: all 41 skills export and validate; `MISSING_DESCRIPTION` fails the build for any of the 41 (the "export required, default 2" rule is withdrawn). (b) *Competence*: the five-level maturity inventory reports every skill at its objective level. The final report prints "exports valid: 41/41" and the level distribution on separate lines; a text check refuses wording that equates the two | D15; R039, R072 |
| AD-5 | **Six qualification skills.** Reuse and deepen the existing draft to the SD-30 objective checks (ROLE, GOAL, EVIDENCE RULES, OPERATIONS, OUTPUT CONTRACT, REFUSALS, at least three anchored examples, linter, replay set), authoring a new layer only where none exists; label `DRAFT - NOT DOMAIN REVIEWED`. They span the four patterns (simple, observation-dependent, composed, multi-step governed execution). The other 35 are reported at their real level and not touched | D15 |
| AD-6 | **Verification capability seam (P-2).** One verifying-capability module, created in E as the DMA instance built on WC-224 `outcome_proof` unchanged (verdicts `waooaw.verdict/v1`, five values; the platform records, the professional never does) and extended in F. E uses it with the existing SD-22 action path (proposal, approval, CE `REAL_WORK_EXECUTE_STEP`, sandbox executor, `PublishSandboxOnly` never lifted) on synthetic connectors for the two governed-execution skills. E's slice is evidence for R070 only; R049 to R055 pass only in F. No second execution or verification mechanism | D16 |
| AD-7 | **Memory and learning.** Fact classes (confirmed, said, observed, inferred, proposed, decided, superseded, stale) are derived at read time from the existing store; workstreams are approved `PLAN_NODE` facts; learning uses the existing ledger lessons and owner corrections, relationship-scoped, proved by paired before/after scenarios plus a cross-relationship negative. No new store, no cross-customer learning, no retraining, no memory right. The static guard that forbids calling WC-213 removal operations stays | D17; Pack 6 |
| AD-8 | **Evaluation checkpoints.** The five comparative checkpoints are A (plain model), B (current WAOOAW), C-D, C-E, C-F, on the same scenarios, inputs and model. The four "delivery checkpoints" in the index are a different, delivery-oriented list; the two lists use different names and the index says so. Only C-F with `FULL` binding is final | D18; Pack 2 section 4.6 |
| AD-9 | **Three reports, never merged.** Common intelligence core qualification, professional domain expertise qualification, customer activation readiness. Passing the first claims neither of the others; DMA expertise stays `CANDIDATE - NOT EXPERT VALIDATED` until reviewers are named | Handover section 5; Pack 7 section 6.3 |
| AD-10 | **Release.** Additive SQL first, then images; every switch defaults off per professional; no UAT or Production file value; deployment and activation are separate Founder decisions | Pack 7 section 7 |

## 5. Evaluation Budget: Staged Plan Inside INR 5,000 (D13)

**Principle.** Spend where only a live model can answer; use scripted models for everything else. The deterministic scorer (no model judge) is already specified, so scoring costs nothing. Acceptance criteria are not weakened. **Selective repetition and reduced run counts apply only to the interim checkpoints C-D and C-E.** The baselines A and B and the final qualification C-F always run every approved scenario at the full `runs_per_scenario` and the unchanged pass rule (`ceil(f x N)` ordinary, N of N critical) from the Founder-tunable threshold snapshot; no saving may reduce them.

| Stage | What runs live | Allocation (INR) |
|---|---|---|
| 0 Probe | 20-turn cost and structured-output probe per provider through `RunBudget`; stops if the projection exceeds the cap or the provider fails the closed-schema probe | 250 |
| 1 Baselines A and B | Full N, run once, **cached for the whole programme** (they do not change; never re-run) | 700 |
| 2 C-D | Interim, screening N | 500 |
| 3 C-E | Interim, screening N | 750 |
| 4 R070 parity | Six qualification skills on two providers, same scenarios | 1,000 |
| 5 C-F final | Full N, both providers, `FULL` binding, exact candidate | 1,500 |
| Reserve | Only for a stage re-run after a defect; never to extend scope | 300 |
| **Total** | | **5,000** |

Rules the Platform IT Expert must wire before the first live call (entry check 8):

1. **Cheap first (interim checkpoints C-D and C-E only).** An interim live scenario is first run once on the small, low-cost model; further repeats are spent only on scenarios whose result is within one run of the pass boundary or that are critical-failure detectors (those keep N of N). This rule never applies to the baselines or to C-F.
2. **Interim screening N** for C-D and C-E is `max(1, ceil(N/3))` on the full scenario set, labelled `INTERIM`; the comparison keeps model id, prompt digest policy and inputs identical (R014), N differs and is reported. The baselines A and B and the final C-F use the full N on every scenario, and an `INTERIM` result is never promoted to final evidence.
3. **Cache by complete identity.** A run result is reused only when every element of its key is identical: `(scenario set version and scenario digest, input digest, prompt digest, model id and provider, seed, threshold snapshot digest and chain head, and the implementation binding)`. The implementation binding is the candidate commit SHA, the professional id and admitted version, the admission and artifact digests, the manifest and skill digests, the prompt-layer, tool-registry and model-profile digests, and `bindingCompleteness`. Any change to any element is a cache miss and the run is paid for again. A baseline A or B result is reused across checkpoints only while its own key, including the baseline implementation commit it was measured on, is unchanged. C-D, C-E and C-F results are bound to their candidate and are never reused across candidates; C-F evidence is always produced fresh at the exact final candidate with `FULL` binding, and a cache entry is refused as final evidence if its binding does not match that candidate. Reuse is recorded in the run record (`cacheHit` and the matched key digest) so stale evidence cannot pass silently.
4. **Token discipline.** Progressive disclosure (E2) and the scrubbed minimal request (D) reduce tokens; prompt prefixes are stable so provider caching applies; scenario text is bounded.
5. **Hard stops.** `RunBudget` halts a stage at 120% of its allocation; any draw on the reserve is logged; cumulative spend is recorded in paise per run (`costPaise`) and the cap is a hard stop with no override.
6. **Unverified price.** Provider prices are not verified in the repository; the stage 0 probe sets the real per-turn cost and the table above is rescaled proportionally if needed, never extended. If the probe projects the programme over INR 5,000, stop and report; do not reduce final-stage N to fit.
7. Deterministic matrix gates in CI use scripted models and spend nothing.

## 6. E/F Dependency (D16, P-2)

| Need in E (R070 execution skills) | Provided by | Not created |
|---|---|---|
| Decision to approval to execution on synthetic targets | Existing SD-22 path and synthetic or sandbox connectors | A new executor or workflow |
| Independent readback and verdict | WC-224 `outcome_proof`, wrapped as the DMA verifying capability (`verifies: <capabilityId>`) | A second verifier |
| Completion only on `VERIFIED` | The loop's rule in SD-23 | A model-declared completion |

F then adds Trading and synthetic readbacks, denial, stop, idempotency, the twelve faults, binding, isolation, operator trace, matrix and qualification on the **same** module. Requirement accounting does not move: no R049 to R068 id is credited to E.

## 7. Stale Statements And Inconsistencies Resolved (D19)

| # | Where | Was | Now |
|---|---|---|---|
| S-1 | Packs 4 to 7 banners | "DRAFT FOR FOUNDER REVIEW. Documentation only. No implementation is authorised." | Authorisation statements per pull request, ending in the no-deployment boundary |
| S-2 | Pack 4 gate and open item; index section 3 and 4; contract Record Control, D7, D8, authority boundary, E3 dependency, M3 row, ER-A/ER-B row; ledger R039, R066, R070 dependencies | ADR-073 and ADR-074 "PROPOSED" or "unfiled"; D, E blocked on acceptance | Accepted 2026-12-22 (D11); gates are dependency gates only |
| S-3 | Pack 5 record control, SD-16, failure table, open items; ledger R066, R070 | Credential required to complete R070 in E; "export required, default 2 skills" | Only the live row waits (D12); all 41 must export and validate |
| S-4 | Pack 5 section 3, SD-15, SD-30, review note; ledger R072 residual risk | "Instruction text exists for 2 of 41 skills"; "author four besides the two"; body from L4 "when the repository holds it" | About 45 drafts exist; reuse and deepen; drift against the Business Platform layer reported |
| S-5 | Pack 6 gate and SD-23 | "E1 (sequencing against WC-224)"; no seam statement | E1 approved; seam stated (AD-6) |
| S-6 | Pack 7 gate, section 6.2, open items | "E3 ... stops the run" | Live run only; staged plan in section 5 |
| S-7 | ADR-074 header | R071 listed with the loop | Slots only; behaviour in E (Acceptance Record) |
| S-8 | Index checkpoints | Two lists both called checkpoints | Named differently (AD-8) |
| S-9 | Generated README, AGENT-ENTRY and SPRINT-REGISTRY | Show "WC-225 delivered" and "Latest completed sprint: WC-225", derived from merged pull requests #744 to #749, although WC-225 is approved for phased implementation with A, D, E and F not delivered and B open (#748) | **Not edited by hand.** Resolved by pull request A within its institutional record reconciliation (Pack 1, Story 0), using the `Evidence status` row that pull request B (#748) lets the generator read: the generator must not mark a Work Contract delivered while its ledger result is `PLANNED` or any pull request of its sequence is open or unstarted. Until then these generated lines are known to be misleading and the contract, ledger and this record are authoritative |
| S-10 | Contract "Depends on" row | Listed ADR-070 among "all accepted" | ADR-070 is PROPOSED; it is listed separately and no WC-225 requirement may cite it as accepted authority |

Not changed: the `contract_digest` binding is re-bound to the edited contract; no requirement id, observable outcome or threshold was altered.

## 8. What The Chief Solution Architect Must Produce

1. Implementation-ready instructions for D (if not already implementation-ready), E and F against packs 4 to 7 as corrected, with an optimised sequence for the Platform IT Expert: common files, contracts, schemas, fixtures, migrations, adapters and validation infrastructure identified across E and F, one Docker pass after each related batch inside each pull request, mandatory baseline, security, constitutional and exact-head checks retained.
2. The module name and location of the single verifying capability (AD-6) and the E-to-F extension points.
3. The mapping of each of the six qualification skills to its existing L4 file (or the statement that none exists) and the first computed maturity inventory as the baseline.
4. Task 0 groups 2 to 4 reports as written in the index (Business Platform layer drift included).
5. A requirement-to-test trace for the 37 ids in the ledger, and the three separate qualification reports of AD-9.

## 9. Stops

Stop and return to the Enterprise Architect if: a task 0 check is false; a design needs a new workload grant, store or route; the validation catalogue cannot take the new component and the fallback is not acceptable; any code would call a WC-213 removal operation; the export would need a provider name, `allowed-tools` or authority; evaluation would exceed INR 5,000 cumulative; or the live credential is needed for work that is not live. Escalate to the Founder only for a material constitutional, commercial or architectural issue.

## 10. Author Review

Reviewed against the Founder's decisions D11 to D20, the original E and F scope, the ledger (counts re-derived), packs 4 to 7 and the index, and ADR-073 and ADR-074. Findings repaired in scope: P-1 (R071), the "2 of 41" error, the inconsistent export gate, the stale PROPOSED statements, and an over-strict D dependency introduced and corrected during this pass. Residual limits stated plainly: provider prices are unverified until the stage 0 probe; the exact skill-to-L4 mapping and maturity levels are computed by the inventory, not asserted here; ADR acceptance wording is the Founder's, recorded by this office. An independent review requested by the Founder accepted the direction in substance; its findings were repaired in this record (no stacking of F on E, interim-only economies, complete cache identity, ADR-070 status, and the generated "delivered" status routed to pull request A without hand edits).
