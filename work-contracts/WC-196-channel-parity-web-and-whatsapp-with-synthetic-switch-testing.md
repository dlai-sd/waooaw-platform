# WC-196 - Channel Parity: One Plan On Web And WhatsApp, Proved With Synthetic Switch Testing

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-196 |
| Office | Platform IT Expert (INST-010) |
| Initiative | IB-198 |
| Status | **BUILT, Demo read-back pending.** Built in one pull request on 2026-12-03 after the Founder's go in the same session ("implement all stories ... complete task and give me PR at end", with full authority to decide on industry practice and the constitution). Docker unit tests passed after all stories were built; the J1 to J9 journeys and the Meta template path (G7) are not yet run. See the Build Record at the end of this record |
| Founder assignment | Current conversation, 2026-12-03: "We are committing to customer that they can switch between web and whatsapp as per their convenience. Is that happening?" then "yes. and testing it using synthetic customers so next testing include web and whatsapp testing. write detailed work contract with required constitutional updates" |
| Roadmap note | Not an item of `ROADMAP.md` (Founder Resolution FR-006). It finishes two WC-174 rows that were groomed and never built (R028 and milestone M4). `ROADMAP.md` is not edited; tell the Founder if it should be listed there |
| Baseline | `origin/main` at `cc7c8ae1` (merge of PR #687, WC-195, the customer workbench). This contract is written against the plan items, text pages and operation API that PR delivered. The code read in the Problem table was read on the PR #687 branch and is unchanged by the merge |
| Constitutional basis | C-002, C-005, C-023, C-026, C-042, C-048, C-049, C-059, C-063 (C-042 is the WhatsApp phone-identity rule used by ADR-023) |
| Requirement ledger | [WC-196-requirements.yaml](./WC-196-requirements.yaml) |

## In Plain Words

A customer is promised that they can use WhatsApp or the web, whichever suits the moment. Today only half of that is true. The chat and its history are shared. The plan is not: on WhatsApp a customer cannot see what the agent planned or approve it, and the agent does not know what the customer approved on the web. This contract makes the plan work the same on both, and adds WhatsApp to the synthetic customer testing so the switch is proved, not assumed.

## Problem (evidence from the 2026-12-03 code read; nothing was run live)

| # | Finding | Evidence | Risk |
|---|---|---|---|
| 1 | The chat and its history are one conversation across web and WhatsApp. This part of the promise holds | `ConversationService.SendAsync` accepts channels `WEB` and `WHATSAPP` into one relationship conversation; a WhatsApp number is bound to a relationship and person by `ChannelBinding`; ADR-052 requires it | None |
| 2 | WhatsApp cannot show the plan. The "next three items and a link" reply (WC-174 R028, M4) was never built | No file under `Services/WhatsApp*` or `Services/Conversation*` calls the agent operation service. The only plan-like reply is `WorkbenchWhatsAppResponder.RenderProgressAsync`, which draws the older common workbench and is triggered only by the words STATUS, PROGRESS or NEXT ACTION (`WhatsAppJourneyService.IsProgressRequest`) | **High** |
| 3 | The agent in the conversation does not know the plan state. A plan item approved on the web is not known when the customer chats on WhatsApp, and the reverse | The only agent-facing operation code is `src/professional-runtime/real_work_gateway.py` `propose_operation_items` (the agent writes proposals); nothing reads operation items into the conversation context built by `ConversationContextProfileService` | **High** |
| 4 | A WhatsApp customer cannot approve anything in the plan | `approve`, `accept`, `hide`, `confirmLabel` exist only as web API calls (`AgentOperationController`); the WhatsApp journey has no approve path although ADR-023 already classes routine content approval as Tier 1 and campaign brief approval as Tier 2 | **High** |
| 5 | A WhatsApp-only customer is not told to come back | No alert is raised for "plan awaiting approval". Failed publish and connection repair are HIGH and reach WhatsApp; the profile-incomplete alert is INFORMATION and portal-only (`AlertPolicy.Rules`). When the agent is refused by the profile gate nothing reaches the conversation | Medium |
| 6 | A WhatsApp link opens the old tool shell, not the plan | `WorkbenchCommandSupport` builds `/relationships/{id}?handoff=token`; the relationship page treats any `handoff` as a legacy link and opens `WorkbenchShell` | Medium |
| 7 | The synthetic customer tests only the web, and never reaches the plan | `tests/demo-customer-walk/*` and the acceptance specs have no WhatsApp inbound driver; a synthetic customer cannot create profile labels, so the plan stays locked (WC-195 analysis). Outbound to non-sandbox numbers is suppressed by `SyntheticDeliveryGate`, so a real phone would not see it anyway | Medium |
| 8 | Public wording | "Chat on WhatsApp. Steer on the web." is accurate as written, but customers are also told they can switch. Until this is built, steering by WhatsApp is not available. Exposure under C-002 until built | Medium |

## Relation To Other Records

| Record | Relation |
|---|---|
| ADR-052 channel-neutral conversation context | Controls. Operation state becomes part of the channel-neutral context. Needs an addendum (Governance Updates, G1) |
| ADR-023 tiered WhatsApp session security | Controls what may be done on WhatsApp. Reused as is; examples are extended (G2). No new tier |
| ADR-053 WhatsApp environment isolation and transport | Reused. No change. Signed inbound and the dedicated number rules stay |
| ADR-055 and ADR-056 synthetic acceptance and evidence | Reused. The WhatsApp driver is a new lane inside the same synthetic tenant, run and evidence rules (G3) |
| WC-174 (Agent Operation) | R028 and M4 "next three items plus a link" are carried by this contract; WC-174 gets a status note (G4) |
| [WC-195](./WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md) (customer workbench, merged as PR #687) | The plan, text pages and operation API this contract extends to WhatsApp. WC-195's synthetic follow-up (R019, returning customer on Demo) is carried here |
| WC-171 (alerts) | The alert policy and templates are reused; one new signal is added |

## Design

### Rules (decided on industry practice and the constitution)

| Rule | Reason |
|---|---|
| **The platform owns the plan; a channel only shows it and sends the customer's decision back.** There is no WhatsApp-only or web-only plan state | Industry practice for omnichannel (one system of record); ADR-052; C-023 evidence in one place |
| **Read on both channels; write by risk.** Reading the plan works on WhatsApp. Writing follows ADR-023: Tier 1 content approval by phone identity; Tier 2 month or campaign plan approval by phone identity plus an explicit YES; profile lock, connection, contract, payment and Emergency Stop release stay on the web with a secure link | Banks and payment apps do the same; the tiers already exist and are accepted |
| **A decision names the exact version.** The WhatsApp reply carries the item number and the version it was shown; a changed item is refused with its new text | Same rule as the web (`expectedVersion`); C-048 no approval of what the customer did not see |
| **Every channel action leaves evidence with its channel.** Who, when, which version, via `WEB` or `WHATSAPP`, tied to the provider message id | C-023, C-059 |
| **Honest limits.** When WhatsApp cannot do something (higher tier, closed 24-hour window, gate, stopped relationship) the reply says so and says the next step. Never silence | C-049 |
| **The agent gets plan state, never the other way.** The agent reads approved versions and the customer's latest edits as context; it still proposes through the existing gate and never approves for the customer | C-048, C-063 |
| **Text only on WhatsApp, in the customer's language** (English, Hindi, Marathi), short, titles and first lines only, no credentials or sensitive items | C-063; the v1 block set of the existing renderer |

### Capability matrix (the parity target)

| Customer action | Web (after WC-195) | WhatsApp today | WhatsApp target | ADR-023 tier |
|---|---|---|---|---|
| Chat with the agent | Yes | Yes | Yes | n/a |
| See what is next and what waits for me | Yes | No | Yes: next three items plus a link | read |
| Read one plan item | Yes | No | Yes: title and first lines, plus a link for the whole page | read |
| Approve a post or content item | Yes | No | Yes: `APPROVE <number>` | 1 |
| Approve a month plan or campaign brief | Yes | No | Yes: `APPROVE <number>` then `YES` | 2 |
| Edit the text of a page | Yes | No | No: the reply sends a link to the page (editing long text is a web job) | 4 (web) |
| Confirm one profile label in the agent's question | Yes | Through the chat only | Yes, through the chat (existing question flow) | 1 |
| Lock the whole business profile | Yes | No | No: secure link | 4 (web) |
| Connect or repair an account, contract, payment | Yes | Secure link | Secure link (unchanged) | 4 |
| Emergency Stop | Yes | Yes | Yes (unchanged); release only on the web | 4 for release |
| Be told something needs me | Portal alert | Some alerts | Plan waiting and agent halted reach WhatsApp inside the rules below | n/a |

### How the pieces fit (all inside the Business Platform; no new service)

| Piece | Where | Change |
|---|---|---|
| Plan snapshot for the agent | `ConversationContextProfileService` (ADR-052 context layers) | A bounded snapshot (profile readiness, the next open items, versions last approved, edits since the agent last looked) joins the channel-neutral context for both channels. It carries ids, titles and versions, not page bodies beyond a short head |
| Plan read on WhatsApp | `WhatsAppJourneyService` progress branch and `WorkbenchWhatsAppResponder` | A plan renderer reads the same frame the web reads, returns the next three items with numbers and one deep link; recognised words are widened (PLAN, WHAT'S NEXT, PENDING and the Hindi and Marathi equivalents) |
| Approve on WhatsApp | A new small command inside the journey, calling the existing `AgentOperationService` approve with the version | Tier 1 runs at once; Tier 2 sets the existing pending-confirmation state and waits for YES; idempotent on the provider message id; refused when stopped, stale or the item is not PLAN_NODE or CONTENT |
| Alert for waiting approvals | `AgentOperationService` alert sink and `AlertPolicyService` | One new signal `PLAN_AWAITING_APPROVAL`, class ACTION_REQUIRED (portal and WhatsApp), once per relationship per UTC day, respects quiet hours, outside the 24-hour window uses an approved utility template and otherwise stays in the portal with an honest record |
| Gate-halt notice | `AgentOperationService.ProposeAsync` refusal path | When proposals are refused because the profile is incomplete, one plain message is posted into the durable conversation (reaches WhatsApp inside the window) and the portal alert stays as it is |
| Link from WhatsApp | `WorkbenchHandoffService` and the relationship page | A link carries the mode and item; the page redeems the one-time token and opens the workbench at that item. A link that names a legacy `surface` still opens the old shell |
| Synthetic seeding | `AcceptanceSyntheticController` | A Demo-only route, for synthetic subjects of a registered run only, writes the profile labels and a small plan through the same ingest code path with an explicit synthetic origin. It does not exist when acceptance mode is off |
| WhatsApp driver for tests | `tests/demo-customer-walk` and `tests/journey-acceptance` | Sends a signed inbound webhook as the synthetic customer's sandbox number (secret from the acceptance vault) and reads the outbound text recorded for the synthetic tenant through an acceptance-only read route, since delivery to non-sandbox numbers is suppressed |

## Slices (build order, one pull request after the Founder's "go")

| Slice | Content | Requirements |
|---|---|---|
| 0 | Read-only confirmations before code: the exact ADR-023 tier of each item type; where the outbox keeps the text a synthetic tenant would have received; how the relationship page can redeem a handoff for the workbench. Result is written into the contract record. A finding that breaks a rule below stops the build | R001, R012 |
| A | Plan snapshot in the channel-neutral context; tests that both channels receive the same snapshot | R002 |
| B | WhatsApp plan reply: next three items plus link, three languages, widened words | R003, R008, R010, R011 |
| C | WhatsApp approve with the tier rules, stale-version refusal, stop fence, idempotency and channel evidence | R004, R007, R008, R009 |
| D | Alert signal, gate-halt notice, honest window handling | R005, R009 |
| E | Deep links from WhatsApp into the workbench item | R006 |
| F | Synthetic seeding route, acceptance read route, WhatsApp driver, the switch journeys, runbook and plan updates | R012 to R015 |
| G | Governance updates in this contract's table, at the points named there | R016 |
| Test | Docker gates once at the end of all slices (not after each story), then the Demo run after a Founder-started deployment | all |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC196-R001 | The platform is the only holder of plan state. A plan read or decision made on one channel is visible on the other on its next read, with no channel-specific copy |
| WC196-R002 | The conversation context for both channels carries one bounded plan snapshot (profile readiness, next open items, last approved versions, customer edits since the agent last looked). The agent acts only on approved versions. The snapshot holds ids, titles, versions and short heads, never credentials or sensitive items |
| WC196-R003 | On WhatsApp the customer asks for the plan (PLAN, STATUS, NEXT, PENDING, and the equivalents in Hindi and Marathi) and gets the next three items with numbers, their state, and one link that opens the item on the web. With nothing pending the reply says so. With the platform unreadable the reply says so and gives the link, and never invents items |
| WC196-R004 | On WhatsApp `APPROVE <number>` approves a Tier 1 item (a content item) at once and a Tier 2 item (a month plan or campaign brief) only after the customer replies YES to the confirmation, using the existing approve with the version shown. The platform records the customer, the version, the time, the channel `WHATSAPP` and the provider message id as evidence |
| WC196-R005 | When the customer has plan items waiting, one ACTION_REQUIRED alert per relationship per UTC day reaches the portal and WhatsApp, outside quiet hours; outside the 24-hour window it uses the approved utility template, and if the template or thread rate is not available it stays in the portal and the record says why. Counts against the allowance as the class already does |
| WC196-R006 | When the profile gate refuses the agent's proposals, one plain message is posted once per UTC day into the shared conversation saying that the agent is waiting for the business profile and where to confirm it. A WhatsApp-only customer receives it inside the window, otherwise it is waiting in the conversation and the portal alert stays |
| WC196-R007 | A WhatsApp link opens the workbench at the named item after redeeming the one-time handoff; a link naming a legacy surface opens the legacy shell; expired, used or foreign links fail with a plain message and a way to ask for a new one |
| WC196-R008 | Item versions are checked: a decision on a version that has since changed is refused, the reply shows the new first lines and the new number, and nothing is approved. The same rule applies on the web |
| WC196-R009 | Honest limits: every refusal on WhatsApp (higher tier, closed window, gate, stopped relationship, stale version, unreadable platform) says what happened and what to do next; there is no silent drop. Emergency Stop and a stopped relationship stop approvals on both channels |
| WC196-R010 | Replies are text only, in the customer's language, at most 700 characters, with no agent name, no internal id and no sensitive item |
| WC196-R011 | The phone binding is checked on each message as today; a number not bound to the relationship gets no plan information; the guest and visitor flows are unchanged |
| WC196-R012 | Synthetic testing covers web and WhatsApp with these switch journeys (each one uses one synthetic tenant and run, ends cleaned up, and records evidence in the acceptance ledger): **J1** the customer locks the plan on the web, asks for the plan on WhatsApp, sees it, approves item 1 on WhatsApp, and the web shows it approved via WhatsApp; **J2** approves on WhatsApp, edits the page on the web as a new version, asks WhatsApp and sees the new draft; **J3** edits on the web, then approves the old version on WhatsApp and is refused honestly; **J4** profile incomplete: the agent's proposals are refused, the conversation shows the notice, WhatsApp STATUS says the profile is needed; **J5** asks to approve a contract or payment on WhatsApp and gets the secure link with no state change; **J6** Emergency Stop on the web, then approve on WhatsApp is refused; **J7** outside the 24-hour window the waiting-plan alert uses the template or is held honestly; **J8** the same webhook delivered twice approves once; **J9** a returning customer (not a new one) does J1 across two sign-ins and two days |
| WC196-R013 | A Demo-only seeding route, for synthetic subjects of a registered run only, writes the business profile labels and a small plan through the ingest path with an explicit synthetic origin. It is absent when acceptance mode is off, and a test proves it is absent in the Production and UAT profiles |
| WC196-R014 | The WhatsApp driver signs inbound deliveries with the environment's test secret, sends only from the registered sandbox number, never calls Meta, and reads the outbound text recorded for the synthetic tenant through an acceptance-only route; no real customer number or code is asked of the Founder |
| WC196-R015 | The runbook `demo-synthetic-customer.md`, the acceptance plan for the agent operation journey and the S28 spec describe and run the J1 to J9 journeys; the WC-195 synthetic follow-up (R019 returning customer) is satisfied by J9 |
| WC196-R016 | The governance updates in the table below are made, or routed to the office that owns them, with the Founder told which; no article of the Constitution is edited |
| WC196-R017 | Nothing else changes: Keycloak, Terraform, billing, hire flows, public pages, the registration and login screens, the WhatsApp guest and visitor flows and the provider transport have no diff, except the one new utility template which the Founder submits to Meta |

## Governance Updates (the "constitutional updates")

No article of the Constitution needs an amendment. C-023 (evidence), C-042 (phone identity), C-048 (no decision made for the customer), C-049 (honest limits) and C-063 (data minimisation) already cover this work. `constitution/CONSTITUTION.md` and `GENESIS.md` are immutable and are not touched. The updates are to records below them:

| # | Record | Update | Owner and route |
|---|---|---|---|
| G1 | ADR-052 | Addendum: plan (operation) state is part of the channel-neutral context; both channels read the same snapshot; the agent acts on approved versions only | Enterprise Architect office decides; the Founder routes it. Proposed wording is in the build pull request. ADRs are not written by this office without that authority |
| G2 | ADR-023 tier examples | Add: approve a content item = Tier 1; approve a month plan or campaign brief = Tier 2 (already listed as an example); lock a business profile, edit a long page, connect an account, contract and payment = Tier 4. No new tier and no change to MPIN rules | Enterprise Architect office; Founder routes |
| G3 | ADR-055 and ADR-056 | Addendum: the synthetic tenant lane gains a WhatsApp driver (signed inbound, sandbox recipient, recorded outbound read); the seeding route is acceptance-only and must be absent in UAT and Production | Enterprise Architect office; Founder routes |
| G4 | WC-174 | Status note in its record: R028 and M4 are carried by WC-196 | Platform IT Expert, in the build pull request |
| G5 | `architecture/reference/runbooks/demo-synthetic-customer.md`, the S28 spec and the slice-6 acceptance plan | Add the J1 to J9 journeys and the WhatsApp driver | Platform IT Expert, in the build pull request |
| G6 | `architecture/reference/agents/digital-marketing-agent.md` | Note that plan state is given to the agent as channel-neutral context and that the agent never approves for the customer | Platform IT Expert, in the build pull request |
| G7 | Meta utility template for "plan waiting" and the WhatsApp thread rate (`whatsapp_template_utility`) on Pricing | Submit and authorize. The proactive gate is closed today (see the S21 spec), so R005's template path stays blocked until this is done | **Founder** (account-owner-only actions) |
| G8 | `constitution/PROJECT_STATE.md`, `SPRINT-REGISTRY.md`, the delivery ledger | Refreshed by `scripts/run_platform_state_refresh.sh` before the final commit | Platform IT Expert |

## Authority And Scope

In scope when built: the Business Platform conversation context, the WhatsApp journey and its plan reply and approve command, the alert signal, the gate-halt notice, the handoff link, the acceptance seeding and read routes, the web page's handoff handling, the synthetic walk and acceptance specs, the runbook and the records in the table above.

Out of scope: a second conversation service, an agent-specific channel endpoint, editing long text on WhatsApp, locking the profile on WhatsApp, MPIN changes, new WhatsApp media types, voice on WhatsApp changes, billing, Keycloak and Terraform.

## Stop Conditions

- Slice 0 shows ADR-023 puts an item type in a higher tier than this contract assumes: that item stays web-only and the contract record is changed before building.
- A change would let the agent approve, lock or edit for the customer (C-048).
- A requirement would need a new table, migration, service or dependency: stop and ask the Founder.
- The seeding route can be reached when acceptance mode is off, or from a real customer's tenant: stop.
- A test would send to a real number or call Meta: stop; only the sandbox number and the recorded-outbound read are allowed.
- The provider template or thread rate is not authorized (G7): the R005 template path is delivered as "portal plus honest record" and reported as blocked, not simulated.

## Risks

| Risk | Handling |
|---|---|
| Approval by a short reply is mistaken or duplicated | Version named in the reply, Tier 2 needs YES, idempotent on the provider message id, J3 and J8 prove it |
| The agent context grows | Snapshot is bounded and carries heads only (R002); a size test is part of slice A |
| WhatsApp alerts feel like spam | One per relationship per UTC day, quiet hours kept, mutable class as the policy defines (R005) |
| Public wording runs ahead of the product until the build ships | The home page does not promise approving on WhatsApp; the Founder may change its wording while this is built. No change is made in this contract |
| The synthetic seeding route leaks into a real environment | Absent unless acceptance mode is on; a test proves it absent for UAT and Production (R013) |

## Evidence Plan

| Evidence | When |
|---|---|
| Business Platform unit and database tests for the snapshot, plan reply, approve, tiers, stale version, stop fence, duplicate delivery and alert (Docker, run once at the end) | Before the pull request |
| Web Jest tests for the handoff handling (Docker, once at the end) | Before the pull request |
| Pipeline and validation tests for the runbook, plan and ledger | Before the pull request |
| J1 to J9 on Demo with a synthetic customer, results recorded in the acceptance evidence ledger | After a Founder-started deployment |

## Founder Decisions Needed At The Build Gate

Only governance items; all technical choices above are made by this office.

| # | Item | Why it is yours |
|---|---|---|
| 1 | Say "go" for the build session (implementation gate) | The constitution requires it |
| 2 | Route G1 to G3 to the Enterprise Architect office, or tell me to propose their wording in the build pull request | ADRs are not written without that authority |
| 3 | Submit the Meta utility template and authorize the thread rate (G7) | Account-owner-only |

## Build Record (2026-12-03)

The Founder gave the build go in the same session and delegated every governance and industry-practice decision. The build kept to one pull request and ran Docker validation after all slices, not after each story.

### Slice 0 findings (read-only, written before building)

| Question | Finding | Effect |
|---|---|---|
| ADR-023 tier of each item type | Routine content approval is Tier 1; campaign brief approval ("monthly campaign") is Tier 2 with an explicit YES; contract, payment and Emergency Stop reversal are Tier 4 | A content item is Tier 1; every plan node is treated as Tier 2. No item type moved to a higher tier, so the matrix stands |
| Where a synthetic tenant's WhatsApp text is recorded | In the conversation store as messages with channel `WHATSAPP` and actor `SYSTEM` or `PROFESSIONAL`; delivery to a non-sandbox number is suppressed by `SyntheticDeliveryGate` after the row exists | The acceptance read route reads those rows |
| How the relationship page redeems a handoff | A handoff already carries a purpose and an optional 1 to 128 character context reference; the web consumes it once through `/handoffs/consume` | A plan link uses purpose `WEB_WORKBENCH` and context reference `plan` or `plan:<item id>`; anything else stays a legacy link |

### Decisions made in the build

| Topic | Decision |
|---|---|
| Item numbers | A number is the item's place among all plan nodes and content of the relationship, oldest first. Items are never deleted, so a number never moves |
| Naming the version | A decision always names the version: `APPROVE <number> V<version>`. Without it the reply shows the item and asks again. Tier 2 asks `YES <number> V<version>`, which is only accepted after the confirmation prompt; a bare YES approves nothing |
| Evidence without a new table | A WhatsApp decision is recorded in the item's version history as the participant, the channel `WHATSAPP` and the provider message id, and is shown to the web as `updatedChannel` |
| Stop fence | Approve now refuses a stopped relationship on the web as well as on WhatsApp (R009) |
| Alert | `PLAN_AWAITING_APPROVAL` is raised HIGH (ACTION_REQUIRED) once per relationship per UTC day when the agent leaves items waiting. WhatsApp consent, a received STOP and the 24-hour window are now read from the customer's WhatsApp contact for every operation alert. The proactive sender is still closed, so today the alert is portal plus the recorded reason (stop condition for G7) |
| Gate-halt notice | One plain message per UTC day is posted into the shared conversation when proposals are refused for the profile, and PLAN or STATUS on WhatsApp answers that the profile is needed |
| Plan state for the agent | The conversation context carries an `OPERATION_PLAN` source version and the context profile carries one bounded `OPERATION_PLAN_SNAPSHOT` item (profile readiness, up to five waiting items, up to five last approved, up to five customer edits; titles and short heads only) |
| Seeding and read routes | `operation-seed` and `whatsapp-outbound` under the acceptance run route, only for a tenant labelled for the named run and only where the environment is `local` or `demo`; both answer not-found otherwise |

### Known limits to read back

| Limit | Owner |
|---|---|
| R005 template path is blocked by G7 (template and thread rate); the alert is delivered as portal plus honest record | Founder |
| R006: the notice is in the shared conversation, and WhatsApp PLAN or STATUS says the profile is needed; a push of the notice to WhatsApp inside the window is not built because the outbound publish path accepts only replies to an inbound message | Platform IT Expert, later iteration if the Founder wants the push |
| R002: the snapshot is available through the conversation context and the context profile; the professional runtime is out of this contract's scope, so reading it there is a separate item | Platform IT Expert, later |
| R012, R015: J1 to J9 are written and run only on Demo after a Founder-started deployment; Demo is off at night, so none was run. The driver needs `ACCEPTANCE_WHATSAPP_CALLBACK_ORIGIN`, `ACCEPTANCE_WHATSAPP_WABA_ID` and `ACCEPTANCE_WHATSAPP_PHONE_NUMBER_ID` added to the acceptance secrets before the first run | Founder deploys, author reads back |
| R013: absence in UAT and Production is proved by a unit test of the environment rule and by the existing production refusal of the feature setting; a host-level test needs the database containers | Docker with database, at release qualification |
| Database-backed Business Platform tests need container access and did not run in this session's Docker runner; every other Business Platform test, the web tests, type checks, lint and the journey harness tests ran | Release qualification |

### Governance updates

| # | Done or routed |
|---|---|
| G1 | Routed to the Enterprise Architect office through the Founder. Proposed wording for ADR-052: "Operation (plan) state is part of the channel-neutral conversation context. Every channel and the agent read one bounded snapshot of it: profile readiness, items waiting for the customer, last approved versions and customer edits, as titles, versions and short heads only. The agent acts on approved versions only and never approves, locks or edits for the customer." |
| G2 | Routed to the Enterprise Architect office through the Founder. Proposed wording for ADR-023 examples: "Tier 1: approve a content item. Tier 2: approve a month plan or campaign brief, by an explicit YES that names the item and its version. Tier 4: lock a business profile, edit a long page, connect an account, contract and payment. No new tier; MPIN rules unchanged." |
| G3 | Routed to the Enterprise Architect office through the Founder. Proposed wording for ADR-055 and ADR-056: "The synthetic tenant lane has a WhatsApp driver: signed inbound from the registered sandbox number, never a call to Meta, and a read of the recorded outbound text. The seeding and read routes are acceptance-only, bound to a registered run, and absent in UAT and Production." |
| G4, G5 | Done in this pull request (WC-174 status note, the runbook WhatsApp lane, the S28 plan and spec) |
| G6 | Not made in `digital-marketing-agent.md`: that file is content-pinned by the frozen DMA v1.0.0 admission fixtures, so editing it breaks `tests/contract/test_agent_admission_schema.py` (found on the main run after the first merge). Routed to the next DMA version bump. The wording to add: "Plan state is given to the agent as channel-neutral context (ADR-052): a bounded snapshot of profile readiness, the next open items, the versions last approved and the customer's edits since the agent last looked, as ids, titles, versions and short heads only. The agent acts on approved versions only and never approves, locks or edits for the customer." The behavior itself is enforced in code (`OperationPlanRules`) and tested |
| G7 | Founder: submit the Meta utility template for "plan waiting" and authorize `whatsapp_template_utility` on Pricing |
| G8 | Refreshed by `scripts/run_platform_state_refresh.sh` before the final commit |

`constitution/CONSTITUTION.md` and `constitution/GENESIS.md` are unchanged. `ROADMAP.md` is unchanged; WC-196 is still not an item there.
