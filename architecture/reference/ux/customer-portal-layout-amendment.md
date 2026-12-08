# Customer Portal Layout Amendment

**Document type:** Architecture Reference - UX amendment
**Office:** Platform IT Expert (INST-010), on Founder instruction
**Work Contract:** WC-201
**Status:** RATIFIED by Founder merge of the pull request that adds this file. Until then it is a proposal and the rules it names are unchanged
**Amends:** `customer-portal-skin-amendment.md` (Scope), `hybrid-visual-system-contract.md` (Spacing, Shape, and Density; Responsive Composition)
**Unchanged:** `constitutional-ux-vocabulary.md`, the Constitutional Color Rules, the Asset and Imagery Policy, Emergency Stop requirements, the WC-200 rules A2 (status colours), A5 (contrast) and A6 (no cards in cards), `CONSTITUTION.md` and `GENESIS.md`
**Constitutional basis:** C-001, C-023, C-042, C-049, C-059, C-063, C-065, C-071, C-076

## Founder Instruction

> "each logged in person is customer ... founder as one of the customer of portal. So its not 2 categories in application"
> "include founder scope so we don't need to handle exceptions in application"
> "put these in one icon as customize my look and feel on left menu bottom side"
> "optional counted and shown as optional and mandatory"
> "on multiple fields on page, which introduce a scroll bar vertical or horizontal, we need to go in tab wizard shape"
> "yes hide the whole menu"

The approved design source is the wireframe in `portal-layout-poc/`. It is a design input and never a runtime.

## The Principle

There is one kind of person. A Founder or staff member is a person who has more screens. Permissions decide which screens a person sees. How a screen looks is decided only by that person's own choices. Safety is the same for everyone: Emergency Stop, the status colours and readable contrast.

## Amendments

| # | Ratified rule | Amended rule |
|---|---|---|
| L1 | WC-200 Scope: the signed-in customer shell only | The skin and the palette apply to **every signed-in shell**, the Founder shell included. Public and sign-in pages keep today's look. The one mark is the `data-skin` attribute on the shell, and every skin rule is scoped by it, so no page needs an exception |
| L2 | Preferences are cookies set from a header control (theme and language) | **My look and feel** is the one place. It is the last entry in the left menu and also a section of Settings, and it holds skin, theme, accent palette and feel, language, density and reduce motion. `waooaw-density` and `waooaw-motion` join `waooaw-skin`, `waooaw-palette`, `waooaw-theme` and `waooaw-locale`. They are cosmetic and hold no personal data (C-063). Saving them to the account needs a platform setting and is a separate Work Contract |
| L3 | Spacing and Density: 4px scale, 16px control padding, 44px touch targets | **Compact density** is allowed. It reduces whitespace around table rows and lists. Interactive targets keep at least 32px on fine pointers. On touch devices (coarse pointer) the density is always Comfortable and targets stay at 44px. A screen may suggest a density with `data-density-hint`; the person's own choice always wins |
| L4 | Evidence green appears only after the authoritative evidence state is confirmed; pending orange never implies success | **Completeness** (done of total, required and optional counted apart) follows these rules. Done uses the accent colour. A draft that waits for the person uses pending orange. To do is neutral. Red is never used. An item the person has not confirmed is never counted done. Counts come from the platform's own data and are never computed from guesses. Words and numbers always appear, so colour is never the only signal |
| L5 | Responsive Composition: content-driven transitions | Added: **no screen scrolls sideways.** A wide table folds its low-priority columns under the item name. A long page splits into section tabs, on top or on the left by available width, or a select on narrow screens. Tabs follow the ARIA tab pattern (arrow keys, Home and End, one tab stop), keep every section mounted so nothing typed is lost between sections, and show a count only when the platform supplies one |
| L6 | Motion: 150, 250 and 400 ms, and the one live pulse | **Unchanged.** A personal reduce-motion choice joins the operating-system setting and the saved workspace setting as another way to switch all skin motion off |

## What Does Not Change

Emergency Stop keeps its place, size, 7:1 contrast and colour. The status colours (evidence green, pending orange, error red, boundary blue) cannot be set by any skin, palette or density. Contrast floors stay at 4.5:1 for text and 3:1 for focus and graphics, for every skin, theme, palette accent, tone and density.

## Deferred And Not Authorized Here

| Item | Where it goes |
|---|---|
| Guide persona with Agent, Guide and Both modes | WC-203, after a Founder decision on written cards or model answers |
| Conversation dock placement and top-bar layout toggles; edit style (side panel, pop-up, below the list) and the master-detail kit | WC-202 |
| Step-by-step first-visit wizard; saving appearance and layout to the account, staff accounts included | WC-204 |

## Evidence

| Rule | Test |
|---|---|
| L1 | `web/components/shell/SkinControls.test.tsx` (the shell mark per variant); `web/tests/contracts/wc200-skins-css.test.ts` (every rule scoped by `.app-shell[data-skin]`, no public or sign-in selector) |
| L2 | `web/components/shell/SkinControls.test.tsx`; `web/components/shell/ProtectedAppShell.test.tsx` |
| L3 | `web/tests/contracts/wc201-parts-css.test.ts` (compact rules only for fine pointers, hint yields to the person's choice); `web/lib/skin.test.ts` (cookie parsing) |
| L4 | `web/components/system/Completeness.test.tsx` (counting, honesty about unconfirmed items, no evidence or error colour) |
| L5 | `web/components/system/SectionTabs.test.tsx`; `web/tests/contracts/wc201-parts-css.test.ts` (no sideways overflow rule, tabs read tokens only) |
| L6 | `web/tests/contracts/wc200-skins-css.test.ts` (reduced-motion blocks include the personal choice) |

Not claimed: real-portal screenshots, axe and the 360px read-back. They need a Founder-started Demo run (WC201-R012).
