# WC-213 - Owner Memory And Loop: Connections, Context, Improvement Ledger, Owner Messages And Proposal Approval

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
| Evidence status | Authority APPROVED in part; Implementation PARTIAL (PRs #720, #721); Verification PARTIAL; deployment not witnessed |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract |
| Objective | The platform remembers what it learned, tells the owner plainly, lets her approve proposals, and learns from results |
| Customer value | With contract 1, **9 of the 42 skills are ready** (7 of the 18 Starter skills): the on-ramp skills of WC-214; Meta connections keep working past January |
| Skills enabled | enables the nine first-release skills (WC-214) |
| Technology stacks clubbed | Business Platform .NET, SQL init chain, settings and Terraform (Graph version) |
| Depends on | WC-212 merged (settings keys, catalogue rows, fixtures) |
| Parallel with | Can run beside WC-215 (different files), after WC-212 |
| Roadmap | Not an item of `ROADMAP.md`; the Founder approved the deviation for the DMA mesh work (WC-208). `ROADMAP.md` is not edited |
| Decision | `architecture/reference/components/dma-mesh-sequencing-analysis-and-decision.md` (engine first) |
| Handover | `strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md` |

### Status note (2026-12-22, Platform IT Expert, WC-225 Story 0)

The Status row below is the text written at authoring time and is kept. Evidence-supported status by dimension:

| Dimension | Value | Evidence |
|---|---|---|
| Authority | APPROVED (roadmap deviation for the DMA mesh work, WC-208, only) | Record Control Roadmap row; no current-session authorisation of this contract found in the repo |
| Implementation | PARTIAL | Ledger rows: 64 PASS, 3 PLANNED, 1 FOUNDER_RESERVED |
| Merge | MERGED (PRs #720, #721; also named in #739) | Delivery ledger; attribution is rule-derived from commit and branch text, not proof of completion |
| Deployment | NOT_WITNESSED | No Environment Deployment run or read-back named in the contract |
| Verification | PARTIAL | 64 of 68 ledger rows PASS; the rest are open or Founder-reserved |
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

- The publishing part of approvals (artifact, evidence, scope act) is in WC-215.
- Exception-only approval (REQ-10) is deferred by the Enterprise Architect.

## Traceability To The Blueprint

Trace key: **groups** are the 14 API groups of the mesh blueprint (`strategy/dma-brainstorm/sa-mesh.html`); **steps** are steps of its twelve-step worked journey; **build order** is the start-here page.

| Trace | Value |
|---|---|
| Groups | H, B, L, N, F (approval core), O (Business Platform part) |
| Journey steps | 3 (context), 7 (proposal stored), 8 (owner digest), 12 (results and ledger) |
| Build order | Build order rows 6, 8, 9, 12; the approval core of 7 |
| ADRs | ADR-063, ADR-068; REQ-12 conditions C1 to C12 (core part); ADR-070 (router), ADR-071 (closed vocabularies) |
| Sources | `architecture/reference/components/dma-group-h-connections-build-pack.md`; `architecture/reference/components/dma-group-g-executors-build-pack.md`; `architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md`; `architecture/reference/components/dma-group-n-owner-notifications-build-pack.md`; `architecture/reference/components/dma-group-o-conversation-layer-build-pack.md`; `architecture/reference/components/dma-group-f-approvals-build-pack.md`; `architecture/reference/components/dma-mesh-spec-graph-version-move.md` |
| Also read | `dma-mesh-implementation-start-here.md`, `dma-mesh-decision-record.md` (FD-1 to FD-25), `dma-mesh-platform-architect-2026-12-10.md`, `dma-mesh-it-expert-facts-2026-12-10.md`, the wire contract under `architecture/reference/api-specs/` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Per the Execution Instructions, implement every story first and test once at the end.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | Graph API version move: `graph_api_version` as a required per-environment setting (v27.0) | WC-212 story 2 (settings machinery) | WC213-R001 to WC213-R010 |
| 2 | Connection facts, scope map, events and the Meta scope extension (pack H, pack G scope step) | the Graph move; the Meta tester app (Founder) | WC213-R011 to WC213-R026 |
| 3 | Context read and proposal provenance (pack B) | ADR-068 | WC213-R027 to WC213-R036 |
| 4 | Improvement ledger: prediction, result, reconciliation, lesson, score, benchmarks (pack L) | ADR-068 | WC213-R037 to WC213-R047 |
| 5 | Owner digest and alerts (pack N) | none | WC213-R048 to WC213-R059 |
| 6 | Conversation routing in Business Platform: several pinned skills, and a stopped relationship (pack O) | WC-212 conversation layer | WC213-R060 to WC213-R061 |
| 7 | Approval core: a proposal becomes an item the owner approves (pack F, core rows) | REQ-12 answered | WC213-R062 to WC213-R067 |
| 8 | Memory and loop exit | all previous stories | WC213-R068 |

## Canonical Requirement Index

One stable `WC213-RNNN` identifier per normative obligation. The last column is the source requirement it carries over unchanged; a row marked `none` is blocked until its pack exists and the Founder accepts it.

| ID | Requirement | One test and where | Source requirement |
|---|---|---|---|
| WC213-R001 | `graph_api_version` is a closed `feature_settings` key that accepts only a well-formed version (`v27.0`, `v9.1`) and rejects `27.0`, `v27`, `../evil`, an empty string, a boolean and surrounding spaces, before Terraform (S4, S6) | `test_graph_api_version_accepts_only_well_formed_versions` (parametrized) in `tests/pipeline/test_goal006_deployment_inputs.py`; PY, that file | GVM-R001 (specification) |
| WC213-R002 | `create_inputs` refuses any environment (demo, uat, prod) whose merged settings lack `graph_api_version`, naming the key; there is no default | `test_every_environment_requires_graph_api_version` in the same file; PY, that file | GVM-R002 (specification) |
| WC213-R003 | The workload module takes `ProviderConnections__Meta__GraphVersion` and web `META_GRAPH_API_VERSION` from `var.feature_settings.graph_api_version`; no version literal remains in the module; a null value emits no variable | `test_wc149_connection_settings_and_warm_ai_runtime_reach_every_environment` updated (line 1821: assert the variable reference, assert `v21.0` absent) in `tests/pipeline/test_goal006_terraform_foundations.py`; PY, that file | GVM-R003 (specification) |
| WC213-R004 | The three settings files carry Founder-authorized values and pass the closed-key validation and the base-plus-override merge (S3) | `test_platform_settings_files_carry_a_valid_graph_api_version` in `tests/pipeline/test_goal006_deployment_inputs.py`; PY, that file | GVM-R004 (specification) |
| WC213-R005 | `MetaConnectionOptions.From` returns the configured well-formed version and throws, without echoing the value, when it is missing or malformed; `DefaultGraphVersion` no longer exists | `OnlyWellFormedGraphVersionsAreAccepted` rewritten (cases `v27.0`, `v9.1` accepted; `""`, missing, `../evil`, `27.0` throw) in `ProviderConnectionHttpTests.cs`; BP, `ProviderConnectionHttpTests` | GVM-R005 (specification) |
| WC213-R006 | The Business Platform host does not start without `ProviderConnections:Meta:GraphVersion` | `BusinessPlatformDoesNotStartWithoutAGraphVersion` (existing `WebApplicationFactory` pattern in `InfrastructureWorkflowCoverageTests.cs`); BP, `InfrastructureWorkflowCoverageTests` | GVM-R006 (specification) |
| WC213-R007 | Every URL the Meta client builds (OAuth dialog, `oauth/access_token`, `me/accounts`, page posts, Instagram media, page feed) carries the configured version, and no test fixture names a real version (fixtures use `v99.0`) | `EveryGraphCallCarriesTheConfiguredVersion` (theory over all client methods) in `ProviderConnectionHttpTests.cs`; fixtures at lines 29, 85, 113, 269 and `SocialProviderClientTests.cs:602` updated; BP, `ProviderConnectionHttpTests` and `SocialProviderClientTests` | GVM-R007 (specification) |
| WC213-R008 | The Conversions API delivery uses `META_GRAPH_API_VERSION`; without a well-formed value it does not call Meta | `deliversToMetaOnlyWithAConfiguredGraphVersion` in `web/lib/marketing-server.test.ts`; TS, `lib/marketing-server.test.ts` | GVM-R008 (specification) |
| WC213-R009 | No Graph version literal (`graph.facebook.com/v\d`, `ProviderConnections__Meta__GraphVersion = "v`, `GraphVersion = "v`) remains in runtime sources: `src/**/*.cs`, `web/lib`, `web/app`, `infrastructure/terraform` | `test_no_graph_version_is_pinned_in_runtime_sources` in new `tests/pipeline/test_graph_version_pins.py`; PY, that file | GVM-R009 (specification) |
| WC213-R010 | The set of Graph calls the client can make equals a reviewed inventory (`POST oauth/access_token`, `GET me/accounts`, `GET {page}/posts`, `GET {page}?fields=instagram_business_account`, `GET {ig}/media`, `POST {page}/feed`, the OAuth dialog), and the Meta changelogs v22.0 to v27.0 were read against it; the review result is attached to the PR | `MetaGraphClientIssuesOnlyTheReviewedCalls` in `ProviderConnectionHttpTests.cs` (the inventory constant is the reviewed list); BP, `ProviderConnectionHttpTests` | GVM-R010 (specification) |
| WC213-R011 | Terminating a hire purges the customer's provider secrets and connection rows for that relationship | termination test, .NET Docker runner | GH-R020 (Pack H) |
| WC213-R012 | Swapping the custody backend keeps every connection readable through the same interface | contract test, .NET Docker runner | GH-R021 (Pack H) |
| WC213-R013 | The scope map and readiness comparison take Google rows as data with no Google-specific code path, and the fixture matrix of GH-R006 passes for a `GOOGLE` fixture with no live token | pure-function test, Docker | GH-R026 (Pack H) |
| WC213-R014 | `ConnectionFacts` and H2 carry scopes, health and times, and **never** a key, token, vault path or secret-like value | contract test over the response schema and a pattern scan, .NET Docker runner | GH-R001 (Pack H) |
| WC213-R015 | `ICustomerConnectionInterface` still has no member that returns a key (WC174-R034) | existing interface test stays green | GH-R002 (Pack H) |
| WC213-R016 | `health` is derived exactly per section 6 for each status and time fixture | `ConnectionHealthDeriver` unit test, Docker | GH-R003 (Pack H) |
| WC213-R017 | A revoke writes `connection.changed` in the same transaction; if the transaction rolls back no event exists | BP test with PostgreSQL in Docker | GH-R004 (Pack H) |
| WC213-R018 | PR applies each event once (duplicate `eventId` ignored) and cancels queued executions for that provider within the test interval | `ConnectionEventConsumer` test, Python Docker | GH-R005 (Pack H) |
| WC213-R019 | `ScopeReadiness` returns the four results for the fixture matrix and never `READY` for publish without `forPublish` scopes | pure-function test, Docker | GH-R006 (Pack H) |
| WC213-R020 | A skill needing a new scope produces `SCOPE_UPGRADE_NEEDED` and one prompt; the existing capability keeps working (level 3 case 10) | PR test with a fake notifier, Docker | GH-R007 (Pack H) |
| WC213-R021 | After revoke, DMA is invoked with that channel absent and answers on public data; no queued post for it remains (level 3 case 9) | PR and DMA replay, Docker | GH-R008 (Pack H) |
| WC213-R022 | A publish refusal sets `NEEDS_REPAIR`, is not retried, and leaves the approved artifact waiting | existing publish tests extended, Docker | GH-R009 (Pack H) |
| WC213-R023 | H2 refuses another tenant's relationship (404) and any non-PR caller (403) | route authorization test, Docker | GH-R010 (Pack H) |
| WC213-R024 | Existing customer routes behave as before | existing provider-connection tests stay green, Docker | GH-R011 (Pack H) |
| WC213-R025 | A secret-absence scan of the PR and DMA images and the test logs finds nothing | existing scan job, Docker | GH-R012 (Pack H) |
| WC213-R026 | The Meta connect flow requests the extra scopes only through an explicit owner re-consent step; an existing Page-only connection reports no `META_INSTAGRAM` until it is upgraded | connection service tests, .NET Docker runner | GG-R021 (Pack G) |
| WC213-R027 | `context.read` returns facts, profile, goals, connections, approved offers and brand for the relationship only, each with provenance and retention | context service test, .NET Docker runner | GB-R001 (Packs B and L) |
| WC213-R028 | A `FINDING` or `PROFILE_LABEL` proposal without provenance is refused (`DMA_PROVENANCE_MISSING`) | `ProposeAsync` test | GB-R002 (Packs B and L) |
| WC213-R029 | Said and Observed values for one fact are stored side by side; neither overwrites the other (level 1 case 1) | context test | GB-R003 (Packs B and L) |
| WC213-R030 | The platform writes observed facts; a DMA attempt to write one is refused | proposal test | GB-R004 (Packs B and L) |
| WC213-R031 | A goal proposal without a baseline and a measure is refused | goal test | GB-R005 (Packs B and L) |
| WC213-R032 | The context read carries no credential-like value | contract and pattern scan | GB-R006 (Packs B and L) |
| WC213-R033 | The owner can correct, hide or confirm an agent item and the correction wins over the proposal | existing item tests extended | GB-R007 (Packs B and L) |
| WC213-R034 | Another relationship's context cannot be read: `scope_denied`, logged (level 2 case 8) | row-security test, PostgreSQL in Docker | GB-R008 (Packs B and L) |
| WC213-R035 | Purge by `google_derived` tag removes tagged rows and writes a deletion record | purge test, Docker | GB-R020 (Packs B and L) |
| WC213-R036 | An erasure never rewrites a ledger row; it appends a deletion record | ledger test, Docker | GB-R021 (Packs B and L) |
| WC213-R037 | A prediction is a range with confidence and horizon; a single number is refused | ledger test | GL-R001 (Packs B and L) |
| WC213-R038 | A result outside the range is reconciled as `inRange: false` with the error size and a lesson can be recorded (level 2 case 6) | reconciliation test | GL-R002 (Packs B and L) |
| WC213-R039 | A skill asking for a score with 3 weeks of data gets `not_enough_data`; no score is invented (level 2 case 7) | score test | GL-R003 (Packs B and L) |
| WC213-R040 | DMA cannot write a result; only platform events map to results; an `AGENT_STATED` value never reconciles | result mapping test | GL-R004 (Packs B and L) |
| WC213-R041 | A result with no prior prediction is stored flagged `prediction_missing`, with no learning claim | ledger test | GL-R005 (Packs B and L) |
| WC213-R042 | Benchmarks carry source and date and contain no data from another customer (level 2 case 9) | benchmark test with a pooling-detector fixture | GL-R006 (Packs B and L) |
| WC213-R043 | Event replay and reorder resolve to one logical result by `eventId` and `sequence` | event mapping test | GL-R007 (Packs B and L) |
| WC213-R044 | Google-derived raw rows older than 30 days are purged; derived numbers keep their date and source | retention job test, fake clock | GL-R008 (Packs B and L) |
| WC213-R045 | Erasure removes context and ledger rows for the relationship and writes a deletion record | erasure test | GL-R009 (Packs B and L) |
| WC213-R046 | A `PREDICTION` or `LESSON` proposal never appears on the owner's calendar | routing test | GL-R010 (Packs B and L) |
| WC213-R047 | Profiling and content replays: prediction before acting, result by event, reconciliation computed, lesson read at the next run | acceptance replay, Docker | GL-R011 (Packs B and L) |
| WC213-R048 | A declared event is classified by the policy for each row of section 4; the request cannot choose class or channel | `tests/business-platform.Tests/AlertPolicyTests.cs` extended, .NET Docker runner | GN-R001 (Pack N) |
| WC213-R049 | A request containing a class or channel is rejected with `ALERT_CLASS_NOT_ALLOWED` | controller test, Docker | GN-R002 (Pack N) |
| WC213-R050 | Eight waiting approvals produce one primary message per day for the relationship; a ninth updates the same alert | `ApprovalDigestBuilder` test, Docker | GN-R003 (Pack N) |
| WC213-R051 | `SAFETY` is `FLOOR`, bypasses quiet hours, is uncounted and cannot be muted | existing policy tests stay green; one new row | GN-R004 (Pack N) |
| WC213-R052 | An `ACTION_REQUIRED` digest at 23:30 India time reaches the portal and is held for WhatsApp (`PORTAL_ONLY_QUIET_HOURS`) | policy test | GN-R005 (Pack N) |
| WC213-R053 | WhatsApp is not sent without consent, with STOP, with the gate closed, when muted or when the allowance is exhausted; the portal always receives it | existing WhatsApp decision tests extended | GN-R006 (Pack N) |
| WC213-R054 | The body is composed in the owner's language when known and falls back to English; the text offers one clear next step and no `approve_routine` action | composer test with fixtures (Marathi, Hindi, English), Docker | GN-R007 (Pack N) |
| WC213-R055 | The digest names counts and titles only; no customer message text or contact detail | composer test | GN-R008 (Pack N) |
| WC213-R056 | Delivery failure on WhatsApp leaves the portal delivery and appends `alert.failed` | worker test with a failing sender, Docker | GN-R009 (Pack N) |
| WC213-R057 | The same declaration twice (same dedup key) returns the same alert (`deduplicated: true`) | service test, Docker | GN-R010 (Pack N) |
| WC213-R058 | PR declares `EXECUTION_SLIPPED` after a scheduler slip and `CONNECTION_ACTION` after a connection event, once each (packs K and H) | PR test with a fake BP client, Docker | GN-R011 (Pack N) |
| WC213-R059 | An unknown signal is refused (`ALERT_SOURCE_UNKNOWN`), never guessed | policy test | GN-R012 (Pack N) |
| WC213-R060 | With the flag off, `ResolveChannelSkillAsync` behaves exactly as before; with it on and several skills pinned, no `CONVERSATION_SKILL_SELECTION_REQUIRED` is raised and the router's choice is used | `ConversationService` tests, .NET Docker runner | GO-R004 (Pack O) |
| WC213-R061 | A stopped relationship receives no composed message and no routing decision (`EnsureRelationshipNotStopped` is preserved) | `ConversationService` test, .NET Docker runner | GO-R016 (Pack O) |
| WC213-R062 | The window is read from settings per plan; a missing setting in an environment fails start-up loudly | settings contract test (ADR-058), Docker | GF-R007 (Pack F) |
| WC213-R063 | `approval.decided` reaches PR; if the push fails, polling dispatches within the polling interval and never twice | PR test with a failing notifier, Docker | GF-R008 (Pack F) |
| WC213-R064 | Withdraw moves `PROPOSED` to `SUPERSEDED`; a withdrawn artifact cannot be approved | BP test, Docker | GF-R009 (Pack F) |
| WC213-R065 | Only the customer owner or a named delegate may approve; another tenant's artifact is not accessible (404) | existing tenant-isolation tests extended, Docker | GF-R011 (Pack F) |
| WC213-R066 | The timeline shows one plain sentence per event, including expiry and withdrawal, in the owner's language | timeline tests, Docker | GF-R012 (Pack F) |
| WC213-R067 | A DMA proposal is stored through `ProposeAsync` as a suggestion item (origin `AGENT`, never applied); it creates **no** WC-170 artifact until the owner approves a version (FD-23) | BP test with PostgreSQL in Docker | GF-R014 (Pack F) |
| WC213-R068 | Memory and loop exit: on Demo with fakes, a proposal from a replayed skill is stored with provenance, reaches the owner in a digest in her language, is approved by her, a prediction is recorded before acting and a later result event is reconciled; start-up fails without a Graph version | acceptance replay, Docker; the Founder reads the verdict | sequencing decision step 2 |

## Founder Gates

- Authorize the implementation session.
- Graph version value per environment (UAT and Production explicit `v21.0` first, moved by 2027-01-14); if this contract has not merged by 2027-01-02 the Graph move is split into its own pull request.
- The Meta tester app and named testers (to try the scope step).
- Submit the nine WhatsApp templates (the digest uses the portal until approved).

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

### Pack H: rollout and rollback

H1, H2 and the readiness comparison are additive and ship first with no behaviour change. H4 and H5 ship behind the flag
`dma_connection_events_enabled`, off by default; the existing daily health alert remains the fallback. Rollback: turn the flag off; the
outbox rows are ignorable; no migration needs undoing. The custody experiment keeps its own exit path.

### Pack G: rollout and rollback

Flag `dma_instagram_publish_enabled`, off by default, per environment. Stage 1: Docker with a fake Graph client. Stage 2: Demo with the
tester app and the Founder's own test account, started by the Founder. Rollback: flag off; the Agent Operation item keeps
working for Facebook text publishing; `publication_intents` rows are append-only and ignorable.

### Packs B and L: rollout and rollback

Flags `dma_context_read_enabled` and `dma_improvement_ledger_enabled`, off by default. Tables are new and append-only; rollback is the flag; no destructive
migration. Stage 1 on Demo with a synthetic customer. Nothing is shown to an owner as an "improvement score" until the data
minimum is met.

### Pack N: rollout and rollback

N1 ships behind the existing proactive WhatsApp gate (off by default) and a flag `dma_agent_declared_alerts_enabled`, off by default. Stage 1
on Demo with sandbox recipients only. Rollback: flag off; the existing alert sources are unaffected.

### Pack O: rollout and rollback

Default off (`dma_conversation_layer_enabled`). Demo first with synthetic customers; each language is a separate Founder-authorized setting after native-speaker sampling. Rollback: set the flag off; conversations return to the single-skill behaviour and the existing induction reply. No data migration; the language preference is an ordinary fact.

### Pack F: rollout and rollback

Rollout follows the existing WC-170 real-work gate (`ReadinessV1` shows `enabled` and `rollbackEpoch`). F2 and F3 ship behind
`dma_approval_expiry_enabled`, off by default,
so existing approvals are unaffected until the flag is turned on per environment. Rollback: turn the flag off; no migration
needs undoing because expiry is evaluated, not stored as a status change that older code cannot read (the expiry event is
an appended timeline record).

## Definition Of Done

- Every row of the index has its test passing in Docker at the head recorded in the pull request body (one full pass at the end), and `scripts/validate_requirement_ledger.py` passes against the ledger bound to this file's digest.
- Each source's own done oracle is satisfied for the rows this contract carries.
- The exit row is evidenced as its test says; the Founder reads the verdict where the test says so.
- Author review, then the Founder reviews and merges; the implementer does not merge. `PROJECT_STATE.md` is updated at session close.

### Pack H: done oracle

Pack H is built when GH-R001 to GH-R012 and GH-R020 to GH-R026 pass in Docker at the recorded head, the existing connection tests are unchanged, the
secret-absence scan is clean, and a synthetic-customer replay shows revoke stopping queued work and a scope-upgrade prompt.
Nothing is deployed without a separate Founder start.

### Pack G: done oracle

Pack G is built when GG-R001 to GG-R031 pass in Docker at the recorded head (GG-R030 and GG-R031 only if the Founder accepts ADR-069 decision 6; otherwise the stricter rule is tested instead), the Facebook text path and the WC-149 and
WC-174 publish tests are unchanged, no provider token is returned or logged, the Graph version comes from settings, and a replay
shows exactly one Instagram post through a fake host. Nothing is deployed, connected or published live without a separate
Founder start.

### Packs B and L: done oracle

Packs B and L are built when GB-R001 to GB-R008 and GL-R001 to GL-R011 pass in Docker at the recorded head, the existing Agent
Operation and real-work tests are unchanged, no cross-relationship read is possible, and a replay shows a prediction, a measured
result, a reconciliation and a lesson used on the next run. Nothing is deployed without a separate Founder start.

### Pack N: done oracle

Pack N is built when GN-R001 to GN-R012 pass in Docker at the recorded head, the existing alert and WhatsApp decision tests are
unchanged, no producer can choose a class or channel, and a Demo replay with sandbox recipients shows one digest for eight
approvals. Nothing is deployed without a separate Founder start.

### Pack O: done oracle

The profiling walkthrough replay passes through the router, an `OwnerMessage`, the composer and the planner with fakes in Docker; every composed message satisfies the voice linter; GO-R001 to GO-R025 pass; with the flag off nothing changes in the existing conversation tests; the two language gates are recorded; and no skill returns free prose.

### Pack F: done oracle

Pack F is built when GF-R001 to GF-R031 pass in Docker at the recorded head, the existing WC-170 decision and binding tests
stay green, the expiry flag is off by default, and a synthetic-customer replay shows dispatch refused before and allowed after
both decisions. Nothing is deployed without a separate Founder start.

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

### Pack H: open decisions and stops

**Decided since this pack was written** ([dma-mesh-decision-record.md](dma-mesh-decision-record.md)): FD-12 (Key Vault behind `ICustomerConnectionInterface` through AO-M1; callers see only the interface), FD-24 (the sandbox limit stays until the Founder lifts it for a named pilot owner), and the 60-second health cache as a launch default.

| # | Question | Owner |
|---|---|---|
| 14.1 | Custody: token vault (ADR-021) or Key Vault behind the interface (experiment of 26 Nov 2026); this pack is independent of the answer because callers see only the interface (REQ-02). **Trigger DECIDED 2026-12-10 (Enterprise Architect, record section 3.6):** Google is the second connector family, so the decision comes before any live Google token; the decision itself is **ROUTED to the Founder** | Enterprise Architect, Founder (Security Architect advises) |
| 14.2 | Meta permissions per skill depend on App Review outcomes; the scope map lists what is needed, not what is approved. Google: OAuth verification (4 to 6 weeks; whether Search Console and analytics scopes are sensitive is UNVERIFIED) starts when the connection is demonstrable on Demo, authorized by the Founder (EA batch 3 Q6) | Founder (long-lead playbook) |
| 14.4 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.6):** the Google path built is per-customer OAuth (D-GBP-1); the manager-invitation route is unverified and not built | Enterprise Architect (decided) |
| 14.3 | The 60-second health cache is a placeholder | Platform IT Expert |

Stop and raise a blocker if any design returns a key to a caller, lets DMA call H2, or requests a permission silently.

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

### Packs B and L: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 13.1 | Minimum data for a score (60 days is the worked-case placeholder) and the confidence wording | Founder after the pilot |
| 13.2 | Retention of derived numbers that outlast their Google source | Counsel (FA-1) |
| 13.3 | ADR-057 status; B writes through the existing intake and does not depend on it | Enterprise Architect |
| 13.4 | The public benchmark sources and their terms | Business Architect, Founder |

Stop and raise a blocker if any design lets DMA write a result, pools data across customers, or shows an improvement claim without a
baseline and a measured result.

### Pack O: open decisions and stops

| # | Decision or stop | Owner |
|---|---|---|
| 1 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.1):** REQ-14 is accepted as an extension of ADR-043 and TB-11, recorded as ADR-070 (PROPOSED, taken in the Founder's role pending his confirmation). BP still owns the pinned skills; skill resolution at session open and the crystallizer lock are unchanged | Enterprise Architect (decided); Founder (confirmation of ADR-070) |
| 2 | **Decided by the Chief Solution Architect on the Founder's direction (2026-12-10: the Founder does not write dialogue or translate; expert offices and DMA's own skills do):** the **Business Architect** owns the house voice text (L2 conduct and each L3 domain layer), carrying over the profiling tone the Founder approved. DMA's own skills **draft and translate natively** in Hindi and Marathi. A **second, different model scores each draft against a fixed rubric** (plain words, one question, natural phrasing, no literal translation); the rubric and a fixed test set are part of the fixtures. A language is enabled only after the score passes **and** a pilot owner who speaks it confirms by feedback that it sounds natural. An automated score alone cannot certify native quality, so the pilot-owner confirmation is kept. The Founder is not in this loop | Business Architect (owner), Platform IT Expert (rubric and test set) |
| 3 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.1):** the routing classification does not use `SKILL_COMPLETION`; it has its own operation kind `CONVERSATION_SERVICE` with purposes `ROUTE` and `COMPOSE`, a required conversation id and no skill block, on the same governed chain (ADR-070 decision 3). The kind stays disabled until the scrub is confirmed | Enterprise Architect (decided); Platform IT Expert (admit the kind, confirm or build the scrub) |
| 4 | The exact `OwnerMessage` field limits and the closing phrases per channel | Chief Solution Architect with the Platform IT Expert at plan time |
| Stop | Any design where a skill sends or writes prose to the owner directly, a router that selects a skill outside her plan, or a message that asks for a known fact | stop and raise a blocker |

