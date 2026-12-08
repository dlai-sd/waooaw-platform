# WC-201 - Portal Layout System: One Look For Every Signed-In Person

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-201 |
| Office | Platform IT Expert (INST-010), Skill 16 (Next.js Conversational Experience Engineering) and Skill 4 (Code Implementation) |
| Status | **IMPLEMENTATION AUTHORIZED by the Founder in the current session (2026-12-08)**, limited to the stories in Authority And Scope. Stories listed under Deferred are not authorized here |
| Founder assignment | Current conversation, 2026-12-08: "good to go. Write a work contract with required constitutional upgrade. Put a strategic plan in place to combine stories together to achieve time and cost optimization. Complete docker testing when all stories are implemented. In other words don't do docker testing after completion of individual stories which adds overhead." Design decisions the Founder gave: one look for every signed-in person, the Founder included ("each logged in person is customer"); "My look and feel" as one place at the bottom of the left menu; layout and density follow the person, not the role; completeness shown as required and optional; long pages split into tabs or steps; hide the whole menu |
| Roadmap note | Not an item of `ROADMAP.md` (Founder Resolution FR-006). It continues WC-200 and changes no behaviour. `ROADMAP.md` is not edited. The Founder was told in one sentence that this is a deviation and asked for it by name |
| Baseline | `origin/main` at `d80c43c2` (merge of PR #706, which carried WC-200) |
| Requirement ledger | [WC-201-requirements.yaml](./WC-201-requirements.yaml) |
| Design source | The wireframe in [portal-layout-poc/](../architecture/reference/ux/portal-layout-poc/) and the note [customer-portal-skin-concept.md](../architecture/reference/ux/customer-portal-skin-concept.md) |
| Constitutional record | [customer-portal-layout-amendment.md](../architecture/reference/ux/customer-portal-layout-amendment.md) |
| Builds on | [WC-200](./WC-200-customer-portal-skins-and-palette.md) and its amendment [customer-portal-skin-amendment.md](../architecture/reference/ux/customer-portal-skin-amendment.md) |
| Constitutional basis | C-001, C-023, C-042, C-049, C-059, C-063, C-065, C-071, C-076 |

## Why This Contract Exists

WC-200 gave the customer portal three skins and a palette. The Founder then reviewed a wireframe of the next step: the same look on every signed-in screen, one personal place for look and layout choices, a shared way to show what is complete and what is pending, and long pages that split into sections instead of scrolling. This contract turns the parts of that wireframe the real portal can support today into code, and records the rule changes they need.

## Authority And Scope

One principle governs everything below: **there is one kind of person.** A Founder or staff member is a person who has more screens. Permissions decide which screens a person sees. How a screen looks is decided only by that person's own choices.

In scope (the stories):

| Story | What it delivers |
|---|---|
| S1 | The skin and the palette apply to every signed-in shell, the Founder shell included. Public and sign-in pages are unchanged |
| S2 | **My look and feel**: one entry at the bottom of the left menu opens one panel for skin, theme, accent palette and feel, language, density and reduce motion. The same panel is a section of Settings. The top-bar quick switch is removed. A theme change re-computes readable accent colours without a reload |
| S3 | **Density**: Comfortable or Compact, a personal choice. A screen may suggest a density; the person's own choice always wins. Touch devices keep Comfortable |
| S4 | A personal **reduce motion** choice, in addition to the saved workspace setting and the operating-system setting |
| S5 | **Completeness parts**: a ring, a count line (done of total, required and optional apart, waiting for you) and a row state, fed only by real data. Adopted on the Our Business panel (real `required` and `given` rows) and on the Founder publish checklist (real steps) |
| S6 | **Section tabs** (top or left, by available width; a select on narrow screens), with state kept between tabs. Adopted on Settings, which is the longest page today |
| S7 | Every new visible string in all eleven locales, with right-to-left layout for Urdu |
| S8 | The amendment record, the updated two-page design note, and the wireframe kept as design reference |

Out of scope, each a stop condition if it appears necessary:

- Any change to routes, menu order, copy outside the new strings, API calls, generated clients, backend services or the database.
- Emergency Stop behaviour, placement, size and colour.
- Any new dependency, framework, font or image.
- Public pages and sign-in pages.
- Production deployment, Demo deployment, provider activation and merge. The Founder reviews and merges.

### Deferred (not authorized here, planned below)

| Id | Item | Why it waits |
|---|---|---|
| D1 | Guide persona with Agent, Guide and Both modes | Needs a Founder decision on written cards versus model answers and its cost; the Founder is still weighing it |
| D2 | Conversation dock placement (right or bottom) and top-bar layout toggles | Needs a rework of the shell grid and the dock; one change set with D3 |
| D3 | Edit style (side panel, pop-up, below the list) and the master-detail kit, including Founder admin screens | Needs a shared edit surface and screen-by-screen adoption; one change set with D2 |
| D4 | First-visit step-by-step wizard | Depends on reshaping onboarding, which is conversational today |
| D5 | Saving the appearance choices to the account, so they follow the person across devices (staff accounts without a customer record included) | Needs a new settings field in the platform API and its own contract |
| D6 | Native-speaker review of the ten non-English translations | A human step |

## Constitutional Changes Required

No Class 1 document changes. The rules live in the UX reference contracts, so the change is one amendment record in the style of WC-200's: `customer-portal-layout-amendment.md`. The Founder's merge is the ratification.

| # | Ratified rule today | Change | Why it is safe |
|---|---|---|---|
| L1 | WC-200 amendment, Scope: the signed-in **customer** shell only | The skin and palette apply to **every signed-in shell**. Public and sign-in pages stay out. One person, one portal | Staff screens gain no new power. Emergency Stop and the status colours stay fixed for everyone |
| L2 | Preferences are cookies set in the header | One place, **My look and feel**, at the bottom of the left menu, and the same panel in Settings. Cosmetic cookies only (`waooaw-density`, `waooaw-motion` join the existing ones) | No personal data (C-063) |
| L3 | Spacing and Density: 4px scale, 16px control padding, 44px touch targets | **Compact density** is allowed. It reduces whitespace around rows and lists only. Controls keep a 32px minimum on fine pointers and 44px on touch devices, which always use Comfortable | Compact never shrinks a target below the floor on touch |
| L4 | Constitutional Color Rules: evidence green only after authoritative confirmation | **Completeness never uses evidence green.** Done uses the accent. A draft waiting for the person uses pending orange. To do is neutral. Red is never used. Counts come from the platform's data, and an item the person has not confirmed is never counted done. Never colour alone: words and numbers always appear | A progress ring cannot imply a confirmation the platform has not made (C-023, C-049) |
| L5 | Responsive Composition | **No screen scrolls sideways.** Wide tables fold low-priority columns under the item name. Long pages split into section tabs (top or left by available width) or a select on narrow screens. Tabs follow the ARIA tab pattern and keep their content between switches | Layout only |
| L6 | Motion: 150, 250 and 400 ms, plus the one live pulse (WC-200 A4) | **Unchanged.** The personal reduce-motion choice is one more way to switch motion off | Strengthens the floor |
| L7 | Unchanged | Every WC-200 rule not named above: A2 status colours, A5 contrast floors, A6 no cards in cards, imagery policy | |

Honesty about gamification (C-049) is unchanged: no points, levels or invented figures. Every count and state is taken from real data.

## Inputs

| Input | State |
|---|---|
| Wireframe `architecture/reference/ux/portal-layout-poc/` | Reviewed and approved by the Founder, 2026-12-08 |
| `web/` on `origin/main` at `d80c43c2`, Docker TypeScript runner and Docker Python runner images | Present; no secret, provider or environment authority is needed |
| Real data used by S5: `BusinessRow.required` and `.given` in the Our Business panel; the publish steps from `publishChecklist` | Present in the code; no API change |
| Generated API clients | Not touched |

## Delivery Strategy (cost and time)

The stories are combined into three batches by the files they share, so each file is opened once, and the Docker gate runs **once, after every story is implemented**, not after each story.

| Batch | Stories | Shared files | Order |
|---|---|---|---|
| A. Appearance foundation | S1, S2, S3, S4 | `web/lib/skin.ts`, `web/lib/skin-server.ts`, `web/app/skins.css`, `AppShell`, `ProtectedAppShell`, the application and Founder layouts, `SkinControls` | First, because the parts below read its tokens |
| B. Shared parts and adoption | S5, S6 | `web/components/system/`, `web/app/layout-parts.css`, the Our Business panel, the publish checklist, the Settings page | Second |
| C. Words and records | S7, S8 | `web/lib/i18n.ts`, the amendment, the design note | Written in the same pass as the code that needs them |

| # | Decision | Saves |
|---|---|---|
| T1 | One branch, one pull request, one CI round. The rule on stacked pull requests is respected: PR #706 is already merged | A second queue slot and runner contention |
| T2 | **No per-story Docker runs.** Write the code and its tests for all stories, then run one full gate: Biome, `tsc`, `next lint`, Jest with coverage, `next build`, the ledger check. A failure is repaired and the affected suites plus one final full run follow | Repeated image starts and full runs |
| T3 | Reuse the WC-200 token layer: the new parts read `--skin-*` and existing variables only, so skins and palettes restyle them with no extra work | New styling per skin |
| T4 | One look-and-feel component with two hosts (the left-menu panel and the Settings section) | A second component and its tests |
| T5 | One parts stylesheet and one shared CSS test parser covering both stylesheets | Duplicate contract tests |
| T6 | All eleven locales written in one pass, with the keys reused wherever an existing key already says it | Translation rework |
| T7 | No Demo deployment in the author loop; the real-portal visual read-back stays a Founder-started Demo run | A deployment cycle |

### Follow-on plan for the deferred stories (so later work is also combined)

| Next contract | Stories | Why together |
|---|---|---|
| WC-202 | D2 + D3 | Both reshape the shell frame, the dock and a shared edit surface; the master-detail kit lands once and is adopted screen by screen |
| WC-203 | D1 | Only after the Founder decides on written cards or model answers |
| WC-204 | D5, then D4 | One platform setting carries every appearance and layout choice made by WC-200 to WC-202; the wizard follows once onboarding is reshaped |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC201-R001 | The skin and the palette apply to the customer shell and the Founder shell alike. Public and sign-in shells never carry a skin. The mark is the single `data-skin` attribute on the shell, and every skin rule is scoped by it |
| WC201-R002 | One **My look and feel** entry at the bottom of the left menu opens one panel with skin, theme, accent palette and feel, language, density and reduce motion. The same panel is a section of Settings. The top-bar quick switch is removed. Without an appearance the menu keeps the earlier theme and language controls |
| WC201-R003 | A theme change recomputes the readable accent, ink and button-text colours at once, with no reload, for any chosen accent |
| WC201-R004 | Density is Comfortable or Compact, stored in the `waooaw-density` cookie, applied by the server on first paint and live on change. A screen may suggest a density; the person's own choice wins. Touch devices always use Comfortable |
| WC201-R005 | A personal reduce-motion choice, stored in the `waooaw-motion` cookie, switches off every skin animation and transition, like the system setting and the saved workspace setting |
| WC201-R006 | The completeness parts count done, waiting and to do, required and optional apart, from real data. An item the person has not confirmed is never counted done. They use the accent, never evidence green or red, and always show words and numbers. They appear on the Our Business panel and on the Founder publish checklist |
| WC201-R007 | Section tabs follow the ARIA tab pattern with arrow-key movement, show top or left by available width and a select on narrow screens, keep every section's content mounted between switches, and never cause sideways scrolling. Settings uses them |
| WC201-R008 | Honesty and scope: no endpoint, schema, backend, dependency, font or image change; Emergency Stop and the menus are unchanged; the new cookies are cosmetic only and parsing rejects unknown values |
| WC201-R009 | Every new visible string exists in all eleven locales, right-to-left layout holds for Urdu, and the new controls have accessible names, keyboard operation, visible focus and `aria-pressed` or `aria-selected` state |
| WC201-R010 | `customer-portal-layout-amendment.md` records every amended rule in the Constitutional Changes table and changes no other ratified rule |
| WC201-R011 | The full web gate runs once after every story is implemented and passes at the head recorded in the pull request: Biome, `tsc`, `next lint`, Jest with at least 90 percent line coverage, `next build`, and the ledger check. Every commit carries C-059 traceability |
| WC201-R012 | Limits are stated plainly: no real-portal screenshots, axe or 360px read-back; the ten non-English translations need native review; the deferred stories D1 to D6 are not delivered and the plan for them is recorded; Founder screens with their own hard-coded colours follow the skin only as far as they read the shared variables |

## Definition Of Done

1. Every requirement has its test or named evidence in the ledger, and the ledger validates against this file's digest in the Docker Python runner.
2. The single Docker gate in T2 passes at the recorded head.
3. Author review is done against the scope, the Constitutional Changes table and the stop conditions, with every finding repaired and the affected checks repeated.
4. The pull request uses the repository template, names the constitutional changes, states what was not run and what was deferred, and is left for Founder review and merge. Nothing is merged, deployed or activated by the author.

## Stop Conditions

Stop and tell the Founder if any of these appears:

- A change is needed to a status colour, Emergency Stop, a route, a menu, an API or a backend file.
- Compact density cannot keep the 32px and 44px floors without changing the architecture.
- A new dependency, font or image is needed.
- Saving the choices to the account is wanted now (D5 needs its own contract).
- A public or sign-in page changes appearance.
- The Docker gate fails and the cause is outside this contract's files.
