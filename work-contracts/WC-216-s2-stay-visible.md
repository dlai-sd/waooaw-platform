# WC-216 - S2 Stay Visible: Policy Checks, Scheduler, Images With The Safety Scanner And The Instagram Publish Executor

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract |
| Slice | S2. Themes, calendar and approved posts published to Facebook and Instagram; the credit ladder protects image spend; results come back. About two minutes of owner time a day. |
| Skills first served | TH, 2, 4, 5, SB, 9 |
| Roadmap | Not an item of `ROADMAP.md`; the Founder approved the deviation for the DMA mesh work (WC-208). `ROADMAP.md` is not edited |
| Handover | `strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md` |
| Constitutional basis | C-031, C-058, C-059, C-061, C-078, C-089, C-091 as each requirement cites |
| Companion contracts | Needs WC-213 (Graph API version move) and WC-214 (Constitutional Engine hardening) deployed on Demo before the executor story. |

## Authority And Scope

**Exit of the slice (delivery path):** Content-to-publish flow end to end on Demo: policy check, exact-version approval, publish receipt, results event; the ladder saves at least half of credits.

**Founder gate of the slice (delivery path):** Meta App Review for real customers (closed beta with named testers meanwhile).

**Environment of the slice (delivery path):** Demo with the Facebook Page; Instagram after review

In scope: the platform work listed in the stories below, built from the accepted build packs. Each requirement names its pack identifier in the last column of the index; the pack text is the specification and this contract is the authority to build it.

Out of scope, each needing its own authority: any lift of `PublishSandboxOnly`; any deployment, spend, provider activation or setting value in UAT or Production; any ADR, `ROADMAP.md` or Class 1 change; legal opinions; published prices; DMA skill content outside the tool loop.

### Known gaps stated honestly

- Consent storage comes from pack J in WC-218; until then pack I uses fakes for consent and refuses any end-customer message.
- Clip, avatar and voice kinds remain `vendor_not_enabled` (GE-R014) and belong to WC-220.

## Inputs

| Input | Source |
|---|---|
| Records it needs | ADR-061, ADR-063, ADR-066, ADR-067; WC-212 and WC-215 delivered on Demo; WC-213 and WC-214 deployed. |
| Pack I | `architecture/reference/components/dma-group-i-consent-policy-build-pack.md` |
| Pack K | `architecture/reference/components/dma-group-k-scheduler-build-pack.md` |
| Pack E | `architecture/reference/components/dma-group-e-media-build-pack.md` |
| Pack G | `architecture/reference/components/dma-group-g-executors-build-pack.md` |
| Decisions | `architecture/reference/components/dma-mesh-decision-record.md` (FD-1 to FD-25) and `dma-platform-mesh-adr-requests.md` |
| Order, gates, settings, infrastructure | `architecture/reference/components/dma-mesh-implementation-start-here.md` and `dma-mesh-platform-architect-2026-12-10.md` |
| Wire contract | `architecture/reference/api-specs/agent-runtime-adapter-v1.1-tool-loop.overlay.openapi.yaml` and `schemas/agent-runtime-adapter-v1.1-tool-loop.schema.json` |
| Provider facts | `dma-mesh-it-expert-facts-2026-12-10.md` and `dma-mesh-ba-image-vendor-2026-12-10.md` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Each story ends with its requirements green at the recorded head before the next starts.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | Policy checks with fakes for consent (pack I) | ADR-067; pack J later supplies the consent store | WC216-R001 to WC216-R019 |
| 2 | Scheduler runtime (infrastructure) | WC-212 story 3 | WC216-R020 |
| 3 | Slot planning and publish-due (pack K) | the previous story; REQ-12 answered | WC216-R021 to WC216-R039 |
| 4 | Asset store and Content Safety resource | ADR-061 accepted; Founder spend authorization | WC216-R040 to WC216-R041 |
| 5 | Images with the safety scanner (pack E) | ADR-061 accepted; the image vendor decision (Vertex gemini-3.1-flash-lite-image recommended); CE-3 (WC-214 story 3) deployed before any reportable-class code runs on Demo | WC216-R042 to WC216-R067 |
| 6 | Instagram media publish executor (pack G) | WC-213 deployed; WC-214 stories 1 and 2 deployed; the scope step from WC-215; GG-R014 is delivered by WC-213 | WC216-R068 to WC216-R090 |
| 7 | Slice exit | all previous stories | WC216-R091 |

