# WC-195 - Customer Workbench: Calendar, Text Pages And Guided Conversation (PLANNED)

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-195 |
| Office | Platform IT Expert (INST-010) |
| Initiative | IB-197 |
| Status | **PLANNED 2026-12-03 (documents and a static mock-up only).** The build is not authorized. The Founder authorizes it in the session that starts it |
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
| 7 Conversation | One thread per stage. Opening is three lines (Goal, Plan, Now) and one text action. Quick questions change with the open item. The send arrow is the only filled control |
| 8 Section row | A row on the top line of the text box with a menu icon and one label and count per section; a label opens its items and tools upward |
| 9 Panel settings | The panel can be folded and resized in width and height. Width is saved per customer. If the platform has no per-customer interface preference store, the build saves it in the browser and says so; adding a store is a separate decision |
| 10 Voice | A microphone and a language button (English, Hindi, Marathi) fill the text box for the customer to check and send. Which speech service is used is Founder decision Q3. Until it is decided the microphone is absent, not simulated |
| 11 Look | The type scale in the UX document, one accent colour, status shown with words and shapes, and the existing tokens |

## Slices (build order, each separately verifiable)

| Slice | Content | Requirements |
|---|---|---|
| A | The web shell on existing operation data: layout, status counts, Plan table, editor shell, stage rail, section row, handles, type scale, responsive and accessibility | R001 to R009, R017, R018 |
| B | Versioned text pages with Check and Approve & lock for themes, posts and goals, with evidence | R010 to R012 |
| C | Events with trust marks, region from induction, customer events | R013, R014 |
| D | Profile gate and the daily in-app alert | R015 |
| E | Voice in three languages | R016 |
| F | Close-out: Demo read-back with a synthetic returning customer, state refresh | R019, R020 |

If the Founder prefers smaller pull requests, each slice can become its own Work Contract (proposed WC-196 onward) with the requirements above moved without change. Only one pull request is open at a time.

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC195-R001 | At 1366x660, 1366x768 and 1920x1080 the desktop page does not scroll as a whole; the conversation panel and its text box are fully visible; the Plan table, editor and panel scroll only inside themselves |
| WC195-R002 | The status counts show Events, Themes, Posts and Performance from the same counts the owners hold, each a link to its section; none is computed on the page |
| WC195-R003 | The Plan table shows the month row and one row per week with Events, Theme, Goal and Status; a week opens as an accordion (one at a time) into a Mon to Sun strip with event chips and post markers; the header stays pinned; a cell opens its text page |
| WC195-R004 | The editor opens the agent's recommended next item on load, keeps its file name, state, Check and Approve & lock pinned, and scrolls only its text box; a locked page is read only until "Edit as new version" |
| WC195-R005 | A height handle between table and editor resizes them by drag and arrow keys, double-click resets, and it never hides either part completely |
| WC195-R006 | The conversation panel has a stage rail of three stages with the current one marked and later ones greyed with a reason until the profile is locked; a fold control; and a header naming the stage |
| WC195-R007 | Each stage has its own durable thread, kept when the customer moves between stages, and shared with WhatsApp under WC-174 R028 |
| WC195-R008 | The thread opens with Goal, Plan and Now in at most three short lines each, with a number in the goal, and one text action; on a repeat visit with nothing waiting it is one line; quick questions follow the open item |
| WC195-R009 | The section row sits on the top line of the text box with a menu icon and one label and count per section for the stage; a label opens its items and tools upward, closes on choosing an item, Escape or an outside click, and folds to the icon on a phone |
| WC195-R010 | Each page type has the grammar and checks of the UX document; Check returns errors, warnings and passes in plain words and calls no model |
| WC195-R011 | Approve & lock records a numbered version with who, when and the changed text as evidence; the agent reads only locked versions; editing a locked page creates the next draft and leaves the locked version in force |
| WC195-R012 | A page that fails Check cannot be locked; "Check and approve all my suggestions" locks only the passing pages, stops at the first failing one and opens it with its errors |
| WC195-R013 | Events show a trust mark of shape and word: verified (two sources agree), check this (one source), computed, mine; each has its source, last-checked time and a line on why it matters; religion and politics start off and always need approval |
| WC195-R014 | The customer can add an event from the editor, the section row or the conversation; it is marked mine, carries the same states as an agent event and is never changed by the agent |
| WC195-R015 | Until all six profile items are locked the agent produces no plan, draft or post, and a daily in-app alert links to the first open item; with them locked work starts from the locked versions |
| WC195-R016 | Voice input in English, Hindi and Marathi fills the text box and never sends; the microphone is absent where no speech service has been decided |
| WC195-R017 | Base text is 15px, labels 12px, regular weight except page and section titles and the selected item; the send arrow is the only filled control in the panel |
| WC195-R018 | Every control is keyboard operable, targets are 44px (rows 32 to 36px with the whole row as target), the handles are focusable separators, status is never colour only, and the page passes axe at 360, 768 and 1440 in light and dark |
| WC195-R019 | A synthetic returning customer (not a new one) signs in on Demo, sees their locked profile and plan, edits and locks a page, adds an event by voice-free chat and sees the new version in use |
| WC195-R020 | Nothing else changes: the login and registration screens, the public pages, the hire and billing flows, Keycloak and Terraform have no diff |

## Authority And Scope

In scope: `web/` customer workspace routes and components for an agent relationship, the operation components they replace, their tests; the Business Platform operation service for versions, Check results, the profile gate and the alert (slices B, D); the DMA contract only where it already declares events and themes. Out of scope: other agents' screens, the public site, billing, Keycloak and Terraform, new dependencies, speech services until Q3 is answered.

## Stop Conditions

- A change would put DMA-only code, endpoints or tables in the platform (WC-174 R033).
- Event reading would bypass the governed tool registry, or use a source type the Founder has not listed.
- The per-customer width would need a new store: stop and ask (Q4).
- A requirement would be met by a model reading or deciding for the customer without a locked version (C-048, C-063).
- The build would start before the Founder's explicit authorization.

## Open Questions For The Founder

| Id | Question |
|---|---|
| Q1 | Do you confirm that this experience replaces WC-174 R005, R027, R029 and R031 for the customer workspace, as in the table above? |
| Q2 | Which public source types may the agent read for events? Proposed first list: government holiday lists, official league calendars, the weather department, local news |
| Q3 | Which speech service should the microphone use for English, Hindi and Marathi? The platform has none today, and a service that sends audio to a third party needs your decision |
| Q4 | Should the saved panel width live in a per-customer preference store, or in the browser for now? |
| Q5 | Is the month goal both an outcome (40 new patients) and an activity (three posts a week), shown side by side? |
| Q6 | Should this be one pull request per slice (proposed WC-196 onward) or one contract with the slices in order? |

## Implementation Record

| Date | Item | Result |
|---|---|---|
| 2026-12-03 | Static mock-up | Four design rounds with the Founder (v1 to v4); v4 approved as "presentable and useful to start experimenting". Kept in `workbench-mockup-v4/`. Checked in Chromium at 660, 768 and 1080 pixels of height and at 390 pixels wide: no script errors, no whole-page scroll, the panel's text box always visible |
| 2026-12-03 | Contract opened | Written before any code. No product code is changed by this contract's pull request |
