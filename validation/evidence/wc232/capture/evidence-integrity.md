# WC-232 evidence integrity audit (batch D)

Founder instruction: a comment ID alone is not evidence that an acceptance obligation passes. This audit read the bound test for each row; no verdict was raised. Only binding-A/B/C.csv were edited; no test file was changed (no honest additional assertion was possible: user-event is not installed, dotnet was not run, and the missing facts are product gaps).

## Method

- Read every row of binding-A (140), binding-B (93), binding-C (107), binding-S05 (14), joining each to its control assertion, and read the bound test body for every flagged row and a sample of the rest.
- Classified the 219 rows bound only by control id in `test-reference-index.csv`: 123 carry the id in a test title (still read for fit), 96 carry it only in a file-header or per-test comment. Every comment-only row was mapped to a named test or downgraded.
- Re-ran `tests/professional-runtime/test_wc232_authority_controls.py` and `test_wc232_multi_capability_reasoning.py` in the Python runner: 29 passed.
- dotnet was not run. Rows whose evidence is a dotnet test are "written not run" and are not counted as proven by this audit.
- Other agents were editing binding CSVs and WorkbenchWhatsAppResponder concurrently (e.g. contextRef for the progress link, M07-A05 locale rows, EXCEPTION to FIXED moves). Those changes were not audited here; the S14 exact-subject downgrades stand until a test proves the new responder behaviour end to end.

## Counts

| Scope | Rows read | SUFFICIENT | STRENGTHENED | DOWNGRADED to PARTIAL |
|---|---|---|---|---|
| binding-A | 140 | 131 | 0 | 9 |
| binding-B | 93 | 90 | 0 | 3 |
| binding-C (existing rows) | 107 | 96 | 0 | 11 |
| binding-S05 | 14 | 14 | 0 | 0 (3 already PARTIAL, confirmed correct) |
| index-only rows (in no binding file) | 219 | 203 | 0 | 16 (appended to binding-C.csv) |
| Total | 573 | 534 | 0 | 39 |

Notes: SUFFICIENT includes NOT_AUTOMATABLE, GAP and EXCEPTION rows, which were read and are already non-PASS. The 16 index-only downgrades are new PARTIAL rows appended to binding-C.csv. Fixed a malformed CSV row in binding-C (M05-A06-02, unquoted comma in the test name).

## Changes