## Canonical Requirement Index

One stable `WC216-RNNN` identifier per normative obligation. The last column is the pack requirement it carries over unchanged; a row whose pack column says "none (pack owed)" is blocked until the pack exists and the Founder accepts it.

| ID | Requirement | One test and where | Pack requirement |
|---|---|---|---|
| WC216-R001 | Policy service down produces `HOLD_SYSTEM`; an owner approval attempt on it is refused | policy service test, Docker | GI-R020 (Pack I) |
| WC216-R002 | `ALLOW_WITH_CHANGES` at execution time is never executed | executor guard test, Docker | GI-R021 (Pack I) |
| WC216-R003 | A rule set without `counsel_status` is refused at load; `NOT_REVIEWED` applies the stricter defaults | loader test, Docker | GI-R022 (Pack I) |
| WC216-R004 | A classifier result cannot be reused for another request id | binding test, Docker | GI-R023 (Pack I) |
| WC216-R005 | Each of the nine checks returns the outcome of section 4.1 for its fixtures | one unit test class per check, .NET Docker runner | GI-R001 (Pack I) |
| WC216-R006 | The verdict is the strictest result in the order of 4.2 | `PolicyCheckService` test | GI-R002 (Pack I) |
| WC216-R007 | An unreachable source of truth, an unpublished rule set or a throwing check gives `HOLD_FOR_OWNER`, never `ALLOW` (level 1 case 7) | fault-injection test | GI-R003 (Pack I) |
| WC216-R008 | WhatsApp reply 25 hours after the last inbound message is `BLOCK` with the approved template as the alternative (level 1 case 4); inside the window it passes | `ChannelWindowCheck` test with window length read from the rule set | GI-R004 (Pack I) |
| WC216-R009 | "Guaranteed glow" is `ALLOW_WITH_CHANGES` with a compliant wording (level 1 case 5) | claims test with the Founder rule-set fixture | GI-R005 (Pack I) |
| WC216-R010 | An extra-discount reply is `HOLD_FOR_OWNER` with a one-screen summary (level 1 case 6) | offer test | GI-R006 (Pack I) |
| WC216-R011 | A reply asking two already-observed questions is `ALLOW_WITH_CHANGES` from the voice check (level 1 case 11) | voice test with the profiling fixtures | GI-R007 (Pack I) |
| WC216-R012 | The model classifier can only raise a verdict; it never lowers or removes a deterministic `BLOCK` or finding; with the model down the deterministic result stands | classifier contract test with a fake model | GI-R008 (Pack I) |
| WC216-R013 | Model output is treated as untrusted: an instruction inside it changes nothing | injection fixture (C-062) | GI-R009 (Pack I) |
| WC216-R014 | A changed text has a new digest, a new check and no inherited verdict | verdict store test | GI-R010 (Pack I) |
| WC216-R015 | Dynamic checks are re-run at dispatch; an artifact allowed yesterday is blocked when the window has since closed or STOP arrived | recheck test with a fake clock | GI-R011 (Pack I) |
| WC216-R016 | Rule sets are append-only; a published version cannot be edited; publish is Founder-only; a credential-looking body is refused | admin tests | GI-R012 (Pack I) |
| WC216-R017 | Every verdict names its rule-set version; a past artifact can be replayed against a new version and the difference is reported | replay test | GI-R013 (Pack I) |
| WC216-R018 | CE is still consulted at execution and the stricter of the two verdicts blocks (a CE `DENY` after a policy `ALLOW` stops the action) | integration test with a fake CE, Docker | GI-R014 (Pack I) |
| WC216-R019 | Row security: no verdict or rule-set read across tenants | row-security test | GI-R015 (Pack I) |
| WC216-R020 | Scheduler runtime: a second Worker on `scheduler-queue` inside the Professional Runtime app, dispatch activity with Temporal retries off, an explicit 15-day run timeout, a replay gate in Docker and alerts; on Demo a workflow sleeping 72 hours is not terminated (P4) | Temporal replayer test in Docker; Demo qualification run for P4 (Demo only) | PA 3 items 1.1 to 1.8 |
| WC216-R021 | After a simulated outage, a due slot inside the quiet window is not published | dispatch test, Docker | GK-R020 (Pack K) |
| WC216-R022 | The dispatch activity has retries off | workflow policy test, Docker | GK-R021 (Pack K) |
| WC216-R023 | A workflow sleeping 72 hours is not terminated | Demo qualification (INST-010) | GK-R022 (Pack K) |
| WC216-R024 | A post proposed for 23:30 inside the quiet window moves to the window's end with reason `QUIET_WINDOW` (level 3 case 11) | `SlotPlanner` unit test, Python Docker | GK-R001 (Pack K) |
| WC216-R025 | The cap moves the booking to the next day's first slot and reports `bookedToday` | planner test | GK-R002 (Pack K) |
| WC216-R026 | Minimum gap between two bookings is enforced | planner test | GK-R003 (Pack K) |
| WC216-R027 | An unlocked artifact or a changed digest is refused | planner and activity tests | GK-R004 (Pack K) |
| WC216-R028 | The same proposal twice returns the same booking; the database refuses a duplicate | store test with PostgreSQL in Docker | GK-R005 (Pack K) |
| WC216-R029 | At the slot the binding check, readiness and stop fence run again; a revoked connection cancels the run with `CHANNEL_NOT_READY` | workflow test with a fake clock (Temporal test environment) in Docker | GK-R006 (Pack K) |
| WC216-R030 | A non-spending failure retries once; a second failure is `SLIPPED` and notifies once, with no third attempt (level 3 case 12) | workflow test | GK-R007 (Pack K) |
| WC216-R031 | A spending or unknown-outcome action is never auto-retried and checks the provider first | workflow test | GK-R008 (Pack K) |
| WC216-R032 | Emergency stop halts a waiting schedule; a late provider success is recorded as evidence only | workflow test | GK-R009 (Pack K) |
| WC216-R033 | An approval that expired (pack F) before the slot cancels the run | workflow test | GK-R010 (Pack K) |
| WC216-R034 | Settings are read per plan; a missing setting fails start-up loudly | settings contract test | GK-R011 (Pack K) |
| WC216-R035 | Schedule rows are invisible across tenants | row-security test, Docker | GK-R012 (Pack K) |
| WC216-R036 | Replay of the content walkthrough: approved post scheduled, published inside caps, receipt on the timeline | acceptance replay in Docker; read the results file, not the green step | GK-R013 (Pack K) |
| WC216-R037 | The planner's slot appears on the owner's calendar as a **proposal** written by a system actor; it is not publishable until the owner or delegate confirms it (singly or in a batch from the digest, one scope record per slot); the owner can move it (REQ-12 C6) | BP test with PostgreSQL in Docker | GK-R014 (Pack K) |
| WC216-R038 | `publish-due` runs the same code path as the owner's publish and applies every existing refusal, including `SANDBOX_ONLY` for an account outside the sandbox list (FD-24) | BP tests, Docker | GK-R015 (Pack K) |
| WC216-R039 | If the owner moves or edits the item before the slot, the workflow follows the new slot or cancels on a new version | workflow test, Docker | GK-R016 (Pack K) |
| WC216-R040 | Asset store: a private blob container in the foundation storage account with a private endpoint, private DNS and two role assignments; no public access, no shared key or SAS; soft-delete state read back after apply; the Docker path uses Azurite | Terraform plan and apply read-back on Demo; Azurite tests in Docker | PA 3.1 to 3.6 (asset store) |
| WC216-R041 | Content Safety resource (S0, `southindia`) with local auth off, a private endpoint where the kind supports it, a role assignment and the catalogue lines; created only after ADR-061 is accepted and the spend is authorized | apply read-back on Demo and scanner adapter tests with a fake in Docker | PA 4.1 to 4.6 |
| WC216-R042 | A registry row with a retired or unknown model id returns `vendor_not_enabled` before any spend | registry test, Docker | GE-R024 (Pack E) |
| WC216-R043 | Output is JPEG, sRGB, within 8 MB and Meta's size and aspect range; anything else is refused in the pre-flight; a re-encode keeps WAOOAW's own provenance metadata | job and stamper tests, Docker | GE-R025 (Pack E) |
| WC216-R044 | The processing region of the image vendor ("global, any Google location") and the scanner's (`southindia`) are recorded with every job | job test, Docker | GE-R026 (Pack E) |
| WC216-R045 | A render with no approved brief artifact is refused before any vendor call (C-058) | `MediaJobService` test, Python Docker | GE-R001 (Pack E) |
| WC216-R046 | A final render with no approved preview is `ladder_not_satisfied` (level 3 case 5) | ladder integration test | GE-R002 (Pack E) |
| WC216-R047 | A request using a person's likeness without a consent id is `likeness_consent_missing` and is not released (level 3 case 6) | job test | GE-R003 (Pack E) |
| WC216-R048 | `media.estimate` creates no vendor call and no hold; `media.render` runs only with a `RESERVED` receipt | gateway and estimate tests | GE-R004 (Pack E) |
| WC216-R049 | Every vendor output passes `IContentSafetyScanner`; `BLOCKED` and `UNAVAILABLE` both give `QUARANTINED` and store nothing for delivery | scanner fake tests | GE-R005 (Pack E) |
| WC216-R050 | `label_failed` never releases an asset; the label plan from the rule set is applied (metadata always; visible label per rule) | `LabelStamper` test with rule-set fixtures | GE-R006 (Pack E) |
| WC216-R051 | A vendor failure retries once inside the allowance; a second retry returns `NEEDS_OWNER_YES` | job and credit tests | GE-R007 (Pack E) |
| WC216-R052 | The same `(invocationId, toolRequestId)` returns the same job and charges once | idempotency test | GE-R008 (Pack E) |
| WC216-R053 | The job result contains no URL or path; assets are addressed by id and digest only | result schema test | GE-R009 (Pack E) |
| WC216-R054 | The asset store is private: no anonymous read; one tenant cannot read another's asset | storage and row-security tests, Docker with a local blob emulator | GE-R010 (Pack E) |
| WC216-R055 | Retention and erasure remove assets and write a deletion record | retention test with a fake clock | GE-R011 (Pack E) |
| WC216-R056 | A secret scan of the image, logs and results finds no vendor key | secret-pattern scan | GE-R012 (Pack E) |
| WC216-R057 | The image prompt layer forbids photoreal people and medical or before-and-after content; a fixture brief that asks for them is refused | prompt-layer fixture test | GE-R013 (Pack E) |
| WC216-R058 | Clip, avatar and voice kinds return `vendor_not_enabled` in every environment until their registry rows are enabled | registry test | GE-R014 (Pack E) |
| WC216-R059 | Content-walkthrough replay: three previews, one chosen, a final, with a fake vendor and fake scanner; costs metered, a skipped rung refused | acceptance replay, Docker | GE-R015 (Pack E) |
| WC216-R060 | With the scanner unavailable the preflight refuses with `safety_unavailable` **before any vendor spend** | job test with a down scanner, Docker | GE-R016 (Pack E) |
| WC216-R061 | Scanner retry, timeout and circuit-breaker behaviour: bounded retries, then fail closed and breaker open | scanner client test with a fake clock | GE-R017 (Pack E) |
| WC216-R062 | On any non-`CLEAR` verdict no bytes exist in logs, disk, blob or quarantine; only metadata | storage and log scan test | GE-R018 (Pack E) |
| WC216-R063 | The proof record (ADR-044 split) is written before the store; if it fails the job is `QUARANTINED` | job test | GE-R019 (Pack E) |
| WC216-R064 | The reportable class halts the relationship, raises `CSAM_DETECTED` and records the measured verdict-to-halt time; no automatic external submission | integration test with a fake CE (needs CE-3) | GE-R020 (Pack E) |
| WC216-R065 | The proof store holds no image, prompt text or category payload | proof-store content test | GE-R021 (Pack E) |
| WC216-R066 | The upload kind is refused while `mediaUploads` is off (the setting `dma_media_uploads_enabled`, default off) | settings contract test | GE-R022 (Pack E) |
| WC216-R067 | The scanned digest equals the stored digest (the scan runs after labelling) | job test | GE-R023 (Pack E) |
| WC216-R068 | The seven pre-flight checks run in the order of section 3 and the first failure stops the action with its code | `PreflightChain` unit tests, .NET Docker runner | GG-R001 (Pack G) |
| WC216-R069 | An approved item edited after approval is refused (`NOT_APPROVED` or `DIGEST_MISMATCH`) (level 2 case 10) | existing publish tests extended | GG-R002 (Pack G) |
| WC216-R070 | The same publish request twice produces one post and returns the same receipt (level 2 case 11) | `PublicationService` test with PostgreSQL in Docker | GG-R003 (Pack G) |
| WC216-R071 | Same idempotency key with a different request hash is `IDEMPOTENCY_CONFLICT` before any provider call | service test | GG-R004 (Pack G) |
| WC216-R072 | A failure after container creation resumes from the stored container id and creates exactly one post (level 2 case 12) | fake Graph client test, Docker | GG-R005 (Pack G) |
| WC216-R073 | If the container is already published, no second `media_publish` call is made | fake Graph client test | GG-R006 (Pack G) |
| WC216-R074 | An expired connection returns `CREDENTIAL_EXPIRED`, sets `NEEDS_REPAIR`, is not retried and leaves the item approved and waiting (level 2 case 13) | existing and new tests | GG-R007 (Pack G) |
| WC216-R075 | A timeout enters `RECONCILING`; the worker checks the provider first and never publishes again | worker test with a fake clock | GG-R008 (Pack G) |
| WC216-R076 | A provider content refusal returns to DMA as a rewrite reason, spends nothing, and requires a new digest and new policy check | integration test with fakes | GG-R009 (Pack G) |
| WC216-R077 | `MediaDeliveryUrlService` issues URLs only for approved digests, valid from container creation until the container is `FINISHED`, `PUBLISHED` or failed and never past the 24-hour container life, multi-fetch, revoked on settle, and logs them by digest | service test | GG-R010 (Pack G) |
| WC216-R078 | Publishing to an account outside `SandboxAccountIds` is refused while `PublishSandboxOnly` is set (FD-24) | existing test extended | GG-R011 (Pack G) |
| WC216-R079 | The kill switch and an emergency stop stop publication; a late success is recorded as evidence only | pre-flight and worker tests | GG-R012 (Pack G) |
| WC216-R080 | `ICustomerConnectionInterface` still has no member that returns a key; the Graph client never logs a token | interface test and secret-pattern scan | GG-R013 (Pack G) |
| WC216-R081 | Item state mapping of section 6 holds for each publication state | state mapping test | GG-R015 (Pack G) |
| WC216-R082 | Facebook text publishing behaves exactly as before | existing WC-149 and WC-174 tests stay green | GG-R016 (Pack G) |
| WC216-R083 | On Demo with the tester app and a fake media host: approved post, scheduled slot, one Instagram post, receipt on the timeline, in a replay that reads the results file | acceptance replay in Docker; no live provider without a Founder start | GG-R017 (Pack G) |
| WC216-R084 | Pre-flight 1 calls `Check` and the CE `REAL_WORK_EXECUTE_STEP` with both evidence ids before the provider call; a missing or stale scope confirmation refuses publication (REQ-12 C7) | `PublicationService` and pre-flight tests, Docker | GG-R018 (Pack G) |
| WC216-R085 | A changed connected account or a slot outside the confirmed window is refused with `SCOPE_TARGET_CHANGED`; `PublishAuthority` is re-read at dispatch (C5, C8) | pre-flight tests, Docker | GG-R019 (Pack G) |
| WC216-R086 | Publishing outside the sandbox list stays refused until the Founder lifts the limit, and the lift is not enabled until CE-2 has landed | settings contract test and CE-2 dependency check | GG-R020 (Pack G) |
| WC216-R087 | The capability rule set carries its fetch date and an expiry; an expired rule set raises `CAPABILITY_STALE` | rule-set test, Docker | GG-R022 (Pack G) |
| WC216-R088 | After the container is `EXPIRED` a resume creates a new container and a new intent step and never reuses the old id | fake Graph client test, Docker | GG-R023 (Pack G) |
| WC216-R089 | A missing Page Publishing Authorization maps to `ACCOUNT_UNSUPPORTED` with the owner message; `config_issue` is `RECONCILING` with the reason shown | adapter test, Docker | GG-R024 (Pack G) |
| WC216-R090 | No provider call runs without a Constitutional Engine decision id (contract test over every provider-facing method) | contract test, Docker | GG-R025 (Pack G) |
| WC216-R091 | Slice exit: on Demo with the tester app, one content-to-publish flow runs end to end (policy check, exact-version approval, scheduled slot, one post, receipt, results event) and the ladder saves at least half of the credits against producing finals directly | Demo acceptance with synthetic customers and the tester account; the ladder saving is measured from the call ledger | delivery path S2 |

