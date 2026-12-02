# Public Home Theme Amendment

**Document type:** Architecture Reference - UX amendment
**Office:** Platform IT Expert (INST-010), on Founder instruction
**Work Contract:** WC-193
**Status:** RATIFIED by Founder instruction, 2026-12-02
**Amends:** `constitutional-ux-vocabulary.md` (sections 2.3, 2.5, 2.6, 3.2, 3.3, 4.0, 6.1, 9.3, 10.1), `hybrid-visual-system-contract.md` (Static HTML Review Status, Typography, Responsive Composition), `work-contracts/WC-078-public-acquisition-experience-plan.md` (Founder Decisions 2 and 4, Approved Landing Composition)
**Constitutional basis:** C-001, C-002, C-042, C-063

## Founder Instruction

> "good. this final. Now look at ui ux standards defined by waooaw and replace home page with this page keeping perfect compliance with it."
> "dont aask me implementation details - i gave you approved theme template. so you may need to tune waooaw ui standards on color and font etc."

The approved template is the design source of truth for the public home page. Where it conflicts with an earlier ratified rule, the rule is amended here once, and the implementation then complies with the amended rule without exception. Every rule not named here is unchanged.

## Approved Template

`architecture/reference/ux/home-template/` holds the approved static template (`index.html`, `styles.css`, `app.js`, `img/`). It is a design input and not a runtime (WC-078 PA-ACC-01 still holds: the App Router is the only production entry). Its logo is the approved asset `brand/waooaw-platform-logo.png`, used unmodified.

The Founder's decisions behind the template, recorded here so they need not be asked again:

| Decision | Founder answer |
|---|---|
| Primary visitor | The small-business owner. No funder page, funder wording or Platform DNA band on the home page |
| Positioning | A platform of many expert AI professions, not one agent. Only Digital Marketing is live; Agricultural Advisory, Private Tutor and Trading Advisory are shown as "Joining soon" |
| Price | "From ₹2,000/month, GST included" on Digital Marketing; no trial terms shown |
| Way of working | WhatsApp for the daily work, the web for steering |
| Sector colours | Marketing blue, Farming green, Learning teal, Markets violet |
| Hero | Four still illustrations behind four tabs (Welcome, Hire, Onboard, Run) with no title bar and no "Illustrative preview" caption; faceless professionals; calm colour close to the page theme |
| Typography feel | Calmer size and weight than the first drafts |

## Amendments

