# Customer Portal Skins: "Calm Pulse" (two-page design note)

**Document type:** Architecture Reference - UX design concept
**Office:** Platform IT Expert (INST-010), with the Founder
**Status:** Approved in direction by the Founder, 2026-12-07. Built by WC-200 to WC-203. The rules it changes are in `customer-portal-skin-amendment.md`, `customer-portal-layout-amendment.md`, `customer-portal-layout-choices-amendment.md` and `customer-portal-appearance-account-amendment.md`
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

Colour rule for the new parts: completeness uses the accent, pending orange and a neutral tone, never evidence green and never red. Built by WC-202: see section 11. Saving the choices to the account and the first-visit welcome are built by WC-203: see section 12.

## 11. Layout choices, the edit surface and the written guide (WC-202)

Four more personal choices sit in My look and feel under **Layout**: where the conversation sits (right or bottom drawer), how a record is edited (side panel, pop-up or below the list), who you hear from (agent and guide, agent only, guide only) and how long pages read (tabs or step by step). They are cosmetic cookies, the same for every signed-in person, and live without a reload. Two top-bar buttons, in the way of an editor, show or hide the conversation and move it. Nothing a layout can do covers Emergency Stop: every dock and edit layer sits below the top bar.

**One edit surface.** The markup is the same; the stylesheet shows it as a side panel (the default, the most modern), a pop-up or in place. It is adopted on Our Business and on removing staff access, where it replaces a browser prompt, so both the customer and the Founder use it the same way.

**The guide is written, not generated.** The Founder was sceptical of a guide that talks, so the first release is a short card per screen, chosen by the route, with no model, no cost and no figure that is not on the screen. It can be hidden and brought back, and it is the only thing a person sees when they choose Guide only. A guide that answers questions would be a separate decision on cost and governance.

**Limits.** The cards exist for six screens only. The ten non-English translations need a native review. The workbench of a professional keeps its right-hand rail. Real-portal screenshots, axe and the 360px read-back need a Founder-started Demo run.

## 12. Saved to the account, a first-visit welcome, more guide cards (WC-203)

**Follows the person.** The look and layout choices are now also kept on the account, in a small table of their own keyed by the signed-in person, so they follow a person to a new phone or laptop. Because it belongs to the person and not to a customer workspace, the Founder and every staff member have it too. The cookies stay: they paint the first frame, and they are what works if the account cannot be reached. When a person arrives, the account wins and is applied live; when the account is empty, this browser's choices are sent up once, so nobody loses what they set.

**A welcome, once.** A person who has chosen nothing is offered three short steps (skin, colour, layout) on the shared edit surface. It can be skipped at every step, never blocks the page, and is not shown again on any device. Someone who already set a look is never shown it.

**More guide cards.** The written guide now covers Profile, Billing, Staff access, Providers, Operations, Money and Sales, Key Vault and the Founder home, in the same plain words, with no figure and no model.

**Limits.** The saving does nothing on an environment until the Founder starts the database update there; the browser keeps working as before. The ten non-English translations need a native review. Real-portal screenshots, axe and the 360px read-back need a Founder-started Demo run.

## 13. Fixes from the Demo walk, and landing polish (WC-204)

**Phone.** On a 360px phone the left menu now opens with real width, and the top bar takes two rows so Account and the menu button are on screen and clear of the logo. The model picker shows only its icon and the dock-move button is hidden on phones. Emergency Stop is unchanged.

**Look and welcome.** The welcome buttons, swatches, pop-up backdrop and look panel heading are fixed. The words now say the choices are kept on the account. A choice made just before a reload is sent when the page is hidden, and is not overwritten by an older account value. The phone welcome sheet sits above the bottom menu.

**Landing page.** The four light hero pictures were regenerated to show the same people and props as their dark twins. The cards in sections 01, 03 and 04 follow the 02 Tune card: a solid panel, a faint edge and a wide soft shadow, with no coloured outline.

**Limits.** The walk against the deployed fix is a Founder-started Demo read-back. Founder-only screens and the edit surface on Our Business stay uncovered.

## 14. The agent workbench, repainted (WC-205)

**What the Founder approved.** A wireframe of the four workbench pages, kept in `workbench-poc/` as the design source. The professional introduces itself and the customer names it (the family default is WOW-DMA). Who am I becomes five slides: a three-step flow, a seven-stage lifecycle circle, a goals circle, my monthly rhythm as a quest map, and my promises. Our Business becomes a wizard with a completeness header, and its account connections become a journey with brand colours when connected and "Coming soon" for platforms not open yet. Set My Goals shows goal cards, and Tune my performance a scorecard.

**The idea that ties it together.** At every stage of the month I prepare my work, you review and approve it, and your stamp lets me move on. The quest map shows only approvals that really exist. The conversation reacts to real events with a short confirmation, even when you are not typing there. Everything is written as "I" speaking to "you".

**Limits.** Stages with no approval record today stay "Coming up": Write the story, Create content and Post on schedule wait for a later contract; the other checkpoints are live. The sample-play control and the placeholder platforms and WhatsApp wording in the wireframe are not shipped. The ten non-English translations need native review.
