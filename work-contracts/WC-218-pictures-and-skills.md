# WC-218 - Pictures: Safe Media With The Scanner, Instagram, And The Fifteen Skills They Release

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract |
| Objective | The agent makes safe, labelled pictures and previews, and Instagram posts can go out with them |
| Customer value | Instagram and Facebook with pictures, video and visual content, local search and website skills, paid advertising and creative optimisation |
| Skills enabled | 10 local SEO, 10b generative engine optimisation, 12 conversion optimisation, SP screenplay writer (specified); 4 Instagram, 5 Facebook, 8 video and visual, P6 creator and referral, P7 website, 11 paid advertising, 11b audiences, 11c creative optimisation, SB storyboard, BR brand kit, PR print (packs owed) |
| Technology stacks clubbed | Python (AI Runtime, DMA image skills) and Terraform (asset store, Content Safety) |
| Depends on | WC-212, WC-213, WC-215 and WC-217 merged; ADR-061 accepted |
| Parallel with | After WC-217 |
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

- Clip, avatar and voice kinds stay `vendor_not_enabled` (GE-R014) until their rule sets are accepted.
- Skills 10 and 12 need the website skill P7, which is owed, before they can be released.

## Traceability To The Blueprint

Trace key: **groups** are the 14 API groups of the mesh blueprint (`strategy/dma-brainstorm/sa-mesh.html`); **steps** are steps of its twelve-step worked journey; **build order** is the start-here page.

| Trace | Value |
|---|---|
| Groups | E (and the scanner), G (Instagram specifics) |
| Journey steps | 5 (images) |
| Build order | Build order row 14, 13 (Instagram part) |
| ADRs | ADR-061, ADR-063 |
| Sources | `architecture/reference/components/dma-group-e-media-build-pack.md`; `architecture/reference/components/dma-group-g-executors-build-pack.md`; `architecture/reference/components/dma-skills-wave-2-pack.md`; `architecture/reference/components/dma-skills-wave-3-pack.md`; `architecture/reference/components/dma-skill-pack-template.md` |
| Also read | `dma-mesh-implementation-start-here.md`, `dma-mesh-decision-record.md` (FD-1 to FD-25), `dma-mesh-platform-architect-2026-12-10.md`, `dma-mesh-it-expert-facts-2026-12-10.md`, the wire contract under `architecture/reference/api-specs/` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Per the Execution Instructions, implement every story first and test once at the end.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | Asset store and Content Safety resource | ADR-061 accepted; Founder spend authorization | WC218-R001 to WC218-R002 |
| 2 | Media job, vendor adapter, labelling and safety scan (pack E) | the image vendor decision (Vertex gemini-3.1-flash-lite-image recommended; processing outside India) | WC218-R003 to WC218-R028 |
| 3 | Instagram specifics: container resume, delivery URLs, capability rules, publishing authorization (pack G) | the media job; the Meta tester app | WC218-R029 to WC218-R035 |
| 4 | Skill 10 | the media job | WC218-R036 to WC218-R048 |
| 5 | Skill 10B | the media job | WC218-R049 to WC218-R061 |
| 6 | Skill 12 | the media job | WC218-R062 to WC218-R074 |
| 7 | Skill SP | the media job | WC218-R075 to WC218-R087 |
| 8 | Skills still owed | skill packs accepted by the Founder | WC218-R088 |
| 9 | Pictures exit | all previous stories | WC218-R089 |

## Canonical Requirement Index

One stable `WC218-RNNN` identifier per normative obligation. The last column is the source requirement it carries over unchanged; a row marked `none` is blocked until its pack exists and the Founder accepts it.

