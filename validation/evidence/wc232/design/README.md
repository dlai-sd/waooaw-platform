# WC-232 DS-1: DiMaP integrated design specimens for Founder selection (D09)

Three comparable, self-contained specimens of the **same** journeys with the **same** synthetic fixtures, engine and tokens. Only navigation and layout differ.
**Illustrative (D14). Not product qualification, not implementation authority.** Persona: **DiMaP**, Digital Marketing Professional (D13); the synthetic business is "Lotus & Lace Bridal Studio".

## How to open
Open `index.html` (or any specimen) in a desktop browser straight from disk. No server, no build, no network. Each specimen works at 1440 and at 390 wide: resize the window, or use the **View: Mobile 390 frame** option in the "Specimen controls" bar at the top.

| File | Candidate |
|---|---|
| `a-workbench.html` | A. Refined workbench-led: section navigation, large workbench, conversation as a persistent dock (right or bottom, the existing dock preference) |
| `b-conversation.html` | B. Conversation-led contextual work: thread with inline cards, work opens in a side panel (full-screen sheet on mobile), "Work" menu, rights always in the top bar |
| `c-hub.html` | C. Adaptive professional hub: identity and status, needs-you queue, outcome grid and a pinned rights dock; conversation and work with adjustable emphasis that adapts (and says why) |
| `shared/tokens.css` | Existing semantic tokens, skins and themes copied from `web/app/globals.css` and `web/app/skins.css` (D02) |
| `shared/fixtures.js`, `shared/core.js` | One fixture set and one behaviour engine used by all three |
| `scored-matrix.md` | Weighted matrix with evidence, unscored cells and recommendation |
| `p08-threshold-proposals.md` | Proposed thresholds (proposals only) |
| `specimen-check.mjs`, `specimen-check-result.md/.json`, `screenshots/` | The check that was run, its result, and 1440/390 captures |

Useful links: add `?stage=visitor|profiling|complete|employed`, `&view=creative` (or `understanding`, `profile`, `plan`, `results`, `learning`, `whatsapp`, `rights`), `&vp=mobile`, `&theme=light`, `&skin=sunrise`, `&lang=ur`, `&mode=home`.

## What each specimen covers
Unhired entry and free profiling (no payment) with the jigsaw (purpose and status per tile, attentive, processing, enlightenment, fit, celebration; list equivalent; reduced-motion settling); induction with **hire before, during and after** (consent gate, pending state protected against double payment, one welcome, progress kept, package validation or upgrade case, never a downgrade); mature composer (visible Send, multiline, Enter submits with IME guard, Shift+Enter newline, microphone with transcript review, attachments with visible rejection, offline retry, queued when DiMaP is unavailable); outcomes in context (profile with evidence ranges, plan and calendar with "hint is not a booked slot", results with "missing is not zero"); creative review (versions, compare, point at an element, accept, separate scope, new version invalidates both, plan-only honesty); proactive contribution (evidence, proposed versus executed, repeated events merge); learning correction (original kept); direct rights (pause, resume, revoke, emergency stop, end employment with typed confirmation and no invented amount, billing, data export, correction, erasure, appeal, receipts) that work with DiMaP unavailable; WhatsApp continuity (exact-work link, stale and foreign links, unsupported voice, STOP, duplicate delivery); theme, skin, density, language (11 locales selectable; en, hi, mr, ur have unreviewed sample translations; Urdu is right to left with bidi isolation) and reduced motion; loading, empty, error, stale, offline, paused and stopped states.

## Binding versus illustrative
**Binding intent** (from D01 to D15 and M01 to M07, composer standard, CL04): one relationship across channels; existing tokens, skins, locales and RTL preserved; free profiling and one induction with hire at any point; accepted evidence only drives jigsaw animation; direct rights independent of AI, with pause, revoke, stop and termination distinct; acceptance is not publication scope and a new version invalidates both; payment is not plan approval; proposals never shown as executed; missing evidence never shown as zero; mature composer (send, keyboard submit with IME guard, mic, attachments, recovery); mobile completeness and desktop excellence; no invented amounts or capability promises; backbone protected (D15).
**Illustrative only** (D14): all layout and navigation arrangement, geometry and shapes (D08: jigsaw stays low fidelity), copy, labels, colours of creative art, package name, prices, receipts, dates, fixtures, sample translations, icon placement, timings, and the three candidate structures themselves until the Founder selects.

## Known limits
- Local simulation only: no backend, payment, AI, upload, voice recording, publishing, WhatsApp delivery or persistence (only theme, skin, language, motion and density are remembered in the browser).
- Scores in `scored-matrix.md` are author judgement with scripted evidence; no users, devices, screen readers, contrast audit or reuse verification; three criteria are unscored.
- The WhatsApp panel is a host-style mock, deliberately not WAOOAW tokens. Creative art uses fixed content colours.
- Interactive controls at 40 px are below a 44 px touch target; emoji icons in navigation need an emoji font (key controls use inline SVG).
- Layout was checked at 1440x900 and 390x844 only, in Chromium. The 320 px and 768 px cases were not exercised.
- The "tap counts" and checks come from scripts written by the author, not from people.
