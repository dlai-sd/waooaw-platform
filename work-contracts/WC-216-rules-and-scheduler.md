# WC-216 - Rules And Scheduler: Policy Checks And Slot Planning

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-10 |
| Evidence status | Authority APPROVED in part; Implementation PARTIAL (PR #723); Verification PARTIAL; deployment not witnessed |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract |
| Objective | Everything the agent proposes is checked against the rules before the owner sees it, and approved content is planned into slots |
| Customer value | Nothing visible alone: the precondition for the publishing hands. The calendar becomes real |
| Skills enabled | none directly (precondition for the publishing hands) |
| Technology stacks clubbed | Business Platform .NET (policy) and Professional Runtime Python (scheduler, Temporal) |
| Depends on | WC-215 merged |
| Parallel with | After WC-215 |
| Roadmap | Not an item of `ROADMAP.md`; the Founder approved the deviation for the DMA mesh work (WC-208). `ROADMAP.md` is not edited |
| Decision | `architecture/reference/components/dma-mesh-sequencing-analysis-and-decision.md` (engine first) |
| Handover | `strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md` |

### Status note (2026-12-22, Platform IT Expert, WC-225 Story 0)

The Status row below is the text written at authoring time and is kept. Evidence-supported status by dimension:

| Dimension | Value | Evidence |
|---|---|---|
| Authority | APPROVED (roadmap deviation for the DMA mesh work, WC-208, only) | Record Control Roadmap row; no current-session authorisation of this contract found in the repo |
| Implementation | PARTIAL | Ledger rows: 47 PASS, 1 PLANNED, 1 BLOCKED |
| Merge | MERGED (PR #723) | Delivery ledger; attribution is rule-derived from commit and branch text, not proof of completion |
| Deployment | NOT_WITNESSED | No Environment Deployment run or read-back named in the contract |
| Verification | PARTIAL | 47 of 49 ledger rows PASS; the rest are open or blocked |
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

- Consent storage arrives with WC-219; until then pack I's consent check cannot allow an end-customer message.

## Traceability To The Blueprint

Trace key: **groups** are the 14 API groups of the mesh blueprint (`strategy/dma-brainstorm/sa-mesh.html`); **steps** are steps of its twelve-step worked journey; **build order** is the start-here page.

| Trace | Value |
|---|---|
| Groups | I, K |
| Journey steps | 7 (policy), 10 (slot) |
| Build order | Build order rows 10, 11 |
| ADRs | ADR-063, ADR-067 |
| Sources | `architecture/reference/components/dma-group-i-consent-policy-build-pack.md`; `architecture/reference/components/dma-group-k-scheduler-build-pack.md` |
| Also read | `dma-mesh-implementation-start-here.md`, `dma-mesh-decision-record.md` (FD-1 to FD-25), `dma-mesh-platform-architect-2026-12-10.md`, `dma-mesh-it-expert-facts-2026-12-10.md`, the wire contract under `architecture/reference/api-specs/` |

## Order Of Work (stories)

A story may be split but not reordered ahead of what it needs. Per the Execution Instructions, implement every story first and test once at the end.

| Story | Content | Needs | Requirements |
|---|---|---|---|
| 1 | Policy checks with fakes for consent (pack I) | ADR-067 | WC216-R001 to WC216-R027 |
| 2 | Scheduler runtime (infrastructure code) | WC-212 settings machinery | WC216-R028 |
| 3 | Slot planning and publish-due (pack K) | the previous story | WC216-R029 to WC216-R048 |
| 4 | Rules and scheduler exit | all previous stories | WC216-R049 |

## Canonical Requirement Index

One stable `WC216-RNNN` identifier per normative obligation. The last column is the source requirement it carries over unchanged; a row marked `none` is blocked until its pack exists and the Founder accepts it.

| ID | Requirement | One test and where | Source requirement |
|---|---|---|---|
| WC216-R001 | Policy service down produces `HOLD_SYSTEM`; an owner approval attempt on it is refused | policy service test, Docker | GI-R020 (Pack I) |
| WC216-R002 | `ALLOW_WITH_CHANGES` at execution time is never executed | executor guard test, Docker | GI-R021 (Pack I) |
| WC216-R003 | A rule set without `counsel_status` is refused at load; `NOT_REVIEWED` applies the stricter defaults | loader test, Docker | GI-R022 (Pack I) |
| WC216-R004 | A classifier result cannot be reused for another request id | binding test, Docker | GI-R023 (Pack I) |
| WC216-R005 | `consent.optin` blocks any customer message without a live consent entry for that contact, channel and purpose, rechecked at dispatch; a customer-initiated chat gives consent to reply to that enquiry only and never to marketing (interim rule 1 and 2) | `ConsentOptInCheck` test with a fake consent reader, .NET Docker runner | GI-R024 (Pack I) |
| WC216-R006 | An imported list, the owner's possession of a list or her declaration yields no consent entry, and no contact from it is sendable (interim rule 4) | `ConsentOptInCheck` test with an imported-list fixture, .NET Docker runner | GI-R025 (Pack I) |
| WC216-R007 | Use of a customer's own content, face, voice or words is refused unless a platform-supplied, written, revocable consent reference is present; with no consent store the default is no use (interim rule 8) | `LikenessConsentCheck` test, .NET Docker runner | GI-R026 (Pack I) |
| WC216-R008 | `action.optin` blocks an operation the owner has not opted into, or has revoked, with `ACTION_OPT_IN_MISSING`, and is re-run at dispatch | `ActionOptInCheck` test with fake `EXECUTOR_PERMISSION_GRANT` and `EXECUTOR_PERMISSION_REVOKE` evidence, .NET Docker runner | GI-R027 (Pack I) |
| WC216-R009 | `review.fair_ask` blocks a review request whose ask list has a gating field or whose text has an incentive, a requested rating or content, or pressure; holds the ask until the thread closes when the thread is in an owner hand-over; and passes an identical ask to every eligible customer with private feedback only alongside the public link | `ReviewFairAskCheck` test with ask-list fixtures, .NET Docker runner | GI-R028 (Pack I) |
| WC216-R010 | The send windows of section 4.6 (10:00 to 21:00 IST marketing and review asks, 08:00 to 21:00 IST booking reminders, none inside a customer-started thread) are read from the rule set, never from code; while the rule set is `NOT_REVIEWED` the interim stricter default applies (marketing, review asks and win-back off except allow-listed pilot contacts) | `QuietHoursCheck` test with a fake clock and both rule-set states, .NET Docker runner | GI-R029 (Pack I) |
| WC216-R011 | The frequency caps of section 4.6 (1 marketing message per rolling 7 days and 4 per 30 days across every channel and skill, 2 reminders per booking, 1 review ask and 1 reminder per completed service) are read from the rule set and counted across channels and skills | `QuietHoursCheck` cap test with a multi-channel fixture, .NET Docker runner | GI-R030 (Pack I) |
| WC216-R012 | Email is treated as marketing needing a live consent entry; a sender that is not the business's own authenticated domain (in particular a WAOOAW domain) is blocked; the interim default sends no email beyond allow-listed pilot contacts | `ConsentOptInCheck` email test, .NET Docker runner | GI-R031 (Pack I) |
| WC216-R013 | Each of the eleven checks returns the outcome of section 4.1 for its fixtures | one unit test class per check, .NET Docker runner | GI-R001 (Pack I) |
| WC216-R014 | The verdict is the strictest result in the order of 4.2 | `PolicyCheckService` test | GI-R002 (Pack I) |
| WC216-R015 | An unreachable source of truth, an unpublished rule set or a throwing check gives `HOLD_FOR_OWNER`, never `ALLOW` (level 1 case 7) | fault-injection test | GI-R003 (Pack I) |
| WC216-R016 | WhatsApp reply 25 hours after the last inbound message is `BLOCK` with the approved template as the alternative (level 1 case 4); inside the window it passes | `ChannelWindowCheck` test with window length read from the rule set | GI-R004 (Pack I) |
| WC216-R017 | "Guaranteed glow" is `ALLOW_WITH_CHANGES` with a compliant wording (level 1 case 5) | claims test with the Founder rule-set fixture | GI-R005 (Pack I) |
| WC216-R018 | An extra-discount reply is `HOLD_FOR_OWNER` with a one-screen summary (level 1 case 6) | offer test | GI-R006 (Pack I) |
| WC216-R019 | A reply asking two already-observed questions is `ALLOW_WITH_CHANGES` from the voice check (level 1 case 11) | voice test with the profiling fixtures | GI-R007 (Pack I) |
| WC216-R020 | The model classifier can only raise a verdict; it never lowers or removes a deterministic `BLOCK` or finding; with the model down the deterministic result stands | classifier contract test with a fake model | GI-R008 (Pack I) |
| WC216-R021 | Model output is treated as untrusted: an instruction inside it changes nothing | injection fixture (C-062) | GI-R009 (Pack I) |
| WC216-R022 | A changed text has a new digest, a new check and no inherited verdict | verdict store test | GI-R010 (Pack I) |
| WC216-R023 | Dynamic checks are re-run at dispatch; an artifact allowed yesterday is blocked when the window has since closed or STOP arrived | recheck test with a fake clock | GI-R011 (Pack I) |
| WC216-R024 | Rule sets are append-only; a published version cannot be edited; publish is Founder-only; a credential-looking body is refused | admin tests | GI-R012 (Pack I) |
| WC216-R025 | Every verdict names its rule-set version; a past artifact can be replayed against a new version and the difference is reported | replay test | GI-R013 (Pack I) |
| WC216-R026 | CE is still consulted at execution and the stricter of the two verdicts blocks (a CE `DENY` after a policy `ALLOW` stops the action) | integration test with a fake CE, Docker | GI-R014 (Pack I) |
| WC216-R027 | Row security: no verdict or rule-set read across tenants | row-security test | GI-R015 (Pack I) |
| WC216-R028 | Scheduler runtime: a second Worker on `scheduler-queue` inside the Professional Runtime app, dispatch activity with Temporal retries off, an explicit 15-day run timeout, a replay gate in Docker and alerts; on Demo a workflow sleeping 72 hours is not terminated (P4) | Temporal replayer test in Docker; Demo qualification run for P4 (Demo only) | PA 3 items 1.1 to 1.8 |
| WC216-R029 | After a simulated outage, a due slot inside the quiet window is not published | dispatch test, Docker | GK-R020 (Pack K) |
| WC216-R030 | The dispatch activity has retries off | workflow policy test, Docker | GK-R021 (Pack K) |
| WC216-R031 | A workflow sleeping 72 hours is not terminated | Demo qualification (INST-010) | GK-R022 (Pack K) |
| WC216-R032 | For a Google profile post the planner applies a daily cap of one and the quiet window 22:00 to 08:00 in the business's time zone, read from the schedule settings per plan, never from code; a second post the same day moves to the next day's first allowed slot | `SlotPlanner` unit test, Python Docker | GK-R023 (Pack K) |
| WC216-R033 | A post proposed for 23:30 inside the quiet window moves to the window's end with reason `QUIET_WINDOW` (level 3 case 11) | `SlotPlanner` unit test, Python Docker | GK-R001 (Pack K) |
| WC216-R034 | The cap moves the booking to the next day's first slot and reports `bookedToday` | planner test | GK-R002 (Pack K) |
| WC216-R035 | Minimum gap between two bookings is enforced | planner test | GK-R003 (Pack K) |
| WC216-R036 | An unlocked artifact or a changed digest is refused | planner and activity tests | GK-R004 (Pack K) |
| WC216-R037 | The same proposal twice returns the same booking; the database refuses a duplicate | store test with PostgreSQL in Docker | GK-R005 (Pack K) |
| WC216-R038 | At the slot the binding check, readiness and stop fence run again; a revoked connection cancels the run with `CHANNEL_NOT_READY` | workflow test with a fake clock (Temporal test environment) in Docker | GK-R006 (Pack K) |
| WC216-R039 | A non-spending failure retries once; a second failure is `SLIPPED` and notifies once, with no third attempt (level 3 case 12) | workflow test | GK-R007 (Pack K) |
| WC216-R040 | A spending or unknown-outcome action is never auto-retried and checks the provider first | workflow test | GK-R008 (Pack K) |
| WC216-R041 | Emergency stop halts a waiting schedule; a late provider success is recorded as evidence only | workflow test | GK-R009 (Pack K) |
| WC216-R042 | An approval that expired (pack F) before the slot cancels the run | workflow test | GK-R010 (Pack K) |
| WC216-R043 | Settings are read per plan; a missing setting fails start-up loudly | settings contract test | GK-R011 (Pack K) |
| WC216-R044 | Schedule rows are invisible across tenants | row-security test, Docker | GK-R012 (Pack K) |
| WC216-R045 | Replay of the content walkthrough: approved post scheduled, published inside caps, receipt on the timeline | acceptance replay in Docker; read the results file, not the green step | GK-R013 (Pack K) |
| WC216-R046 | The planner's slot appears on the owner's calendar as a **proposal** written by a system actor; it is not publishable until the owner or delegate confirms it (singly or in a batch from the digest, one scope record per slot); the owner can move it (REQ-12 C6) | BP test with PostgreSQL in Docker | GK-R014 (Pack K) |
| WC216-R047 | `publish-due` runs the same code path as the owner's publish and applies every existing refusal, including `SANDBOX_ONLY` for an account outside the sandbox list (FD-24) | BP tests, Docker | GK-R015 (Pack K) |
| WC216-R048 | If the owner moves or edits the item before the slot, the workflow follows the new slot or cancels on a new version | workflow test, Docker | GK-R016 (Pack K) |
| WC216-R049 | Rules and scheduler exit: on Demo with fakes, a proposed post is policy-checked, an approved item is planned into a slot inside the caps and quiet hours, the slot is a proposal until the owner confirms it, and a revoked connection stops a queued item | acceptance replay, Docker; Demo qualification run for the 72-hour sleep | sequencing decision step 4 |

## Founder Gates

- Authorize the implementation session.
- A 72-hour sleeping workflow is proven on Demo (Demo only; Temporal Cloud is not wired for UAT).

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

### Pack I: rollout and rollback

Flag `dma_policy_checks_enabled`, off by default; until on, no outbound item reaches execution on a DMA proposal. Stage 1 on Demo with fakes
for the consent reader and the model. Rollback: flag off; verdict rows are append-only and ignorable.

### Pack K: rollout and rollback

Flag `dma_scheduler_enabled`, off by default; until on, an approved artifact dispatches immediately as it does today. Stage 1 on Demo with
the Founder's Facebook Page and a fake provider for Instagram. Rollback: flag off; waiting workflows are cancelled by a
documented signal; bookings are ignorable.

## Definition Of Done

- Every row of the index has its test passing in Docker at the head recorded in the pull request body (one full pass at the end), and `scripts/validate_requirement_ledger.py` passes against the ledger bound to this file's digest.
- Each source's own done oracle is satisfied for the rows this contract carries.
- The exit row is evidenced as its test says; the Founder reads the verdict where the test says so.
- Author review, then the Founder reviews and merges; the implementer does not merge. `PROJECT_STATE.md` is updated at session close.

### Pack I: done oracle

Pack I is built when GI-R001 to GI-R015 and GI-R020 to GI-R031 pass in Docker at the recorded head, the CE evaluator tests are unchanged, the flag is off
by default, the Founder's beauty rule-set fixture passes, and a replay shows a blocked, a changed and a held item. Nothing is
deployed without a separate Founder start.

### Pack K: done oracle

Pack K is built when GK-R001 to GK-R013 and GK-R020 to GK-R023 pass in Docker at the recorded head with the Temporal test environment, the flag is
off by default, and a synthetic-customer replay shows a post scheduled, moved by the quiet window and published once. Nothing
is deployed without a separate Founder start.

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
| 13.5 | **DECIDED 2026-12-10 (Business Architect, BA batch 2 sections 2 and 3, as launch defaults):** the rule-set content of section 4.6 and the fair-ask check; every number is LD for the Founder-in-role to confirm, and the interim stricter set stays in force until counsel answers (CQ-BA-8, CQ-BA-11, CQ-BA-13). Counsel status stays `NOT_REVIEWED` | Founder-in-role (confirms); counsel |
| 13.6 | **ROUTED to the Founder (EA batch 3 section 3.9, Q3):** a claim on end-customer consent is the Founder's act; the Enterprise Architect recommends he consider proposing one **after counsel's first answer** (CN-6 of batch 2), because the wording depends on a legal reading. Statement offered for his consideration: *a business's own customer is contacted only on a live, purpose-specific, withdrawable consent recorded for that contact and channel, and a withdrawal is honoured within minutes and outlives erasure.* The architecture proceeds under ADR-067 and ADR-068 meanwhile | Founder; counsel |

Stop and raise a blocker if any design lets a model lower a deterministic verdict, allows on failure, or stores a customer's
message text outside the artifact.

### Pack K: open decisions and stops

**Decided since this pack was written** ([dma-mesh-decision-record.md](dma-mesh-decision-record.md)): section 3.6 adopts the launch defaults (2 Instagram and 1 Facebook post a day, quiet window 22:00 to 08:00 in the business's time zone, 30-minute gap, one retry after 5 minutes for non-spending actions) and FD-23 and FD-24 (the calendar and publish path are the Agent Operation's; the sandbox limit applies). **Decided 2026-12-10 (Business Architect, PC-24, launch default):** one Google profile post a day at most, quiet window 22:00 to 08:00 in the business's time zone. Rows 15.1 and 15.2 are therefore answered; 15.3 stays open. **Quiet hours are two different things:** the publishing quiet window here is a schedule setting for posts; `quiet_hours` in pack I protects messages to people, and the owner alert quiet hours (23:00 to 06:00) are the alert policy of pack N. They are separate settings and must not be merged.

| # | Question | Owner |
|---|---|---|
| 15.1 | Real caps, quiet window, gap and retry delay per plan (all placeholders here) | Founder, Business Architect |
| 15.2 | Whether the quiet window follows the owner's time zone or the audience's | Founder |
| 15.3 | Whether the scheduler is its own Temporal task queue (capacity, ADR-015) | Platform Architect |

Stop and raise a blocker if any design lets DMA run or retry the queue, auto-retries a spending action, or extends an
approval.
