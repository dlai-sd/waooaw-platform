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
2. Group the register by shared files: the conversation save path (C-01 to C-03, C-05), the stuck execution (C-04), the Founder shell (F-01 to F-04), the synthetic pack (H-01 to H-05) and the carried gaps (W-01 to W-05).
3. Ask the Founder to authorize implementation for the session, with the grouped plan and the cost of each group.
4. Implement all groups, run one Docker pass, one forward-fix deployment, one synthetic run, one retrospective pull request.

## Evidence

- Synthetic runs r1 to r12 on Demo (customers created and deleted by `scripts/run_demo_synthetic_customer.sh`); screenshots and POST statuses are kept in the office session folder.
- The Founder's screenshot of 2026-12-20 (relationship `4569570f…`): the same failure.
- Demo Log Analytics queries for the failed sends at 2026-12-20 01:23 to 01:50 UTC.
