# WC-215 - S1 Know And Set Up: Connection Facts, Owner Notifications, Connected Instagram Read And Live Site Audit

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract |
| Slice | S1. A new owner gets a confirmed picture, a ranked gap list and a guided set-up, with no publishing yet. First value on day one. |
| Skills first served | 0, 1, 1b, P9, P10, BR |
| Roadmap | Not an item of `ROADMAP.md`; the Founder approved the deviation for the DMA mesh work (WC-208). `ROADMAP.md` is not edited |
| Handover | `strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md` |
| Constitutional basis | C-031, C-058, C-059, C-061, C-078, C-089, C-091 as each requirement cites |

## Authority And Scope

**Exit of the slice (delivery path):** Onboarding flow (first picture in 10 minutes from public data) with two pilot owners; "yes, that is my business" on at least 8 of 10 dimensions.

**Founder gate of the slice (delivery path):** Owner-only steps; connections only for the tester app.

**Environment of the slice (delivery path):** Demo with pilot owners (concierge)

In scope: the platform work listed in the stories below, built from the accepted build packs. Each requirement names its pack identifier in the last column of the index; the pack text is the specification and this contract is the authority to build it.

Out of scope, each needing its own authority: any lift of `PublishSandboxOnly`; any deployment, spend, provider activation or setting value in UAT or Production; any ADR, `ROADMAP.md` or Class 1 change; legal opinions; published prices; DMA skill content outside the tool loop.

### Known gaps stated honestly

- The skill content for 1b, P9, P10 and BR lives in the DMA image; the per-skill conversion list is owed by the Chief Solution Architect before this contract is authorized (handover memo, owed items).
- Nothing is published in this slice; `PublishSandboxOnly` stays on.

## Inputs

| Input | Source |
|---|---|
| Records it needs | ADR-063 (custody and the fetch route), ADR-062; WC-212 delivered on Demo. |
| Pack H | `architecture/reference/components/dma-group-h-connections-build-pack.md` |
| Pack N | `architecture/reference/components/dma-group-n-owner-notifications-build-pack.md` |
| Pack G | `architecture/reference/components/dma-group-g-executors-build-pack.md` |
| Pack C | `architecture/reference/components/dma-group-c-observation-build-pack.md` |
| Decisions | `architecture/reference/components/dma-mesh-decision-record.md` (FD-1 to FD-25) and `dma-platform-mesh-adr-requests.md` |
| Order, gates, settings, infrastructure | `architecture/reference/components/dma-mesh-implementation-start-here.md` and `dma-mesh-platform-architect-2026-12-10.md` |
| Wire contract | `architecture/reference/api-specs/agent-runtime-adapter-v1.1-tool-loop.overlay.openapi.yaml` and `schemas/agent-runtime-adapter-v1.1-tool-loop.schema.json` |
| Provider facts | `dma-mesh-it-expert-facts-2026-12-10.md` and `dma-mesh-ba-image-vendor-2026-12-10.md` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Each story ends with its requirements green at the recorded head before the next starts.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | Connection facts, scope map and events (pack H) | WC-212 stories 1 to 3 | WC215-R001 to WC215-R014 |
| 2 | Owner notifications and the approval digest (pack N) | WC-212 story 3 | WC215-R015 to WC215-R026 |
| 3 | Instagram scope extension and connected read (packs G and C) | WC-213 (Graph version) deployed; the Meta tester app exists (Founder) | WC215-R027 to WC215-R029 |
| 4 | Provider registry rows | Founder enters the Places key | WC215-R030 |
| 5 | Fetch worker for live `site.audit` | authentication choice decided (Enterprise Architect, Security Architect); Founder spend authorization | WC215-R031 |
| 6 | Slice exit | all previous stories | WC215-R032 |

## Canonical Requirement Index

One stable `WC215-RNNN` identifier per normative obligation. The last column is the pack requirement it carries over unchanged; a row whose pack column says "none (pack owed)" is blocked until the pack exists and the Founder accepts it.