## Founder Gates

- Accept the image vendor and its processing region (outside India) after counsel's view on the owner-facing wording.
- Authorize the asset store and Content Safety spend; ADR-061 is accepted.
- Lifting `PublishSandboxOnly` for a named pilot owner is a separate Founder act (FD-24, FA-3) and is not part of this contract; it needs WC-214 landed under its binding sentence.
- Meta App Review and Business Verification for real customers are outside this contract.

## Docker Validation Path

| Stack | Command pattern |
|---|---|
| Python (PR, AIR, DMA, WBE, trust layer) | `docker compose --profile test-python run --rm test-runner-python pytest <path> -v` and `... ruff check src/` |
| .NET (BP, CE) | `docker compose --profile test-dotnet run --rm test-runner-dotnet dotnet test <project> --filter <name>` |
| .NET tests that need PostgreSQL | the Testcontainers `docker run` command in section 4 of the start-here page |
| Requirement ledger | `scripts/validate_requirement_ledger.py` in the Python runner |
| Replay and acceptance | the synthetic-customer harness (`scripts/run_acceptance_with_synthetic_customers.sh`); the verdict is in `OUT/results.jsonl`, not the green tick |
| Before the final commit | `sh scripts/run_platform_state_refresh.sh`, then `scripts/prepare_pr_body.sh` with `--expected-worktree "$PWD" --expected-head "$(git rev-parse HEAD)"`; the Founder merges |

