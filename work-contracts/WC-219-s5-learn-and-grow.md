# WC-219 - S5 Learn And Grow: The Improvement Ledger, With Experiments And Reviews Design-Gated, And Production Hardening

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract |
| Slice | S5. The improvement loop at full strength: weekly notes, experiments, quarterly review, competitor gaps, search and site. Results that compound; plan upgrades offered from real ceilings. |
| Skills first served | 21, 13, 10, P7, 12, 15, 16 |
| Roadmap | Not an item of `ROADMAP.md`; the Founder approved the deviation for the DMA mesh work (WC-208). `ROADMAP.md` is not edited |
| Handover | `strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md` |
| Constitutional basis | C-031, C-058, C-059, C-061, C-078, C-089, C-091 as each requirement cites |

## Authority And Scope

**Exit of the slice (delivery path):** A pilot owner's 90-day goal ladder with measured improvement against baseline; approvals getting lighter.

**Founder gate of the slice (delivery path):** Website live 15 Jan 2027 for site-based skills.

**Environment of the slice (delivery path):** UAT, then production for the first plans

In scope: the platform work listed in the stories below, built from the accepted build packs. Each requirement names its pack identifier in the last column of the index; the pack text is the specification and this contract is the authority to build it.

Out of scope, each needing its own authority: any lift of `PublishSandboxOnly`; any deployment, spend, provider activation or setting value in UAT or Production; any ADR, `ROADMAP.md` or Class 1 change; legal opinions; published prices; DMA skill content outside the tool loop.

### Known gaps stated honestly

- Exception-only approval (REQ-10) is deferred by the Enterprise Architect; 'approvals getting lighter' means shorter proposals and fewer asks, not skipped approvals.

## Inputs

| Input | Source |
|---|---|
| Records it needs | ADR-068; WC-212 to WC-218 delivered; 60 days of pilot data before any score is shown. |
| Packs B and L | `architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md` |
| Decisions | `architecture/reference/components/dma-mesh-decision-record.md` (FD-1 to FD-25) and `dma-platform-mesh-adr-requests.md` |
| Order, gates, settings, infrastructure | `architecture/reference/components/dma-mesh-implementation-start-here.md` and `dma-mesh-platform-architect-2026-12-10.md` |
| Wire contract | `architecture/reference/api-specs/agent-runtime-adapter-v1.1-tool-loop.overlay.openapi.yaml` and `schemas/agent-runtime-adapter-v1.1-tool-loop.schema.json` |
| Provider facts | `dma-mesh-it-expert-facts-2026-12-10.md` and `dma-mesh-ba-image-vendor-2026-12-10.md` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Each story ends with its requirements green at the recorded head before the next starts.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | Prediction, result, reconciliation, lesson, score and benchmarks (pack L) | ADR-068; pilot results exist | WC219-R001 to WC219-R011 |
| 2 | Design gate for experiments and reviews | packs owed by the Chief Solution Architect | WC219-R012 to WC219-R013 |
| 3 | Production hardening | Founder decisions | WC219-R014 |
| 4 | Slice exit | the previous stories | WC219-R015 |

## Canonical Requirement Index

One stable `WC219-RNNN` identifier per normative obligation. The last column is the pack requirement it carries over unchanged; a row whose pack column says "none (pack owed)" is blocked until the pack exists and the Founder accepts it.