| ID | Requirement | One test and where | Pack requirement |
|---|---|---|---|
| WC215-R001 | Terminating a hire purges the customer's provider secrets and connection rows for that relationship | termination test, .NET Docker runner | GH-R020 (Pack H) |
| WC215-R002 | Swapping the custody backend keeps every connection readable through the same interface | contract test, .NET Docker runner | GH-R021 (Pack H) |
| WC215-R003 | `ConnectionFacts` and H2 carry scopes, health and times, and **never** a key, token, vault path or secret-like value | contract test over the response schema and a pattern scan, .NET Docker runner | GH-R001 (Pack H) |
| WC215-R004 | `ICustomerConnectionInterface` still has no member that returns a key (WC174-R034) | existing interface test stays green | GH-R002 (Pack H) |
| WC215-R005 | `health` is derived exactly per section 6 for each status and time fixture | `ConnectionHealthDeriver` unit test, Docker | GH-R003 (Pack H) |
| WC215-R006 | A revoke writes `connection.changed` in the same transaction; if the transaction rolls back no event exists | BP test with PostgreSQL in Docker | GH-R004 (Pack H) |
| WC215-R007 | PR applies each event once (duplicate `eventId` ignored) and cancels queued executions for that provider within the test interval | `ConnectionEventConsumer` test, Python Docker | GH-R005 (Pack H) |
| WC215-R008 | `ScopeReadiness` returns the four results for the fixture matrix and never `READY` for publish without `forPublish` scopes | pure-function test, Docker | GH-R006 (Pack H) |
| WC215-R009 | A skill needing a new scope produces `SCOPE_UPGRADE_NEEDED` and one prompt; the existing capability keeps working (level 3 case 10) | PR test with a fake notifier, Docker | GH-R007 (Pack H) |
| WC215-R010 | After revoke, DMA is invoked with that channel absent and answers on public data; no queued post for it remains (level 3 case 9) | PR and DMA replay, Docker | GH-R008 (Pack H) |
| WC215-R011 | A publish refusal sets `NEEDS_REPAIR`, is not retried, and leaves the approved artifact waiting | existing publish tests extended, Docker | GH-R009 (Pack H) |
| WC215-R012 | H2 refuses another tenant's relationship (404) and any non-PR caller (403) | route authorization test, Docker | GH-R010 (Pack H) |
| WC215-R013 | Existing customer routes behave as before | existing provider-connection tests stay green, Docker | GH-R011 (Pack H) |
| WC215-R014 | A secret-absence scan of the PR and DMA images and the test logs finds nothing | existing scan job, Docker | GH-R012 (Pack H) |
| WC215-R015 | A declared event is classified by the policy for each row of section 4; the request cannot choose class or channel | `tests/business-platform.Tests/AlertPolicyTests.cs` extended, .NET Docker runner | GN-R001 (Pack N) |
| WC215-R016 | A request containing a class or channel is rejected with `ALERT_CLASS_NOT_ALLOWED` | controller test, Docker | GN-R002 (Pack N) |
| WC215-R017 | Eight waiting approvals produce one primary message per day for the relationship; a ninth updates the same alert | `ApprovalDigestBuilder` test, Docker | GN-R003 (Pack N) |
| WC215-R018 | `SAFETY` is `FLOOR`, bypasses quiet hours, is uncounted and cannot be muted | existing policy tests stay green; one new row | GN-R004 (Pack N) |
| WC215-R019 | An `ACTION_REQUIRED` digest at 23:30 India time reaches the portal and is held for WhatsApp (`PORTAL_ONLY_QUIET_HOURS`) | policy test | GN-R005 (Pack N) |
| WC215-R020 | WhatsApp is not sent without consent, with STOP, with the gate closed, when muted or when the allowance is exhausted; the portal always receives it | existing WhatsApp decision tests extended | GN-R006 (Pack N) |
| WC215-R021 | The body is composed in the owner's language when known and falls back to English; the text offers one clear next step and no `approve_routine` action | composer test with fixtures (Marathi, Hindi, English), Docker | GN-R007 (Pack N) |
| WC215-R022 | The digest names counts and titles only; no customer message text or contact detail | composer test | GN-R008 (Pack N) |
| WC215-R023 | Delivery failure on WhatsApp leaves the portal delivery and appends `alert.failed` | worker test with a failing sender, Docker | GN-R009 (Pack N) |
| WC215-R024 | The same declaration twice (same dedup key) returns the same alert (`deduplicated: true`) | service test, Docker | GN-R010 (Pack N) |
| WC215-R025 | PR declares `EXECUTION_SLIPPED` after a scheduler slip and `CONNECTION_ACTION` after a connection event, once each (packs K and H) | PR test with a fake BP client, Docker | GN-R011 (Pack N) |
| WC215-R026 | An unknown signal is refused (`ALERT_SOURCE_UNKNOWN`), never guessed | policy test | GN-R012 (Pack N) |
| WC215-R027 | The Meta connect flow requests the extra scopes only through an explicit owner re-consent step; an existing Page-only connection reports no `META_INSTAGRAM` until it is upgraded | connection service tests, .NET Docker runner | GG-R021 (Pack G) |
| WC215-R028 | `instagram.connected_media` reads only the owner's connected account, returns `needs_connection` without one and `scope_missing` without `instagram_basic`, and returns posting rhythm facts (count and dates) tagged `OBSERVED` | adapter test with a fake Graph client, Docker | GC-R015 (Pack C) |
| WC215-R029 | A connection without the `instagram_basic` scope returns `scope_missing`; the scope-extension step is a prerequisite for any live Instagram read | adapter test, Docker | GC-R016 (Pack C) |
| WC215-R030 | Provider registry row `provider-google-places` exists with no placeholder secret; the Founder enters the key through the registry screen; the key is never present in a result, log or image | registry and redaction tests, Docker; Founder key entry recorded on Demo | PA 5.1 to 5.4 |
| WC215-R031 | Fetch worker for `site.audit`: an always-warm app in its own Container Apps environment, subnet and network security group, reachable only through a one-way private endpoint, with no secret in its environment; independent negative tests prove it cannot reach the platform network or any secret | INST-015 negative tests and Demo qualification; the authentication choice (signed token against mutual TLS) is decided by the Enterprise Architect and Security Architect first | PA 2.1 to 2.6 |
| WC215-R032 | Slice exit: with two pilot owners on Demo, a first confirmed picture from public data appears within 10 minutes, and the owners confirm "yes, that is my business" on at least 8 of 10 dimensions | Demo concierge acceptance with two pilot owners; the Founder reads the verdict | delivery path S1 |

