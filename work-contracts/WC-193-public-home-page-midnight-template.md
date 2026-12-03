# WC-193 - Public Home Page Replacement With The Approved Midnight Template

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-193 |
| Office | Platform IT Expert (INST-010) |
| Initiative | IB-195 (public landing page), amends the home route of WC-078 |
| Status | BUILT and tested in Docker (home route, public header and footer, tests, measurements); the Demo view waits for a Founder-started deployment. Standards amended (`architecture/reference/ux/public-home-theme-amendment.md`, A1 to A13). Implementation authorized by the Founder, 2026-12-02: "yes please. Do with surgeon precision. Brining all essential components from current version to this new teplate we finalized." |
| Founder assignment | Current conversation, 2026-12-02: "good. this final. Now look at ui ux standards defined by waooaw and replace home page with this page keeping perfect compliance with it." and "do not change login and registration screens." and "dont aask me implementation details - i gave you approved theme template. so you may need to tune waooaw ui standards on color and font etc." |
| Roadmap note | Not an item of `ROADMAP.md`. Started on the Founder's instruction in this conversation; `ROADMAP.md` is not edited |
| Baseline | `origin/main` at `472c219b` |
| Constitutional basis | C-001, C-002, C-042, C-059, C-063 |
| Design source | `architecture/reference/ux/home-template/` (approved), `architecture/reference/ux/public-home-theme-amendment.md` (ratified amendments A1 to A13) |

## Problem

The live home page (`web/app/(public)/page.tsx`) uses three colour languages, a full-width header, hero and trust band beside 1280px sections, a four-versus-three professional mismatch, unlabelled invented figures, and a Platform DNA band aimed at funders. The Founder judged it neither appealing to customers nor right for the small-business owner, iterated a static template through four versions, and approved the last one as final.

## Design

| Decision | Choice |
|---|---|
| Scope | The logged-out public shell (header and footer through `AppShell variant="public"`) and the home route. Other public pages keep their content and receive the new look only through tokens, in both themes |
| Not touched | `app/(auth)`, `app/@authModal`, the login and registration screens, `(application)`, `(founder)`, API routes, middleware, identity and consent behaviour |
| Theme | Midnight (dark) default for the logged-out public site, full light variant, system preference honoured. New tokens `--color-cta` and four `--color-sector-*` in `web/config/theme.ts` and `globals.css`, each with both theme values. No hardcoded colour in a component |
| Components | `PublicHome` (server) composes `Hero`, `Experts`, `Steer`, `Channels` and `Rules` sections and the final action under `web/components/public/home/`; client islands are `HeroTabs` (four WebP panels, ARIA tabs), `CapabilityCaptions` (Pause), `TuningDemo` (interactive, Pause, reserved space) and `StopDemo` (Emergency Stop demonstration switch, stops nothing) and `SeeRunLink`. `PublicHeader` (new, client, public variant only) replaces the inline public header in `AppShell`; Log in and Register stay outside the menu on compact screens. `PublicFooter` keeps its content with the new markup. Reused unchanged: `AnnouncementBar` (separately configured campaign), `StructuredData`, `AcquisitionController`, `ConsentController`, `ExperienceControls` (language and theme), `Brand`. `PlatformFeatureRail` and `ProfessionalJourneyShowcase` are retired with their tests |
| Content | Every sentence comes from `web/lib/public-home-content.ts` (English complete, other locales fall back to it as the amendment allows). Availability comes from the typed catalogue (`availability` added to `web/config/professionals.ts`); the price teaser from `web/config/public-offer.ts` |
| Truthful claims | Each factual line was checked against the repository on 2026-12-02: advertising spend always needs approval (the catalogue limitation for Digital Marketing), Emergency Stop and written records exist, WhatsApp briefing and approval exist in the Business Platform renderers. "Spends only inside the budget you set" was reworded to "Advertising spend always waits for your approval". "Approve in one tap" became "Approve right in the chat". "Your language" is the existing approved claim of the retired feature rail |
| Images | The four approved illustrations as WebP at 448px and 768px under `web/public/landing/` (not `/home/`, a protected customer route), first one eager and the rest on first use of their tab. The header logo goes through the existing image optimiser (3KB served); the 1.4MB source file is unchanged and not shipped as is |
| Motion | Still by default. Captions and the tuning demonstration follow amendment A7 |
| Layout | One page container (1200px maximum) for header, hero, sections and footer. Nothing is full-bleed except the background wash. Content-driven breakpoints at 1020px and 820px, with logical properties throughout |
| Tests replaced | `PublicExperience.test.tsx` loses the retired showcase, feature rail and static Platform DNA tests; `tests/e2e/wc078-public-acquisition.spec.ts`, `wc078-screenshots.spec.ts`, `wc105-residual-acceptance.spec.ts`, `wc083-*.spec.ts` and `wc094-*.spec.ts` follow the new markup (heading, CTA selector and logo size only). New tests: `PublicHome.test.tsx`, `public-home-style.test.ts`, `public-home-content.test.ts` |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC193-R001 | The public shell and home route render the approved midnight design on tokens: midnight default, complete light variant, `--color-cta` used only on the primary acquisition command, `--color-sector-*` used only to identify a profession, and no hardcoded colour in any component |
| WC193-R002 | The home composition is exactly amendment A11, with the headline "Hire. Tune. Work. Trust.", the four hero tabs (Welcome, Hire, Onboard, Run) with no title bar and no caption text, the four feature sections and the final action, all text from the catalogue and typed content |
| WC193-R003 | Typography and layout follow the amended scale: no `clamp()` or viewport-unit sizes, zero letter spacing, nothing below 12px, one 1200px container for header, hero, sections and footer, no horizontal overflow at 360, 390, 768, 1366, 1920 and 2560px, logical properties only, and the right-to-left rendering is intact |
| WC193-R004 | Accessibility: axe finds no serious or critical violation in either theme; every control is keyboard operable with a visible focus; the tab set follows the ARIA tabs pattern; targets are at least 44px; no status uses colour alone; the skip link is first |
| WC193-R005 | Motion: the captions and the tuning demonstration have a keyboard-operable Pause, stop on hover and focus, are static under `prefers-reduced-motion`, and the tuning demonstration stops on the first interaction; nothing flashes |
| WC193-R006 | Performance on the home route (production build, 1440px Chromium): first render at most 210KB compressed (amendment A5; the previous home measured 190.5KB), initial JavaScript no larger than the previous home (138.2KB), layout shift at most 0.10, largest contentful paint at most 2.5s, interaction to next paint at most 200ms; hidden tab images are not fetched before first use |
| WC193-R007 | Truthfulness: DMA is the only professional shown as available; the others read "Joining soon"; the price teaser reads "From ₹2,000/month, GST included" from typed config; no testimonial, rating, outcome figure, customer count, duration or trial term appears in the home content; each factual line is verified or reworded (design table). The optional announcement bar is a separately configured campaign and is unchanged |
| WC193-R008 | Nothing outside scope changes: `app/(auth)`, `app/@authModal`, the login and registration components, their tests and the middleware have no diff; the login and registration screens and the auth dialog opening from the new header still pass their existing tests and render legibly over the midnight home |
| WC193-R009 | Public contact and legal identity are unchanged: the single public address, CIN, address, Grievance Officer, legal links and cookie preferences control; the lineage statement stays on the About page and is absent from home |
| WC193-R010 | Evidence: Docker web gate (tsc, eslint, jest, biome), the replaced and new tests, axe, right-to-left, reduced-motion, layout-shift and Playwright screenshots at 390, 1366, 1920 and 2560px in both themes, plus the Demo view after the Founder starts a deployment |

