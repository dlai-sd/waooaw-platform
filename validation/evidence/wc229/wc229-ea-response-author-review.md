# WC-229 Enterprise Architect response: author review

Reviewer: the Chief Enterprise Architect office, as author. Not independent. Reviewed: `wc229-ea-institutional-response.md`, `wc229-ea-proposed-adr-amendments.md`, `registers/ea-disposition.csv` against the Founder direction of 2026-12-27, the three review documents, the cited ADRs and claims, and the CBA response.

## Checks run (Docker Python, read-only)

All EA-1 to EA-9, CBA-R01 to CBA-R08, R2-03 to R2-05 and M1 to M7 appear in the disposition register; every decision id referenced is defined (18 decisions EA-D01 to EA-D18); 22 invariants INV-01 to INV-22 are numbered once; the six amendment sections A to F exist; FR-1 to FR-8 are stated in the five-part form; the derived top-up contents (72, 144, 289 PWU) and the two-attempt image ceiling (1,540 paise) were recomputed and appear in the response.

## Defects found and corrected before commit

| # | Severity | Defect | Correction |
|---|---|---|---|
| 1 | High | A first pass treated the CBA's fixed top-up as a design input; the accepted ADR-066 records Founder decision D7 (25 percent of monthly hire, contents derived) | Recorded as conflict M2; D7 prevails; derivation rule and illustrative contents given |
| 2 | High | A first pass accepted the CBA's three-attempt image ceiling; ADR-066's ladder allows one controlled retry and then needs the owner's yes | Recorded as M4; two automatic attempts; CBA to recompute |
| 3 | High | The CBA response shows PWU to the owner; C-051 and ADR-066 decision 6 forbid unit names reaching the owner | Recorded as M1; PWU is internal; INV-02 lint |
| 4 | Medium | The register and the response disagreed on a non-existent decision id (EA-D20) | Replaced by "section 7" in both |
| 5 | Medium | One register status value was ungainly (FOUNDER_RESERVED_NONE_CBA_AMENDS) | Renamed ROUTED_TO_CBA |
| 6 | Medium | The pillar question looked unanswerable from the knowledge base alone | A Platform Pillar Register (17 pillars) exists in the Founder strategy record of 2026-08-07; mapped, and ratification recommended |
| 7 | Low | The repository operating skills call ADR-073 proposed; it was accepted on 2026-12-22 | Recorded as M8 |

## What is not verified or not within this office

I did not read `src/` or tests (office boundary). Unverified: weighted multi-unit reserve in WBE; implementation and enforcement of `learnedFrom`; coverage of the vocabulary linter for billing strings; `margin_watch`; whether every observation source has a Thread Catalog entry; whether `MONTH_CAP` already overlaps the proposed `PERIOD_COST_CAP`. The proposed amendments are text only; none is accepted. CSA, the Founder and the research author have not answered. The CBA's stress, fit and allocation figures were taken as given; I checked only their architectural consequences.

## Completeness against the direction

Items 1 to 13 of the architectural scope are answered in EA-D02 to EA-D18 and the invariants; EA-1 to EA-9 are dispositioned; amendment text, six-core boundaries, reuse and extension table, CSA handover, PIE amendments, Founder recommendations and residual risks are present. No other office's answer is simulated.

No implementation, expenditure, deployment, publication, admission, pricing change or activation is authorised.
