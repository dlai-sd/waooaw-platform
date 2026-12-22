# WC-222 - AI-Native Completion: Model Everywhere, View As Customer, One Consent, Honest Addresses

## Record Control

| Field | Value |
|---|---|
| Authoring office | Platform IT Expert (Office 10, INST-010), 2026-12-20 |
| Evidence status | MERGED (#736); implementation PARTIAL: 5 of 9 PASS, 4 BLOCKED; model path not live; closure open |
| Status | **IN IMPLEMENTATION.** Stacked on pull request #734 (WC-221); it is rebased onto `main` when #734 merges. |
| Founder assignment | Current conversation, 2026-12-20: "ai native means model for everything. so record my decision and proceed", "fix this" (Settings shift), "prepare new work contract and then proceed as instructed earlier, index file for fast release, docker testing after all stories implemented, combining similar stories on some parameter to get better time and cost optimization." |
| Roadmap | Not an item of `ROADMAP.md` (a follow-up of WC-221 assigned by the Founder in conversation). `ROADMAP.md` and WC-168 to WC-173 are not edited. |
| Depends on | WC-221 (#734) |
| Technology stacks | Professional Runtime and DMA adapter (Python), Business Platform (.NET), web (Next.js), synthetic pack (Playwright) |

### Status note (2026-12-22, Platform IT Expert, WC-225 Story 0)

The Status row below is the text written at authoring time and is kept. Evidence-supported status by dimension:

| Dimension | Value | Evidence |
|---|---|---|
| Authority | APPROVED (this contract's build and decisions D1 to D7) | Founder assignment: "so record my decision and proceed", "fix this", 2026-12-20. No other authorisation is claimed. |
| Implementation | PARTIAL | R002, R003, R004, R006 and R009 are built and pass. R001 model path is not live (W2-03), R005 Marathi below the line (S55), R007 (W2-05) and R008 (W2-04) are open. |
| Merge | MERGED (#736) | Commits bd1a7087, 32f1a5f8 and 3e78b50c in `main`. The Status row still reads "IN IMPLEMENTATION" and "rebased onto `main` when #734 merges". |
| Deployment | DEPLOYED (Demo, read-back: view-as audit 4 started, 160 viewed requests, 6 refused writes) | Evidence section: forward fix of 2026-12-20 on Demo; no pack run id is named. UAT and Prod: NOT_WITNESSED. |
| Verification | PARTIAL | 5 of 9 ledger rows PASS; R001, R005, R007 and R008 BLOCKED. See `WC-222-requirements.yaml`. |
| Closure | OPEN | WC-223 took over the model path (its Deviation record). Decision needed from the Founder: close this contract with R005, R007 and R008 deferred, or keep it open. |

## Founder decisions recorded (2026-12-20)

| # | Decision | Effect on this contract |
|---|---|---|
| D1 | AI-native means the model is used for everything. | The model reads and answers; rules are only the fallback when the model fails or its allowance is spent. Spend is approved (W-03, W-04). |
| D2 | "View as customer" was skipped; do it and test it with test Founders, as we do with test customers. | R002: built, switch-controlled, read-only, audited, and walked by the synthetic Founder. |
| D3 | Asking permission to read public pages is nonsense: they are public. Any consent goes into the trial and hire "I agree to terms" part. | R003: the separate notice screen is removed; the terms checkbox carries the consent and the same record is sent. |
| D4 | A wrong address is said plainly to the customer: not found, so it does not exist until a correct one is given that can be read and related. A wrong address or page is never processed. | R004: customer-given addresses are checked; unreadable ones are refused in plain words and never stored as facts; unknown pages of ours answer a real 404. |
| D5 | Marathi (and Hindi) wording: AI-native, no human involved. | R005: the wording is written by the office with the model and ships without a native-speaker gate. |
| D6 | Fix the Settings layout shift. | R006. |
| D7 | A suggestion the customer rejected must not come back. Where a search finds many pages for a business (Facebook, Google, Instagram, YouTube), the agent asks the customer to pick one of its top three. | R007 and R008. |

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** YES

| # | Rule | Met by requirement | Exemption (reason) |
|---|---|---|---|
| 1 | Reuse first | WC222-R001 | |
| 2 | The agent decides | WC222-R008 | |
| 3 | Observe before asking | WC222-R004 | |
| 4 | Speak the owner's language | WC222-R005 | |
| 5 | Simulate | EXEMPT | No new simulation surface; the plan preview and the goal calculator were delivered in WC-220. |
| 6 | Act inside the Decision Space | WC222-R002 | |
| 7 | Improve | WC222-R007 | |
| 8 | Two windows, one channel | WC222-R008 | |
| 9 | The WAOOAW factor | WC222-R008 | |
| 10 | The constitutional shell holds | WC222-R002 | |

## Canonical Requirement Index

| ID | Requirement | Source |
|---|---|---|
| WC222-R001 | The model reads the customer's words and chooses the agent's next question in the trial; the runtime builds its planner clients from the Key Vault credential holder (no credentials folder); the Founder switches that gate it are on in Demo; a failed or exhausted model call falls back to the rules and never blocks a reply | D1; WC-221 W-03, W-04 |
| WC222-R002 | A Founder can view the customer pages as one chosen customer sees them, read only, with a banner that names the customer and a way out; every start and every request is audited; any change request is refused; it needs a Founder switch that is off by default | D2; WC-221 F-04 |
| WC222-R003 | The trial and hire "I agree to terms" checkbox states that the agent reads the owner's public pages (read only, posts and spends nothing); the separate notice screen is gone; the same consent record is sent with the start; the website field moves to the conversation | D3 |
| WC222-R004 | An address the customer gives (website, social page, map listing) is checked before it is used; one that cannot be found or read is said so in plain words, is never stored as a confirmed fact, and the agent asks for a correct one; an unknown address in our own application answers HTTP 404 from a route list built at release | D4; WC-221 R2-15 |
| WC222-R005 | Every customer page shows complete Hindi and Marathi wording, including Alerts, Marketplace, My agents, Settings, Profile and Billing, with no English left except names | D5; WC-221 R2-11 |
| WC222-R006 | The Settings page shifts less than 0.1 while it loads, and so do all customer pages | D6; WC-221 R2-10 |
| WC222-R007 | A tile or suggestion the customer rejected is remembered for the conversation and is not proposed again from the same source unless the customer brings it up | D7; WC-221 R2-09 |
| WC222-R008 | When a business name matches several pages or listings, the agent asks the customer to choose one of its top three, with "none of these", gives the reason for each, and records the choice or the refusals | D7 |
| WC222-R009 | The synthetic pack covers R001 to R008, walks the Founder view with the synthetic Founder, and the Founder switch `trial_end_hire_enabled` is on in Demo so the trial chips can be measured | D2; WC-221 S41 |

## Register

| ID | Class | Finding or request | Status |
|---|---|---|---|
| M-01 | enhancement | The trial planner and the model pass need a credentials folder Demo does not have (W-04); free text is read by a stopgap reader (W-03). | Stream M |
| M-02 | enhancement | Founder switches `ai_native_trial_ui`, `trial_planner_enabled`, `trial_model_pass_enabled`, `trial_spend_enabled`, `trial_observation_enabled` are off or untested in Demo. | Set on Demo by the office after the build, and recorded in the ledger |
| V-01 | story | A Founder has no way to see what a customer sees (F-04). | Stream V |
| V-02 | risk | View-as crosses the tenant fence (AD-004, C-063): it must be Founder only, read only, switch-gated, time-limited and audited. | Stream V (acceptance criteria) |
| C-01 | defect | A permission screen asks to read public pages before the trial starts (the notice). | Stream C |
| C-02 | enhancement | Consent wording belongs in the terms checkbox of the trial and hire. | Stream C |
| C-03 | story | An unreadable customer-given address is silently used or dropped. | Stream A |
| C-04 | defect | Unknown application pages answer HTTP 200 (A-10). | Stream C |
| L-01 | defect | Alerts, Marketplace, My agents and other pages are partly English in Marathi and Hindi. | Stream C |
| P-01 | defect | Settings shifts 0.126 while loading (61 px at about 320 ms). | Office, after the build (needs a Demo trace) |
| T-01 | story | A rejected tile or suggestion comes back (R2-09), also for registered names. | Stream A |
| T-02 | story | A business name with many online matches needs a top-three choice. There is no search tool yet: candidates come from the readers the agent has (website, provider connections, public pages given); a search source is a tool gap recorded for the Founder. | Stream A (mechanism); tool gap recorded |
| H-01 | harness | The pack needs steps for the above and the synthetic Founder view-as walk. | Office |

## Strategy

1. **Group by shared files, not by story.** Four streams with disjoint file ownership, so each file is changed once: **M** (Professional Runtime), **A** (digital marketing agent), **C** (customer web, consent, language, 404), **V** (view-as across the Business Platform and the web shell). The office owns the pack, the Demo switches, the Settings trace and the integration.
2. **Locate code through the index** (`architecture/reference/ENGINEERING-MAP.md`, `scripts/run_engineering_map.sh --find`), and regenerate it once at the end.
3. **Test once.** No Docker run per story; one Docker pass after all four streams are in, then one forward-fix deployment, one synthetic run (customers and Founder), one retrospective pull request.
4. **Demo only, forward fix**, with a ledger of live-only changes (images, switches).

## Evidence

### Docker pass (one, after all four streams)

| Suite | Result |
|---|---|
| Web: biome, `tsc`, `next lint`, jest (311 suites, 2997 tests) | passed |
| Business Platform .NET (7190 tests, with view-as identity and reader pass tests) | passed |
| Professional Runtime pytest | 1449 passed, 11 skipped, 1 xfail |
| Digital marketing agent pytest | 1277 passed, 1 failed (the same failure on `main`) |
| Static preflight, acceptance static gates, requirement ledger (9 requirements) | passed |

### Demo forward fix and the pack (2026-12-20)

Images `wc222-…` of web, Business Platform, Professional Runtime and the agent adapter were started locally and probed (`/api/health/live`, `/`, `/no-such-page` 404) before they were deployed. Live-only changes: Business Platform `FounderViewAs__Enabled=true`, `TrialEndHire__Enabled=true`, `PlatformAccess__Founders__1__Email` (synthetic Founder, removed after the run); billing engine `TRIAL_END_HIRE_ENABLED=true`.

| Step | Verdict | Note |
|---|---|---|
| S40 to S50, S52 to S54, S56 to S59, S61 | PASS | S56 and S61: unknown pages answer a real 404; S58: Settings no longer shifts; S59: consent is in the terms, no separate screen, the record is sent |
| S41 trial chips | PASS | after the billing setting `TRIAL_END_HIRE_ENABLED` was set (found by the pack: days left were null) |
| S60 view as customer | PASS | banner, read-only, a change refused (403), Exit view ends it; a customer cannot open the picker |
| S51 confirm and clear | FAIL | WC-221 R2-19, unchanged |
| S55 Marathi | FAIL | 74 to 90 percent Devanagari (was 30 to 75); accessibility clean in light and dark; the English components still listed in the pull request |

Demo logs for the run: 0 MANDATE_INVALID, 0 deadlocks (40P01), 0 duplicate keys; view-as audit: 4 started, 160 viewed requests, 6 refused writes; one background-worker host stop at a revision shutdown (WC-221 R2-13).

### Found by the pack in this contract

| ID | Finding | Status |
|---|---|---|
| W2-01 | View as served the customer routes with the Founder's token subject, so identity routes answered 404 ("couldn't load your workspace preferences") | FIXED: the viewed customer's identity is substituted per request in the membership middleware |
| W2-02 | Billing engine setting `TRIAL_END_HIRE_ENABLED` was off, so `daysLeft` was null and the chips could not show | FIXED on Demo (live-only); must be made durable in the Demo environment settings |
| W2-03 | The model path is not live: the reader prompt layer is not published and the billing reservation proof is not wired | OPEN (stream M note) |
| W2-04 | No candidate source for the top-three choice (place search returns names only) | OPEN: tool gap for the Founder |
| W2-05 | A declined value is forgotten once its tile is filled and cleared again | OPEN: needs a `declined` list in the piece state |
| W2-06 | Hire shows the consent sentence but sends no record | OPEN: platform contract unchanged |
