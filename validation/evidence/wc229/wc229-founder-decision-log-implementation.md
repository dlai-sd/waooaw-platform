# WC-229 Founder decision log (post-merge, implementation phase)

Recorded 2026-12-27 by the Platform IT Expert from the Founder's written decision in the session. Each entry quotes the Founder; nothing is paraphrased into a stronger commitment. The 44 earlier dispositions (`registers/founder-decision-record.csv`) are unchanged.

## Decisions

| ID | Founder statement (verbatim) | Effect | Governance record |
|---|---|---|---|
| WD-45 | "I explicitly accept the four reviewed architectural amendments prepared under WC-229: ADR-066 Addendum 1 ... ADR-068 Amendment 1 ... ADR-069 Addendum 1 ... ADR-074 Amendment 1" | Accepts the exact reviewed texts (C-031). Releases gates G-03 and G-04 for all four ADRs | `adr/ADR-066-addendum-1-*.md`, `adr/ADR-068-amendment-1-*.md`, `adr/ADR-069-addendum-1-*.md`, `adr/ADR-074-amendment-1-*.md`; `adr/ADR-INDEX.md`; `security/FOUNDER-ACTIONS.md` FA-056 |
| WD-46 | "I also issue Founder Action I-2 establishing the mandatory minimum 60% margin on GST-exclusive revenue, with the previously agreed configuration-floor and realised-economic-cost treatment." | Issues I-2 as drafted (clauses 1 to 4 and 6; see below). Releases gate G-05. Supersedes the 55 percent of FA-025 for new and renewed price configurations | `security/FOUNDER-ACTIONS.md` FA-056; `registers/procurement-ledger-entries.csv` |
| WD-47 | "Starter package approval remains blocked until compliant economics and adequate customer value are demonstrated." | Reconfirms CM-30 and WC229-R055; Starter and its 81-unit pool stay inactive | WC-229 contract P6.11 |
| WD-48 | "Counsel-dependent policy values must not block unrelated technical implementation." | Counsel-dependent operations stay disabled with no invented values; all other implementation proceeds | WC-230 and WC-231 Record Control |
| WD-49 | "Paid evaluation, external counsel expenditure, vendor procurement, live pricing, deployment, admission and activation remain separately gated." | Reconfirms gates G-10, G-14 to G-17, G-19 to G-22 | `registers/dependency-and-gate-register.csv` |
| WD-50 | Founder confirmation 2026-12-27: all applicable Thread Catalog buffers remain included in the conservative configuration floor, but are not realised economic expenses | Confirms the reading of FA-056 clause 2: no buffer excluded from the floor; buffers are never reported as realised cost | `security/FOUNDER-ACTIONS.md` FA-056 |
| WD-51 | Founder confirmation 2026-12-27: the FA-056 transition date is 27 December 2026 for new or renewed price configurations, preserving existing contractual and notice obligations | Confirms the derived date in clause 5; C-090 notice and acknowledgment for existing configurations unchanged | `security/FOUNDER-ACTIONS.md` FA-056 |
| WD-52 | Founder decision 2026-12-27: where a late settlement is absorbed by WAOOAW under the existing policy, restore the customer's held work-capacity units exactly once; record the full actual economic cost against WAOOAW; restored units do not override the period cost cap or authorise additional economic exposure; no blanket authority to restore units for normally delivered and chargeable work | Units held by an unresolved expired reservation come back once on its late settlement (or authorised write-off); actual cost stays in exposure; only reservations whose units were held at expiry can restore, never settled, chargeable work | ADR-066 Addendum 1 point 12; `meter/allowance_service.py` |
| WD-53 | Founder clarification 2026-12-28 (P1.4, WC229-R007): the customer-facing economics envelope reports the customer's contribution and contribution margin where known business figures support them; WAOOAW's internal employment margin is a different thing, stays separate and is never shown in the customer-facing envelope; the hire fee is inside the customer's marketing budget; unknown figures stay unknown; no return is promised. Implemented in ECONOMICS_ENVELOPE (contributionMarginPercent added) with a test that the schema has no WAOOAW or employment-margin field. | Founder instruction in session, 2026-12-28 |
| WD-54 | Founder instruction 2026-12-28: strict separation of WAOOAW commercial economics (hire revenue, delivery costs, internal capacity budget, the mandatory 60% margin; internal commercial control plane) from customer business economics (revenue, variable cost, contribution, contribution margin, marketing budget, outcomes; customer professional-intelligence plane). The hire fee is an expense for the customer and revenue for WAOOAW and does not make the models interchangeable. DMA optimises the customer's outcomes within its authorised capacity and never WAOOAW's profitability; WAOOAW's margin threshold is never applied to customer decisions. Implemented as architecture/reference/economics-planes.v1.json and tests/professional-runtime/test_wc229_economics_planes.py (disjoint terms, one crossing, no commercial term in customer payload schemas or modules, no imports across the planes in either direction, no 60 percent margin constant in customer code, envelope inputs are customer figures only). | Founder instruction in session, 2026-12-28 |

