# Customer Workbench Experience (Calendar, Text Pages And Guided Conversation)

**Document type:** Architecture Reference - UX specification
**Office:** Platform IT Expert (INST-010), on Founder instruction
**Work Contract:** WC-195
**Status:** PROPOSED. The Founder approved the static mock-up (`workbench-mockup-v4/`) in the 2026-12-03 session. This document turns it into rules. It is not an implementation authorization.
**Replaces for the customer workspace:** layout and conversation rules of WC-174 R005, R027, R028 (placement only), R029 and R031, once the Founder confirms that in WC-195 question Q1.
**Constitutional basis:** C-001, C-002, C-042, C-048, C-059, C-063

## 1. What The Founder Decided

| Decision | Founder words or choice |
|---|---|
| The calendar is the workbench | "calendar as driver and main workbench", with events, themes, posts and results laid out for the month |
| Three stages, one conversation each | Get to know my business, Set my goals, Run and improve. "Each stage keeps its own conversation history" |
| Conversation leads with the business goal | Short and crisp: Goal, then Plan, then the next action in focus. "Agents are experts in their field", so the tone is consultative, not order-taking |
| One strong action in the conversation | The up-arrow send button is the only filled control; everything else is text or outline |
| Every item is a text page | "Every aspect in text file which customer can correct, verify, compile and freeze" |
| Sections above the text box | A menu row on the top line of the text box, like the "5 Pull Requests, 16 Artifacts" row in Copilot chat |
| Posts are a section of their own | Yes |
| Panel can fold, and be resized in height and width | The width is saved |
| Voice | English, Hindi and Marathi for now; more languages later |
| Events are built by the agent from public sources and validated; the customer can add their own and mark them theirs | No Founder-approved dataset |
| Emergency Stop | A small, quiet switch, never a prominent button |
| Quiet type | Smaller sizes, regular weight almost everywhere |

## 2. Page Layout (desktop)

```
┌ top bar: agent name, customer, quiet Emergency Stop in the footer ─────────────────────────┐
│ STATUS  Events · Themes 2/5 · Posts 2/4 · Performance 1/4         │ ◀  Set my goals       │
│ ┌ PLAN TABLE ────────────────────────────────────────────────────┐│ ①  GOAL 40 patients…  │
│ │ Month  Events  Theme  Goal  Status                             ││ ②  PLAN events, themes │
│ │ Dec-26 …                                                        ││ ③  NOW  next item…    │
│ │ ▸ Week 1 …   ▸ Week 2 …   ▾ Week 3 …  (Mon..Sun strip)         ││                       │
│ └────────────────────────────────────────────────────────────────┘│ ☰ Events Themes Posts │
│ ═══ height handle ═══                                              │ Goals Status          │
│ ┌ EDITOR  theme-week-3.md   Draft v1   [Check] [Approve & lock] ─┐││ [ message ] EN 🎤 ⬆   │
│ │ plain text page                                                 │║ width handle           │
│ └────────────────────────────────────────────────────────────────┘│                       │
└────────────────────────────────────────────────────────────────────┴───────────────────────┘
```

| Region | Rule |
|---|---|
| Status counts | One line, four counters, each pinned and tappable. Events: approved or draft. Themes, Posts: approved of total. Performance: evaluated of total |
| Plan table | One Month row and one row per week: Events, Theme, Goal, Status. Cells open the matching text page. A week opens as an accordion (one at a time) into a Mon to Sun strip with event chips and post markers. The header stays pinned and the table scrolls inside itself when it is taller than its share |
| Editor | Shows one text page. The file name, state and the Check and Approve & lock actions stay pinned at its top. Only the text box scrolls. On load it shows the agent's recommended next item |
| Height handle | Drag, arrow keys, or double-click to reset. The table takes at most 46 percent of the height by default |
| Conversation panel | Stage rail, header, thread, section row, text box. Height equals the visible area, so the text box is always on screen. Fold with the arrow |
| Width handle | 320px to 45 percent of the screen, default 400px, double-click resets, saved per customer |
| Footer | Sync state and the Emergency Stop switch |
| Page | Never scrolls as a whole on desktop. On a phone the panel moves to the top, the section row folds into one menu icon, the table drops the Goal and Events columns, and the page scrolls normally |

## 3. Stages

| Stage | Section row | Opens with |
|---|---|---|
| 1 Get to know my business | Your business: Business, Platforms, Sources, Audience, Brand, Maturity report | The first item not yet approved. Until all six are approved the agent posts nothing and reminds the customer in the app every day with a link |
| 2 Set my goals | Events, Themes, Posts, Goals, Status | The agent's next draft in this order: events, month theme, weekly themes, posts, goals |
| 3 Run and improve | Posts, Performance, Status | The latest result and the agent's one suggestion |

Stages 2 and 3 are greyed until stage 1 is approved, with the reason in the tooltip. Each stage has its own thread. A change to an approved profile item creates a new version; the agent keeps working from the last approved version until the customer approves the new one.

