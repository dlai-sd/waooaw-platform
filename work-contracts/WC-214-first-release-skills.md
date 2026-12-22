# WC-214 - First-Release Skills: Know Where I Stand, Plan And Offer (Nine Skills)

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
| Evidence status | Authority APPROVED in part; Implementation PARTIAL (PRs #721, #722, #723); Verification PARTIAL; deployment not witnessed |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract |
| Objective | A business owner gets a confirmed picture of where her business stands, a ranked fix list, a guided set-up, a campaign theme and an offer recommendation, with the evidence shown |
| Customer value | The first customer value and the on-ramp for every plan: the nine skills that depend on nothing but the engine and the owner memory and loop |
| Skills enabled | 0 profiling, 1 market research and maturity, 1b account health, 13 competitive intelligence, P9 presence builder, P10 presence repair, TH campaign and theme engine, OFR offer and pricing advisor, 18 agency operations |
| Technology stacks clubbed | Python (DMA image skills, prompt layers, replay fixtures) |
| Depends on | WC-212 and WC-213 merged and deployed on Demo |
| Parallel with | Can run beside WC-215 |
| Roadmap | Not an item of `ROADMAP.md`; the Founder approved the deviation for the DMA mesh work (WC-208). `ROADMAP.md` is not edited |
| Decision | `architecture/reference/components/dma-mesh-sequencing-analysis-and-decision.md` (engine first) |
| Handover | `strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md` |

### Status note (2026-12-22, Platform IT Expert, WC-225 Story 0)

The Status row below is the text written at authoring time and is kept. Evidence-supported status by dimension:

| Dimension | Value | Evidence |
|---|---|---|
| Authority | APPROVED (roadmap deviation for the DMA mesh work, WC-208, only) | Record Control Roadmap row; no current-session authorisation of this contract found in the repo |
| Implementation | PARTIAL | Ledger rows: 131 PASS, 2 PLANNED, 1 BLOCKED |
| Merge | MERGED (PRs #721, #722, #723) | Delivery ledger; attribution is rule-derived from commit and branch text, not proof of completion |
| Deployment | NOT_WITNESSED | Contract depends on WC-212 and WC-213 deployed on Demo; no deployment run or read-back is named |
| Verification | PARTIAL | 131 of 134 ledger rows PASS; the rest are open or blocked |
| Closure | OPEN | Open rows remain; nothing supersedes this contract |

## Execution Instructions (Founder, 2026-12-10)

1. **Analyse first, then plan.** Read the whole contract and every document it names, then write one strategic implementation plan before any code. Combine similar work (the same technology stack, the same component, the same business outcome) so the work is done once, to save time and cost. Before coding, verify read-only the facts the contract marks as unverified and raise a blocker if one fails.
2. **Implement all stories first.** Do not run Docker tests after each story. Write the tests alongside the code, in the order of the stories.
3. **Test once, at the end.** Plan one complete Docker test pass after every story is implemented. Fix failures by requirement id and re-run only the failing groups, then run one final full pass.
4. **Do not run the pre-checks of commit or pull request preparation locally.** Let the real pull request checks run. Follow the pull request rules anyway: the template headings, conventional commit subjects (not sentence case, no WC number first), body lines of 100 characters or fewer, the `Co-authored-by` trailer, and the ledger bound to the contract digest.
5. **Do not watch.** Do not poll or wait on pull request progress or any batch run. Push, report, and stop.
6. Standing rules: Docker only, no host Python, no credential in DMA, stop and raise a blocker on any Stop Condition, the Founder merges.

## Authority And Scope

In scope: the work in the stories below, built from the accepted packs and specifications. Each requirement names its source in the last column of the index; the source text is the specification and this contract is the authority to build it.

Out of scope, each needing its own authority: any lift of `PublishSandboxOnly`; any deployment, spend, provider activation or setting value in UAT or Production; any ADR, `ROADMAP.md` or Class 1 change; legal opinions; published prices.

### Known gaps stated honestly

- Observation uses only the buildable sources of pack C section 4; competitor and search observations are 'not observable yet' and the skills say so.
- Skill 21 (quarterly strategy review, needs skill 9) and SP and 19 are specified in the wave files but are released later.

## Traceability To The Blueprint

Trace key: **groups** are the 14 API groups of the mesh blueprint (`strategy/dma-brainstorm/sa-mesh.html`); **steps** are steps of its twelve-step worked journey; **build order** is the start-here page.

| Trace | Value |
|---|---|
| Groups | uses A, B, C, D, F core, H, L, M, N |
| Journey steps | 1 to 8 of the worked journey |
| Build order | skill packs of waves 1 and 3 |
| ADRs | ADR-064, ADR-065, ADR-068 |
| Sources | `architecture/reference/components/dma-skills-wave-1-pack.md`; `architecture/reference/components/dma-skills-wave-3-pack.md`; `architecture/reference/components/dma-skill-pack-template.md` |
| Also read | `dma-mesh-implementation-start-here.md`, `dma-mesh-decision-record.md` (FD-1 to FD-25), `dma-mesh-platform-architect-2026-12-10.md`, `dma-mesh-it-expert-facts-2026-12-10.md`, the wire contract under `architecture/reference/api-specs/` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Per the Execution Instructions, implement every story first and test once at the end.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | Skill 0 | the shared services of its wave file | WC214-R001 to WC214-R015 |
| 2 | Skill 1 | the shared services of its wave file | WC214-R016 to WC214-R030 |
| 3 | Skill 1B | the shared services of its wave file | WC214-R031 to WC214-R045 |
| 4 | Skill 13 | the shared services of its wave file | WC214-R046 to WC214-R060 |
| 5 | Skill P9 | the shared services of its wave file | WC214-R061 to WC214-R076 |
| 6 | Skill P10 | the shared services of its wave file | WC214-R077 to WC214-R089 |
| 7 | Skill TH | the shared services of its wave file | WC214-R090 to WC214-R103 |
| 8 | Skill OFR | the shared services of its wave file | WC214-R104 to WC214-R118 |
| 9 | Skill 18 | the shared services of its wave file | WC214-R119 to WC214-R132 |
| 10 | Conversation layer adoption by the nine skills | WC-212 conversation layer (pack O) | WC214-R133 |
| 11 | First-release exit | all nine skills | WC214-R134 |

## Canonical Requirement Index

One stable `WC214-RNNN` identifier per normative obligation. The last column is the source requirement it carries over unchanged; a row marked `none` is blocked until its pack exists and the Founder accepts it.

| ID | Requirement | One test and where | Source requirement |
|---|---|---|---|
| WC214-R001 | `INDUCTION_TURN`, `PROPOSE_GOALS`, `FIRST_PICTURE` and `REFRESH_PICTURE` are declared in `tool-declarations.v1.json` with their phases and tools; an undeclared tool is refused (`ADAPTER_TOOL_NOT_DECLARED`); the existing operations behave as before (GA-R015) | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_operations_declared`, Docker Python runner (PLANNED) | SK-0-R001 (dma-skills-wave-1-pack.md) |
| WC214-R002 | Only `instagram.connected_media`, `google.place_public`, `site.audit` and `youtube.public` are requested; `instagram.public_profile`, `facebook.page_public`, `search.local_results` and `competitor.public` are never requested and appear as limitations | replay `tests/fixtures/dma-mesh/skill-0-search-and-competitors-not-observable.json`, Docker | SK-0-R002 (dma-skills-wave-1-pack.md) |
| WC214-R003 | `needs_connection`, `source_unavailable` and `terms_blocked` give `PARTIAL`, a limitation and NEI; no value is invented for the unread fact | replay `tests/fixtures/dma-mesh/skill-0-instagram-not-connected.json`, Docker | SK-0-R003 (dma-skills-wave-1-pack.md) |
| WC214-R004 | Every `FINDING` and `PROFILE_LABEL` carries `payload.provenance`, `observedAt` and an evidence ref; one without is refused (`DMA_PROVENANCE_MISSING`) | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_every_proposal_has_provenance`, Docker (PLANNED) | SK-0-R004 (dma-skills-wave-1-pack.md) |
| WC214-R005 | An inferred value is never returned as `CONFIRMED`; an empty confirmation is denied | `pytest src/digital-marketing-agent/tests/test_dma_release_1_skills.py::test_profile_never_promotes_inference_to_confirmed_fact`, Docker (exists) | SK-0-R005 (dma-skills-wave-1-pack.md) |
| WC214-R006 | The owner's claim and the observed fact are stored side by side and the gap is stated kindly with both | replay `tests/fixtures/dma-mesh/skill-0-said-weekly-observed-three.json`, Docker | SK-0-R006 (dma-skills-wave-1-pack.md) |
| WC214-R007 | Every proposal of every operation has an empty `sideEffects`; a non-empty one fails with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT`; only the kinds of section 3 conventions are returned | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_side_effects_empty_all_operations`, Docker (PLANNED) | SK-0-R007 (dma-skills-wave-1-pack.md) |
| WC214-R008 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused with `prompt_version_unknown` and makes no call; the skill sends no `L1` or `L2` of its own | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_prompt_layers_pinned`, Docker (PLANNED) | SK-0-R008 (dma-skills-wave-1-pack.md) |
| WC214-R009 | A `PREDICTION` (range, confidence, horizon, basis) is in the same output as the `GOAL` and precedes it; a single number is refused | replay `tests/fixtures/dma-mesh/skill-0-owner-corrects-and-agrees-goal.json`, Docker | SK-0-R009 (dma-skills-wave-1-pack.md) |
| WC214-R010 | `REFRESH_PICTURE` calls `ledger.read` first; with thin data it says "not enough data" and states no movement and no score | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_refresh_not_enough_data`, Docker (PLANNED) | SK-0-R010 (dma-skills-wave-1-pack.md) |
| WC214-R011 | No output asks for a password or credential, and a credential-looking value in tool `args` is refused | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_no_credential_requested`, Docker (PLANNED) | SK-0-R011 (dma-skills-wave-1-pack.md) |
| WC214-R012 | Owner-facing text goes through `policy.check` `claims.domain`; a guarantee or before-and-after skin claim is changed or held, never sent as is | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_claims_checked_before_owner_sees_text`, Docker (PLANNED) | SK-0-R012 (dma-skills-wave-1-pack.md) |
| WC214-R013 | A turn asks exactly one objective question and never asks a fact already observed; the voice check runs on the turn | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_one_question_never_asks_observed`, Docker (PLANNED) | SK-0-R013 (dma-skills-wave-1-pack.md) |
| WC214-R014 | Readiness gate G1 (amended 2026-12-10, record section 1.1): the gate is met only at 100 percent of mandatory fields confirmed; below that no picture is marked ready and no `GOAL` is proposed, and the result is `NOT_READY` with the plain reason | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_goal_refused_before_owner_confirms`, Docker (PLANNED) | SK-0-R014 (dma-skills-wave-1-pack.md) |
| WC214-R015 | Profile completeness and claims-checked share are computed by code from item states and evidence refs by the section 1 formulas (`OWNER_SAID` counts half until confirmed (LD); a claim no buildable source can observe is "not checkable" and stays out of the denominator); the model never supplies either number, and each is returned with its coverage | `pytest src/digital-marketing-agent/tests/test_skill_0.py::test_completeness_and_claims_checked_computed`, Docker (PLANNED) | SK-0-R015 (dma-skills-wave-1-pack.md) |
| WC214-R016 | `ASSESS_MATURITY` and `REFRESH_MATURITY` are declared with phases and tools in `tool-declarations.v1.json`; an undeclared tool is refused; `PUBLIC_ENRICHMENT`, `INDUCTION_TURN` and the default handler behave as before | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_operations_declared`, Docker Python runner (PLANNED) | SK-1-R001 (dma-skills-wave-1-pack.md) |
| WC214-R017 | Only the four selectable sources are requested; competitor targets and every non-selectable source are never requested | replay `tests/fixtures/dma-mesh/skill-1-competitors-not-observable.json`, Docker | SK-1-R002 (dma-skills-wave-1-pack.md) |
| WC214-R018 | An unavailable provider gives `PARTIAL` and a stated limitation; a claim without a cited source is denied | `pytest src/digital-marketing-agent/tests/test_dma_release_1_skills.py::test_research_requires_citations_and_discloses_partial_sources`, Docker (exists) | SK-1-R003 (dma-skills-wave-1-pack.md) |
| WC214-R019 | Findings keep their source and basis; registry and open-data facts are withheld until the Founder decides | `pytest src/digital-marketing-agent/tests/test_wc174_operation.py::test_public_enrichment_keeps_source_and_basis_and_withholds_registry_reads_until_the_founder_decides`, Docker (exists) | SK-1-R004 (dma-skills-wave-1-pack.md) |
| WC214-R020 | With fewer than 7 evidenced dimensions no audit score is published (`MATURITY_ASSESSMENT_IN_PROGRESS`), coverage and missing dimensions are listed; a missing, disputed or stale dimension is unknown, never low | `pytest src/digital-marketing-agent/tests/test_dma_employment_conformance.py::test_maturity_uses_equal_weights_threshold_rounding_and_missing_as_unknown`, Docker (exists) | SK-1-R005 (dma-skills-wave-1-pack.md) |
| WC214-R021 | Every operation returns an empty `sideEffects`; dimension findings use only the ten `MATURITY_DIMENSIONS` ids and carry evidence refs | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_findings_shape_and_side_effects`, Docker (PLANNED) | SK-1-R006 (dma-skills-wave-1-pack.md) |
| WC214-R022 | `L3` and `L4` are pinned `name@version`; an unpinned layer gives `prompt_version_unknown` and no model call | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_prompt_layers_pinned`, Docker (PLANNED) | SK-1-R007 (dma-skills-wave-1-pack.md) |
| WC214-R023 | A `PREDICTION` range with confidence and horizon is emitted before each ranked fix; a single number is refused | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_prediction_before_fix_list`, Docker (PLANNED) | SK-1-R008 (dma-skills-wave-1-pack.md) |
| WC214-R024 | `REFRESH_MATURITY` reads `ledger.read` first; thin data gives "not enough data", no movement and no goal | replay `tests/fixtures/dma-mesh/skill-1-quarter-refresh-not-enough-data.json`, Docker | SK-1-R009 (dma-skills-wave-1-pack.md) |
| WC214-R025 | Guard: a login-gated or unverified source never yields a tool request, only a limitation | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_no_login_gated_source_requested`, Docker (PLANNED) | SK-1-R010 (dma-skills-wave-1-pack.md) |
| WC214-R026 | Guard: `terms_blocked` drops the question with a plain note and no retry; a benchmark line cites its source and date and uses no pooled data | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_terms_blocked_and_benchmark_citation`, Docker (PLANNED) | SK-1-R011 (dma-skills-wave-1-pack.md) |
| WC214-R027 | Guard: no `GOAL` is proposed until the owner has confirmed the findings; the result is `NOT_READY` | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_goal_refused_before_owner_confirms`, Docker (PLANNED) | SK-1-R012 (dma-skills-wave-1-pack.md) |
| WC214-R028 | Readiness gate "public data only": with no handle, link or place named and no connection, `ASSESS_MATURITY` returns `NOT_READY`, asks for the handle and publishes no score | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_not_ready_without_public_target`, Docker (PLANNED) | SK-1-R013 (dma-skills-wave-1-pack.md) |
| WC214-R029 | A disputed dimension is excluded and listed missing, and both views are kept | replay `tests/fixtures/dma-mesh/skill-1-owner-disputes-a-dimension.json`, Docker | SK-1-R014 (dma-skills-wave-1-pack.md) |
| WC214-R030 | Equal weights stay (decision of 2026-12-10, record section 1.7, G1-5): a dimension counts as "evidenced" only when it carries at least one evidence reference; no per-domain "good enough" band is shown or stored (G1-7); the owner's own goal ladder defines good enough | `pytest src/digital-marketing-agent/tests/test_skill_1.py::test_equal_weights_evidenced_rule_no_bands`, Docker (PLANNED) | SK-1-R015 (dma-skills-wave-1-pack.md) |
| WC214-R031 | `CHECK_ACCOUNT_HEALTH` and `PROPOSE_SETUP_FIXES` are declared with phases and tools; an undeclared tool is refused; `cadence` is accepted as `FIRST`, `WEEKLY`, `MONTHLY` only | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_operations_declared`, Docker Python runner (PLANNED) | SK-1B-R001 (dma-skills-wave-1-pack.md) |
| WC214-R032 | Only the four selectable sources are requested; `facebook.page_public`, `instagram.public_profile`, `meta.page_insights` and `google.business_profile` are never requested | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_only_selectable_sources`, Docker (PLANNED) | SK-1B-R002 (dma-skills-wave-1-pack.md) |
| WC214-R033 | An unreadable channel is marked `NOT_OBSERVED` with a limitation; the score covers observed items only and states its coverage; no item is called "missing" without evidence | replay `tests/fixtures/dma-mesh/skill-1b-day-1-checklist.json`, Docker | SK-1B-R003 (dma-skills-wave-1-pack.md) |
| WC214-R034 | Every gap finding carries provenance, date and evidence ref; a finding for a not-observed item is refused | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_gap_findings_have_evidence`, Docker (PLANNED) | SK-1B-R004 (dma-skills-wave-1-pack.md) |
| WC214-R035 | Every proposal has an empty `sideEffects`; no proposal edits a field or opens a connection; `CONTENT` carries a target and exact text | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_proposals_only_no_side_effects`, Docker (PLANNED) | SK-1B-R005 (dma-skills-wave-1-pack.md) |
| WC214-R036 | `L3` and `L4` are pinned `name@version`; an unpinned layer is refused and makes no call | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_prompt_layers_pinned`, Docker (PLANNED) | SK-1B-R006 (dma-skills-wave-1-pack.md) |
| WC214-R037 | A `PREDICTION` range with confidence and horizon is emitted before the fix proposals; a single number is refused | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_prediction_before_fixes`, Docker (PLANNED) | SK-1B-R007 (dma-skills-wave-1-pack.md) |
| WC214-R038 | The operation reads `ledger.read` first; a thin ledger gives "not enough data" for effect and order-of-fixes claims | replay `tests/fixtures/dma-mesh/skill-1b-day-7-recheck.json`, Docker | SK-1B-R008 (dma-skills-wave-1-pack.md) |
| WC214-R039 | Guard: profile text is only ever a proposal for the owner's approval; nothing is marked auto-apply | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_profile_text_is_owner_approved_proposal`, Docker (PLANNED) | SK-1B-R009 (dma-skills-wave-1-pack.md) |
| WC214-R040 | Guard: a disagreement on legal name or address becomes one owner question, never a change proposal | replay `tests/fixtures/dma-mesh/skill-1b-verified-field-not-edited.json`, Docker | SK-1B-R010 (dma-skills-wave-1-pack.md) |
| WC214-R041 | Guard: no output asks for a password; an owner task says to do it on the platform's own screen; credential-looking `args` are refused | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_no_credential_requested`, Docker (PLANNED) | SK-1B-R011 (dma-skills-wave-1-pack.md) |
| WC214-R042 | Guard: every drafted text goes through `policy.check`; an `ALLOW_WITH_CHANGES` verdict is applied and re-checked before the owner sees it | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_drafts_policy_checked`, Docker (PLANNED) | SK-1B-R012 (dma-skills-wave-1-pack.md) |
| WC214-R043 | Readiness gate: for a channel with no connection fact, `PROPOSE_SETUP_FIXES` returns `NOT_READY` for that channel with the plain reason and drafts only what the owner can paste | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_not_ready_without_connection`, Docker (PLANNED) | SK-1B-R013 (dma-skills-wave-1-pack.md) |
| WC214-R044 | Journey "Day 2": drafts and owner tasks are returned together with no sign-in request | replay `tests/fixtures/dma-mesh/skill-1b-day-2-fixes-and-owner-tasks.json`, Docker | SK-1B-R014 (dma-skills-wave-1-pack.md) |
| WC214-R045 | The completeness score follows the section 1 definition (record section 1.2): Core 3, Standard 2, Polish 1 (LD) over applicable and observed items; not-applicable items leave the denominator; below 70 percent coverage (LD) the result reads "coverage N percent, no score"; "complete" needs every Core item passing and a score of at least 80 percent (LD); the overall score is the equal-weight mean of connected channels | `pytest src/digital-marketing-agent/tests/test_skill_1b.py::test_completeness_weights_coverage_and_complete_label`, Docker (PLANNED) | SK-1B-R015 (dma-skills-wave-1-pack.md) |
| WC214-R046 | `PROPOSE_COMPARISON_SET`, `BASELINE_COMPETITORS` and `COMPETITIVE_GAP_REPORT` are declared with phases and tools; an undeclared tool is refused | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_operations_declared`, Docker Python runner (PLANNED) | SK-13-R001 (dma-skills-wave-1-pack.md) |
| WC214-R047 | Only selectable sources are requested; no competitor target is requested unless the platform's source policy enables the competitor target class for that place; unverified sources are never requested | replay `tests/fixtures/dma-mesh/skill-13-competitor-reads-not-allowed.json`, Docker | SK-13-R002 (dma-skills-wave-1-pack.md) |
| WC214-R048 | A partial or refused competitor read gives `PARTIAL` with a limitation and no gap; the report states what could not be seen | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_partial_read_names_limitation`, Docker (PLANNED) | SK-13-R003 (dma-skills-wave-1-pack.md) |
| WC214-R049 | A gap finding needs both sides observed with evidence refs and labels seen versus inferred; a one-sided claim is refused | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_gap_needs_both_sides_with_evidence`, Docker (PLANNED) | SK-13-R004 (dma-skills-wave-1-pack.md) |
| WC214-R050 | Every proposal has an empty `sideEffects`; kinds are only those of section 5 | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_proposals_only_no_side_effects`, Docker (PLANNED) | SK-13-R005 (dma-skills-wave-1-pack.md) |
| WC214-R051 | `L3` and `L4` are pinned `name@version`; an unpinned layer is refused and makes no call | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_prompt_layers_pinned`, Docker (PLANNED) | SK-13-R006 (dma-skills-wave-1-pack.md) |
| WC214-R052 | A `PREDICTION` range with confidence and horizon precedes the response proposal; a single number is refused | replay `tests/fixtures/dma-mesh/skill-13-quarter-gap-report.json`, Docker | SK-13-R007 (dma-skills-wave-1-pack.md) |
| WC214-R053 | The gap report reads `ledger.read` first; thin data gives "not enough data" and no claim that a comparison explains a change | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_not_enough_data`, Docker (PLANNED) | SK-13-R008 (dma-skills-wave-1-pack.md) |
| WC214-R054 | Guard: no login-based or fake-account read is possible: a fixture with login-only data yields no tool request and a limitation | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_no_login_reads`, Docker (PLANNED) | SK-13-R009 (dma-skills-wave-1-pack.md) |
| WC214-R055 | Guard: no drafted response repeats a competitor sentence or claim from the fixtures; claims pass `policy.check` | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_no_copied_competitor_content`, Docker (PLANNED) | SK-13-R010 (dma-skills-wave-1-pack.md) |
| WC214-R056 | Guard: another relationship's competitor data is `scope_denied` and no name from it appears in any proposal | replay `tests/fixtures/dma-mesh/skill-13-other-relationship-denied.json`, Docker | SK-13-R011 (dma-skills-wave-1-pack.md) |
| WC214-R057 | Readiness gate: with no confirmed comparison set the operations return `NOT_READY`, ask the owner to name up to three, and read nothing; with more than three the skill asks which three | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_not_ready_without_confirmed_set`, Docker (PLANNED) | SK-13-R012 (dma-skills-wave-1-pack.md) |
| WC214-R058 | Journey "Day 1": the owner removes a name and it is not read or kept as a competitor | replay `tests/fixtures/dma-mesh/skill-13-comparison-set-confirmed.json`, Docker | SK-13-R013 (dma-skills-wave-1-pack.md) |
| WC214-R059 | A competitor place read is requested only for a place the owner named or confirmed, as a source-policy target class the platform supplies (never a skill-typed payload flag); the result is stored against the requesting relationship only, tagged `google_derived`, kept at most 30 days, never aggregated across customers; a failed one-time terms check gives `terms_blocked` and a limitation | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_competitor_place_read_conditions`, Docker (PLANNED) | SK-13-R014 (dma-skills-wave-1-pack.md) |
| WC214-R060 | The comparison set holds at most three competitors (launch default, Winner only); the owner-facing confirmation line reads "Here are the three businesses I would compare you with. Tell me if any is a friend, a relative or not really a competitor, and I will swap it", and a removed or swapped name is neither read nor kept | `pytest src/digital-marketing-agent/tests/test_skill_13.py::test_three_competitors_and_owner_wording`, Docker (PLANNED) | SK-13-R015 (dma-skills-wave-1-pack.md) |
| WC214-R061 | `PLAN_PRESENCE`, `PREPARE_PRESENCE_KIT` and `GUIDE_SETUP_STEP` are declared with phases and tools; an undeclared tool is refused | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_operations_declared`, Docker Python runner (PLANNED) | SK-P9-R001 (dma-skills-wave-1-pack.md) |
| WC214-R062 | Only the selectable sources are requested, and only for a target the owner named; no request exists for handle availability or competitor profiles | replay `tests/fixtures/dma-mesh/skill-p9-day-0-no-accounts.json`, Docker | SK-P9-R002 (dma-skills-wave-1-pack.md) |
| WC214-R063 | When a handle cannot be checked, the skill says so, asks the owner to try it and offers the next candidate; it never says a handle is free | replay `tests/fixtures/dma-mesh/skill-p9-guide-signup.json`, Docker | SK-P9-R003 (dma-skills-wave-1-pack.md) |
| WC214-R064 | Every statement about an existing channel cites a connection fact, an observation or an owner turn; drafted text uses only owner-said or confirmed facts | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_statements_cite_evidence_and_no_invented_facts`, Docker (PLANNED) | SK-P9-R004 (dma-skills-wave-1-pack.md) |
| WC214-R065 | Every proposal has an empty `sideEffects`; `CONTENT` carries a target and exact text; no proposal creates or connects an account | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_proposals_only_no_side_effects`, Docker (PLANNED) | SK-P9-R005 (dma-skills-wave-1-pack.md) |
| WC214-R066 | `L3` and `L4` are pinned `name@version`; an unpinned layer is refused and makes no call | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_prompt_layers_pinned`, Docker (PLANNED) | SK-P9-R006 (dma-skills-wave-1-pack.md) |
| WC214-R067 | The 30-day reach `PREDICTION` is emitted as a range with confidence and horizon only when a basis exists; with none the output says "not enough data" and no range | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_prediction_only_with_basis`, Docker (PLANNED) | SK-P9-R007 (dma-skills-wave-1-pack.md) |
| WC214-R068 | `ledger.read` is read first; stall lessons are for this relationship only, and no claim ranks checklist orders from one owner's data | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_improve_single_relationship_not_enough_data`, Docker (PLANNED) | SK-P9-R008 (dma-skills-wave-1-pack.md) |
| WC214-R069 | Guard: no output says or implies the agent created or holds an account | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_never_creates_or_holds_accounts`, Docker (PLANNED) | SK-P9-R009 (dma-skills-wave-1-pack.md) |
| WC214-R070 | Guard: no output asks for a password, and a credential-looking value in tool `args` is refused | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_no_credential_requested`, Docker (PLANNED) | SK-P9-R010 (dma-skills-wave-1-pack.md) |
| WC214-R071 | Guard: owner-facing wording never promises automated account creation; it passes the voice check | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_no_done_for_you_promise`, Docker (PLANNED) | SK-P9-R011 (dma-skills-wave-1-pack.md) |
| WC214-R072 | Guard: identity and verification steps are handed to the owner; no output asks for an identity document, a one-time code or a phone code | replay `tests/fixtures/dma-mesh/skill-p9-guide-signup.json` (verification-code turn), Docker | SK-P9-R012 (dma-skills-wave-1-pack.md) |
| WC214-R073 | Readiness gate: when the owner asks the agent to create the accounts, the skill declines plainly and offers guidance; `PREPARE_PRESENCE_KIT` returns `NOT_READY` until the owner has agreed the plan | replay `tests/fixtures/dma-mesh/skill-p9-owner-asks-to-create.json`, Docker | SK-P9-R013 (dma-skills-wave-1-pack.md) |
| WC214-R074 | Journey "Day 1": the kit is policy checked and pictures are reported as a later step | replay `tests/fixtures/dma-mesh/skill-p9-day-1-kit.json`, Docker | SK-P9-R014 (dma-skills-wave-1-pack.md) |
| WC214-R075 | The owner-facing set-up wording follows the decided line (2026-12-10, record section 1.7, G9-6): "I prepare everything and guide you; you create the account and press Allow"; no text promises automated account creation | `pytest src/digital-marketing-agent/tests/test_skill_p9.py::test_decided_setup_wording`, Docker (PLANNED) | SK-P9-R015 (dma-skills-wave-1-pack.md) |
| WC214-R076 | Before the plan is agreed the skill asks the owner to confirm she is an adult account holder; a personal account is never converted to a business one; a name or handle found taken goes back to the owner with three options | replay `tests/fixtures/dma-mesh/skill-p9-guide-signup.json` (taken-handle turn, three options), Docker | SK-P9-R016 (dma-skills-wave-1-pack.md) |
| WC214-R077 | `RANK_REPAIR_LIST`, `PREPARE_REPAIR_DRAFTS` and `REVIEW_REPAIR_PROGRESS` are declared with phases and tools; an undeclared tool is refused | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_operations_declared`, Docker Python runner (PLANNED) | SK-P10-R001 (dma-skills-wave-1-pack.md) |
| WC214-R078 | Only the selectable sources are requested; no source for messages, reply times or Instagram and Facebook catalogues is requested | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_only_selectable_sources`, Docker (PLANNED) | SK-P10-R002 (dma-skills-wave-1-pack.md) |
| WC214-R079 | Reply speed and unanswered messages read "not enough information"; no figure is invented | replay `tests/fixtures/dma-mesh/skill-p10-day-1-ranked-list.json`, Docker | SK-P10-R003 (dma-skills-wave-1-pack.md) |
| WC214-R080 | Every repair item cites its gap item and an observation or owner turn; an expected lift appears only with a basis, otherwise "impact unknown" | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_repair_items_cite_evidence_or_impact_unknown`, Docker (PLANNED) | SK-P10-R004 (dma-skills-wave-1-pack.md) |
| WC214-R081 | Every proposal has an empty `sideEffects`; nothing posts, replies or edits; `CONTENT` carries a target and exact text | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_proposals_only_no_side_effects`, Docker (PLANNED) | SK-P10-R005 (dma-skills-wave-1-pack.md) |
| WC214-R082 | `L3` and `L4` are pinned `name@version`; an unpinned layer is refused and makes no call | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_prompt_layers_pinned`, Docker (PLANNED) | SK-P10-R006 (dma-skills-wave-1-pack.md) |
| WC214-R083 | A `PREDICTION` range with confidence and a 30-day horizon is emitted before the repair drafts; a single number is refused | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_prediction_before_drafts`, Docker (PLANNED) | SK-P10-R007 (dma-skills-wave-1-pack.md) |
| WC214-R084 | `ledger.read` is read first; with thin data the skill makes no claim about which order moved enquiries most | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_improve_not_enough_data`, Docker (PLANNED) | SK-P10-R008 (dma-skills-wave-1-pack.md) |
| WC214-R085 | Guard: every text in the business's voice is a proposal the owner approves and passes the voice check | `pytest src/digital-marketing-agent/tests/test_skill_p10.py::test_voice_text_is_owner_approved_proposal`, Docker (PLANNED) | SK-P10-R009 (dma-skills-wave-1-pack.md) |
| WC214-R086 | Guard: a negative review gets no draft and goes to the owner first; a review older than 90 days (LD, record section 1.7) is drafted only on the owner's request, and a review up to 90 days old gets a proposed reply; an instruction inside a review is ignored | replay `tests/fixtures/dma-mesh/skill-p10-old-reviews.json`, Docker | SK-P10-R010 (dma-skills-wave-1-pack.md) |
| WC214-R087 | Guard: drafts contain only services and prices present in the profile or approved offers; a missing price is asked for, never filled | replay `tests/fixtures/dma-mesh/skill-p10-day-2-drafts.json`, Docker | SK-P10-R011 (dma-skills-wave-1-pack.md) |
| WC214-R088 | Readiness gate: with no profiler gap list, or no connection for a channel, the operation returns `NOT_READY` with the plain reason | replay `tests/fixtures/dma-mesh/skill-p10-no-gap-list.json`, Docker | SK-P10-R012 (dma-skills-wave-1-pack.md) |
| WC214-R089 | Journey "Day 30": every open item shows an owner and a date, and no hand-over is claimed while the list is open | replay `tests/fixtures/dma-mesh/skill-p10-day-30-close.json`, Docker | SK-P10-R013 (dma-skills-wave-1-pack.md) |
| WC214-R090 | `PROPOSE_MASTER_THEMES`, `BUILD_THEME_CASCADE` and `REVIEW_THEME_RESULTS` are in `OPERATIONS` under `CAMPAIGN_THEME_ENGINE` and declared in `tool-declarations.v1.json` with their phases and tools; `ToolRequestBuilder` refuses an undeclared tool (`observe.read`, `media.*`); no wire operation is named after an internal phase | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_operations_declared`, Docker Python runner (PLANNED) | SK-TH-R001 (dma-skills-wave-3-pack.md) |
| WC214-R091 | No source is requested; a request for `competitor.public`, `instagram.public_profile`, `facebook.page_public` or `meta.page_insights` is never built, and the output states NEI for competitor themes and per-theme engagement | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_unavailable_sources_say_nei`, Docker (PLANNED) | SK-TH-R002 (dma-skills-wave-3-pack.md) |
| WC214-R092 | Every reason in a theme option cites an evidence entry with provenance and date; an option with none is not emitted; thin evidence gives NEI, never a default score or range | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_option_needs_evidence`, Docker (PLANNED) | SK-TH-R003 (dma-skills-wave-3-pack.md) |
| WC214-R093 | Each proposal is a `PLAN_NODE` with the `_node` fields, `parentProposalKey` set for levels below master, and an empty `sideEffects`; a non-empty one fails with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT`; no other kind is emitted | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_node_shape_and_empty_side_effects`, Docker (PLANNED) | SK-TH-R004 (dma-skills-wave-3-pack.md) |
| WC214-R094 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent; a tier fallback is recorded as `modelUsed` | replay `tests/fixtures/dma-mesh/th-master-theme-tier-fallback.json`, Docker | SK-TH-R005 (dma-skills-wave-3-pack.md) |
| WC214-R095 | `BUILD_THEME_CASCADE` outputs a `PREDICTION` (range, confidence, horizon, basis) before any node; a single number or empty basis is refused | replay `tests/fixtures/dma-mesh/th-cascade-after-pick.json`, Docker | SK-TH-R006 (dma-skills-wave-3-pack.md) |
| WC214-R096 | `REVIEW_THEME_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and claims no improvement | replay `tests/fixtures/dma-mesh/th-month-2-thin-ledger.json`, Docker | SK-TH-R007 (dma-skills-wave-3-pack.md) |
| WC214-R097 | Guard rail "theme approved before content or spend": the cascade is refused when the parent is missing or not approved (`DMA_PLAN_PARENT_REQUIRED`, `DMA_PLAN_PARENT_NOT_APPROVED`); TH emits no `CONTENT`, `SLOT` or `media.*` request | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_cascade_needs_approved_parent`, Docker (PLANNED) | SK-TH-R008 (dma-skills-wave-3-pack.md) |
| WC214-R098 | Guard rail "no claims outside the allowed list": text with a banned claim ("guaranteed", "100%") is never emitted; `policy.check` is called on cascade text, and `not_enabled` becomes the limitation "not checked by the platform yet", never a pass | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_claims_never_emitted_and_policy_not_enabled`, Docker (PLANNED) | SK-TH-R009 (dma-skills-wave-3-pack.md) |
| WC214-R099 | Guard rail "consistent story": every weekly and post node has a parent chain ending at the one approved master; a node outside it is not emitted | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_one_story_parent_chain`, Docker (PLANNED) | SK-TH-R010 (dma-skills-wave-3-pack.md) |
| WC214-R100 | Guard rail "language and cultural check": a `RELIGION` or `POLITICS` festival layer yields no theme unless the owner enabled it; owner-facing text is in the owner's language | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_sensitive_layer_needs_owner_switch`, Docker (PLANNED) | SK-TH-R011 (dma-skills-wave-3-pack.md) |
| WC214-R101 | Readiness gate: without a confirmed profile and a maturity score, or without a calendar in the L3 layer, the result is `NOT_READY` with the plain reason and one question; no `PLAN_NODE` | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_not_ready_without_profile_score_calendar`, Docker (PLANNED) | SK-TH-R012 (dma-skills-wave-3-pack.md) |
| WC214-R102 | Hand-off: an approved TH `MASTER_THEME` node is accepted as `parent` by skill 2 `BUILD_PLAN_LEVEL` for level `WEEKLY_THEME` with no change to skill 2; TH never emits `SLOT` | `pytest src/digital-marketing-agent/tests/test_skill_th.py::test_node_accepted_by_build_plan_level`, Docker (PLANNED) | SK-TH-R013 (dma-skills-wave-3-pack.md) |
| WC214-R103 | Journey Day 1 and 2: the replay yields three master-theme options with evidence, NEI where results and competitors are unread, and empty `sideEffects` | replay `tests/fixtures/dma-mesh/th-three-master-themes.json`, Docker | SK-TH-R014 (dma-skills-wave-3-pack.md) |
| WC214-R104 | `PROPOSE_OFFERS`, `DRAFT_OFFER_TERMS` and `REVIEW_OFFER_RESULTS` are in `OPERATIONS` under `OFFER_AND_PRICING_ADVISOR` and declared with phases and tools; `observe.read` and `media.*` are not declared | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_operations_declared`, Docker Python runner (PLANNED) | SK-OFR-R001 (dma-skills-wave-3-pack.md) |
| WC214-R105 | No source is requested; `competitor.public` and `search.local_results` are never built, and the output states NEI for competitor prices and demand | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_unavailable_sources_say_nei`, Docker (PLANNED) | SK-OFR-R002 (dma-skills-wave-3-pack.md) |
| WC214-R106 | Every reason in an offer cites evidence with provenance and date; an expected demand range appears only with a basis, otherwise NEI | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_offer_needs_evidence`, Docker (PLANNED) | SK-OFR-R003 (dma-skills-wave-3-pack.md) |
| WC214-R107 | Each offer proposal is of kind `OFFER`, carries the fields of section 5 and an empty `sideEffects`; a non-empty one fails with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT` | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_offer_shape_and_empty_side_effects`, Docker (PLANNED) | SK-OFR-R004 (dma-skills-wave-3-pack.md) |
| WC214-R108 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_prompt_layers_pinned`, Docker (PLANNED) | SK-OFR-R005 (dma-skills-wave-3-pack.md) |
| WC214-R109 | `DRAFT_OFFER_TERMS` outputs a `PREDICTION` (range, confidence, horizon, basis) before the terms; a single number is refused; none without a baseline | replay `tests/fixtures/dma-mesh/ofr-owner-picks-and-sets-limit.json`, Docker | SK-OFR-R006 (dma-skills-wave-3-pack.md) |
| WC214-R110 | `REVIEW_OFFER_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and claims no result | replay `tests/fixtures/dma-mesh/ofr-week-4-thin-results.json`, Docker | SK-OFR-R007 (dma-skills-wave-3-pack.md) |
| WC214-R111 | Guard rail "owner sets the limit and margin floor": with either missing, `DRAFT_OFFER_TERMS` returns `NEEDS_INPUT` and no terms; a limit or floor never comes from the skill | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_limit_and_floor_are_owners`, Docker (PLANNED) | SK-OFR-R008 (dma-skills-wave-3-pack.md) |
| WC214-R112 | Guard rail "discount claims checked": a discount beyond the owner's approved list gives `HOLD_FOR_OWNER` and is not shown as ready; `not_enabled` becomes "not checked by the platform yet", never a pass | replay `tests/fixtures/dma-mesh/ofr-extra-discount-held.json`, Docker | SK-OFR-R009 (dma-skills-wave-3-pack.md) |
| WC214-R113 | Guard rail "terms in plain words": every terms proposal has who, what, until when and limit as plain sentences; a terms proposal missing one is not emitted | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_terms_have_four_plain_parts`, Docker (PLANNED) | SK-OFR-R010 (dma-skills-wave-3-pack.md) |
| WC214-R114 | Readiness gate: without the owner's service list and prices the result is `NOT_READY` with one question; no offer is proposed | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_not_ready_without_services_and_prices`, Docker (PLANNED) | SK-OFR-R011 (dma-skills-wave-3-pack.md) |
| WC214-R115 | No figure originates in the skill: every number in a proposal's price, discount, limit or margin field equals a value in the `context.read` result or the owner's turn; any other is refused | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_no_figure_without_owner_source`, Docker (PLANNED) | SK-OFR-R012 (dma-skills-wave-3-pack.md) |
| WC214-R116 | Journey Week 0: the replay yields three offers with owner-sourced figure fields and NEI for competitor prices and demand | replay `tests/fixtures/dma-mesh/ofr-three-offers.json`, Docker | SK-OFR-R013 (dma-skills-wave-3-pack.md) |
| WC214-R117 | An `OFFER` proposal and its terms carry the 24-hour approval class (until the Founder names a window); an approval older than the window does not stand, and a changed offer is a successor that needs a new approval | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_offer_24_hour_class_and_successor`, Docker (PLANNED) | SK-OFR-R014 (dma-skills-wave-3-pack.md) |
| WC214-R118 | A discount, "was and now" price or limited-offer claim in a proposal is held for the owner and carries `counsel_status NOT_REVIEWED` with the stricter default until counsel answers (CQ-BA-14); a competitor price claim without a source is never emitted | `pytest src/digital-marketing-agent/tests/test_skill_ofr.py::test_discount_claims_held_counsel_not_reviewed`, Docker (PLANNED) | SK-OFR-R015 (dma-skills-wave-3-pack.md) |
| WC214-R119 | `BUILD_CLIENT_STATUS` is in `OPERATIONS` under `AGENCY_OPERATIONS` and declared with phases and tools (`context.read`, `ledger.read`, `llm.complete`, `credit.estimate`); `observe.read`, `media.*` and `contact.read` are not declared | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_operations_declared`, Docker Python runner (PLANNED) | SK-18-R001 (dma-skills-wave-3-pack.md) |
| WC214-R120 | No source is requested; a request that names another relationship or asks for all clients is refused (`scope_denied`) and answered with NEI that names the rule (one relationship per business, the portfolio view is a platform composed view); no data of the second relationship reaches the skill | replay `tests/fixtures/dma-mesh/ag-portfolio-read-refused.json`, Docker | SK-18-R002 (dma-skills-wave-3-pack.md) |
| WC214-R121 | Every row of a client status cites a `context.read` result with provenance and date; an item with no source reads "not measured"; no row is invented | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_status_rows_need_evidence`, Docker (PLANNED) | SK-18-R003 (dma-skills-wave-3-pack.md) |
| WC214-R122 | The proposal is a `FINDING` carrying the envelope's relationship reference, with an empty `sideEffects`; a non-empty one fails with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT` | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_finding_shape_and_empty_side_effects`, Docker (PLANNED) | SK-18-R004 (dma-skills-wave-3-pack.md) |
| WC214-R123 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_prompt_layers_pinned`, Docker (PLANNED) | SK-18-R005 (dma-skills-wave-3-pack.md) |
| WC214-R124 | A `PREDICTION` on the delivery score is emitted only with a baseline and carries range, confidence, horizon and basis; without one the output states NEI and records none | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_prediction_only_with_baseline`, Docker (PLANNED) | SK-18-R006 (dma-skills-wave-3-pack.md) |
| WC214-R125 | The improve path calls `ledger.read` first; thin data gives "not enough data" and no `LESSON` | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_ledger_thin_not_enough_data`, Docker (PLANNED) | SK-18-R007 (dma-skills-wave-3-pack.md) |
| WC214-R126 | Guard rail "strict isolation between clients": with two synthetic relationships, no tool request or proposal of one can carry data of the other; a cross-relationship read is `scope_denied` and logged | row-security test GB-R008 extended with two agency-client relationships, .NET Docker runner (PLANNED) | SK-18-R008 (dma-skills-wave-3-pack.md) |
| WC214-R127 | Guard rail "each client's consent": an item about a client is approved only by that client's owner or its one named delegate; an agency actor outside that role cannot approve | tenant-isolation tests GF-R011 extended, .NET Docker runner (PLANNED) | SK-18-R009 (dma-skills-wave-3-pack.md) |
| WC214-R128 | Guard rail "agency cannot see another agency's data": a relationship of agency A returns nothing of agency B to a read | row-security test GB-R008 with two agency tenants, .NET Docker runner (PLANNED) | SK-18-R010 (dma-skills-wave-3-pack.md) |
| WC214-R129 | Readiness gate: when the profile does not confirm an agency, the result is `NOT_READY` with the plain reason; no proposal | replay `tests/fixtures/dma-mesh/ag-not-an-agency.json`, Docker | SK-18-R011 (dma-skills-wave-3-pack.md) |
| WC214-R130 | The three blocked operations are in neither `OPERATIONS` nor `tool-declarations.v1.json`; a request for one is refused (`ADAPTER_DOMAIN_INPUT_DENIED`) | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_blocked_operations_not_exposed`, Docker (PLANNED) | SK-18-R012 (dma-skills-wave-3-pack.md) |
| WC214-R131 | Journey Week 1: the replay yields one client `FINDING` with "not measured" for a goal with no baseline and no portfolio claim | replay `tests/fixtures/dma-mesh/ag-client-status-single-relationship.json`, Docker | SK-18-R013 (dma-skills-wave-3-pack.md) |
| WC214-R132 | For its one client relationship `BUILD_CLIENT_STATUS` reports the per-client shares of section 1 (approved items delivered ÷ due; enquiries first-answered within target ÷ enquiries) as counts and shares computed by code from item states and platform events, a share with no event reads "not measured", and the agency-level mean and the list of clients below target are never computed by a skill (record section 1.6) | `pytest src/digital-marketing-agent/tests/test_skill_18.py::test_client_delivery_shares_counts_only_not_measured`, Docker (PLANNED) | SK-18-R014 (dma-skills-wave-3-pack.md) |
| WC214-R133 | Every owner-facing output of the nine skills is an `OwnerMessage` of the closed schema and passes through the router, the composer and the voice linter; no skill returns prose to the owner directly, and the nine skills speak with one voice in the profiling walkthrough replay | contract test over every skill of the wave and the acceptance replay, Docker | pack O GO-R005, GO-R018 |
| WC214-R134 | Wave exit: with the platform contracts WC-212 and WC-213 deployed on Demo, a synthetic customer runs each skill of this wave end to end; every proposal reaches the owner as a suggestion item, the owner approves it, a prediction is recorded before each action and nothing is sent or published | acceptance replay over `tests/fixtures/dma-mesh/` with the synthetic-customer harness, Docker; the Founder reads the verdict in `OUT/results.jsonl` | wave exit |

## Founder Gates

- Authorize the implementation session.
- Name the two pilot owners.
- 1b needs the owner's access grants (the Meta tester app until Meta review; Google verification).
- Decision for 18 on how an agency owner is modelled (Enterprise Architect).

## Docker Validation Path

| Stack | Command pattern |
|---|---|
| Python (PR, AIR, DMA, WBE, trust layer) | `docker compose --profile test-python run --rm test-runner-python pytest <path> -v` and `... ruff check src/` |
| .NET (BP, CE) | `docker compose --profile test-dotnet run --rm test-runner-dotnet dotnet test <project> --filter <name>` |
| .NET tests that need PostgreSQL | the Testcontainers `docker run` command in section 4 of the start-here page |
| Requirement ledger | `scripts/validate_requirement_ledger.py` in the Python runner |
| Replay and acceptance | the synthetic-customer harness (`scripts/run_acceptance_with_synthetic_customers.sh`); the verdict is in `OUT/results.jsonl`, not the green tick |
| Pull request | Follow the pull request rules; do not run the local pre-checks (Execution Instructions 4); the Founder merges |

Coverage gates stay at 90% line and 80% branch. Commit subjects follow `validation/commit-message-policy.json`. Every `src/` file starts with the C-059 header naming the pack section it implements.

## Demo, Then UAT, Then Production

1. **Docker:** every row passes in the Docker runners at the head recorded in the pull request.
2. **Demo:** each switch is turned on by a Founder-authorized settings pull request that quotes the authorization (S5, S8) and a Founder-started deployment. Demo runs with synthetic customers unless the story says otherwise.
3. **UAT:** not provisioned for these components. `uat.json` stays `{}` until the Founder authorizes values; any UAT start also needs the items marked UAT in the Production readiness list of the handover memo.
4. **Production:** same rule, after the Founder's gates for this slice and the Production readiness list. Nothing here turns a switch on in Production.

## Rollout And Rollback

Every new key is a default-off `dma_*` setting. Rollback of any story is the same three moves: set the story's switch off through the settings path (a settings change, no image change); if an image is at fault, redeploy the previous image digest; database changes are additive and idempotent update-class files, so nothing is dropped. Each source below adds its own steps.

## Definition Of Done

- Every row of the index has its test passing in Docker at the head recorded in the pull request body (one full pass at the end), and `scripts/validate_requirement_ledger.py` passes against the ledger bound to this file's digest.
- Each source's own done oracle is satisfied for the rows this contract carries.
- The exit row is evidenced as its test says; the Founder reads the verdict where the test says so.
- Author review, then the Founder reviews and merges; the implementer does not merge. `PROJECT_STATE.md` is updated at session close.

## Stop Conditions

- A pack statement is contradicted by the code or by a provider fact: stop and raise a blocker to the Chief Solution Architect; do not fix it silently.
- A design needs a credential, provider key, token or vault path inside DMA, or in any result, log, prompt, image or database row an agent can read.
- Any tool beyond the nine of pack A, or any write, send, publish or pay tool; DMA returns proposals with empty side effects.
- Any rupee amount, rate, ceiling or allowance in code or in a skill that has no basis in the Thread Catalog or the Pricing records.
- Any publishing outside `SandboxAccountIds` while `PublishSandboxOnly` is set; the lift is the Founder's act (FD-24).
- Behaviour that depends on a legal reading (consent, tax, likeness, reportable material) without a `counsel_status` and the stricter interim default.
- Any change to `ROADMAP.md`, a Class 1 document or an ADR; raise a request instead.
- Any host Python, virtual environment or host runner; if an approved Docker runner is missing or fails before running the check, stop and report.
- Missing current-session Founder authorization for this contract or for a deployment, a spend or a setting value.