| # | Earlier rule | Amended rule |
|---|---|---|
| A1 | Light is the default theme (2.5) | The logged-out public site (header, home, footer) defaults to the **midnight** theme (dark). A complete light variant exists and the theme control and `prefers-color-scheme` still work as before. The authenticated application keeps its existing default |
| A2 | Brand orange `#F7941D` means pending governed work and may not be a button colour (visual system contract) | Pending orange is unchanged. A new semantic token `--color-cta` (value `#FF9F1C` in midnight, `#B45F00` fill with white text in light) is used **only** for the primary acquisition command ("Start a trial" or the approved label) on logged-out public surfaces. It is never used for status, decoration or inside the authenticated application. Where the CTA appears next to a status, the status keeps its text and icon, so colour is never the only signal |
| A3 | Four brand colours only (4.0) | Four sector tokens are added: `--color-sector-marketing` (blue), `--color-sector-farming` (green), `--color-sector-learning` (teal), `--color-sector-markets` (violet), each with midnight and light values meeting 4.5:1 for text. They identify a profession and never signal status |
| A4 | Type scale is Display 48, H2 24 (2.3) | Display becomes 56/1.1 expanded and 40/1.15 compact. A **Feature heading** role is added at 36/1.2 expanded and 28/1.25 compact for the four home feature sections and the final action. Sizes change at the content-driven breakpoints only (1020px and 820px): no `clamp()` or viewport units, and letter spacing is zero. Weight stays within 400 to 650 (Noto Sans variable; headings 600). Nothing is below 12px |
| A5 | No raster images above the fold; illustration SVG only; page weight 200KB (3.3, 3.2) | The four hero illustrations are WebP at 448px and 768px (`srcset`), with `width`, `height`, served from `/landing/` (not `/home/`, which is a protected customer route). The first image (at most 10KB at 448px) is the largest contentful paint element and is eager; the other three load on first use of their tab. The **first render** weighs at most **210KB** compressed: measured 2026-12-02 against the baseline, the previous home was 190.5KB, and this home is 202.9KB (+8.3KB hero illustration, +4.4KB public stylesheet, -0.4KB net everything else). The 200KB figure returns when the stylesheet rules of the retired home are removed from `globals.css` (follow-up). Initial JavaScript must not exceed the baseline (138.2KB measured; this home 138.3KB). Layout shift 0 and largest contentful paint 0.3s were measured. Stock photography, video backgrounds and any image above 100KB remain prohibited. All illustrations are faceless and carry no text and no brand logos of third parties |
| A6 | No image carousels, static card grids only (3.3) | Auto-advancing carousels remain prohibited. A user-activated tab set that shows one illustration at a time is permitted: ARIA tabs, arrow-key, Home and End navigation, one tab selected on load, and the whole text content present in the server-rendered HTML |
| A7 | No auto-playing animation that cannot be paused (2.6) | The rolling capability captions and the live tuning demonstration are permitted when they have a visible, keyboard-operable **Pause** control, stop on hover and focus, and are still for `prefers-reduced-motion` (the Pause control is then not shown because nothing moves). The captions are hidden from assistive technology because the same capabilities are listed in text for it. The tuning demonstration stops on the first interaction and reserves the space of its Pause control so that no layout shift can swallow a tap |
| A8 | Hero headline is "From trial to autonomous productivity - in minutes" (WC-078 Decision 2) | The hero headline is **"Hire. Tune. Work. Trust."** The "in minutes" headline is retired. No exact duration, outcome percentage, rating, customer count or trial term may appear in the home content. The Onboard tab may say that the professional tunes itself from the business details, without a number. The optional announcement bar is a separately configured campaign and is not part of the home content |
| A9 | Platform DNA strip on every page (10.1) and as home content family 10 (WC-078) | The home page has no Platform DNA band, funder wording or institutional story. The lineage statement remains on the About page |
| A10 | Login is "Log in", registration is "Register free" (9.3, 6.1) | The shared public header keeps the localised catalogue labels ("Log in", "Register") and keeps both outside the menu on compact screens (6.1). Home commands read "Start a trial", "See how it works" and "Meet the professionals". The login and registration screens, the auth modal and their wording are **not changed** by this amendment |
| A11 | Home composition has eleven content families (WC-078) | The home composition is: skip link, announcement bar (unchanged, optional), public header (logo 84px, 64px at 820px and below, 56px at 480px and below), hero with the four-tab illustration, capability captions, four feature sections ("One platform. Many professions.", "You steer. It works.", "WhatsApp for the work. The web for the wheel.", "An expert who never goes off-script."), final action, public footer. Getting-started, catalogue preview, trust journey and constitutional promise are carried by the four feature sections. Availability comes from the typed professional catalogue (`availability`: only Digital Marketing is `available`) and the price teaser from `config/public-offer.ts`. The catalogue page `/professionals` is unchanged |
| A12 | Commands 8px radius, repeated cards 12px, page sections unframed (visual system contract, Spacing, Shape, and Density) | On the logged-out public home only: commands, tabs and chips are pills; repeated cards (professions, rules, surfaces) are 20px; the four feature sections and the hero frame are 28px panels; elevation stays one level |
| A13 | Brand gradient: maximum two colours, never a decorative background; glass only on navigation and modal backdrops (3.3) | Gradient text uses two sector colours (marketing blue to learning teal). The page glow is a static two-colour radial wash, not animation. One frosted layer exists: the sticky header, with an opaque fallback where `backdrop-filter` is unsupported |

## Rules The Implementation Must Still Meet

Unchanged and tested: WCAG 2.1 AA contrast and focus, 44px touch targets with 8px spacing, skip link first, status never by colour alone, logical CSS properties and right-to-left layout, Noto Sans stack with locale subsets, locale catalogue text (no business copy in components), `prefers-reduced-motion`, zero layout shift (at most 0.10), the single public contact address, the footer's legal identity, truthful claims (C-002, C-042: no testimonials, no unproven numbers, unavailable professionals shown as not yet available), and no fabricated availability.
