# WC-200 - Customer Portal Skins And Customer Palette

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-200 |
| Office | Platform IT Expert (INST-010), Skill 16 (Next.js Conversational Experience Engineering) and Skill 4 (Code Implementation) |
| Status | **IMPLEMENTATION AUTHORIZED by the Founder in the current session (2026-12-07)**, limited to the customer portal after sign-in. The wireframe under `architecture/reference/ux/portal-skin-poc/` is a design reference and never reaches production |
| Founder assignment | Current conversation, 2026-12-07: make the portal "look professional (instead of dry field entry application)", with a "gamification ui / skin" that is "engaging"; "carry this skin options to our waooaw customer portal. So customer can change it on the fly"; "Calm Pulse is good as default and let customer choose Classic"; "give color palette to customer"; "write a work contract which will give clarity on constitutional changes required"; "do strategic planning at time of implementation so we get cost and time optimization" |
| Roadmap note | Not an item of `ROADMAP.md` (Founder Resolution FR-006). It refines the look of the surfaces built by WC-176, WC-195 and WC-197 and changes none of their behaviour. `ROADMAP.md` is not edited. The Founder was told in one sentence that this is a deviation and asked for it by name |
| Baseline | `origin/main` at `ebf1537d` (merge of PR #705) |
| Requirement ledger | [WC-200-requirements.yaml](./WC-200-requirements.yaml) |
| Design source | [customer-portal-skin-concept.md](../architecture/reference/ux/customer-portal-skin-concept.md) and the wireframe in [portal-skin-poc/](../architecture/reference/ux/portal-skin-poc/) |
| Constitutional record | [customer-portal-skin-amendment.md](../architecture/reference/ux/customer-portal-skin-amendment.md) |
| Constitutional basis | C-001, C-042, C-049, C-059, C-063, C-065, C-071, C-076 |

## Why This Contract Exists

The platform logic and integrations are in place, but the signed-in portal reads as a records system. The Founder wants it to look professional and to feel alive, in the way a well-made game explains itself without a manual, while staying a business tool. The Founder reviewed a static wireframe, chose **Calm Pulse** as the default look, kept **Classic** as a choice, added a warm **Sunrise** look, and asked that each customer can also build a palette of their own.

## Authority And Scope

In scope, all inside the signed-in customer shell (`.app-shell-customer`):

1. Three skins, each complete in light and dark: **Calm Pulse** (default), **Classic** (today's look with softer lines) and **Sunrise**.
2. A skin choice the customer changes on the fly from the top bar and from Settings, remembered in a cookie.
3. A palette studio in Settings: accent colour (six presets and any custom colour), surface tone, corner style, depth, and the live pulse on or off.
4. A shared token layer, so a skin is one block of values and one change restyles every page.
5. The visual-rule amendments in the Constitutional Changes section, recorded once in `customer-portal-skin-amendment.md`.

Out of scope (each is a stop condition if it appears necessary):

- Any change to menus, routes, page layouts, flows, copy, API calls, generated clients, backend services or the database. Saving the skin to the customer's account needs a new settings field and is a separate Work Contract.
- The public pages, the sign-in pages and the Founder pages (`variant="founder"`), which keep today's look.
- Emergency Stop behaviour, placement, size and colour.
- Any new dependency, framework, font or image. Plain CSS, the existing icon set and the existing Noto fonts only.
- Production deployment, Demo deployment, provider activation and merge. The Founder reviews and merges.

## Constitutional Changes Required

No Class 1 document changes (`CONSTITUTION.md` and `GENESIS.md` are untouched). The institution's visual rules live in the UX reference contracts, so the change is one amendment record in the style of `public-home-theme-amendment.md`. The Founder's merge is the ratification.

| # | Ratified rule today | Change for the signed-in customer portal only | Why it is safe |
|---|---|---|---|
| A1 | Visual system contract, Token Layers: three layers (primitive, semantic, constitutional) | A fourth, **skin layer** sits between the semantic and the component layers. A skin sets values for surface, line, text, accent, corner, depth and tint tokens only. Components read tokens and never hard-code colours | Keeps "hardcoded component colors are prohibited" true; the skin layer is the single place that changes |
| A2 | Constitutional Color Rules (override, evidence, pending, boundary, error) | **Unchanged.** No skin and no palette may set `--color-override`, evidence green, pending orange, error red or boundary blue | A customer palette can never make a status lie or touch Emergency Stop |
| A3 | Visual Review Gate: no "decorative imagery, glow, or gradients unrelated to a command or state" | Two uses are allowed: a faint **identity tint** on a card (at most 22 percent of the agent-family colour) and a soft **glow on the single primary command** of a screen. No other decorative gradient or glow | Both are tied to an agent or a command, which is what the rule asks for |
| A4 | Focus, Motion, and Feedback: durations are 150, 250 and 400 ms and no other | One **ambient pulse** of 2400 ms is allowed, only on an element marked `data-live="true"`, which the page sets only when the platform reports current work. It stops under the operating-system reduced-motion setting, under the saved workspace reduce-motion setting and by the customer's own choice | Honest motion (C-049): it never shows work that is not happening |
| A5 | Text-first, no stock or atmospheric imagery | **Unchanged** | No image is added |
| A6 | Contrast: 4.5:1 text, 3:1 focus and graphics, 7:1 Emergency Stop | **Unchanged and enforced for custom colours.** The palette code computes readable text and icon colours for any accent and tests prove it | A custom colour cannot make the portal unreadable |
| A7 | Preferences: theme and language are cookies set by the browser | `waooaw-skin` and `waooaw-palette` are handled the same way. They hold cosmetic choices only and no personal data (C-063) | Same class as the existing `waooaw-theme` and `waooaw-locale` cookies |

Honesty about gamification (C-049): no points, levels, ranks or scores are shown, and no data is invented. The skin changes only how real state looks.

## Inputs

| Input | State |
|---|---|
| Approved wireframe, `architecture/reference/ux/portal-skin-poc/` | Reviewed and liked by the Founder, 2026-12-07 |
| Decisions: Calm Pulse default, Classic available, Sunrise dark accent is the logo orange, Sunrise light is 30 percent more diluted, customer palette | Given by the Founder in this session |
| `web/` application on `origin/main`, Docker TypeScript runner image, Docker Python runner image for the ledger | Present; no secret, provider or environment authority is needed |
| Generated API clients | Not touched |

## Delivery Strategy (cost and time)

| # | Decision | Saves |
|---|---|---|
| S1 | Port the proven wireframe tokens and palette maths instead of redesigning | Design time and review rounds |
| S2 | **Override the existing variable layer** (`--paper`, `--surface`, `--line`, `--ink`, `--blue` and the `--color-*` names, about 600 uses) from one scoped skin file, instead of rewriting the 7,500-line `globals.css` | Most of the work; the 160 literal colours outside the portal shell are left alone and a test stops the count from growing |
| S3 | Scope everything to `.app-shell-customer`, so public, sign-in and Founder pages cannot regress | Regression testing outside the portal |
| S4 | Put the skin choice on a cookie read by the server, with live changes done by direct attribute changes in the browser | No new API, no database change, no reload |
| S5 | Run targeted Jest on the changed files while building, then one full web gate (biome, tsc, next lint, Jest with coverage, production build) at the end, all in the existing Docker runner | Repeated full runs |
| S6 | Prove contrast by calculation in Jest across every skin, theme, preset and sampled custom colour, instead of by screenshots | Browser time; the maths is exact and repeatable |
| S7 | One pull request, one CI round, no Demo deployment in the author loop. The real-portal visual read-back is left to a Founder-started Demo run | A deployment cycle and CI queue contention |
| S8 | Keep the new strings few (skin names are brand names and stay as they are) and write all eleven locales in one pass | Translation rework |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC200-R001 | The signed-in customer shell offers three skins, Calm Pulse (the default when no choice is saved), Classic and Sunrise, each complete in light and dark. The skin applies only inside `.app-shell-customer`; public, sign-in and Founder pages are unchanged |
| WC200-R002 | A skin is token values only. One stylesheet holds all skins and maps them onto the existing variables. No skin or palette rule hard-codes a colour outside the token blocks, and none sets the override, evidence, pending, error or boundary status tokens |
| WC200-R003 | The customer changes the skin on the fly from a control in the top bar and from Settings, with no reload. The choice is stored in the `waooaw-skin` cookie and rendered by the server on the next request. A missing or invalid value gives Calm Pulse |
| WC200-R004 | Settings offers a palette studio: six accent presets (including the brand blue, green and orange) and any custom colour, surface tone, corner style, depth, and the live pulse on or off. Changes apply instantly, are stored in `waooaw-palette`, are rendered by the server without a flash, can be reset, and are reset when a skin is chosen |
| WC200-R005 | Text, icon and focus contrast stay at or above 4.5:1 for text, 3:1 for graphics and focus, and 7:1 for Emergency Stop, for every skin and theme and for every palette accent, preset or custom. Tests prove this by calculation |
| WC200-R006 | Motion uses 150, 250 and 400 ms, plus one 2400 ms ambient pulse that appears only on an element marked live by real reported work, and never under the system or saved reduce-motion setting or the customer's pulse-off choice |
| WC200-R007 | Honesty and scope: no score, level or invented figure is shown; no endpoint, schema, copy of data or backend change is made; Emergency Stop and the menus are unchanged |
| WC200-R008 | Every new visible string exists in all eleven locales, right-to-left layout holds for Urdu, and the controls have accessible names, keyboard operation, visible focus and `aria-pressed` state |
| WC200-R009 | `customer-portal-skin-amendment.md` records every amended visual rule in the Constitutional Changes table, and no other ratified rule is changed |
| WC200-R010 | The web gate passes at the head recorded in the pull request: biome, tsc, next lint, Jest with at least 90 percent line coverage on changed interactive components, and the production build. Every commit carries C-059 traceability |
| WC200-R011 | Limits are stated plainly: real-portal screenshots, axe and the 360px read-back need a Founder-started Demo run and are not claimed; the ten non-English translations of the new labels need a native-speaker review before a customer-facing launch; the wireframe is design reference only and is not shipped |

## Definition Of Done

1. Every requirement has its test or named evidence in the ledger and the ledger validates against this file's digest in the Docker Python runner.
2. The web gate passes in Docker at the recorded head: biome format and lint, `tsc --noEmit`, `next lint`, Jest with coverage, and `next build`.
3. Author review is done against the scope, the Constitutional Changes table and the stop conditions, with every finding repaired and the affected checks repeated.
4. The pull request uses the repository template, names the Constitutional Changes, states what was not run, and is left for Founder review and merge. Nothing is merged, deployed or activated by the author.

## Stop Conditions

Stop and tell the Founder if any of these appears:

- A change is needed to a status colour, Emergency Stop, a route, a menu, an API or a backend file.
- A skin or palette cannot meet the contrast floors without changing the architecture.
- A new dependency, font or image is needed.
- Saving the skin to the customer account is wanted now (it needs a new settings field and its own Work Contract).
- A public, sign-in or Founder page changes appearance.
- The web gate fails and the cause is outside this contract's files.
