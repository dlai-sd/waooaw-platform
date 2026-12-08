# Customer Portal Layout Choices Amendment

**Document type:** Architecture Reference - UX amendment
**Office:** Platform IT Expert (INST-010), on Founder instruction
**Work Contract:** WC-202
**Status:** RATIFIED by Founder merge of the pull request that adds this file. Until then it is a proposal and the rules it names are unchanged
**Amends:** `customer-portal-layout-amendment.md` (L2), the WC-197 conversation dock, and the browser-prompt practice in Founder screens
**Unchanged:** `constitutional-ux-vocabulary.md`, the Constitutional Color Rules, the Asset and Imagery Policy, Emergency Stop requirements, the WC-200 rules A2, A5 and A6, and the WC-201 rules L1, L3 to L6
**Constitutional basis:** C-001, C-023, C-042, C-049, C-059, C-063, C-065, C-071, C-076

## Founder Instruction

> "WC-202 comes next (dock placement, layout toggles, edit styles), then WC-203 (guide, after your decision) ... Together they take the portal from painted to the full professional, self-explaining, engaging"
> "can we keep this as per customer choice?" (edit style and dock placement)
> "each logged in person is customer ... So its not 2 categories in application"
> "Page shall have some space reserved / docked for floating/flashing help cards. Guide as persona who keep telling story/steps/hints"
> "i am little skeptical on guide portion and we will sort it after sketch"
> "on multiple fields on page ... we need to go in tab wizard shape"

The approved design source is the wireframe in `portal-layout-poc/`. It is a design input and never a runtime.

## The Decision On The Guide

The Founder was weighing written cards against model answers. The decision taken here, for the first release, is **written cards**: they cost nothing to run, say the same true thing to everyone, can be reviewed word by word, and need no new governance. A guide that answers questions with a model is a separate, later decision (D8) and needs its own cost and authority review. The Founder may reverse this at any time: the guide is a self-contained strip, so removing it changes no other screen.

## Amendments

| # | Ratified rule | Amended rule |
|---|---|---|
| M1 | WC-201 L2: My look and feel holds skin, theme, palette, language, density and reduce motion | Adds a **Layout** group: **dock** (right or bottom), **edit style** (side panel, pop-up or below the list), **who you hear from** (agent and guide, agent only, guide only) and **long pages** (tabs or step by step). Four cosmetic cookies (`waooaw-dock`, `waooaw-edit`, `waooaw-voice`, `waooaw-sections`). The default of each is stored as no cookie. Parsing rejects any unknown value. The same four choices exist for every signed-in person, the Founder included |
| M2 | Emergency Stop: fixed place in the top bar, size, 7:1 contrast and colour | **No layout choice may cover, dim, move or hide Emergency Stop.** Every dock and edit-surface layer sits below the top bar. A side panel and a pop-up start beneath it. The bottom drawer is anchored to the bottom edge and never to the top |
| M3 | WC-197: the conversation is a right-hand panel | The conversation may sit **on the right or in a bottom drawer** on wide screens, by the person's choice. The drawer has a bounded height, the page keeps room beneath it, and phones keep their full-height sheet. The workbench of a professional keeps its own right-hand rail, so the move button waits there. Top-bar buttons show or hide the conversation and move it. **Guide only** removes the conversation, its launcher and its buttons |
| M4 | Honest Limitation (C-049), Vocabulary Mandate (C-042) | **The guide is written, not generated.** A short card is chosen by the route. It makes no request and no model call, shows no figure, never blocks a task, can be hidden and brought back, and never replaces the agent. It is named "Guide" and is not a person with an invented history. It appears with Agent and guide and with Guide only, and not with Agent only |
| M5 | WC-201 L5: a long page becomes tabs, or a select on narrow screens | Adds the **step by step** presentation: one section at a time, Back and Next, and a position line such as "Step 2 of 5". Every section stays mounted. The position says where the person is and never claims anything is complete; completeness remains the job of the completeness parts (L4) |
| M6 | Reasons and corrections are asked in a browser prompt or in place | A record's editor and a reason form use the **shared edit surface**: a named dialog, focus moved in, Escape closes, focus returns to what opened it, and the pop-up style keeps focus inside. Adopted on the Our Business panel and on removing staff access |
| M7 | Unchanged | Every WC-200 and WC-201 rule not named above |

## What Does Not Change

Emergency Stop keeps its place, size, 7:1 contrast and colour. The status colours cannot be set by any skin, palette, density or layout. Contrast floors stay at 4.5:1 for text and 3:1 for focus rings. No endpoint, schema, backend, dependency, font or image is added. Honesty about gamification (C-049) is unchanged: no points, levels or invented figures, in the guide or anywhere else.

## Deferred And Not Authorized Here

| Item | Where it goes |
|---|---|
| Saving the appearance and layout choices to the account, staff accounts included | WC-203. A backend, database and API change with its own Demo database step. Starts after this pull request is merged |
| The first-visit step-by-step onboarding wizard | WC-204, after the Demo read-back, because onboarding is conversational today |
| Every remaining list and form screen on the shared edit surface; guide cards for every route | WC-204 |
| A guide that answers questions with a model | A Founder decision on cost and governance first |

## Evidence

| Rule | Test |
|---|---|
| M1 | `web/lib/skin.test.ts` and `web/lib/skin-server.test.ts` (defaults, every option, tampered cookies, cookie writing); `web/components/shell/SkinControls.test.tsx` (the Layout group, the shell marks, live updates) |
| M2 | `web/tests/contracts/wc202-layout-css.test.ts` (every layer below the top bar, panels start beneath it, the drawer never anchors to the top) |
| M3 | `web/tests/contracts/wc202-layout-css.test.ts`; `web/components/shell/LayoutToggles.test.tsx`; `web/components/conversation/PersistentConversationDock.test.tsx` |
| M4 | `web/components/shell/GuideStrip.test.tsx` (no request, no figure in any locale, hide and restore, Agent only) |
| M5 | `web/components/system/SectionTabs.test.tsx` (position line, Back and Next, content kept mounted) |
| M6 | `web/components/system/EditSurface.test.tsx`; `web/components/customer-workbench/ToolPanels.test.tsx`; `web/components/admin/access/AccessApprovals.test.tsx` |

Not claimed: real-portal screenshots, axe and the 360px read-back. They need a Founder-started Demo run (WC202-R012). The ten non-English translations need native review.