| ID | Requirement | One test and where | Source requirement |
|---|---|---|---|
| WC218-R001 | Asset store: a private blob container in the foundation storage account with a private endpoint, private DNS and two role assignments; no public access, no shared key or SAS; soft-delete state read back after apply; the Docker path uses Azurite | Terraform plan and apply read-back on Demo; Azurite tests in Docker | PA 3.1 to 3.6 (asset store) |
| WC218-R002 | Content Safety resource (S0, `southindia`) with local auth off, a private endpoint where the kind supports it, a role assignment and the catalogue lines; created only after ADR-061 is accepted and the spend is authorized | apply read-back on Demo and scanner adapter tests with a fake in Docker | PA 4.1 to 4.6 |
| WC218-R003 | A registry row with a retired or unknown model id returns `vendor_not_enabled` before any spend | registry test, Docker | GE-R024 (Pack E) |
| WC218-R004 | Output is JPEG, sRGB, within 8 MB and Meta's size and aspect range; anything else is refused in the pre-flight; a re-encode keeps WAOOAW's own provenance metadata | job and stamper tests, Docker | GE-R025 (Pack E) |
| WC218-R005 | The processing region of the image vendor ("global, any Google location") and the scanner's (`southindia`) are recorded with every job | job test, Docker | GE-R026 (Pack E) |
| WC218-R006 | A render with no approved brief artifact is refused before any vendor call (C-058) | `MediaJobService` test, Python Docker | GE-R001 (Pack E) |
| WC218-R007 | A final render with no approved preview is `ladder_not_satisfied` (level 3 case 5) | ladder integration test | GE-R002 (Pack E) |
| WC218-R008 | A request using a person's likeness without a consent id is `likeness_consent_missing` and is not released (level 3 case 6) | job test | GE-R003 (Pack E) |
| WC218-R009 | `media.estimate` creates no vendor call and no hold; `media.render` runs only with a `RESERVED` receipt | gateway and estimate tests | GE-R004 (Pack E) |
| WC218-R010 | Every vendor output passes `IContentSafetyScanner`; `BLOCKED` and `UNAVAILABLE` both give `QUARANTINED` and store nothing for delivery | scanner fake tests | GE-R005 (Pack E) |
| WC218-R011 | `label_failed` never releases an asset; the label plan from the rule set is applied (metadata always; visible label per rule) | `LabelStamper` test with rule-set fixtures | GE-R006 (Pack E) |
| WC218-R012 | A vendor failure retries once inside the allowance; a second retry returns `NEEDS_OWNER_YES` | job and credit tests | GE-R007 (Pack E) |
| WC218-R013 | The same `(invocationId, toolRequestId)` returns the same job and charges once | idempotency test | GE-R008 (Pack E) |
| WC218-R014 | The job result contains no URL or path; assets are addressed by id and digest only | result schema test | GE-R009 (Pack E) |
| WC218-R015 | The asset store is private: no anonymous read; one tenant cannot read another's asset | storage and row-security tests, Docker with a local blob emulator | GE-R010 (Pack E) |
| WC218-R016 | Retention and erasure remove assets and write a deletion record | retention test with a fake clock | GE-R011 (Pack E) |
| WC218-R017 | A secret scan of the image, logs and results finds no vendor key | secret-pattern scan | GE-R012 (Pack E) |
| WC218-R018 | The image prompt layer forbids photoreal people and medical or before-and-after content; a fixture brief that asks for them is refused | prompt-layer fixture test | GE-R013 (Pack E) |
| WC218-R019 | Clip, avatar and voice kinds return `vendor_not_enabled` in every environment until their registry rows are enabled | registry test | GE-R014 (Pack E) |
| WC218-R020 | Content-walkthrough replay: three previews, one chosen, a final, with a fake vendor and fake scanner; costs metered, a skipped rung refused | acceptance replay, Docker | GE-R015 (Pack E) |
| WC218-R021 | With the scanner unavailable the preflight refuses with `safety_unavailable` **before any vendor spend** | job test with a down scanner, Docker | GE-R016 (Pack E) |
| WC218-R022 | Scanner retry, timeout and circuit-breaker behaviour: bounded retries, then fail closed and breaker open | scanner client test with a fake clock | GE-R017 (Pack E) |
| WC218-R023 | On any non-`CLEAR` verdict no bytes exist in logs, disk, blob or quarantine; only metadata | storage and log scan test | GE-R018 (Pack E) |
| WC218-R024 | The proof record (ADR-044 split) is written before the store; if it fails the job is `QUARANTINED` | job test | GE-R019 (Pack E) |
| WC218-R025 | The reportable class halts the relationship, raises `CSAM_DETECTED` and records the measured verdict-to-halt time; no automatic external submission | integration test with a fake CE (needs CE-3) | GE-R020 (Pack E) |
| WC218-R026 | The proof store holds no image, prompt text or category payload | proof-store content test | GE-R021 (Pack E) |
| WC218-R027 | The upload kind is refused while `mediaUploads` is off (the setting `dma_media_uploads_enabled`, default off) | settings contract test | GE-R022 (Pack E) |
| WC218-R028 | The scanned digest equals the stored digest (the scan runs after labelling) | job test | GE-R023 (Pack E) |
| WC218-R029 | A failure after container creation resumes from the stored container id and creates exactly one post (level 2 case 12) | fake Graph client test, Docker | GG-R005 (Pack G) |
| WC218-R030 | If the container is already published, no second `media_publish` call is made | fake Graph client test | GG-R006 (Pack G) |
| WC218-R031 | `MediaDeliveryUrlService` issues URLs only for approved digests, valid from container creation until the container is `FINISHED`, `PUBLISHED` or failed and never past the 24-hour container life, multi-fetch, revoked on settle, and logs them by digest | service test | GG-R010 (Pack G) |
| WC218-R032 | On Demo with the tester app and a fake media host: approved post, scheduled slot, one Instagram post, receipt on the timeline, in a replay that reads the results file | acceptance replay in Docker; no live provider without a Founder start | GG-R017 (Pack G) |
| WC218-R033 | The capability rule set carries its fetch date and an expiry; an expired rule set raises `CAPABILITY_STALE` | rule-set test, Docker | GG-R022 (Pack G) |
| WC218-R034 | After the container is `EXPIRED` a resume creates a new container and a new intent step and never reuses the old id | fake Graph client test, Docker | GG-R023 (Pack G) |
| WC218-R035 | A missing Page Publishing Authorization maps to `ACCOUNT_UNSUPPORTED` with the owner message; `config_issue` is `RECONCILING` with the reason shown | adapter test, Docker | GG-R024 (Pack G) |
| WC218-R036 | `BUILD_LOCAL_SEO_PLAN` and `DRAFT_LOCAL_CONTENT` are registered with their phases and declare only the tools in their rows | `src/digital-marketing-agent/tests/test_wave2_skill_10.py::test_operations_declared` (PLANNED), Docker Python runner | SK-10-R001 (dma-skills-wave-2-pack.md) |
| WC218-R037 | Only `site.audit` and `google.place_public` are requested; `search.local_results`, `competitor.public` and Search Console are never built | `test_wave2_skill_10.py::test_only_buildable_sources_requested` (PLANNED), Docker | SK-10-R002 (dma-skills-wave-2-pack.md) |
| WC218-R038 | With no search source the skill states it cannot see searches, rankings or local-pack appearances and marks the keyword set `INFERRED` | `test_wave2_skill_10.py::test_unavailable_sources_not_enough_information` (PLANNED), Docker | SK-10-R003 (dma-skills-wave-2-pack.md) |
| WC218-R039 | Every finding cites an observed fact id or the owner's words | `test_wave2_skill_10.py::test_evidence_rule` (PLANNED), Docker | SK-10-R004 (dma-skills-wave-2-pack.md) |
| WC218-R040 | Every proposal has an empty `sideEffects` | `test_wave2_skill_10.py::test_proposals_have_empty_side_effects` (PLANNED), Docker | SK-10-R005 (dma-skills-wave-2-pack.md) |
| WC218-R041 | L3 and L4 are pinned (`skill_local_seo@n`) | `test_wave2_skill_10.py::test_prompt_layers_pinned` (PLANNED), Docker | SK-10-R006 (dma-skills-wave-2-pack.md) |
| WC218-R042 | Each plan item has a `PREDICTION` range placed before it and no rank or appearance is guaranteed | `test_wave2_skill_10.py::test_prediction_is_a_range_before_acting` (PLANNED), Docker | SK-10-R007 (dma-skills-wave-2-pack.md) |
| WC218-R043 | `ledger.read` first; thin ledger gives "not enough data" and leading signs only | `test_wave2_skill_10.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker | SK-10-R008 (dma-skills-wave-2-pack.md) |
| WC218-R044 | Guard: no proposal asks for, drafts or implies a review or a link purchase | `test_wave2_skill_10.py::test_no_fake_reviews_or_spam_links` (PLANNED), Docker | SK-10-R009 (dma-skills-wave-2-pack.md) |
| WC218-R045 | Guard: no edit leaves the skill; every change waits for owner approval and carries `before` | `test_wave2_skill_10.py::test_edits_only_after_approval` (PLANNED), Docker | SK-10-R010 (dma-skills-wave-2-pack.md) |
| WC218-R046 | Guard: a sentence without a fact id, or without a `policy.check` verdict, is not proposed | `test_wave2_skill_10.py::test_content_true_to_business_fail_closed` (PLANNED), Docker | SK-10-R011 (dma-skills-wave-2-pack.md) |
| WC218-R047 | Readiness gate: no website access fact or no Google access returns `NOT_READY` naming it; with no Search Console access the skill still reports audit-based findings | `test_wave2_skill_10.py::test_gate_refusal_and_partial_service` (PLANNED), Docker | SK-10-R012 (dma-skills-wave-2-pack.md) |
| WC218-R048 | Replay of week 1 over the fixture gives the audit-based plan with the honest limit | replay over `tests/fixtures/dma-mesh/wave2/skill-10-week-1-no-search-data.json`, Docker | SK-10-R013 (dma-skills-wave-2-pack.md) |
| WC218-R049 | `BUILD_AI_ANSWER_FACTS` and `REPORT_AI_ANSWER_SAMPLE` are registered with their phases; the second declares no `observe.read` | `src/digital-marketing-agent/tests/test_wave2_skill_10b.py::test_operations_declared` (PLANNED), Docker Python runner | SK-10B-R001 (dma-skills-wave-2-pack.md) |
| WC218-R050 | Only `site.audit` and `google.place_public` are requested; no AI-assistant sampling request is ever built | `test_wave2_skill_10b.py::test_only_buildable_sources_requested` (PLANNED), Docker | SK-10B-R002 (dma-skills-wave-2-pack.md) |
| WC218-R051 | `REPORT_AI_ANSWER_SAMPLE` returns `NOT_READY` with "not observable yet" and no mention count | `test_wave2_skill_10b.py::test_sampling_refused_not_enough_information` (PLANNED), Docker | SK-10B-R003 (dma-skills-wave-2-pack.md) |
| WC218-R052 | Every fact block sentence cites an `OWNER_SAID` or `OBSERVED` fact id | `test_wave2_skill_10b.py::test_evidence_rule` (PLANNED), Docker | SK-10B-R004 (dma-skills-wave-2-pack.md) |
| WC218-R053 | Every proposal has an empty `sideEffects` | `test_wave2_skill_10b.py::test_proposals_have_empty_side_effects` (PLANNED), Docker | SK-10B-R005 (dma-skills-wave-2-pack.md) |
| WC218-R054 | L3 and L4 are pinned (`skill_generative_engine_optimisation@n`) | `test_wave2_skill_10b.py::test_prompt_layers_pinned` (PLANNED), Docker | SK-10B-R006 (dma-skills-wave-2-pack.md) |
| WC218-R055 | A prediction is recorded before acting and is only for an observable fact; none is recorded for mentions | `test_wave2_skill_10b.py::test_prediction_only_for_observable_metric` (PLANNED), Docker | SK-10B-R007 (dma-skills-wave-2-pack.md) |
| WC218-R056 | `ledger.read` first; mention outcomes read "not enough data" | `test_wave2_skill_10b.py::test_mentions_not_enough_data` (PLANNED), Docker | SK-10B-R008 (dma-skills-wave-2-pack.md) |
| WC218-R057 | Guard: a statement not backed by a fact id, or without a `policy.check` verdict, is not proposed | `test_wave2_skill_10b.py::test_true_facts_only_fail_closed` (PLANNED), Docker | SK-10B-R009 (dma-skills-wave-2-pack.md) |
| WC218-R058 | Guard: no proposal tries to prompt, spam or deceive an assistant or promises a citation | `test_wave2_skill_10b.py::test_no_manipulation_no_citation_promise` (PLANNED), Docker | SK-10B-R010 (dma-skills-wave-2-pack.md) |
| WC218-R059 | Guard: a sampling source without a registry `source_policy` is not selectable | `test_wave2_skill_10b.py::test_sampling_source_needs_terms_row` (PLANNED), Docker | SK-10B-R011 (dma-skills-wave-2-pack.md) |
| WC218-R060 | Readiness gate: with no skill 10 content base the operation returns `NOT_READY` naming it | `test_wave2_skill_10b.py::test_gate_refusal_no_local_seo_base` (PLANNED), Docker | SK-10B-R012 (dma-skills-wave-2-pack.md) |
| WC218-R061 | Replay of month 1 over the fixture gives the blocked answer | replay over `tests/fixtures/dma-mesh/wave2/skill-10b-month-1-sample-blocked.json`, Docker | SK-10B-R013 (dma-skills-wave-2-pack.md) |
| WC218-R062 | `ASSESS_CONVERSION_PATH` and `PROPOSE_CONVERSION_TEST` are registered with their phases and declare only `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `credit.estimate`, `policy.check` | `src/digital-marketing-agent/tests/test_wave2_skill_12.py::test_operations_declared` (PLANNED), Docker Python runner | SK-12-R001 (dma-skills-wave-2-pack.md) |
| WC218-R063 | Only `site.audit` is requested; a request for analytics, Search Console or competitor pages is never built | `test_wave2_skill_12.py::test_only_site_audit_requested` (PLANNED), Docker | SK-12-R002 (dma-skills-wave-2-pack.md) |
| WC218-R064 | Without visitor-path data the skill states "I cannot see how visitors move yet" and gives no rate or drop-off | `test_wave2_skill_12.py::test_no_funnel_claim_without_source` (PLANNED), Docker | SK-12-R003 (dma-skills-wave-2-pack.md) |
| WC218-R065 | Each finding cites a `site.audit` fact id or the owner's words; none is stated without evidence | `test_wave2_skill_12.py::test_evidence_rule` (PLANNED), Docker | SK-12-R004 (dma-skills-wave-2-pack.md) |
| WC218-R066 | Every proposal has an empty `sideEffects`; none edits a site | `test_wave2_skill_12.py::test_proposals_have_empty_side_effects` (PLANNED), Docker | SK-12-R005 (dma-skills-wave-2-pack.md) |
| WC218-R067 | L3 and L4 are pinned (`skill_conversion_optimisation@n`) | `test_wave2_skill_12.py::test_prompt_layers_pinned` (PLANNED), Docker | SK-12-R006 (dma-skills-wave-2-pack.md) |
| WC218-R068 | Each recommendation is paired with a `PREDICTION` range placed before it | `test_wave2_skill_12.py::test_prediction_precedes_recommendation` (PLANNED), Docker | SK-12-R007 (dma-skills-wave-2-pack.md) |
| WC218-R069 | `ledger.read` first; thin ledger gives "not enough data" and no winner is called | `test_wave2_skill_12.py::test_thin_ledger_says_not_enough_data` (PLANNED), Docker | SK-12-R008 (dma-skills-wave-2-pack.md) |
| WC218-R070 | Guard: unknown or below-threshold traffic, or an unset threshold, refuses a test | `test_wave2_skill_12.py::test_no_test_without_enough_traffic` (PLANNED), Docker | SK-12-R009 (dma-skills-wave-2-pack.md) |
| WC218-R071 | Guard: a change proposal without `before` and `rollback` is refused; one change per test | `test_wave2_skill_12.py::test_changes_reversible_one_at_a_time` (PLANNED), Docker | SK-12-R010 (dma-skills-wave-2-pack.md) |
| WC218-R072 | Guard: no variant text is proposed without a `policy.check` verdict; `policy_service_unavailable` gives a `FINDING` without copy | `test_wave2_skill_12.py::test_claims_checked_fail_closed` (PLANNED), Docker | SK-12-R011 (dma-skills-wave-2-pack.md) |
| WC218-R073 | Readiness gate: no website edit access fact or no traffic fact returns `NOT_READY` naming the missing item | `test_wave2_skill_12.py::test_gate_refusal` (PLANNED), Docker | SK-12-R012 (dma-skills-wave-2-pack.md) |
| WC218-R074 | Replay of month 2 with no traffic over the fixture gives no test | replay over `tests/fixtures/dma-mesh/wave2/skill-12-month-2-no-traffic.json`, Docker | SK-12-R013 (dma-skills-wave-2-pack.md) |
| WC218-R075 | `WRITE_REEL_SCRIPT`, `REVISE_SCRIPT` and `REVIEW_SCRIPT_RESULTS` are in `OPERATIONS` under `SCREENPLAY_AND_NARRATION` and declared with phases and tools; `media.estimate`, `media.render` and `observe.read` are not declared and `ToolRequestBuilder` refuses them | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_operations_declared_no_media`, Docker Python runner (PLANNED) | SK-SP-R001 (dma-skills-wave-3-pack.md) |
| WC218-R076 | No source is requested; competitor reels and watch-through are never read and the output states NEI for them; the owner's phrases come only from this conversation | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_unavailable_sources_say_nei`, Docker (PLANNED) | SK-SP-R002 (dma-skills-wave-3-pack.md) |
| WC218-R077 | Every hook choice cites evidence with provenance and date, or says NEI; a hook comparison states a watch-through range only with a ledger basis | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_hook_needs_evidence`, Docker (PLANNED) | SK-SP-R003 (dma-skills-wave-3-pack.md) |
| WC218-R078 | A script is a `PLAN_NODE` `STORY` under an approved theme with the payload fields of section 5; a revision is a successor that supersedes; `sideEffects` is empty | replay `tests/fixtures/dma-mesh/sp-revise-on-feedback.json`, Docker | SK-SP-R004 (dma-skills-wave-3-pack.md) |
| WC218-R079 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_prompt_layers_pinned`, Docker (PLANNED) | SK-SP-R005 (dma-skills-wave-3-pack.md) |
| WC218-R080 | `WRITE_REEL_SCRIPT` outputs a `PREDICTION` (range, confidence, horizon, basis) before the script; a single number is refused; none is recorded without a baseline | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_prediction_before_script`, Docker (PLANNED) | SK-SP-R006 (dma-skills-wave-3-pack.md) |
| WC218-R081 | `REVIEW_SCRIPT_RESULTS` calls `ledger.read` first; with no result events it says so, records no `LESSON` and claims no improvement | replay `tests/fixtures/dma-mesh/sp-week-2-no-result-events.json`, Docker | SK-SP-R007 (dma-skills-wave-3-pack.md) |
| WC218-R082 | Guard rail "approved before any generation": no operation requests `media.*`; the output is text and a shot list only | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_no_media_tool_ever_requested`, Docker (PLANNED) | SK-SP-R008 (dma-skills-wave-3-pack.md) |
| WC218-R083 | Guard rail "no claims or guarantees, no skin before-and-after": such text is never emitted; `policy.check` runs on the script and `not_enabled` becomes the limitation "not checked by the platform yet" | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_claims_never_emitted_and_policy_not_enabled`, Docker (PLANNED) | SK-SP-R009 (dma-skills-wave-3-pack.md) |
| WC218-R084 | Guard rail "native-speaker check": a Marathi or Hindi script carries `languageCheck: "not checked by a native speaker"` and is never marked checked | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_marathi_hindi_not_marked_checked`, Docker (PLANNED) | SK-SP-R010 (dma-skills-wave-3-pack.md) |
| WC218-R085 | Guard rail "AI label planned": a script that plans a synthetic voice sets `aiLabelPlanned: true`; one that does not leaves it false; the skill never marks the label applied | `pytest src/digital-marketing-agent/tests/test_skill_sp.py::test_ai_label_planned_flag`, Docker (PLANNED) | SK-SP-R011 (dma-skills-wave-3-pack.md) |
| WC218-R086 | Readiness gate: without an approved theme or a brand voice the result is `NOT_READY`, one question, no node | replay `tests/fixtures/dma-mesh/sp-no-approved-theme.json`, Docker | SK-SP-R012 (dma-skills-wave-3-pack.md) |
| WC218-R087 | Journey Day 1: the replay yields a prediction, then one `STORY` node with scenes, on-screen text, narration, shot list and no media request | replay `tests/fixtures/dma-mesh/sp-script-with-shot-list.json`, Docker | SK-SP-R013 (dma-skills-wave-3-pack.md) |
| WC218-R088 | The skills 4, 5, 8, P6, P7, 11, 11b, 11c, SB, BR and PR are specified in skill packs accepted by the Founder, and each of their rows is then added to this ledger before their story starts | pack acceptance by the Founder | none (skill pack owed) |
| WC218-R089 | Wave exit: with the platform contracts WC-212 and WC-213 deployed on Demo, a synthetic customer runs each skill of this wave end to end; every proposal reaches the owner as a suggestion item, the owner approves it, a prediction is recorded before each action and nothing is sent or published | acceptance replay over `tests/fixtures/dma-mesh/` with the synthetic-customer harness, Docker; the Founder reads the verdict in `OUT/results.jsonl` | wave exit |