Coverage gates stay at 90% line and 80% branch. Commit subjects follow `validation/commit-message-policy.json`. Every `src/` file starts with the C-059 header naming the pack section it implements.

## Demo, Then UAT, Then Production

1. **Docker:** every row passes in the Docker runners at the head recorded in the pull request.
2. **Demo:** each switch is turned on by a Founder-authorized settings pull request that quotes the authorization (S5, S8) and a Founder-started deployment. Demo runs with synthetic customers unless the story says otherwise.
3. **UAT:** not provisioned for these components. `uat.json` stays `{}` until the Founder authorizes values; any UAT start also needs the items marked UAT in the Production readiness list of the handover memo.
4. **Production:** same rule, after the Founder's gates for this slice and the Production readiness list. Nothing here turns a switch on in Production.

## Rollout And Rollback

Every new key is a default-off `dma_*` setting. Rollback of any story is the same three moves: set the story's switch off through the settings path (a settings change, no image change); if an image is at fault, redeploy the previous image digest; database changes are additive and idempotent update-class files, so nothing is dropped. Each pack below adds its own steps.

### Pack I: rollout and rollback

Flag `dma_policy_checks_enabled`, off by default; until on, no outbound item reaches execution on a DMA proposal. Stage 1 on Demo with fakes
for the consent reader and the model. Rollback: flag off; verdict rows are append-only and ignorable.

