# WC-181 - Demo Trial Walk 2: Defects After The WC-180 Deployment

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-181 |
| Office | Platform IT Expert (INST-010), with one focused Enterprise Architect call for R001 and R002 |
| Initiative | IB-134 (Demo rollout recovery), follows WC-180 |
| Status | OPEN. Walk done and defects captured 2026-11-29; R003 to R007 built and validated in Docker; R001, R002 and R008 are in progress; R009 is a Founder step; R010 is deferred to the next deployment |
| Founder assignment | Current conversation, 2026-11-29: "proceed to testing using synthetic customers ... Capture defects in new work contract with evidences and verified proposed fix", then "create commit for R003 to R007 with this contract. Then proceed with the architect review for R001 and R002 and proceed with implementation. Also include R008 through R009. We will keep R010 for later" |
| Baseline | `origin/main` at `8a462d1f` (PR #670 merged); Demo deployment run 46234061899 (success) |
| Requirement ledger | [WC-181-requirements.yaml](./WC-181-requirements.yaml) |
| Constitutional basis | C-005, C-023, C-049, C-059, C-063, C-065, ADR-057, ADR-058 |
| Relationship to other contracts | WC-180 R011 and R012 (durable runtime state; no declaration, no admission) were deployed and verified here; this contract holds what the walk after that deployment found |

## Why This Contract Exists

The Founder-started deployment of PR #670 carried the durable runtime state and the new secrets. A second synthetic-customer walk
(four throwaway customers in two runs) registered, started a Trial, opened the agent workspace and the conversation panel,
pressed Stop, tried a duplicate WhatsApp number, and walked every customer and Founder route, with Azure logs, Container Apps
configuration and read-only database reads for each step. The Trial starts and the money side is correct. The customer then
cannot work with the agent: there is no workspace and the first message cannot be sent.

## Confirmed Working On Demo (evidence kept so it is not re-tested blindly)

| Item | Evidence |
|---|---|
| WC-180 R011 durable runtime state | The runtime has `DATABASE_URL`; `pg_stat_user_tables` shows 1 trial row and 1 projection row written for the Trial; all five tables have row security forced |
| New secrets seeded | The Business Platform has the `Voice__ContentEncryptionKey` and `PhoneIdentity__SigningKey` secret references and started without error |
| WC-180 R012 never blocks on an unreachable manifest | The Trial succeeded while the probe answered `Unknown` |
| WC-180 R003 duplicate number | "This WhatsApp number already belongs to a WAOOAW account, so no code was sent." with Log in and Use a different number |
| WC-180 R007 existing Trial | Marketplace shows the notice and no Trial button after a Trial |
| Stop control | `POST /workbench/controls/stop` 202 COMPLETED, "Done" shown |
| Navigation and layout at 1366 px | The expanded navigation no longer covers the page |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC181-R001 | [DEFECT, H, BLOCKER] A Trial or Hire customer has an employment workspace. Seen on Demo: "The employment workspace is not available yet" with Plan, Operations and Induction locked. The Business Platform has no `AgentAdapters__EmploymentBaseUrl`, so its manifest source and employment command gateway are the silent "unconfigured" versions, and the Digital Marketing agent serves no manifest because `digital_marketing/service.py` builds its app with no `employment_semantics` and no `employment_authorizer` (the route can only answer 503); the agent is also not a workload-identity workload. |
| WC181-R002 | [DEFECT, H, BLOCKER] A Trial customer can send a first message to the agent. Seen on Demo: Send is disabled and "Skill for this message" says "No accepted Skills available"; `GET /evaluation` returns `skills: []` because accepted skills are created only by the induction commands that go through the missing employment channel (R001). |
| WC181-R003 | [DEFECT, M] A new Trial with no conversation yet reads as an empty conversation, not "Conversation is not accessible". The canonical read treated "no conversation row yet" as "not allowed". |
| WC181-R004 | [DEFECT, M] An unconfigured dependency is never silent: the Business Platform names every dependency that fell back to its "unconfigured" version at startup, and the configuration contract test fails on any service address read from configuration that Terraform does not map. |
| WC181-R005 | [DEFECT, L] The "workspace not created" warning is logged once per relationship and reason per hour, not on every page read (53 times in 100 minutes). |
| WC181-R006 | [DEFECT, L] A request the browser abandons does not raise an unhandled exception: rolling back through a connection that is already disposed is not an error. |
| WC181-R007 | [DEFECT, L] With the conversation panel open the workbench heading is not split ("Workbenc h") and its actions wrap below the title. |
| WC181-R008 | [DEFECT, L, TO LOCATE] The EF "First without OrderBy" warning (10103) no longer appears on a customer read path. Seen 2 times at 07:42:42 around the conversation read; the 12 candidate lookups reviewed are all ordered, so the source is an unfiltered `First`. |
| WC181-R009 | [FOUNDER STEP, INFO] Hire can be walked: the Digital Marketing Starter package is published on the Pricing page. Today the Marketplace says "Hire is not open for this professional yet because its monthly price has not been set up". Publishing needs the Founder's password plus authenticator, so it cannot be done by the author; this contract prepares and verifies everything around it. |
| WC181-R010 | [INFO, DEFERRED] Deployment time: 46.6 minutes in total, 39.5 for the Apply stage, because the new runtime tables forced the full database path. The WC-177 reuse and update paths (about 9 to 10 minutes) are proven only by a run with no database change; deferred to the next deployment that matches. |

## Deployment Timing (run 46234061899)

| Measure | This run | WC-179 run | Note |
|---|---|---|---|
| Total | 46.6 min | 42.4 min | +4.2 |
| Apply Demo | 39.5 | 35.2 | full database path because the runtime tables are `full` class |
| Largest steps | WhatsApp activation 3.9; secret seeder 2.5 (new secrets); Temporal qualification 2.4; vendor migrations 2.3; database provisioner 2.0 | WhatsApp 3.2; workload credentials 2.7; Temporal 2.4; vendor migrations 1.8 | fixed costs unchanged |
| Outside Apply | start-broker 3.5; verify 2.6; cleanup 2.6 | | about 9 minutes |

## Defect Register

| Id | Sev | Evidence | Root cause | Fix and what supports it | Status |
|---|---|---|---|---|---|
| R001 | H | BP log `employment_workspace_not_created trigger=ADMISSION ... reason=MANIFEST_UNAVAILABLE` 53 times in 100 minutes; `employment_experience_probe state=Unknown`; database: relationship `631d6cf6` TRIAL_ACTIVE with 0 workspace versions; ca-demo-business-platform has no `AgentAdapters__EmploymentBaseUrl`; ca-demo-dma has no workload-identity configuration and no manifest request ever reached it | See the index row; `Program.cs:1056` reads a setting no Terraform, compose or appsettings sets; `digital_marketing/service.py:26` passes neither semantics nor authorizer; `wid_workloads` lists four services | Enterprise Architect decision, then deploy the channel (see Architecture Decision) | In progress |
| R002 | H | `GET /skill-decisions` returns `{"skills":[]}`; `ConversationExperience.tsx:795` disables Send unless a skill is selected | Same as R001: the first accepted skill is created through the employment channel | Follows R001; an end-to-end Trial test that fails unless a first message can be sent | In progress |
| R003 | M | Database: 0 conversation rows; `GET /api/conversations/<id>?limit=40` 404 `not_accessible`; `ConversationContextProfileService.GetCanonicalAsync` threw CONVERSATION_NOT_ACCESSIBLE when no conversation row existed (the older `ListMessagesAsync` returns an empty page) | Access was proven but "no conversation yet" was treated as "not allowed" | Return an empty canonical conversation when access is proven; a non-participant is still refused | Built |
| R004 | M | See R001: the Business Platform started with the manifest source and employment gateway unconfigured and logged nothing | The configuration contract test only knew settings named in "is required" messages | `StartupConfigurationFindings` logs `configuration_gap` per unconfigured dependency at startup; the contract test fails on any unmapped service address (known, shrink-only: R001's address and the optional voice address) | Built |
| R005 | L | 53 warnings in 100 minutes from one relationship | The read repair logs at warning on every attempt | One warning per relationship and reason per hour | Built |
| R006 | L | 07:43:46 two `fail:` entries and one Kestrel unhandled exception: `ObjectDisposedException` in `TenantDbConnectionInterceptor.RollBackOwnedTransaction` | Rolling back through a connection the cancelled request had disposed | A disposed connection during rollback is treated as already rolled back; any other failure still raises | Built |
| R007 | L | Screenshot of the open conversation panel: "Workbenc h" and overlapping buttons at 1366 px | The workbench header keeps its full-width layout when the panel opens | The header wraps its actions below the title when narrow | Built |
| R008 | L | 2 warnings at 07:42:42 | Not in the admission path fixed by WC-180 R008 | Locate with a static scan of unfiltered `First*` calls; fix with an ordering and a test | In progress |
| R009 | Info | Marketplace: Hire price not set up | DMA Starter package not published | Founder step on the Pricing page | Founder |
| R010 | Info | See Deployment Timing | New tables force the full path | Run with no database change | Deferred |

## Authority And Scope

In scope: the Business Platform conversation, workbench and startup paths, the Digital Marketing agent's employment routes, the
Terraform workload module for the connection between them, the configuration contract test, the Demo walk scripts, and live
read-backs on Demo after a Founder-started deployment.

Out of scope: Production; real customers; real WhatsApp sends; any weakening of a trust rule; publishing the Hire price (R009).

## Definition Of Done

1. Every requirement has a fix, an automated test that models the live scenario, and a live read-back on Demo.
2. The Trial walk reaches a sent first message; the walk is re-run with new throwaway customers and they are deleted afterwards.
3. Author review is bound to the exact head commit; the single pull request goes to the Founder for review and merge.

## Stop Conditions

- A fix would weaken tenant isolation, the membership check or the workload-identity trust rules.
- A new trusted workload is added without an Enterprise Architect decision recorded here.
- A live step would use a real person's account or send a real message.

## Implementation Record

| Date | Item | Result |
|---|---|---|
| 2026-11-29 | Walk and capture | Four throwaway customers (runs `s1129de99`, `s1129abea`); evidence under the session folder `e2e-evidence/09-walk2`; runs deleted after the walk |
| 2026-11-29 | Forward fixes R003 to R007 | Docker: Business Platform build with warnings as errors and 891 related tests passed (7 new); csharpier clean; configuration contract 5 passed; ruff clean |
| 2026-11-29 | Disclosures | One host `python3` command formatted job timings; one `sed -i` removed a stray line from the author's own new test file; both are outside the Docker-only rule and changed no behaviour |