| control_id | previous verdict | audit result | reason | test file::name |
|---|---|---|---|---|
| M07-A09-03 | ADDED | DOWNGRADED PARTIAL | Only `.focus()` asserted; no keyboard event dispatched (no user-event); keyboard-only operation unproven | wc232-binding-a.test.tsx::are named native buttons... |
| M07-A10-02 | COVERED | DOWNGRADED PARTIAL | Bound test asserts an empty status region, not that a clarification is announced | induction.test.tsx::says the same as the animation in words... |
| M07-A15-01 | ADDED | DOWNGRADED PARTIAL | Width preference only; appearance preference save failure is silent by design | wc232-binding-a.test.tsx::says a failed width save is out of date... |
| CSA-A02-03 | COVERED | DOWNGRADED PARTIAL | Messaging dispatch only; other egress paths not asserted; dotnet not run | MessagingSafetyTests.cs::AKillSwitchAnEmergencyStopOr... |
| CSA-A04-02 | ADDED | DOWNGRADED PARTIAL | Vacuous negative: no credential or custody value is ever seeded, so the credential scan cannot fail | Wc231EvidenceExportTests.cs::AnErasedLessonsText... |
| CSA-A07-01 | COVERED | DOWNGRADED PARTIAL | Gate logic only; every path is NOT_DEMONSTRATED, so parity for supported actions is unproven | retirement.test.ts::activates only with parity PASS... |
| CSA-A08-01 | ADDED | DOWNGRADED PARTIAL | Proxy: two hand-written TEXT declarations stand in for a second admitted profession | wc232-binding-a.test.tsx::draws two different professions... |
| P05-A06-01 | ADDED | DOWNGRADED PARTIAL | Proxy: jsdom resize/viewport event stands in for the mobile on-screen keyboard | wc232-binding-a.test.tsx::keeps the draft and a named, enabled Send... |
| J09-07 | ADDED | DOWNGRADED PARTIAL | Exercises the creative Approve button, not any direct right (stop, pause, revoke, terminate, export, erase) | wc232-binding-a.test.tsx::are named native buttons... |
| M03-A09-02 | COVERED | DOWNGRADED PARTIAL | Stale quote refused; accepting the refreshed quote is not asserted; dotnet not run | HireEndToEndChainPostgresTests.cs::APackageClosedAfterTheQuote... |
| M03-A12-02 | ADDED | DOWNGRADED PARTIAL | Proves payment does not confirm the plan, not that it authorises no publication; not run | TrialHireTests.cs::T6_10_the_plan_is_ready_to_approve... |
| D07-06 | ADDED | DOWNGRADED PARTIAL | Words equivalent only; exact-slot landing unasserted (visual) | induction.test.tsx::speaks an accepted contribution once... |
| M05-A08-02 | COVERED | DOWNGRADED PARTIAL | Literal prop plus a heading; no proof the figure comes from billing | proactive-learning.test.tsx::keeps the five kinds apart... |
| M05-A11-01 | ADDED | DOWNGRADED PARTIAL | Service-level; test supplies contextRef; real WhatsApp path issued null (M06-A07-02) | Wc232S14ChannelParityTests.cs::HandoffRedeemsToTheExactSubject... |
| AR-09-01 | ADDED | DOWNGRADED PARTIAL | Same as M05-A11-01 | same |
| AR-09-02 | ADDED | DOWNGRADED PARTIAL | Same as M05-A11-01 | same |
| J10-02 | ADDED | DOWNGRADED PARTIAL | Same as M05-A11-01 | same |
| M06-A02-01 | COVERED | DOWNGRADED PARTIAL | Web selection only; WhatsApp selection not wired | induction.test.ts::selects exactly one tile... |
| M06-A02-02 | COVERED | DOWNGRADED PARTIAL | Same as M06-A02-01 | same |
| M06-A14-01 | ADDED | DOWNGRADED PARTIAL | Customer text passes through unchanged; locale preservation across the switch not asserted | Wc232S14ChannelParityTests.cs::RightToLeftAndNonLatin... |
| P05-A05-02 | COVERED | DOWNGRADED PARTIAL | Link names the relationship only, not the subject; only a MEDIA block exercised, no Flow | Wc232S14ChannelParityTests.cs::UnsupportedBlockWithoutFallback... |
| R01-I01-02-c | ADDED | DOWNGRADED PARTIAL | Reply is asynchronous and not observed; not run | Wc232S05MultiSkillDemonstrationTests.cs::OneContribution... |
| ADD-26 | COVERED | DOWNGRADED PARTIAL | Policy check in isolation; WhatsApp wiring unasserted | QuietHoursCheckTests.cs::AMarketingMessageOutsideTheWindow... |
| ADD-20 | index-id (comment) | DOWNGRADED PARTIAL | No test asserts the web issues no inference calls | proactive-artifacts.test.tsx (header comment) |
| ADD-25 | index-id (comment) | DOWNGRADED PARTIAL | Test only classifies by age; no template or no-send assertion | Wc232S14ChannelParityTests.cs::OutsideTheWindowIsProactive... |
| ADD-28 | index-id (comment) | DOWNGRADED PARTIAL | Flow not admitted; encryption, replay protection and versioning unproven | Wc232S14ChannelParityTests.cs::FlowBlockUsesItsTextFallback... |
| ADD-35 | index-id (comment) | DOWNGRADED PARTIAL | Thresholds tested; the measured task set is not | shared.test.ts::passes only measured samples... |
| M03-A11-02 | index-id (comment) | DOWNGRADED PARTIAL | Renderer echo; no cross-channel commercial-state comparison | Wc232S14ChannelParityTests.cs::RendererShowsServerFiguresVerbatim |
| M06-A08-01 | index-id (comment) | DOWNGRADED PARTIAL | URL shape only; no subject in the link | Wc232S14ChannelParityTests.cs::HandoffUrlCarriesOnly... |
| R05-02 | index-id (comment) | DOWNGRADED PARTIAL | Same as M06-A08-01 | same |
| M03-A13-01 | index-id (comment) | DOWNGRADED PARTIAL | No mobile viewport or layout in jsdom | experience.test.tsx |
| CSA-A01-03 | index-id (comment) | DOWNGRADED PARTIAL | No shell-level receipt or explicit failure assertion | shared.test.ts |
| M05-A01-01 | index-id (comment) | DOWNGRADED PARTIAL | Web presentation only; admission without a prompt is server-side | proactive-artifacts.test.tsx |
| M05-A10-01 | index-id (comment) | DOWNGRADED PARTIAL | Logical observation identity retention not asserted | proactive-learning.test.tsx::keeps the earlier figure... |
| M05-A13-01 | index-id (comment) | DOWNGRADED PARTIAL | No cadence input on the web; engine side is M05-A13-02 | proactive-learning.test.tsx::shows nothing when nothing is meaningful |
| R01-I04-02-a | index-id (comment) | DOWNGRADED PARTIAL | No reservation exists on the client | composer-logic.test.ts::retries an unknown outcome... |
| M04-A04-02 | index-id (comment) | DOWNGRADED PARTIAL | Test name mismatch: proves unlisted asset is not found, not that expiry is shown | OwnerArtifactMediaReaderTests.cs::M04_A04_02_... |
| M03-A07-01 | index-id (title) | DOWNGRADED PARTIAL | Wallet read as given; no tradeoff explanation asserted | acquisition.test.ts::reads the wallet as the server gives it... |
| M02-A11-02 | index-id (comment) | DOWNGRADED PARTIAL | No test compares the promise with the admitted entitlement | acquisition.test.ts::promises no outcome, price or capacity... |

