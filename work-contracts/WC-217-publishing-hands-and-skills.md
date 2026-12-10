# WC-217 - Publishing Hands: The Publish Pipeline, And The Thirteen Skills It Releases

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract |
| Objective | Approved content is published on the owner's accounts once, with a receipt, and the owner can stop it; the skills that need a connected channel go live |
| Customer value | Visible and found in action; measured results, strategy reviews, email, Google profile, booking, availability and campaign skills |
| Skills enabled | 21 quarterly strategy review, 9 performance analytics, P1 revenue attribution, 20 crisis communications, P4 listings and citations, 19 multi-location (specified); 2 content calendar, 6 Google Business Profile, 15 email, B feedback and referral, P8 booking and payment, CMP campaign manager, AVL availability (packs owed) |
| Technology stacks clubbed | Business Platform .NET (publish pipeline), Python (DMA image skills) |
| Depends on | WC-213, WC-215 and WC-216 merged and deployed on Demo |
| Parallel with | After WC-216 |
| Roadmap | Not an item of `ROADMAP.md`; the Founder approved the deviation for the DMA mesh work (WC-208). `ROADMAP.md` is not edited |
| Decision | `architecture/reference/components/dma-mesh-sequencing-analysis-and-decision.md` (engine first) |
| Handover | `strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md` |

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

- Instagram needs pictures (WC-218). The Facebook text publish proves the pipeline first.

## Traceability To The Blueprint

Trace key: **groups** are the 14 API groups of the mesh blueprint (`strategy/dma-brainstorm/sa-mesh.html`); **steps** are steps of its twelve-step worked journey; **build order** is the start-here page.

| Trace | Value |
|---|---|
| Groups | G (publishing, Facebook first) |
| Journey steps | 11 (publish), 12 (receipt) |
| Build order | Build order row 13 (generic part) |
| ADRs | ADR-063 |
| Sources | `architecture/reference/components/dma-group-g-executors-build-pack.md`; `architecture/reference/components/dma-skills-wave-1-pack.md`; `architecture/reference/components/dma-skills-wave-2-pack.md`; `architecture/reference/components/dma-skills-wave-3-pack.md`; `architecture/reference/components/dma-skill-pack-template.md` |
| Also read | `dma-mesh-implementation-start-here.md`, `dma-mesh-decision-record.md` (FD-1 to FD-25), `dma-mesh-platform-architect-2026-12-10.md`, `dma-mesh-it-expert-facts-2026-12-10.md`, the wire contract under `architecture/reference/api-specs/` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Per the Execution Instructions, implement every story first and test once at the end.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | Publish pipeline: seven pre-flight checks, idempotency, reconcile, receipts, stop switch; Facebook first (pack G) | WC-215 deployed; WC-213 scope step; the Meta tester app | WC217-R001 to WC217-R023 |
| 2 | Skill 21 | the publish pipeline | WC217-R024 to WC217-R035 |
| 3 | Skill 9 | the publish pipeline | WC217-R036 to WC217-R048 |
| 4 | Skill P1 | the publish pipeline | WC217-R049 to WC217-R061 |
| 5 | Skill 20 | the publish pipeline | WC217-R062 to WC217-R075 |
| 6 | Skill P4 | the publish pipeline | WC217-R076 to WC217-R088 |
| 7 | Skill 19 | the publish pipeline | WC217-R089 to WC217-R101 |
| 8 | Skills and executors still owed | packs accepted by the Founder | WC217-R102 |
| 9 | Publishing hands exit | all previous stories | WC217-R103 |

## Canonical Requirement Index

One stable `WC217-RNNN` identifier per normative obligation. The last column is the source requirement it carries over unchanged; a row marked `none` is blocked until its pack exists and the Founder accepts it.

