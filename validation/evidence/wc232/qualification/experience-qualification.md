# WC-232 batch E: experience qualification (isolated environment)

Date 2026-12-30. Branch `ib/232/native-ai-customer-experience` (nothing committed, no product source edited). Machine-readable results: `results.json` (224 check rows, measurements, parity, defects, limitations). Screenshots: `shots/` (20 JPEGs, downscaled) and `focus-puzzle-piece.png`; total folder about 1 MB.

## 1. Environment and switches

- Existing image `waooaw-validation-runner-typescript` only (no image built). Production `next build` then `next start` of a scratch copy of `web/` (node_modules from `/opt/waooaw-web`), one container with `--network host`, torn down at the end.
- Switches (isolated environment only): `WC232_EXPERIENCE_ENABLED=true` (runtime), `NEXT_PUBLIC_WC232_INTENT_FIRST=true` (build). Retirement switches `NEXT_PUBLIC_WC232_RETIRE_LEGACY_*` left off.
- Session: next-auth JWT minted with a synthetic secret (`WAOOAW_SERVER_SESSION_MODE=disabled` at start); theme, skin and locale selected by the `waooaw-theme`, `waooaw-skin`, `waooaw-locale` cookies.
- Business Platform: a synthetic stub (node http server) answering relationships, outputs (PUZZLE, PROFILE, GOALS), 13 workspace views (shapes generated from the generated TS models), real-work, learning ledger, alerts, delegated autonomy, calendar, package-fit, hire-continuity, context-version, contributions, billing. Stateful for approval and contributions.
- Browser: Playwright 1.62 with the pre-installed Chromium headless shell 1260; axe-core 4.12 (`@axe-core/playwright`, tags wcag2a, 2aa, 21a, 21aa, 22aa).
- Disk stayed above 6.5 GB free; one heavy process at a time.

## 2. Feasibility: journey acceptance pack with synthetic customers

**Not run. Not feasible here.** `scripts/run_acceptance_with_synthetic_customers.sh` drives the live Demo environment: it needs an Azure login (`~/.azure` is empty), run state from `scripts/run_demo_synthetic_customer.sh create`, Key Vault secret reads, and Demo Keycloak, Google, Razorpay and WhatsApp provider lanes. It has no local-stack mode, and using it would act on the deployed Demo environment, which this batch excludes. Missing: Azure login, Demo synthetic customers, Key Vault access, provider credentials. A local real stack (BP + Postgres + Keycloak + runtime) was not started either: the business-platform image cannot be built here (dotnet restore OOM) and the dll-in-test-runner route needs Postgres, Keycloak import and migrations beyond the disk and one-heavy-process limits. No journey S1 to S59 result is claimed.

## 3. Real-browser checks (stub BP, synthetic data)

Matrix: 3 pages (hired relationship page with shell, trial native page, hired native page) x 4 variants (dark/Calm Pulse/en, light/Classic/en, light/Sunrise/en, dark/Pulse/Urdu RTL) x 2 viewports (desktop 1440x900, mobile 390x844) = 24 loads, plus 320 px reflow and 200 % zoom (640x512 CSS px at DPR 2) on dark and RTL, reduced motion, keyboard traversal.

Result: **224 checks, 173 PASS, 51 FAIL.**

| Check | Result | Numbers |
|---|---|---|
| Surface renders (no error boundary) | PASS 24/24 | |
| No horizontal overflow | 22 PASS, 2 FAIL | FAIL: RTL, 390 px, both native pages: body scrollWidth 435 vs 390 (D3) |
| Theme attribute / RTL dir+lang | PASS 18/18 and 6/6 | `dir=rtl`, `lang=ur` |
| axe colour contrast (AA), 3 themes/skins + RTL | PASS 24/24 | 0 violations |
| axe other rules | 20 PASS, 4 FAIL | `scrollable-region-focusable` on legacy employment-workspace section, hired page (D5) |
| 320 px reflow | PASS 6/6 | |
| 200 % zoom | PASS 6/6 | |
| Reduced motion | PASS 3/3 | 0 running animations, 0 elements with transition or animation over 50 ms |
| Keyboard: skip links, traversal, rights skip | PASS 12/12 | skip-to-rights reached in 11 Tab presses from load on the relationship page, rights in view |
| Focus visibility | PASS 10/10 | 6 rows pass by override: the SVG puzzle piece shows its own ring (screenshot `focus-puzzle-piece.png`); the automated CSS-outline test flagged it |
| Emergency Stop in viewport on load, rights list present | PASS 2/2 | desktop and mobile, 6 rights listed, link targets HTTP 200 |
| Target size 44 x 44 (experience surfaces) | 4 PASS, 20 FAIL | offenders: skip links 97x17, "Download everything learned" 178x17, "Continue interview" 113x17, "See package options and billing" 846x17, resizer 12 wide, Emergency Stop 145x32, workspace nav 35 to 39 high (D4) |
| Target size 24 x 24 (WCAG 2.2 AA) | 7 PASS, 17 FAIL | 4 controls under 24 px on the relationship page (17 px high links) |
| Shell and rights dock on the /native route | 0 PASS, 6 FAIL | not mounted there (D2) |