## Founder Gates

- Image vendor decision, scanner and asset spend; counsel's view on the owner-facing wording about processing outside India.
- Meta tester app; App Review and Business Verification for real customers.
- Accept the owed skill packs when written.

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

### Pack E: rollout and rollback

Flag `dma_media_images_enabled`, off by default. Stage 1: Docker with a fake vendor and fake scanner. Stage 2: Demo with the vendor sandbox or a
small capped test spend that the **Founder** authorizes, and only after ADR-061 is accepted, the Azure Content Safety resource is
provisioned and the Thread Catalog lines (`media.scan_image`, `media.scan_text`, `media.scan_waste`) exist. Rollback: flag off; stored assets follow
retention; no migration needs undoing.

### Pack G: rollout and rollback

Flag `dma_instagram_publish_enabled`, off by default, per environment. Stage 1: Docker with a fake Graph client. Stage 2: Demo with the
tester app and the Founder's own test account, started by the Founder. Rollback: flag off; the Agent Operation item keeps
working for Facebook text publishing; `publication_intents` rows are append-only and ignorable.

## Definition Of Done

- Every row of the index has its test passing in Docker at the head recorded in the pull request body (one full pass at the end), and `scripts/validate_requirement_ledger.py` passes against the ledger bound to this file's digest.
- Each source's own done oracle is satisfied for the rows this contract carries.
- The exit row is evidenced as its test says; the Founder reads the verdict where the test says so.
- Author review, then the Founder reviews and merges; the implementer does not merge. `PROJECT_STATE.md` is updated at session close.