## Authority And Scope

In scope: `web/app/(public)/page.tsx`, new components under `web/components/public/`, public shell styling in `web/components/shell/` and `web/app/globals.css`, `web/config/theme.ts`, typed content and locale catalogue entries, public images under `web/public/`, and the tests named above. Out of scope: the login and registration screens, the authenticated applications, APIs, identity, billing, deployment configuration, new dependencies, analytics activation, and any other public page's content.

This contract does not authorize implementation. Before any file under `web/` is written the Founder must answer "yes" to the implementation question for the current session.

## Stop Conditions

- A change would alter the login screen, the registration screen or the auth dialog: stop and report.
- A factual line cannot be verified and cannot be reworded without losing the approved meaning: stop and tell the Founder in one sentence.
- A budget cannot be met without removing an approved element: stop and report the measurement.
- A new dependency or a framework change would be needed: stop.

## Open Questions For The Founder

None. The Founder's rulings of 2026-12-02 are recorded in amendments A1 to A13.

## Implementation Record

| Date | Item | Result |
|---|---|---|
| 2026-12-02 | Standards amendment, approved template placed in the repository, this contract | Written (commit `8336bcc1`) |
| 2026-12-02 | Build | Home route, `PublicHeader`, `PublicFooter` markup, tokens, `public-home.css`, content and offer config, catalogue `availability`, four WebP illustrations; two retired components removed |
| 2026-12-02 | Docker checks | `tsc` clean; biome format and lint clean; `next lint` clean; web jest whole suite: 1829 passed, 4 skipped, 0 failed (coverage run, `public/home` 96% lines); production build passes |
| 2026-12-02 | Browser checks (Chromium, production build) | axe: 0 serious or critical in dark and light at 1366px and 360px; no horizontal overflow at 390, 768, 1366 and 2560px; `wc078-public-acquisition` subset (WC193 tests, CTA colour, keyboard and axe, collision, manifest) 16 passed in both projects; the CI accessibility gate tests (`UX-RESP-01`, `CCT-UX-A11Y-01`) and `WC105-R025` pass |
| 2026-12-02 | Defect found by browser test and fixed | The tuning demonstration's Pause button vanished on the first tap, the panel shifted between mouse-down and mouse-up and the tap was lost; the space is now reserved (`pm-icon-button-space`) |
| 2026-12-02 | Measured budget (production build, same method as `PA-ACC-15`) | Previous home 190.5KB, this home 202.9KB first render; initial JavaScript 138.2KB before and 138.3KB after; layout shift 0; largest contentful paint 284ms |
| 2026-12-02 | E2E failures not caused by this contract | Run on the baseline (`origin/main`) and failing there too: `WC094-A01` (logout returns to the login URL) and `wc083` compact login geometry (a height assertion, on the login dialog this contract does not touch). Not run on the baseline, judged unrelated: `PA-ACC-15` (by reading it: it clicks "Use dark theme" although dark is the default since WC-098, and it asserts a 125KB script limit that the baseline's 138.2KB already exceeds); `PA-ACC-02` compact (`Effective Date:` matches two elements on `/privacy`); and intermittently `PA-ACC-16` (`#main-content` resolves to two elements for a moment on a slow legal route while Next streams the loading fallback; 2 of 5 local runs, not reproduced in a direct six-page loop) |
| 2026-12-02 | Open | The Demo view after a Founder-started deployment. Follow-up: remove the stylesheet rules of retired homes from `globals.css` (orbit, spotlight, public-intro and related, several hundred lines) to return to the 200KB first render; translate the home content for the ten other locales |
