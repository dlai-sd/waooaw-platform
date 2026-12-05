# WC-197 - Customer Portal, Conversation And Workbench Redesign

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-197 |
| Office | Platform IT Expert (INST-010) |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED.** Founder answers to Q1 to Q8 are recorded below (2026-12-05). Written from a code review and an industry review on 2026-12-05. No `web/` or `src/` file is changed by this contract |
| Founder assignment | Current conversation, 2026-12-05: "improve work bench" with fourteen defects and enhancement requests, and the instruction to analyse each, find the fix, and review modern startup platforms that use conversation and AI automation |
| Roadmap note | Not an item of `ROADMAP.md` (Founder Resolution FR-006). It refines the customer-facing part of WC-174 and replaces parts of WC-195 (see Relation To WC-195). `ROADMAP.md` is not edited. The Founder is told before the build starts if this should be listed there |
| Baseline | `origin/main` at `5a12fbd0` (merge of PR #697) |
| Requirement ledger | [WC-197-requirements.yaml](./WC-197-requirements.yaml) |
| Controlling documents | [customer-workbench-experience.md](../architecture/reference/ux/customer-workbench-experience.md), [WC-195](./WC-195-customer-workbench-calendar-text-pages-and-guided-conversation.md), [WC-174](./WC-174-agent-operation-modes-calendar-and-dma-journey.md), ADR-052 (one durable conversation) |
| Constitutional basis | C-001, C-002, C-042, C-048, C-059, C-063, C-023 |

## Why This Contract Exists

The Founder used the live customer portal and the DMA workbench and listed what feels wrong or missing. Most items are small and safe. Three are not: the chat reply defect (9) has a root cause in three services, the end date (5) needs a field the platform does not yet expose, and the four-tool workbench (13) changes the layout WC-195 built two days ago.

## Findings By Point

Each row is a finding from code review. "Root cause" means read in the code at the baseline; "Probable" means it must be reproduced by a failing test before the fix.

| # | Finding and root cause | Fix | Req |
|---|---|---|---|
| 1 | The portal guide dock (`PortalGuideExperience.tsx`) is a plain text box with a scope notice and no starting choices. The DMA visitor conversation has labelled choices (Interview, Hire, Callback, show value) held as content in `VisitorContent.cs`. No web component reuses that pattern. The Founder's exact reference screen is not in the repository | Add starter choices (Interview an agent, Get to know an agent, Get to know WAOOAW) to the guide dock, held as content, not code. Keep the guide's limit: it explains and navigates, it never acts as a professional | R001 |
| 2 | The signed-in top bar logo is `Brand compact`: image attributes 66, CSS height 30px (`globals.css` `.app-topbar .brand-link img`) inside a 44px bar (`--topbar-height`). The 256px source file stays sharp at 60px | Logo 60px high; `--topbar-height` rises to 72px. The side rail, page grid and the workbench height calculation all read that variable, so they follow. Check the 360px phone layout | R002 |
| 3 | A rail already exists (76px icons, expands, chevron toggle, saved in `localStorage` and the layout preference) but the toggle is a chevron, not three lines, and sits beside the logo | The rail is hidden fully by default (Q8). A three-line menu button under the logo opens it; a left arrow in the open rail hides it again and gives the whole width to the work area. The saved preference keeps the choice. Phones keep their bottom navigation | R003 |
| 4 | "Open conversation" is a `Link` with `prefetch={false}` to a server-rendered route. Navigation shows nothing until the page arrives, so it feels dead and invites repeat clicks | A small client link that uses Next's `useLinkStatus`: on first click the button disables, shows a spinner and "Opening...", and sets `aria-busy`. Add a route `loading.tsx` skeleton | R004 |
| 5 | `EmploymentRelationshipSummaryV1` has `trialStatus` and `commercialStateUntil`, but no trial end or service end date. The date lives with the billing owner (WBE trial status, billing period end), and the contract says clients must not derive expiry from local time | Add `endsAt` and `endsKind` (TRIAL or PERIOD) to the summary, filled by the billing owner's reconciled data; show "Trial ends 12 Dec 2026 - 7 days left" at the card's top right. Regenerate the client | R005 |
| 6 | The chat composer and the editor text box use a 3px solid blue focus outline (`globals.css`, `workbench.css`). A literal 50 percent transparent blue on white is about 2.2:1 and fails the WCAG 1.4.11 3:1 rule | Halve the visual weight with a thinner 2px ring and a softer blue token chosen to keep 3:1 on light and dark themes, plus a faint tint inside the box. A contrast test fails the build if it drops under 3:1. Founder confirms (Q4) | R006 |
| 7 | Events, Themes, Posts and Performance are four static counts (`PlanTable`, `wb-status`). They open a section; none has a list | Each becomes a menu button listing its items by name and state. With the profile not locked, the menu has one entry: "Complete onboarding" linking to Our Business. With nothing yet, it says what produces the first item | R007 |
| 8 | `weekStatus` in `lib/workbench/model.ts` takes only the theme and posts. With no theme it always answers "Waiting for theme", even after onboarding is complete | Pass the profile state in: not locked gives "Complete onboarding" (a link); locked with no theme gives "Agent preparing theme" while a proposal is pending, otherwise "Ask the agent for a theme" | R008 |
| 9 | **Root cause in three places.** (a) `trial_induction.render_reply` puts the Trial notice at the start of every reply. (b) `AdapterTrialInductionClient.induction_turn` sends only `operation` and `engagementMode`: the customer's message and the profile state never reach the agent. (c) With no state, `induction_turn` in the DMA adapter falls back to the packaged requirements, none confirmed, and asks the first mandatory open item by reference: always "your selected business outcomes". The three status chips shown under it ("Accepted by WAOOAW", "Professional response complete", "Evidence recorded") are `MessageStatus` | Send the customer's message and the current requirement states with the turn; record the answer; state the Trial notice once (a banner or the first reply only); keep the reply to the question and its acknowledgement | R009 |
| 10 | Probable: `ConversationService` computes the unread boundary as the first message after the read position, from any actor, including the customer's own message just sent. The web shows "Unread messages" above it and re-sets it on every poll. The read mark is sent only when a boundary exists | Count only agent and system messages; set the boundary once on load; mark read when the panel is visible; never show it above the customer's own message. Reproduce with a failing test first | R010 |
| 11 | `ConversationExperience.tsx` renders a bordered message with sender name and channel per message, date and channel separators, and three status chips. `conversation-separator`, `channel-separator` and `message-meta` draw the lines and labels | Chat-assistant style: customer message right-aligned in a tinted panel, agent message left with a lighter panel, no borders, no lines, no sender names. Day and channel changes become quiet text without rules. Delivery and evidence state stay recorded and are shown as one small icon with a text alternative; failure and "evidence pending" are always shown in words (Q5) | R011 |
| 12 | Cards and quick actions inside a message are bordered boxes (`Card`). | Suggested actions become floating labelled chips under the message with a link, a different background, no border | R012 |
| 13 | WC-195 built a stage rail inside the chat panel (Know, Goals, Run) and a section row. The Founder now wants four tools in the top bar | See "Four Tools" below | R013 to R017 |
| 14 | The editor holds one page at a time (`PageEditor`); there is no tab list, no close control, and an empty page shows only a hint | Tabs per open page with file name and close button, a changed-mark, a confirmation before closing unsaved text, and per-type sample text when a page is empty | R018 |

## Four Tools (point 13)

The four tools sit in the top bar between the logo and Emergency Stop. A tool opens its work area on the left. The conversation panel on the right is the same mounted panel for all four (ADR-052): switching tools loses no message and no draft.

| Tool | Left work area | Relation to old stage |
|---|---|---|
| Who am I | Panel 1: a five-step wizard, horizontal, a title on each step, arrows to move. Panel 2: the editor | New. Explains; collects nothing |
| Our Business | The business profile, collected in fine detail, with a button to check it is enough, then the assessments | Old stage 1 (Know) |
| Set My Goals | A goal sheet for the customer to approve | Old stage 2 (Goals) |
| Tune my performance | Measures on the left, tuning actions the customer approves | Old stage 3 (Run) |

Interpretation to confirm (Q1): the Founder wrote "panels on right" meaning the calendar and the text box below it. This contract reads them as the two panels of the left work area.

### Who am I: the wizard

| Step | Title | Content |
|---|---|---|
| 1 | Who I am | Five lines on the agent's lifecycle |
| 2 | Induction | How the agent learns the business and what it will ask (see Our Business) |
| 3 | Goals | How goals follow the package and the published skills, with what is not included |
| 4 | Tune my performance | How the owner directs the agent for better results |
| 5 | What I never do without your approval (Founder, Q2) | You stay in control: approvals before anything is posted or spent, the Trial limits and Emergency Stop |

The wizard text is declared by the agent (the employment interface manifest the agent already ships), not typed into the platform. A DMA-only sentence in platform code breaks WC-174 R033, so it is a stop condition.

### Our Business

Fine-grained capture, one question at a time through the conversation and also as profile pages: competition, financials, business location, prospective customers (location, demography), offering and price, domain and specialization, legal form (private limited, OPC, LLP) and PAN, and the digital presence: every social platform present or not, its link, posting frequency, ad budget and the website. The platform already holds a requirement list, a per-platform question (`ASK_PLATFORM`) and sensitive-item purpose explanation (D06); the contract extends the list and its grouping.

"Check I have enough": a deterministic check (no model) that names the missing mandatory items. If adequate, it runs the digital marketing maturity and business maturity assessments through the agent's maturity skill (`MARKET_RESEARCH_AND_MATURITY` exists in the DMA adapter), and shows both results for the customer to correct.

Founder decision (Q3): PAN and financials are collected and shown to the customer as given, not masked, because they are used for search. The purpose is still explained before they are asked (D06), they use the existing sensitive-item storage controls, and using them to search public registries stays behind the Founder's lawful-use decision already in the platform (`LAWFUL_BASIS_NOT_DECIDED`); until that decision is made they are stored but not searched.

### Set My Goals

WC-195 keeps goals as lines in the theme pages and a compiled `goals.md`. The Founder wants the agent's own goals, set from the package and the published skills, shown for approval: for example two posts a week on three platforms, images with text captions and audio, no video; and a list of what is **not** included (no ad boost, no campaign, no SEO).

Recommendation: the goal sheet becomes the first page of this tool. Its "Included" and "Not included" blocks are generated from the customer's package entitlements and the skills published for the agent, never typed. Package features are the Founder's run-time choice (roadmap decision, 2026-11-24), so nothing is hard-coded. Approving locks the sheet; theme and week pages follow from it. No new goal table (WC-195 stands).

Check before build: audio is a DMA skill only if the catalogue publishes it; the sheet states only published skills.

### Tune my performance

Left: the measures (reach and results against the baseline, approvals and edit rates). Right of them: tuning actions the agent proposes, each an approvable page (a new tag found, a demographic adjustment, an image style, a domain learning to adopt). Version one reads the existing result digest and the proposals interface; the real measures grow with WC-170 results. This is the last slice (Q6).

## Industry Review (modern conversational and AI-automation platforms)

Based on web sources read on 2026-12-05 (summaries only; page contents not fully opened). Evidence is thin on logo sizing and on sample text in empty editors; those are recommendations, not measured findings.

| Topic | Pattern found | Applied here |
|---|---|---|
| Chat style | Vercel AI Elements: user message in a right-aligned bubble, assistant message full width with no container; role styling replaces "User:/AI:" labels | R011 |
| Suggested actions | NN/G: clickable suggestion buttons, tied to context, not repeated once ignored | R012 |
| Onboarding | NN/G: card tutorials did not raise task success; HubSpot customer agent: test as contact, coach your agent; Intercom: train, test, deploy, analyze; vendor data (unverified): progress indicators help | R014, R015 |
| Collapsible nav | Material 3 navigation rail: 3 to 7 destinations, menu icon toggles collapsed and expanded, content reflows | R003 |
| Top tabs, persistent chat | Vercel v0-style builders: chat and work area side by side; W3C tabs pattern (roving tabindex, arrows) | R013 |
| Pending feedback | NN/G response-time limits; disable the button on submit and show a pending label; `aria-busy` | R004 |
| Editor tabs | W3C APG: Delete closes a tab and moves focus to the next | R018 |
| Focus ring | WCAG 2.4.13 (AAA) 2px perimeter and 3:1 change; 1.4.11 3:1 for interface boundaries | R006 |
| Empty state | NN/G: say what belongs here and link to the task that fills it | R007, R008 |
| Trial end | Shopify and others show a plain "ends in N days" on the item; avoid countdown pressure | R005 |
| Tuning | Intercom Optimize: flagged weak areas with fixes to approve; HubSpot thumbs and coaching; track approve, edit and reject rates | R017 |
| Plan approval | Claude Code plan mode, Lindy "ask for confirmation": nothing runs until approved; run exactly what was approved | R016 |

Sources: NN/G (chatbot design, prompt suggestions, mobile tutorials, empty states, response times), Vercel AI Elements and Academy, Material 3 navigation rail, W3C APG tabs, W3C WCAG 2.2 focus appearance, HubSpot customer agent, Intercom Fin, Linear design refresh, UI-Patterns trial countdown, The Good (trial urgency).

## Relation To WC-195

| WC-195 requirement | Effect (once the Founder confirms Q1) |
|---|---|
| R006 stage rail, R007 stage openings | The rail moves to the top bar as four tools. The three stages stay as the logic behind Our Business, Set My Goals and Tune my performance |
| R009 section row | Kept in the conversation text box |
| R001 to R005, R008, R010 to R020 | Unchanged except where a requirement here names them |

The static mock-up and the UX document are updated by this contract's build (R013).

## Strategic Plan: Reuse First

| Need | Existing piece | This contract |
|---|---|---|
| Messages, composer, voice | `ConversationExperience`, `VoiceContribution` | Restyled; no second conversation |
| Navigation state | `ProtectedAppShell` and the saved layout preference | New icons only |
| Items, versions, approval | Operation items API, text page projection (WC-195) | Reused for goal sheet, tuning actions |
| Trial and period dates | Billing owner (WBE trial status, period end) | One new read-only field |
| Agent text (wizard, starter choices) | Agent employment interface manifest, `VisitorContent` pattern | Declared by the agent |

No new table, service or dependency is expected. Exception to confirm: R005 changes the relationship summary contract (OpenAPI and generated client).

## Slices And Pull Requests

Founder decision (Q6): one pull request for the whole contract, built in the order below, with Docker validation run once at the end.

| Order | Content | Requirements |
|---|---|---|
| First | Chat fixes, logo, rail, button feedback, end date, focus, dropdowns, week status, editor tabs | R001 to R012, R018, R019 |
| Then | Top-bar tools, wizard, Our Business detail and maturity, goal sheet, tuning (version one) | R013 to R017, R019 |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC197-R001 | The guide dock offers starter choices (Interview an agent, Get to know an agent, Get to know WAOOAW) held as content, keeps its scope notice, and does not act as a professional |
| WC197-R002 | The signed-in top bar logo is 60px high (double); the bar height, rail offset and workbench height follow; nothing overlaps at 360, 768 and 1440 |
| WC197-R003 | The rail is hidden by default; a three-line button under the logo opens it and a left arrow hides it completely; the page reflows to use the freed width; the choice is saved as today |
| WC197-R004 | "Open conversation" disables on the first click, shows a spinner and "Opening...", sets `aria-busy`, and cannot start two navigations |
| WC197-R005 | The relationship summary carries the authoritative end date and its kind; the card shows it at the top right for Trial and hired agents; the client never computes it from local time |
| WC197-R006 | The chat composer and editor text box show a lighter selected ring (thinner, softer blue, faint tint) that stays at 3:1 contrast in light and dark, proven by a test |
| WC197-R007 | Events, Themes, Posts and Performance are menus listing items; without a locked profile each shows "Complete onboarding" linking to Our Business |
| WC197-R008 | Week status reflects profile state and agent activity: "Complete onboarding", "Agent preparing theme", "Ask the agent for a theme", then the existing states |
| WC197-R009 | A Trial reply answers the customer's message using the current profile state; the Trial notice appears once; the reply is never the same question again after an answer |
| WC197-R010 | "Unread messages" counts only agent and system messages, is set once on load, is cleared when read, and never appears above the customer's own message |
| WC197-R011 | Conversation messages have no borders, rules or sender names; customer right-aligned in a tinted panel; delivery and evidence state remain recorded and shown quietly, failures in words |
| WC197-R012 | Suggested actions appear as borderless chips with a link and their own background |
| WC197-R013 | Four tools (Who am I, Our Business, Set My Goals, Tune my performance) sit in the top bar between the logo and Emergency Stop, as an accessible tab list; the conversation panel stays mounted and unchanged across tools; phones scroll the tools horizontally |
| WC197-R014 | Who am I shows a five-step horizontal wizard with titles and arrows, its text declared by the agent, and the editor as the second panel |
| WC197-R015 | Our Business captures the listed dimensions one at a time, including each social platform's presence, link, frequency and ad budget; "Check I have enough" is deterministic; adequate profiles run the two maturity assessments; sensitive items follow D06 |
| WC197-R016 | Set My Goals shows an agent goal sheet generated from package entitlements and published skills with an Included and a Not included list, approved and locked as a version; nothing is hard-coded |
| WC197-R017 | Tune my performance shows measures and approvable tuning actions from existing digests and proposals |
| WC197-R018 | The editor keeps several open files as tabs with file name, close button and changed-mark, asks before closing unsaved text, and shows sample guidance text in an empty page |
| WC197-R019 | Every new control is keyboard operable with 44px targets, status is never colour only, and pages pass axe at 360, 768 and 1440 in light and dark |
| WC197-R020 | Nothing else changes: public pages, login, hire and billing flows, Keycloak and Terraform have no diff |

## Authority And Scope

In scope: `web/` shell, conversation, customer workbench and My Agents components and tests; the relationship summary contract and its billing-owned read for R005; the Professional Runtime Trial reply and the DMA adapter induction turn for R009; the unread boundary in the conversation service for R010; DMA declared content for R001 and R014 to R017. Out of scope: public pages, billing and pricing logic, Keycloak, Terraform, new tables, a second conversation, WhatsApp behaviour beyond the shared message state.

## Inputs

| Input | Status |
|---|---|
| Founder list of fourteen points | Given 2026-12-05 |
| WC-195 build and UX document | Merged |
| Founder reference for the DMA chat window (Q7) | Answered: the public visitor conversation |
| Founder answers Q1 to Q8 | Given 2026-12-05 (see Founder Decisions) |

## Founder Decisions (2026-12-05)

| Id | Founder answer | Effect |
|---|---|---|
| Q1 | Yes: with a top-bar item chosen, the chat stays on the right; the left area has the content panel on top (where the monthly calendar sits today) and the file editor below; the Know / Goals / Run buttons leave the chat | R013 as written |
| Q2 | Wizard step 5: what the agent will never do without your approval (you stay in control, Emergency Stop, Trial limits) | R014 as written |
| Q3 | Collect PAN and financials; no masking, because they are used for search | Recorded in Our Business; the lawful-use gate for registry search stays |
| Q4 | Author's decision from the Founder's inputs: a 2px ring in a softer blue at about half the visual weight of today's, held at 3:1 contrast in light and dark by a test; a literal 50 percent transparency is not used because it fails the contrast rule | R006 as written |
| Q5 | Author's decision: delivery and evidence chips become one quiet icon per message with a text alternative; failures, unsent messages and evidence pending are always shown in words | R011 as written |
| Q6 | One pull request | Slices section |
| Q7 | The public visitor conversation | R001: starter choices follow the visitor conversation's choices |
| Q8 | Hide the rail fully | R003 as written |

## Definition Of Done

Direct executable evidence per requirement in the ledger: Docker web gate (biome, tsc, next lint, Jest with coverage, production build), Business Platform and Professional Runtime unit tests for R005, R009 and R010, DMA adapter tests for R009, an axe run for R019, and a Demo read-back with a synthetic returning customer after a Founder-started deployment. Author review at the exact head commit, the state refresh, and handoff to the Founder for review and merge.

## Stop Conditions

- A change would put DMA-only text, endpoints or tables in the platform (WC-174 R033).
- Package inclusions or exclusions would be typed into code instead of read from entitlements.
- A requirement would need a new table, migration, service or dependency: stop and ask.
- A model would read or decide for the customer without an approved version (C-048, C-063).
- The selected ring cannot keep 3:1 contrast with the Founder's requested softness: stop and ask.
- Implementation starts before the Founder authorizes it in the current session.

## Implementation Record

Founder authorized the build on 2026-12-05 ("you are authorized for implementation") with one rule: Docker testing runs once, after every story is written, and never after each story. A runbook addition from the Founder the same day: run synthetic customer testing on Docker after the mandatory engineering Docker tests. The Founder then added the left-behind parts of point 13 to this pull request (story S7), asking for surgical precision because it changes an API.

| Story | Content | Requirements |
|---|---|---|
| S1 | Trial reply uses the customer's message and conversation progress, notice stated once; unread boundary counts only agent and system messages | R009, R010 |
| S2 | Borderless messages, quiet status icon, suggestion chips, softer 2px selected ring, guide starter choices | R001, R006, R010, R011, R012 |
| S3 | Logo 60px, navigation hidden until opened, four tools in the top bar | R002, R003, R013 |
| S4 | "Open conversation" pending state, end date at the card's top right | R004, R005 |
| S5 | Week status, status lists, editor tabs and sample text, wizard, Our Business, goal sheet, tuning panel | R006 to R008, R014 to R018 |
| S7 | Customer-added business lines (one allowed item kind), per-platform detail rows and Add boxes, goal approval, tuning decisions, honest chat wording | R009, R015 to R017 |

API changes, all additive: (1) the runtime start request gains an optional `inductionContext.answeredTurns` (runtime OpenAPI and schema); (2) the relationship summary gains `endsAt` and `endsKind` (Business Platform OpenAPI and generated client); (3) `POST items` accepts the kind `PROFILE_LABEL` for a customer, created unconfirmed. No table, migration, service or dependency was added; the DB already allows the kind.

Where the build differs from the contract as written, so the Founder is not surprised:

| Point | Built | Why |
|---|---|---|
| R003 | The three-line button is in the top bar beside the logo, not under it | The bar is 72px high and holds the 60px logo; a button under it would sit on the page |
| R005 | The end date is the Trial's recorded expiry; for a Hire it is shown only when billing reports the Hire as ending | The platform holds no other authoritative end date for a running Hire |
| R009 | The agent reads the customer's earlier-message count and asks the next open question. It does not claim to have noted the answer: it says to add it under Our Business | Saving a chat answer as a business fact needs the runtime to write to the Business Platform, a path that does not exist and is a separate decision |
| R014 | The introduction text is platform wording for every agent, not read from one agent's manifest | Keeps agent-specific text out of the platform (WC-174 R033); what a given agent does is in its goal sheet |
| R015 | A customer can add a business line through the existing create-item call (one more allowed kind); it starts unconfirmed and is approved on the profile page. Our Business has an Add box for every missing item, including each present platform's link, posting frequency and ad budget. PAN and financials are stored as typed and shown unmasked (Founder, Q3) | The agent's own induction question list is a closed, digest-pinned contract (17 requirements, set version 1.1.0, pinned by WC-116 and WC-174 tests); changing it is its own contract |
| R015 | After "Check I have enough" a "Run my digital marketing assessment" button scores the ten areas of the agent's maturity assessment from the customer's own business lines by fixed rules, shows the lines used as evidence, uses no AI and saves nothing. "Business maturity assessment · Coming soon" is a separate button that does nothing until the Founder defines it | No platform call can run the agent's skills on demand today, and the agent's skill only adds up scores it is given. The rules are in the web code, a recorded exception to WC-174 R033 approved by the Founder on 2026-12-05; they move into the agent's own operation when it can be called. Local Ollama is ruled out for cost (Founder), so model-assisted scoring waits for the Founder Models list of WC-198 |
| R016 | The goal sheet lists goals waiting for confirmation, each with "Approve goal: ..." that calls the existing goal decision; the sheet text is read-only | The platform approves goals per skill, not the sheet as one document |
| R017 | Tune my performance shows suggested changes (the agent's digests with goal changes) with Approve and Decline through the existing digest decision, plus results and drafts waiting | Suggested changes exist only when the agent has produced a digest from results |

The Founder Models registry and the customer model picker are WC-198, built in the same pull request.
