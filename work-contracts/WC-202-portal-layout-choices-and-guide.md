# WC-202 - Portal Layout Choices, Shared Edit Surface And Written Guide

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-202 |
| Office | Platform IT Expert (INST-010), Skill 16 (Next.js Conversational Experience Engineering) and Skill 4 (Code Implementation) |
| Status | **IMPLEMENTATION AUTHORIZED by the Founder in the current session (2026-12-08)**, limited to the stories in Authority And Scope. Stories listed under Deferred are not authorized here |
| Founder assignment | Current conversation, 2026-12-08: "do this with same set of instructions ... WC-202 comes next (dock placement, layout toggles, edit styles), then WC-203 (guide, after your decision) and WC-204 (wizard and saving choices to the account). Together they take the portal from painted to the full professional, self-explaining, engaging" |
| Roadmap note | Not an item of `ROADMAP.md` (Founder Resolution FR-006). It continues WC-200 and WC-201 and changes no backend behaviour. `ROADMAP.md` is not edited. The Founder asked for it by name |
| Baseline | Branch `ib/201/portal-layout-system` at `09905c1d` (pull request #707, awaiting Founder merge). This contract builds on its files |
| Requirement ledger | [WC-202-requirements.yaml](./WC-202-requirements.yaml) |
| Design source | The wireframe in [portal-layout-poc/](../architecture/reference/ux/portal-layout-poc/), approved by the Founder on 2026-12-08, and the note [customer-portal-skin-concept.md](../architecture/reference/ux/customer-portal-skin-concept.md) |
| Constitutional record | [customer-portal-layout-choices-amendment.md](../architecture/reference/ux/customer-portal-layout-choices-amendment.md) |
| Builds on | [WC-201](./WC-201-portal-layout-system.md) and [WC-200](./WC-200-customer-portal-skins-and-palette.md) |
| Constitutional basis | C-001, C-023, C-042, C-049, C-059, C-063, C-065, C-071, C-076 |

## Why This Contract Exists

WC-201 gave every signed-in person one look and one place to change it. The Founder then asked for the rest of the wireframe: where the conversation sits, how a record is edited, a guide that tells the story of each screen, and long pages that turn into steps. WC-201 named these as deferred stories D1 to D5 and planned them as three contracts (WC-202, WC-203, WC-204).

The plan is changed, once, to save cost. The web-only stories D1 to D4 share the same files (the shell, the look-and-feel panel, the cookies and the stylesheets), so they are **one contract and one pull request**. Saving the choices to the account (D5) is a backend, database and API change with its own risk and its own Demo database step, so it stays a separate contract, **WC-203**, which starts after this one is merged. The placeholder WC-204 is not needed: the step-by-step presentation is delivered here, and the first-visit onboarding wizard remains deferred.

## Authority And Scope

One principle governs everything below, unchanged from WC-201: **there is one kind of person.** Permissions decide which screens a person sees. How a screen is arranged is decided only by that person's own choices.

In scope (the stories):

| Story | What it delivers |
|---|---|
| S1 | **Four personal layout choices**, stored in cosmetic cookies and applied by the server on first paint and live on change: conversation dock (right or bottom), edit style (side panel, pop-up or below the list), who you hear from (agent and guide, agent only, guide only), and long pages (tabs or step by step). Defaults are right, side panel, agent and guide, tabs. They are a **Layout** group inside **My look and feel**, in the left menu and in Settings |
| S2 | **Dock placement and top-bar toggles.** The conversation opens on the right or as a bottom drawer. Two buttons in the top bar show or hide the conversation and move it between right and bottom. A bottom dock never covers Emergency Stop, the left menu or the phone bottom navigation. Guide only hides the conversation |
| S3 | **One shared edit surface.** One component presents a record's editor as a side panel, a pop-up or in place below the list, by the person's choice. It has the dialog name, focus, Escape and return-focus behaviour. It is adopted on the Our Business panel (customer) and on removing staff access (Founder, replacing a browser prompt) |
| S4 | **Written guide.** A short card per screen tells what the screen is for and what to do next. Cards are written text chosen by the route, with no model call and no cost. A card can be hidden, the next one shown, and all shown again. Agent only hides the cards |
| S5 | **Step by step** presentation of section tabs: one section at a time with Back and Next and a position line. Settings uses it when the person chooses it |
| S6 | Every new visible string in all eleven locales, with right-to-left layout for Urdu |
| S7 | The amendment record, the updated design note, and the wireframe kept as design reference |

Out of scope, each a stop condition if it appears necessary:

- Any change to routes, menu order, API calls, generated clients, backend services or the database.
- Emergency Stop behaviour, placement, size and colour.
- Any new dependency, framework, font or image.
- Public pages and sign-in pages.
- A model call for the guide, or any invented figure in a guide card.
- Production deployment, Demo deployment, provider activation and merge. The Founder reviews and merges.

### Deferred (not authorized here, planned below)

| Id | Item | Why it waits |
|---|---|---|
| D5 | Saving the appearance and layout choices to the account, so they follow the person across devices (staff accounts without a customer record included) | Needs a new settings field in the platform API, the database and generated clients. Its own contract, WC-203 |
| D4b | First-visit step-by-step onboarding wizard | Onboarding is conversational today. Needs the onboarding flow reshaped |
| D7 | Moving every remaining list and form screen onto the shared edit surface | Screen-by-screen adoption. Two screens are adopted here, one customer and one Founder, to prove the kit |
| D8 | Guide cards for every route, and a guide that answers questions with a model | The first needs content review. The second needs a cost and governance decision by the Founder |
| D6 | Native-speaker review of the ten non-English translations | A human step |

## Constitutional Changes Required

No Class 1 document changes. The rules live in the UX reference contracts, so the change is one amendment record in the style of WC-201's: `customer-portal-layout-choices-amendment.md`. The Founder's merge is the ratification.

| # | Ratified rule today | Change | Why it is safe |
|---|---|---|---|
| M1 | WC-201 L2: My look and feel holds skin, theme, palette, language, density and reduce motion | Adds a **Layout** group: dock, edit style, who you hear from, long pages. Cosmetic cookies only (`waooaw-dock`, `waooaw-edit`, `waooaw-voice`, `waooaw-sections`); parsing rejects unknown values | No personal data (C-063). The same four choices for every person |
| M2 | Responsive Composition and Emergency Stop requirements | **No layout choice may cover, move or hide Emergency Stop.** A bottom dock stops above the phone bottom navigation and the page keeps room beneath it | Strengthens the floor |
| M3 | WC-197 conversation dock: a right-hand panel | The dock may sit **on the right or at the bottom**. Width rules stay for the right. The bottom drawer has a fixed bounded height | The person chooses; the conversation content is unchanged |
| M4 | Honest Limitation (C-049) and the Vocabulary Mandate (C-042) | **The guide is written, not generated.** It is chosen by the route, shows no figure that is not on the screen, never blocks a task, can always be hidden, and never replaces the agent. It is named "Guide", never as a person with a made-up history | No model cost, no invented claim |
| M5 | WC-201 L5: long pages split into tabs or a select | Adds the **step by step** presentation. Position ("Step 2 of 5") says where the person is and never claims anything is complete. Completeness stays the job of the completeness parts (L4) | Honest by construction |
| M6 | Browser prompts for a reason or a confirmation | A record's editor and a reason form use the **shared edit surface**: named dialog, focus moved in, Escape closes, focus returns, pop-up style keeps focus inside | Accessibility improves on a browser prompt |
| M7 | Unchanged | Every WC-200 and WC-201 rule not named above: status colours, contrast floors, no cards in cards, imagery policy, completeness colours, density floors | |

## Inputs

| Input | State |
|---|---|
| Wireframe `architecture/reference/ux/portal-layout-poc/` | Reviewed and approved by the Founder, 2026-12-08 |
| `web/` at `09905c1d`, Docker TypeScript runner and Docker Python runner images | Present; no secret, provider or environment authority is needed |
| The existing portal guide conversation (`PortalGuideExperience`) | Unchanged. The written guide is a separate, lighter surface; it does not call it |
| Generated API clients | Not touched |

## Delivery Strategy (cost and time)

The stories are combined into three batches by the files they share, so each file is opened once, and the Docker gate runs **once, after every story is implemented**, not after each story.

| Batch | Stories | Shared files | Order |
|---|---|---|---|
| A. Layout foundation | S1, S2 | `web/lib/skin.ts`, `web/lib/skin-server.ts`, `AppShell`, `ProtectedAppShell`, `SkinControls`, `PersistentConversationDock`, `layout-parts.css` | First, because the parts below read the choices |
| B. Shared parts and adoption | S3, S4, S5 | `web/components/system/`, the Our Business panel, the staff access screen, `SectionTabs`, the Settings page, `layout-parts.css` | Second |
| C. Words and records | S6, S7 | `web/lib/i18n.ts`, the amendment, the design note | Written in the same pass as the code that needs them |

| # | Decision | Saves |
|---|---|---|
| T1 | One branch, one pull request, one CI round, and the web-only stories D1 to D4 merged into one contract instead of three | Two contracts, two reviews and two CI rounds |
| T2 | **No per-story Docker runs.** Write the code and its tests for all stories, then run one full gate: Biome, `tsc`, `next lint`, Jest with coverage, `next build`, the ledger check. A failure is repaired, the affected suites run, and one final full run follows | Repeated container start-up and full-suite runs |
| T3 | The four choices are **cookies read on the server**, so every attribute is right on first paint and no new API or storage is built | A backend change and a flash of the wrong layout |
| T4 | **CSS decides the presentation** of the dock and of the edit surface from one attribute on the shell. The markup is the same in every style, so switching is live and needs no re-render of the screen | Three components and their tests |
| T5 | The guide is **written text keyed by route**, not a model call | Model cost, latency and a governance review |
| T6 | Reuse the WC-201 token layer, the look-and-feel panel and the shared CSS test parser. No new styling per skin | Per-skin work |
| T7 | All eleven locales written in one pass, reusing an existing key wherever one already says it | Translation rework |
| T8 | No Demo deployment in the author loop; the real-portal visual read-back stays a Founder-started Demo run | A deployment cycle |

### Follow-on plan

| Next contract | Stories | Why |
|---|---|---|
| WC-203 | D5 | One platform setting carries every appearance and layout choice made by WC-200 to WC-202. A backend, database and API change with its own Demo database step. Starts after this pull request and #707 are merged, so it is never stacked |
| WC-204 | D4b, D7, D8 | Onboarding wizard, further screens on the edit surface, more guide cards. Only after the Demo read-back shows what people actually need |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC202-R001 | Four personal layout choices exist: dock (right or bottom), edit style (panel, modal or inline), voice (both, agent or guide) and sections (tabs or steps). Each is a cosmetic cookie, read on the server and applied as an attribute of the signed-in shell on first paint, changed live without a reload, and parsed so that an unknown value falls back to the default. Defaults are right, panel, both and tabs. Every signed-in person, Founder included, has the same four |
| WC202-R002 | The Layout group appears in My look and feel in the left menu and in the Settings section. Each choice is a labelled group of buttons with `aria-pressed`. A choice made in either place updates the other without a reload |
| WC202-R003 | The conversation opens on the right or as a bottom drawer by the person's choice. The page keeps room so no content is hidden beneath the drawer. The drawer never covers Emergency Stop, the left menu or the phone bottom navigation. Two top-bar buttons show or hide the conversation and move it between right and bottom, with accessible names and state. Guide only hides the conversation and its buttons |
| WC202-R004 | One shared edit surface presents an editor as a side panel, a pop-up or in place, by the person's choice, with the same markup in each. It is a named dialog, moves focus in, closes on Escape, returns focus to what opened it, and in pop-up style keeps focus inside |
| WC202-R005 | The edit surface is adopted on the Our Business panel (changing a given line) and on removing a staff role (the reason form replaces a browser prompt), with the earlier behaviour and request unchanged |
| WC202-R006 | The written guide shows one card for the screens that have one, chosen by the route. It makes no model call and no request, shows no figure, can be hidden, advanced and restored, and is absent when the person chose agent only. The conversation and its buttons are absent when the person chose guide only |
| WC202-R007 | Section tabs offer a step by step presentation: one section visible at a time, Back and Next, a "Step n of m" line, every section kept mounted, and no sideways scrolling. Settings follows the person's choice |
| WC202-R008 | Honesty and scope: no endpoint, schema, backend, dependency, font or image change; Emergency Stop and the menus are unchanged; the new cookies are cosmetic only; no status colour is touched |
| WC202-R009 | Every new visible string exists in all eleven locales, right-to-left layout holds for Urdu, and the new controls have accessible names, keyboard operation, visible focus and state |
| WC202-R010 | `customer-portal-layout-choices-amendment.md` records every amended rule in the Constitutional Changes table and changes no other ratified rule |
| WC202-R011 | The full web gate runs once after every story is implemented and passes at the head recorded in the pull request: Biome, `tsc`, `next lint`, Jest with at least 90 percent line coverage, `next build`, and the ledger check. Every commit carries a trace to this contract |
| WC202-R012 | Limits are stated plainly: no real-portal screenshots, axe or 360px read-back; the ten non-English translations need native review; saving the choices to the account, the first-visit wizard, the remaining screens on the edit surface and a model-answering guide are not delivered and their plan is recorded |

## Definition Of Done

1. Every requirement has its test or named evidence in the ledger, and the ledger validates against this file's digest in the Docker Python runner.
2. The single Docker gate in T2 passes at the recorded head.
3. Author review is done against the scope, the Constitutional Changes table and the stop conditions, with every finding repaired and the affected checks repeated.
4. The pull request uses the repository template, names the constitutional changes, states what was not run and what was deferred, and is left for Founder review and merge. Nothing is merged, deployed or activated by the author.

## Stop Conditions

Stop and tell the Founder if any of these appears:

- A change is needed to a status colour, Emergency Stop, a route, a menu, an API or a backend file.
- A bottom dock cannot keep Emergency Stop, the left menu and the phone bottom navigation uncovered without changing the shell architecture.
- A new dependency, font or image is needed.
- Saving the choices to the account is wanted in this pull request (D5 is WC-203).
- The guide needs a model call or a figure that is not on the screen.
- A public or sign-in page changes appearance.
- The Docker gate fails and the cause is outside this contract's files.