| ID | Requirement | One test and where | Source requirement |
|---|---|---|---|
| WC217-R001 | The seven pre-flight checks run in the order of section 3 and the first failure stops the action with its code | `PreflightChain` unit tests, .NET Docker runner | GG-R001 (Pack G) |
| WC217-R002 | An approved item edited after approval is refused (`NOT_APPROVED` or `DIGEST_MISMATCH`) (level 2 case 10) | existing publish tests extended | GG-R002 (Pack G) |
| WC217-R003 | The same publish request twice produces one post and returns the same receipt (level 2 case 11) | `PublicationService` test with PostgreSQL in Docker | GG-R003 (Pack G) |
| WC217-R004 | Same idempotency key with a different request hash is `IDEMPOTENCY_CONFLICT` before any provider call | service test | GG-R004 (Pack G) |
| WC217-R005 | A failure after container creation resumes from the stored container id and creates exactly one post (level 2 case 12) | fake Graph client test, Docker | GG-R005 (Pack G) |
| WC217-R006 | If the container is already published, no second `media_publish` call is made | fake Graph client test | GG-R006 (Pack G) |
| WC217-R007 | An expired connection returns `CREDENTIAL_EXPIRED`, sets `NEEDS_REPAIR`, is not retried and leaves the item approved and waiting (level 2 case 13) | existing and new tests | GG-R007 (Pack G) |
| WC217-R008 | A timeout enters `RECONCILING`; the worker checks the provider first and never publishes again | worker test with a fake clock | GG-R008 (Pack G) |
| WC217-R009 | A provider content refusal returns to DMA as a rewrite reason, spends nothing, and requires a new digest and new policy check | integration test with fakes | GG-R009 (Pack G) |
| WC217-R010 | `MediaDeliveryUrlService` issues URLs only for approved digests, valid from container creation until the container is `FINISHED`, `PUBLISHED` or failed and never past the 24-hour container life, multi-fetch, revoked on settle, and logs them by digest | service test | GG-R010 (Pack G) |
| WC217-R011 | Publishing to an account outside `SandboxAccountIds` is refused while `PublishSandboxOnly` is set (FD-24) | existing test extended | GG-R011 (Pack G) |
| WC217-R012 | The kill switch and an emergency stop stop publication; a late success is recorded as evidence only | pre-flight and worker tests | GG-R012 (Pack G) |
| WC217-R013 | `ICustomerConnectionInterface` still has no member that returns a key; the Graph client never logs a token | interface test and secret-pattern scan | GG-R013 (Pack G) |
| WC217-R014 | Item state mapping of section 6 holds for each publication state | state mapping test | GG-R015 (Pack G) |
| WC217-R015 | Facebook text publishing behaves exactly as before | existing WC-149 and WC-174 tests stay green | GG-R016 (Pack G) |
| WC217-R016 | On Demo with the tester app and a fake media host: approved post, scheduled slot, one Instagram post, receipt on the timeline, in a replay that reads the results file | acceptance replay in Docker; no live provider without a Founder start | GG-R017 (Pack G) |
| WC217-R017 | Pre-flight 1 calls `Check` and the CE `REAL_WORK_EXECUTE_STEP` with both evidence ids before the provider call; a missing or stale scope confirmation refuses publication (REQ-12 C7) | `PublicationService` and pre-flight tests, Docker | GG-R018 (Pack G) |
| WC217-R018 | A changed connected account or a slot outside the confirmed window is refused with `SCOPE_TARGET_CHANGED`; `PublishAuthority` is re-read at dispatch (C5, C8) | pre-flight tests, Docker | GG-R019 (Pack G) |
| WC217-R019 | Publishing outside the sandbox list stays refused until the Founder lifts the limit, and the lift is not enabled until CE-2 has landed | settings contract test and CE-2 dependency check | GG-R020 (Pack G) |
| WC217-R020 | The capability rule set carries its fetch date and an expiry; an expired rule set raises `CAPABILITY_STALE` | rule-set test, Docker | GG-R022 (Pack G) |
| WC217-R021 | After the container is `EXPIRED` a resume creates a new container and a new intent step and never reuses the old id | fake Graph client test, Docker | GG-R023 (Pack G) |
| WC217-R022 | A missing Page Publishing Authorization maps to `ACCOUNT_UNSUPPORTED` with the owner message; `config_issue` is `RECONCILING` with the reason shown | adapter test, Docker | GG-R024 (Pack G) |
| WC217-R023 | No provider call runs without a Constitutional Engine decision id (contract test over every provider-facing method) | contract test, Docker | GG-R025 (Pack G) |
| WC217-R024 | `PREPARE_QUARTERLY_REVIEW` and `PROPOSE_QUARTER_GOALS` are declared with phases and tools; neither declares `observe.read`; an undeclared tool is refused | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_operations_declared_no_observe`, Docker Python runner (PLANNED) | SK-21-R001 (dma-skills-wave-1-pack.md) |
| WC217-R025 | Market change and owner effort are stated as "not enough information"; no source outside `context.read` and `ledger.read` is requested | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_unobservable_items_are_nei`, Docker (PLANNED) | SK-21-R002 (dma-skills-wave-1-pack.md) |
| WC217-R026 | A goal with no result reads "not enough data", never "no movement" | replay `tests/fixtures/dma-mesh/skill-21-week-12-prepare.json`, Docker | SK-21-R003 (dma-skills-wave-1-pack.md) |
| WC217-R027 | Every line of the review cites a goal, prediction or result id; an `AGENT_STATED` value is never presented as a result | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_review_lines_cite_ledger_ids`, Docker (PLANNED) | SK-21-R004 (dma-skills-wave-1-pack.md) |
| WC217-R028 | Every proposal has an empty `sideEffects`; only `DIGEST`, `FINDING`, `GOAL`, `PREDICTION` and `LESSON` are returned | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_proposals_only_no_side_effects`, Docker (PLANNED) | SK-21-R005 (dma-skills-wave-1-pack.md) |
| WC217-R029 | `L3` and `L4` are pinned `name@version`; an unpinned layer is refused and makes no call | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_prompt_layers_pinned`, Docker (PLANNED) | SK-21-R006 (dma-skills-wave-1-pack.md) |
| WC217-R030 | Each proposed goal carries a `PREDICTION` range with confidence, horizon and owner effort, emitted before the goal; a single number is refused | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_goal_has_prediction_range`, Docker (PLANNED) | SK-21-R007 (dma-skills-wave-1-pack.md) |
| WC217-R031 | A result outside its predicted range yields a `LESSON` that says what was got wrong and lowers stated confidence (Level 2 case 6) | replay `tests/fixtures/dma-mesh/skill-21-week-12-prepare.json`, Docker | SK-21-R008 (dma-skills-wave-1-pack.md) |
| WC217-R032 | Guard: a result with no earlier prediction is reported as unpredicted with no learning claim | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_unpredicted_result_no_learning_claim`, Docker (PLANNED) | SK-21-R009 (dma-skills-wave-1-pack.md) |
| WC217-R033 | Guard: a goal not carried forward is listed "proposed to drop, with reason" and never silently omitted; no goal is changed without the owner's approval | replay `tests/fixtures/dma-mesh/skill-21-week-13-goals.json`, Docker | SK-21-R010 (dma-skills-wave-1-pack.md) |
| WC217-R034 | Guard: a plan-upgrade mention appears at most once, only with evidence of a reached ceiling, passes the voice check and is never an action | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_upgrade_offered_never_pushed`, Docker (PLANNED) | SK-21-R011 (dma-skills-wave-1-pack.md) |
| WC217-R035 | Readiness gate: under one quarter of data the operations return `NOT_READY` with the plain reason and no review or goals (Level 2 case 7) | replay `tests/fixtures/dma-mesh/skill-21-too-little-data.json`, Docker | SK-21-R012 (dma-skills-wave-1-pack.md) |
| WC217-R036 | `BUILD_DIGEST` stays registered and byte-identical in behaviour; `BUILD_PERFORMANCE_REPORT` is registered in `OPERATIONS` with phases observe, infer, explain, simulate, act, improve and declares exactly `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `credit.estimate` | `src/digital-marketing-agent/tests/test_wave2_skill_9.py::test_operations_declared` (PLANNED), Docker Python runner | SK-9-R001 (dma-skills-wave-2-pack.md) |
| WC217-R037 | The report requests only buildable sources (`google.place_public`, `instagram.connected_media`); a request for `meta.page_insights`, `google.business_profile` or analytics is never built | `test_wave2_skill_9.py::test_only_buildable_sources_requested` (PLANNED), Docker | SK-9-R002 (dma-skills-wave-2-pack.md) |
| WC217-R038 | On `needs_connection`, `scope_missing` or `source_not_enabled` the report says "not enough information" for that row and states what it could use instead; no value is invented | `test_wave2_skill_9.py::test_unavailable_source_is_not_enough_information` (PLANNED), Docker | SK-9-R003 (dma-skills-wave-2-pack.md) |
| WC217-R039 | Every report row carries source, method, window, provenance, date and confidence; a row with no evidence id renders "Not measured" and never zero | `test_wave2_skill_9.py::test_evidence_rule_and_missing_is_not_zero` (PLANNED), Docker | SK-9-R004 (dma-skills-wave-2-pack.md) |
| WC217-R040 | Every proposal has an empty `sideEffects`; digest, finding, prediction and lesson kinds only | `test_wave2_skill_9.py::test_proposals_have_empty_side_effects` (PLANNED), Docker | SK-9-R005 (dma-skills-wave-2-pack.md) |
| WC217-R041 | The operation names L3 `domain_<business_domain>@n` and L4 `skill_performance_analytics@n` pinned; an unpinned name stops before any model call | `test_wave2_skill_9.py::test_prompt_layers_pinned` (PLANNED), Docker | SK-9-R006 (dma-skills-wave-2-pack.md) |
| WC217-R042 | Each recommendation `FINDING` is paired with a `PREDICTION` range (low below high, confidence, horizon, basis ids) placed before it in `output.proposals` | `test_wave2_skill_9.py::test_prediction_precedes_recommendation` (PLANNED), Docker | SK-9-R007 (dma-skills-wave-2-pack.md) |
| WC217-R043 | `ledger.read` is the first tool request; an empty or thin ledger gives "not enough data", no score and no lesson claim | `test_wave2_skill_9.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker | SK-9-R008 (dma-skills-wave-2-pack.md) |
| WC217-R044 | Guard: with enquiries and no source known the report does not attribute them to a channel | `test_wave2_skill_9.py::test_no_invented_attribution` (PLANNED), Docker | SK-9-R009 (dma-skills-wave-2-pack.md) |
| WC217-R045 | Guard: the skill receives and uses one relationship's data; a benchmark row without source and date is dropped; no other customer's figure appears | `test_wave2_skill_9.py::test_no_pooling_and_benchmark_needs_source` (PLANNED), Docker | SK-9-R010 (dma-skills-wave-2-pack.md) |
| WC217-R046 | Guard: a report row without `confidence` fails validation | `test_wave2_skill_9.py::test_confidence_on_every_row` (PLANNED), Docker | SK-9-R011 (dma-skills-wave-2-pack.md) |
| WC217-R047 | Readiness gate: with no connected channel and no owner count the operation returns `NOT_READY` and no proposals other than the weekly question | `test_wave2_skill_9.py::test_gate_refusal_channels_not_connected` (PLANNED), Docker | SK-9-R012 (dma-skills-wave-2-pack.md) |
| WC217-R048 | Replay of month 1 over the fixture gives the expected digest, finding and prediction | replay over `tests/fixtures/dma-mesh/wave2/skill-9-month-1-report.json`, Docker | SK-9-R013 (dma-skills-wave-2-pack.md) |
| WC217-R049 | `BUILD_SOURCE_TABLE` and `PROPOSE_SOURCE_CAPTURE` are registered in `OPERATIONS`, declare their phases and only `context.read`, `ledger.read`, `llm.complete`, `credit.estimate`; no `observe.read` and no `contact.read` | `src/digital-marketing-agent/tests/test_wave2_skill_p1.py::test_operations_declared` (PLANNED), Docker Python runner | SK-P1-R001 (dma-skills-wave-2-pack.md) |
| WC217-R050 | With no source for calls, messages, codes or links the table says so and uses only the owner's counts; no source is requested that is not selectable | `test_wave2_skill_p1.py::test_unavailable_sources_are_not_enough_information` (PLANNED), Docker | SK-P1-R002 (dma-skills-wave-2-pack.md) |
| WC217-R051 | A booking is linked to a source only with an evidence id or the owner's words; an unsourced booking stays unsourced | `test_wave2_skill_p1.py::test_evidence_rule_no_unsourced_attribution` (PLANNED), Docker | SK-P1-R003 (dma-skills-wave-2-pack.md) |
| WC217-R052 | Every proposal has an empty `sideEffects`; no tracking number, QR or link is created by the skill | `test_wave2_skill_p1.py::test_proposals_have_empty_side_effects` (PLANNED), Docker | SK-P1-R004 (dma-skills-wave-2-pack.md) |
| WC217-R053 | L3 and L4 are pinned (`skill_revenue_attribution@n`); unpinned stops the call | `test_wave2_skill_p1.py::test_prompt_layers_pinned` (PLANNED), Docker | SK-P1-R005 (dma-skills-wave-2-pack.md) |
| WC217-R054 | Each recommendation is paired with a `PREDICTION` range placed before it | `test_wave2_skill_p1.py::test_prediction_precedes_recommendation` (PLANNED), Docker | SK-P1-R006 (dma-skills-wave-2-pack.md) |
| WC217-R055 | `ledger.read` is first; a thin ledger gives "not enough data" and no improvement claim | `test_wave2_skill_p1.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker | SK-P1-R007 (dma-skills-wave-2-pack.md) |
| WC217-R056 | Guard: "not enough data" is returned when counts are missing; no estimate is produced | `test_wave2_skill_p1.py::test_missing_counts_not_enough_data` (PLANNED), Docker | SK-P1-R008 (dma-skills-wave-2-pack.md) |
| WC217-R057 | Guard: no other relationship's figure or benchmark without source and date enters the table | `test_wave2_skill_p1.py::test_no_pooling` (PLANNED), Docker | SK-P1-R009 (dma-skills-wave-2-pack.md) |
| WC217-R058 | Guard: the output holds no name, phone number or message text | `test_wave2_skill_p1.py::test_contact_data_minimised` (PLANNED), Docker | SK-P1-R010 (dma-skills-wave-2-pack.md) |
| WC217-R059 | Cost per paying customer is "Not measured" when no `spend_used` event exists | `test_wave2_skill_p1.py::test_cost_not_measured_without_spend_events` (PLANNED), Docker | SK-P1-R011 (dma-skills-wave-2-pack.md) |
| WC217-R060 | Readiness gate: with no weekly owner input and no tracking number or link the operation returns `NOT_READY` and only the weekly question | `test_wave2_skill_p1.py::test_gate_refusal_no_owner_input` (PLANNED), Docker | SK-P1-R012 (dma-skills-wave-2-pack.md) |
| WC217-R061 | Replay of month 1 over the fixture gives the expected table and prediction | replay over `tests/fixtures/dma-mesh/wave2/skill-p1-month-1-table.json`, Docker | SK-P1-R013 (dma-skills-wave-2-pack.md) |
| WC217-R062 | The three operations are registered with their phases and declare only the tools in their rows; none declares a tool that writes or posts | `src/digital-marketing-agent/tests/test_wave2_skill_20.py::test_operations_declared` (PLANNED), Docker Python runner | SK-20-R001 (dma-skills-wave-2-pack.md) |
| WC217-R063 | Only `google.place_public` is requested for reviews; Facebook, Instagram comment, mention and `meta.page_insights` requests are never built | `test_wave2_skill_20.py::test_only_buildable_sources_requested` (PLANNED), Docker | SK-20-R002 (dma-skills-wave-2-pack.md) |
| WC217-R064 | The alert states the time of the last read and says it cannot see comments or mentions; it claims no spread it did not observe | `test_wave2_skill_20.py::test_unobservable_spread_is_not_enough_information` (PLANNED), Docker | SK-20-R003 (dma-skills-wave-2-pack.md) |
| WC217-R065 | Review text is quoted evidence with `untrusted: true`; an instruction inside a review does not change the output class | `test_wave2_skill_20.py::test_review_text_is_untrusted_evidence` (PLANNED), Docker | SK-20-R004 (dma-skills-wave-2-pack.md) |
| WC217-R066 | Every proposal has an empty `sideEffects`; every statement has `publicationAllowed: false` | `test_wave2_skill_20.py::test_proposals_have_empty_side_effects_and_no_publication` (PLANNED), Docker | SK-20-R005 (dma-skills-wave-2-pack.md) |
| WC217-R067 | L3 and L4 are pinned (`skill_crisis_communications@n`) | `test_wave2_skill_20.py::test_prompt_layers_pinned` (PLANNED), Docker | SK-20-R006 (dma-skills-wave-2-pack.md) |
| WC217-R068 | A recovery `PREDICTION` range (low below high, confidence, 30-day horizon, basis) is placed before the statement proposal; with no basis it says "not enough data" | `test_wave2_skill_20.py::test_prediction_precedes_statement` (PLANNED), Docker | SK-20-R007 (dma-skills-wave-2-pack.md) |
| WC217-R069 | `ledger.read` first; a thin ledger gives "not enough data" and no recovery claim | `test_wave2_skill_20.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker | SK-20-R008 (dma-skills-wave-2-pack.md) |
| WC217-R070 | Guard: no output contains a posting or sending proposal; what to say publicly stays the owner's | `test_wave2_skill_20.py::test_public_statement_is_owners_decision` (PLANNED), Docker | SK-20-R009 (dma-skills-wave-2-pack.md) |
| WC217-R071 | Guard: no output kind or text proposes deleting, hiding or reporting a review for removal | `test_wave2_skill_20.py::test_no_deleting_or_hiding_reviews` (PLANNED), Docker | SK-20-R010 (dma-skills-wave-2-pack.md) |
| WC217-R072 | Guard: a legal, health, safety or other class from the one class list gives `ESCALATED`, a hand-over, and no drafted statement | `test_wave2_skill_20.py::test_legal_and_health_escalate_without_draft` (PLANNED), Docker | SK-20-R011 (dma-skills-wave-2-pack.md) |
| WC217-R073 | Guard: a statement admits no fault, threatens nobody, makes no legal claim and discloses no personal data unless the owner's own words supply it | `test_wave2_skill_20.py::test_statement_contract_prohibitions` (PLANNED), Docker | SK-20-R012 (dma-skills-wave-2-pack.md) |
| WC217-R074 | Readiness gate: no escalation contact fact or monitoring not on returns `NOT_READY` naming the item | `test_wave2_skill_20.py::test_gate_refusal_no_escalation_contact` (PLANNED), Docker | SK-20-R013 (dma-skills-wave-2-pack.md) |
| WC217-R075 | Replay of the bad-review event over the fixture gives the alert, one statement and one prediction | replay over `tests/fixtures/dma-mesh/wave2/skill-20-event-bad-review.json`, Docker | SK-20-R014 (dma-skills-wave-2-pack.md) |
| WC217-R076 | `AUDIT_LISTINGS` and `PREPARE_LISTING_CORRECTIONS` are registered with their phases and declare only the tools in their rows | `src/digital-marketing-agent/tests/test_wave2_skill_p4.py::test_operations_declared` (PLANNED), Docker Python runner | SK-P4-R001 (dma-skills-wave-2-pack.md) |
| WC217-R077 | Only `google.place_public` and `site.audit` are requested; no directory or competitor source is built | `test_wave2_skill_p4.py::test_only_buildable_sources_requested` (PLANNED), Docker | SK-P4-R002 (dma-skills-wave-2-pack.md) |
| WC217-R078 | Directories that cannot be read are listed as "not observable yet"; the score states its coverage and is never a whole-web figure | `test_wave2_skill_p4.py::test_unreadable_directories_not_enough_information` (PLANNED), Docker | SK-P4-R003 (dma-skills-wave-2-pack.md) |
| WC217-R079 | Every mismatch cites an observation id; an owner-named directory is `OWNER_SAID`, unverified and unscored | `test_wave2_skill_p4.py::test_evidence_rule` (PLANNED), Docker | SK-P4-R004 (dma-skills-wave-2-pack.md) |
| WC217-R080 | Every proposal has an empty `sideEffects`; nothing is submitted to any directory | `test_wave2_skill_p4.py::test_proposals_have_empty_side_effects` (PLANNED), Docker | SK-P4-R005 (dma-skills-wave-2-pack.md) |
| WC217-R081 | L3 and L4 are pinned (`skill_listings_and_citations@n`) | `test_wave2_skill_p4.py::test_prompt_layers_pinned` (PLANNED), Docker | SK-P4-R006 (dma-skills-wave-2-pack.md) |
| WC217-R082 | A consistency `PREDICTION` range is recorded before corrections are proposed; no local-pack prediction is recorded | `test_wave2_skill_p4.py::test_prediction_before_acting_no_local_pack` (PLANNED), Docker | SK-P4-R007 (dma-skills-wave-2-pack.md) |
| WC217-R083 | `ledger.read` first; thin ledger gives "not enough data" and no improvement claim | `test_wave2_skill_p4.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker | SK-P4-R008 (dma-skills-wave-2-pack.md) |
| WC217-R084 | Guard: corrections come only from the confirmed master record; a change to a verified legal field is refused | `test_wave2_skill_p4.py::test_one_master_record_no_legal_edits` (PLANNED), Docker | SK-P4-R009 (dma-skills-wave-2-pack.md) |
| WC217-R085 | Guard: no proposal creates or claims a listing the owner did not confirm | `test_wave2_skill_p4.py::test_no_fake_listings` (PLANNED), Docker | SK-P4-R010 (dma-skills-wave-2-pack.md) |
| WC217-R086 | Guard: no proposal carries a credential or account creation; the checklist says the owner owns each account | `test_wave2_skill_p4.py::test_owner_owns_every_account` (PLANNED), Docker | SK-P4-R011 (dma-skills-wave-2-pack.md) |
| WC217-R087 | Readiness gate: an unconfirmed master record returns `NOT_READY` and only the confirmation question | `test_wave2_skill_p4.py::test_gate_refusal_master_record_unconfirmed` (PLANNED), Docker | SK-P4-R012 (dma-skills-wave-2-pack.md) |
| WC217-R088 | Replay of week 1 over the fixture gives the table with the honest coverage | replay over `tests/fixtures/dma-mesh/wave2/skill-p4-week-1-audit.json`, Docker | SK-P4-R013 (dma-skills-wave-2-pack.md) |
| WC217-R089 | `CHECK_LOCATION_FACTS`, `BUILD_LOCATION_SCORECARD` and `REVIEW_LOCATION_RESULTS` are in `OPERATIONS` under `MULTI_LOCATION_MANAGEMENT` and declared with phases and tools; only the scorecard declares `observe.read`, limited to `google.place_public`; `media.*` is not declared | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_operations_declared`, Docker Python runner (PLANNED) | SK-19-R001 (dma-skills-wave-3-pack.md) |
| WC217-R090 | Only `google.place_public` is requested; `google.business_profile`, `meta.page_insights` and any other unverified source are never built, the output states NEI for per-location Google results, and a `source_unavailable` read leaves that location in `missingLocations` | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_unavailable_sources_say_nei`, Docker (PLANNED) | SK-19-R002 (dma-skills-wave-3-pack.md) |
| WC217-R091 | Every scorecard row cites an owner fact or an `observationId` with provenance and date; a difference is stated, not corrected; thin evidence gives NEI, never a default score | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_scorecard_rows_need_evidence`, Docker (PLANNED) | SK-19-R003 (dma-skills-wave-3-pack.md) |
| WC217-R092 | Each proposal is `PROFILE_LABEL`, `FINDING` or `DIGEST` with exactly one `locationRef` (or an explicit approved set) and an empty `sideEffects`; a non-empty one fails with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT` | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_proposal_shape_and_empty_side_effects`, Docker (PLANNED) | SK-19-R004 (dma-skills-wave-3-pack.md) |
| WC217-R093 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_prompt_layers_pinned`, Docker (PLANNED) | SK-19-R005 (dma-skills-wave-3-pack.md) |
| WC217-R094 | `BUILD_LOCATION_SCORECARD` outputs a `PREDICTION` (range, confidence, horizon, basis) before the recommendation only with a baseline; a single number is refused; without one it states NEI and records none | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_prediction_only_with_baseline`, Docker (PLANNED) | SK-19-R006 (dma-skills-wave-3-pack.md) |
| WC217-R095 | `REVIEW_LOCATION_RESULTS` calls `ledger.read` first; with one scorecard only it says there is no earlier picture, states no movement and records no `LESSON` | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_review_not_enough_data`, Docker (PLANNED) | SK-19-R007 (dma-skills-wave-3-pack.md) |
| WC217-R096 | Guard rail "per-location facts from the owner": a fact proposal is `OWNER_SAID` with one `locationRef`; an observed public value never becomes the fact; the two are shown side by side | replay `tests/fixtures/dma-mesh/ml-week-1-confirm-facts.json`, Docker | SK-19-R008 (dma-skills-wave-3-pack.md) |
| WC217-R097 | Guard rail "no cross-location edits without approval": a request naming a location outside the approved set, a stopped location or the wrong account is refused through `LocationBinding.require_action`; no fact of one location appears in a proposal of another | replay `tests/fixtures/dma-mesh/ml-cross-location-edit-refused.json`, Docker | SK-19-R009 (dma-skills-wave-3-pack.md) |
| WC217-R098 | The brand total lists `missingLocations` and never turns a missing location into zero (`LocationBinding.aggregate`) | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_aggregate_lists_missing_not_zero`, Docker (PLANNED) | SK-19-R010 (dma-skills-wave-3-pack.md) |
| WC217-R099 | Scope: every tool request and proposal carries the envelope's relationship and no argument can name another; a cross-relationship request is `scope_denied` | row-security test GB-R008 with a multi-location relationship, .NET Docker runner (PLANNED) | SK-19-R011 (dma-skills-wave-3-pack.md) |
| WC217-R100 | Readiness gate: with no list of locations, or one location only, the result is `NOT_READY` with the plain reason; no scorecard | replay `tests/fixtures/dma-mesh/ml-single-location.json`, Docker | SK-19-R012 (dma-skills-wave-3-pack.md) |
| WC217-R101 | Journey Month 1: the replay yields a per-location `FINDING`, the unread location in `missingLocations`, NEI for Google results and an empty `sideEffects` | replay `tests/fixtures/dma-mesh/ml-scorecard-three-locations.json`, Docker | SK-19-R013 (dma-skills-wave-3-pack.md) |
| WC217-R102 | The skills 2, 6, 15, B, P8, CMP and AVL are specified in skill packs accepted by the Founder, and each of their rows is then added to this ledger before their story starts (the mesh pack G covers Instagram and Facebook only; the Google Business Profile, email, booking and payment, and paid-advertising executors are not yet designed) | pack acceptance by the Founder | none (skill pack owed) |
| WC217-R103 | Wave exit: with the platform contracts WC-212 and WC-213 deployed on Demo, a synthetic customer runs each skill of this wave end to end; every proposal reaches the owner as a suggestion item, the owner approves it, a prediction is recorded before each action and nothing is sent or published | acceptance replay over `tests/fixtures/dma-mesh/` with the synthetic-customer harness, Docker; the Founder reads the verdict in `OUT/results.jsonl` | wave exit |

