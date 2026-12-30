# WC-232 experience qualification: re-run on the fixed tree

Date 2026-12-30. Tree: HEAD bb4b9ce34 plus a test-only edit; nothing committed or pushed, no product source edited. Data: `results.json` (245 check rows, measurements, parity, defect retest), `row-results.csv` (register mapping), `shots/` (18 downscaled JPEGs, about 0.75 MB; the earlier screenshots were replaced) and `focus-puzzle-piece.png`.

## Environment

Existing `waooaw-validation-runner-typescript` image: production `next build` (`NEXT_PUBLIC_WC232_INTENT_FIRST=true`) and `next start` (`WC232_EXPERIENCE_ENABLED=true`) of a scratch copy of `web/`, a synthetic Business Platform stub, a minted synthetic session, Playwright 1.62 with the pre-installed Chromium and axe-core 4.12. Theme, skin and locale come from cookies. Stack and scratch files were removed afterwards. Isolated, local only; no live service.

## Not run (unchanged)

The journey acceptance pack with synthetic customers: it needs an Azure login, Demo synthetic customers, Key Vault reads and Demo provider credentials, and it targets the live Demo environment. No real Business Platform, Keycloak, Postgres, model, voice, WhatsApp or payment. Mobile keyboard / visual viewport was not emulated. Every result is UI mechanics against a stub.

## Results: 245 checks, 183 PASS, 62 FAIL (earlier run: 224, 173, 51)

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
| 320 px reflow | 2/6 (relationship page passes; both /native pages fail, body 386 vs 320) |
| Reduced motion | 3/3 |
| Emergency Stop in view on load, 6 rights listed | 2/2 |
| axe other rules | 8/24 (4 fail on the legacy employment-workspace region, D5; 12 fail on target-size on /native, D6) |
| Target size 44 px (experience surfaces) | 0/24 |
| Target size 24 px (WCAG 2.2 AA) | 6/24 |

## D1 reproduction (fixed)

Trial native page, switches on: tile "Where you sell" pinned by Enter on the tile list (chip "Pointing at: Where you sell"), released by Space; Tab reached a jigsaw piece and Enter pinned it. A typed message and Enter then POSTed `contextHint {contextKey: INDUCTION, subjectReference: p1}`, `expectedSourceVersion 0001` and `contextVersion`, with no skill chosen, and the chip released after the accepted send.

## Measurements (scripted mechanics, not customers)

Taps to the professional from 8 screens at 2 viewports: at most 1. Review step (select draft, approve): 2 taps, median 393 ms, p90 439 ms over 10 runs on a local stub. A fact sent on desktop shows in place on a second surface (mobile web, same session); an unsent draft survives a width switch and reload. WhatsApp and a real handoff not run.

## Remaining failures

- **D6 (medium, new finding):** `native/page.tsx` does not import `../../experience.css`. The shell now wraps `/native` but is unstyled there: skip links 97x17 (min-height 0 px; 44 px on the relationship page), shell controls under 44 px, axe `target-size` on `a[href$="#xp-outcome"]`, and 320 px body overflow (386 px). This causes the 16 native-page 44 px failures (the other 8 are D7) and all 4 reflow failures.
- **D7 (low):** "Download everything learned" in LearningLedgerPanel: 178x17 (English), 178x31 (Urdu); the only 44 px failure left on the relationship page.
- **D5 (legacy, as stated):** axe `scrollable-region-focusable` on `section[aria-labelledby=employment-workspace-title]`.
- Emergency Stop stays 32 px by design (WC-190 R006); it is not counted as a defect.

## Defect retest

D1 fixed (verified). D2 partly: shell present on /native, styling missing (D6). D3 fixed at 390 px. D4 partly (see D6, D7). D5 remains.

## Register mapping (`row-results.csv`, 17 rows)

4 PASS_BROWSER (M07-A12-02, M07-A16-01, M07-A16-02, M07-A09-01), 2 FAIL_BROWSER (M07-A12-01, M07-A16-03), 11 PARTIAL_BROWSER (M07-A09-02, M02-A08-02, R09-01, R09-03, M05-A12-01, AR-01-01, M01-08, CSA-A01-01, ADD-37, and CSA-A10-01 and CSA-A10-04 as scripted mechanics only). M07-A12-03, M02-A08-01, M04-A12-01 and R09-04 are unmapped: no mobile keyboard was emulated. M07-A16-04/05, M07-A12-04 and CSA-A10-02/03/05 are unmapped.

## Parity (evidence only; `retirement.ts` unchanged)

All three legacy paths remain NOT DEMONSTRATED: J02 now passes on stub mechanics (subject carried, pin released), J06 passes on mechanics, J08 and J09 partial; J01, J03, J04, J07 not demonstrable here. See `results.json` `parity`.
