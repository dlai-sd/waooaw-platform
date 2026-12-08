# WC-205 - Agent Workbench Repaint: Who Am I, Our Business With Account Connections, Goals, Performance, And A Name Of The Customer's Choice

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-205 |
| Office | Platform IT Expert (INST-010), Skill 16 (Next.js Conversational Experience Engineering) and Skill 4 (Code Implementation) |
| Status | **IMPLEMENTATION AUTHORIZED by the Founder in the current session (2026-12-08)**, limited to the stories in Authority And Scope. The wireframe in `architecture/reference/ux/workbench-poc/` is a design input only and is committed with this contract |
| Founder assignment | Current conversation, 2026-12-08: "yes please. write work contract with required constitutional ammendments. Follow all my instructiosn i gave you for creation and implementation of earlier new work contract." The wireframe was approved with "i am happy with this wireframe". The build was authorized with "i approve" |
| Roadmap note | Not an item of `ROADMAP.md` (Founder Resolution FR-006). It continues WC-200 to WC-204. `ROADMAP.md` is not edited. The Founder asked for it by name |
| Baseline | `origin/main` at `19f1186a` (merge of pull request #711, which carried WC-204) |
| Requirement ledger | [WC-205-requirements.yaml](./WC-205-requirements.yaml) |
| Design source | [workbench-poc/](../architecture/reference/ux/workbench-poc/index.html), the approved wireframe with sample data |
| Constitutional record | [customer-portal-workbench-amendment.md](../architecture/reference/ux/customer-portal-workbench-amendment.md) |
| Builds on | [WC-204](./WC-204-demo-walk-defects-and-landing-polish.md), [WC-203](./WC-203-portal-appearance-account-and-welcome.md), [WC-202](./WC-202-portal-layout-choices-and-guide.md), [WC-201](./WC-201-portal-layout-system.md), [WC-200](./WC-200-customer-portal-skins-and-palette.md), [WC-197](./WC-197-customer-portal-conversation-and-workbench-redesign.md) |
| Constitutional basis | C-001, C-023, C-026, C-042, C-049, C-059, C-063, C-065, C-071, C-076 |

## Why This Contract Exists

The application logic and its integrations are in place, and WC-200 to WC-204 painted the shell. The four pages a customer lives in with a hired professional (Who am I, Our Business, Set My Goals, Tune my performance) still read as dry field entry: a few lines of text on Who am I, a long list of social connection cards with no journey on Our Business, raw markdown on Set My Goals, and an almost empty Tune my performance. The Founder reviewed seven Demo screens, then shaped and approved a wireframe in a working session. This contract builds that wireframe into the real workbench, so a customer meets a professional who introduces itself, is named by the customer, explains how it works, is taught the business step by step, and shows each month's work for the customer's approval.

## Authority And Scope

In scope, in delivery order (the stories):

| Story | What it delivers |
|---|---|
| S1 | **A name of the customer's choice.** The customer names their professional as the first step of Who am I. The WAOOAW family name **WOW-DMA** is the default, with a few suggestions. The name is kept with the hire (a small table in the `business` schema with forced row security, a read and replace endpoint, a same-origin route) and shown in the workbench header, the greetings and the conversation. The profession ("Digital Marketing") always stays visible beside it. Naming is encouraged and skippable, and "Rename me" is always there |
| S2 | **One voice.** Every workbench text is the professional speaking as "I" to "you": warm, thankful and curious, like a new colleague, and always true. It claims nothing the platform does not do |
| S3 | **Who am I, in five slides** with one forward control (round arrows with progress dots, no second "Next"): Who I am (a three-step flow and one promise line), Induction (a lifecycle circle of seven stages whose state comes from real progress), Goals (what is in my plan beside a small circle: I propose, you approve, I work to achieve it), Tune my performance (my monthly rhythm as a quest map), and What I never do without your approval (promise cards, Emergency Stop explained, and how to reach me). The first-visit welcome has a close icon |
| S4 | **Our Business as a wizard:** a completeness header (ring, required and optional counts) and tabs on top with round-arrow navigation: Basics, Market, Money, Online, Connect accounts and Review. "Continue where you left off" and "Let me fill what I can" sit in the header |
| S5 | **Connect your accounts as a journey:** a three-step explanation (Authorise, Verify, I work) and one card per platform from the platform registry. A connected platform shows its brand colour; each card says what I can see and what I never do; a platform that is not available shows "Coming soon"; last-verified time, test connection and a confirmed disconnect are shown |
| S6 | **Set My Goals:** goal cards per skill, a week-by-week calendar view and the existing goal sheet moved behind an "Advanced view". No new write path |
| S7 | **Tune my performance:** a scorecard (how I am doing, changes I suggest, waiting for you) with friendly empty states, and **my monthly rhythm as a quest map**: eight checkpoints on a winding road, where **every stage output is reviewed and approved by the customer** and stamped before the next stage begins. A checkpoint is lit only when its approval really exists |
| S8 | **The conversation reacts:** a short confirmation, with a small animation, for events that really happened (an answer saved, a section completed, an account connected, a stage approved), even when the customer is not typing there, and a button that moves on to the next field or platform. Repeated failed replies fold into one calm line with Retry. A Celebrations switch and reduced motion turn the animation off |
| S9 | **An avatar for the Digital Marketing professional:** a head, neck and collar portrait cut from the existing family picture, used in the workbench and conversation |
| S10 | Every new or changed visible string in all eleven locales, right-to-left layout for Urdu, keyboard operation, visible focus, 44 px targets and contrast floors |
| S11 | The approved wireframe is kept in the repository as the design source. The synthetic customer walk is extended for the workbench and is run on Demo once, after deployment, as a Founder-started read-back |

Out of scope, each a stop condition if it appears necessary:

- Any change to routes, menu order, existing API paths and schemas, generated clients, or backend behaviour other than the single name store and endpoint in S1.
- Emergency Stop behaviour, placement, size and colour. It stays a small, quiet switch.
- A new dependency, framework or font. The platform icons are the existing icon set. Brand colours are values, not new images.
- Any stage approval record that does not exist today (see "Stage approvals today"). The map shows such a stage as "Coming up". Building the record is a separate contract.
- New platform connections. The platforms shown are the ones the registry supplies; "Coming soon" cards come from it too. The wireframe's WhatsApp Business and Google Business Profile cards are placeholders and are **not** shipped unless the registry lists them.
- Points, levels, streaks, badges and any invented figure (C-049).
- The "Play a sample month" control of the wireframe. It is a sketch aid and is never shipped.
- Fixing the cause of "Professional processing failed" replies. This contract only folds the repeats into one calm line. The cause is raised as its own defect.
- Founder-only and staff screens, and the My Agents list and its cards.
- Production deployment, Demo deployment, the Demo database update and merge. The Founder reviews and merges, and starts the deployment and the database update.

### Stage approvals today

The workbench already has pages for events, the month theme, week themes, posts and goals, each with its own approval path (WC-197). Implementation first reads which of the eight checkpoints have an approval record behind them today. A checkpoint with a record shows its real state. A checkpoint without one shows "Coming up" and never lights. The result is written into the pull request so the Founder sees which checkpoints are live and which wait for a later contract.

**Result of that check (recorded at implementation).** Four checkpoints have a record behind them today and are live: Study events (the events page), Master theme (the month theme page), Plan each post (the week theme pages) and Release gate (the post pages, locked by the customer). Review and tune is live only as "waiting", when the platform holds changes for the customer to decide. Three checkpoints have no approval record today and show "Coming up": Write the story, Create content and Post on schedule. A later contract adds their records.

### Assumptions the Founder may reverse

| # | Assumption | Why |
|---|---|---|
| A1 | Naming is encouraged and skippable, never required before a Hire or Trial can finish | The Founder wants an eager agent, not a blocker (WC-203 decision on gates) |
| A2 | A stage waits for the customer indefinitely, with no reminder | "Nothing goes out without your yes" |
| A3 | The workbench text names only the ways to reach the professional that exist today. The wireframe's "on your phone through WhatsApp" is a placeholder and is **not** shipped: the build says "You can talk to me any time in the conversation beside this page." The Founder may ask for the real channels to be named | C-049 honesty |
| A4 | "Let me fill what I can" puts a request in the conversation box for the customer to read and send. Nothing is drafted or saved for the customer by the button itself | Human Override (C-001) |

## Constitutional Changes Required

No Class 1 document changes. One amendment record, `customer-portal-workbench-amendment.md`. The Founder's merge is the ratification.

| # | Ratified rule | Change | Why it is safe |
|---|---|---|---|
| Q1 | Vocabulary Mandate (C-042); WC-202 M4: the guide is not a person | **The hired professional speaks as "I" and addresses the customer as "you" everywhere in the workbench, in a warm, thankful and curious tone.** The Guide stays a written helper with no invented history. Every statement about what the professional did, sees or will do is true of the platform | Persona wording only (C-049) |
| Q2 | Agent identity is its profession | **The customer may name their professional.** The default is the family name WOW-DMA. The name is plain text of 2 to 24 letters, numbers, spaces, full stops, apostrophes and hyphens, checked in the browser and on the server, shown escaped. The profession title stays visible beside the name, so a name never hides what the professional is | Cosmetic and bounded (C-063) |
| Q3 | Honesty about gamification (C-049) | **Gamification is allowed only as a picture of real events:** a stamp, a star, a short animation. No points, levels, streaks or invented figures. Animation is small, runs for at most two seconds, has a switch, respects reduced motion, never covers Emergency Stop, and plays no sound. A celebration may be posted to the conversation even when the customer is not typing there | Strengthens C-049 |
| Q4 | Human Override (C-001); WC-197 approvals | **Every stage output of the monthly rhythm is reviewed and approved by the customer before the next stage begins,** and the map only shows approvals that exist. The map never advances itself and never lights a stage without a record | Strengthens C-001 |
| Q5 | Constitutional Color Rules; WC-201 motion rule | **A connected platform may show its brand colour** as an accent and a logo tile. Connection state is also said in text and an icon, never by colour alone. Status colours stay out of reach of every skin. The 150 ms and 400 ms motion rule of the layout stylesheet is extended to a dedicated celebration and quest stylesheet, with a bound of two seconds | Decoration only |
| Q6 | WC-201 L5, WC-202 M5 (long pages) | **Who am I is five slides with one forward control** (round arrows with dots). A page never shows two "next" actions. A welcome can be closed | Presentation only |
| Q7 | Asset and Imagery Policy | **One derived crop** of the existing family picture is added for the Digital Marketing avatar. No new generated art | Same source picture |
| Q8 | Emergency Stop requirements | **Unchanged.** The explanation slide may show a small decorative switch that is hidden from assistive technology and cannot be operated. The real switch stays at the top right | Cannot be mistaken for the control |
| Q9 | Unchanged | Every WC-200 to WC-204 rule not named above | |

## Inputs

| Input | State |
|---|---|
| Approved wireframe with sample data, `architecture/reference/ux/workbench-poc/` (index, behaviour, styles, avatar crop) | Present, committed with this contract |
| The seven Demo screens the Founder supplied on 2026-12-08 and the observations agreed from them | In the session |
| Workbench code: `web/components/customer-workbench/` (CustomerWorkbench, ToolPanels, PanelChrome, PlanTable, EditorTabs, PageEditor), completeness parts (WC-201), `SocialAccountsSection`, the conversation dock | Present |
| Skin tokens and layout choices (WC-200 to WC-203), the celebration and reduced-motion cookies | Present |
| Backend pattern for a table with forced row security that the Demo update job can create (`99zzzzzzzz-wc203-01-person-appearance.sql`, `PortalAppearanceController`) | Present |
| Docker runners: TypeScript, .NET, Python | Present |

## Delivery Strategy (cost and time)

| Batch | Stories | Order |
|---|---|---|
| A. Name and shell | S1, S2, S9 (the one backend piece, the avatar and the voice, which every later page reads) | First |
| B. Who am I and conversation | S3, S8 (the five slides and the conversation share the celebration and quest parts) | Second |
| C. Our Business | S4, S5 (the wizard and the connection journey share the completeness header and tabs) | Third |
| D. Goals and performance | S6, S7 (both read the same plan pages and approvals) | Fourth |
| E. Strings, design source, walk | S10, S11 | Last |

| # | Decision | Saves |
|---|---|---|
| T1 | One branch, one pull request, one CI round | Queue slots and runner contention |
| T2 | **No per-story Docker runs.** One full gate after every story: Biome, `tsc`, `next lint`, Jest with coverage, `next build`, the .NET suite and CSharpier, the init-chain lint, the WC-123 manifest digest test, and the ledger check. A failure is repaired and one final full run follows | Repeated start-ups |
| T3 | The wireframe's styles and behaviour are ported once into token-only stylesheets and small components, reusing the existing completeness parts, `SocialAccountsSection` logic and skin tokens | New parts written twice |
| T4 | The pinned digest of the platform OpenAPI file in `work-contracts/WC-123-impact-manifest.yaml` is refreshed in the same pull request as the endpoint, and its test is part of the one gate (the lesson of the WC-203 merge) | A red main after merge |
| T5 | Strings written in one pass, reusing an existing key where one says it | Translation rework |
| T6 | The Demo database update file follows the update-job format of WC-203 and is started by the Founder, with the recipe already recorded | A failed update |
| T7 | The existing synthetic customer walk is extended, not rewritten | New test code |
| T8 | `prepare_pr_body.sh` and the PR precheck are not run by the author unless the push hook forces a binding, and then only after asking the Founder | Minutes of Docker per push |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC205-R001 | One row per hire in `business.relationship_expert_name`, owned by `bp_owner`, with forced row security by tenant, created idempotently by an update-job file that passes the init-chain lint. A default name is used when no row exists |
| WC205-R002 | `GET` and `PUT` of the expert name under the relationship routes validate 2 to 24 allowed characters on the server, refuse anything else and save nothing, answer with the default when unset, and are described in the platform OpenAPI document without changing any existing path or schema. The WC-123 manifest digest is refreshed and its test passes |
| WC205-R003 | A same-origin route and the naming step: the name is chosen as the first step of Who am I with the family default and suggestions, is skippable, can be changed with "Rename me", and is shown in the header, the greetings and the conversation with the profession title beside it. A failed save is silent and keeps the browser value |
| WC205-R004 | Every workbench text is the professional speaking as "I" to "you", warm and truthful. No text claims something the platform does not do. No remaining workbench text speaks of "the agent" or "your agent" in the third person |
| WC205-R005 | Who am I has five slides with one forward control (round arrows with progress dots and a position line, named for assistive technology). No page shows two "next" actions. The welcome panel has a close icon and, once closed, leaves a slim header with the name and "Rename me" |
| WC205-R006 | The Induction slide shows seven stages in a circle: Name me, Teach me, Connect accounts, Set my goals, Plan the month, Approve my work, Tune and improve. Each stage is done, current or coming up from real state, opens its real page, and says what the customer does and what the professional does. The first slide, Goals slide and promises slide are as approved in the wireframe, with the Emergency Stop explanation decorative and inoperable |
| WC205-R007 | Our Business shows a completeness header (ring, required and optional counts, "Continue where you left off", "Let me fill what I can") and tabs Basics, Market, Money, Online, Connect accounts and Review with round-arrow navigation. Every existing field stays editable with the same checks, and required items are still marked |
| WC205-R008 | Connect accounts shows the three-step journey and one card per platform from the registry: brand colour when connected, what I can see and what I never do, last-verified time, test connection, confirmed disconnect, "Coming soon" for platforms not available. Connection state is also said in text and an icon. The platform OpenAPI, the connect and disconnect calls and their checks are unchanged |
| WC205-R009 | Set My Goals shows goal cards per skill, a calendar view of the weeks and an "Advanced view" holding the existing goal sheet read only. No new write path is added; asking for a suggestion posts a message in the conversation |
| WC205-R010 | Tune my performance shows the scorecard with friendly empty states and the monthly quest map. Each checkpoint is lit and stamped only when its approval really exists, and a stage with no record today shows "Coming up". The map never advances itself and the sample-play control is absent. The pull request lists which checkpoints are live |
| WC205-R011 | The conversation posts a confirmation with a small animation for real events only, with a move-on button to the next field or platform, folds repeated failed replies into one calm line with Retry, has a Celebrations switch, plays no sound, runs at most two seconds, stops under reduced motion, and never covers Emergency Stop |
| WC205-R012 | A head, neck and collar avatar of the Digital Marketing professional, cut from the existing family picture, is used in the workbench and the conversation, in every skin and theme |
| WC205-R013 | Every new or changed visible string exists in all eleven locales, right-to-left layout holds for Urdu, controls keep accessible names, keyboard operation and visible focus, targets are at least 44 px, text contrast is at least 4.5:1, and no page scrolls sideways at 360 px |
| WC205-R014 | No existing endpoint, schema, route, menu order, dependency or font changed; Emergency Stop and the status colours are unchanged; the new stylesheets hold no hard-coded status colour |
| WC205-R015 | `customer-portal-workbench-amendment.md` records every amended rule in the Constitutional Changes table and changes no other ratified rule. The wireframe is committed as the design source |
| WC205-R016 | The full gate in T2 runs once after every story and passes at the head recorded in the pull request. Every commit carries a trace to this contract |
| WC205-R017 | Limits are stated plainly: the walk against the deployed build is a Founder-started Demo read-back; the database update is started by the Founder; stages without an approval record wait for a later contract; the ten non-English translations need native review; the cause of "Professional processing failed" is a separate defect |

## Definition Of Done

1. Every requirement has its test or named evidence in the ledger, and the ledger validates against this file's digest.
2. The single Docker gate in T2 passes at the recorded head.
3. Author review against the scope, the Constitutional Changes table and the stop conditions, every finding repaired.
4. The pull request uses the repository template, says what was not run and what was deferred, lists the live and waiting checkpoints, and is left for Founder review and merge. Nothing is merged or deployed by the author.

## Stop Conditions

- A change to Emergency Stop, a route, a menu, an existing API or the backend beyond the name store seems necessary.
- A checkpoint cannot be shown without inventing progress: it stays "Coming up".
- The workbench text cannot stay true to the platform (for example a channel that does not exist): the claim is removed and the Founder is told.
- A new dependency or font is needed.
- The Docker gate fails and the cause is outside this contract's files.
- The implementation would begin before the Founder authorizes it in a session.
