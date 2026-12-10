# WC-218 - S4 Get Enquiries: Inbox, Contact Book And Lead Case, With The Reply, Campaign And Boost Executors Design-Gated

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract |
| Slice | S4. Enquiries answered in a minute, slots offered, hand-over rules, a campaign with the included boost and stop rules. Fewer lost enquiries; measurable cost per enquiry. |
| Skills first served | 7b, AVL, OFR, CMP, 11, P1 |
| Roadmap | Not an item of `ROADMAP.md`; the Founder approved the deviation for the DMA mesh work (WC-208). `ROADMAP.md` is not edited |
| Handover | `strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md` |
| Constitutional basis | C-031, C-058, C-059, C-061, C-078, C-089, C-091 as each requirement cites |

## Authority And Scope

**Exit of the slice (delivery path):** Lead-handling and campaign walkthroughs on Demo: reply time under 2 minutes, hand-over works, boost stays inside the cap, source recorded.

**Founder gate of the slice (delivery path):** Messaging permissions (Meta review); WhatsApp partner only for the business's own number.

**Environment of the slice (delivery path):** Demo, then UAT

In scope: the platform work listed in the stories below, built from the accepted build packs. Each requirement names its pack identifier in the last column of the index; the pack text is the specification and this contract is the authority to build it.

Out of scope, each needing its own authority: any lift of `PublishSandboxOnly`; any deployment, spend, provider activation or setting value in UAT or Production; any ADR, `ROADMAP.md` or Class 1 change; legal opinions; published prices; DMA skill content outside the tool loop.

### Known gaps stated honestly

- Reply, campaign and boost packs are owed. Pack J's channel is a fake channel; a real channel is not authorized by this contract.

## Inputs

| Input | Source |
|---|---|
| Records it needs | ADR-067, ADR-068; WC-216 delivered; the boost reading (EA memo) and counsel for any boost step. |
| Pack J | `architecture/reference/components/dma-group-j-inbox-contact-build-pack.md` |
| Decisions | `architecture/reference/components/dma-mesh-decision-record.md` (FD-1 to FD-25) and `dma-platform-mesh-adr-requests.md` |
| Order, gates, settings, infrastructure | `architecture/reference/components/dma-mesh-implementation-start-here.md` and `dma-mesh-platform-architect-2026-12-10.md` |
| Wire contract | `architecture/reference/api-specs/agent-runtime-adapter-v1.1-tool-loop.overlay.openapi.yaml` and `schemas/agent-runtime-adapter-v1.1-tool-loop.schema.json` |
| Provider facts | `dma-mesh-it-expert-facts-2026-12-10.md` and `dma-mesh-ba-image-vendor-2026-12-10.md` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Each story ends with its requirements green at the recorded head before the next starts.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | Inbox, contact record and lead case on a fake channel (pack J) | ADR-068; ADR-057 is a soft dependency and still PROPOSED | WC218-R001 to WC218-R016 |
| 2 | Design gate for replies, campaigns and the boost | packs owed by the Chief Solution Architect; Meta messaging review; counsel on any step that spends or reaches an end customer | WC218-R017 to WC218-R019 |
| 3 | UAT readiness | Founder decision on Temporal Cloud | WC218-R020 |
| 4 | Slice exit | the previous stories | WC218-R021 |

## Canonical Requirement Index

One stable `WC218-RNNN` identifier per normative obligation. The last column is the pack requirement it carries over unchanged; a row whose pack column says "none (pack owed)" is blocked until the pack exists and the Founder accepts it.

