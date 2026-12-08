# Customer Portal Polish Amendment

**Document type:** Architecture Reference - UX amendment
**Office:** Platform IT Expert (INST-010), on Founder instruction
**Work Contract:** WC-204
**Status:** RATIFIED by Founder merge of the pull request that adds this file. Until then it is a proposal and the rules it names are unchanged
**Amends:** WC-201 L5 (responsive composition), the visual system contract for the landing page, and the Asset and Imagery Policy
**Unchanged:** `constitutional-ux-vocabulary.md`, the Constitutional Color Rules, Emergency Stop requirements, and every WC-200 to WC-203 rule not named below
**Constitutional basis:** C-001, C-023, C-042, C-049, C-059, C-063, C-065, C-071, C-076

## Founder Instruction

> "create new work contract for fixes to defects you identified and add below points ... Should one contract cover all 7, one PR, one Docker run at the end? - yes"
> "Is #1 the first priority? It affects every phone customer. - yes"
> "Make light photo exact light version of dark one."
> "follow styling of this section [02 Tune] to sections 1, 3 and 4"
> "i like this" (the third preview)

## Evidence

The synthetic customer walk of 2026-12-08 on Demo (87 checks, 75 passing) found five defects in the signed-in portal. The Founder found two on the landing page. The walk also showed that a skipped welcome is saved on the account and does not return, so the earlier worry that it returned on every page was wrong and the welcome rule is unchanged.

## Amendments

| # | Ratified rule | Amended rule |
|---|---|---|
| P1 | WC-202 M6 and WC-203 N4: the welcome is offered once and skippable | **Unchanged.** Only its phone placement changes: the sheet sits above the bottom menu and its targets are at least 44 px |
| P2 | WC-201 L5: no screen scrolls sideways. Responsive Composition | **The signed-in top bar fits a 360 px screen with Account and the menu button on screen and clear of the logo.** On phones the top bar takes two rows, the model picker shows only its icon and the dock-move button is hidden. The opened left menu has real width. Emergency Stop keeps its place, size and colour |
| P3 | Visual system contract: the landing page | **The cards in landing sections 01, 03 and 04 follow the 02 Tune card:** a solid panel, a faint edge and a wide soft shadow, with no coloured outline. Text, content and contrast floors are unchanged. The previews were a design input and are not shipped |
| P4 | Asset and Imagery Policy | **A light and a dark version of a landing picture show the same subject.** The light set is generated from the dark set |
| P5 | Unchanged | Every WC-200 to WC-203 rule not named above |

## What Does Not Change

Emergency Stop keeps its place, size, 7:1 contrast and colour. The status colours cannot be set by any skin, palette, density or layout. Contrast floors stay at 4.5:1 for text and 3:1 for focus rings. No endpoint, schema, backend, dependency, font or route is added. The look choices are saved on the account (WC-203); this amendment only corrects the words that still said "this browser" and sends a pending save when the page is hidden.
