# WC-221 - AI-Native Trial Recovery: Defects, Enhancements and Founder Screens

## Record Control

| Field | Value |
|---|---|
| Authoring office | Platform IT Expert (Office 10, INST-010), 2026-12-20 |
| Status | **COLLECTION PHASE - IMPLEMENTATION NOT YET AUTHORIZED.** Defects and enhancements are being collected and grooming is open. When the list is complete the office groups it into one plan and asks the Founder to authorize implementation for the session. |
| Founder assignment | Current conversation, 2026-12-20: "We are not able to resolve conversation issue since last 4 deployments, this is shame." Open a new work contract for defects, enhancements and stories; use the engineering map index to save tokens; test new UI components with synthetic customers (not the earlier UI); collect defects, find the root cause, prepare the proposed fix; keep grooming the list and keep the synthetic customer pack up to date with the release; bring the Founder screens into synthetic testing; arrange Founder menus and pages logically on tokenised standard CSS; read Azure logs and traces where needed; run Docker tests once, after everything is complete. |
| Roadmap | Not an item of `ROADMAP.md` (a recovery of WC-220, deviation approved 2026-12-17). `ROADMAP.md` and WC-168 to WC-173 are not edited. |
| Depends on | WC-220 merged (PRs #730, #731, #732, #733) |
| Technology stacks | Web (Next.js), Business Platform (.NET), Professional Runtime and DMA adapter (Python), synthetic customer pack (Playwright, `tests/journey-acceptance`) |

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

## Defect And Enhancement Register

Classes: P product, H harness (the test pack), E environment, G governance. Severity: S1 blocks the customer, S2 breaks a promise, S3 degrades, S4 polish.

### Conversation (found by synthetic customers on 2026-12-20 and by the Founder screenshot)

| ID | Sev | Class | What the customer sees | Evidence | Root cause (status) | Proposed fix |
|---|---|---|---|---|---|---|
| C-01 | S1 | P | A message is refused with "Send outcome unresolved", "Professional processing failed" and "Conversation execution is temporarily unavailable". Retry fails again. | Reproduced on four fresh synthetic customers. HTTP 503 from `POST /api/conversations/{id}`, body code `CONVERSATION_EXECUTION_UNAVAILABLE`, retry after 30 s, correlation ids in the Demo web log. The same customer's plain messages pass. | **Narrowed, mechanism open.** The failure is in the Business Platform's own save, before the runtime is called (the runtime logs no POST for the failed send). Postgres error 40P01 "deadlock detected" in `ConversationStoreDbContext` on the batch that inserts the message, events, idempotency outcome, execution and pointer; one run also logged 23505 on `conversation_read_positions_pkey`. It is deterministic by content: see the matrix below. | Read `ConversationService.SendMessageAsync` and its write order against the read-position update; make the writes lock in one order or upsert with `ON CONFLICT`; add a Business Platform test with non-ASCII, `+`, `%`, `&` and quotes against real Postgres. |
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
| H-02 | S2 | H | The pack has no Founder session, so Founder screens cannot be tested. Founder identities come only from the environment setting `PlatformAccess:Founders` (by design, re-asserted at every start), so the pack cannot create one by itself. | **Decision for the Founder:** add one synthetic Founder (a Keycloak user on the synthetic domain, Demo only) to the Demo `PlatformAccess:Founders` setting for the test runs and remove it afterwards; or approve a Demo-only test role limited to the Founder screens. Then add a Founder sign-in helper and steps for every Founder page. |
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
| J-05 | S1 | P | The board does not show what the agent is doing with the customer's words. | After a send, a thinking animation (the wireframe's brain) shows on the board while the agent reads and looks for other facts that fit other tiles. |
| J-06 | S1 | P | Tiles do not show the agent's findings as the wireframe does. | Tile colours carry meaning: **light orange with a "review me" icon** for what the agent found and the customer has not confirmed; **green** for information the customer confirmed, with a celebration and the tile flying in and snapping into place; the other states as the wireframe. A short caption names each state for accessibility. |
| J-07 | S3 | P | Tiles show text only. | A light watermark icon on each tile that fits it (Facebook, Instagram, YouTube, Google, WhatsApp, website, and a neutral icon for the rest), from the tile's declared kind and not from the business type; contrast stays AA. |
| J-08 | S1 | P | The rhythm is missing: pointing, telling, thinking, finding, confirming and celebrating are not one flow. | A written choreography in the contract, one step in the synthetic pack for each beat: point a tile; tell; thinking; orange tiles appear with "review me"; confirm in a chip or on the tile; green with a celebration and a flying tile; the next question names the next tile. The beats have to play in this order and the pack asserts the order. |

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
2. Group the register by shared files so each file is changed once: **conversation save path** (C-01 to C-03, C-05); **stuck execution** (C-04); **application shell and page header** (S-01 to S-07, F-01 to F-03: one shell, one page registry, one token set, so the Founder pages and the customer pages are fixed together); **docking, scrolling and the Guide** (S-02, S-06, S-08, J-04: one layout change); **keyboard** (K-01: one composer component used by the conversation and the Guide); **jigsaw and conversation choreography** (J-01 to J-08: the board, the pointing chip, the message tag, the thinking animation, the tile states and watermarks, built together because they share the board component and its tests); **synthetic pack** (H-01 to H-05, plus one step for every row above); **carried gaps** (W-01 to W-05).
3. Ask the Founder to authorize implementation for the session, with the grouped plan and the cost of each group.
4. Implement all groups, run one Docker pass, one forward-fix deployment, one synthetic run, one retrospective pull request.

## Evidence

- Synthetic runs r1 to r12 on Demo (customers created and deleted by `scripts/run_demo_synthetic_customer.sh`); screenshots and POST statuses are kept in the office session folder.
- The Founder's screenshot of 2026-12-20 (relationship `4569570f…`): the same failure.
- Demo Log Analytics queries for the failed sends at 2026-12-20 01:23 to 01:50 UTC.
