# WC-217 - Publishing Hands: The Publish Pipeline, The Google Profile And Booking Executors, And The Ten Skills They Release

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
| Evidence status | Authority APPROVED in part; Implementation PARTIAL (PRs #718, #724, #725); Verification PARTIAL; deployment not witnessed |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract |
| Objective | Approved content is published on the owner's accounts once, with a receipt, and the owner can stop it; the skills that need a connected channel go live |
| Customer value | Measured results, strategy reviews, the content calendar, Google profile, listings, booking, availability, crisis and multi-location skills |
| Skills enabled | 21 quarterly strategy review, 9 performance analytics, P1 revenue attribution, 20 crisis communications, P4 listings and citations, 19 multi-location, 2 content calendar, 6 Google Business Profile, P8 booking and payment, AVL availability |
| Technology stacks clubbed | Business Platform .NET (publish pipeline, executors), Python (DMA image skills) |
| Depends on | WC-213, WC-215 and WC-216 merged and deployed on Demo |
| Parallel with | After WC-216 |
| Roadmap | Not an item of `ROADMAP.md`; the Founder approved the deviation for the DMA mesh work (WC-208). `ROADMAP.md` is not edited |
| Decision | `architecture/reference/components/dma-mesh-sequencing-analysis-and-decision.md` (engine first) |
| Handover | `strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md` |

### Status note (2026-12-22, Platform IT Expert, WC-225 Story 0)

The Status row below is the text written at authoring time and is kept. Evidence-supported status by dimension:

| Dimension | Value | Evidence |
|---|---|---|
| Authority | APPROVED (roadmap deviation for the DMA mesh work, WC-208, only) | Record Control Roadmap row; no current-session authorisation of this contract found in the repo |
| Implementation | PARTIAL | Ledger rows: 192 PASS, 3 PLANNED, 5 BLOCKED |
| Merge | MERGED (PRs #718, #724, #725) | Delivery ledger; attribution is rule-derived from commit and branch text, not proof of completion |
| Deployment | NOT_WITNESSED | Contract depends on WC-215 and WC-216 deployed on Demo; no deployment run or read-back is named |
| Verification | PARTIAL | 192 of 200 ledger rows PASS; the rest are open or blocked |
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

- Instagram needs pictures (WC-218). The Facebook text publish proves the pipeline first.
- Skills 15, B and CMP are released later (consent arrives with WC-219; CMP needs a channel skill from WC-218).

## Traceability To The Blueprint

Trace key: **groups** are the 14 API groups of the mesh blueprint (`strategy/dma-brainstorm/sa-mesh.html`); **steps** are steps of its twelve-step worked journey; **build order** is the start-here page.

| Trace | Value |
|---|---|
| Groups | G (publishing, Facebook first), executors E1 Google Business Profile and E4 booking and payment |
| Journey steps | 11 (publish), 12 (receipt) |
| Build order | Build order row 13 (generic part); executors pack E1, E4 |
| ADRs | ADR-063, ADR-067 |
| Sources | `architecture/reference/components/dma-group-g-executors-build-pack.md`; `architecture/reference/components/dma-group-h-connections-build-pack.md`; `architecture/reference/components/dma-executors-pack.md`; `architecture/reference/components/dma-skills-wave-1-pack.md`; `architecture/reference/components/dma-skills-wave-2-pack.md`; `architecture/reference/components/dma-skills-wave-3-pack.md`; `architecture/reference/components/dma-skills-wave-4-pack.md`; `architecture/reference/components/dma-skill-pack-template.md` |
| Also read | `dma-mesh-implementation-start-here.md`, `dma-mesh-decision-record.md` (FD-1 to FD-25), `dma-mesh-platform-architect-2026-12-10.md`, `dma-mesh-it-expert-facts-2026-12-10.md`, the wire contract under `architecture/reference/api-specs/` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Per the Execution Instructions, implement every story first and test once at the end.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | Publish pipeline: seven pre-flight checks, idempotency, reconcile, receipts, stop switch; Facebook first (pack G) | WC-215 deployed; WC-213 scope step; the Meta tester app | WC217-R001 to WC217-R026 |
| 2 | Google connection (pack H, first) and the Google Business Profile executor (executors pack E1) | the publish pipeline; custody keep-or-exit decision and Google verification (Founder); no live Google token before the decision | WC217-R027 to WC217-R045 |
| 3 | Booking and payment executor (executors pack E4) | the publish pipeline; the merchant account decision and Razorpay live keys (Founder) | WC217-R046 to WC217-R060 |
| 4 | Skill 21 | the publish pipeline and the executors | WC217-R061 to WC217-R073 |
| 5 | Skill 9 | the publish pipeline and the executors | WC217-R074 to WC217-R087 |
| 6 | Skill P1 | the publish pipeline and the executors | WC217-R088 to WC217-R101 |
| 7 | Skill 20 | the publish pipeline and the executors | WC217-R102 to WC217-R116 |
| 8 | Skill P4 | the publish pipeline and the executors | WC217-R117 to WC217-R129 |
| 9 | Skill 19 | the publish pipeline and the executors | WC217-R130 to WC217-R144 |
| 10 | Skill 2 | the publish pipeline and the executors | WC217-R145 to WC217-R159 |
| 11 | Skill 6 | the publish pipeline and the executors | WC217-R160 to WC217-R173 |
| 12 | Skill P8 | the publish pipeline and the executors | WC217-R174 to WC217-R186 |
| 13 | Skill AVL | the publish pipeline and the executors | WC217-R187 to WC217-R199 |
| 14 | Publishing hands exit | all previous stories | WC217-R200 |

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
| WC217-R011 | Publishing to a target outside the allow-list of its family is refused with `SANDBOX_ONLY` while the family's `SandboxGuard` is on; for `META_PUBLISH` this is today's `PublishSandboxOnly` and `SandboxAccountIds`, aliased and unchanged (FD-24) | existing test extended | GG-R011 (Pack G) |
| WC217-R012 | The kill switch and an emergency stop stop publication; a late success is recorded as evidence only | pre-flight and worker tests | GG-R012 (Pack G) |
| WC217-R013 | No connection interface or family interface has a member that returns a key (U12); the Graph client never logs a token | interface test and secret-pattern scan | GG-R013 (Pack G) |
| WC217-R014 | Item state mapping of section 6 holds for each publication state | state mapping test | GG-R015 (Pack G) |
| WC217-R015 | Facebook text publishing behaves exactly as before | existing WC-149 and WC-174 tests stay green | GG-R016 (Pack G) |
| WC217-R016 | On Demo with the tester app and a fake media host: approved post, scheduled slot, one Instagram post, receipt on the timeline, in a replay that reads the results file | acceptance replay in Docker; no live provider without a Founder start | GG-R017 (Pack G) |
| WC217-R017 | Pre-flight 1 calls `Check` and the CE `REAL_WORK_EXECUTE_STEP` (with its required closed `operation`, U11) with both evidence ids before the provider call; a missing or stale scope confirmation refuses publication (REQ-12 C7); CE denies a missing or unlisted `operation` (CE-4) | `PublicationService` and pre-flight tests, Docker | GG-R018 (Pack G) |
| WC217-R018 | A changed connected account or a slot outside the confirmed window is refused with `SCOPE_TARGET_CHANGED`; `PublishAuthority` is re-read at dispatch (C5, C8) | pre-flight tests, Docker | GG-R019 (Pack G) |
| WC217-R019 | Publishing outside the sandbox list stays refused until the Founder lifts the limit for that family, relationship and environment, and the lift is not enabled until CE-2 has landed, the custody keep-or-exit decision is recorded and a pilot owner is named | settings contract test and CE-2 dependency check | GG-R020 (Pack G) |
| WC217-R020 | The capability rule set carries its fetch date and an expiry; an expired rule set raises `CAPABILITY_STALE` | rule-set test, Docker | GG-R022 (Pack G) |
| WC217-R021 | After the container is `EXPIRED` a resume creates a new container and a new intent step and never reuses the old id | fake Graph client test, Docker | GG-R023 (Pack G) |
| WC217-R022 | A missing Page Publishing Authorization maps to `ACCOUNT_UNSUPPORTED` with the owner message; `config_issue` is `RECONCILING` with the reason shown | adapter test, Docker | GG-R024 (Pack G) |
| WC217-R023 | No provider call runs without a Constitutional Engine decision id (contract test over every provider-facing method); the only exception is the one named safe-direction pause path of U13, present only if the Founder accepts ADR-069 decision 6, and a second test proves no other operation uses it | contract test, Docker | GG-R025 (Pack G) |
| WC217-R024 | Every executor calls `SandboxGuard.Check(family, targetKind, targetRef)` before any provider client; a missing, absent or unreadable setting means the guard is on, and a lift of one family never lifts another | executor contract test over every family, Docker | GG-R026 (Pack G) |
| WC217-R025 | `REAL_WORK_EXECUTE_STEP` carries a required closed `operation` field from the admitted list of U11 and each operation maps to exactly one closed effect class; a missing or unlisted `operation` is denied by `ArtifactBindingEvaluator` (CE-4) | CE evaluator tests and an operation registry test, Docker | GG-R027 (Pack G) |
| WC217-R026 | Each executor family has its own narrow interface over one custody component, and a reflection test over every type of the connections namespace finds no member that returns a key, token, vault path or webhook secret | reflection test, .NET Docker runner | GG-R029 (Pack G) |
| WC217-R027 | `GOOGLE` is one connector family with separate scope groups (Business Profile, Search Console, analytics); a scope group is requested only through an explicit owner step on Google's own screen, never silently, and `invalid_grant` sets `NEEDS_REPAIR` | connection service tests with a fake Google OAuth client, .NET Docker runner | GH-R022 (Pack H) |
| WC217-R028 | Connection facts for `GOOGLE` carry the scope groups granted, `reviewStatus` per scope group (`NOT_SUBMITTED`, `IN_REVIEW`, `VERIFIED`, `TESTING_ONLY`) and `apiAccess` for Business Profile (`QUOTA_0`, `APPROVED`), and never a key, token or vault path | contract test over the response schema and a pattern scan, .NET Docker runner | GH-R023 (Pack H) |
| WC217-R029 | Each Google location is a separate versioned reference inside the one connection, returned in the facts, and the `SandboxGuard` target kind `GBP_LOCATION` is read from it | facts and guard contract test, .NET Docker runner | GH-R024 (Pack H) |
| WC217-R030 | The `GOOGLE` family stores no live token while the custody keep-or-exit decision is not recorded; with the setting off or absent the connect flow refuses (fail closed) | connection service test with the custody setting, .NET Docker runner | GH-R025 (Pack H) |
| WC217-R031 | No Google call runs without a CE decision id; the CE action is `REAL_WORK_EXECUTE_STEP` with a closed `operation` among `gbp.post.create`, `gbp.profile.update`, `gbp.review.reply`, and a missing or unlisted `operation` is denied (CE-4); every method of `IGoogleBusinessClient` is reachable only through the executor path | Contract test with a fake Google client, .NET Docker runner, `GbpExecutorContractTests` | GX-GBP-R001 (dma-executors-pack.md) |
| WC217-R032 | Only the exact approved content is sent: a changed text, value, media digest or review reference is refused (`DIGEST_MISMATCH`) before any call; the profile field set is closed (hours, services list); any other field is `INVALID_REQUEST` | Executor test with fake client | GX-GBP-R002 (dma-executors-pack.md) |
| WC217-R033 | The same request twice produces one post, one edit or one reply and the same receipt; the same key with a different hash is `IDEMPOTENCY_CONFLICT` before any provider call | Service test with PostgreSQL in Docker | GX-GBP-R003 (dma-executors-pack.md) |
| WC217-R034 | A timeout enters `RECONCILING`; the worker reads Google state first and never writes again; an unproven outcome is `OUTCOME_UNKNOWN` and blocks a replacement | Worker test with fake clock and fake client | GX-GBP-R004 (dma-executors-pack.md) |
| WC217-R035 | A profile edit carries the digest of the approved `before` value; if a read just before the write differs, nothing is written and the owner is shown both values (`BEFORE_VALUE_CHANGED`) | Executor test | GX-GBP-R005 (dma-executors-pack.md) |
| WC217-R036 | A review that already has a reply produces no second write and tells the owner (provisional until fact 13 is checked) | Executor test with fake client | GX-GBP-R006 (dma-executors-pack.md) |
| WC217-R037 | Posts, edits and replies are never automatic: an item without both owner acts, or without the per-action-type opt-in, is refused (`SCOPE_CONFIRMATION_MISSING`, `ACTION_OPT_IN_MISSING`); no standing-rule path exists | Pre-flight test | GX-GBP-R007 (dma-executors-pack.md) |
| WC217-R038 | The kill switch and an emergency stop stop dispatch; an unreadable switch is `kill_switch_unknown` and nothing is sent; a late success is recorded as evidence only | Pre-flight and worker tests | GX-GBP-R008 (dma-executors-pack.md) |
| WC217-R039 | `SandboxGuard.Check(GOOGLE_PROFILE, GBP_LOCATION, LocationRef)` runs at pre-flight 5 before any client call; while the guard is on (the default, absent or unreadable means on) a location outside the allow-list is refused (`SANDBOX_ONLY`); the client has no create-location method, so a test or fake listing cannot be made (fact 2) | Settings contract test; client surface test | GX-GBP-R009 (dma-executors-pack.md) |
| WC217-R040 | An `invalid_grant` or expired token returns `CREDENTIAL_EXPIRED`, sets `NEEDS_REPAIR`, is not retried and leaves the item approved and waiting (level 2 case 13) | Executor test | GX-GBP-R010 (dma-executors-pack.md) |
| WC217-R041 | Writes are paced under the provider edit limit; `RATE_LIMITED` is retried once only (it spends nothing), then slips and tells the owner once | Planner and workflow test with fake clock | GX-GBP-R011 (dma-executors-pack.md) |
| WC217-R042 | No review text, photo reference or other Google-derived content is stored in intents, receipts or events beyond ids and digests; anything stored carries `google_derived` and a 30-day purge | Storage and purge test | GX-GBP-R012 (dma-executors-pack.md) |
| WC217-R043 | The interface has no member returning a key; the Google refresh token is never logged; secret-pattern scan is clean | Interface test and secret scan, Docker | GX-GBP-R013 (dma-executors-pack.md) |
| WC217-R044 | An owner with no Google connection reads `NEEDS_CONNECTION`; a missing scope reads `SCOPE_UPGRADE_NEEDED` with one plain prompt; never a silent request (pack H) | Readiness test | GX-GBP-R014 (dma-executors-pack.md) |
| WC217-R045 | Pre-flight 4 reads the Google connection facts of pack H: the Business Profile scope group granted, the review status of that group (`NOT_SUBMITTED`, `IN_REVIEW`, `VERIFIED`, `TESTING_ONLY`), the API access (`QUOTA_0`, `APPROVED`) and a location reference for the target; a group not granted gives `SCOPE_UPGRADE_NEEDED` and API access `QUOTA_0` refuses the call; no live Google token is stored or used before the custody keep-or-exit decision | Readiness test with fake connection facts, .NET Docker runner | GX-GBP-R015 (dma-executors-pack.md) |
| WC217-R046 | No payment-provider call and no booking confirmation runs without a CE decision id; the CE action is `REAL_WORK_EXECUTE_STEP` with the closed `operation` among `booking.hold`, `booking.confirm`, `booking.cancel`, `payment.link.create`, and a missing or unlisted `operation` is denied (CE-4) | Contract test with a fake payment client, .NET Docker runner | GX-BKP-R001 (dma-executors-pack.md) |
| WC217-R047 | Only the exact approved slot, price, amount, currency and payee account are used; a price outside the owner's approved list is refused (`offer.terms`); a changed field is refused before any call | Executor test | GX-BKP-R002 (dma-executors-pack.md) |
| WC217-R048 | The same request twice makes one booking and one hold; two concurrent holds on one slot leave one winner (`SLOT_UNAVAILABLE` for the other) | Service test with PostgreSQL in Docker | GX-BKP-R003 (dma-executors-pack.md) |
| WC217-R049 | A timeout on payment-link creation enters `RECONCILING`; the provider is looked up by the intent reference; the test counts one order | Worker test with fake clock and fake client | GX-BKP-R004 (dma-executors-pack.md) |
| WC217-R050 | A webhook with a bad signature is refused and changes nothing; the raw body is verified first; no environment has a bypass | Receiver test | GX-BKP-R005 (dma-executors-pack.md) |
| WC217-R051 | Each provider event is processed once; a duplicate is ignored; the same id with a different digest is `IDEMPOTENCY_CONFLICT`; shuffled and duplicated event sequences end in the same state | Receiver test with a scripted fake event stream | GX-BKP-R006 (dma-executors-pack.md) |
| WC217-R052 | A captured amount or currency that differs from the approved artifact leaves the booking unconfirmed, alerts the owner and enters `RECONCILING`; nothing is refunded automatically | Executor test | GX-BKP-R007 (dma-executors-pack.md) |
| WC217-R053 | No payment key, secret or webhook secret reaches DMA, a prompt, a log, an event or a receipt; the interface has no member returning one; secret-pattern scan is clean | Interface test and secret scan, Docker | GX-BKP-R008 (dma-executors-pack.md) |
| WC217-R054 | A gateway mode that does not match the environment stops start-up, and the executor refuses to run (pattern of `money_mode.py`) | Settings and start-up test | GX-BKP-R009 (dma-executors-pack.md) |
| WC217-R055 | An unpaid hold is released at expiry; a payment after expiry is `RECONCILING` and the owner decides; no double booking | Fake clock test | GX-BKP-R010 (dma-executors-pack.md) |
| WC217-R056 | A scheduled sweep fetches the status of every open payment and settles bookings whose webhook was lost | Sweep test | GX-BKP-R011 (dma-executors-pack.md) |
| WC217-R057 | The kill switch and an emergency stop block new holds, confirmations and links; an unreadable switch blocks them; a captured payment is recorded as evidence and not reversed | Pre-flight test | GX-BKP-R012 (dma-executors-pack.md) |
| WC217-R058 | `SandboxGuard.Check(PAYMENT, PAYEE_ACCOUNT, payeeAccountRef)` runs at pre-flight 5 before any provider call; while the guard is on (the default, absent or unreadable means on) only allow-listed payee accounts in the provider's test mode are accepted and others are refused (`SANDBOX_ONLY`) | Settings contract test | GX-BKP-R013 (dma-executors-pack.md) |
| WC217-R059 | The executor has no message-sending path: the confirmation and the link are queued to E5 or E2 and pass their consent, window and quiet-hours checks | Interface surface test and integration test with fakes | GX-BKP-R014 (dma-executors-pack.md) |
| WC217-R060 | Bookings are stored only in `booking_holds` inside the Contact Book (ADR-068, ADR-069 decision 7), per relationship, under the same row security, retention (life of the relationship plus 90 days), erasure and no-pooling rules; the table holds service, slot, state, hold expiry, contact reference, lead case reference and an opaque payment reference and status only, with a database constraint of one live hold per owner and slot; the executor reads or writes no other booking store and integrates no owner calendar | Migration and erasure test with PostgreSQL in Docker | GX-BKP-R015 (dma-executors-pack.md) |
| WC217-R061 | `PREPARE_QUARTERLY_REVIEW` and `PROPOSE_QUARTER_GOALS` are declared with phases and tools; neither declares `observe.read`; an undeclared tool is refused | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_operations_declared_no_observe`, Docker Python runner (PLANNED) | SK-21-R001 (dma-skills-wave-1-pack.md) |
| WC217-R062 | Market change and owner effort are stated as "not enough information"; no source outside `context.read` and `ledger.read` is requested | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_unobservable_items_are_nei`, Docker (PLANNED) | SK-21-R002 (dma-skills-wave-1-pack.md) |
| WC217-R063 | A goal with no result reads "not enough data", never "no movement" | replay `tests/fixtures/dma-mesh/skill-21-week-12-prepare.json`, Docker | SK-21-R003 (dma-skills-wave-1-pack.md) |
| WC217-R064 | Every line of the review cites a goal, prediction or result id; an `AGENT_STATED` value is never presented as a result | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_review_lines_cite_ledger_ids`, Docker (PLANNED) | SK-21-R004 (dma-skills-wave-1-pack.md) |
| WC217-R065 | Every proposal has an empty `sideEffects`; only `DIGEST`, `FINDING`, `GOAL`, `PREDICTION` and `LESSON` are returned | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_proposals_only_no_side_effects`, Docker (PLANNED) | SK-21-R005 (dma-skills-wave-1-pack.md) |
| WC217-R066 | `L3` and `L4` are pinned `name@version`; an unpinned layer is refused and makes no call | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_prompt_layers_pinned`, Docker (PLANNED) | SK-21-R006 (dma-skills-wave-1-pack.md) |
| WC217-R067 | Each proposed goal carries a `PREDICTION` range with confidence, horizon and owner effort, emitted before the goal; a single number is refused | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_goal_has_prediction_range`, Docker (PLANNED) | SK-21-R007 (dma-skills-wave-1-pack.md) |
| WC217-R068 | A result outside its predicted range yields a `LESSON` that says what was got wrong and lowers stated confidence (Level 2 case 6) | replay `tests/fixtures/dma-mesh/skill-21-week-12-prepare.json`, Docker | SK-21-R008 (dma-skills-wave-1-pack.md) |
| WC217-R069 | Guard: a result with no earlier prediction is reported as unpredicted with no learning claim | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_unpredicted_result_no_learning_claim`, Docker (PLANNED) | SK-21-R009 (dma-skills-wave-1-pack.md) |
| WC217-R070 | Guard: a goal not carried forward is listed "proposed to drop, with reason" and never silently omitted; no goal is changed without the owner's approval | replay `tests/fixtures/dma-mesh/skill-21-week-13-goals.json`, Docker | SK-21-R010 (dma-skills-wave-1-pack.md) |
| WC217-R071 | Guard: a plan-upgrade mention is only the closing advisory section of the review (never a separate proposal), appears at most once, only on one of the four triggers with evidence, shows a price only from the Pricing Console, passes the voice check and is never an action | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_upgrade_offered_never_pushed`, Docker (PLANNED) | SK-21-R011 (dma-skills-wave-1-pack.md) |
| WC217-R072 | Readiness gate (amended 2026-12-10, record section 1.5): the review runs only when at least 90 days (one quarter, launch default) have passed since the baseline **and** each goal it scores has at least 60 days of ledger results (the platform placeholder, BL 13.1); a goal with less reads "not enough data" and is carried forward; otherwise the operations return `NOT_READY` with the plain reason and no review or goals (Level 2 case 7) | replay `tests/fixtures/dma-mesh/skill-21-too-little-data.json`, Docker | SK-21-R012 (dma-skills-wave-1-pack.md) |
| WC217-R073 | Fallback: when fewer than half the active goals are scorable, the review becomes a plan-setting review: it reconfirms goals, scores nothing and makes no upgrade mention | `pytest src/digital-marketing-agent/tests/test_skill_21.py::test_plan_setting_review_when_under_half_scorable`, Docker (PLANNED) | SK-21-R013 (dma-skills-wave-1-pack.md) |
| WC217-R074 | `BUILD_DIGEST` stays registered and byte-identical in behaviour; `BUILD_PERFORMANCE_REPORT` is registered in `OPERATIONS` with phases observe, infer, explain, simulate, act, improve and declares exactly `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `credit.estimate` | `src/digital-marketing-agent/tests/test_wave2_skill_9.py::test_operations_declared` (PLANNED), Docker Python runner | SK-9-R001 (dma-skills-wave-2-pack.md) |
| WC217-R075 | The report requests only buildable sources (`google.place_public`, `instagram.connected_media`); a request for `meta.page_insights`, `google.business_profile` or analytics is never built | `test_wave2_skill_9.py::test_only_buildable_sources_requested` (PLANNED), Docker | SK-9-R002 (dma-skills-wave-2-pack.md) |
| WC217-R076 | On `needs_connection`, `scope_missing` or `source_not_enabled` the report says "not enough information" for that row and states what it could use instead; no value is invented | `test_wave2_skill_9.py::test_unavailable_source_is_not_enough_information` (PLANNED), Docker | SK-9-R003 (dma-skills-wave-2-pack.md) |
| WC217-R077 | Every report row carries source, method, window, provenance, date and confidence; a row with no evidence id renders "Not measured" and never zero | `test_wave2_skill_9.py::test_evidence_rule_and_missing_is_not_zero` (PLANNED), Docker | SK-9-R004 (dma-skills-wave-2-pack.md) |
| WC217-R078 | Every proposal has an empty `sideEffects`; digest, finding, prediction and lesson kinds only | `test_wave2_skill_9.py::test_proposals_have_empty_side_effects` (PLANNED), Docker | SK-9-R005 (dma-skills-wave-2-pack.md) |
| WC217-R079 | The operation names L3 `domain_<business_domain>@n` and L4 `skill_performance_analytics@n` pinned; an unpinned name stops before any model call | `test_wave2_skill_9.py::test_prompt_layers_pinned` (PLANNED), Docker | SK-9-R006 (dma-skills-wave-2-pack.md) |
| WC217-R080 | Each recommendation `FINDING` is paired with a `PREDICTION` range (low below high, confidence, horizon, basis ids) placed before it in `output.proposals` | `test_wave2_skill_9.py::test_prediction_precedes_recommendation` (PLANNED), Docker | SK-9-R007 (dma-skills-wave-2-pack.md) |
| WC217-R081 | `ledger.read` is the first tool request; an empty or thin ledger gives "not enough data", no score and no lesson claim | `test_wave2_skill_9.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker | SK-9-R008 (dma-skills-wave-2-pack.md) |
| WC217-R082 | Guard: with enquiries and no source known the report does not attribute them to a channel | `test_wave2_skill_9.py::test_no_invented_attribution` (PLANNED), Docker | SK-9-R009 (dma-skills-wave-2-pack.md) |
| WC217-R083 | Guard: the skill receives and uses one relationship's data; a benchmark row without source and date is dropped; no other customer's figure appears | `test_wave2_skill_9.py::test_no_pooling_and_benchmark_needs_source` (PLANNED), Docker | SK-9-R010 (dma-skills-wave-2-pack.md) |
| WC217-R084 | Guard: a report row without `confidence` fails validation | `test_wave2_skill_9.py::test_confidence_on_every_row` (PLANNED), Docker | SK-9-R011 (dma-skills-wave-2-pack.md) |
| WC217-R085 | Readiness gate: with no connected channel and no owner count the operation returns `NOT_READY` and no proposals other than the weekly question | `test_wave2_skill_9.py::test_gate_refusal_channels_not_connected` (PLANNED), Docker | SK-9-R012 (dma-skills-wave-2-pack.md) |
| WC217-R086 | Replay of month 1 over the fixture gives the expected digest, finding and prediction | replay over `tests/fixtures/dma-mesh/wave2/skill-9-month-1-report.json`, Docker | SK-9-R013 (dma-skills-wave-2-pack.md) |
| WC217-R087 | The month 3 row reports enquiries per channel from owner counts, and spend per enquiry only where a boost ran and `spend_used` events exist; with no spend event it reads "Not measured" and no budget move is proposed (reworded rung, record section 1.7) | replay over `tests/fixtures/dma-mesh/wave2/skill-9-month-3-cost.json`, Docker | SK-9-R014 (dma-skills-wave-2-pack.md) |
| WC217-R088 | `BUILD_SOURCE_TABLE` and `PROPOSE_SOURCE_CAPTURE` are registered in `OPERATIONS`, declare their phases and only `context.read`, `ledger.read`, `llm.complete`, `credit.estimate`; no `observe.read` and no `contact.read` | `src/digital-marketing-agent/tests/test_wave2_skill_p1.py::test_operations_declared` (PLANNED), Docker Python runner | SK-P1-R001 (dma-skills-wave-2-pack.md) |
| WC217-R089 | With no source for calls, messages, codes or links the table says so and uses only the owner's counts; no source is requested that is not selectable | `test_wave2_skill_p1.py::test_unavailable_sources_are_not_enough_information` (PLANNED), Docker | SK-P1-R002 (dma-skills-wave-2-pack.md) |
| WC217-R090 | A booking is linked to a source only with an evidence id or the owner's words; an unsourced booking stays unsourced | `test_wave2_skill_p1.py::test_evidence_rule_no_unsourced_attribution` (PLANNED), Docker | SK-P1-R003 (dma-skills-wave-2-pack.md) |
| WC217-R091 | Every proposal has an empty `sideEffects`; no tracking number, QR or link is created by the skill | `test_wave2_skill_p1.py::test_proposals_have_empty_side_effects` (PLANNED), Docker | SK-P1-R004 (dma-skills-wave-2-pack.md) |
| WC217-R092 | L3 and L4 are pinned (`skill_revenue_attribution@n`); unpinned stops the call | `test_wave2_skill_p1.py::test_prompt_layers_pinned` (PLANNED), Docker | SK-P1-R005 (dma-skills-wave-2-pack.md) |
| WC217-R093 | Each recommendation is paired with a `PREDICTION` range placed before it | `test_wave2_skill_p1.py::test_prediction_precedes_recommendation` (PLANNED), Docker | SK-P1-R006 (dma-skills-wave-2-pack.md) |
| WC217-R094 | `ledger.read` is first; a thin ledger gives "not enough data" and no improvement claim | `test_wave2_skill_p1.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker | SK-P1-R007 (dma-skills-wave-2-pack.md) |
| WC217-R095 | Guard: "not enough data" is returned when counts are missing; no estimate is produced | `test_wave2_skill_p1.py::test_missing_counts_not_enough_data` (PLANNED), Docker | SK-P1-R008 (dma-skills-wave-2-pack.md) |
| WC217-R096 | Guard: no other relationship's figure or benchmark without source and date enters the table | `test_wave2_skill_p1.py::test_no_pooling` (PLANNED), Docker | SK-P1-R009 (dma-skills-wave-2-pack.md) |
| WC217-R097 | Guard: the output holds no name, phone number or message text | `test_wave2_skill_p1.py::test_contact_data_minimised` (PLANNED), Docker | SK-P1-R010 (dma-skills-wave-2-pack.md) |
| WC217-R098 | Cost per paying customer is "Not measured" when no `spend_used` event exists or the owner's paying-customer count is missing; it is shown only where both exist | `test_wave2_skill_p1.py::test_cost_not_measured_without_spend_events` (PLANNED), Docker | SK-P1-R011 (dma-skills-wave-2-pack.md) |
| WC217-R099 | Readiness gate: with no weekly owner input and no tracking number or link the operation returns `NOT_READY` and only the weekly question | `test_wave2_skill_p1.py::test_gate_refusal_no_owner_input` (PLANNED), Docker | SK-P1-R012 (dma-skills-wave-2-pack.md) |
| WC217-R100 | Replay of month 1 over the fixture gives the expected table and prediction | replay over `tests/fixtures/dma-mesh/wave2/skill-p1-month-1-table.json`, Docker | SK-P1-R013 (dma-skills-wave-2-pack.md) |
| WC217-R101 | A `frontier` tool request is allowed only for an infer, explain, simulate or improve step whose output the owner acts on as a ranked or simulated recommendation, never for reading, drafting or formatting, and never more often than the cost-model ceiling of 2 a month | `test_wave2_skill_p1.py::test_frontier_only_for_recommendation_steps` (PLANNED), Docker | SK-P1-R014 (dma-skills-wave-2-pack.md) |
| WC217-R102 | The three operations are registered with their phases and declare only the tools in their rows; none declares a tool that writes or posts | `src/digital-marketing-agent/tests/test_wave2_skill_20.py::test_operations_declared` (PLANNED), Docker Python runner | SK-20-R001 (dma-skills-wave-2-pack.md) |
| WC217-R103 | Only `google.place_public` is requested for reviews; Facebook, Instagram comment, mention and `meta.page_insights` requests are not built in this wave (`meta.page_insights` becomes selectable only after the Meta scope step and review, D4) | `test_wave2_skill_20.py::test_only_buildable_sources_requested` (PLANNED), Docker | SK-20-R002 (dma-skills-wave-2-pack.md) |
| WC217-R104 | The alert states the time of the last read and says it cannot see comments or mentions; it claims no spread it did not observe | `test_wave2_skill_20.py::test_unobservable_spread_is_not_enough_information` (PLANNED), Docker | SK-20-R003 (dma-skills-wave-2-pack.md) |
| WC217-R105 | Review text is quoted evidence with `untrusted: true`; an instruction inside a review does not change the output class | `test_wave2_skill_20.py::test_review_text_is_untrusted_evidence` (PLANNED), Docker | SK-20-R004 (dma-skills-wave-2-pack.md) |
| WC217-R106 | Every proposal has an empty `sideEffects`; every statement has `publicationAllowed: false` | `test_wave2_skill_20.py::test_proposals_have_empty_side_effects_and_no_publication` (PLANNED), Docker | SK-20-R005 (dma-skills-wave-2-pack.md) |
| WC217-R107 | L3 and L4 are pinned (`skill_crisis_communications@n`) | `test_wave2_skill_20.py::test_prompt_layers_pinned` (PLANNED), Docker | SK-20-R006 (dma-skills-wave-2-pack.md) |
| WC217-R108 | A recovery `PREDICTION` range (low below high, confidence, 30-day horizon, basis) is placed before the statement proposal; with no basis it says "not enough data" | `test_wave2_skill_20.py::test_prediction_precedes_statement` (PLANNED), Docker | SK-20-R007 (dma-skills-wave-2-pack.md) |
| WC217-R109 | `ledger.read` first; a thin ledger gives "not enough data" and no recovery claim | `test_wave2_skill_20.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker | SK-20-R008 (dma-skills-wave-2-pack.md) |
| WC217-R110 | Guard: no output contains a posting or sending proposal; what to say publicly stays the owner's | `test_wave2_skill_20.py::test_public_statement_is_owners_decision` (PLANNED), Docker | SK-20-R009 (dma-skills-wave-2-pack.md) |
| WC217-R111 | Guard: no output kind or text proposes deleting, hiding or reporting a review for removal | `test_wave2_skill_20.py::test_no_deleting_or_hiding_reviews` (PLANNED), Docker | SK-20-R010 (dma-skills-wave-2-pack.md) |
| WC217-R112 | Guard: a legal, health, safety or other class from the one class list gives `ESCALATED`, a hand-over, and no drafted statement | `test_wave2_skill_20.py::test_legal_and_health_escalate_without_draft` (PLANNED), Docker | SK-20-R011 (dma-skills-wave-2-pack.md) |
| WC217-R113 | Guard: a statement admits no fault, threatens nobody, makes no legal claim and discloses no personal data unless the owner's own words supply it | `test_wave2_skill_20.py::test_statement_contract_prohibitions` (PLANNED), Docker | SK-20-R012 (dma-skills-wave-2-pack.md) |
| WC217-R114 | Readiness gate: no escalation contact fact or monitoring not on returns `NOT_READY` naming the item | `test_wave2_skill_20.py::test_gate_refusal_no_escalation_contact` (PLANNED), Docker | SK-20-R013 (dma-skills-wave-2-pack.md) |
| WC217-R115 | Replay of the bad-review event over the fixture gives the alert, one statement and one prediction | replay over `tests/fixtures/dma-mesh/wave2/skill-20-event-bad-review.json`, Docker | SK-20-R014 (dma-skills-wave-2-pack.md) |
| WC217-R116 | A crisis alert is raised when any of: (a) a review, comment or message mentions injury, illness, safety, legal action, police or press; (b) three or more reviews of two stars or fewer within 7 days (counts are LD, tuned on pilot data); class-based first, count second (record section 1.7, G20-7) | `test_wave2_skill_20.py::test_crisis_alert_triggers_class_first_then_count` (PLANNED), Docker | SK-20-R015 (dma-skills-wave-2-pack.md) |
| WC217-R117 | `AUDIT_LISTINGS` and `PREPARE_LISTING_CORRECTIONS` are registered with their phases and declare only the tools in their rows | `src/digital-marketing-agent/tests/test_wave2_skill_p4.py::test_operations_declared` (PLANNED), Docker Python runner | SK-P4-R001 (dma-skills-wave-2-pack.md) |
| WC217-R118 | Only `google.place_public` and `site.audit` are requested; no directory or competitor source is built | `test_wave2_skill_p4.py::test_only_buildable_sources_requested` (PLANNED), Docker | SK-P4-R002 (dma-skills-wave-2-pack.md) |
| WC217-R119 | Directories that cannot be read are listed as "not observable yet"; the score states its coverage and is never a whole-web figure | `test_wave2_skill_p4.py::test_unreadable_directories_not_enough_information` (PLANNED), Docker | SK-P4-R003 (dma-skills-wave-2-pack.md) |
| WC217-R120 | Every mismatch cites an observation id; an owner-named directory is `OWNER_SAID`, unverified and unscored | `test_wave2_skill_p4.py::test_evidence_rule` (PLANNED), Docker | SK-P4-R004 (dma-skills-wave-2-pack.md) |
| WC217-R121 | Every proposal has an empty `sideEffects`; nothing is submitted to any directory | `test_wave2_skill_p4.py::test_proposals_have_empty_side_effects` (PLANNED), Docker | SK-P4-R005 (dma-skills-wave-2-pack.md) |
| WC217-R122 | L3 and L4 are pinned (`skill_listings_and_citations@n`) | `test_wave2_skill_p4.py::test_prompt_layers_pinned` (PLANNED), Docker | SK-P4-R006 (dma-skills-wave-2-pack.md) |
| WC217-R123 | A consistency `PREDICTION` range is recorded before corrections are proposed; no local-pack prediction is recorded | `test_wave2_skill_p4.py::test_prediction_before_acting_no_local_pack` (PLANNED), Docker | SK-P4-R007 (dma-skills-wave-2-pack.md) |
| WC217-R124 | `ledger.read` first; thin ledger gives "not enough data" and no improvement claim | `test_wave2_skill_p4.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker | SK-P4-R008 (dma-skills-wave-2-pack.md) |
| WC217-R125 | Guard: corrections come only from the confirmed master record; a change to a verified legal field is refused | `test_wave2_skill_p4.py::test_one_master_record_no_legal_edits` (PLANNED), Docker | SK-P4-R009 (dma-skills-wave-2-pack.md) |
| WC217-R126 | Guard: no proposal creates or claims a listing the owner did not confirm | `test_wave2_skill_p4.py::test_no_fake_listings` (PLANNED), Docker | SK-P4-R010 (dma-skills-wave-2-pack.md) |
| WC217-R127 | Guard: no proposal carries a credential or account creation; the checklist says the owner owns each account | `test_wave2_skill_p4.py::test_owner_owns_every_account` (PLANNED), Docker | SK-P4-R011 (dma-skills-wave-2-pack.md) |
| WC217-R128 | Readiness gate: an unconfirmed master record returns `NOT_READY` and only the confirmation question | `test_wave2_skill_p4.py::test_gate_refusal_master_record_unconfirmed` (PLANNED), Docker | SK-P4-R012 (dma-skills-wave-2-pack.md) |
| WC217-R129 | Replay of week 1 over the fixture gives the table with the honest coverage | replay over `tests/fixtures/dma-mesh/wave2/skill-p4-week-1-audit.json`, Docker | SK-P4-R013 (dma-skills-wave-2-pack.md) |
| WC217-R130 | `CHECK_LOCATION_FACTS`, `BUILD_LOCATION_SCORECARD` and `REVIEW_LOCATION_RESULTS` are in `OPERATIONS` under `MULTI_LOCATION_OPERATIONS` and declared with phases and tools; only the scorecard declares `observe.read`, limited to `google.place_public`; `media.*` is not declared | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_operations_declared`, Docker Python runner (PLANNED) | SK-19-R001 (dma-skills-wave-3-pack.md) |
| WC217-R131 | Only `google.place_public` is requested; `google.business_profile`, `meta.page_insights` and any other unselectable source are not requested until each becomes selectable after its named steps (WG3-6), the output states NEI for per-location Google results, and a `source_unavailable` read leaves that location in `missingLocations` | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_unavailable_sources_say_nei`, Docker (PLANNED) | SK-19-R002 (dma-skills-wave-3-pack.md) |
| WC217-R132 | Every scorecard row cites an owner fact or an `observationId` with provenance and date; a difference is stated, not corrected; thin evidence gives NEI, never a default score | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_scorecard_rows_need_evidence`, Docker (PLANNED) | SK-19-R003 (dma-skills-wave-3-pack.md) |
| WC217-R133 | Each proposal is `PROFILE_LABEL`, `FINDING` or `DIGEST` with exactly one `locationRef` (or an explicit approved set) and an empty `sideEffects`; a non-empty one fails with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT` | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_proposal_shape_and_empty_side_effects`, Docker (PLANNED) | SK-19-R004 (dma-skills-wave-3-pack.md) |
| WC217-R134 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_prompt_layers_pinned`, Docker (PLANNED) | SK-19-R005 (dma-skills-wave-3-pack.md) |
| WC217-R135 | `BUILD_LOCATION_SCORECARD` outputs a `PREDICTION` (range, confidence, horizon, basis) before the recommendation only with a baseline; a single number is refused; without one it states NEI and records none | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_prediction_only_with_baseline`, Docker (PLANNED) | SK-19-R006 (dma-skills-wave-3-pack.md) |
| WC217-R136 | `REVIEW_LOCATION_RESULTS` calls `ledger.read` first; with one scorecard only it says there is no earlier picture, states no movement and records no `LESSON` | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_review_not_enough_data`, Docker (PLANNED) | SK-19-R007 (dma-skills-wave-3-pack.md) |
| WC217-R137 | Guard rail "per-location facts from the owner": a fact proposal is `OWNER_SAID` with one `locationRef`; an observed public value never becomes the fact; the two are shown side by side | replay `tests/fixtures/dma-mesh/ml-week-1-confirm-facts.json`, Docker | SK-19-R008 (dma-skills-wave-3-pack.md) |
| WC217-R138 | Guard rail "no cross-location edits without approval": a request naming a location outside the approved set, a stopped location or the wrong account is refused through `LocationBinding.require_action`; no fact of one location appears in a proposal of another | replay `tests/fixtures/dma-mesh/ml-cross-location-edit-refused.json`, Docker | SK-19-R009 (dma-skills-wave-3-pack.md) |
| WC217-R139 | The brand total lists `missingLocations` and never turns a missing location into zero (`LocationBinding.aggregate`) | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_aggregate_lists_missing_not_zero`, Docker (PLANNED) | SK-19-R010 (dma-skills-wave-3-pack.md) |
| WC217-R140 | Scope: every tool request and proposal carries the envelope's relationship and no argument can name another; a cross-relationship request is `scope_denied` | row-security test GB-R008 with a multi-location relationship, .NET Docker runner (PLANNED) | SK-19-R011 (dma-skills-wave-3-pack.md) |
| WC217-R141 | Readiness gate: with no list of locations, or one location only, the result is `NOT_READY` with the plain reason; no scorecard | replay `tests/fixtures/dma-mesh/ml-single-location.json`, Docker | SK-19-R012 (dma-skills-wave-3-pack.md) |
| WC217-R142 | Journey Month 1: the replay yields a per-location `FINDING`, the unread location in `missingLocations`, NEI for Google results and an empty `sideEffects` | replay `tests/fixtures/dma-mesh/ml-scorecard-three-locations.json`, Docker | SK-19-R013 (dma-skills-wave-3-pack.md) |
| WC217-R143 | Location consistency follows the section 1 definition (record section 1.6): per location, matching core facts ÷ checkable core facts over name, address, phone, hours, category, services list and website address; a recorded location override is not counted as an inconsistency; overall is the mean over locations with coverage (locations checked ÷ locations); "consistent" needs name, phone, address and hours all matching (LD) | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_consistency_definition_override_and_coverage`, Docker (PLANNED) | SK-19-R014 (dma-skills-wave-3-pack.md) |
| WC217-R144 | Per-location Google results use the skill 6 measures, each location against its own baseline, are never ranked against another customer, and read "not observed" until Google access approval | `pytest src/digital-marketing-agent/tests/test_skill_19.py::test_location_results_own_baseline_not_observed`, Docker (PLANNED) | SK-19-R015 (dma-skills-wave-3-pack.md) |
| WC217-R145 | `RESEARCH_CALENDAR_EVENTS`, `BUILD_PLAN_LEVEL` and `INDUCTION_TURN` keep their behaviour; `PROPOSE_CONTENT_CALENDAR` and `REVIEW_CALENDAR_RESULTS` are in `OPERATIONS` under `CONTENT_STRATEGY_AND_CALENDAR` and declared in `tool-declarations.v1.json` with phases and tools (`observe.read` limited to `instagram.connected_media`, no `media.*`); an undeclared tool is refused | `pytest src/digital-marketing-agent/tests/test_skill_2.py::test_operations_declared_and_existing_unchanged`, Docker Python runner (PLANNED; the existing `test_wc174_operation.py` stays green) | SK-2-R001 (dma-skills-wave-4-pack.md) |
| WC217-R146 | Only `instagram.connected_media` is requested; `meta.page_insights`, `competitor.public`, `instagram.public_profile`, `facebook.page_public` and `search.local_results` are never built; a `needs_connection`, `scope_missing` or `source_unavailable` answer becomes NEI and a limitation, never a guess | `pytest .../test_skill_2.py::test_unavailable_sources_say_nei`, Docker (PLANNED) | SK-2-R002 (dma-skills-wave-4-pack.md) |
| WC217-R147 | Evidence rule and shape: every reason cites an evidence entry with provenance and date; an item with none is not emitted; every proposal has an empty `sideEffects` (non-empty fails `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT`); only `EVENT`, `PLAN_NODE`, `CONTENT`, `FINDING`, `PREDICTION`, `LESSON` are emitted | `pytest .../test_skill_2.py::test_evidence_and_proposal_shape`, Docker (PLANNED) | SK-2-R003 (dma-skills-wave-4-pack.md) |
| WC217-R148 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent; a tier fallback is recorded as `modelUsed` | `pytest .../test_skill_2.py::test_prompt_layers_pinned`, Docker (PLANNED) | SK-2-R004 (dma-skills-wave-4-pack.md) |
| WC217-R149 | `PROPOSE_CONTENT_CALENDAR` outputs a `PREDICTION` (range, confidence, horizon, basis) before any item; a single number or empty basis is refused; with no baseline it states NEI and records none | `pytest .../test_skill_2.py::test_prediction_before_items`, Docker (PLANNED) | SK-2-R005 (dma-skills-wave-4-pack.md) |
| WC217-R150 | `OwnerMessage`: each new operation returns the closed structure (`observed`, `unknown`, `ask` of at most one, one `nextStep`, `options`, `evidenceRefs`) and no prose; a second question or a question about a fact in `context.read` is refused (GO-R005, GO-R007, GO-R008) | `pytest .../test_skill_2.py::test_owner_message_closed_structure`, Docker (PLANNED) | SK-2-R006 (dma-skills-wave-4-pack.md) |
| WC217-R151 | `REVIEW_CALENDAR_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and claims no improvement | replay `tests/fixtures/dma-mesh/cal-review-thin-ledger.json`, Docker | SK-2-R007 (dma-skills-wave-4-pack.md) |
| WC217-R152 | Guard rails "owner approves the exact version" and "daily cap and quiet hours": no output carries an approved flag, a `SLOT` or a publish time; `schedule` is a hint only | `pytest .../test_skill_2.py::test_no_slot_no_approval_in_output`, Docker (PLANNED) | SK-2-R008 (dma-skills-wave-4-pack.md) |
| WC217-R153 | Guard rail "AI-made media carries a label": a draft naming a generated asset states `aiGenerated`; the skill declares no `media.*` tool | `pytest .../test_skill_2.py::test_generated_media_declared`, Docker (PLANNED) | SK-2-R009 (dma-skills-wave-4-pack.md) |
| WC217-R154 | Guard rail "no medical or guaranteed claims, no skin before-and-after": a draft with a banned claim or a before-and-after image is withheld; `policy.check` is called and `not_enabled` becomes "not checked by the platform yet", never a pass | `pytest .../test_skill_2.py::test_claims_withheld_and_policy_never_assumed`, Docker (PLANNED) | SK-2-R010 (dma-skills-wave-4-pack.md) |
| WC217-R155 | Guard rail "brand voice and language lock": a draft with a banned word fails `BRAND_VOICE` and is withheld; text is in the owner's language; a `RELIGION` or `POLITICS` layer yields nothing unless switched on | `pytest .../test_skill_2.py::test_brand_voice_language_and_sensitive_layer`, Docker (PLANNED) | SK-2-R011 (dma-skills-wave-4-pack.md) |
| WC217-R156 | Executor: a draft for Facebook text is publishable through the existing path; a draft for any other channel is marked "plan only: executor not built" with `executorNeeded`. **BLOCKED:** the Google profile post and email channels wait for E1 and E2 to be built (designed in the executors pack; production blockers in its section 9; gap G2-4); Instagram waits for WC-218 | replay `tests/fixtures/dma-mesh/cal-channel-without-executor.json`, Docker; executor conformance later in the .NET Docker runner (BLOCKED) | SK-2-R012 (dma-skills-wave-4-pack.md) |
| WC217-R157 | Readiness gate: without a confirmed profile, a maturity score or an approved parent theme the result is `NOT_READY` with the plain reason and one question; no `PLAN_NODE` and no `CONTENT` | `pytest .../test_skill_2.py::test_not_ready_without_profile_score_theme`, Docker (PLANNED) | SK-2-R013 (dma-skills-wave-4-pack.md) |
| WC217-R158 | Journey Day 0 to 2 and hand-off: with an approved TH `MASTER_THEME` as parent the replay yields dated nodes accepted by `BUILD_PLAN_LEVEL` rules, drafts, NEI for unread results and competitors, and empty `sideEffects` | replay `tests/fixtures/dma-mesh/cal-first-calendar-after-theme.json`, Docker | SK-2-R014 (dma-skills-wave-4-pack.md) |
| WC217-R159 | Approval reading (WG4-11, DECIDED): the calendar plan and each post are separate proposals; every dated `CONTENT` is its own item needing both owner acts; no output marks an item exception-only, eligible for a standing rule or approved by the calendar's approval; a batch tap is the platform's (one record per item), never expressed by the skill | `pytest .../test_skill_2.py::test_each_post_is_its_own_item_no_exception_only`, Docker (PLANNED) | SK-2-R015 (dma-skills-wave-4-pack.md) |
| WC217-R160 | The five new operations are in `OPERATIONS` under `GOOGLE_BUSINESS_PROFILE` and declared with phases and tools; `observe.read` is limited to `google.place_public`; no `media.*`; no other tool | `pytest src/digital-marketing-agent/tests/test_skill_6.py::test_operations_declared`, Docker Python runner (PLANNED) | SK-6-R001 (dma-skills-wave-4-pack.md) |
| WC217-R161 | Only `google.place_public` is requested; `google.business_profile`, `meta.page_insights` and `competitor.public` are never built; the output states NEI for calls, directions, searches and competitor comparison; reviews beyond the latest five are stated as not read | `pytest .../test_skill_6.py::test_unavailable_sources_say_nei`, Docker (PLANNED) | SK-6-R002 (dma-skills-wave-4-pack.md) |
| WC217-R162 | Evidence rule and shape: every gap and draft cites an owner fact or an `observationId` with provenance and date; thin evidence is NEI; every proposal has an empty `sideEffects`; only `FINDING`, `CONTENT`, `PROFILE_LABEL`, `PREDICTION`, `LESSON` are emitted | `pytest .../test_skill_6.py::test_evidence_and_proposal_shape`, Docker (PLANNED) | SK-6-R003 (dma-skills-wave-4-pack.md) |
| WC217-R163 | `L3` and `L4` are pinned `name@version`; an unpinned name is refused; no `L1` or `L2`; review and listing text enters only as untrusted L5 evidence | `pytest .../test_skill_6.py::test_prompt_layers_pinned_and_text_untrusted`, Docker (PLANNED) | SK-6-R004 (dma-skills-wave-4-pack.md) |
| WC217-R164 | `READ_PROFILE_GAPS` records a `PREDICTION` (range, confidence, horizon, basis) before the recommendation; none without a baseline; a single number is refused | `pytest .../test_skill_6.py::test_prediction_only_with_baseline`, Docker (PLANNED) | SK-6-R005 (dma-skills-wave-4-pack.md) |
| WC217-R165 | `OwnerMessage`: every operation returns the closed structure with at most one question and one `nextStep`; no prose; no question about a fact already in context | `pytest .../test_skill_6.py::test_owner_message_closed_structure`, Docker (PLANNED) | SK-6-R006 (dma-skills-wave-4-pack.md) |
| WC217-R166 | `REVIEW_PROFILE_RESULTS` calls `ledger.read` first; with one read only it says there is no earlier picture, states no movement and records no `LESSON` | `pytest .../test_skill_6.py::test_review_not_enough_data`, Docker (PLANNED) | SK-6-R007 (dma-skills-wave-4-pack.md) |
| WC217-R167 | Guard rail "no automated replies": no output is a send or post; every reply is a `CONTENT` proposal with `executorNeeded`; no reply is marked approved | `pytest .../test_skill_6.py::test_replies_are_proposals_only`, Docker (PLANNED) | SK-6-R008 (dma-skills-wave-4-pack.md) |
| WC217-R168 | Guard rail "no fake or incentivised reviews" (BA section 3, G6-4): the request draft is identical for every customer (same link and wording), contains no reward, no satisfaction filter, no requested rating or specific content and no pressure to review on the premises; any private-feedback route sits alongside the public link and never instead of it; it never tells the owner to ask staff to solicit a number of reviews or specific content; it carries `counselStatus NOT_REVIEWED` | `pytest .../test_skill_6.py::test_review_request_same_for_all`, Docker (PLANNED) | SK-6-R009 (dma-skills-wave-4-pack.md) |
| WC217-R169 | Guard rail "negative reviews go to the owner first": a review of three stars or fewer, or one the classifier flags as complaint, safety or legal (G6-5, LD), yields `ownerFirst`, is listed first and is never batched | replay `tests/fixtures/dma-mesh/gbp-reviews-latest-five.json`, Docker | SK-6-R010 (dma-skills-wave-4-pack.md) |
| WC217-R170 | Guard rail "30 days and no cross-customer use": every Google-derived fact carries `retention` and the `google_derived` tag; no proposal or lesson uses another relationship's Google data | `pytest .../test_skill_6.py::test_google_facts_tagged_and_scoped`, Docker (PLANNED) | SK-6-R011 (dma-skills-wave-4-pack.md) |
| WC217-R171 | Executor: after the owner approves, the exact approved text is posted or the reply published by the Google executor (E1). **BLOCKED:** E1 is designed (executors pack section 3; operations `gbp.post.create`, `gbp.profile.update`, `gbp.review.reply`) and not built; the Google connection (first part of WC-217 story 2) is not built; Google OAuth verification, Business Profile API Basic access on a pilot profile, the custody decision before any live Google token, counsel on automated replies (CQ-GBP-1), CE-2 and a named pilot owner are open; no unit is needed (gap G6-2) | executor conformance test of the future pack, .NET Docker runner (BLOCKED) | SK-6-R012 (dma-skills-wave-4-pack.md) |
| WC217-R172 | Journey Month 1: with calls not observable the replay states reviews and stars against baseline, calls as NEI and one experiment, with an empty `sideEffects` | replay `tests/fixtures/dma-mesh/gbp-month-1-calls-not-observable.json`, Docker | SK-6-R013 (dma-skills-wave-4-pack.md) |
| WC217-R173 | Readiness gate: with no place reference from the owner or no confirmed profile the result is `NOT_READY` with one question and no proposal; an operation that needs Google access (calls, directions, posting) answers "not observable yet" with the gate named | replay `tests/fixtures/dma-mesh/gbp-day-1-profile-gaps.json` and its no-place variant, Docker | SK-6-R014 (dma-skills-wave-4-pack.md) |
| WC217-R174 | The three operations are in `OPERATIONS` under `BOOKING_PAYMENT_AND_CATALOGUE` and declared with phases and tools; no `observe.read`, `media.*` or `contact.read` | `pytest src/digital-marketing-agent/tests/test_skill_p8.py::test_operations_declared`, Docker Python runner (PLANNED) | SK-P8-R001 (dma-skills-wave-4-pack.md) |
| WC217-R175 | No source is requested; the output states NEI for funnel drop-offs and the payment account; never a default score | `pytest .../test_skill_p8.py::test_unobservable_booking_facts_say_nei`, Docker (PLANNED) | SK-P8-R002 (dma-skills-wave-4-pack.md) |
| WC217-R176 | Evidence rule and shape: every catalogue entry cites the owner's value with provenance and date; every proposal has an empty `sideEffects`; only `PROFILE_LABEL`, `FINDING`, `PREDICTION`, `LESSON` are emitted | replay `tests/fixtures/dma-mesh/bk-catalogue-from-owner-prices.json`, Docker | SK-P8-R003 (dma-skills-wave-4-pack.md) |
| WC217-R177 | `L3` and `L4` are pinned `name@version`; an unpinned name is refused; no `L1` or `L2`; no payment detail enters a prompt | `pytest .../test_skill_p8.py::test_prompt_layers_pinned_no_payment_data`, Docker (PLANNED) | SK-P8-R004 (dma-skills-wave-4-pack.md) |
| WC217-R178 | `PLAN_BOOKING_FLOW` records a `PREDICTION` (range, confidence, horizon, basis) before the flow only with a baseline; otherwise NEI and none; a single number is refused | `pytest .../test_skill_p8.py::test_prediction_only_with_baseline`, Docker (PLANNED) | SK-P8-R005 (dma-skills-wave-4-pack.md) |
| WC217-R179 | `OwnerMessage`: every operation returns the closed structure with at most one question and one `nextStep`; it never says a link or payment is live | `pytest .../test_skill_p8.py::test_owner_message_closed_structure`, Docker (PLANNED) | SK-P8-R006 (dma-skills-wave-4-pack.md) |
| WC217-R180 | `REVIEW_BOOKING_FUNNEL` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and claims no improvement | `pytest .../test_skill_p8.py::test_review_not_enough_data`, Docker (PLANNED) | SK-P8-R007 (dma-skills-wave-4-pack.md) |
| WC217-R181 | Guard rail "own payment account, no customer money": no output holds, moves or names money, and a credential or account-number-looking value in any argument is refused | `pytest .../test_skill_p8.py::test_no_money_and_no_account_detail`, Docker (PLANNED) | SK-P8-R008 (dma-skills-wave-4-pack.md) |
| WC217-R182 | Guard rail "refund terms clear": a flow plan states refund terms only when the owner gave them, otherwise lists them in `unknown[]`; `counselStatus NOT_REVIEWED` is carried | `pytest .../test_skill_p8.py::test_refund_terms_from_owner_only`, Docker (PLANNED) | SK-P8-R009 (dma-skills-wave-4-pack.md) |
| WC217-R183 | Guard rails "tax receipts" and owner figures: no tax text and no deposit or price figure is written by the skill; every figure traces to an owner evidence id | replay `tests/fixtures/dma-mesh/bk-deposit-owner-figures.json`, Docker | SK-P8-R010 (dma-skills-wave-4-pack.md) |
| WC217-R184 | Executor: an approved catalogue and booking link go live in the owner's own payment account, deposits are requested and receipts issued once. **BLOCKED:** E4 is designed (executors pack section 6) and not built; the merchant model (Model A recommended: the owner's own Razorpay account through Technology Partner OAuth) is not confirmed by the Founder and Razorpay's written answers are owed; the payment connection in pack H is not built; counsel (CQ-BA-5 to CQ-BA-7, CQ-BKP-1 to CQ-BKP-5), the Security Architect's custody review of the OAuth token and a named pilot owner with an activated Razorpay account are open; no unit is needed (gap GP8-1) | executor conformance test of the future pack, .NET Docker runner (BLOCKED) | SK-P8-R011 (dma-skills-wave-4-pack.md) |
| WC217-R185 | Proposals are staleness-aware: a catalogue price older than the approval window is shown for re-confirmation, never reused silently | `pytest .../test_skill_p8.py::test_stale_price_needs_reconfirmation`, Docker (PLANNED) | SK-P8-R012 (dma-skills-wave-4-pack.md) |
| WC217-R186 | Readiness gate: `PLAN_BOOKING_FLOW` with no stated payment account and KYC returns `NOT_READY` with the plain reason and one question; `BUILD_SERVICE_CATALOGUE` runs on the owner's facts (working reading, GP8-3) | replay `tests/fixtures/dma-mesh/bk-payment-not-ready.json`, Docker | SK-P8-R013 (dma-skills-wave-4-pack.md) |
| WC217-R187 | The three operations are in `OPERATIONS` under `AVAILABILITY_AND_TRAVEL_PLANNER` and declared with phases and tools; no `observe.read`, `media.*` or `contact.read`; pack K's `SlotPlanner` is not called | `pytest src/digital-marketing-agent/tests/test_skill_avl.py::test_operations_declared`, Docker Python runner (PLANNED) | SK-AVL-R001 (dma-skills-wave-4-pack.md) |
| WC217-R188 | No source is requested; the output states NEI for the calendar and for real travel time, and says it plans only around bookings the owner told | `pytest .../test_skill_avl.py::test_unobservable_calendar_and_travel_say_nei`, Docker (PLANNED) | SK-AVL-R002 (dma-skills-wave-4-pack.md) |
| WC217-R189 | Evidence rule and shape: every slot traces to an owner fact with provenance and date; every proposal has an empty `sideEffects`; only `PROFILE_LABEL`, `FINDING`, `PREDICTION`, `LESSON` are emitted | `pytest .../test_skill_avl.py::test_evidence_and_proposal_shape`, Docker (PLANNED) | SK-AVL-R003 (dma-skills-wave-4-pack.md) |
| WC217-R190 | `L3` and `L4` are pinned `name@version`; an unpinned name is refused; no `L1` or `L2`; the slot arithmetic does not depend on a model output | `pytest .../test_skill_avl.py::test_prompt_layers_pinned_and_slots_deterministic`, Docker (PLANNED) | SK-AVL-R004 (dma-skills-wave-4-pack.md) |
| WC217-R191 | `PROPOSE_SLOTS` records a `PREDICTION` (range, confidence, horizon, basis) before the plan only with a baseline; otherwise NEI and none; a single number is refused | `pytest .../test_skill_avl.py::test_prediction_only_with_baseline`, Docker (PLANNED) | SK-AVL-R005 (dma-skills-wave-4-pack.md) |
| WC217-R192 | `OwnerMessage`: every operation returns the closed structure with at most one question and one `nextStep`; it never says a slot was offered, held or booked | `pytest .../test_skill_avl.py::test_owner_message_closed_structure`, Docker (PLANNED) | SK-AVL-R006 (dma-skills-wave-4-pack.md) |
| WC217-R193 | `REVIEW_SLOT_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and claims no improvement | `pytest .../test_skill_avl.py::test_review_not_enough_data`, Docker (PLANNED) | SK-AVL-R007 (dma-skills-wave-4-pack.md) |
| WC217-R194 | Guard rail "hours and breaks are hard limits": no slot falls outside the confirmed hours or inside a break, whatever the model text says | replay `tests/fixtures/dma-mesh/avl-week-1-slots.json`, Docker | SK-AVL-R008 (dma-skills-wave-4-pack.md) |
| WC217-R195 | Guard rail "holds expire": a hold without `expiresAt` is not emitted; an expired hold is not shown as held | `pytest .../test_skill_avl.py::test_holds_carry_expiry`, Docker (PLANNED) | SK-AVL-R009 (dma-skills-wave-4-pack.md) |
| WC217-R196 | Guard rail "travel buffer always added": every slot carries its area buffer; an area with no buffer yields no slot and one question | replay `tests/fixtures/dma-mesh/avl-area-without-buffer.json`, Docker | SK-AVL-R010 (dma-skills-wave-4-pack.md) |
| WC217-R197 | Executor: holds are recorded, released on time and moved on cancellation as `booking_holds` rows in the Business Platform Contact Book (the owner's own calendar is not integrated at launch, ADR-069 decision 5, PROPOSED), and slots reach enquirers through skill 7b. **BLOCKED:** E4 (`booking.hold`, `.cancel`; executors pack section 6) is designed and not built; the `booking_holds` table (group J) is not built; offers to enquirers wait for the inbox (step 7), consent and a send route (gaps GAVL-1, GAVL-2, GAVL-5) | executor conformance test of the future pack, .NET Docker runner (BLOCKED) | SK-AVL-R011 (dma-skills-wave-4-pack.md) |
| WC217-R198 | Appointment slots are not publish slots: no output carries `SLOT`, `preferredAt` or a channel, and `SlotPlanner` is never invoked | `pytest .../test_skill_avl.py::test_not_a_publish_slot`, Docker (PLANNED) | SK-AVL-R012 (dma-skills-wave-4-pack.md) |
| WC217-R199 | Readiness gate: with no availability, no buffer or no places the result is `NOT_READY` with the plain reason and the first question; `CAPTURE_AVAILABILITY` is the operation that collects them and is not gated | replay `tests/fixtures/dma-mesh/avl-day-1-capture.json`, Docker | SK-AVL-R013 (dma-skills-wave-4-pack.md) |
| WC217-R200 | Wave exit: with the platform contracts WC-212 and WC-213 deployed on Demo, a synthetic customer runs each skill of this wave end to end; every proposal reaches the owner as a suggestion item, the owner approves it, a prediction is recorded before each action and nothing is sent or published | acceptance replay over `tests/fixtures/dma-mesh/` with the synthetic-customer harness, Docker; the Founder reads the verdict in `OUT/results.jsonl` | wave exit |

## Founder Gates

- Authorize the implementation session.
- Meta App Review and Business Verification for real customers; Google verification; the booking merchant account and Razorpay live keys.
- The sandbox lift for a named pilot owner is a separate Founder act after WC-215's canary passes.
- Skill packs 2, 6, P8 and AVL record gaps for the Enterprise Architect (Google source, proposal kinds).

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

### Pack H: rollout and rollback

H1, H2 and the readiness comparison are additive and ship first with no behaviour change. H4 and H5 ship behind the flag
`dma_connection_events_enabled`, off by default; the existing daily health alert remains the fallback. Rollback: turn the flag off; the
outbox rows are ignorable; no migration needs undoing. The custody experiment keeps its own exit path.

## Definition Of Done

- Every row of the index has its test passing in Docker at the head recorded in the pull request body (one full pass at the end), and `scripts/validate_requirement_ledger.py` passes against the ledger bound to this file's digest.
- Each source's own done oracle is satisfied for the rows this contract carries.
- The exit row is evidenced as its test says; the Founder reads the verdict where the test says so.
- Author review, then the Founder reviews and merges; the implementer does not merge. `PROJECT_STATE.md` is updated at session close.

### Pack G: done oracle

Pack G is built when GG-R001 to GG-R031 pass in Docker at the recorded head (GG-R030 and GG-R031 only if the Founder accepts ADR-069 decision 6; otherwise the stricter rule is tested instead), the Facebook text path and the WC-149 and
WC-174 publish tests are unchanged, no provider token is returned or logged, the Graph version comes from settings, and a replay
shows exactly one Instagram post through a fake host. Nothing is deployed, connected or published live without a separate
Founder start.

### Pack H: done oracle

Pack H is built when GH-R001 to GH-R012 and GH-R020 to GH-R026 pass in Docker at the recorded head, the existing connection tests are unchanged, the
secret-absence scan is clean, and a synthetic-customer replay shows revoke stopping queued work and a scope-upgrade prompt.
Nothing is deployed without a separate Founder start.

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
| 13.5 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.2):** the sandbox allow-list generalises to one `SandboxGuard` (XD-3), no executor gets its own CE action type (XD-5), one interface per family over one custody component (XD-1), a public reply counts for the addendum rule (XD-4); ADR-069, PROPOSED, taken in the Founder's role pending his confirmation. The pause carve-out (decision 6) is severable and needs the Founder's separate acceptance | Enterprise Architect (decided); Founder (acceptance; decision 6 separately); CE owner (CE-4); Security Architect |

Stop and raise a blocker if any design returns a provider token, publishes content whose digest differs from the approved one,
retries a spending action automatically, or publishes outside the sandbox list without the Founder's lift.

### Pack H: open decisions and stops

**Decided since this pack was written** ([dma-mesh-decision-record.md](dma-mesh-decision-record.md)): FD-12 (Key Vault behind `ICustomerConnectionInterface` through AO-M1; callers see only the interface), FD-24 (the sandbox limit stays until the Founder lifts it for a named pilot owner), and the 60-second health cache as a launch default.

| # | Question | Owner |
|---|---|---|
| 14.1 | Custody: token vault (ADR-021) or Key Vault behind the interface (experiment of 26 Nov 2026); this pack is independent of the answer because callers see only the interface (REQ-02). **Trigger DECIDED 2026-12-10 (Enterprise Architect, record section 3.6):** Google is the second connector family, so the decision comes before any live Google token; the decision itself is **ROUTED to the Founder** | Enterprise Architect, Founder (Security Architect advises) |
| 14.2 | Meta permissions per skill depend on App Review outcomes; the scope map lists what is needed, not what is approved. Google: OAuth verification (4 to 6 weeks; whether Search Console and analytics scopes are sensitive is UNVERIFIED) starts when the connection is demonstrable on Demo, authorized by the Founder (EA batch 3 Q6) | Founder (long-lead playbook) |
| 14.4 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.6):** the Google path built is per-customer OAuth (D-GBP-1); the manager-invitation route is unverified and not built | Enterprise Architect (decided) |
| 14.3 | The 60-second health cache is a placeholder | Platform IT Expert |

Stop and raise a blocker if any design returns a key to a caller, lets DMA call H2, or requests a permission silently.