| ID | Requirement | One test and where | Pack requirement |
|---|---|---|---|
| WC218-R001 | Every lead state of contract 7.5 has a thread mapping, tested by enumerating the state list | mapping test, Docker | GJ-R020 (Pack J) |
| WC218-R002 | The same person across two relationships produces two different hashes | hashing test, Docker | GJ-R021 (Pack J) |
| WC218-R003 | Erasure removes the contact and keeps the suppression entry | erasure test, Docker | GJ-R022 (Pack J) |
| WC218-R004 | The lead state enum and transitions equal section 7.5 exactly; an illegal transition is refused | `lead_management` tests, Python Docker | GJ-R001 (Pack J) |
| WC218-R005 | A message from an ad creates a contact and thread with the campaign as source and a reply-only consent entry (level 2 case 1) | inbox service test, .NET Docker runner with PostgreSQL | GJ-R002 (Pack J) |
| WC218-R006 | The same person on a second channel produces a merge proposal; it merges automatically only with her own typed link, else the owner confirms (level 2 case 2) | merge tests | GJ-R003 (Pack J) |
| WC218-R007 | When the owner types, the thread is muted before the next DMA reply is accepted; the reply is refused with `thread_muted` (level 2 case 3) | thread test with concurrency | GJ-R004 (Pack J) |
| WC218-R008 | STOP revokes all marketing, cancels queued marketing items, sends one confirmation and records time and wording (level 2 case 4) | consent test | GJ-R005 (Pack J) |
| WC218-R009 | Erasure removes or anonymises the contact and keeps only what law requires (level 2 case 5) | erasure test | GJ-R006 (Pack J) |
| WC218-R010 | A takeover class forces `HUMAN_TAKEOVER`; DMA cannot make a prohibited commitment | lead case tests | GJ-R007 (Pack J) |
| WC218-R011 | A webhook with a bad signature is refused; a repeat is ignored; a same-id different-digest event is `IDEMPOTENCY_CONFLICT` | receiver tests | GJ-R008 (Pack J) |
| WC218-R012 | `contact.read` returns only this relationship's contact; any other id is `contact_not_found` | row-security test | GJ-R009 (Pack J) |
| WC218-R013 | Identities are stored as keyed hashes plus masked forms; logs and tool results never show a full number | storage and log scan test | GJ-R010 (Pack J) |
| WC218-R014 | A contact's lead state and thread state stay consistent per the table in section 3 | state mapping test | GJ-R011 (Pack J) |
| WC218-R015 | Pack I's `IConsentReader` and `IContactThreadReader` return the consent and window facts for the fixtures | contract test with pack I fakes | GJ-R012 (Pack J) |
| WC218-R016 | Lead-handling replay: enquiry, qualification, a discount question held for the owner, a booking, with a fake channel and no real number | acceptance replay in Docker | GJ-R013 (Pack J) |
| WC218-R017 | Reply executors send owner-approved replies on Instagram and Facebook messages and comments only inside the channel's reply window and with a Constitutional Engine decision id | executor tests with fake clients, Docker | none (pack owed; Meta messaging permissions) |
| WC218-R018 | The included boost runs as a campaign with a cap, stop rules and its own owner approval; spend flows through the customer's wallet as a WAOOAW grant and never exceeds the cap; a credit top-up never funds it | boost executor tests with a fake ad client; cap and stop tests, Docker | none (pack owed; counsel; Founder authorization) |
| WC218-R019 | WhatsApp is used only for the business's own number through the partner; WAOOAW's own numbers are never an end-customer channel | channel adapter tests with a fake partner, Docker | none (WhatsApp partner outside the platform) |
| WC218-R020 | Temporal Cloud wiring and certificates for UAT: namespace, address and client certificate in Terraform and secrets, retention, and the cost premise of ADR-015 accepted or the plan changed; the ADR-015 environment-name note is made by the Enterprise Architect | Terraform plan and a UAT connectivity check; Founder decision recorded | PA 1.9, I-8 |
| WC218-R021 | Slice exit: lead-handling and campaign walkthroughs pass on Demo: reply time under 2 minutes, hand-over works, the boost stays inside its cap and the source of each enquiry is recorded | Demo acceptance with synthetic customers and a fake channel, then a pilot channel; the Founder reads the verdict | delivery path S4 |

## Founder Gates

- Meta messaging permissions review; WhatsApp partner (outside the platform).
- Counsel's answers before any boost step or any message that reaches an end customer.
- Temporal Cloud decision and spend before UAT.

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

### Pack J: rollout and rollback

Flag `dma_inbox_enabled`, off by default. Stage 1: Docker with a fake channel. Stage 2: Demo with synthetic customers through the acceptance
harness. **No real channel, number or customer message** until the Founder connects one and the partner route for the business's own
WhatsApp number is decided. Rollback: flag off; append-only tables are ignorable.

## Definition Of Done

- Every row of the index has its test passing in Docker at the head recorded in the pull request body, and `scripts/validate_requirement_ledger.py` passes against the ledger bound to this file's digest.
- Each pack's own done oracle (below) is satisfied for the rows this contract carries.
- The slice exit row is evidenced as its test says; the Founder reads the verdict where the test says so.
- Author review, then the Founder reviews and merges; the implementer does not merge. `PROJECT_STATE.md` is updated at session close.

### Pack J: done oracle

Pack J is built when GJ-R001 to GJ-R013 pass in Docker at the recorded head, the lead enum matches contract 7.5, no real channel is
connected, no identity is stored in the clear, and a replay shows a qualified, held and booked enquiry on a fake channel. Nothing is
deployed without a separate Founder start.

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

### Pack J: open decisions and stops

| # | Question | Owner |
|---|---|---|
| 13.1 | Channel order after the fake channel (Instagram and Facebook messaging need App Review; WhatsApp business number needs the parked partner decision) | Founder |
| 13.2 | ADR-057: contacts are a new aggregate beside the workspace (FD-20); if ADR-057 changes the base this pack moves with it | Enterprise Architect |
| 13.3 | Consent wording, retention, and the apparent-minor rule need counsel | Counsel (FA-1) |
| 13.4 | The coded lead enum disagrees with contract 7.5; the contract governs (GJ-R001) | Platform IT Expert |

Stop and raise a blocker if any design lets DMA answer a takeover class, make a prohibited commitment, send marketing without a
live consent entry, merge contacts on weak evidence, or search another relationship's contacts.