## Confirmed SUFFICIENT (examples read in full)

- S05: all 11 PASS_PYTHON rows (authority, held-skill, stop fence, no fallback); 29 Python tests pass. The 3 PARTIAL rows (R01-I02-02, R01-I03-02-b, J05-03) are correctly PARTIAL.
- S13 rights: J09-01, J09-02 (REVOKE body asserted), J09-04, J09-05, J09-08, P06-01, P06-07 (revision displayed), P06-06.
- Comment-only rows mapped to a real test: BP09-01 (table over loading), M01-06, M01-07, M01-08, AR-01-01, CSA-A01-01, M05-A12-01, J09-03, ADD-23, ADD-24, ADD-21, ADD-22, P05-A02-01/02/04 (expiry is exercised at line 149), P03-A03-03 (onerror markup escaped), D13-01/02, BP04-11 (compareVersions), M05-A02-01, M05-A06-01, M05-A07-01, M05-A08-01/03, M05-A09-01, M05-A14-01/03, J08-01, R08-01, AR-08-01, M04-A07-01, P05-A03-01 (VoiceMic discards a cancelled recording).
- Bidi rows M07-A06-01..03: price, receipt time and digest asserted inside `bdi` (HireBillingCard and decidedAt claims in the old notes are not asserted; the three asserted values are enough for the rows).

## Standing caveats (not downgraded, flagged for the lead)

- About 40 bound dotnet tests are "written not run" (S05, S14, hire chain, billing, export, trial hire). Their SUFFICIENT status depends on the lead's dotnet run: CSA-A02-01/02, CSA-A03-*, CSA-A05-*, M03-A04-02, M03-A09-01, M03-A10-01/02/03, M06-A09-01, M06-A10-03, R01-I01-02-a/b.
- BP03-08, M07-A03-03: jsdom stores `scrollTop`; unchanged value is meaningful only because no code sets it.
- M04-A12-04 uses a simulated translation (every string prefixed), which proves independence from wording, not a real locale.
- M07-A02-01: contrast is proven for presets and samples in `lib/skin`, not rendered surfaces.
