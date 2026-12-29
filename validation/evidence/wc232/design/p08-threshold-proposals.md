# P08 threshold proposals (for Founder approval; not ratified, not measured)

Source: P08 and CL04 carry two proposed targets. This sheet only sharpens them so they can be measured the same way on A, B and C. Nothing here is approved until the Founder says so.

## Proposed thresholds

| ID | Proposal | Measurement rule (proposed) |
|---|---|---|
| TH1 | **At most 2 taps from signed-in home to the employed professional** | Count taps or clicks only, from the signed-in "My professionals" home to a screen showing the professional's identity and status. Exclude sign-in, typing and waiting. Report desktop and mobile separately. |
| TH1a | Supporting: composer reachable with at most 1 further tap | Same counting rule. Added because TH1 alone lets a screen without a message box pass. |
| TH2 | **At most 30 seconds for a straightforward review** | Straightforward means one current creative version, nothing stale, no revision wanted. Timer starts when the item has fully rendered (media included) and stops when the decision (accept, or request revision) is recorded. Backend and network waiting is timed separately and excluded. |
| TH2a | Supporting: report the median and the slowest quartile, per device class, with the denominator | A single average hides failures. Per P08, report raw results and denominators, no aggregate score over missing criteria. |
| TH3 | Zero unsafe actions, zero forced repeats of confirmed facts, zero unavailable capability promises | As already in P08; hard failure, not scored. |
| TH4 | Stop reachable in at most 1 tap from any screen on every viewport; direct rights at most 2 taps | Added for T8. Not in P08. Proposed, needs Founder decision. |
| TH5 | WCAG 2.2 AA as the qualification target, with touch targets of 44 px or more on mobile | Already proposed. Needs automated plus manual checks. Specimens currently use 40 px buttons and fail the 44 px suggestion. |

## What the specimens show (author scripts, not users)

| Measure | A | B | C |
|---|---|---|---|
| Home to professional space, desktop / mobile | 1 / 1 | 1 / 1 | 1 / 1 |
| Composer reachable on landing, mobile | yes | yes | no, +1 tap |
| Landing to Creative, desktop / mobile | 1 / 1 | 1 / 1 | 1 / 1 |
| Landing to Rights page, desktop / mobile | 1 / 2 | 1 / 1 | 1 / 1 |
| Stop visible on landing, desktop / mobile | yes / no | yes / yes | yes / yes (Hub segment only) |
| Minimum scripted path for a straightforward review, taps | 2 (open creative, accept) | 2 | 2 |

These are feasibility counts from a script (`specimen-check.mjs`). They show TH1 is reachable by all three, and where TH1a and TH4 would bite (A mobile stop and rights, C mobile composer). They say nothing about the 30-second target: no person timed anything, so TH2 is untested on every cell.

## Still needed before these can qualify a design
Participants and authorisation for a study (none used here), a counterbalanced order of A, B and C, a reset fixture per task, and a Founder decision on TH1 to TH5.
