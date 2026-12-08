# Customer Portal Skins: "Calm Pulse" (two-page design note)

**Document type:** Architecture Reference - UX design concept
**Office:** Platform IT Expert (INST-010), with the Founder
**Status:** Approved in direction by the Founder, 2026-12-07. Built by WC-200 and WC-201. The rules it changes are in `customer-portal-skin-amendment.md` and `customer-portal-layout-amendment.md`
**Wireframe:** `portal-skin-poc/index.html` (static, sample data, design reference only, never shipped)

## 1. Concept

The portal works but reads as a records system. **Calm Pulse** keeps every menu, page and flow where it is and gives the signed-in portal a premium, living surface, in the spirit of Stripe, Linear and Apple Fitness: deep layered surfaces, a quiet accent, and small signs of life only when real work is happening. It is a skin, not a redesign, and it is delivered as tokens so one change restyles every page.

Two reference shots (a brain-monitoring dashboard and a smart-home app) gave the layered depth, the large light numerals and the single live graphic. The neon, 3D art, strong gradients and mobile chrome were left out.

## 2. Audience

Owners and managers of small and mid-size Indian businesses (marketing, farming, learning, markets) who employ digital professionals. They are time-poor, use a phone and a laptop, read English or an Indic language, and judge trust by how composed a product looks. They are not players. Success is a daily glance that says "all fine, here is what needs me".

## 3. The skins and the customer's own palette

| Skin | Use | Look |
|---|---|---|
| **Calm Pulse** | Default | Deep layered surfaces, quiet blue accent, faint tint, soft shadow, live pulse |
| **Classic** | Choice | Today's flat look with softer lines |
| **Sunrise** | Choice | Dark uses the logo's orange (`#f58b20`, the right edge of the final W). Light uses a muted gold |

Every skin is complete in light and dark. The customer switches skin on the fly from the top bar or Settings, with no reload. **Your palette** in Settings goes one step further: six accent presets (including the logo's blue, green and orange), any custom colour, and four feel controls (surface tone, corners, depth, live pulse). The portal keeps the result readable by itself.

## 4. Colour

Colour has two jobs and they never mix. **Truth** colours say what a status is: evidence green, pending orange, error red, boundary blue, and the Emergency Stop red. No skin and no palette can change them. **Mood** colours give personality and are limited to surfaces, the accent, a faint card tint and the glow under the primary command.

Contrast floors stay: 4.5:1 for text, 3:1 for focus and graphics, 7:1 for Emergency Stop. The accent's text and icon colours are computed from whatever the customer picks, and tests prove it for every skin, theme and sampled custom colour.

## 5. Shape, type, graphics

- **Corners:** three radius sets (Classic 6 and 8 px, Calm Pulse 10 to 22 px, Sunrise 12 to 26 px), and the customer can choose sharp, soft or round.
- **Type:** the ratified Noto family, unchanged. The portal's compact sizes are kept, so this release does not add large numerals.
- **Graphics:** no mascots, stock art, coins or trophies. Agents are people through voice and tone. DMA keeps its single landing-page picture.
- **Icons:** the existing lucide set.

## 6. How it engages without a manual

1. **A pulse that tells the truth.** A small dot pulses beside work the platform reports. It is still when there is none, and off under reduced motion.
2. **Depth and feedback.** Cards lift gently on hover, commands settle on press, all in 150, 250 or 400 ms.
3. **One bright next step.** The primary command gets the strongest contrast and a soft glow.
4. **Honest numbers.** No points, levels or invented figures. Nothing is shown that the platform did not report.
5. **Investor test.** A founder should be comfortable showing any element to an investor or a customer.

## 7. Implementation, cost and time

- **Token skins.** One stylesheet (`web/app/skins.css`) holds every skin and maps it onto the variables the portal already uses, so the 7,500-line main stylesheet is not rewritten.
- **Scoped.** Everything applies to the signed-in customer shell only. Public, sign-in and Founder pages cannot change.
- **No new library or API.** The choice lives in two cookies, like theme and language. Saving it to the account needs a settings field and is a later Work Contract.
- **Proof.** Contrast is proven by calculation, the stylesheet by contract tests, and the controls by component tests, all in Docker. One pull request, one CI round, no deployment by the author.
- **Maintenance.** A new skin is one block of values and one test row.

## 8. Decisions recorded

| Question | Answer |
|---|---|
| Default skin | Calm Pulse, with Classic as a choice |
| Sunrise colours | Dark: the logo orange. Light: muted gold (30 percent diluted) |
| Customer palette | Yes, within the guardrails above |
| Avatars | Only the DMA landing-page picture |
| Visual-rule amendment | Recorded in `customer-portal-skin-amendment.md`; the Founder's merge ratifies it |

## 9. Limits

Real-portal screenshots, axe and the 360px read-back need a Founder-started Demo run and are not claimed here. The translations of the new Settings labels (ten Indic and Urdu locales) were written by the author and need a native-speaker review before a customer-facing launch.

## 10. Layout system (WC-201)

The Founder reviewed a second wireframe (`portal-layout-poc/`) that goes beyond colour. Its guiding idea is that **there is one kind of person**: a Founder or staff member is a person who has more screens, so one look and one set of personal choices apply to every signed-in screen. Built now: the skin on every signed-in shell, one **My look and feel** entry at the bottom of the left menu (skin, theme, palette, language, density, reduce motion), **Comfortable or Compact** density as a personal choice with screen suggestions that never override it, **completeness** (done of total, required and optional apart, drafts waiting for the person counted as waiting, never done) on Our Business and the publish checklist, and **section tabs** that keep long pages from scrolling (Settings first).

Colour rule for the new parts: completeness uses the accent, pending orange and a neutral tone, never evidence green and never red. Not built yet, and planned as WC-202 to WC-204: the conversation dock placement and edit styles (side panel, pop-up, below the list), the guide persona with Agent, Guide and Both modes, the first-visit wizard, and saving all of these to the account. The rules are in `customer-portal-layout-amendment.md`.
