# AI-Native Trial: Benchmark Sources Decision Record (R003)

**Status:** PROPOSED - the recommended source set needs the Founder's decision on FR-5 (sources, cost, licence) and FR-6 (any learning across customers). The method is decided: ADR-072 decision 3.  
**Date:** 2026-12-17  
**Authoring office:** Chief Enterprise Architect (Office 04, INST-004)  
**Work Contract:** WC-220, requirement WC220-R003, Founder-reserved decisions FR-5 and FR-6  
**Related:** ADR-072; `architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md`; WC214-R026 (a benchmark line cites its source and date and uses no pooled data)

## 1. Purpose

The goal calculator (ADR-072 decision 3) turns evidence into a range. Its inputs have four classes: observed, owner-confirmed, benchmark and assumed. This record lists where a **benchmark** may come from, what each source really gives, its access, cost and terms, and what was verified. Nothing is chosen that has not been checked; anything not checked is marked.

## 2. Verification method and limits

Each row was checked on 2026-12-17 against the vendor's published documentation where a search result gave it (marked **official**) or against recent secondary articles (marked **secondary: verify**). Prices are not quoted: they change; the Platform IT Expert records the current published price, per call, in the cost report (R039). Calls inside a trial are inside the 200-rupee cap (ADR-072 decision 6).

## 3. Source table

| # | Source | What it gives the calculator | Access (verified) | Terms that bind the design | Verification | Recommendation |
|---|---|---|---|---|---|---|
| S1 | The owner's confirmed facts (fee, close rate, enquiry volume) | Highest-weight inputs | The conversation | None beyond consent already given | Internal | Use; first source |
| S2 | The business's own ledger over time | Own conversion and seasonality as data arrives | Delivered (ledger) | Per relationship; never pooled | Internal | Use; narrows ranges month by month |
| S3 | Google Places API (New): rating, review count, hours, categories of the business and nearby peers | Peer comparison for the Found and Trusted rungs | Google Maps Platform key; billed per call by field mask | **Official:** content other than the place identifier must not be pre-fetched, cached, stored, exported or scraped; the place ID may be stored indefinitely; coordinates only up to 30 days; reviews and photos must show attribution and a link to the source; bulk copying of names, addresses or reviews is prohibited | Official (policies page, updated 2026-12-09) | Use **live reads only**; store the place ID and a retrieved-at time as the evidence reference, never the content; show attribution where reviews appear (build requirement R058) |
| S4 | Google Ads API Keyword Planner: monthly search volume and its month-by-month shape, competition level, bid ranges | Seasonality shape and local demand index (the monthly curve of R029) | A Google Ads account; since 2026-09-09 developer tokens are sunset and access levels are per Google Cloud project: brand verification then **Basic access** (15,000 operations a day) unlocks the planning services; Explorer access blocks Keyword Planner | The permissible-use category must cover keyword research; Basic access is requested in Cloud Console | **Official** (access levels page, 2026-12-14) and one secondary article | Apply for Basic access for a WAOOAW-owned project; use for season shape and volume; do not state bid or cost figures to owners without the source and date; the older "developer token" step in earlier working papers is out of date |
| S5 | Google Trends API | Consistently scaled search interest, 5-year rolling window | Alpha, a limited number of testers by application | Alpha terms | **Official** (Search Central, 2025-07; status in December 2026 not re-confirmed) | Apply as a tester; do not depend on it; S4 is the fallback for season shape |
| S6 | Meta Ad Library API: competitors' ads | Competitor offer patterns | Meta developer access | The API returns ads about social issues, elections or politics, plus ads delivered in the EU; **commercial ads outside the EU, including ordinary Indian business ads, are not returned**, and spend is only for political and issue ads | **Secondary: verify** against Meta's own Ad Library API documentation | **Do not use** for India competitor ads; competitor offers are read from the competitors' own public pages within the public-observation rules; scraping the Ad Library website is not allowed by this record |
| S7 | Domain pack priors (typical ticket, close rate ranges, season calendar) written by the Founder or a domain owner | Starting ranges before the owner's facts arrive | The Founder's domain packs (R022) | Each item carries source and date; Founder-approved before use | Internal | Use as the weakest benchmark; always wide |
| S8 | Published industry reports and agency benchmarks | Conversion and cost norms | Varies | Licence and quotation limits unknown | **Not verified** | None chosen; a report is added only after a licence and quotation check, with source and date |
| S9 | Anonymised patterns across customers (the table `institutional.platform_intelligence` exists) | Cohort priors once enough customers exist | Delivered schema, no use yet | WC214-R026 forbids pooled data; consent and data-protection counsel needed | Internal | **Not now** (FR-6): revisit after pilots with the Founder's written consent |

## 4. The order of use

When the calculator builds a range, inputs are used in this order of weight: owner-confirmed (S1), the business's own history (S2), live public observation (S3), season shape and demand (S4, then S5 if granted), domain priors (S7). Each number keeps its evidence class (observed, owner-confirmed, benchmark, assumed); a benchmark is the weakest class, always carries its source and date, and widens the range.

## 5. Consequences for the build

- **R058 (new):** observed third-party content is stored only as its terms allow. For Places: the place ID and a retrieved-at time are evidence references; rating, review text and counts are read live and shown with attribution, not persisted as content. The Platform IT Expert checks what the delivered observation cache stores and adds a per-source storage rule where needed.
- A cached or ledger-stored observation must name its source rule (store, derive only, or live only); an unknown source is live only.
- The benchmark section of the goal calculator pack (pack 5) uses this record's source classes; it does not name a vendor in code.
- Cost: S3 and S4 calls are inside the 200-rupee cap; their per-call prices are recorded from the vendors' current price lists in the cost report (R039); an observation that would exceed the released tranche does not run.

## 6. Decisions for the Founder (FR-5, FR-6)

| # | Decision | Recommendation |
|---|---|---|
| FR-5 | Which sources to use, their cost and licence | S1, S2, S3 (live only), S4 (apply for Basic access), S7; apply for S5 without depending on it; do not use S6; none of S8 until a licence check; S9 not now |
| FR-6 | Any learning across customers | Not now; revisit after pilots with written consent and counsel review |

## 7. Open items

| # | Item | Owner |
|---|---|---|
| OI-R3.1 | Confirm S6 and S5's current status from Meta's and Google's own pages before this record is accepted (the S6 finding is from secondary sources) | Chief Enterprise Architect |
| OI-R3.2 | Brand verification and the Basic access request for S4: who owns the WAOOAW Google Cloud project and Ads account | Founder |
| OI-R3.3 | Current published prices per call for S3 and S4 | Platform IT Expert (cost report, R039) |
| OI-R3.4 | What the delivered observation cache stores for Places responses | Platform IT Expert (R058) |
