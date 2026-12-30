# WC-232 experience qualification: re-run on the fixed tree

Date 2026-12-30. Tree: commit 3a2ad46a7 plus one CSS line in `native-conversation.css` (D8, the only product edit allowed). Affected checks only were re-run on fresh production builds; other rows carried from the earlier run on bb4b9ce34. Nothing committed or pushed. Data: `results.json`, `row-results.csv`, `shots/` and `focus-puzzle-piece.png`.

## Environment

Existing `waooaw-validation-runner-typescript` image: production `next build` (`NEXT_PUBLIC_WC232_INTENT_FIRST=true`) and `next start` (`WC232_EXPERIENCE_ENABLED=true`) of a scratch copy of `web/`, a synthetic Business Platform stub, a minted synthetic session, Playwright 1.62 with the pre-installed Chromium and axe-core 4.12. Theme, skin and locale come from cookies. Stack and scratch files were removed afterwards. Isolated, local only; no live service.

## Not run (unchanged)

The journey acceptance pack with synthetic customers: it needs an Azure login, Demo synthetic customers, Key Vault reads and Demo provider credentials, and it targets the live Demo environment. No real Business Platform, Keycloak, Postgres, model, voice, WhatsApp or payment. Mobile keyboard / visual viewport was not emulated. Every result is UI mechanics against a stub.

## Results: 245 checks, 241 PASS, 4 FAIL (previous run: 237 PASS, 8 FAIL; first run 183 PASS, 62 FAIL)

| Check | Result |
|---|---|
| Render, no error boundary | 24/24 |
| Horizontal overflow, 390 px and desktop, incl. Urdu | 24/24 (was 22/24; the Urdu 390 px overflow is fixed) |
| Theme attribute / RTL dir and lang | 18/18, 6/6 |
| axe colour contrast | 24/24 |
| Shell, skip links, rights dock present (incl. /native) | 24/24 (was 0/6 on /native) |
| Skip-to-rights within 12 Tab presses | 9/9 |
| Keyboard traversal without trap | 9/9 |
| Focus ring on every stop (desktop) | 9/9 (SVG piece has its own ring) |
| 200% zoom (640 CSS px) | 6/6 |
| 320 px reflow | 6/6 (was 2/6) |
| Reduced motion | 3/3 |
| Emergency Stop in view on load, 6 rights listed | 2/2 |
| axe other rules | 20/24 (4 fail, all the legacy employment-workspace region, D5) |
| Target size 44 px (experience surfaces) | 24/24 (was 0/24) |
| Target size 24 px (WCAG 2.2 AA) | 24/24 (was 6/24) |

## D1 reproduction (fixed)

Trial native page, switches on: tile "Where you sell" pinned by Enter on the tile list (chip "Pointing at: Where you sell"), released by Space; Tab reached a jigsaw piece and Enter pinned it. A typed message and Enter then POSTed `contextHint {contextKey: INDUCTION, subjectReference: p1}`, `expectedSourceVersion 0001` and `contextVersion`, with no skill chosen, and the chip released after the accepted send.

## Measurements (scripted mechanics, not customers)

Taps to the professional from 8 screens at 2 viewports: at most 1. Review step (select draft, approve): 2 taps, median 393 ms, p90 439 ms over 10 runs on a local stub. A fact sent on desktop shows in place on a second surface (mobile web, same session); an unsent draft survives a width switch and reload. WhatsApp and a real handoff not run.

## Remaining failures

- **D5 (legacy):** axe `scrollable-region-focusable` on `section[aria-labelledby=employment-workspace-title]`, 4 rows (hired relationship page, desktop, all variants).
- **Emergency Stop 32 px** in the application header stays by design (WC-190 R006); it is outside the target-size checks.

## Defect retest

D1, D2, D3, D4, D6, D7 fixed. **D8 fixed** after the one-line CSS change in `web/app/(application)/native-conversation.css`: `.nt-groups` gets `position: relative`. Cause: the chips contain absolutely positioned visually-hidden text; the scroller was not positioned, so that text escaped the overflow clip and widened the page to 415 px at 320 px. Retest on a fresh build: 320 px reflow 6/6 (dark and Urdu, three pages), 390 px and desktop overflow 24/24, chip scroller still scrolls inside the container (client 246, scroll 438). D5 remains.

## Register mapping (`row-results.csv`, 17 rows: 6 PASS_BROWSER, 0 FAIL_BROWSER, 11 PARTIAL_BROWSER)

6 PASS_BROWSER (M07-A12-01, M07-A12-02, M07-A16-01, M07-A16-02, M07-A16-03, M07-A09-01), 11 PARTIAL_BROWSER (M07-A09-02, M02-A08-02, R09-01, R09-03, M05-A12-01, AR-01-01, M01-08, CSA-A01-01, ADD-37, and CSA-A10-01 and CSA-A10-04 as scripted mechanics only). M07-A12-03, M02-A08-01, M04-A12-01 and R09-04 are unmapped: no mobile keyboard was emulated. M07-A16-04/05, M07-A12-04 and CSA-A10-02/03/05 are unmapped.

## Parity (evidence only; `retirement.ts` unchanged)

All three legacy paths remain NOT DEMONSTRATED: J02 now passes on stub mechanics (subject carried, pin released), J06 passes on mechanics, J08 and J09 partial; J01, J03, J04, J07 not demonstrable here. See `results.json` `parity`.