### Pack F: open decisions and stops

**Decided since this pack was written** ([dma-mesh-decision-record.md](dma-mesh-decision-record.md)): FD-3 (exception-only approval not at launch; a later standing rule for named low-risk types only, REQ-10 stays with the Enterprise Architect), FD-4 (approval window 24 hours, 72 hours for a brief or calendar), FD-5 (owner plus one named delegate), FD-23 (the Agent Operation item is the owner's record; REQ-12 asks the Enterprise Architect to confirm).

| # | Question | Owner |
|---|---|---|
| 12.1 | REQ-10 exception-only mode (section 5.1). **REQ-12 is answered** (accept with conditions; scope from a per-artifact owner act, not from `PublishAuthority`) in the Enterprise Architect session record. A standing scope grant bound to Decision Space version, platforms, accounts, artifact types and an expiry is the later option and travels with REQ-10 | Enterprise Architect, Founder |
| 12.2 | Approval window default (24 hours) and per-plan values | Business Architect, Founder after the pilot |
| 12.3 | Whether a delegate (staff member) of the owner may approve DMA artifacts by default | Founder; existing Decision Space rules apply until decided |
| 12.4 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.11):** the stricter reading is confirmed for skills 2, 5, 11 and 11c (U5); a stop-rule, kill-switch, Emergency Stop or expiry pause is the execution of the approved artifact | Chief Solution Architect (applies); Enterprise Architect (the data file note, item 30) |
| 12.5 | **ROUTED to the Founder (batch 3 Q4):** name the approval window for an offer and for an email send; the 24-hour class applies until he does | Founder |

Stop and raise a blocker if any design lets DMA supply a digest, lets an artifact execute without both decisions, or lets an
approval cover a changed text.
