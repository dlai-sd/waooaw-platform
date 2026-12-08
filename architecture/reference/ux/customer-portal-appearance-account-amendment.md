# Customer Portal Appearance On The Account Amendment

**Document type:** Architecture Reference - UX amendment
**Office:** Platform IT Expert (INST-010), on Founder instruction
**Work Contract:** WC-203
**Status:** RATIFIED by Founder merge of the pull request that adds this file. Until then it is a proposal and the rules it names are unchanged
**Amends:** `customer-portal-layout-choices-amendment.md` (M1), `customer-portal-layout-amendment.md` (L2)
**Unchanged:** `constitutional-ux-vocabulary.md`, the Constitutional Color Rules, the Asset and Imagery Policy, Emergency Stop requirements, and the WC-200 to WC-202 rules not named below
**Constitutional basis:** C-001, C-005, C-023, C-026, C-042, C-049, C-059, C-063, C-065, C-071, C-076

## Founder Instruction

> "each logged in person is customer ... So its not 2 categories in application"
> "First, ship My look and feel saved per browser. Second, add one generic appearance setting to the account so it follows the person across devices, including Founder and staff accounts ... agree"
> "check 708 is merged. now proceed and if possible include wc 203 and 204 in one go under one pr"

The approved design source is the wireframe in `portal-layout-poc/`. It is a design input and never a runtime.

## What Was Decided On The Way

The first plan was one more column on the table that already holds a customer's workspace preferences. The repository's database rules showed two problems: that table belongs to the `identity` schema, whose owner role the Founder-started Demo update job cannot use, and a customer workspace preference would leave a Founder or staff member without a customer record with nothing. So the saving is a **small table of its own in the `business` schema, keyed by the signed-in person**. This also makes the principle true without an exception: one person, one portal.

## Amendments

| # | Ratified rule | Amended rule |
|---|---|---|
| N1 | WC-201 L2 and WC-202 M1: the choices are cosmetic cookies of one browser | The same choices are **also kept on the account**, so they follow the person to another device. The account is the source of truth on arrival. The cookies stay: they paint the first frame and they are the fallback when the account cannot be reached. A failed read or save is silent and changes nothing the person sees |
| N2 | C-026 isolation of personal data | The value lives in `business.person_appearance`, one row per signed-in person, with forced row security: the application role sees and writes only the row of the actor the request names, set from the validated token. The value is made only of known names and known values and is checked in the browser and on the server, so it can carry no free text, no identifier and no personal data |
| N3 | WC-201: Founder and staff are people with more screens | The saving belongs to the person, not to a customer workspace. The Founder and every staff member have it, with or without a customer record. There is no staff exception |
| N4 | A person meets the portal with defaults | A short **first-visit welcome** (skin, colour, layout) is offered **once** to a person with nothing saved and nothing chosen in the browser. It is on the shared edit surface, in the person's own layout, can be skipped at every step, never blocks a page, and changes nothing until the person chooses. Having seen it is part of the saved appearance, so it is not shown again on any device. A person who already set a look in a browser is never shown it |
| N5 | WC-202 M4: the guide is written, not generated | Unchanged, and extended to the remaining main screens: Profile, Billing, Staff access, Providers, Operations, Money and Sales, Key Vault and the Founder home |
| N6 | Unchanged | Every WC-200 to WC-202 rule not named above |

## What Does Not Change

Emergency Stop keeps its place, size, 7:1 contrast and colour, and every layer stays below the top bar. The status colours cannot be set by any skin, palette, density, layout or saved appearance. Theme and language stay the account settings they already are. Honesty about gamification (C-049) is unchanged: no points, levels or invented figures.

## Deferred And Not Authorized Here

| Item | Where |
|---|---|
| Moving every remaining list and form screen onto the shared edit surface | Screen by screen, when a screen needs it. No browser prompt remains in the web application |
| A guide that answers questions with a model | A Founder decision on cost and governance first |
| Running the database update on Demo or any environment | The Founder starts it after merge. Until then the saving does nothing and every look works from the browser, as before |

## Evidence

| Rule | Test |
|---|---|
| N1 | `web/components/shell/AppearanceSync.test.tsx` (apply on arrival without saving back, send once to an empty account, debounced save, silent failure); `web/lib/skin.test.ts` (round trip, defaults left out, same checks as the server) |
| N2 | `tests/business-platform.Tests/PortalAppearanceTests.cs` (the allowed list and the controller); `tests/business-platform.Tests/PortalAppearancePostgresTests.cs` (real PostgreSQL: own row only, no row without an actor, no write for another actor, applied twice); `web/app/api/identity/appearance/route.test.ts` |
| N3 | The endpoint needs no customer workspace (`PortalAppearanceController` carries no membership requirement); the same tests |
| N4 | `web/components/shell/LookWelcome.test.tsx`; `web/components/shell/AppearanceSync.test.tsx` |
| N5 | `web/components/shell/GuideStrip.test.tsx` (every route, every locale, no digits) |

Not claimed: real-portal screenshots, axe and the 360px read-back, and the database update on any environment (WC203-R013). The ten non-English translations need native review.
