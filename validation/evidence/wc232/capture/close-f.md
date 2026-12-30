# WC-232 closure batch F: defects from the real-browser qualification

Source: `validation/evidence/wc232/qualification/experience-qualification.md` section 6. Web only; `src/` untouched.

| Defect | Fix | Test |
|---|---|---|
| D1 high: pointed tile dropped, chip stays | `ConversationExperience.sendIntentFirst()` builds the versioned subject from the point target (`subjectId = targetId`, `subjectVersion = outputId`, `contextKey = INDUCTION`, the key `tileEnvelopeContext` documents) and passes it to `sendIntent`; a point passed by a quick answer is used before the current one. The point is released (`setPointTarget(null, 'sent')`) only on an ACCEPTED send, and `conversation-events` keeps a pinned point. Refusal keeps draft and point. Subject ids are declaration ids, so the server passes them through unverified (close-a.md section 1). | `components/conversation/ConversationExperience.intent.test.tsx`: contribution carries `contextHint` + `expectedSourceVersion` and the point is released; pinned point kept; refusal keeps draft and point |
| D2 medium: no shell on `/native` | `native/page.tsx` default export wraps the unchanged content in `RelationshipShell` (copy via `experienceCopy(locale)`, `stopped` from relationship state) only when `WC232_EXPERIENCE_ENABLED=true`. | `native/page.test.tsx`: shell on with flag, absent without |
| D3 medium: Urdu 390 px overflow | `native-conversation.css`: `.nt-groups` gets `min-inline-size:0; max-inline-size:100%`; `.nt-grp` gets `max-inline-size:100%`, `text-align:start`; review dot uses `margin-inline-start`; `[dir="rtl"] .nt-grp b` may wrap. LTR rendering is unchanged (start = left, inline-start = left, nowrap kept). | Not unit-testable (layout); needs the browser re-run at 390 px RTL |
| D4 low: target size | `experience.css`: skip links always 44x44; rights buttons 44x44; stand-alone links in rights dock, skip links, outcome (not inside `p` or `li`) and `.workspace-nav a` inside the shell are inline-flex with 44x44 minimum; width-control label and range input 44 high. Composer buttons, pin, chip remove, quick answers and tile buttons already had 44 px rules (conversation-dock.css, induction.css). | Existing static test of the 44 px rule still passes; needs browser re-run |
| D5 low: axe scrollable-region-focusable | REMAINING (legacy) | n/a |

## Remaining

- Emergency Stop 145x32 in the app header: `web/app/globals.css:887` (`.stop-control button`, `min-height:32px`, deliberate WC-190 R006 quiet control, outside the experience stylesheet scope; passes 24x24, not 44x44).
- Links inside running text keep the WCAG inline exception (not forced to 44).
- Legacy links and controls outside `.xp-shell` (for example `.workspace-nav a` on pages without the shell, `web/app/globals.css:464`) are unchanged.
- D5: the scrollable element in the legacy employment-workspace section (`web/components/relationships/RelationshipWorkspace.tsx`, `workspace-family` / `workspace-nav` area) is not identifiable from the report, and an experience-owned wrapper tabindex would not reach it; left as legacy.
- D3, D4 CSS effects are unverified until the qualification browser run is repeated.
