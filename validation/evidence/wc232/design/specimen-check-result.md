# Specimen static and scripted check: what was run and the result

Run date (from `specimen-check-result.json`): 2026-12-29T17:50Z. Environment: Node v24 with `playwright-core` and a Chromium headless shell, both installed outside the repository (under the user's cache directory, `~/.cache/wc232-check`). No Python, no Docker, no host Python tooling.

## Command
```
WC232_NODE_MODULES=$HOME/.cache/wc232-check PLAYWRIGHT_BROWSERS_PATH=$HOME/.cache/wc232-check/browsers node specimen-check.mjs
```
The script opens each HTML file from `file://`, aborts and counts every non-`file:`/`data:` request, listens for page errors and `console.error`, and exercises the journeys. It rewrote `specimen-check-result.json` and `screenshots/`.

## Result
- **Pages**: `a-workbench.html`, `b-conversation.html`, `c-hub.html`, `index.html`: all PASS.
- **Script errors**: 0 on every page, at 1440x900 and 390x844 (and in every scripted scenario).
- **External requests**: 0 (none attempted). A static scan for `http(s)://` in the HTML, `core.js` and `tokens.css` also found none.
- **Horizontal overflow**: 0 px on first load and in right-to-left Urdu, at both widths.
- **Scripted checks**: 222 run, 222 passed (37 per specimen per width). They cover: composer Enter, Shift+Enter, Send button, IME-composition guard, attachment accepted and unsupported rejected, microphone listen/stop/transcript-for-review, offline send then Retry, DiMaP unavailable queues; jigsaw short answer stays unconfirmed, accepted answer completes (reduced motion settles immediately, full motion passes through processing); hire before, during and after profiling (consent gate, duplicate-safe, one welcome, progress kept); creative accept then separate scope, new version invalidates both, compare, point at element; rights (pause, emergency stop with DiMaP unavailable, typed confirmation to end employment); skin switching, light theme, Urdu RTL, locale fallback, reduced-motion flag, original messages preserved; WhatsApp exact-work link, foreign link rejected, voice unsupported, STOP, duplicate ignored; proactive repeat merged; missing metric shown as not measured; learning correction keeps original; loading, empty, error and stale states; tap counts.

## What this does not prove
No visual regression baseline, no contrast measurement, no screen reader or keyboard-only walkthrough, no real device, no real WhatsApp, no emoji or Indic font verification (the headless browser had no Devanagari or emoji fonts, so those glyphs appeared as boxes in screenshots; real browsers render them), no user timing. This is not product qualification.
