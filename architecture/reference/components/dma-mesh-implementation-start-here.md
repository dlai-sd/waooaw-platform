# DMA Mesh: Start Here For The Platform IT Expert

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-mesh-implementation-start-here.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 |
| Status | **CANDIDATE.** Documentation only. It authorizes no implementation |
| Reader | Platform IT Expert (INST-010) and the Founder |
| What it is | The one page that says what must be true before code, in what order to build, how to run checks, which settings and infrastructure each pack needs, and what not to invent |

## 2. Gates Before Any Code (all four)

| # | Gate | Who | Evidence |
|---|---|---|---|
| 1 | The pack is accepted by the Founder | Founder | Recorded on review of the pack or its pull request |
| 2 | The ADRs it depends on are recorded (table in section 3 column "Needs") | Enterprise Architect, then Founder acceptance | ADR with Status Accepted |
| 3 | A Work Contract exists with its `WC-NNN-requirements.yaml`: the pack's requirement identifiers (`GA-R001` and so on) become that contract's Canonical Requirement Index, every one with its test | Platform IT Expert | `scripts/validate_requirement_ledger.py` passes in the Docker runner |
| 4 | The Founder authorizes the implementation session explicitly | Founder | "A Work Contract, a GitHub Issue or a priority label is not authorization" (BOOTSTRAP implementation gate) |

Every `src/` file starts with the C-059 header naming the pack section it implements.

## 3. Build Order

Build in this order. Each row is one Work Component; a row may be split but not reordered ahead of its prerequisites.

| # | Work Component | Pack | Needs (ADR or decision) | Slice |
|---|---|---|---|---|
| 1 | Replay fixtures extracted from the walkthrough and contract pages into `tests/fixtures/dma-mesh/` (section 7) | all | none | S0 |
| 2 | Tool loop, per-tool argument schemas, `tool-declarations.v1.json`, adapter v1.1 | A | REQ-01 | S0 |
| 3 | Credit guard: estimate, ladder, expiry, balance, Thread Catalog entries | M | REQ-04 | S0 |
| 4 | Governed inference for skills and prompt layers | D | REQ-11 | S0 |
| 5 | Observation: Places, site audit with `SafeFetcher`, YouTube public, Instagram connected media | C | REQ-02 | S0, S1 |
| 6 | Context read and proposal provenance; ledger later | B, L | REQ-07 | S0 |
| 7 | Proposal mapping to the Agent Operation item and the WC-170 artifact (act 1 evidence), per-artifact scope act, approval expiry | F | REQ-12 answered (conditions C1 to C12) | S0 |
| 8 | Connection facts, scope map, connection events | H | none | S1 |
| 9 | Alert declaration and the approval digest | N | none | S1 |
| 10 | Policy checks (with fakes for consent until pack J) | I | REQ-06 | S2 |
| 11 | Slot planning (a slot is a proposal until the owner confirms it) and publish-due | K | REQ-12 answered | S2 |
| 12 | Graph API version move (its own Work Contract) | REQ-08 | Founder authorization | before 13 |
| 12a | **Constitutional Engine hardening CE-1 and CE-2** (own Work Contract): the evaluator requires customer-explicit human decisions and verifies both evidence ids; `PublishAsync` calls `Check` and the CE before the provider | F, G | REQ-12 answered | before the sandbox limit is lifted |
| 13 | Instagram media publish executor, media delivery URLs | G | REQ-02, REQ-08; CE-1 and CE-2 before any live publishing | S2 |
| 14 | Media images with the Azure Content Safety scanner (CE-3 `CSAM_DETECTED` before the reportable-class code runs on Demo) | E | ADR-061 accepted, resource provisioned, Thread Catalog lines, first vendor re-confirmed | S2 |
| 15 | Inbox, contact record, lead case on a fake channel | J | REQ-07 | S4 |
| 16 | Reply executors; boost executors | G (later packs) | REQ-05 confirmation; Meta review | S3, S4 |

