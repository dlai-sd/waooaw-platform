# WC-182 - Demo Walk 3: Defects After The WC-181 Deployment

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-182 |
| Office | Platform IT Expert (INST-010) |
| Initiative | IB-134 (Demo rollout recovery), follows WC-181 |
| Status | IN PROGRESS. Opened 2026-11-30. D2 to D5 built and tested in Docker; D1 groomed, not built (waits for the Founder's decision on Start parameters); live read-back of D2 to D4 needs a Founder-started deployment |
| Founder assignment | Current conversation, 2026-11-30: "open new work contract and add this first defect along with grooming (evidences) and proposed fix after evaluating fix. Continue same with other findings when you run synthetic customer"; then "keep pushing with forward fix and testing wherever possible. we will do a retrospective pr along with work contract at end for pts which not possible to fix on the fly" |
| Baseline | `origin/main` at `53fc213d` (PR #671 merged); Demo deployment run 46251468644 (success, 44.4 minutes, 2026-11-29 10:16 to 11:00 UTC) |
| Constitutional basis | C-005, C-023, C-049, C-059, C-063, C-065 |
| Relationship to other contracts | WC-181 built the employment channel and the Trial conversation; this contract holds what the walk after that deployment finds. WC-177 owns deployment time; WC182-D1 is the matching defect for the Start action |

## Environment Facts Recorded At Opening (not defects)

| Fact | Evidence |
|---|---|
| Demo is stopped every night by design | Workflow `application-lifecycle.yaml` runs `Stop` at 22:00 India time (cron `30 16 * * *`), "Manual Start only". Run 46284872814 stopped all 12 apps at 2026-11-29 16:37 UTC, six hours after the deployment. The first check of the deployment on 2026-11-30 01:19 UTC therefore found every app Stopped |
| The deployment itself passed | Run 46251468644 passed every step on `53fc213d`; Terraform created `domain-adapter-dma`, its Key Vault slot, port 8444 and `AgentAdapters__EmploymentBaseUrl`; the leaf issuer issued the adapter bundle (`wid_status workload=domain-adapter-dma`, 18 hours remaining at 01:00 UTC); the adapter's private listener started on 8444 and answered the Business Platform link probe `GET /internal/v1/service-link` 200 at 10:49 UTC |
| Demo apps run Azure registry images | Every container app image is `acrwaooawdemo2ed118.azurecr.io/dlai-sd/...` (Keycloak, nginx, Temporal, Redis and PgBouncer stay on their public vendor images) |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC182-R001 | [DEFECT D1, M] Starting Demo after the nightly stop takes 10.3 minutes because the 12 applications are started strictly one after another, each waiting for the previous one to be fully ready, and each wait spends most of its time on repeated Azure CLI calls. Starting the environment brings the apps up in dependency groups, in parallel inside a group, and finishes in about four minutes or less without weakening the readiness check or the "nothing changed during the operation" guard. |
| WC182-R002 | [DEFECT D2, H] A Trial customer's composer sends nothing and shows "Cannot read properties of undefined (reading 'map')" with the message "Unsent on this device". The conversation read the composer uses always returns timeline pages (`items`, `authoritativeCursor`), whatever the canonical-conversation flag says. |
| WC182-R003 | [DEFECT D3, H] The first message of a new conversation is saved: the conversation, the message and its event are written together without a foreign-key violation, and a message for a conversation that does not exist is still refused. |
| WC182-R004 | [DEFECT D4, M] The calendar workspace ("Your agent at work") shows the calendar at a readable width at 1024, 1366 and 1920 pixels and no text overlaps another. |
| WC182-R005 | [DEFECT D5, L] Start-up logs do not warn about the two voice gateways, which are optional by design (ADR-058); real configuration gaps still warn. |

## Defect Register

| Id | Sev | Reported | Evidence | Root cause | Proposed fix (evaluated) | Status |
|---|---|---|---|---|---|---|
| D1 | M | Founder 2026-11-30 01:30: Start looked stuck for 4 minutes and appeared to download images from GitHub instead of Azure | Run 46334670082 (Start, success, 10.3 minutes in the step). The only GitHub pull is the workflow's own tooling image `ghcr.io/dlai-sd/goal006-private-runner@sha256:371007f6...`: `Unable to find image ... locally` at 01:24:34 and `Downloaded newer image` at 01:24:53, **19 seconds**; the Stop run 46284872814 pulled the same image in 21 seconds. The apps were never pulled from GitHub. The Azure activity log shows the 12 start calls one after another: PgBouncer 01:25:25, Redis 01:26:12, Keycloak 01:26:41, identity edge 01:27:39, Temporal 01:28:07, Constitutional Engine 01:28:44, Business Platform 01:29:43, billing 01:30:20, AI runtime 01:30:56, Professional Runtime 01:32:00, agent 01:33:06, web last; the step ended 01:34:52. Each app is Accepted to Succeeded in about 16 seconds, so Azure itself needs about 3 minutes in total; the other 6 to 7 minutes are gaps of 28 to 66 seconds between one app's Succeeded and the next app's Started | `scripts/goal006_application_lifecycle.py::execute` loops over `START_ORDER` (12 members) and, for each app, POSTs start and then polls every 5 seconds, each poll running `az containerapp show`, `az containerapp revision list --all` and, once running, `observe_revision` (another `az containerapp show`); only when the app is "ready" does the loop move on. The cost is the serial dependency on slow Azure CLI calls, not image size | Start in dependency groups, in parallel within a group, with the same per-app verification: group 1 PgBouncer and auth-redis; group 2 Keycloak, Temporal and the Constitutional Engine (they need the database path, not each other); group 3 identity edge, Business Platform, billing, AI runtime, Professional Runtime and the agent (they hold no start-up dependency on one another: owner links are runtime states, ADR-046 D9, and the Business Platform already treats an unreachable peer as `Unavailable`, never as a start-up failure); group 4 web. Each group starts all its apps first and then verifies each, so a group costs about one app's time. Also take one `az containerapp show` per poll instead of three calls. Expected time: 4 groups at about 50 seconds, about 3 to 4 minutes, against 10.3 now. Stop keeps its current order (2.1 minutes, no change needed). The tooling image pull (19 seconds) is not the problem; an image-source parameter would save seconds, not minutes, so it is not proposed | Groomed; not built |
| D2 | H | Walk run `s1130f0d1`, customer A (Trial relationship `f1fb62cb-03d5-4e7b-90e7-eb263fc62836`), 2026-11-30 | The composer shows the banner "Cannot read properties of undefined (reading 'map')" and "Unsent on this device"; no POST is sent. Demo's `infrastructure/platform-settings/demo.json` sets `WC120_CONVERSATION_ENABLED=true`. A direct GET of `/api/conversations/{id}` returned the canonical shape (`conversationId`, `currentSequence`, `messages`) | `web/app/api/conversations/[relationshipId]/route.ts` switched its GET to the canonical shape whenever the flag was on. The composer's `fetchTimeline` (`ConversationExperience.tsx`) expects timeline pages and runs `json["items"].map(...)`; nothing in the web reads the canonical shape. WC-120 tests set the flag per test, never with the composer | Return the canonical shape only when the flag is on **and** the caller asks `?view=canonical`; the composer never does, so it always gets pages. Rejected: teaching the composer both shapes (two read models for one screen, no consumer of the canonical shape) | Built; route test added; jest 196 suites passed |
| D3 | H | Same run; a direct POST of the first message returned 409 `CONVERSATION_STATE_CONFLICT` | Postgres error `23503 insert or update on table "conversation_events" violates foreign key constraint "conversation_events_conversation_fk"` in the Business Platform log. The 409 is `ConversationController.MapProblem` for `DbUpdateException` | `ConversationStoreDbContext` declared no relationship from messages and events to `ConversationProjection`, so EF saved the event insert before the conversation insert in the same batch and the foreign key fired. In-memory unit tests have no foreign keys, so it was invisible | Declare `HasOne<ConversationProjection>().WithMany().HasForeignKey(ConversationId).OnDelete(Restrict)` on both entities. EF then orders the inserts. No schema change (the keys already exist in the init SQL). Real-Postgres test with the full init chain: **failed on the unfixed model with the exact Demo 23503**, passes after the fix; a second test proves a message for a missing conversation is still refused | Built and tested |
| D4 | M | Same run, 1366 px browser | `.op-body` grid columns measured `830px 0px 320px`: the calendar gets 0 px. At 1024 px the calendar is also 0 px; at 1920 px it is 390 px with the rail 994 px wide. Screenshots in the session folder `e2e-evidence` and `/tmp/walk2/lay` | `.op-body { grid-template-columns: auto minmax(0,1fr) minmax(16rem,20rem) }`: the `auto` rail column grows to its max-content and squeezes the calendar | First column `minmax(0, 18rem)`; the narrow-screen rule `minmax(0, 14rem) minmax(0, 1fr)`. Proven live by injecting the CSS on Demo (readable, no overlap; `lay-fixed-1366.png`). New live journey `oplayout` fails if the calendar is under 320 px at the three widths or text overlaps | Built; live read-back needs a deployment |
| D5 | L | Business Platform start-up log | `configuration_gap` warnings for `IVoiceMediaGateway` and `IVoiceTranscriptionGateway` on every start | `StartupConfigurationFindings.Log` treats every missing gateway as a warning; voice is optional by design (ADR-058) and Demo has no voice provider | Report the two optional voice gateways at Information; everything else still warns. A test proves both: voice at Information, a non-optional gap at Warning | Built and tested |

## Evaluation Of The Proposed Fix

| Question | Finding |
|---|---|
| Is the ordering needed? | Partly. The database path, Keycloak and the Constitutional Engine are ordered before the applications that call them; the applications do not need each other to be up. `tests/pipeline/test_goal006_application_lifecycle.py` pins `START_ORDER` and the per-app sequence, so the test must change from one list to ordered groups |
| Does parallel start weaken the guards? | No: the snapshot of each app's revision and configuration identity is taken before the operation and compared during the wait; that check is per app and stays per app. Readiness stays `observe_revision(...)["ready"]` |
| Risk | A group whose members do start-up work against a peer that is still starting can log transient errors; they must retry, which the platform already does for owner links. Mitigation: keep the order between groups, and verify on the first real Start that no app restarts |
| Who can prove it | Only a real Start on Demo (a Founder-started workflow). Unit proof: the existing lifecycle test with fake Azure calls, extended to assert the groups and the verification of every app |
| Alternative: image-source parameter for Start | Rejected as the fix: the pull is 19 seconds and the tooling image is the only GitHub image; a parameter would not change the 10 minutes. Left as an optional improvement if the runner image should come from the Azure registry for consistency |

## Observations To Check During The Walk

| Item | Why |
|---|---|
| The adapter link and credentials after a restart | The adapter loaded `UNISSUED` for the first minutes after the deployment; confirm it reaches `READY` after the Start and that the Business Platform reads the manifest (adapter log `service_auth decision=allow`) |
| `employment_workspace_not_created` | Must be absent for a new Trial; WC-181 R001 live proof |
| First message | Must be sent and answered for a new Trial; WC-181 R002 live proof |

## Authority And Scope

In scope: the Demo walk with throwaway customers, Azure logs, configuration and read-only database reads as evidence, forward fixes the Founder approves, and the repository change for each defect.

Out of scope: Production; real customers; real WhatsApp sends; any weakening of a trust rule; publishing the Hire price (a Founder step).

## Stop Conditions

- A fix would weaken tenant isolation, the membership check or the workload-identity trust rules.
- A live step would use a real person's account or send a real message.

## Implementation Record

| Date | Item | Result |
|---|---|---|
| 2026-11-30 | Opened | D1 groomed from the Founder's report with Azure activity-log timings and the Start and Stop run logs; the walk is next |
| 2026-11-30 | Walk | Run `s1130f0d1` (customers A and B). WC-181 proved live: the adapter manifest read over the private port (`state=Declared`), workspace version 1 created and opened as the calendar workspace, `CUSTOMER_PROFILING` the only conversation skill, canonical conversation read 200, `MARKET_RESEARCH_AND_MATURITY` refused 400, tenant isolation (B gets 404 on A's data). Defects found: D2 to D5. Later sign-ins began failing, probably throttling, so the walk was paused |
| 2026-11-30 | Forward fixes D2 to D5 | Built after the walk, without a deployment |
| 2026-11-30 | Docker validation (once, after the build) | Business Platform full project: 4,694 of 4,695 passed; the one failure was the pooled-Postgres policy test asking for `FirstMessagePostgresTests.cs` to be named (rule V3, it needs the full init chain); named, then the policy, first-message and start-up tests passed (18), csharpier clean. Web: 196 suites (1,608 tests) passed, type check clean, lint 0 errors (25 existing warnings) after one `delete process.env` was changed to `Reflect.deleteProperty` |
| 2026-11-30 | Disclosure | One empty host `python3` heredoc was run by mistake; it read no file and changed nothing; it is outside the Docker-only rule |

## Needs A Deployment To Prove

| Item | How it is read back |
|---|---|
| D2 and D3 | `JOURNEY=firstmessage` with a new throwaway customer: a first message is accepted, no script banner. Further defects behind this path may appear (mandate resolution on real tables, the Professional Runtime Trial reply, the reply stored and shown); they are unproven until then |
| D4 | `JOURNEY=oplayout` at 1024, 1366 and 1920 px |
| D1 | Not built; needs the Founder's decision on Start parameters |
| WC-181 R008 (unordered `First` warning) | Confirm the warning is absent in the Business Platform log after the deployment |
| Still Founder steps | Publishing the Hire price (R009); deployment timing on a no-database-change run (R010, deferred); the 77 "Open signals" are unexplained |
