# Customer Portal Skin Amendment

**Document type:** Architecture Reference - UX amendment
**Office:** Platform IT Expert (INST-010), on Founder instruction
**Work Contract:** WC-200
**Status:** RATIFIED by Founder merge of the pull request that adds this file. Until then it is a proposal and the visual system contract is unchanged
**Amends:** `hybrid-visual-system-contract.md` (Token Layers, Visual Review Gate, Focus, Motion, and Feedback)
**Unchanged:** `constitutional-ux-vocabulary.md`, the Constitutional Color Rules, the Asset and Imagery Policy, Emergency Stop requirements, `CONSTITUTION.md` and `GENESIS.md`
**Constitutional basis:** C-001, C-042, C-049, C-059, C-063, C-065, C-071, C-076

## Founder Instruction

> "look professional (instead of dry field entry application)", "There shall be gamification ui / skin", "this ui / skin shall be engaging"
> "carry this skin options to our waooaw customer portal. So customer can change it on the fly."
> "Calm Pulse is good as default and let customer choose Classic" and "give color palette to customer"

The approved design source is the wireframe in `portal-skin-poc/` and the concept note `customer-portal-skin-concept.md`. The wireframe is a design input and never a runtime.

## Scope

The signed-in customer shell only (`.app-shell-customer`). Public, sign-in and Founder pages keep today's look. Menus, routes, page layouts, flows, copy and APIs do not change.

## Amendments

| # | Ratified rule | Amended rule |
|---|---|---|
| A1 | Token Layers: primitive, semantic, constitutional. "Every component consumes semantic or constitutional tokens" | A **skin layer** is added between the semantic layer and the components. A skin is a block of values for surface, line, text, accent, corner, depth and tint. Components consume tokens only. A skin never defines a constitutional token |
| A2 | Constitutional Color Rules | **Unchanged.** `--color-override`, evidence green, pending orange, error red and boundary blue (`--blue`, `--color-brand-blue`) cannot be set by a skin or by a customer palette. Emergency Stop keeps its 7:1 contrast, 56px target and place |
| A3 | Visual Review Gate: no "decorative imagery, glow, or gradients unrelated to a command or state" | Two uses are allowed. An **identity tint**: a faint wash of the accent on a card, at most 22 percent. A **command glow**: a soft glow under the primary command. Nothing else is a decorative gradient or glow. Gradient text, stock imagery and ornamental SVG stay prohibited |
| A4 | Durations are 150, 250 and 400 ms and no other | One **ambient pulse** of 2400 ms is allowed, only on an element marked `data-live="true"`. A page sets that mark only when the platform reports current work for the item. The pulse stops under the operating-system reduced-motion setting, under the saved workspace reduce-motion setting and by the customer's pulse-off choice. It never flashes and never blocks Emergency Stop |
| A5 | Contrast: 4.5:1 text, 3:1 focus and graphics, 7:1 Emergency Stop | **Unchanged**, and extended to custom colours: the palette code computes a readable text colour and icon colour for any accent, and tests prove it for every skin, theme, tone and preset |
| A6 | Cards inside cards are prohibited | **Unchanged.** Tint and depth apply to existing cards only |
| A7 | Theme and language are browser cookies | `waooaw-skin` and `waooaw-palette` follow the same handling. They hold cosmetic choices and no personal data (C-063). Server-side saving to the account needs a settings field and is a separate Work Contract |

## The Skins

| Skin | Role | Look |
|---|---|---|
| **Calm Pulse** | Default when the customer has not chosen | Deep layered surfaces, a quiet blue accent, faint tint, soft shadow, live pulse |
| **Classic** | Today's look, with softer lines | Flat surfaces, 6 and 8 px corners, no tint, no pulse |
| **Sunrise** | Warm choice | Dark: the brand orange `#f58b20`, taken from the right edge of the logo's final W. Light: a muted gold `#ad994c` with a deeper gold `#8a6d00` for small text and icons |

Every skin is complete in light and dark. The values live in `web/app/skins.css` and nowhere else.

## The Customer Palette

Settings offers six accent presets (the logo blue, green and orange, violet, teal and rose) and any custom colour, plus surface tone (neutral, cool, warm, ink or paper), corner style (sharp, soft, round), depth (flat or rich) and the live pulse on or off. A palette changes only the tokens in A1. Choosing a skin clears the palette. The computed text, icon and fill colours stay at the contrast floors for any accent.

## Honesty About Gamification (C-049)

The skin changes how real state looks and adds no data. No points, levels, ranks or scores are shown. A live pulse appears only beside work the platform reports. Customer wording stays plain and needs no manual.

## Rules The Implementation Must Still Meet

Unchanged and tested: WCAG 2.1 AA contrast and focus, 44px touch targets, status never by colour alone, logical CSS properties and right-to-left layout, Noto Sans stack with locale subsets, all eleven locales (C-042), light and dark themes, keyboard operation, and reduced motion.

## Evidence

| Rule | Test |
|---|---|
| A1, A2 | `web/tests/contracts/wc200-skins-css.test.ts`: colour literals only in token blocks, no status or brand token declared, every rule scoped to the customer shell |
| A4 | Same file: allowed durations, pulse only on `data-live`, reduced-motion blocks |
| A5 | Same file and `web/lib/skin.test.ts`: contrast across every skin, theme, tone, preset and sampled custom colours |
| A7 | `web/lib/skin.test.ts` and `web/components/shell/SkinControls.test.tsx`: cookie parsing rejects anything unknown; choices apply with no reload |

Not claimed: real-portal screenshots, axe and the 360px read-back. They need a Founder-started Demo run (WC200-R011).