## 4. The Conversation

| Rule | Detail |
|---|---|
| Opening | Three short lines. **Goal** (the business result, with a number), **Plan** (the path in one line), **Now** (the next item with its reason). One text action follows: "Check and approve this item →", and a second link to approve all passing suggestions |
| Tone | Recommends, with a reason tied to the goal. Never asks the customer to "confirm" without saying why. Confirmations are one short sentence |
| Focus | The thread follows the item open in the editor. Quick questions change with the item: a post gets Shorter, Different photo, Reschedule; a week gets Change focus, Why this week |
| Repeat visits | The same three lines. When nothing is waiting: one line, for example "All on track. Next post goes out tomorrow 10:00" |
| Input | Enter sends, Alt+Enter and Shift+Enter add a line. A language button (EN, हि, मरा) and a microphone. The microphone fills the text box for the customer to read and send; it never sends by itself |
| Buttons | The send arrow is the only filled control. Everything else is a text link or an outline button |

### 4.1 Section row

| Rule | Detail |
|---|---|
| Shape | A menu icon, then one label per section with a small count, sitting on the top line of the text box |
| Open | A label opens a panel upward over the thread with that section's items (file name and state) and tools. The icon opens all sections of the stage |
| Close | Choosing an item, Escape, or a click outside |
| Tools | Events: "+ Add my event", "What to include" (layers). Themes: "Suggest another month theme". Posts: "Check and approve all posts" |
| Phone | The labels fold; only the menu icon remains |

## 5. Text Pages

Every item is a plain-text page the customer can read aloud, edit, check and lock. Pages use short sections and plain words. They are written for a dentist or a beauty artist, not a developer.

| Page | Grammar | Checks |
|---|---|---|
| `events.md` | One line per event: `date | layer | name | source`, where source is "2 sources", "1 source", "computed" or "mine" | Line shape, date inside the month, known layer. A single-source event warns. A sensitive layer warns that posts always need approval |
| `theme-december.md`, `theme-week-N.md` | First line `Title: …`, then two to five sentences | Has a title; two to five sentences |
| `post-DD-mon.md` | First line kind, platforms and time; then the caption | Within the platform length; no promises of results in health posts |
| `goals.md` | `Month outcome:`, `Month activity:`, `Week N:` lines | The month outcome carries a number; every week has a goal |
| Profile items | Short free text | Long enough to use |
| Results | Read only | None; written by the agent two days after publication |

**Check** reports errors, warnings and passes in plain words. **Approve & lock** runs Check, then freezes a numbered version. Only locked versions are used by the agent. **Edit as new version** starts the next draft and keeps the locked one in force until it is approved. An agent suggestion shows as one line with Accept and Reject; a reject keeps the customer's text.

## 6. Calendar Events

| Rule | Detail |
|---|---|
| Source | Built by the agent on the fly from listed public source types (government, official leagues, weather department, news) through the governed tool registry (WC-174 R011). Never read from an application table prepared by the Founder |
| Region | From the induction answers: the customer's location and their customers' location |
| Trust marks | ✓ verified (two sources agree), ? check this (one source), ◐ computed (seasons), ★ mine (added by the customer). Marks use a shape as well as colour |
| Sensitive layers | Religion and Politics start off; posts built on them always need approval |
| Customer events | Added in the editor, from the section row, or by chat or voice. They carry the same states and approval rules as agent events |
| Why this matters | Each event carries one line on why it matters for this business, and the source with the last-checked time |

## 7. Look And Feel

| Rule | Detail |
|---|---|
| Type | Base 15px. Regular weight everywhere except page and section titles and the selected item. Labels 12px. No bold for emphasis in tables, buttons or the thread |
| Colour | Existing midnight tokens. Status uses colour and a word, never colour alone. One accent blue |
| Targets | 44px for controls; table rows may be 32 to 36px because the whole row is the target |
| Motion | None required; reduced-motion is respected |
| Order and focus | Table, editor, then panel; the handles are focusable separators with arrow-key support |
| Language | English first; Hindi and Marathi next for labels, pages and voice; text pages keep the customer's language |

## 8. What The Mock-Up Does Not Prove

The mock-up uses invented Pune dental data, a simulated microphone and stored sample sentences, a browser-only saved width and no server. Real behaviour (versions, event research, alerts, voice recognition, speech to text in three languages, per-customer settings) needs the build in WC-195 and the platform contracts it names.

## 9. Open Points

| Point | Status |
|---|---|
| Event source types | Founder chose "listed source types first, widen later"; the list needs the Founder's final words |
| Month goal | Both an outcome and an activity, shown side by side. Needs confirmation |
| Voice | A browser speech service is not part of the platform today; WC-195 names the decision |
| Stage 1 on a short screen | The editor is about five lines tall at 660px height. A collapsible status row is the fallback |