### Pack K: rollout and rollback

Flag `dma_scheduler_enabled`, off by default; until on, an approved artifact dispatches immediately as it does today. Stage 1 on Demo with
the Founder's Facebook Page and a fake provider for Instagram. Rollback: flag off; waiting workflows are cancelled by a
documented signal; bookings are ignorable.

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

- Every row of the index has its test passing in Docker at the head recorded in the pull request body, and `scripts/validate_requirement_ledger.py` passes against the ledger bound to this file's digest.
- Each pack's own done oracle (below) is satisfied for the rows this contract carries.
- The slice exit row is evidenced as its test says; the Founder reads the verdict where the test says so.
- Author review, then the Founder reviews and merges; the implementer does not merge. `PROJECT_STATE.md` is updated at session close.

### Pack I: done oracle

Pack I is built when GI-R001 to GI-R015 pass in Docker at the recorded head, the CE evaluator tests are unchanged, the flag is off
by default, the Founder's beauty rule-set fixture passes, and a replay shows a blocked, a changed and a held item. Nothing is
deployed without a separate Founder start.

### Pack K: done oracle

Pack K is built when GK-R001 to GK-R013 pass in Docker at the recorded head with the Temporal test environment, the flag is
off by default, and a synthetic-customer replay shows a post scheduled, moved by the quiet window and published once. Nothing
is deployed without a separate Founder start.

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