| ID | Requirement | One test and where | Pack requirement |
|---|---|---|---|
| WC219-R001 | A prediction is a range with confidence and horizon; a single number is refused | ledger test | GL-R001 (Packs B and L) |
| WC219-R002 | A result outside the range is reconciled as `inRange: false` with the error size and a lesson can be recorded (level 2 case 6) | reconciliation test | GL-R002 (Packs B and L) |
| WC219-R003 | A skill asking for a score with 3 weeks of data gets `not_enough_data`; no score is invented (level 2 case 7) | score test | GL-R003 (Packs B and L) |
| WC219-R004 | DMA cannot write a result; only platform events map to results; an `AGENT_STATED` value never reconciles | result mapping test | GL-R004 (Packs B and L) |
| WC219-R005 | A result with no prior prediction is stored flagged `prediction_missing`, with no learning claim | ledger test | GL-R005 (Packs B and L) |
| WC219-R006 | Benchmarks carry source and date and contain no data from another customer (level 2 case 9) | benchmark test with a pooling-detector fixture | GL-R006 (Packs B and L) |
| WC219-R007 | Event replay and reorder resolve to one logical result by `eventId` and `sequence` | event mapping test | GL-R007 (Packs B and L) |
| WC219-R008 | Google-derived raw rows older than 30 days are purged; derived numbers keep their date and source | retention job test, fake clock | GL-R008 (Packs B and L) |
| WC219-R009 | Erasure removes context and ledger rows for the relationship and writes a deletion record | erasure test | GL-R009 (Packs B and L) |
| WC219-R010 | A `PREDICTION` or `LESSON` proposal never appears on the owner's calendar | routing test | GL-R010 (Packs B and L) |
| WC219-R011 | Profiling and content replays: prediction before acting, result by event, reconciliation computed, lesson read at the next run | acceptance replay, Docker | GL-R011 (Packs B and L) |
| WC219-R012 | Weekly improvement notes, experiments and the quarterly review read only ledger rows with a prediction and a result, and state 'not enough data' otherwise | skill replay tests over the ledger fixtures, Docker | none (pack owed) |
| WC219-R013 | Plan upgrades are offered only from measured ceilings in the owner's own ledger, never from a guess | offer rule test, Docker | none (pack owed; Founder pricing records) |
| WC219-R014 | Production hardening before any Production start: `pr_min_replicas = 2`, the ZRS decision for assets, the NAT Gateway decision and flow logs | Terraform plan and Founder decisions recorded | PA I-9 |
| WC219-R015 | Slice exit: a pilot owner's 90-day goal ladder shows measured improvement against her baseline and approvals are getting lighter | pilot measurement read from the ledger; the Founder reads the verdict | delivery path S5 |

## Founder Gates

- Production start decisions (replicas, ZRS, NAT gateway) and the first plans.
- The website go-live date for site-based skills.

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

### Packs B and L: rollout and rollback

Flags `dma_context_read_enabled` and `dma_improvement_ledger_enabled`, off by default. Tables are new and append-only; rollback is the flag; no destructive
migration. Stage 1 on Demo with a synthetic customer. Nothing is shown to an owner as an "improvement score" until the data
minimum is met.

## Definition Of Done

- Every row of the index has its test passing in Docker at the head recorded in the pull request body, and `scripts/validate_requirement_ledger.py` passes against the ledger bound to this file's digest.
- Each pack's own done oracle (below) is satisfied for the rows this contract carries.
- The slice exit row is evidenced as its test says; the Founder reads the verdict where the test says so.
- Author review, then the Founder reviews and merges; the implementer does not merge. `PROJECT_STATE.md` is updated at session close.

### Packs B and L: done oracle

Packs B and L are built when GB-R001 to GB-R008 and GL-R001 to GL-R011 pass in Docker at the recorded head, the existing Agent
Operation and real-work tests are unchanged, no cross-relationship read is possible, and a replay shows a prediction, a measured
result, a reconciliation and a lesson used on the next run. Nothing is deployed without a separate Founder start.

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

### Packs B and L: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 13.1 | Minimum data for a score (60 days is the worked-case placeholder) and the confidence wording | Founder after the pilot |
| 13.2 | Retention of derived numbers that outlast their Google source | Counsel (FA-1) |
| 13.3 | ADR-057 status; B writes through the existing intake and does not depend on it | Enterprise Architect |
| 13.4 | The public benchmark sources and their terms | Business Architect, Founder |

Stop and raise a blocker if any design lets DMA write a result, pools data across customers, or shows an improvement claim without a
baseline and a measured result.