## Founder Gates

- Create the Meta tester app and name the testers; real customers need Meta App Review and Business Verification (outside this contract).
- Create the Google Cloud Places key and enter it through the registry screen.
- Authorize the fetch worker spend and the authentication choice (signed token against mutual TLS).
- Choose the two pilot owners (FA-3).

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

### Pack H: rollout and rollback

H1, H2 and the readiness comparison are additive and ship first with no behaviour change. H4 and H5 ship behind the flag
`dma_connection_events_enabled`, off by default; the existing daily health alert remains the fallback. Rollback: turn the flag off; the
outbox rows are ignorable; no migration needs undoing. The custody experiment keeps its own exit path.

### Pack N: rollout and rollback

N1 ships behind the existing proactive WhatsApp gate (off by default) and a flag `dma_agent_declared_alerts_enabled`, off by default. Stage 1
on Demo with sandbox recipients only. Rollback: flag off; the existing alert sources are unaffected.

### Pack G: rollout and rollback

Flag `dma_instagram_publish_enabled`, off by default, per environment. Stage 1: Docker with a fake Graph client. Stage 2: Demo with the
tester app and the Founder's own test account, started by the Founder. Rollback: flag off; the Agent Operation item keeps
working for Facebook text publishing; `publication_intents` rows are append-only and ignorable.

### Pack C: rollout and rollback