## How I-2 was recorded (exact reading, no new substance)

- Clause 1: the minimum margin is 60 percent of GST-exclusive revenue, superseding FA-025's 55 percent.
- Clause 2: the bundle cost floor is a configuration bound (Thread Catalog rates at declared hard ceilings, including catalogue cost buffers, no profit markup); it is never reported as realised cost or profit; realised economic costs are recorded separately. The placeholder "whether any catalogue buffer is excluded" is read as **no buffer excluded**, because the Founder confirmed "the previously agreed configuration-floor treatment", which includes the buffers.
- Clause 3: no override path; refunds, credit notes, lawful remedies and tax changes are recorded shortfalls, never compliance.
- Clause 4: coupons and promotions are tested against the floor at configuration; the free trial stays under C-088.
- Clause 5 (transition): the floor applies to price configurations **created or renewed after 2026-12-27**, the date of issue. Existing live configurations continue to renewal with 30 days' notice and recorded acknowledgment (C-090). The repository read-back found no DMA price; deployed prices are unread, so which deployed configurations are live is still to be verified at a Founder-authorised read-back. This date is the issue date, derived and not separately stated; the Founder may correct it.
- Clause 6: recorded in the Procurement Ledger on 2026-12-27 (repository record below). The runtime ledger and the Pricing Console data entry are made at a Founder-authorised deployment; no deployment is authorised, so the runtime entry is pending and the engine reads the value from platform configuration, with no margin literal in code (ADR-066 Addendum 1 point 6).

## Gates released and gates kept

| Gate | State |
|---|---|
| G-03 exact-text review of the ADR amendments | Satisfied by the independent reviews and the Founder's acceptance of the exact text |
| G-04 ADR acceptance (G-04-066, G-04-068, G-04-069, G-04-074) | Accepted 2026-12-27 |
| G-05 margin record and cost-floor treatment | Issued (FA-056); runtime entry pending deployment |
| G-06, G-07 Thread Catalog hold-only parameter and real threads | Still open (separate Founder Actions) |
| G-10 counsel; G-25 tax adviser | Still open; counsel-dependent operations stay disabled |
| G-11 measurement, G-12 package approval, G-14 to G-17, G-18 to G-22 | Still open |

## WD-55 to WD-58 (2026-12-28, Founder)

| Id | Decision |
|---|---|
| WD-55 | Autonomous reasoning is governed by pooled work capacity, standing-duty authority and existing financial ceilings. Technical safety ceilings (per lineage and per relationship rolling window) are not a commercial turn allowance; values by measured qualification. |
| WD-56 | Delegated autonomy is customer-controlled per employment relationship: captured at employment acceptance, pausable, revocable; mandatory safety, security and lifecycle processing unaffected. |
| WD-57 | WC230-S06: the free 24 hours is cumulative over the billing period for platform-caused suspension; overlap counted once. Counsel and credit-issuance gates unchanged. |
| WD-58 | ADR-074 Amendment 2 and ADR-066 Addendum 2 accepted with four corrections (Addendum 2 text, both ceilings, single consumption of trigger records with concurrency safety, revocation releases only confirmed unused capacity and exposure); implementation of the mechanism authorised within WC-229. |
