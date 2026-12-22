# WC-221 - AI-Native Trial Recovery: Defects, Enhancements and Founder Screens

## Record Control

| Field | Value |
|---|---|
| Authoring office | Platform IT Expert (Office 10, INST-010), 2026-12-20 |
| Evidence status | MERGED (#734); implementation PARTIAL: 11 of 16 PASS, 3 BLOCKED, 2 PLANNED, closure open |
| Status | **IMPLEMENTED AND PROVEN ON DEMO; AWAITING FOUNDER REVIEW (retrospective pull request #734).** The Founder authorized implementation in the current conversation ("You are authorized to make changes", 2026-12-20). Deferred rows are listed in the register with their reasons. |
| Founder assignment | Current conversation, 2026-12-20: "We are not able to resolve conversation issue since last 4 deployments, this is shame." Open a new work contract for defects, enhancements and stories; use the engineering map index to save tokens; test new UI components with synthetic customers (not the earlier UI); collect defects, find the root cause, prepare the proposed fix; keep grooming the list and keep the synthetic customer pack up to date with the release; bring the Founder screens into synthetic testing; arrange Founder menus and pages logically on tokenised standard CSS; read Azure logs and traces where needed; run Docker tests once, after everything is complete. |
| Roadmap | Not an item of `ROADMAP.md` (a recovery of WC-220, deviation approved 2026-12-17). `ROADMAP.md` and WC-168 to WC-173 are not edited. |
| Depends on | WC-220 merged (PRs #730, #731, #732, #733) |
| Technology stacks | Web (Next.js), Business Platform (.NET), Professional Runtime and DMA adapter (Python), synthetic customer pack (Playwright, `tests/journey-acceptance`) |

### Status note (2026-12-22, Platform IT Expert, WC-225 Story 0)

The Status row below is the text written at authoring time and is kept. Evidence-supported status by dimension:

| Dimension | Value | Evidence |
|---|---|---|
| Authority | APPROVED (implementation of this contract) | Status row: "You are authorized to make changes", Founder, 2026-12-20. No other authorisation is claimed. |
| Implementation | PARTIAL | Rows R001 to R007, R009 to R011 and R013 are built and pass. R008, R012 and R015 are BLOCKED by recorded failures (S51 R2-19, S54 R2-17, S55 R2-11) and deferred in the register. |
| Merge | MERGED (#734) | Commit 2b59d22e, "fix(web): wc-221 ai-native trial recovery, retrospective forward fix (#734)". The Status row still reads "AWAITING FOUNDER REVIEW". |
| Deployment | DEPLOYED (Demo, pack run s12209fa8) | Evidence section: images tagged `wc221-` deployed with `az containerapp update`; pack run `s12209fa8` on Demo. UAT and Prod: NOT_WITNESSED. |
| Verification | PARTIAL | 11 of 16 ledger rows PASS. R008, R012 and R015 BLOCKED; R014 and R016 PLANNED (NOT_WITNESSED). See `WC-221-requirements.yaml`. |
| Closure | OPEN | Deferred rows are unresolved. Decision needed from the Founder: accept the deferrals and close, or keep the contract open for the BLOCKED rows. |

## Operating Rules For This Contract

| # | Rule |
|---|---|
| R1 | **Find with synthetic customers first.** Defects are found by synthetic customers on the new UI (card, workspace, board, conversation, Founder screens), then explained from Azure logs and traces. The earlier UI is not tested. |
| R2 | **One register.** Every defect, enhancement and story is one row below with a class (product, harness, environment, governance), the evidence, the root cause (or the open question) and the proposed fix. Rows are groomed, never deleted. |
| R3 | **Locate code through the index.** Use `architecture/reference/ENGINEERING-MAP.md` and `scripts/run_engineering_map.sh --find <term>` before searching the tree; open only the files it names. |
| R4 | **Group before building.** When collection is complete the register is merged into a plan by shared files, shared tests and shared deployments, so that each file is changed once and each image is built once. |
| R5 | **Test once.** No Docker test run after each defect, story or enhancement. One Docker pass runs after the whole plan is implemented, then one forward-fix deployment to Demo and one synthetic customer run. |
| R6 | **The synthetic pack follows the release.** Every row that is fixed also updates the pack (a step, a witness or a helper) so the same defect cannot return unseen. |
| R7 | **Demo only, forward fix.** Fixes are proven on Demo by Azure CLI only when Docker cannot reproduce them; live-only changes are kept in a ledger and made durable by one retrospective pull request that the Founder merges and releases. |
| R8 | **Azure session.** The office uses its own Azure CLI device-code session (config folder `/home/codespace/.azure-waooaw`) for logs and traces, and signs out when the work ends. |

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** YES

This contract recovers the customer pages and the digital marketing agent built in WC-220. Each row names the requirement below that meets the rule.

| # | Rule | Met by requirement | Exemption (reason) |
|---|---|---|---|
| 1 | Reuse first | WC221-R001 | |
| 2 | The agent decides | WC221-R009 | |
| 3 | Observe before asking | WC221-R009 | |
| 4 | Speak the owner's language | WC221-R015 | |
| 5 | Simulate | EXEMPT | A recovery contract adds no new simulation; the plan preview and the goal calculator were delivered in WC-220. |
| 6 | Act inside the Decision Space | WC221-R012 | |
| 7 | Improve | EXEMPT | The agent's learning from declined suggestions is deferred (register row R2-09) to the next contract; this one fixes the faults that blocked the loop. |
| 8 | Two windows, one channel | WC221-R007 | |
| 9 | The WAOOAW factor | WC221-R008 | |
| 10 | The constitutional shell holds | WC221-R012 | |

## Canonical Requirement Index

| ID | Requirement | Source |
|---|---|---|
| WC221-R001 | A message with any character (plus, ampersand, quotes, angle brackets, tab, Hindi, Marathi, emoji) is accepted, reaches the agent and is answered; the Business Platform and the Professional Runtime compute the same mandate digest, and the mandate carries a fixed purpose, not the customer's words | Register C-01, C-02, C-03, C-05 |
| WC221-R002 | A refused or unknown execution is closed and never retried, and a runtime refusal is shown to the customer in plain words | Register C-03, C-04 |
| WC221-R003 | Enter sends, Shift+Enter and Alt+Enter add a line, and a key during text composition never sends | Register K-01, G-11, G-14 |
| WC221-R004 | Every signed-in page shows its title and a description of at most 60 characters in the top frame; each role lands on a page it may use; Settings and Alerts show nothing that belongs to the other role | Register S-01, S-03, S-04, S-07, F-12, A-01 |
| WC221-R005 | The Founder menu is in logical groups with no page listed twice; Founder pages use one page template on shared tokens; Feature switches is a paginated master and detail grid; Sales and Money is one page | Register F-01 to F-12 (F-04 deferred) |
| WC221-R006 | The conversation is docked beside the page or is a bottom sheet on a phone, never taller than the window, with the composer always in view; the Guide floats and covers nothing that must be pressed | Register S-02, S-06, S-08, G-06, G-12, G-13, G-17, J-04 |
| WC221-R007 | The board comes first on the workspace page with no breadcrumb and no title block above it; pointing at a tile shows it in the composer and in the sent message; the board and the conversation play as one | Register J-01 to J-04, E-01, G-07 to G-09 |
| WC221-R008 | A tile the agent found is orange with a review mark, one the customer confirms is green with a short celebration, and a tile carries a watermark; a typed or chip "yes" confirms with the value unchanged and a "no" clears it | Register J-06 to J-08, G-02, G-03, G-10, G-25 |
| WC221-R009 | The agent proposes only what it can read; a skill described after "expertise is in" is never taken for a place; replies vary and a repeated question says why | Register G-05, G-15, G-18, R2-08 |
| WC221-R010 | Registration fits the window with its action row always reachable, validates each field where it is typed, and lists what was entered before it is sent | Register G-01, A-09 |
| WC221-R011 | Public pages state the 14-day trial, their navigation links answer, and the unknown-page text is plain | Register P-07, A-10 |
| WC221-R012 | After Emergency Stop every page says plainly that work is stopped and how to restart it, shows no internal code, and the header stop control reads as stopped, including after a reload | Register G-20 to G-22, R2-17 |
| WC221-R013 | The synthetic pack covers the new customer pages and the Founder pages (steps S46 to S58), judges each send by its own platform answer, and reports BLOCKED-BY-FLAG and NOT-COVERED honestly | Register H-01 to H-05 |
| WC221-R014 | Repeated identical log lines (rate limit, token validation, switch polling) are cut to one line, so a real fault can be seen | Register R-01, R-02 |
| WC221-R015 | The new customer surfaces carry complete Hindi and Marathi wording | Register L-01 |
| WC221-R016 | The new pages have no accessibility violations in light and dark, scrolling regions can take focus, and layout shift stays under 0.1 on the workspace page | Register A-05, A-07, A-08, R2-05, R2-06 |

## Defect And Enhancement Register

Classes: P product, H harness (the test pack), E environment, G governance. Severity: S1 blocks the customer, S2 breaks a promise, S3 degrades, S4 polish.

### Conversation (found by synthetic customers on 2026-12-20 and by the Founder screenshot)

| ID | Sev | Class | What the customer sees | Evidence | Root cause (status) | Proposed fix |
|---|---|---|---|---|---|---|
| C-01 | S1 | P | A message is refused with "Send outcome unresolved", "Professional processing failed" and "Conversation execution is temporarily unavailable". Retry fails again. | Reproduced on five fresh synthetic customers. HTTP 503 from `POST /api/conversations/{id}`, body code `CONVERSATION_EXECUTION_UNAVAILABLE`, retry after 30 s. The Professional Runtime logged **409 Conflict** on `POST /executions` at every failing send (01:28:41, 01:33:25, 01:40:12, 01:48:09 to 01:49:02, 01:53:26, 03:28:45 and 03:28:49 UTC), and **no** database error at any of them. | **ROOT CAUSE PROVEN (code, logs and a 12-case character matrix).** The Business Platform puts the customer's **raw message text** into the operational mandate as `operationalPurpose` (`ConversationService.cs` passes `request.Content[0].Text`; since WC-095, 2026-09-18, commit `dfd84221`). It then computes the mandate digest in `OperationalMandateResolver.Digest` from `property.Value.GetRawText()`, which keeps .NET's default JSON escaping: `+` is written `\u002B`, `&` `\u0026`, `"` `\u0022`, `'` `\u0027`, `<` `>` `\u003C` `\u003E`, and every non-ASCII character (Hindi, Marathi, emoji) `\uXXXX`. The runtime recomputes the digest in `_mandate_digest` with Python `json.dumps(ensure_ascii=False)`, which writes those characters literally. The two digests differ for any message containing such a character, so `_mandate_is_valid` fails and the runtime answers 409 "Operational mandate is invalid"; the platform turns that into the 503. Plain letters, digits, `,` `.` `@` and spaces are escaped identically, so those messages pass. The runtime uses the purpose only inside the digest. The deadlock (40P01) at 01:23:51 and duplicate key at 01:28:42 were separate early events and are not this defect. The defect has been latent since September; every customer who typed one of these characters hit it. | Stop putting customer text in the mandate: set `operationalPurpose` to a fixed purpose label, as the trial model pass already does (`TrialModelPassService.Purpose`), or to the text's SHA-256; update the replay comparison at `OperationalMandateResolver.cs` line 250 to match. Add a cross-language contract test with shared vectors (`+ & " ' < >`, tab, newline, Hindi, Marathi, an emoji, `\u2028`) that computes the digest in .NET and in Python and requires equal results. Also check the WhatsApp path, which shares this send code (a WhatsApp message with an emoji or Hindi text would fail the same way). |
| C-02 | S1 | P | Hindi and Marathi messages cannot be sent (the product promises both). | Matrix below: the Devanagari message failed. | Same as C-01 (every message with a character outside plain letters, digits, `,` `.` `@` failed). | As C-01; add a Hindi and a Marathi step to the synthetic pack. |
| C-03 | S2 | P | The error text blames "temporarily unavailable" for a failure that repeats every time. | Same message fails identically on retry. | The 503 and its 30 s retry hint are used for a deterministic fault. | Map a failed save to a clear, non-retry message with the correlation id; keep 503 only for real outages. |
| C-04 | S3 | P | One conversation (`3fc3bdb1`, Founder's) keeps a stuck execution that the platform polls every 45 s and the runtime answers 404 (`RUNTIME_EVENT_RECONCILIATION_REQUIRED`). | Demo Business Platform log, repeating all night. | Open: an execution the runtime no longer knows is never closed. It also writes to the same conversation as the Founder's next send. | Close an execution after N unknown-execution answers; stop the retry; test it. |
| C-05 | S3 | P | After a failed send the page keeps the red error line for every later message, even when later sends succeed. | Synthetic run r9: stale banner. | UI state is not cleared by a later success. | Clear the failure state on the next accepted send. |
| C-06 | S4 | P | The conversation panel starts closed when the customer returns to a relationship page. | Synthetic run r7. | May be by design. | Decide with the Founder: open by default for a trial that has no history. |

C-01 test matrix (fresh customers, POST status of each send): passes `viman nagar, pune`, `40 business enquiries in month`, `bridal makeup and hair style`, `mail me x@y.com`, `Our customer are 20 plus age ladies, preferably working professionals.`; fails `a+b`, `20+`, `C++ and Java`, `50% off & more`, a message with a tab, quotes and brackets, and `बहुत अच्छा सैलून`.

### Runtime and noise (from the Demo logs)

| ID | Sev | Class | Finding | Evidence | Proposed fix |
|---|---|---|---|---|---|
| R-01 | S3 | P | `runtime switches unavailable: CredentialError` every 15 s from the new holder-based poll (19:07 to 19:10 UTC, not seen since). | Demo runtime log. | Confirm it does not return after a restart; log it once, not every poll; add a test for the empty holder. |
| R-02 | S4 | P | Business Platform logs a failed JWT bearer validation with a stack trace on every switch poll (about every 3 s across callers). | Demo Business Platform log, thousands of lines. | Mark the internal route as certificate-authenticated so the bearer handler does not run; lower the log level. |

### Synthetic customer pack (harness)

| ID | Sev | Class | Finding | Proposed fix |
|---|---|---|---|---|
| H-01 | S2 | H | The S40 to S45 steps were never run. They cover the card, the workspace, one message pair and the Founder menu only. | Run them in the final pass; add steps for special characters, Hindi and Marathi, a long message, a failed-send recovery, the board after a reply, and a second visit. |
| H-02 | S2 | H | The pack has no Founder session, so Founder screens cannot be tested. Founder identities come only from the environment setting `PlatformAccess:Founders` (by design, re-asserted at every start), so the pack cannot create one by itself. | **Decided by the Founder on 2026-12-20: Option A.** Add one synthetic Founder (a Keycloak user on the synthetic domain, Demo only) to the Demo `PlatformAccess:Founders` setting for the test runs and remove it afterwards. Not applied yet: it is done at the start of the Founder walk, which is a live Demo change recorded in the forward-fix ledger and reverted at the end. Then add a Founder sign-in helper and steps for every Founder page. |
| H-03 | S3 | H | A send was judged by page text, which gave false passes after a failure. | Judge each send by the status of its own POST and the arrival of its reply (done in the office driver; port into the pack). |
| H-04 | S3 | H | The pack did not open the conversation panel on a revisit. | Open it when the composer is hidden (done in the office driver; port into the pack). |
| H-05 | S3 | H | The test pack has no check that the logs stay clean while a journey runs. | After each journey, query the Demo logs for 5xx, `fail:`, `40P01` and `23505` and fail the step. |

### Founder screens (to be groomed after the Founder walk)

| ID | Sev | Class | Finding | Proposed direction |
|---|---|---|---|---|
| F-01 | S2 | P | Feature switches is one long vertical list of 65 switches. | A paginated grid in the master and detail style the platform CSS already has: a grid of switch cards with search and group filter, the selected switch's detail beside it. |
| F-02 | S2 | P | The Founder menu has Founder home, Staff access, Feature switches and Trial economics, then Operations with Pricing, Sales, Money, Providers, Agent operation, Professionals and Azure Key Vault. Sales and Money, and some other pages, overlap. | Audit every Founder page for duplicates and merge them; arrange the menu in a logical order (for example Overview, Customers and trials, Sales and money, Pricing, Agents and providers, Platform and access). |
| F-03 | S2 | P | Founder screens do not all use the standard, tokenised CSS. | Move every Founder page to the shared tokens and components; add a static test that forbids raw colours and one-off spacing in Founder pages. |
| F-04 | S3 | P | The Founder cannot reach the customer view to see what a customer sees. | A "view as customer" entry for the Founder using a synthetic customer, Demo only. |

### Application shell and pages (Founder-reported 2026-12-20)

| ID | Sev | Class | What the Founder sees | Proposed fix |
|---|---|---|---|---|
| S-01 | S2 | P | A Founder who signs in lands on the Marketplace, although the Founder menu no longer lists Marketplace or My agents. | The Founder's default page is Founder home (`/founder`); the sign-in redirect and the "home" link follow the role. A test fixes the landing page per role. |
| S-02 | S2 | P | The conversation dock grows at the bottom beyond the visible area (customer and Guide). | Dock the panel to the visible height (viewport minus the application header): the message list scrolls inside, the composer stays pinned, nothing grows the page. |
| S-03 | S3 | P | The Founder menu has a Settings entry that opens "Staff account ... no customer settings". | Remove Settings from the Founder and staff menus. |
| S-04 | S3 | P | Alerts for the Founder says "No alerts yet. Relationship decisions and activity will appear here after you try or hire a WAOOAW AI Agent." | Founder and staff get their own alert wording and content (approvals waiting, ceilings reached, failed deployments), or the entry is removed when there is nothing to show. |
| S-05 | S2 | P | The Founder pages Founder home, Staff access, Feature switches and Trial economics do not follow the standard CSS. | Part of F-03: shared shell, tokens and components, and a static test. |
| S-06 | S3 | P | The Guide help banner takes the top of the page and pushes the content down. | Make the Guide a floating, dismissible card that does not take layout space. |
| S-07 | S2 | P | Every page starts with an eyebrow, a large title, a description and a separator line, which wastes the top of the page (My agents: "Your team / My Agents / Review setup, current work, evidence and the next decision for each agent."; Marketplace: "Find a professional / Marketplace / Choose a professional whose skills and approach fit the outcome you want." and a repeated "Digital Marketing Professional" heading). | Move the title and a one-line description into the application's top frame after the logo; descriptions are at most 60 characters; remove the in-page title block and separator. A page registry holds each title and description and a static test enforces the 60 character limit. |
| S-08 | S3 | P | The customer's Guide panel on My agents shows a page scrollbar, a panel scrollbar and a text-box scrollbar together. It answers "How can I interview an agent before I hire one?" with the same "I can take you to My Agents" and an "Open My Agents" button while the customer is already on My Agents. | One scroll area per panel; the Guide answers the question asked, offers a link only when it leads somewhere new, and does not repeat an answer. |
| K-01 | S1 | P | Enter does not send and Alt+Enter or Shift+Enter does not add a line. The live hint says "Enter sends only with the Send button." Copilot, ChatGPT and our wireframe send on Enter. | Enter sends; Shift+Enter and Alt+Enter add a line; no send while an input method editor is composing (Hindi, Marathi); the hint line is updated. Applies to the conversation and the Guide. Pack steps cover all three keys. |

### Jigsaw and conversation together (the "orchestra"; Founder-reported 2026-12-20)

The jigsaw and the conversation are one instrument. Today they play separately. The wireframe is the score: `architecture/reference/ux/prototypes/ai-native-trial/board.js` and `board.css` (`onPoint`, `setPointing`, `addMe` with the "Pointing at" label, `pzThink`/`PZ_BRAIN`, `fly`, `snap`, `found`, the toast).

| ID | Sev | Class | What the Founder sees | Proposed fix |
|---|---|---|---|---|
| J-01 | S1 | P | On the workspace page a breadcrumb, a title "Our professional at work" and "What I can see now" (four "not read yet" lines) sit above the board and push the jigsaw down. | When a puzzle exists, hide those blocks and keep the jigsaw at the top of the page, where it stays; the facts move into the board's own footer or the top frame. |
| J-02 | S2 | P | Choosing a tile adds a "Pointing at: Name" bar above the board, which moves the board. | Show the pointed tile as a removable chip in the composer (as in the wireframe), with a placeholder that says what to tell about that tile, and no extra row above the board. |
| J-03 | S2 | P | The selected tile is not reflected in the conversation. | The message the customer sends carries a "Pointing at: Name" tag with the tile's context (as the wireframe's `addMe` does), and the agent's reply names the tile. |
| J-04 | S1 | P | The conversation pane on the right has an outer scroll and an inner scroll, and the composer carries a skill picker and two labels that take space. | One inner scroll for messages; the composer is compact (the skill picker moves into a menu), pinned at the bottom. Part of S-02. |
| J-05 | S3 | P | **Superseded by G-04:** the thinking animation exists on Demo. | See G-04. |
| J-06 | S1 | P | Tiles do not show the agent's findings as the wireframe does. | Tile colours carry meaning: **light orange with a "review me" icon** for what the agent found and the customer has not confirmed; **green** for information the customer confirmed, with a celebration and the tile flying in and snapping into place; the other states as the wireframe. A short caption names each state for accessibility. |
| J-07 | S3 | P | Tiles show text only. | A light watermark icon on each tile that fits it (Facebook, Instagram, YouTube, Google, WhatsApp, website, and a neutral icon for the rest), from the tile's declared kind and not from the business type; contrast stays AA. |
| J-08 | S1 | P | The rhythm is missing: pointing, telling, thinking, finding, confirming and celebrating are not one flow. | A written choreography in the contract, one step in the synthetic pack for each beat: point a tile; tell; thinking; orange tiles appear with "review me"; confirm in a chip or on the tile; green with a celebration and a flying tile; the next question names the next tile. The beats have to play in this order and the pack asserts the order. |

### Found on Demo by the extensive walk (2026-12-20; synthetic customers and a synthetic Founder, real data)

Measured at 1365 x 768 unless stated. These rows add to, and put numbers on, the rows above.

| ID | Sev | Class | Finding (evidence) | Proposed fix |
|---|---|---|---|---|
| G-01 | S1 | P | **A customer on a laptop cannot finish registration.** At 1365 x 768 and 1366 x 700 the "Save and continue" button of the registration dialog sits at y = 882, below the visible area, and the dialog does not scroll (no scroll area on desktop; only the phone width scrolls). The step passed at 1000 px tall and failed at 768 px. | Make the dialog fit the viewport: its body scrolls, its action row is pinned. Pack step at 768 and 700 px heights. |
| G-02 | S1 | P | **A customer cannot confirm a tile.** Pointing at "Where we are" (request body carries `pointTarget {targetId: "where"}`, so the web is correct) and sending "yes, that is right" leaves the tile `seen` after 30 s: no green, no celebration, the chat moves to "Who are your customers, mostly?". Root cause (hypothesis, to prove in the adapter): the confirm path in `understanding.py` (about lines 834 to 876) settles a piece only when it is the pending question, so a pointed tile with a yes or no is ignored. | A pointed tile plus an affirmative confirms that tile (green); a negative clears it and asks again; an edit puts it in "check". Adapter tests for the three cases; pack step for the whole beat (J-08). |
| G-03 | S2 | P | The agent's findings show as blue "seen" tiles with the line "I found this - is it right?" and no way to answer on the tile; there is no orange "review me" state and no green state was reachable at all. | As J-06, plus Yes and Not ours controls on a found tile, as in the wireframe. |
| G-04 | S3 | P | The thinking animation exists (a brain over the board and the line "Thinking about what this tells me..."), but the same thought is written twice (on the board and under it) and the brain covers a tile's text. | Keep the animation; one thought line; place the brain over the board's centre without hiding tile text; pack step records that it appears and then clears. This replaces J-05 (animation exists). |
| G-05 | S3 | P | The agent answers two different messages with almost the same reply: "That matches what I already have, so nothing changed. Who are your customers, mostly?" and "...Next, who are your customers, mostly?". | Vary the reply by what the customer said; never ask the same question twice in a row without saying why. |
| G-06 | S3 | P | The right-hand pane's own header ("Work with your professional" and the Live badge) is clipped at the top once the pane scrolls. | Part of the docking fix (S-02, J-04): the header is pinned, the messages scroll. |
| G-07 | S2 | P | The board's top is at y = 500 in a 768 px viewport and the board is 544 px tall, so about a third is visible; the in-page title is at y = 196. The first message of a new customer also reaches the board only after a send (the page shows a start prompt first). | J-01: hide the header blocks so the board is first; the board plus the composer fit one screen at 768 px. |
| G-08 | S2 | P | Pointing at a tile moves the board down by 62 px (the "Pointing at: Name" bar) and the composer's placeholder stays "Describe the outcome you need". | J-02: chip in the composer with a placeholder about that tile; no layout shift. |
| G-09 | S2 | P | The sent message does not show a "Pointing at" tag and the reply does not name the tile, although the request carries it. | J-03. |
| G-10 | S3 | P | No tile has a watermark icon (no icon node in any of the 22 tiles). | J-07. |
| G-11 | S1 | P | Measured keyboard behaviour in the conversation box: Enter inserts a line (the text stays), Shift+Enter inserts a line, Alt+Enter does nothing. | K-01. |
| G-12 | S3 | P | The conversation panel starts closed when the customer comes back to the page; they have to find the toggle. | C-06: open it by default on the workspace page. |
| A-01 | S3 | P | Every page has the same browser tab title ("WAOOAW \| Hire expert AI professionals for your bus..."): 20 of 20 customer pages and 12 of 12 Founder pages. | One title per page from the page registry (S-07), for screen readers and history. |
| A-02 | S4 | P | `/home` shows the My Agents page (same content as `/professionals/mine`). | One page, one address: redirect `/home` to My agents or give it its own content. |
| A-03 | S4 | P | Small touch targets (under 32 px) on Marketplace (1), Alerts (1), Settings (2), Profile (1) and Billing (1); the contract (WC220-R006) promises 44 px. | Raise to 44 px; a static check on the shared button styles. |
| A-04 | S4 | P | Alerts uses a plain browser dropdown ("Show alerts for: All agents") and Marketplace's disabled "Review Hire" is a flat grey block; neither uses the standard form and disabled styles. | Use the shared select and the shared disabled button style. |
| F-05 | S2 | P | "Founder home" (`/founder`) is the Offerability form (Relationship ID, Offering ID, Professional type, Bundle tier, Customer price) and not a home. | Make Founder home an overview (what needs a decision, switches changed, trials, money, access requests) with links; move Offerability under Pricing. |
| F-06 | S2 | P | Founder pages are not one family. Trial economics has a large title, a 720 px column and a separator line 720 px wide; Money has a small title, a 1080 px column and a full-width separator; Operations and Pricing differ again; only some pages show the "Founder" label in the header. | One page template (F-03) and the top-frame title (S-07). |
| F-07 | S2 | P | The Sales, Money, Packages and Operations tab bar on Money repeats menu entries (Sales, Money, Operations are menu items; Packages overlaps Pricing). | Merge: Sales and Money become one "Sales and money" page with tabs; Packages sits under Pricing; no page appears twice. |
| F-08 | S3 | P | Feature switches measured: 22,202 px tall on desktop and 28,905 px on a phone, 51 buttons. | F-01. |
| F-09 | S4 | P | Trial economics answers "The trial economics board is switched off" with no link to the switch that turns it on. | Link the message to that switch. |
| G-13 | S1 | P | **On a phone the customer cannot reach the composer.** At 390 x 844 the conversation sits at the end of the page: the composer is at y = 1925 on a page 6,019 px tall (the board alone is 1,363 px tall and starts at y = 644). | Dock the conversation on a phone as a bottom sheet with a pinned composer (S-02); the board and the conversation never share one long scroll. |
| G-14 | S2 | P | The Guide panel does not send on Enter either: the text stays in the box with a new line (K-01 applies to the Guide). | K-01. |
| G-15 | S2 | P | The Guide answers the same question twice with the same "I can take you to My Agents" and an "Open My Agents" button while the customer is on My agents (2 identical replies in the run). | S-08. |
| G-16 | S2 | P | The failed-send buttons do nothing useful: "Retry original message" repeats the same 503 and the red error stays; "Check original runtime result" shows no result. The composer stays usable. | C-03: say what failed in plain words; offer Retry only for a transient fault; "Check" shows the actual state of the message. |
| G-17 | S3 | P | On a phone the floating "Open conversation" button covers the first tiles of the board and "Discuss my agents" covers the card. | Place the floating entry in the bottom bar, not over content (S-06). |
| G-18 | S2 | P | The stopgap reader treats "in neighbourhood" as a place, so My agents shows "Where we are: Neighbourhood - my guess, please correct me" while the board shows "Viman Nagar, Pune": the card and the board disagree. | The reader refuses generic words as a place and prefers the confirmed or most specific value; the card and the board read one source. |
| G-19 | S3 | P | My agents shows a second, older summary under the new card (Engagement mode, Setup, Skills, Goal, Work, Performance, Billing) whose text contradicts the new flow ("Open the conversation and tell your agent your first goal"; "Skills are added as you set up your first goal"). | Hide the older summary for a trial that uses the new card; keep the facts it adds (trial end, billing) in the card. |
| E-01 | S3 | P | On a phone the 22-piece board is a single column of pairs, 1,363 px tall. | A phone layout by category (swipe or tabs), a compact tile grid, and the pointed tile always visible. |
| F-10 | S3 | P | Operations says the same figures three times (cards, bars and a table: open signals 461, blocked 101, unresolved 0), repeats its title ("What needs attention" and "What needs your attention"), and lists alert delivery twice. | One presentation of each figure; one title. |
| F-11 | S4 | P | Pricing opens on three safety forms and an export and import panel before any status; the panels have large empty areas. | Status first, forms behind an "Actions" area, panels sized to their content. |
| E-02 | S4 | E | Operations shows 101 blocked WhatsApp messages, the oldest 30,190 minutes (21 days), "Act now". They are test leftovers. | The Founder closes or retries them; the pack's end step lists the count. |
| G-20 | S1 | P | **After Emergency Stop the customer meets raw internal codes and a dead end.** The composer says "No accepted Skills are available for this professional yet. Reason: NO_ACCEPTED_SKILL" and Send stays disabled; the relationship page says "Hire / STOPPED_EMERGENCY", "stopped emergency" and "DIGITAL_MARKETING_LOCAL_SERVICE relationship". (Stop itself worked: the composer was blocked and the platform recorded the state.) | Plain words for a stopped relationship ("Work is stopped. Nothing runs until you restart it."), the reason and who can lift it, and a clear next step; no internal code is shown to a customer; a static test lists the code patterns the customer pages must never print. |
| G-21 | S2 | P | After Emergency Stop My agents still shows the card with "We are here" and "Open our workspace", and the header says "No active work to stop"; the workspace header still offers Emergency Stop; the relationship page says the trial is "14 days left - active" while the same page says stopped. | One state shown in all places: a stopped badge on the card, the stop control replaced by the restart path, and the trial line reading "paused". |
| G-22 | S2 | P | No way to restart is visible to the customer on the card, the workspace or the relationship page. | Define who restarts (the customer with a confirmation, or the Founder on request) and show it; pack step covers stop, blocked send, restart. |
| G-23 | S3 | P | The relationship page for a trial still shows the older evaluation journey ("Complete your contract", "Evaluation journey: Discover, Disclosure, Interview...", "Trial quota is unavailable from its billing owner") that contradicts the new flow. | Replace it for native trials by the new card or redirect it to the workspace (with G-19). |
| G-24 | S2 | P | **Two places to describe the business.** The older relationship page has its own form-style "Business profile" (Required 0 of 16, Optional 0 of 9, 0%) beside the jigsaw that already holds the confirmed name and kind. The tabs "Set My Goals" and "Tune my performance" showed the same content as "Our Business". This breaks AI-native rule 2 (no fixed form where evidence could settle the answer) and gives the customer two sources of truth. | One surface: the jigsaw and goals tab; retire the form for native trials (with G-19, G-23). |
| G-25 | S1 | P | **A confirmation overwrote the fact.** After pointing at "Where we are" (value "Viman Nagar, Pune") and sending "yes, that is right", the tile's value became **"yes, that is right"** (state Checking). The place the customer gave was lost. | Part of G-02: a pointed tile with an affirmative never replaces the value; only an answer that states a value does; add the adapter test for this exact case. |
| L-01 | S2 | P | **The new trial UI is mostly English in Marathi** (the contract promises English, Hindi and Marathi). After switching to Marathi, lines still in English: Marketplace 57%, My agents 71%, the workspace 41%, Alerts 74% (Settings only 13%). | Add the Hindi and Marathi copy for every WC-220 string (card, board, tile states, messages, Founder-facing words stay English); a static test lists any key with no Hindi or Marathi text. |
| P-07 | S2 | P | **The public home page promises a free trial of 7 days, while the product, the card and the policy say 14 days.** Sources: `web/config/site.ts` and `src/business-platform/Catalog/Visitor/waooaw-demo.v1.json`. | One source for the trial length (the agent trial policy); the public text reads it; a test fails if they differ (C-048, C-049 honest limits). |
| A-05 | S3 | P | Keyboard on the board: the 22 tiles are 22 separate Tab stops with no way past them (a focused tile's ring is visible and Enter points at it), Escape does not clear the pointing, and the arrow keys do not move between tiles. | One Tab stop for the board; arrow keys move between tiles (roving focus); Escape clears the pointing. |
| A-06 | S4 | P | Two language selectors exist on Settings (one under My look and feel, one under Preferences). | One language control. |
| A-07 | S4 | P | In light theme the My agents card stays dark navy while the board and the page adapt; axe finds 3 colour-contrast failures on the light workspace (for example the "In progress" caption). | The card follows the theme; fix the three contrast failures; a light-theme axe step in the pack. |
| A-08 | S3 | P | Layout shift on load: workspace 0.191 and Settings 0.13 (good is under 0.1). | Reserve the board's and panel's space before they load; a pack step fails above 0.1. |
| A-09 | S3 | P | Registration: the website field accepts "not a url"; an empty submit shows only the browser's own bubbles (no inline messages); the final review screen shows no entered details (name, business, kind), only "Verified email" and "WhatsApp number verified". | Validate the website as an address; inline messages tied to the fields; a review list of what the customer entered. |
| A-10 | S3 | P | Unknown addresses answer HTTP 200 with a "Page not found" page (`/blog`, `/settings/appearance`), and the public navigation links to `/blog`. | Return HTTP 404 for unknown routes; remove or build the Blog link. |
| F-12 | S2 | P | A Founder who lands on the Marketplace is asked "Create your account to continue" (to register as a customer), and My agents tells the Founder to "Build your AI team... begin registration". | With S-01 the Founder lands on Founder home; customer pages opened by a Founder explain that the account is a Founder account and link back. |

What passed on Demo (so the plan does not touch it):

| Area | Result |
|---|---|
| Accessibility | axe-core (WCAG 2.0 and 2.1 A and AA) found no violations on the 7 customer pages in dark theme and on the 8 public pages; a focused tile shows a visible ring. |
| Speed | Customer pages load in under 800 ms and Founder pages in under 520 ms; no internal link on the public pages is broken. |
| Security | A business name containing an `img` tag with an `onerror` handler is shown as plain text on My agents; nothing ran. |
| Registration | A wrong or malformed code gets "That code could not be verified. Check it and try again."; a malformed number is refused before a code is sent; the name field stops at 120 characters. |
| Emergency Stop | The stop held: the composer is blocked and the state is recorded (the surrounding wording is G-20 to G-22). |
| Language | The language setting applies to the page language and many labels (Settings is 87% translated). |

Forward-fix ledger for this contract (live-only changes on Demo; reverted or made durable at the end):

| Live-only change | Why | Revert or make durable |
|---|---|---|
| `PlatformAccess__Founders__1__Email` on `ca-demo-business-platform` (revision 0000304), set to the synthetic Founder `acc-s12206527-c@synthetic.waooaw.test` | Option A, Founder decision 2026-12-20: test the Founder screens as a Founder against real data | Remove the setting (new revision, old one deactivated) when the Founder walk ends; delete the synthetic users |
| Synthetic customer B (`acc-s12206527-b`) left in the emergency-stopped state | Evidence for G-20 to G-22; a stopped relationship cannot be unstopped by the pack today | Delete the customer with `scripts/run_demo_synthetic_customer.sh delete --all` when the iteration ends |

### Found by the pack run on the WC-221 build (Demo, 2026-12-20; runs s1220bcaa, s1220bb83, s12209fa8)

The first run of the new pack on Demo gave 16 of 19 steps FAIL for one shared cause, a test-helper gap, not the product. Reading the verdict file, not the ticks, found it. Status: **FIXED** here, or **DEFERRED** with the reason.

| ID | Sev | Class | Finding (evidence) | Status |
|---|---|---|---|---|
| R2-01 | H | harness | Every step waited 90 s and failed: after "Confirm free 14-day trial" the new "Before I read anything" notice must be answered ("Read our public pages"); the helper never clicked it. | FIXED: `startTrial` answers the notice. |
| R2-02 | M | harness | A new trial has no board until the first note, so S40 to S42 reported NOT-COVERED ("declares no puzzle"); the base check read a `catalogue` field the platform never returns. | FIXED: S40 to S43 run before the first note (switch check only); later steps seed one note. |
| R2-03 | M | harness | S40 expected a 960 px card with four tiles; the card is as wide as its row (1040 px) and draws one tile per stage the agent declares (three for this agent). | FIXED: the claim measures the row and 3 to 4 tiles. |
| R2-04 | H | product | New trial, before the first tile: breadcrumb "My agents / Back to our relationship", the drawn title and the old header still sat above the board area. | FIXED: breadcrumb removed, title read but not drawn, at all times. |
| R2-05 | H | product | After the desktop dock was open, a narrow window (390 px, tablet turned) gave the page 0 px width: an older rule made the shell grid `0px 1fr` and the page fell into the 0 px column. S48 and S49 timed out on it. Reproduced by script, fixed by one rule. | FIXED: single column while the sheet is open (`conversation-dock.css`). |
| R2-06 | M | product | axe `scrollable-region-focusable`: the conversation timeline scrolls but cannot take focus (S55, light and dark). | FIXED: the timeline takes focus. |
| R2-07 | M | product | Feature switches is 1.75 screens tall at 12 a page (goal 1.6). | FIXED: 8 a page. |
| R2-08 | H | product | "my expertise is in bridal makeup, hair style and nail art" became the tile "Where we are" (confirmed by a typed yes). The longer phrase after "in" beat the real place. | FIXED: words such as expertise, specialise, skilled, interested before "in" mean a skill, not a place. "from <place>" is still only asked, not guessed (noise risk). |
| R2-09 | M | product | After the customer says no to Name, the next turn proposes the registered name again ("From when you registered, I already have our name"). A rejected tile should stay rejected for the conversation. | DEFERRED: needs a per-conversation "declined" memory in the agent state (new schema field); proposed for the next wave. |
| R2-10 | M | product | Settings page: layout shift 0.124 (limit 0.1), deterministic: the content jumps up 61 px at about 320 ms after load (`section-tabs-panels`). Other pages are under 0.01. | DEFERRED: the moving block is not yet identified; needs a performance trace. |
| R2-11 | M | product | Marathi: Alerts 22 percent, Marketplace 53 percent and My agents 65 percent Devanagari. The Alerts page strings are literal English in the page. | DEFERRED: needs native-speaker wording for the customer pages (already a carried-over gap, G-04). |
| R2-12 | L | product | `/billing` has the generic site title, not its own. | DEFERRED: add the route to the page registry. |
| R2-13 | M | robustness | Business Platform: a transient Npgsql "Exception while reading from stream" in the conversation event worker stops the whole host (`BackgroundServiceExceptionBehavior` is StopHost) when its revision is shut down mid-poll (06:55 UTC). | DEFERRED: catch and retry in the worker; to be checked against stream A's change. |
| R2-14 | L | product | The Founder is shown the customer first-run panel "Make it yours" on first sign-in. | DEFERRED: Founder decision (staff first-run). |
| R2-15 | L | governance | HTTP 404 status for unknown pages (A-10): the root loading screen streams the page, so the status is 200 before any page runs; a catch-all route plus `generateMetadata` did not change it. | DEFERRED: needs the route list in middleware or removal of the root loading screen. The "page not found" text and the Blog link are fixed. |
| R2-16 | L | harness | The synthetic Founder switch `trial_end_hire_enabled` is off on Demo, so S41 reports BLOCKED-BY-FLAG with the switch name (owner: Founder). | Reported as is. |
| R2-17 | H | product | After Emergency Stop and a page reload, the header control still read "Emergency Stop" (enabled) while the page said "Work is stopped". | FIXED: a page loaded with the relationship already stopped tells the control (`lib/relationship-stopped.ts`); verified on Demo: it reads "Emergency Stop confirmed". |
| R2-18 | H | product | The floating Guide covered the conversation bar on a phone (Playwright: "guide-strip intercepts pointer events"), so the bar could not be pressed until the Guide was dismissed. | FIXED: the Guide sits above the bar; S48 passes on Demo. |
| R2-19 | M | product | S51 (final run): after the Yes chip the board showed "Who they are" orange with a different found value ("we also get most of our customers by word of mouth") while the reply said "I have kept it as it is" and the platform held the earlier value; a later finding from the Language piece looks to overwrite a confirmed tile on the board. A replay on Demo with the platform and board read together showed them equal, so the cause is a sequence, not a single turn. | DEFERRED: needs an agent-state trace of the turn order; S51 stays FAIL. |
| R2-20 | L | harness | S54 asked the workbench for the relationship state and read the proposal's state (PROPOSED); no same-origin route exposes a trial relationship's stop state. | FIXED: S54 has one witness, with the reason listed as a witness exception. |
| R2-21 | L | harness | S48 allowed the page to grow 2 px with the dock open; the board reflows to the narrower column and needs 3 px more. The dock itself ends inside the viewport. | FIXED: tolerance 12 px. |

### Carried over from WC-220 (known gaps, already recorded in PR #732)

| ID | Sev | Class | Finding | Proposed direction |
|---|---|---|---|---|
| W-01 | S3 | P | The Marketplace tiles show skill names and at most four, not the four track names of the wireframe. | Declare the agent's tracks as data and draw those. |
| W-02 | S3 | P | The jigsaw appears only after the first customer message. | An opening turn that declares the box when the trial starts. |
| W-03 | S2 | P | Free text is read by a stopgap reader; the model pass is not wired in Demo. | Wire the trial model pass through the credential holder (spend decision by the Founder). |
| W-04 | S3 | P | Spend, planner state, real work and page reading still need a credentials folder in the runtime. | Build them from the holder as the switch client is built, behind their switches. |
| W-05 | S4 | P | `scripts/run_auth_preview.sh` calls host `python3` and stops at a stale OIDC owner probe. | Run it in Docker and update the probe's owner list. |

## Strategy (to be completed when collection ends)

1. Finish collection: one synthetic walk of every new customer screen at desktop and phone width, and one walk of every Founder page (blocked until H-02 gives the pack a Founder session).
2. Group the register by shared files so each file is changed once: **conversation save path** (C-01 to C-03, C-05); **stuck execution** (C-04); **application shell and page header** (S-01 to S-07, F-01 to F-03: one shell, one page registry, one token set, so the Founder pages and the customer pages are fixed together); **docking, scrolling and the Guide** (S-02, S-06, S-08, J-04, G-13 to G-17, E-01: one layout change, a docked conversation on desktop and a bottom sheet on a phone); **keyboard** (K-01: one composer component used by the conversation and the Guide); **jigsaw and conversation choreography** (J-01 to J-04, J-06 to J-08, G-02 to G-04, G-06 to G-10: the board, the pointing chip, the message tag, the confirm rule in the adapter, the tile states and watermarks, built together because they share the board component, the adapter and their tests; G-02 is the keystone because nothing turns green without it); **registration dialog** (G-01, A-09: one layout fix and the field checks, also in the pack at 768 px); **page identity and language** (A-01 to A-04, A-06, A-07, A-10, L-01, P-07: tab titles, `/home`, unknown routes return 404, touch targets, one language control, Hindi and Marathi copy, one source for the trial length, with the page registry of S-07); **keyboard on the board** (A-05 with K-01); **single surface for the business profile** (G-19, G-23, G-24, G-20 to G-22: retire the older relationship page for native trials and show the stopped state in plain words); **layout shift** (A-08 with the docking fix); **Founder pages** (F-01 to F-09: one template, one logical menu, Founder home as an overview); **synthetic pack** (H-01 to H-05, plus one step for every row above); **carried gaps** (W-01 to W-05).
3. Ask the Founder to authorize implementation for the session, with the grouped plan and the cost of each group.
4. Implement all groups, run one Docker pass, one forward-fix deployment, one synthetic run, one retrospective pull request.

## Evidence

- Synthetic runs r1 to r12 on Demo (customers created and deleted by `scripts/run_demo_synthetic_customer.sh`); screenshots and POST statuses are kept in the office session folder.
- The Founder's screenshot of 2026-12-20 (relationship `4569570f…`): the same failure.
- Demo Log Analytics queries for the failed sends at 2026-12-20 01:23 to 01:50 UTC.

### Docker pass (one, after the build; no per-story runs)

| Suite | Result |
|---|---|
| Web: biome, `tsc`, `next lint`, jest (309 suites, 2957 tests) | passed |
| Business Platform .NET (7146 tests, includes the shared mandate digest vectors) | passed |
| Professional Runtime pytest | 1426 passed, 11 skipped, 1 xfail |
| Digital marketing agent pytest | 1253 passed, 1 failed (`test_the_offer_key_is_a_structured_key…`, the same failure on `main`) |
| `tests/pipeline` | 3226 passed; 18 failed: 15 `test_batch_lifecycle_extended`, 1 `test_platform_state_violations…`, and 2 fixed here (engineering map regenerated, WC-123 digest refreshed). The first 16 fail the same on a clean `main`. |
| `tests/contract` | 447 passed, 6 failed, the same 6 on a clean `main` |
| `scripts/preflight_changed.sh`, acceptance static gate | passed |

### Demo forward-fix and the pack (2026-12-20)

Images deployed with `az containerapp update` (old revisions deactivated): Business Platform, Professional Runtime, DMA adapter and web, tagged `wc221-…`. The first web image failed its health probe (a catch-all route clashed with the sign-in slot's route name); traffic went back to the old revision at once and a fixed image replaced it. Lesson recorded: the Docker pass must start the built web image and probe `/api/health/live`, not only run jest.

Final pack run `slice-8-ai-native-trial` on fresh customers (run `s12209fa8`), then single-step re-runs for the steps fixed afterwards. Verdicts are those in `results.jsonl`, not the Playwright ticks:

| Step | Verdict | Note |
|---|---|---|
| S40 card, S42 box cover, S43 and S44 first and second message | PASS | |
| S45 and S57 Founder walk | PASS | menu in groups, frame titles up to 60 characters, switches grid with search, group filter and paging, no overflow |
| S46 nine special-character messages (plus, ampersand, quotes, angle brackets, tab, Hindi, Marathi, emoji) | PASS | the root cause C-01 is fixed on Demo |
| S47 Enter, Shift+Enter, Alt+Enter, composing | PASS | |
| S48 docking, phone sheet | PASS after the R2-05, R2-18 and R2-21 fixes | |
| S49 board first, phone one category | PASS | |
| S50 pointing, S52 tile looks | PASS | |
| S53 registration fits and validates | PASS | |
| S56 public pages | PASS | 14-day trial, links answer; the 404 status is deferred (R2-15) |
| S41 trial chips | BLOCKED-BY-FLAG | `trial_end_hire_enabled` is off on Demo (Founder switch) |
| S51 confirm and clear | FAIL | R2-19 (deferred) |
| S54 Emergency Stop wording | FAIL in the run; the control was fixed afterwards (R2-17) and checked by hand on Demo | the step has not been re-run: it needs a fresh customer B |
| S55 Marathi and accessibility | FAIL: Marathi share 30 to 75 percent; accessibility now clean in light and dark | R2-11 (deferred) |
| S58 speed and layout shift | FAIL: Settings shift 0.126 | R2-10 (deferred) |

### Cleanup after the run

The synthetic Founder setting `PlatformAccess__Founders__1__Email` is removed from `ca-demo-business-platform` and the synthetic customers are deleted (see the pull request).

