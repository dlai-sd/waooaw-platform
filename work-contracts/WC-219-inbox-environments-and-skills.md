# WC-219 - Inbox And Contact Book, Environment Readiness And The Five Skills They Release

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract |
| Objective | Enquiries from the owner's customers reach her as one inbox thread with a contact record and consent, and UAT and Production become provisionable |
| Customer value | Win and keep customers: WhatsApp, lead conversations, lifecycle, reputation and local lead sources |
| Skills enabled | 7 WhatsApp, 7b lead conversations, 16 customer lifecycle, P5 reputation, LDS local lead sources (packs owed) |
| Technology stacks clubbed | Business Platform .NET (inbox, contact book), Terraform (UAT and Production readiness), Python (DMA image skills) |
| Depends on | WC-217 and WC-218 merged |
| Parallel with | After WC-218 |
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

- Pack J's channel is a fake channel; a real channel is not authorized by this contract.

## Traceability To The Blueprint

Trace key: **groups** are the 14 API groups of the mesh blueprint (`strategy/dma-brainstorm/sa-mesh.html`); **steps** are steps of its twelve-step worked journey; **build order** is the start-here page.

| Trace | Value |
|---|---|
| Groups | J |
| Journey steps | (inbound, not in the worked journey) |
| Build order | Build order rows 15, 16 |
| ADRs | ADR-067, ADR-068 |
| Sources | `architecture/reference/components/dma-group-j-inbox-contact-build-pack.md` |
| Also read | `dma-mesh-implementation-start-here.md`, `dma-mesh-decision-record.md` (FD-1 to FD-25), `dma-mesh-platform-architect-2026-12-10.md`, `dma-mesh-it-expert-facts-2026-12-10.md`, the wire contract under `architecture/reference/api-specs/` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Per the Execution Instructions, implement every story first and test once at the end.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | Inbox, contact record and lead case on a fake channel (pack J) | ADR-068; ADR-057 is a soft dependency and still PROPOSED | WC219-R001 to WC219-R016 |
| 2 | UAT and Production readiness | Founder decisions | WC219-R017 to WC219-R018 |
| 3 | Skills and channel executors still owed | packs accepted by the Founder; Meta messaging review; the WhatsApp partner; counsel | WC219-R019 |
| 4 | Inbox exit | all previous stories | WC219-R020 |

## Canonical Requirement Index

One stable `WC219-RNNN` identifier per normative obligation. The last column is the source requirement it carries over unchanged; a row marked `none` is blocked until its pack exists and the Founder accepts it.

| ID | Requirement | One test and where | Source requirement |
|---|---|---|---|
| WC219-R001 | Every lead state of contract 7.5 has a thread mapping, tested by enumerating the state list | mapping test, Docker | GJ-R020 (Pack J) |
| WC219-R002 | The same person across two relationships produces two different hashes | hashing test, Docker | GJ-R021 (Pack J) |
| WC219-R003 | Erasure removes the contact and keeps the suppression entry | erasure test, Docker | GJ-R022 (Pack J) |
| WC219-R004 | The lead state enum and transitions equal section 7.5 exactly; an illegal transition is refused | `lead_management` tests, Python Docker | GJ-R001 (Pack J) |
| WC219-R005 | A message from an ad creates a contact and thread with the campaign as source and a reply-only consent entry (level 2 case 1) | inbox service test, .NET Docker runner with PostgreSQL | GJ-R002 (Pack J) |
| WC219-R006 | The same person on a second channel produces a merge proposal; it merges automatically only with her own typed link, else the owner confirms (level 2 case 2) | merge tests | GJ-R003 (Pack J) |
| WC219-R007 | When the owner types, the thread is muted before the next DMA reply is accepted; the reply is refused with `thread_muted` (level 2 case 3) | thread test with concurrency | GJ-R004 (Pack J) |
| WC219-R008 | STOP revokes all marketing, cancels queued marketing items, sends one confirmation and records time and wording (level 2 case 4) | consent test | GJ-R005 (Pack J) |
| WC219-R009 | Erasure removes or anonymises the contact and keeps only what law requires (level 2 case 5) | erasure test | GJ-R006 (Pack J) |
| WC219-R010 | A takeover class forces `HUMAN_TAKEOVER`; DMA cannot make a prohibited commitment | lead case tests | GJ-R007 (Pack J) |
| WC219-R011 | A webhook with a bad signature is refused; a repeat is ignored; a same-id different-digest event is `IDEMPOTENCY_CONFLICT` | receiver tests | GJ-R008 (Pack J) |
| WC219-R012 | `contact.read` returns only this relationship's contact; any other id is `contact_not_found` | row-security test | GJ-R009 (Pack J) |
| WC219-R013 | Identities are stored as keyed hashes plus masked forms; logs and tool results never show a full number | storage and log scan test | GJ-R010 (Pack J) |
| WC219-R014 | A contact's lead state and thread state stay consistent per the table in section 3 | state mapping test | GJ-R011 (Pack J) |
| WC219-R015 | Pack I's `IConsentReader` and `IContactThreadReader` return the consent and window facts for the fixtures | contract test with pack I fakes | GJ-R012 (Pack J) |
| WC219-R016 | Lead-handling replay: enquiry, qualification, a discount question held for the owner, a booking, with a fake channel and no real number | acceptance replay in Docker | GJ-R013 (Pack J) |
| WC219-R017 | Temporal Cloud wiring and certificates for UAT: namespace, address and client certificate in Terraform and secrets, retention, and the cost premise of ADR-015 accepted or the plan changed; the ADR-015 environment-name note is made by the Enterprise Architect | Terraform plan and a UAT connectivity check; Founder decision recorded | PA 1.9, I-8 |
| WC219-R018 | Production hardening before any Production start: `pr_min_replicas = 2`, the ZRS decision for assets, the NAT Gateway decision and flow logs | Terraform plan and Founder decisions recorded | PA I-9 |
| WC219-R019 | The skills 7, 7b, 16, P5 and LDS are specified in skill packs accepted by the Founder, and each of their rows is then added to this ledger before their story starts and the reply, WhatsApp and lead-source executors | pack acceptance by the Founder | none (skill pack owed) |
| WC219-R020 | Wave exit: with the platform contracts WC-212 and WC-213 deployed on Demo, a synthetic customer runs each skill of this wave end to end; every proposal reaches the owner as a suggestion item, the owner approves it, a prediction is recorded before each action and nothing is sent or published | acceptance replay over `tests/fixtures/dma-mesh/` with the synthetic-customer harness, Docker; the Founder reads the verdict in `OUT/results.jsonl` | wave exit |

## Founder Gates

- Meta messaging review; the WhatsApp partner; counsel's answers before any message reaches an end customer.
- Temporal Cloud decision and spend before UAT; Production hardening decisions before any Production start.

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

### Pack J: rollout and rollback

Flag `dma_inbox_enabled`, off by default. Stage 1: Docker with a fake channel. Stage 2: Demo with synthetic customers through the acceptance
harness. **No real channel, number or customer message** until the Founder connects one and the partner route for the business's own
WhatsApp number is decided. Rollback: flag off; append-only tables are ignorable.

## Definition Of Done

- Every row of the index has its test passing in Docker at the head recorded in the pull request body (one full pass at the end), and `scripts/validate_requirement_ledger.py` passes against the ledger bound to this file's digest.
- Each source's own done oracle is satisfied for the rows this contract carries.
- The exit row is evidenced as its test says; the Founder reads the verdict where the test says so.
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
