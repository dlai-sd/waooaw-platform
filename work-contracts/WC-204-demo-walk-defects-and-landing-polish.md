# WC-204 - Fixes From The Demo Synthetic Customer Walk, And Landing Page Polish

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-204 (the number was left free by WC-203, which carried the stories once planned as WC-204) |
| Office | Platform IT Expert (INST-010), Skill 16 (Next.js Conversational Experience Engineering) and Skill 4 (Code Implementation) |
| Status | **IMPLEMENTATION AUTHORIZED by the Founder in the current session (2026-12-08)**, limited to the stories in Authority And Scope |
| Founder assignment | Current conversation, 2026-12-08: "create new work contract for fixes to defects you identified and add below points ... Should one contract cover all 7, one PR, one Docker run at the end? - yes. Is #1 the first priority? - yes" |
| Roadmap note | Not an item of `ROADMAP.md` (Founder Resolution FR-006). It continues WC-200 to WC-203. `ROADMAP.md` is not edited. The Founder asked for it by name |
| Baseline | `origin/main` at `b0e0589d` (merge of pull request #709, which carried WC-203) |
| Requirement ledger | [WC-204-requirements.yaml](./WC-204-requirements.yaml) |
| Evidence source | The synthetic customer walk of 2026-12-08 on Demo (walk `portal-look`, acceptance step S21) and the Founder's review of the landing page |
| Constitutional record | [customer-portal-polish-amendment.md](../architecture/reference/ux/customer-portal-polish-amendment.md) |
| Builds on | [WC-203](./WC-203-portal-appearance-account-and-welcome.md), [WC-202](./WC-202-portal-layout-choices-and-guide.md), [WC-201](./WC-201-portal-layout-system.md), [WC-200](./WC-200-customer-portal-skins-and-palette.md) |
| Constitutional basis | C-001, C-023, C-042, C-049, C-059, C-063, C-065, C-071, C-076 |

## Why This Contract Exists

The first Demo run of the look and layout system (87 customer-walk checks, 75 passing) found five defects in the signed-in portal. The Founder then found two on the public landing page. All seven are presentation defects with no backend change, so they are one contract, one pull request and one Docker run at the end. Defect 1 is first: it affects every phone customer.

## Authority And Scope

In scope, in priority order (the stories):

| Story | Defect | What it delivers |
|---|---|---|
| S1 | **D1 (High).** On a 360 px phone the left menu opens with zero width, so it cannot be seen, and the top bar overflows: Account sits off screen and the menu button covers the logo | The menu drawer has real width on phones and opens over the page. The top bar fits 360 px: the model picker shrinks to its icon, the dock-move button is hidden on phones (the dock is already a full-height sheet there), the menu button sits clear of the logo, and Account is on screen. Desktop is unchanged |
| S2 | **D2 (Medium).** The welcome's choice buttons are unstyled, the selected one is not distinguishable, the pop-up backdrop is light grey on a dark theme, the look panel heading sits under the top bar at 1366x768, and the accent swatches may show empty | The welcome uses the same button styling as My look and feel, with a clear selected state. The pop-up backdrop follows the theme. The look panel scrolls under the top bar with its heading visible. The swatch fill is checked and fixed if it is empty |
| S3 | **D3 (Medium).** Wording from before account saving is wrong: "remembered on this device", "stay on this browser", and a Settings intro that says language and theme are in the header | The three texts are reworded to say the choices are kept on the account, in all eleven locales |
| S4 | **D4 (Low-Medium).** A choice followed at once by a full page load is lost: the delayed save has not been sent, and the account's older value overwrites the newer cookie | A pending save is sent when the page is hidden or unloaded (keepalive), and a choice made in this browser that is newer than the account's value is not overwritten on arrival |
| S5 | **D5 (Low).** On a phone the welcome covers the bottom menu and its buttons are under 44 px. (The walk showed a skip is already saved on the account and the welcome does not return, so no snooze is added) | The sheet sits above the bottom menu and its targets are 44 px |
| S6 | **D6 (Medium).** On the landing page the dark and light hero pictures show different people (the light set has different faces, hair, clothes and poses) | The four light pictures (two sizes each) are regenerated from their dark twins so each is the same people, poses and props in a light palette. The dark pictures are unchanged. The Founder reviews them side by side |
| S7 | **D7 (Medium).** Landing page cards in 01 Hire, 03 Work and 04 Trust have hard coloured outlines, unlike 02 Tune and the hero picture, whose edges are soft | The Founder rejected two first previews (all panels diffused; only big frames blurred) and chose a third on the Codespaces URL: the cards of 01, 03 and 04 take the look of the 02 Tune card, a solid panel with a faint edge and a wide soft shadow. It is built into the real stylesheet for light and dark. Text, captions and content are unchanged |
| S8 | Every new or changed visible string in all eleven locales, with right-to-left layout for Urdu | |
| S9 | The synthetic customer walk (`portal-look`) and acceptance step S21 are kept as the regression for D1 to D5 and run against Demo once after deployment | |

Out of scope, each a stop condition if it appears necessary:

- Any change to routes, menu order, API calls, generated clients, backend services or the database.
- Emergency Stop behaviour, placement, size and colour.
- Any new dependency, framework or font. New images only for S6.
- Landing page copy, structure, order or the hero pictures in dark.
- Production deployment, Demo deployment and merge. The Founder reviews and merges, and starts the deployment.

### Deferred (not authorized here)

| Item | Why it waits |
|---|---|
| Founder-only screens in the walk (Founder sign-in is not available to synthetic customers) | A Founder-started read-back |
| The shared edit surface on Our Business in the walk (needs a Hire) | A walk with a Hire, started by the Founder |
| Native-speaker review of the ten non-English translations | A human step |

## Constitutional Changes Required

No Class 1 document changes. One short amendment record, `customer-portal-polish-amendment.md`. The Founder's merge is the ratification.

| # | Ratified rule | Change | Why it is safe |
|---|---|---|---|
| P1 | WC-202 M6 and WC-203 N4: the welcome is offered once and skippable | **Unchanged.** The walk proved a skip is saved on the account, so the earlier concern about it returning on every page was wrong and no snooze is added. Only its phone placement and target size change (S5) | Never a gate (C-001) |
| P2 | WC-201 L5: no screen scrolls sideways. Responsive Composition | **The signed-in top bar fits a 360 px screen with Account and the menu button on screen and clear of the logo.** On phones the model picker shows only its icon and the dock-move button is hidden. Emergency Stop keeps its place, size and colour | Strengthens the floor |
| P3 | Visual system contract: the landing page | **Landing page cards in 01, 03 and 04 have no coloured outline** and follow the 02 Tune card: a solid panel, a faint edge and a wide soft shadow. Text, content and contrast floors are unchanged. The previews were a design input and are not shipped | Presentation only |
| P4 | Asset and Imagery Policy | **A light and a dark version of a landing picture show the same subject.** The light set is generated from the dark set | Consistency of the brand picture |
| P5 | Unchanged | Every WC-200 to WC-203 rule not named above | |

## Inputs

| Input | State |
|---|---|
| Walk results, screenshots and the defect list of 2026-12-08 | In the session; the walk is `tests/demo-customer-walk/portal-look.mjs` |
| Landing pictures `web/public/landing/hero-N[-light]-{448,768}.webp` | Present |
| Landing stylesheet `web/app/(public)/public-home.css` | Present |
| Docker TypeScript and Python runner images | Present |

## Delivery Strategy (cost and time)

| Batch | Stories | Order |
|---|---|---|
| A. Phone and welcome | S1, S2, S3, S4, S5, S8 (these touch the same shell, the look panel, the welcome and the strings) | First, because S1 is the priority |
| B. Landing page | S6, S7 | Previews are built first so the Founder can choose while Batch A is written |

| # | Decision | Saves |
|---|---|---|
| T1 | One branch, one pull request, one CI round | Queue slots and runner contention |
| T2 | **No per-story Docker runs.** One full gate after every story: Biome, `tsc`, `next lint`, Jest with coverage, `next build`, and the ledger check. A failure is repaired and one final full run follows | Repeated start-ups |
| T3 | The landing previews ran the **real page** from a Docker build, with the candidate stylesheet injected by the preview server. Nothing was written into the application for a preview | A throwaway page that could drift from the real one |
| T4 | The walk and S21 already exist and are extended, not rewritten | New test code |
| T5 | Strings written in one pass, reusing an existing key where one says it | Translation rework |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC204-R001 | On a 360 px phone the opened left menu has real width and is inside the screen; the top bar fits 360 px with Account on screen, the menu button clear of the logo, the model picker reduced to its icon and the dock-move button hidden; Emergency Stop is unchanged. Desktop widths are unchanged. Proved by a stylesheet contract test and by the walk and S21 on Demo |
| WC204-R002 | The welcome buttons use the look panel's button styling with a distinct selected state; the pop-up backdrop is dark on a dark theme and light on a light theme; the look panel heading is below the top bar and the panel scrolls; the accent swatches show their colour |
| WC204-R003 | The look panel text, the Settings guide card and the Settings intro say the choices are kept on the account, in all eleven locales; no remaining text says "this browser" or "this device" for a look choice |
| WC204-R004 | A pending look save is sent when the page is hidden or unloaded; on arrival an account value does not overwrite a newer choice made in this browser. A quick change followed by a full reload keeps the change |
| WC204-R005 | On phones the welcome sheet sits above the bottom menu and its targets are at least 44 px; a finished or skipped welcome is not shown again (unchanged, proved by the walk) |
| WC204-R006 | Each of the four light hero pictures (448 and 768 px) shows the same people, poses and props as its dark twin, in a light palette. The dark pictures are byte-identical to before. The Founder has reviewed them side by side |
| WC204-R007 | The cards in landing sections 01 Hire, 03 Work and 04 Trust have no coloured outline and follow the 02 Tune card (solid panel, faint edge, wide soft shadow), in light and dark, as the Founder chose on the preview. Text, captions and content are untouched. Text contrast stays at least 4.5:1 |
| WC204-R008 | Every new or changed visible string exists in all eleven locales, right-to-left layout holds for Urdu, and changed controls keep accessible names, keyboard operation and visible focus |
| WC204-R009 | No endpoint, schema, backend, dependency, font or route change; Emergency Stop and the menus unchanged; no status colour touched |
| WC204-R010 | `customer-portal-polish-amendment.md` records every amended rule in the Constitutional Changes table and changes no other ratified rule |
| WC204-R011 | The full gate runs once after every story and passes at the head recorded in the pull request: Biome, `tsc`, `next lint`, Jest with at least 90 percent line coverage, `next build`, and the ledger check. Every commit carries a trace to this contract |
| WC204-R012 | Limits are stated plainly: the walk against the deployed fix is a Founder-started Demo read-back after deployment; Founder-only screens and the edit surface on Our Business stay uncovered; the ten non-English translations need native review |

## Definition Of Done

1. Every requirement has its test or named evidence in the ledger, and the ledger validates against this file's digest.
2. The single Docker gate in T2 passes at the recorded head.
3. Author review against the scope, the Constitutional Changes table and the stop conditions, every finding repaired.
4. The pull request uses the repository template, says what was not run and what was deferred, and is left for Founder review and merge. Nothing is merged or deployed by the author.

## Stop Conditions

- A backend, route, menu or Emergency Stop change seems necessary.
- The light pictures cannot be made the same as the dark ones after reasonable attempts: stop and show the Founder the best set.
- The chosen landing treatment cannot keep text at 4.5:1.
- A new dependency or font is needed.
- The Docker gate fails and the cause is outside this contract's files.
