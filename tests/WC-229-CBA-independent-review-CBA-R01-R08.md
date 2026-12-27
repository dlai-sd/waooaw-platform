# WC-229 — Independent review of CBA institutional response

Reviewed commit: `1f5781f095b276c34fcff134df7e7f434e715745`
Branch: `ib/229/dma-professional-competency-preparation`
Sources: `validation/evidence/wc229/wc229-cba-institutional-response.md` and `validation/evidence/wc229/registers/cba-commercial-model.json` at that commit.

## Verdict

Accept the Professional Employment Offer as the commercial design foundation, subject to the eight targeted findings below. Final package approval remains premature. Preserve standing duties, reachability, mandatory 60% margin on GST-exclusive revenue, customer authority and entitlement protection. This review inspected the committed response and model outputs, not an independent execution of the model script or verification of billing implementation, constitutional or tax interpretations.

## CBA-R01 — Creative units do not cover the full professional competency model

**Priority: P0**

We researched 23 competencies, but the proposed pool has only eight weighted activities.

| Professional work | Explicit pool allocation |
|---|---|
| Content writing and images | Yes |
| Screenplay and multimedia | Yes |
| Experiment design | Yes |
| Reply drafts | Yes |
| Paid-media design | Yes |
| Competitive intelligence | Not defined |
| Website optimisation | Not defined |
| Search and discoverability | Not defined |
| Lead qualification | Not defined |
| Customer lifecycle marketing | Not defined |
| Reputation management | Partially |
| Referral and partnership marketing | Not defined |
| Offer and pricing optimisation | Not defined |
| Booking and commerce enablement | Not defined |

Some of these could fall within standing duties, but the allocation and associated cost ceilings are not explicit.

**Required correction:** map all 23 competencies to standing duties, pooled professional work, specialist engagements or separately authorised execution.

I would call it **Professional Work Units (PWU)** rather than Creative Units. Creative production is only one part of DMA's employment.

## CBA-R02 — Professional autonomy in resource allocation

**Priority: P0**

The CBA describes production work as something the owner chooses from a pool.

Our AI-native ambition is stronger than that. DMA should independently determine the best allocation of available resources against agreed business goals, subject to customer approval and execution authority.

For example, a manufacturer might benefit more from competitor research, RFQ qualification and landing-page improvements than 20 social media posts.

The customer should not need to become a marketing manager allocating individual work units.

## CBA-R03 — Reachability after budget exhaustion

**Priority: P0**

The promise that DMA remains reachable after consuming 100% of its conversation envelope is desirable but not yet economically or technically established.

Even an answer based on existing memory may require inference, retrieval and infrastructure expenditure.

CSA and EA must define a funded continuity mechanism that preserves basic communication without bypassing cost enforcement or degrading the professional into an unhelpful automated responder.

## CBA-R04 — Top-up economics are incomplete

**Priority: P1**

The proposed ₹750 top-up has very little cost headroom.

| Item | Amount |
|---|---:|
| Customer payment | ₹750.00 |
| GST-exclusive revenue at 18% | ₹635.59 |
| Maximum delivery cost at 60% margin | ₹254.24 |
| Proposed work-unit cost | ₹250.00 |
| Remaining headroom | ₹4.24 |
| Payment fee, assuming 2% | ₹15.00 |
| Margin including payment fee | **58.31%** |

If the same 2% payment fee applies to the top-up, it fails the margin requirement.

The theoretical minimum whole-rupee price would be ₹784 under those assumptions, before any other incremental costs. CBA should recalibrate using the actual authorised rates.

## CBA-R05 — Commercial fit classification is too simplistic

**Priority: P1**

The number of incremental outcomes required to recover the hire fee is useful, but it does not establish whether the business is a good fit.

| Business | At ₹5,000 hire fee | At ₹10,000 hire fee |
|---|---:|---:|
| Restaurant, ₹140 contribution per cover | 36 covers | 72 covers |
| Retailer, ₹300 contribution per order | 17 orders | 34 orders |
| Sweets shop, ₹100 contribution per order | 50 orders | 100 orders |

A restaurant with substantial unused capacity might be a better commercial fit than a photographer who needs only one additional booking but has no available dates.

The fit-check should consider capacity, baseline performance, sales cycle, seasonality, addressable demand, affordability and available marketing channels.

Also, the CBA model and narrative disagree on the indicated launch package for some businesses, including the restaurant and WAOOAW. Reconcile those recommendations.

## CBA-R06 — Owed-entitlement credits

**Priority: P1**

The ₹15 credit calibration is not sufficient to establish margin protection in every scenario.

If DMA has already incurred expenditure attempting an unsuccessful deliverable, the credit reduces revenue without necessarily removing the corresponding cost.

The model must distinguish unattempted work, partially completed work, failed work, rejected work and successfully delivered work. Customer remedies must not depend on whether WAOOAW can preserve its margin.

## CBA-R07 — Combined financial stress

**Priority: P1**

The model tests individual rate increases, GST changes and credit scenarios. It should also test simultaneous adverse conditions, including provider rate increases, exhausted retries, refunds, carried entitlements and payment costs.

The 36% realised-margin example is useful, but it is one stress scenario, not an established worst-case outcome.

## CBA-R08 — Fixed-quantity fallback

**Priority: P0**

I do not recommend accepting the fixed-quantity fallback merely because the existing package engine may not support pooled units.

That would reintroduce the commercial restriction we have just removed.

EA and CSA should determine whether the existing WBE package model can be extended compatibly. If an extension is necessary, it belongs in the implementation scope.

## Integration guidance

Proceed with targeted corrections to the existing CBA response and commercial model, not a new research cycle. CBA owns commercial definitions and assumptions; EA and CSA own architectural and solution feasibility. Do not simulate their answers. Keep proposed package quantities, prices, credit calibration and rates provisional until authorised read-back and Founder decisions. No productive implementation, expenditure, pricing activation, deployment or publication is authorised by this review.