Not separately verified: skip-link visual state, real screen reader, real touch keyboard. The conversation dock shows "Reconnecting" and "No skills are switched on" because the stub has no stream.

## 4. Measurements (scripted synthetic customer: mechanics only, not customers)

- Taps from any screen to the professional: 8 screens x 2 viewports; maximum 1 tap (a direct relationship link or the app-wide Conversation control; 0 when already on the professional). Target is at most 2: PASS.
- Straightforward review step (open relationship page, select the proposed draft, approve), 10 runs: 2 taps each (median 2, p90 2); time from navigation to "decision recorded" median 402 ms, p90 455 ms, including page load, against a local stub.
- Channel switch re-ask: a fact sent on desktop (stub-stored) appears in place on a second surface (mobile web, same session) and is not asked again: PASS. An unsent draft survives a width switch and reload: PASS. WhatsApp and a real cross-device handoff were not run; the handoff link opens without error but `HandoffEntry` needs a real workbench and operation frame (stub gives 404), so it was not drawn.
- Composer: choosing a tile pins it ("Pointing at: Where you sell"): PASS. Send carries `contextVersion`, no skill chosen: PASS. Send carries the pinned subject: **FAIL (D1)**. Pin released after send: **FAIL (D1)**.

## 5. WP6 parity (evidence only; `retirement.ts` unchanged)

| Legacy path | Journeys | Verdict from these runs |
|---|---|---|
| LEGACY_SKILL_SELECTOR | J02, J05 | NOT DEMONSTRATED. J02 fails on the new path (D1). J05 mechanics pass on the stub (no skill chosen, context version sent); planner and creative parts not exercisable. |
| LEGACY_RELATIONSHIP_BODY | J01, J03, J04, J06, J07, J08, J09 | NOT DEMONSTRATED. J06 mechanics PASS (10/10, negatives not run). J08 and J09 partial (erase confirm + POST; rights dock and Stop; dock absent on /native, D2). J01 not run. J03, J04 not demonstrable (continuity and package-fit shapes are stub guesses; they showed their honest unavailable states). J07 only the truthful "Not offered yet" state. |
| LEGACY_MATURITY_SCORE | J02, J04 | NOT DEMONSTRATED. J02 renders word-state tiles with counts and no numeric score, but its pin-to-contribution leg fails (D1). J04 not demonstrable. |

## 6. Defects found (not fixed)

- **D1 (high)** `web/components/conversation/ConversationExperience.tsx` `sendIntentFirst()` calls `sendIntent` without `subject`, and `sendMessage` returns at the `INTENT_FIRST` branch before the pin is released. Repro: build with `NEXT_PUBLIC_WC232_INTENT_FIRST=true`, run with `WC232_EXPERIENCE_ENABLED=true`, open `/relationships/<trial id>/native`, click tile "Where you sell", type, Enter. The POST body to `/api/conversations/<id>/contributions` has no `contextHint` or `subjectReference`, and the "Pointing at" chip stays.
- **D2 (medium)** `native/page.tsx` has no `RelationshipShell`: no skip links and no rights dock on `/native` (Emergency Stop stays in the app header).
- **D3 (medium)** RTL phone width: `button.nt-grp` overflows (left -59, right 65 at 390 px; body 435 px).
- **D4 (low)** controls under 44 px (some under 24 px), listed above.
- **D5 (low, legacy)** axe `scrollable-region-focusable` on the employment-workspace section.

## 7. Limitations (genuine)

See `results.json` `limitations`: no journey acceptance pack (no Azure login, Demo customers, Key Vault, provider credentials), no real BP/Keycloak/Postgres/runtime, no real model, voice, WhatsApp, payment or connection, stub-shaped hire and PROFILE data, mechanics-only timings, emulated mobile only, Urdu copy falls back to English with a notice.