The ledger half of B and L, and anything for groups not in the first pilot (S3 onward), waits until the pilot has run.

**Work Contracts (2026-12-10, engine-first decision):** `WC-212` skill engine, `WC-213` owner memory and loop (with the Graph version move), `WC-214` first-release skills, `WC-215` trusted approval for publishing, `WC-216` rules and scheduler, `WC-217` publishing hands and skills, `WC-218` pictures and skills, `WC-219` conversations, environments and skills, with ledgers and the handover memo `strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md`. The rows above are carried into them; the contracts and `dma-mesh-sequencing-analysis-and-decision.md` govern the order of work, which differs from the build order table above (skills are released by readiness).

## 4. How To Run The Checks (Docker only)

No host Python, no virtual environment, no host runner. The repository's runners:

| Stack | Command pattern |
|---|---|
| Python (PR, AIR, DMA, WBE, trust layer) | `docker compose --profile test-python run --rm test-runner-python pytest <path> -v` and `... ruff check src/` |
| .NET (BP, CE) | `docker compose --profile test-dotnet run --rm test-runner-dotnet dotnet test <project> --filter <name>` |
| .NET tests that need PostgreSQL (Testcontainers) | `docker run --network host -u 0:0 -e TESTCONTAINERS_RYUK_DISABLED=true -v /var/run/docker.sock:/var/run/docker.sock -v "$PWD":/workspace -w /workspace <dotnet runner image> dotnet test tests/business-platform.Tests --filter <name>` |
| Requirement ledger | `scripts/validate_requirement_ledger.py` in the Python runner |
| Before the final commit | `sh scripts/run_platform_state_refresh.sh`, then `scripts/prepare_pr_body.sh` with `--expected-worktree "$PWD" --expected-head "$(git rev-parse HEAD)"` |
| Acceptance and replay | the synthetic-customer harness (`scripts/run_acceptance_with_synthetic_customers.sh`); the verdict is in `OUT/results.jsonl`, **not** the green tick |

Coverage gates stay at 90% line and 80% branch. Commit subjects follow `validation/commit-message-policy.json` (no sentence case, no WC number first).

## 5. Settings And Switches (settings policy S1 to S9)

A value that differs by environment is data (`feature_settings` in `infrastructure/platform-settings/<environment>.json`). Adding a key means:
default-off in the closed key list in `scripts/goal006_deployment_inputs.py`, the matching workload Terraform variable and
`feature-settings.tf`, read through configuration, mapped in every environment with a contract test; UAT and Production stay `{}`
until the Founder authorizes values in a pull request.

| Key | Pack | Default |
|---|---|---|
| `dma_tool_loop_skills` | A | empty list |
| `dma_skill_completion_enabled` | D | off |
| `dma_credit_estimate_enabled`, `dma_credit_ladder_enabled`, `dma_reservation_expiry_enabled` | M | off |
| `dma_observation_sources` | C | empty list |
| `dma_context_read_enabled`, `dma_improvement_ledger_enabled` | B, L | off |
| `dma_approval_expiry_enabled`, `dma_approval_window_hours` (24; 72 for briefs and calendars) | F | off; 24 and 72 |
| `dma_connection_events_enabled` | H | off |
| `dma_agent_declared_alerts_enabled` | N | off |
| `dma_policy_checks_enabled` | I | off |
| `dma_scheduler_enabled`, `dma_daily_cap_instagram` (2), `dma_daily_cap_facebook` (1), `dma_publish_quiet_window` (22:00 to 08:00), `dma_post_gap_minutes` (30), `dma_retry_delay_minutes` (5) | K | off; launch defaults |
| `dma_instagram_publish_enabled`, `graph_api_version` (required, no code default) | G | off; required |
| `dma_media_images_enabled`, `dma_media_uploads_enabled` (customer uploads; stays off until hash matching is qualified or counsel advises) | E | off; off |
| `dma_inbox_enabled` | J | off |
| `dma_kill_switch_skills`, `dma_kill_switch_relationships` | FD-11 | **Not created** if ADR-063 is accepted: the kill switch is Business Platform data toggled from the Founder operations area (a deployment is not "one invocation") |

