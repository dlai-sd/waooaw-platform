# WC-193 - Public Home Page Replacement With The Approved Midnight Template

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-193 |
| Office | Platform IT Expert (INST-010) |
| Initiative | IB-195 (public landing page), amends the home route of WC-078 |
| Status | SPECIFIED. Standards amended (`architecture/reference/ux/public-home-theme-amendment.md`). Application code NOT started: it waits for the Founder's explicit authorization of this session's implementation |
| Founder assignment | Current conversation, 2026-12-02: "good. this final. Now look at ui ux standards defined by waooaw and replace home page with this page keeping perfect compliance with it." and "do not change login and registration screens." and "dont aask me implementation details - i gave you approved theme template. so you may need to tune waooaw ui standards on color and font etc." |
| Roadmap note | Not an item of `ROADMAP.md`. Started on the Founder's instruction in this conversation; `ROADMAP.md` is not edited |
| Baseline | `origin/main` at `472c219b` |
| Constitutional basis | C-001, C-002, C-042, C-059, C-063 |
| Design source | `architecture/reference/ux/home-template/` (approved), `architecture/reference/ux/public-home-theme-amendment.md` (ratified amendments A1 to A11) |

## Problem

The live home page (`web/app/(public)/page.tsx`) uses three colour languages, a full-width header, hero and trust band beside 1280px sections, a four-versus-three professional mismatch, unlabelled invented figures, and a Platform DNA band aimed at funders. The Founder judged it neither appealing to customers nor right for the small-business owner, iterated a static template through four versions, and approved the last one as final.

## Design

| Decision | Choice |
|---|---|
| Scope | The logged-out public shell (header and footer through `AppShell variant="public"`) and the home route. Other public pages keep their content and receive the new look only through tokens, in both themes |
| Not touched | `app/(auth)`, `app/@authModal`, the login and registration screens, `(application)`, `(founder)`, API routes, middleware, identity and consent behaviour |
| Theme | Midnight (dark) default for the logged-out public site, full light variant, system preference honoured. New tokens `--color-cta` and four `--color-sector-*` in `web/config/theme.ts` and `globals.css`, each with both theme values. No hardcoded colour in a component |
| Components | Named server components with typed content input: `PublicHero` (headline, commands, `HeroTabs` client island with four WebP panels), `CapabilityCaptions` (client island with Pause), `FeatureOnePlatform`, `FeatureYouSteer` (client island, interactive tuning demo), `FeatureWhatsAppWeb`, `FeatureWrittenRules` (client island, Emergency Stop demonstration switch), `FinalAction`. Existing `PublicFooter`, `StructuredData`, `AcquisitionController` and `ConsentController` are reused |
| Content | Every sentence comes from the locale catalogue and typed content files (`web/lib/professional-journey-content.ts`, `web/config/marketing.ts`), English complete, other locales falling back as they do today. Professionals and "Joining soon" status come from `listPublicProfessionals()`; the price teaser comes from typed config, not a literal in a component |
| Truthful claims | Before shipping, each factual line is checked against what the platform does today (spending inside a budget, WhatsApp-led daily work, approval choices, "Works on" lines). A line that cannot be shown to be true today is reworded as a capability statement, not left in |
| Images | The four approved illustrations converted to WebP (at most 50KB each, `width`, `height`, `srcset`), first one eager, the rest loaded on first use of their tab. The approved logo asset is optimised to under 100KB for the header (the 1.4MB file is not shipped) |
| Motion | Still by default. Captions and the tuning demonstration follow amendment A7 (Pause control, stop on hover and focus, none under reduced motion) |
| Layout | One page container (1200px maximum) for header, hero, sections and footer. Nothing full-bleed except the background wash. Compact, intermediate and expanded layouts change by content, with logical properties throughout |
| Tests replaced | `PublicExperience.test.tsx` and `tests/e2e/wc078-public-acquisition.spec.ts` assertions that expect the retired composition, headline, Platform DNA band on home and the Autonomy Handoff Console are rewritten for the new composition. The footer, consent, legal, SEO and structured-data assertions stay as they are |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC193-R001 | The public shell and home route render the approved midnight design on tokens: midnight default, complete light variant, `--color-cta` used only on the primary acquisition command, `--color-sector-*` used only to identify a profession, and no hardcoded colour in any component |
| WC193-R002 | The home composition is exactly amendment A11, with the headline "Hire. Tune. Work. Trust.", the four hero tabs (Welcome, Hire, Onboard, Run) with no title bar and no caption text, the four feature sections and the final action, all text from the catalogue and typed content |
| WC193-R003 | Typography and layout follow the amended scale: no `clamp()` or viewport-unit sizes, zero letter spacing, nothing below 12px, one 1200px container for header, hero, sections and footer, no horizontal overflow at 360, 390, 768, 1366, 1920 and 2560px, logical properties only, and the right-to-left rendering is intact |
| WC193-R004 | Accessibility: axe finds no serious or critical violation in either theme; every control is keyboard operable with a visible focus; the tab set follows the ARIA tabs pattern; targets are at least 44px; no status uses colour alone; the skip link is first |
| WC193-R005 | Motion: the captions and the tuning demonstration have a keyboard-operable Pause, stop on hover and focus, are static under `prefers-reduced-motion`, and the tuning demonstration stops on the first interaction; nothing flashes |
| WC193-R006 | Performance on the home route under the 4G profile: first render at most 200KB compressed, initial JavaScript at most 125KB gzipped, layout shift at most 0.10, largest contentful paint at most 2.5s, interaction to next paint at most 200ms; hidden tab images are not fetched before first use |
| WC193-R007 | Truthfulness: DMA is the only professional shown as available; the others read "Joining soon"; the price teaser reads "From ₹2,000/month, GST included" from typed config; no testimonial, rating, outcome figure, customer count, duration or trial term appears; each factual line is verified or reworded (design table) |
| WC193-R008 | Nothing outside scope changes: `app/(auth)`, `app/@authModal`, the login and registration components, their tests and the middleware have no diff; the login and registration screens and the auth dialog opening from the new header still pass their existing tests and render legibly over the midnight home |
| WC193-R009 | Public contact and legal identity are unchanged: the single public address, CIN, address, Grievance Officer, legal links and cookie preferences control; Platform DNA remains on other public pages and is absent from home |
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

None. The Founder's rulings of 2026-12-02 are recorded in amendments A1 to A11.

## Implementation Record

| Date | Item | Result |
|---|---|---|
| 2026-12-02 | Standards amendment, approved template placed in the repository, this contract | Written; no application code |