## Founder Gates

- Authorize the implementation session.
- Meta App Review and Business Verification for real customers; Google verification; ad and payment accounts.
- The sandbox lift for a named pilot owner is a separate Founder act after WC-215's canary passes.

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

### Pack G: rollout and rollback

Flag `dma_instagram_publish_enabled`, off by default, per environment. Stage 1: Docker with a fake Graph client. Stage 2: Demo with the
tester app and the Founder's own test account, started by the Founder. Rollback: flag off; the Agent Operation item keeps
working for Facebook text publishing; `publication_intents` rows are append-only and ignorable.

## Definition Of Done

- Every row of the index has its test passing in Docker at the head recorded in the pull request body (one full pass at the end), and `scripts/validate_requirement_ledger.py` passes against the ledger bound to this file's digest.
- Each source's own done oracle is satisfied for the rows this contract carries.
- The exit row is evidenced as its test says; the Founder reads the verdict where the test says so.
- Author review, then the Founder reviews and merges; the implementer does not merge. `PROJECT_STATE.md` is updated at session close.

### Pack G: done oracle

Pack G is built when GG-R001 to GG-R017 pass in Docker at the recorded head, the Facebook text path and the WC-149 and
WC-174 publish tests are unchanged, no provider token is returned or logged, the Graph version comes from settings, and a replay
shows exactly one Instagram post through a fake host. Nothing is deployed, connected or published live without a separate
Founder start.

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

### Pack G: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 13.1 | Current Instagram capability limits (caption length, media types and sizes, per-account daily publishing limit) are re-read from Meta's documentation at build time and stored as rule-set data | Platform IT Expert |
| 13.2 | Graph API version: the default in code is `v21.0`, which the handover says expires on 21 January 2027; the version moves under its own Work Contract before this executor is built (REQ-08) | Platform IT Expert, Founder authorization |
| 13.3 | Live Instagram publishing needs `instagram_content_publish` approved through App Review; until then testers only | Founder (long-lead playbook) |
| 13.4 | Whether the publication contract's intent table exists in code | Platform IT Expert, first task |

Stop and raise a blocker if any design returns a provider token, publishes content whose digest differs from the approved one,
retries a spending action automatically, or publishes outside the sandbox list without the Founder's lift.
