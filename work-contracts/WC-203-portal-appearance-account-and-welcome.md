# WC-203 - Portal Appearance Saved To The Account, First-Visit Welcome And Guide Cards

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-203 (it also carries the stories planned as WC-204; the number WC-204 is not used) |
| Office | Platform IT Expert (INST-010), Skill 16 (Next.js Conversational Experience Engineering) and Skill 4 (Code Implementation) |
| Status | **IMPLEMENTATION AUTHORIZED by the Founder in the current session (2026-12-08)**, limited to the stories in Authority And Scope |
| Founder assignment | Current conversation, 2026-12-08: "check 708 is merged. now proceed and if possible include wc 203 and 204 in one go under one pr" |
| Roadmap note | Not an item of `ROADMAP.md` (Founder Resolution FR-006). It continues WC-200 to WC-202. `ROADMAP.md` is not edited. The Founder asked for it by name |
| Baseline | `origin/main` at `2ac91848` (merge of pull request #708, which carried WC-202; #707 merged before it) |
| Requirement ledger | [WC-203-requirements.yaml](./WC-203-requirements.yaml) |
| Design source | The wireframe in [portal-layout-poc/](../architecture/reference/ux/portal-layout-poc/) and the note [customer-portal-skin-concept.md](../architecture/reference/ux/customer-portal-skin-concept.md) |
| Constitutional record | [customer-portal-appearance-account-amendment.md](../architecture/reference/ux/customer-portal-appearance-account-amendment.md) |
| Builds on | [WC-202](./WC-202-portal-layout-choices-and-guide.md), [WC-201](./WC-201-portal-layout-system.md), [WC-200](./WC-200-customer-portal-skins-and-palette.md) |
| Constitutional basis | C-001, C-005, C-023, C-026, C-042, C-049, C-059, C-063, C-065, C-071, C-076 |

## Why This Contract Exists

Until now every look and layout choice lives in a cookie of one browser. A person who signs in on a second device starts again. The Founder asked for the choices to follow the person, and for the last planned pieces of the wireframe: a first-visit welcome that walks through the look in steps, and a written guide card on every main screen.

The two planned contracts are joined, once, to save cost: the account saving (planned WC-203) needs the same web files that the welcome and the cards (planned WC-204) need, and one pull request is one CI round. The backend part is small by design: **one small table keyed by the signed-in person (not by a customer workspace), one read and replace endpoint, and a fixed list of allowed names and values**. It is keyed by person so that a Founder or a staff member with no customer workspace has it too, and it lives in the `business` schema so the Founder-started Demo database update job can create it (the `identity` schema belongs to a role that job cannot use).

## Authority And Scope

One principle governs everything below, unchanged: **there is one kind of person.** Permissions decide which screens a person sees. How a screen looks is decided only by that person's own choices, and those choices now belong to the person.

In scope (the stories):

| Story | What it delivers |
|---|---|
| S1 | **Account store.** A new table `business.person_appearance` (one row per signed-in person, found by the validated issuer and subject; one text value of at most 512 characters in compact query-string form), with row security so the application role sees and writes only the row of the actor the request names. A new read and replace endpoint `/api/v1/identity/settings/appearance` that needs no customer workspace. The value is checked on the server: length and known names and values only, so it can carry no free text |
| S2 | **Web route and client.** A new same-origin route `/api/identity/appearance` (read and replace) with the same origin, session and strict-body checks as the other identity routes, a client helper, and the endpoint described in the platform OpenAPI document |
| S3 | **Follow the person.** The signed-in shell applies the saved appearance when a person arrives on a device whose own choices differ, and saves a change a moment after the person makes it. The account is the source of truth. A browser that has choices and an empty account sends them up once, so nobody loses what they set. A failed save or read is silent and leaves the browser's own choices working |
| S4 | **First-visit welcome.** The first time a person signs in with no saved appearance, a short step by step welcome (skin, colour, layout) is offered on the shared edit surface, in the person's own layout. It can be skipped at any step and is never shown again once finished or skipped. Whether it has been shown is part of the saved appearance, so it follows the person |
| S5 | **Guide cards for the remaining main screens** (Billing, Profile, Staff access, Providers, Operations, Sales, Money, Agent operation, Professionals, Key Vault and the Founder home). Written text only, as in WC-202 |
| S6 | Every new visible string in all eleven locales, with right-to-left layout for Urdu |
| S7 | The amendment record, the updated design note, and the database update file for the Demo update job (`-- wc177-apply: update`, owner role `bp_owner`) |

Out of scope, each a stop condition if it appears necessary:

- A new database role, a change to any existing table, or a change to row security of any existing table.
- Any change to routes, menu order or copy outside the new strings.
- Emergency Stop behaviour, placement, size and colour.
- Any new dependency, framework, font or image.
- Public pages and sign-in pages.
- A model call for the guide, or any invented figure in a guide card.
- Production deployment, Demo deployment, running the database update on any environment, provider activation and merge. The Founder reviews and merges, and starts the Demo database update.

### Deferred (not authorized here, planned below)

| Id | Item | Why it waits |
|---|---|---|
| D7 | Moving every remaining list and form screen onto the shared edit surface | Screen-by-screen adoption. No browser prompt remains in the web application, so there is nothing urgent |
| D8 | A guide that answers questions with a model | Needs a Founder decision on cost and governance |
| D6 | Native-speaker review of the ten non-English translations | A human step |
| D10 | Real-portal screenshots, axe and the 360px read-back | Need a Demo run the Founder starts, after the database update |

## Constitutional Changes Required

No Class 1 document changes. The rules live in the UX reference contracts, so the change is one amendment record in the style of WC-202's: `customer-portal-appearance-account-amendment.md`. The Founder's merge is the ratification.

| # | Ratified rule today | Change | Why it is safe |
|---|---|---|---|
| N1 | WC-201 L2 and WC-202 M1: the choices are cosmetic cookies of one browser | The same choices are **also kept on the account**, so they follow the person across devices. The cookies stay: they paint the first frame, and they are the fallback when the account cannot be reached | Cosmetic data only (C-063). No new data category, no personal data |
| N2 | C-026 isolation of personal data | The value lives in a table with forced row security: the application role sees and writes only the row of the actor the request names, set from the validated token. It is validated on the server against the known names, so it can carry no free text | Same actor-scoped pattern as other identity data; no tenant data is touched |
| N3 | WC-201: Founder and staff are people with more screens | The saving belongs to the **signed-in person, not to a customer workspace**, so the Founder and every staff member have it, with or without a customer record. No staff exception exists | One person, one portal |
| N4 | A person first meets the portal with defaults | A **first-visit welcome** may be offered once, on the shared edit surface, and can always be skipped. It changes nothing until the person chooses | Never a gate (C-001) |
| N5 | WC-202 M4: the guide is written, not generated | Unchanged, extended to the remaining main screens | |
| N6 | Unchanged | Every WC-200 to WC-202 rule not named above: status colours, contrast floors, Emergency Stop, layers below the top bar, density floors | |

## Inputs

| Input | State |
|---|---|
| Wireframe `architecture/reference/ux/portal-layout-poc/` | Reviewed and approved by the Founder, 2026-12-08 |
| The `business` schema, the `business_app` role and the update job's `bp_owner` role | Present. The `identity` schema is owned by a role the update job cannot use, which is why the table is in `business` |
| Docker TypeScript, Python and .NET runner images | Present; no secret, provider or environment authority is needed |
| Demo database | **Not touched.** The update file follows the existing database update job format; the Founder starts it after merge |

## Delivery Strategy (cost and time)

The stories are combined into three batches by the files they share, so each file is opened once, and the Docker gate runs **once, after every story is implemented**, not after each story. The .NET tests run in the same single gate.

| Batch | Stories | Shared files | Order |
|---|---|---|---|
| A. Account store | S1, S2 | the database update file, one store and one controller, the platform OpenAPI document, `lib/api/identity.ts`, one BFF route | First, because the web part reads it |
| B. Web behaviour | S3, S4, S5 | `lib/skin.ts`, `ProtectedAppShell`, one sync component, one welcome component, `lib/guide-cards.ts` | Second |
| C. Words and records | S6, S7 | `web/lib/i18n.ts`, the amendment, the design note | Written in the same pass as the code that needs them |

| # | Decision | Saves |
|---|---|---|
| T1 | One branch, one pull request, one CI round, and the two planned contracts joined | A second contract, review and CI round |
| T2 | **No per-story Docker runs.** Write the code and its tests for all stories, then run one full gate: Biome, `tsc`, `next lint`, Jest with coverage, `next build`, the .NET tests of the new store and controller and the init-chain lint, and the ledger check. A failure is repaired, the affected suites run, and one final full run follows | Repeated container start-up and full-suite runs |
| T3 | **One small table and one endpoint, kept apart from the identity service**, following the data-requests pattern (a direct database store and a small controller) instead of the large identity service and its generated client | Generated-client regeneration, the identity service's workspace and idempotency machinery, and their tests |
| T4 | The appearance travels as **one compact string** built from the same parsers that read the cookies, so the browser and the account can never disagree on what is valid | A second validation model |
| T5 | The cookies stay the first-paint source, so no server round trip is added to page rendering | Latency and a flash of the wrong look |
| T6 | The welcome reuses the step by step parts and the edit surface from WC-202 | New components |
| T7 | All eleven locales written in one pass, reusing an existing key wherever one already says it | Translation rework |
| T8 | No Demo deployment or database update in the author loop | A deployment cycle |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC203-R001 | The signed-in person's appearance (at most 512 characters, only known names and values, no repeats) is stored in one row of `business.person_appearance` found by the validated issuer and subject, read by `GET` and replaced by `PUT` at `/api/v1/identity/settings/appearance`, without needing a customer workspace. An invalid value or schema version is refused with 400 and nothing is saved. An absent value clears the saved one. A request with no subject is refused with 401 |
| WC203-R002 | The update file creates the table owned by `bp_owner` with forced row security: the application role sees and writes only the row of the actor named in the transaction, and cannot write another actor's row. It is idempotent, follows the job's format (header, no transaction control, owner role, timeouts) and passes the init-chain lint. It is proved against a real PostgreSQL |
| WC203-R003 | The platform OpenAPI document describes the endpoint and its two schemas without changing any existing path or schema, and the API contract tests pass |
| WC203-R004 | The same-origin route reads and writes the appearance with the same checks as the other identity routes (same origin for a write, secure session, strict body), accepts only a string made of known choices, and passes the platform's answer through |
| WC203-R005 | The appearance string is built and read by the same functions that read the cookies, round-trips every choice (skin, palette, density, motion, the four layout choices, welcomed), and drops anything unknown |
| WC203-R006 | The signed-in shell applies a saved appearance on arrival, live and without a reload, and writes the cookies. It saves a change shortly after it is made, as one request however many changes. An empty account receives the browser's choices once. A failed read or save is silent and leaves the browser as it is |
| WC203-R007 | The first-visit welcome is offered once to a person with no saved appearance, as three steps (skin, colour, layout) on the shared edit surface, can be skipped at every step, never blocks the page, and is not shown again once finished or skipped, on any device |
| WC203-R008 | Guide cards exist for the remaining main screens, as written text with no request and no figure, in every locale |
| WC203-R009 | Honesty and scope: no new table, endpoint, row security, dependency, font or image; Emergency Stop and the menus are unchanged; no status colour is touched; the value is cosmetic only |
| WC203-R010 | Every new visible string exists in all eleven locales, right-to-left layout holds for Urdu, and the new controls have accessible names, keyboard operation, visible focus and state |
| WC203-R011 | `customer-portal-appearance-account-amendment.md` records every amended rule in the Constitutional Changes table and changes no other ratified rule |
| WC203-R012 | The full gate runs once after every story is implemented and passes at the head recorded in the pull request: Biome, `tsc`, `next lint`, Jest with at least 90 percent line coverage, `next build`, the .NET tests of the new store and controller, the init-chain lint, and the ledger check. Every commit carries a trace to this contract |
| WC203-R013 | Limits are stated plainly: the database update is not run, so on any environment the saving works only after the Founder starts it; no real-portal screenshots, axe or 360px read-back; the ten non-English translations need native review; the model-answering guide and the remaining screens on the edit surface are not delivered |

## Definition Of Done

1. Every requirement has its test or named evidence in the ledger, and the ledger validates against this file's digest in the Docker Python runner.
2. The single Docker gate in T2 passes at the recorded head.
3. Author review is done against the scope, the Constitutional Changes table and the stop conditions, with every finding repaired and the affected checks repeated.
4. The pull request uses the repository template, names the constitutional changes, states what was not run and what was deferred, says plainly that the database update waits for the Founder, and is left for Founder review and merge. Nothing is merged, deployed or run on any environment by the author.

## Stop Conditions

Stop and tell the Founder if any of these appears:

- A new database role, a change to an existing table or to row security of an existing table seems necessary.
- The update job cannot apply the file.
- A change is needed to a status colour, Emergency Stop, a route or a menu.
- The welcome cannot be skipped, or would block a page.
- A new dependency, font or image is needed.
- The guide needs a model call or a figure that is not on the screen.
- A public or sign-in page changes appearance.
- The Docker gate fails and the cause is outside this contract's files.