**Platform Architect notes** ([record](dma-mesh-platform-architect-2026-12-10.md) section 6): the list above grows to about 24 keys once every pack's switches are counted (26 with the two kill-switch keys). Six keys are lists, a time window or a string, and the validator in `goal006_deployment_inputs.py` accepts only booleans, whole numbers and fixed word lists, so **new closed types come first** (infrastructure step I-0). `graph_api_version` is today a Terraform literal (`provider-credentials.tf` about line 51) with two more pins and a silent fallback; see [the Graph move specification](dma-mesh-spec-graph-version-move.md) (a story of WC-213).

## 6. Infrastructure And Secrets The Packs Assume

Each is a Founder-authorized item in its own Work Contract; none exists today unless stated. **Sequence (Platform Architect section 9):** I-0 settings machinery; I-1 Thread Catalog rows (all `PENDING_FOUNDER_AUTH`); I-2 scheduler second Worker on `scheduler-queue` (Demo only: Temporal exists only there); I-3 registry rows; I-4 fetch worker in its own environment, subnet and NSG; I-5 asset store; I-6 Content Safety; I-7 Graph version move (before **2027-01-21**); I-8 Temporal Cloud wiring (before any UAT); I-9 production hardening. Cost check: about ₹2,000 a month of private endpoints on Demo, against a ₹10,000 ceiling (indicative, unverified).

| Need | Pack | Note |
|---|---|---|
| Egress-restricted worker for `SafeFetcher` (no route to the platform private network, no secrets in its environment) | C | New workload and network policy |
| Places API key in Key Vault and a provider-registry row | C | Secret lifecycle rules apply (placeholder semantics, version consumption) |
| Thread Catalog entries for every enabled metered unit | C, E, M | Before enablement (C-091) |
| Private blob container per environment for media assets | E | Private endpoint; no public access |
| Azure AI Content Safety resource in `southindia` with a managed identity, behind a private endpoint where available (ADR-061 PROPOSED; Founder authorizes the resource and a small test spend) | E | No real asset stored until ADR-061 is accepted |
| Temporal task queue for the scheduler | K | Capacity decision (ADR-015) |
| WhatsApp templates: digest, urgent and repair in English, Hindi and Marathi | N | Founder action FA-2 |
| Meta tester app with Instagram publish scope for named testers | G | Founder; App Review for real customers |

## 7. Replay Fixtures (first Work Component)

The walkthrough conversations and the 39 conformance scenarios exist as JSON inside the brainstorm pages
(`strategy/dma-brainstorm/mesh-contracts-level-1.html` to `-3.html` and the five walkthrough pages), not as test files. The first
Work Component extracts them, unchanged, into `tests/fixtures/dma-mesh/` with one file per scenario, and a test that the extracted
set equals the page data (so the pages and the fixtures cannot drift). Every pack's replay test reads these files.

## 8. What Not To Invent

- No wire operation other than the domain operations of `OPERATIONS`; the six steps are internal.
- No tool beyond the nine of pack A; no write, send, publish, pay or store tool.
- No rupee amount, rate, ceiling or allowance in code or in a skill; read them from the Thread Catalog and Pricing records.
- No second approval screen; the owner's record is the Agent Operation item (FD-23), with two owner acts (approve, then confirm this artifact on this account and time). **`PublishAuthority` is a permission, never scope evidence, and a system actor never creates either record.**
- No provider key, token or vault path in any result, log, prompt or image.
- No publishing outside `SandboxAccountIds` until the Founder lifts the limit for a named pilot owner (FD-24).
- No unverified source (Instagram or Facebook public reads, Ad Library, search vendor) selectable in any environment.
- No change to `ROADMAP.md`, a Class 1 document, or an ADR; raise a request instead.
