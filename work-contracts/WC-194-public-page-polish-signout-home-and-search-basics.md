# WC-194 - Public Page Polish, Sign-Out To Home, And Search Basics

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-194 |
| Office | Platform IT Expert (INST-010) |
| Initiative | IB-196 (public landing page follow-up to WC-193, merged as PR #685) |
| Status | BUILT and tested in Docker; the Demo view waits for a Founder-started deployment (implementation authorized by the Founder, 2026-12-03) |
| Founder assignment | Current conversation, 2026-12-03: investigation of six points, then "please open a work contract and implement, test and give me new pr for approval" |
| Roadmap note | Not an item of `ROADMAP.md`; it runs on the Founder's instruction and `ROADMAP.md` is not edited |
| Baseline | `origin/main` at `ee221378` (merge of PR #685) |
| Constitutional basis | C-002, C-042, C-059, C-063 |

## Problem (evidence from the 2026-12-03 investigation)

| # | Defect | Cause |
|---|---|---|
| 1 | The home page jumps up about 47px (85px on mobile) after it loads | The announcement bar is drawn open by the server and hidden after load, once the browser has read its "dismissed" flag from `localStorage`. The cookie banner is also drawn first and hidden after load |
| 2 | Sign-out ends on the login launcher, not the home page | Sign-out sets `state=waooaw-home-after-logout`, but the login page ignores it (Keycloak only allows `/login` as the return address, see WC-119) |
| 3 | Closing the login page after sign-out feels heavy | The page change re-renders the whole public shell and replays defect 1. Defect 2's fix removes the usual route to it |
| 4 | The browser tab icon is the logo on a white square, 512px, no small sizes, no Apple icon | `app/icon.tsx` |
| 5 | "Insights" is a weak search and social label | `config/site.ts` (nav and footer), blog page title |
| 6 | Search and share basics are stale | Home title and description use the old positioning; the share image is the 1.4MB square logo; hreflang lists 11 languages that all point at one English URL; the sitemap date is fixed to 2026-08-30; no Offer data for the published price |

## Design

| Decision | Choice |
|---|---|
| 1 Announcement and cookie banner | The dismissal and the consent choice are remembered in cookies the server can read. The public layout reads them and draws the bars in their final state, so nothing moves after load. The announcement cookie (`waooaw-announcement`, value = campaign revision, one year, SameSite=Lax) only remembers a closed banner: it is not tracking and needs no consent. The old `localStorage` flag is still read once and then replaced by the cookie, so earlier visitors see the bar at most one more time |
| 2 Sign-out | `app/(auth)/login/page.tsx` redirects `state=waooaw-home-after-logout` to `/`. Keycloak, the logout route, account switching and registration reset are not touched. The test that said "keeps a completed normal logout on the login page" is replaced |
| 3 Close login | Fixed by 1 and 2; no change to the auth dialog |
| 4 Tab icon | Static transparent PNGs cut from the approved logo mark only, with no words (the mark is cropped to its own edges so it fills the icon): 32px, 192px and 512px, an Apple touch icon (180px, navy background because iOS paints transparency black) and a maskable 512px (navy background, safe padding). `app/icon.tsx` is removed; the manifest, root metadata and the offline cache pattern point to `/icons/`. The social share card is a banner image, not an icon, and carries the headline |
| 4b Hero images by theme | Founder, 2026-12-03: the four hero illustrations were drawn for the dark page and look wrong on the light theme. Four matching light illustrations are added (WebP, 448px and 768px). Both are in the page and the theme CSS shows one; the hidden one is never downloaded. In the light theme the frame, caption and shadows follow the light tokens |
| 5 Menu label | "Blog" in the nav, the footer and the blog page title and heading. The URL stays `/blogs`. "Research" is not used because it would claim more than the articles show |
| 6 Search basics | New home title and description for the current positioning; a 1200x630 share card (about 100KB, replaces the square logo for share previews); hreflang removed until real translations exist; the home sitemap date is current; a `Service` with an `Offer` for Digital Marketing on the home page, from the typed offer config ("from 2000 INR a month, GST included"); optional Google and Bing site-verification tags read from environment variables and absent by default |
| Not done here | GA4, server tag manager and Meta Pixel stay off (WC-078: activation needs the Founder's IDs and consent wiring). More blog posts need Founder-approved content (C-002). Translations of the home page |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC194-R001 | The server draws the announcement bar and the cookie banner in their remembered state: with the cookies present, neither is in the first HTML, and the page does not move after load (measured layout shift 0 with the bar dismissed and with it open) |
| WC194-R002 | Dismissing the bar sets `waooaw-announcement` to the campaign revision; a different revision shows the bar again; a legacy `localStorage` dismissal is migrated to the cookie |
| WC194-R003 | `/login?state=waooaw-home-after-logout` redirects to `/`; `/login`, account-switch and `waooaw-register-after-logout:*` behave as before |
| WC194-R004 | The tab icon files exist and are transparent PNGs of the approved logo; the root metadata, the manifest and the offline cache refer to them; `app/icon.tsx` is gone |
| WC194-R005 | The nav, the footer and the blog page say "Blog"; the URL is `/blogs` |
| WC194-R006 | Home title and description match the current positioning and contain no outcome, trial or duration claim; the share card is 1200x630 and under 150KB and is used by Open Graph and Twitter; no hreflang is emitted |
| WC194-R007 | The home page carries a `Service` with an `Offer` whose price, currency and GST flag come from `config/public-offer.ts`; no rating, review or customer count |
| WC194-R008 | Site-verification tags for Google and Bing are emitted only when their environment variables are set |
| WC194-R009 | Nothing else changes: the login and registration screens, Keycloak settings, the logout route, the signed-in applications and middleware have no diff |
| WC194-R010 | In the light theme the home hero shows the light illustrations, in the dark theme the dark ones; the other theme's drawing is not downloaded; the caption stays readable in both themes |

## Authority And Scope

In scope: `web/app/layout.tsx`, `web/app/(public)/layout.tsx`, `web/app/(public)/page.tsx`, `web/app/(public)/blogs/page.tsx`, `web/app/(auth)/login/page.tsx` (one redirect), `web/app/manifest.ts`, `web/app/sitemap.ts`, `web/next.config.mjs` (cache pattern), the announcement bar, consent controller, app shell and footer config, `web/lib/public-seo.ts`, icon and share-card images under `web/public/`, and the tests that name any of these. Out of scope: Keycloak and Terraform, the logout route, analytics activation, new dependencies.

## Stop Conditions

- A change would need a Keycloak or Terraform change: stop and tell the Founder.
- The login or registration screens would change: stop.
- The share card or icons cannot be produced from the approved logo without redrawing it: stop.

## Open Questions For The Founder

| Id | Question |
|---|---|
| Q1 | Google Search Console, Bing Webmaster Tools and GA4 need your accounts and IDs. You said configuration goes to Azure Key Vault and you will add it from the Founder screen. The page already reads `GOOGLE_SITE_VERIFICATION` and `BING_SITE_VERIFICATION` from its environment and shows nothing when they are empty. Getting a Key Vault value into that environment is Terraform work on the web container (stop condition above), so it is a separate contract. GA4, a tag manager and Meta Pixel stay off |
| Q2 | Blog posts for small-business owners need your approval of the wording before they are published |

## Implementation Record

| Date | Item | Result |
|---|---|---|
| 2026-12-03 | Contract opened | Written before code |
| 2026-12-03 | Build | Cookie-remembered bars drawn in final state; sign-out redirect; transparent W-mark icons and share card; Blog label; new home title and description; hreflang removed; home `Service` and `Offer`; optional Google and Bing verification; light hero illustrations by theme; contract R010 added at the Founder's request |
| 2026-12-03 | Docker checks | `tsc` clean; biome and `next lint` clean; web jest whole suite 1839 passed, 4 skipped, 0 failed; production build passes |
| 2026-12-03 | Browser checks (Chromium, production build) | Layout shift 0 for a first visit and for a returning visitor; with the cookies the first HTML has neither bar; `/login?state=waooaw-home-after-logout` lands on `/` while `/login` opens; icons, manifest and share card answer 200; both themes show the right illustration on all four tabs; verification tags appear only with the variables set. E2E: `WC193`, `WC194`, `WC105-R025`, `WC083`, `WC094`, accessibility gate tests: 64 passed |
| 2026-12-03 | Result against main | `WC094-A01` (logout returns to the home page) failed on main and now passes |
| 2026-12-03 | Failures not caused by this contract | `wc083` login geometry (passes or fails between runs on the same code, in the login dialog this contract does not touch); `PA-ACC-16` (`#main-content` twice for a moment while a slow route streams, already recorded in WC-193); `PA-ACC-06` and `PA-ACC-02` only when the test server's origin is not `https://waooaw.com` or the compact page is used, as in WC-193 |
| 2026-12-03 | Open | The Demo view after a Founder-started deployment; Key Vault to environment wiring (new contract); blog posts (Founder wording); GA4 and Search Console switch-on |