### Pack I: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 13.1 | Window lengths (WhatsApp 24 hours; Instagram private-reply window) are rule-set data and must be re-read from the providers before activation | Platform IT Expert, Founder (long-lead playbook) |
| 13.2 | Legal readings (AI labels, likeness, DPDP, retention, WhatsApp AI clause, review-reply automation): the **stricter reading** of FD-19 applies until counsel advises | Founder (FA-1), counsel |
| 13.3 | Rule-set content for the beauty domain pack (allowed and prohibited claims) | Founder, then the domain owner |
| 13.4 | Group J must exist (or a fake) before consent and window checks run for real | Pack J |

Stop and raise a blocker if any design lets a model lower a deterministic verdict, allows on failure, or stores a customer's
message text outside the artifact.

### Pack K: open decisions and stops

**Decided since this pack was written** ([dma-mesh-decision-record.md](dma-mesh-decision-record.md)): section 3.6 adopts the launch defaults (2 Instagram and 1 Facebook post a day, quiet window 22:00 to 08:00 in the business's time zone, 30-minute gap, one retry after 5 minutes for non-spending actions) and FD-23 and FD-24 (the calendar and publish path are the Agent Operation's; the sandbox limit applies). Rows 15.1 and 15.2 are therefore answered; 15.3 stays open. **Quiet hours are two different things:** the publishing quiet window here is a schedule setting for posts; `quiet_hours` in pack I protects messages to people, and the owner alert quiet hours (23:00 to 06:00) are the alert policy of pack N. They are separate settings and must not be merged.

| # | Question | Owner |
|---|---|---|
| 15.1 | Real caps, quiet window, gap and retry delay per plan (all placeholders here) | Founder, Business Architect |
| 15.2 | Whether the quiet window follows the owner's time zone or the audience's | Founder |
| 15.3 | Whether the scheduler is its own Temporal task queue (capacity, ADR-015) | Platform Architect |

Stop and raise a blocker if any design lets DMA run or retry the queue, auto-retries a spending action, or extends an
approval.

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
