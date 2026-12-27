# WC-229 Constitutional Analyst response: author review

Reviewer: the Constitutional Analyst office as author; not independent (a separate INST-002 context or the Founder must perform any independent constitutional review, per the registry's independence note). Reviewed: `wc229-ca-institutional-response.md`, `wc229-ca-proposed-founder-instruments.md`, `registers/ca-conformance-register.csv`.

## Checks run
| Check | Result |
|---|---|
| Register parses (50 rows, unique ids, consistent columns) in the Docker runner | passed |
| Every CFR and U identifier in the response is defined in sections 4 and 5 | passed |
| Quotations of C-038, C-051, C-089, C-090, C-091, C-088, Art. IX, Art. XI, A-001, A-004, ADR-044, ADR-068 decision 7 and D2 re-read against the committed files | matched |
| Figures: loss illustration (INR 282.49 retained, INR 1,694.91 cap, INR 1,412.42 loss) and the 641 PWU Winner absorption recomputed from `cba-commercial-model.json` | matched |

## Defects found and corrected before commit
1. First draft treated the expired-looking WC-065 legal amendment as lapsed; the registry only says it is bounded to WC-065 PDR-065-07, so the text now says it is out of scope, without claiming an expiry.
2. First draft of the top-up determination simply accepted "expiry at period end"; corrected after noting each top-up funds its own cost cap, so carry-over is funded and avoids a forfeiture question.
3. The proxy question first read as a pricing detail; it is a C-091 and C-089 double-counting risk, so it is determined (CA-43) and drafted as Instrument 4.
4. The C-089 "exceed the floor by at least" wording differs from the Founder's margin-on-revenue decision and from the GST-exclusive basis; added as an open interpretation with Founder Action text, not resolved by me.
5. The CBA's "unused PWU expire" and "credit lapses" rules were checked against C-038; corrected to refund the unused top-up and unredeemed credit.

## Boundaries kept
- No legal determination; each such point is marked COUNSEL.
- The Constitution, ADRs, prices and Founder decisions are unchanged; instruments are drafts.
- No other office simulated; EA, CSA and CBA positions are cited and corrected only where constitutional evidence conflicts.

## Residual risks and limits
1. D2's implementation status rests on the policy file's statement, not a code reading or test run.
2. The claim that lessons are not in the evidence export is unverified; recorded as CA-17.
3. The burst-then-terminate loss uses assumed costs.
4. The Founder may prefer an amendment route for D2; the response gives it as alternative B with its A-001 cost.
5. The unmetered urgent path (CFR-4) adds a platform cost that no model yet prices.
