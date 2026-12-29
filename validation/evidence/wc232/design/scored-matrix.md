# WC-232 DS-1: scored matrix and recommendation (decision D09)

Status: author's scoring of three illustrative specimens, **not a measurement and not a ratification**. Weights are the charter weights (section 7), unchanged. Scale 1 to 5 (charter). Weighted points = weight x score / 5. Reviewer: WC-232 design owner (author). No customers, no real devices, no real WhatsApp, no screen reader were used.

## Evidence classes used
- **E1** executed on the specimens: 222 scripted checks, all passed (see `specimen-check-result.md`), tap counts, 1440 and 390 screenshots. Proves a path exists and recovers; does **not** measure speed, comfort or comprehension.
- **E2** author design judgement from inspecting the specimens. Hypothesis only.
- **U** unscored: needs observation or verification that has not happened. P08 says do not aggregate with missing criteria, so U cells carry no points.

## Matrix

| Criterion (weight) | A workbench | B conversation | C hub | Evidence and uncertainty |
|---|---:|---:|---:|---|
| Cross-channel consistency (18) | 3 | 4 | 3 | E2. Same engine, vocabulary, states and fixtures in all three, so the difference is structural only. B mirrors WhatsApp's shape (thread, media card, exact link opening the same work). C's needs-you queue maps to WhatsApp proactive summaries but its three-column hub has no WhatsApp analogue. A's section navigation is least like WhatsApp. WhatsApp is one shared host mock, so true cross-environment observation is absent. Uncertainty +/-1. |
| Mobile productivity (17) | 3 | 4 | 3 | E1 feasibility plus E2. All 37 scripted checks pass at 390 in all three (composer, jigsaw, hire, version review, rights, offline retry, RTL). Differences: B keeps composer and stop on every screen and rights is 1 tap. A: rights 2 taps and no stop on landing; chat history sits behind a tab. C: composer is +1 tap from the hub landing and stop only on the Hub segment. Interruption recovery (offline retry, draft kept, queued when DiMaP is down) passes in all. Speed and errors not measured. Uncertainty +/-1. |
| Desktop productivity (15) | 4 | 3 | 4 | E1 plus E2. At 1440 A shows nav, ~810px workbench and chat dock together; C shows hub, chat and work with adjustable emphasis; B's side panel (380 to 520px) squeezes side-by-side version comparison (visible in `B-desktop-creative-review.png`). Concurrent work works in all; comparison comfort not measured. |
| Discoverability and learning curve (15) | U | U | U | Needs first-use task completion without coaching (T1, T3). Structural note only, not a score: every essential function is reachable by a visible labelled control in 2 taps or fewer in all three; B relies most on a menu and suggestion chips, A on always-visible labelled navigation, C on a visible outcome grid. |
| AI-native interaction (15) | 3 | 5 | 4 | E2. B is intent-first with inline contextual cards, suggestion chips and exact-element pointing in the thread. C is contextual (needs-you queue, adaptive emphasis with a stated reason) but conversation is a secondary column. A treats AI as a dock beside sections. Proactive and learning surfaces are identical in all three. |
| Trust and control (8) | 4 | 5 | 4 | E1. Direct rights work with DiMaP unavailable, stop, pause, revoke and end are separate, acceptance is not publication scope, new version invalidates acceptance (all pass in all three). Stop visible on landing: A desktop yes, A mobile no (needs More); B yes on both (top bar); C desktop yes, C mobile only on Hub. |
| Visual quality and accessibility (7) | U | U | U | Token reuse, RTL without overflow, Enter/IME handling and reduced-motion flag are checked, but contrast, focus order, screen reader and touch-target audits were not run. 40px buttons are below a 44px target, so even an equal score would be unsafe. |
| Engineering reuse and maintainability (5) | U | U | U | Needs verified component and API reuse; this task did not inspect `web/` components. Prior M01 notes suggest A is closest to the existing AppShell and dock and that B and C need new contextual-card and layout-controller work; unverified. |

## Weighted result (scored criteria only)

Scored weight is 73 of 100 (consistency, mobile, desktop, AI-native, trust).

| | Points of 73 | Share of scored weight | Range if the 27 unscored points were scored 1 to 5 (of 100) |
|---|---:|---:|---:|
| A | 48.4 | 66% | 53.8 to 75.4 |
| B | 60.0 | 82% | 65.4 to 87.0 |
| C | 51.4 | 70% | 56.8 to 78.4 |

Arithmetic: A = 10.8 + 10.2 + 12.0 + 9.0 + 6.4; B = 14.4 + 13.6 + 9.0 + 15.0 + 8.0; C = 10.8 + 10.2 + 12.0 + 12.0 + 6.4. These are not comparable to the earlier illustrative 78.6, 82.4 and 94.6, which scored every cell without evidence; those should not be quoted. The ranges overlap, so no ordering is established.

## Hard rejection gates (charter section 7), specimen level
Unsafe authority: none seen. Loss of essential mobile function: none (all journeys complete at 390). Inconsistent authoritative state: none (one engine). Broken theme or language: none in the tested skins, light/dark, Urdu RTL. Unsupported capability promises: mic, attachments, WhatsApp and payment are visibly simulated or unavailable. This is not production evidence.

## Recommendation
1. **Do not ratify C on this evidence.** Its working-preference status is neither confirmed nor refuted: on the scored subset B leads (82% against 70%), C is second, A is third, and the unscored criteria could change the order.
2. Carry **B and C forward as the finalists** and keep A as the baseline for the P08 comparison. Discoverability, which most favours A and C, must be observed before choosing.
3. Founder option to consider: a convergence of B's conversation-led mobile (composer and stop always present) with C's hub and needs-you queue on desktop. Strengths of both, but it is a new candidate and would need the same comparable evaluation.
4. Selection should follow the T1 to T9 protocol with real participants (needs separate authorisation) and the P08 thresholds once the Founder approves them.