Setting `dma_observation_sources` (the list of enabled sources, empty by default). Stage 1 on Demo with fixtures and fakes. Stage 2 with live `google.place_public`
and `site.audit` on a pilot owner's own business, only after the Founder starts it and the Thread Catalog units exist.
Rollback: flag off per source; cached rows expire by retention; no migration needs undoing.

## Definition Of Done

- Every row of the index has its test passing in Docker at the head recorded in the pull request body, and `scripts/validate_requirement_ledger.py` passes against the ledger bound to this file's digest.
- Each pack's own done oracle (below) is satisfied for the rows this contract carries.
- The slice exit row is evidenced as its test says; the Founder reads the verdict where the test says so.
- Author review, then the Founder reviews and merges; the implementer does not merge. `PROJECT_STATE.md` is updated at session close.

### Pack H: done oracle

Pack H is built when GH-R001 to GH-R012 pass in Docker at the recorded head, the existing connection tests are unchanged, the
secret-absence scan is clean, and a synthetic-customer replay shows revoke stopping queued work and a scope-upgrade prompt.
Nothing is deployed without a separate Founder start.

### Pack N: done oracle

Pack N is built when GN-R001 to GN-R012 pass in Docker at the recorded head, the existing alert and WhatsApp decision tests are
unchanged, no producer can choose a class or channel, and a Demo replay with sandbox recipients shows one digest for eight
approvals. Nothing is deployed without a separate Founder start.

### Pack G: done oracle

Pack G is built when GG-R001 to GG-R017 pass in Docker at the recorded head, the Facebook text path and the WC-149 and
WC-174 publish tests are unchanged, no provider token is returned or logged, the Graph version comes from settings, and a replay
shows exactly one Instagram post through a fake host. Nothing is deployed, connected or published live without a separate
Founder start.

### Pack C: done oracle

Pack C is built when GC-R001 to GC-R014 pass in Docker at the recorded head, the `SafeFetcher` matrix is green, no unverified
source is selectable, the Thread Catalog units exist for the enabled sources, and a profiling replay shows Said and Observed
facts side by side. Nothing is deployed without a separate Founder start.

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
| 14.1 | Custody: token vault (ADR-021) or Key Vault behind the interface (experiment of 26 Nov 2026); this pack is independent of the answer because callers see only the interface (REQ-02) | Enterprise Architect, Founder |
| 14.2 | Meta permissions per skill depend on App Review outcomes; the scope map lists what is needed, not what is approved | Founder (long-lead playbook) |
| 14.3 | The 60-second health cache is a placeholder | Platform IT Expert |

Stop and raise a blocker if any design returns a key to a caller, lets DMA call H2, or requests a permission silently.

### Pack G: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 13.1 | Current Instagram capability limits (caption length, media types and sizes, per-account daily publishing limit) are re-read from Meta's documentation at build time and stored as rule-set data | Platform IT Expert |
| 13.2 | Graph API version: the default in code is `v21.0`, which the handover says expires on 21 January 2027; the version moves under its own Work Contract before this executor is built (REQ-08) | Platform IT Expert, Founder authorization |
| 13.3 | Live Instagram publishing needs `instagram_content_publish` approved through App Review; until then testers only | Founder (long-lead playbook) |
| 13.4 | Whether the publication contract's intent table exists in code | Platform IT Expert, first task |

Stop and raise a blocker if any design returns a provider token, publishes content whose digest differs from the approved one,
retries a spending action automatically, or publishes outside the sandbox list without the Founder's lift.

### Pack C: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 14.1 | Which permitted official route exists for Instagram and Facebook public reads (and competitor reads)? Until verified they are not built | Enterprise Architect with the Founder's long-lead playbook |
| 14.2 | Search data vendor for `search.local_results`: a technology choice with no ADR | Enterprise Architect |
| 14.3 | Per-read cost and the monthly read budget per plan | Business Architect from the estimator; not set in code |
| 14.4 | Fetch size, time and fact limits are placeholders | Platform IT Expert after the first fixture run |

Stop and raise a blocker if a design scrapes behind a login, fetches an unvalidated address, lets page text act as an
instruction, or reads another customer's data.
