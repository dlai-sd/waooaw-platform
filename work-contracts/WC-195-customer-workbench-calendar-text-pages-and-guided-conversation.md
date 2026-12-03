# WC-195 - Customer Workbench: Calendar, Text Pages And Guided Conversation

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-195 |
| Office | Platform IT Expert (INST-010) |
| Initiative | IB-197 |
| Status | **IN BUILD (Founder authorized the whole contract as one slice in one pull request on 2026-12-03, with Docker testing run once at the end).** Founder answers to Q1 to Q6 are recorded below. The Demo read-back (R019) needs a Founder-started deployment |
| Founder assignment | Current conversation, 2026-12-03: brainstorm on the customer workspace of a hired or trial DMA agent, then "this is presentable and useful to start experimenting. please proceed" |
| Roadmap note | Not an item of `ROADMAP.md` (Founder Resolution FR-006). It refines the customer-facing part of WC-174 (Agent Operation, milestone AO-M1, GROOMED, not built). `ROADMAP.md` is not edited. Tell the Founder before the build starts if this should be listed there |
| Baseline | `origin/main` at `6b004959` (merge of PR #686) |
| Controlling documents | [customer-workbench-experience.md](../architecture/reference/ux/customer-workbench-experience.md) (the UX rules), [workbench-mockup-v4/](../architecture/reference/ux/workbench-mockup-v4/) (the approved static design), [WC-174](./WC-174-agent-operation-modes-calendar-and-dma-journey.md) (modes, calendar, DMA journey) |
| Requirement ledger | [WC-195-requirements.yaml](./WC-195-requirements.yaml) |
| Constitutional basis | C-001, C-002, C-042, C-048, C-059, C-063 |

## Why This Contract Exists

The workspace a customer sees after hiring or starting a trial of the Digital Marketing agent was cluttered: a tour banner, two rails, a blank calendar and two Start buttons. The Founder described what it should be instead. A calendar of the month is the working surface. Beside it, one conversation per stage leads with the business goal, shows a short plan and puts the next item in focus. Every thing the agent proposes is a short text page the customer can correct, check and lock. Only locked versions are used.

WC-174 already groomed the modes, the calendar and the DMA journey. This contract does not repeat that. It fixes the experience of the customer workspace, and names the platform pieces that experience needs and WC-174 does not yet say clearly: versioned text pages with Check and lock, a profile-approval gate with a daily alert, events with trust marks, and per-customer panel settings.

## Relation To WC-174

| WC-174 requirement | Effect of this contract (once the Founder confirms Q1) |
|---|---|
| R005 Calendar block | Becomes the Plan table with week strips (R003 here). The month grid is no longer the base screen |
| R027 workspace layout (MD9) | Replaced for the customer workspace by the layout in the UX document: status, plan table, editor, stage rail, one conversation |
| R028 conversation dock | Kept (same platform conversation, ADR-052, shared with WhatsApp). One thread per stage replaces one thread per workspace |
| R029 guided conversation | Opening becomes Goal, Plan, Now. "Do it for me, Let me do it, Explain" move out of the thread; the text link and the section row replace them |
| R031 readiness line | The "Now" line of the opening is the readiness line |
| R006, R011, R036 events and customer-owned work | Kept. R010 to R013 here add the trust marks and the text page form |
| R001 to R004, R007 to R026, R032 to R035 | Unchanged |

If the Founder does not confirm Q1, this contract stays a design reference and the build follows WC-174 as groomed.

## Design

| Decision | Choice |
|---|---|
| 1 Layout | Status counts, Plan table, Editor and a conversation panel with a stage rail, as drawn in the UX document and shown in the mock-up. No whole-page scroll on desktop; the editor's text box scrolls |
| 2 Items are text pages | Events, month and week themes, posts, goals and the six profile items each have a text page with a fixed small grammar. The page is the source the agent reads once it is locked |
| 3 Versions | Approve & lock freezes a numbered version with evidence (who, when, what changed). Editing a locked page starts the next draft. The agent uses the last locked version until the next one is locked. This extends WC-174 R017 from pieces of content to every page |
| 4 Check | Each page type has deterministic checks in plain words (errors, warnings, passes). Check never calls a model. Approval runs Check first |
| 5 Stage gate | Stage 2 and 3 work needs all six profile items locked. Without them the agent does no work and raises a daily in-app alert with a link to the first open item. In-app only for now (Founder, 2026-12-03) |
| 6 Events | The agent builds them on the fly from listed public source types through the governed tool registry, with a source, last-checked time and a trust mark. Region comes from the induction answers. The customer can add and mark their own events. No Founder dataset (WC-174 R006 and R011 stay the authority) |
| 7 Conversation | The one durable platform conversation (ADR-052). Each stage has its own opening (Goal, Plan, Now) and one text action; quick questions follow the open item. The send arrow is the only filled control |
| 8 Section row | A row on the top line of the text box with a menu icon and one label and count per section; a label opens its items and tools upward |
| 9 Panel settings | The panel can be folded and resized in width and height. Width is saved in the browser (exact pixels) and in the existing per-customer layout preference (`conversationWidthPercent`, 35 to 75), best effort |
| 10 Voice | The existing voice contribution (English, Hindi, Marathi; the customer checks the transcript before it is sent) stays in the panel unchanged |
| 11 Look | The type scale in the UX document, one accent colour, status shown with words and shapes, and the existing tokens |

## Founder Decisions (2026-12-03)

| Id | Founder answer | Effect on the build |
|---|---|---|
| Q1 | Yes: this experience replaces WC-174 R005, R027, R029 and R031 for the customer workspace | The new workbench replaces the old operation workspace on the relationship page |
| Q2 | Government holiday lists, official league calendars, the weather department and a short list of named news sites | Recorded as the source types; the event source list is data the agent already reads through the governed tool registry (WC-174 R011), so no new reader is built here |
| Q3 | Decide later; ship with no new microphone | **Correction found while building:** the platform already has a voice contribution (WC-062: English, Hindi and Marathi, recorded, transcribed, checked by the customer before sending) inside the conversation dock. The build reuses it unchanged instead of adding a second one; the Founder is told in the pull request |
| Q4 | Save the width in the browser for now | **Correction found while building:** a per-customer layout preference already exists (`conversationWidthPercent`, accepted range 35 to 75). The build saves to the browser (exact pixels) and to that existing store, best effort |
| Q5 | Both an outcome and an activity, side by side | Month theme page carries `Outcome:` and `Activity:` lines; each week page carries a `Goal:` line |
| Q6 | One pull request per slice, but the Founder then chose one pull request for the whole contract | All slices in this pull request; Docker testing once at the end |

## Strategic Plan: One Set Of Components

The Founder asked for a plan that combines items on tech stack and components. The rule: **reuse what the platform already has, build only the new experience on top.**

| Need | Platform component that already exists | What this contract does |
|---|---|---|
| Conversation, messages, composer, skill choice | `ConversationExperience` in the persistent dock (ADR-052: one durable conversation, shared with WhatsApp) | Extends it with slots and a workbench variant. No second conversation. Enter sends and Alt+Enter adds a line in the workbench variant only |
| Voice in English, Hindi, Marathi | `VoiceContribution` and the voice transcription service | Reused unchanged (it fills the draft for the customer to check) |
| Panel fold and resize | The dock's close control and drag separator | Extended: wider limit, double-click reset, width saved |
| Per-customer width | `WorkspaceLayoutPreferences` (identity service) | A small BFF route saves `conversationWidthPercent` |
| Events, themes, posts, versions, approval | The operation items API (`items`, `edit` with expected version, `approve`, `accept`, `hide`, `versions`) | A text page is a **client-side projection** of those items: a codec turns items into text and text edits back into the same API calls. No new item store |
| Profile, six items | Profile labels (grouped by `payload.group`) and platform answers | The six pages group them; Check and lock confirm them through the existing calls |
| Stages | The three declared modes (Induct, Goals, Operations) | Stage 1 to 3 are those modes; the rail is chrome around the dock |
| Plan table and counts | `frame`, `calendar`, `plan-tree` and `items` | One data hook merges them so every count comes from one place |
| Profile gate and daily alert | `ReadinessOf` Induct and the WC-171 alert path | Backend: no plan, draft or post proposals while the profile is incomplete, and one in-app alert per day with a link |

Consequences recorded here so they are not a surprise:
- **One conversation, not three.** ADR-052 requires a single durable conversation shared with WhatsApp. The Founder asked for one history per stage. Each stage therefore has its own opening (Goal, Plan, Now) and its own section row, while the messages stay in the one conversation. This deviates from R007 as first written; R007 is rewritten below and the Founder is asked to confirm.
- **Goals live in the theme pages.** `approve` exists only for plan nodes and content, so month and week goals are lines inside the month and week theme pages, and the Goals section shows a compiled `goals.md` that writes back to those pages.
- **Events are accepted, not approved.** The platform accepts or hides events; "lock" for `events.md` means accepting the listed events and hiding the removed ones.
- **No new tables, services or dependencies.** The only backend change is the profile gate and alert (R015).

## Slices (build order inside this one pull request)

| Slice | Content | Requirements |
|---|---|---|
| A | Web shell: layout, status counts, plan table, editor shell, stage rail, section row, handles, type scale | R001 to R009, R017, R018 |
| B | Text pages with Check and Approve & lock, over the items API | R010 to R012 |
| C | Events with trust marks, region from induction, customer events | R013, R014 |
| D | Profile gate and the daily in-app alert (backend) | R015 |
| E | Voice: the existing voice contribution inside the panel | R016 |
| F | Close-out: tests once at the end, state refresh; the Demo read-back follows a Founder-started deployment | R019, R020 |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC195-R001 | At 1366x660, 1366x768 and 1920x1080 the desktop page does not scroll as a whole; the conversation panel and its text box are fully visible; the Plan table, editor and panel scroll only inside themselves |
| WC195-R002 | The status counts show Events, Themes, Posts and Performance from the same counts the owners hold, each a link to its section; none is computed on the page |
| WC195-R003 | The Plan table shows the month row and one row per week with Events, Theme, Goal and Status; a week opens as an accordion (one at a time) into a Mon to Sun strip with event chips and post markers; the header stays pinned; a cell opens its text page |
| WC195-R004 | The editor opens the agent's recommended next item on load, keeps its file name, state, Check and Approve & lock pinned, and scrolls only its text box; a locked page is read only until "Edit as new version" |
| WC195-R005 | A height handle between table and editor resizes them by drag and arrow keys, double-click resets, and it never hides either part completely |
| WC195-R006 | The conversation panel has a stage rail of three stages with the current one marked and later ones greyed with a reason until the profile is locked; a fold control; and a header naming the stage |
| WC195-R007 | Each stage has its own opening (Goal, Plan, Now), section row and focus; the messages stay in the one durable platform conversation shared with WhatsApp (WC-174 R028, ADR-052), so moving between stages loses nothing. **Deviation from the Founder's "one history per stage":** see Strategic Plan, "One conversation, not three" |
| WC195-R008 | The panel opens with Goal, Plan and Now in at most three short lines each, with a number in the goal, and one text action (open or "Check and approve this item"), and a link to check and approve all passing suggestions; with everything approved the Now line says so. The quick questions that change with the open item are not built (see the UX document, section 8) |
| WC195-R009 | The section row sits on the top line of the text box with a menu icon and one label and count per section for the stage; a label opens its items and tools upward, closes on choosing an item, Escape or an outside click, and folds to the icon on a phone |
| WC195-R010 | Each page type has the grammar and checks of the UX document; Check returns errors, warnings and passes in plain words and calls no model |
| WC195-R011 | Approve & lock approves the exact version the customer is looking at (the existing `approve` with the version number, which the platform records as evidence with who and when); the agent reads only approved versions; editing a locked page creates the next draft and leaves the approved version in force. Events are accepted or hidden and profile items are confirmed through their existing calls |
| WC195-R012 | A page that fails Check cannot be locked; "Check and approve all my suggestions" locks only the passing pages, stops at the first failing one and opens it with its errors |
| WC195-R013 | Events show a trust mark of shape and word, derived in the web from the item's existing fields (origin, layer, source list, confidence): verified (two or more sources), check this (one source), computed (seasons), mine (customer-added); each has its source, last-checked time and a line on why it matters; religion and politics start off and always need approval |
| WC195-R014 | The customer can add an event from the editor, the section row or the conversation; it is marked mine, carries the same states as an agent event and is never changed by the agent |
| WC195-R015 | While the profile is incomplete (the platform's existing Induct readiness is not READY) the agent's proposals of plan nodes, content, slots, events, placeholders, goals and digests are refused with the existing gate code, customer-created items are never held back, and one in-app alert per relationship per UTC day tells the customer to approve the business profile and links to the first stage; with the profile complete work starts from the approved versions |
| WC195-R016 | The panel keeps the platform's voice contribution (English, Hindi, Marathi, with the customer checking the transcript before it is sent); no second microphone is added and nothing is sent by voice without the customer's step |
| WC195-R017 | Base text is 15px, labels 12px, regular weight except page and section titles and the selected item; the send arrow is the only filled control in the panel |
| WC195-R018 | Every control is keyboard operable, targets are 44px (rows 32 to 36px with the whole row as target), the handles are focusable separators, status is never colour only, and the page passes axe at 360, 768 and 1440 in light and dark |
| WC195-R019 | A synthetic returning customer (not a new one) signs in on Demo, sees their locked profile and plan, edits and locks a page, adds an event by voice-free chat and sees the new version in use |
| WC195-R020 | Nothing else changes: the login and registration screens, the public pages, the hire and billing flows, Keycloak and Terraform have no diff |

## Authority And Scope

In scope: `web/` customer workspace routes and components for an agent relationship, the conversation dock and its slots, the operation components they replace, the BFF route that saves the panel width, their tests; the Business Platform operation service for the profile gate and the alert (slice D); the DMA contract only where it already declares events and themes. Out of scope: other agents' screens, the public site, billing, Keycloak and Terraform, new dependencies, new tables, a second conversation or microphone.

## Stop Conditions

- A change would put DMA-only code, endpoints or tables in the platform (WC-174 R033).
- Event reading would bypass the governed tool registry, or use a source type the Founder has not listed.
- A requirement would need a new table, migration, service or dependency: stop and ask.
- A requirement would be met by a model reading or deciding for the customer without an approved version (C-048, C-063).

## Open For The Founder After The Build

| Id | Question |
|---|---|
| R1 | R007: ADR-052 keeps one conversation, so each stage has its own opening and section row but not its own message history. Confirm, or ask for a stage tag on messages as a separate contract |
| R2 | The old operation workspace components stay in the repository, unused, until the Demo read-back passes; then they can be deleted in a small contract |
| R3 | Narrower panel widths than 35 percent of the screen are saved in the browser only, because the per-customer store accepts 35 to 75 |
| R4 | R001 and R018 were measured in Chromium on the static mock-up and are covered on the built page by Jest and style tests only. The existing end-to-end fixtures serve no operation API, so a browser run of the built page waits for the Demo read-back (R019) |
| R5 | The daily alert links to the first stage (`?mode=INDUCT`), not to the first open item inside it; the opened workbench shows the first open item in the editor |

## Founder Decisions On The Open Points (2026-12-03)

| Id | Founder answer | Effect |
|---|---|---|
| R1 | One conversation for now; a stage tag on messages later, as its own small contract | R007 stands as built |
| Corrections | Accepted: the platform already had voice and a per-customer width preference | Nothing to change; the build reuses both |
| Quick questions, goals | Quick questions stay out; goals stay inside the theme pages | R008 stands as built; no new goal store |
| R4, R019 | Merge after review, then the Founder starts the Demo deployment; the browser check and the returning-customer read-back run on the live page | R001, R018 and R019 stay open until that read-back |

## Implementation Record

| Date | Item | Result |
|---|---|---|
| 2026-12-03 | Static mock-up | Four design rounds with the Founder (v1 to v4); v4 approved as "presentable and useful to start experimenting". Kept in `workbench-mockup-v4/`. Checked in Chromium at 660, 768 and 1080 pixels of height and at 390 pixels wide: no script errors, no whole-page scroll, the panel's text box always visible |
| 2026-12-03 | Contract opened | Written before any code (PR #687) |
| 2026-12-03 | Founder answers and authorization | Q1 to Q6 answered; the whole contract is one slice in one pull request; Docker testing once at the end |
| 2026-12-03 | Findings before building | The platform already has a persistent conversation dock with voice (WC-062), a per-customer width preference, versioned items with approval and a Profile readiness gate. The plan reuses them (Strategic Plan above). The earlier statements "the platform has no speech service" and "a per-customer store may not exist" in the first version of this contract were wrong and are corrected here |
| 2026-12-03 | Build (one pull request) | New `web/lib/workbench/` (page grammar and Check, model, actions), `web/components/customer-workbench/` (status counts, plan table, editor, splitter, stage rail, opening, section row), the dock's workbench variant (`PanelSlots`, rail, Enter to send, wider limit, double-click reset, saved width and its BFF route), two stylesheets, the profile gate and daily alert in the operation service, the alert link, and the relationship page now opens the customer workbench |
| 2026-12-03 | Docker validation, run once at the end | Web: biome format and lint clean, `tsc --noEmit` clean, `next lint` clean, Jest whole project 232 suites passed (2 skipped), 1915 tests passed, 4 skipped, line coverage 94.3 percent, production build passes. Business Platform: `AgentOperationServiceTests`, controller and alert tests 89 passed (the Postgres store tests need a Docker socket and were not run); `csharpier` formatted the three changed C# files. Before this run the first Jest pass found three failures (an assertion helper, the server-failure policy for a client library, a dock test that assumed a closed dock); each was fixed and the whole suite was run again |
| 2026-12-03 | Not yet proved | A browser run of the built page and the Demo read-back with a synthetic returning customer (R019); both need a Founder-started deployment (see R4 above) |