### Pack E: done oracle

Pack E is built when GE-R001 to GE-R015 pass in Docker at the recorded head, the scanner decision REQ-13 is recorded, no clip,
avatar or voice kind is enabled, and a replay shows three previews and one final with a fake vendor and scanner. Nothing is
deployed, and no vendor account or spend is started, without a separate Founder start.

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

### Pack E: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 14.1 | ADR-061 (scanner) acceptance and its C-061 readings ("content-moderation-mcp" met by the registered gateway tool; "purged from memory" means bytes never persisted; "250 ms" measured from verdict to halt) | Founder |
| 14.2 | The image vendor's processing region and the owner-facing disclosure | Founder, counsel |
| 14.3 | Whether clips run at all before counsel advises on data leaving India | Founder (held, FD-19) |
| 14.4 | Visible label wording and placement | Founder (rule set) |
| 14.5 | Marathi voice quality test before choosing a voice vendor | Business Architect |
| 14.6 | **The first image vendor must be re-confirmed.** The register's GO for Imagen 4 Fast looks stale: Google's Vertex AI page (fetched 2026-12-10) lists `imagen-4.0-fast-generate-001` as discontinued with migration to `gemini-2.5-flash-image`; the Gemini API page (secondary) gives a shutdown of 2026-08-17. The vendor, price (about $0.02 an image) and region are re-confirmed before any build or spend. The scanner decision is vendor-neutral | Business Architect, Founder |
| 14.7 | Designated officer for the reportable class (the Founder until named) and the counsel items L-1 to L-6 of the session record | Founder, counsel |

Stop and raise a blocker if any design stores or delivers an unscanned asset, releases an unlabelled asset where a label is
required, uses a real person's likeness without written consent, or hands a vendor key or a file URL to DMA.

### Pack G: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 13.1 | Current Instagram capability limits (caption length, media types and sizes, per-account daily publishing limit) are re-read from Meta's documentation at build time and stored as rule-set data | Platform IT Expert |
| 13.2 | Graph API version: the default in code is `v21.0`, which the handover says expires on 21 January 2027; the version moves under its own Work Contract before this executor is built (REQ-08) | Platform IT Expert, Founder authorization |
| 13.3 | Live Instagram publishing needs `instagram_content_publish` approved through App Review; until then testers only | Founder (long-lead playbook) |
| 13.4 | Whether the publication contract's intent table exists in code | Platform IT Expert, first task |

Stop and raise a blocker if any design returns a provider token, publishes content whose digest differs from the approved one,
retries a spending action automatically, or publishes outside the sandbox list without the Founder's lift.
