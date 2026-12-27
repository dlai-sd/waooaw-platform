# WC-229 Chief Business Architect institutional response (Office 03, INST-003), revision 2

**Office occupied:** Chief Business Architect, at the Founder's request, for WC-229 Revision 2 (commit `f94320a4a02d4ef71f29f9a5431be0147faf861d`). This revision answers the independent CBA review `tests/WC-229-CBA-independent-review-CBA-R01-R08.md` of commit `1f5781f095b276c34fcff134df7e7f434e715745`.
**Mandate used:** Decision Space = Business Capability Map, Architectural Drivers, Design Principles, and the agent billing profiles and bundle definitions that carry INST-003 authority (C-088). Inputs read: claims C-037, C-038, C-043, C-048, C-056, C-088, C-089, C-090, C-091; the committed decision package; the two independent reviews; the contract and specification as evidence. I did not read `src/` or `simulation/`; engineering facts are the Platform IT Expert's cited evidence.
**Status:** office decisions and **commercial requirements**. Not Founder approval. **Package quantities, top-up prices and credit calibrations are provisional** until the authorised read-back (FD-4) and Founder approval. Nothing is applied, priced, activated or deployed. **EA and CSA answers are not simulated:** where feasibility or solution design belongs to them, this response states the commercial requirement and the acceptance condition they must meet (section 13).
**Model of record:** `registers/cba-commercial-model.json` from `scripts/professional_evaluation/wc229_cba_model.py` (deterministic, no spend; `--check` and `--check-doc` verify the model and this document agree). Every unit cost is an **assumed upper bound**, not a price.

## What changed in this revision

| Change | Finding |
|---|---|
| Creative units become **Professional Work Units (PWU)**; all 23 competencies are mapped to standing duties, pooled work, specialist engagements or separately authorised execution, with hard ceilings and weights | CBA-R01 |
| **DMA allocates** the pool against the customer's business objectives; the customer approves objectives, constraints and external effects, never individual units | CBA-R02 |
| The reachability promise is narrowed and funded by a ring-fenced **continuity reserve**; essential communication needs no inference | CBA-R03 |
| Top-up recalculated with payment fee and contingency: INR 750 withdrawn, **INR 865 per 50 PWU recommended** (provisional) | CBA-R04 |
| Fit-check becomes a multi-factor assessment; launch recommendations are **generated from the model** and the narrative now agrees with it | CBA-R05 |
| Remedies depend on the **state of the work**, not on WAOOAW's margin | CBA-R06 |
| **Combined** stress scenarios added; the 36 percent case is one of nine | CBA-R07 |
| The fixed-quantity fallback is **withdrawn**; WBE extension requirements and acceptance conditions are stated | CBA-R08 |

## 1. Preserved Founder decisions (not reopened)

Hire fee INR 5,000 to 20,000 inclusive of GST, inside the customer's marketing expenditure; no assumed ad spend; minimum 60 percent margin on GST-exclusive revenue; optimise across skills within purchased entitlements and authority. C-089 and C-090 bind this response: the minimum margin is Founder-set globally and no office may lower it; a price may not rise inside a period. No remedy below raises a price or relies on a margin exception.

## 2. Does the offer employ a professional? (R2-01, R2-02)

**Employment test** (C-037 outcome primacy, C-048 non-exploitation, GENESIS employment model). A package represents employment only if it meets all eight: E1 owns a business outcome against a baseline; E2 works unprompted; E3 reports contribution, cost and learning; E4 learns and changes its work; E5 exercises judgement including advising against spending; E6 is reachable like a colleague; E7 deliverables are means, outcomes the product; E8 is honest about limits. The committed quantity schedule (turn counts, post and image counts) failed E1, E6 and E7 and is withdrawn as a customer promise.

**CBA-D01 (revised).** Conversation turns are not a customer entitlement. Conversation is part of the standing duties, bounded by an **internal conversation envelope** (50, 90, 150 planner-call equivalents for Starter, Runner, Winner, assumed) that no customer surface shows as a counter. What happens at the envelope's end is CBA-D15.

## 3. The Professional Employment Offer (CBA-1; target, not applied)

### 3.1 Structure

| Layer | What the customer gets | Counted? | Cost treatment |
|---|---|---|---|
| **A. Standing duties** | Goal-led diagnosis and a written goal with baseline; fit-check at hire; monthly plan for the actual employment window; economics envelope; daily watch of connected sources; weekly check-ins within proactive cadence (default maximum three owner contacts a week); monthly review with contribution and cost; quarterly review after three completed periods; learning from owner corrections and independent outcomes; receipt reconciliation; campaign monitoring; honest advice including "do not spend on this"; reachability (CBA-D15) | **No** | Internal envelope at **hard ceilings** (section 3.2) |
| **B. Professional work capacity** | Specialist work across all 23 competencies, **allocated by DMA** against the objective (CBA-D14); one counter in **Professional Work Units (PWU)** | **Yes, one counter** | 1 PWU = INR 5.00 of **hard-ceiling** cost; each activity weighs ceiling cost divided by INR 5.00, rounded up, so any mix stays inside the cost envelope by construction |
| **C. Specialist engagements** | Concurrent campaigns: Starter 1, Runner 2, Winner 3 (monitoring is a duty; planning and closing digests are PWU work) | Campaign count only | Inside A and B |
| **D. Execution rights** | Approved items delivered ready to use, and executed where the channel is connected, the executor enabled and the Founder has lifted the sandbox | **No**, a capability state | Provider charges are Thread Catalog items (C-091), outside the pool |

### 3.2 Packages (recommended; provisional)

| | Starter | Runner | Winner |
|---|---|---|---|
| Fee, GST-inclusive | INR 5,000 | INR 10,000 | INR 20,000 |
| Net (GST-exclusive) | INR 4,237.29 | INR 8,474.58 | INR 16,949.15 |
| Cost cap, floor(40 percent of net) | INR 1,694.91 | INR 3,389.83 | INR 6,779.66 |
| Sizing budget (80 percent of cap; the rest is the rate-shock reserve) | INR 1,355.92 | INR 2,711.86 | INR 5,423.72 |
| Fixed (infrastructure INR 150, payment fee 2 percent, assumed) | INR 250.00 | INR 350.00 | INR 550.00 |
| Standing-duty ceilings: duties, conversation, continuity reserve, watch reads, WhatsApp windows | INR 253.80, 270.00, 81.00, 72.00, 21.00 = **INR 697.80** | INR 275.40, 486.00, 135.00, 72.00, 42.00 = **INR 1,010.40** | INR 297.00, 810.00, 216.00, 72.00, 84.00 = **INR 1,479.00** |
| **Professional work capacity** | **81 PWU** | **270 PWU** | **678 PWU** (623 after phase 3: Winner carries a INR 275 voice plan share) |
| On-demand reserve inside the pool (CBA-D14) | 16 PWU | 54 PWU | 135 PWU |
| Concurrent campaigns | 1 | 2 | 3 |
| Credit per owed PWU, GST-inclusive (CBA-D18) | INR 23 | INR 22 | INR 21 |
| Unit costs may rise by this factor on a full pool before the cap is breached | 1.31 | 1.29 | 1.28 |
| Unused PWU | expire at period end (no rollover; a rollover would stack unfunded ceilings) | same | same |

**CBA-D03 (sizing rule).** Promised capacity is sized so that full use at hard per-unit ceilings, with the continuity reserve and the conversation envelope fully used, stays inside 80 percent of the cap. Average use is far lower (the model assumes 45 percent), so expected margin is above 82 percent. **FD-16** may choose a different rule (section 10).

**CBA-D04 (launch set).** Launch Starter and Runner. **Hold Winner until phase 2 capabilities exist**: in phase 1 a Winner differs from a Runner only by capacity, campaigns and review depth, which does not honestly justify twice the price. Multi-location and agency businesses are Winner-class; until it opens they are offered Runner for one priority location, said plainly. Names stay (names vary by agent).

**CBA-D06.** The 2026-07-30 bundle study is superseded as the DMA commercial basis; the illustrative INR 2,000 Starter stays a draft, not for sale.

### 3.3 Customer promise language (no provider names, no outcome promises)

*Offer:* "A marketing professional works for your business every day: it learns your goals, watches your results, tells you plainly what is working, and does the work that matters most for your goal, with your approval. You do not have to choose posts or tasks. Fee INR X a month including GST. It does not promise sales." *Capacity:* "Each month your professional has N units of work capacity; it plans how to use them for your goal and shows you why. Ask for anything specific and it comes first." *Reachability:* CBA-D15 wording. *Not yet:* "Videos, voice and posting for you are coming; they are not included today."

## 4. CBA-2: promises against capability (phase-gated)

| Promise | Phase 1 | Decision |
|---|---|---|
| Duties, text and image work, all pooled work of phase 1, reviews | Supported or buildable in WC-229 slices | Sold only when the story passes in Demo and the Founder activates |
| "Published for you" | Sandbox allow-list only | Not sold until the Founder lifts the sandbox; sell "ready to post, posted where enabled" |
| Reels, print files | No vendor or unverified | Not sold; PWU weights stay in the model for phase 2 |
| Voice, avatar | No vendor; avatar needs written likeness consent | Not sold until phase 3 |
| Paid-media execution | `AD_BOOST` unavailable, dormant | Test design is PWU work; ad spend is the owner's wallet; the minimum wallets in the billing profile apply only on opt-in and are not part of the fee |
| WhatsApp and email sending | Executors dormant | Drafts and platform-composed notices only |

## 5. CBA-D13 (CBA-R01): the work-capacity model for all 23 competencies

Four classes: **DUTY** (uncounted, standing), **PWU** (pooled, DMA-allocated), **ENGAGEMENT** (campaign concurrency), **EXEC** (separately authorised execution, never a PWU). Costs are hard ceilings (planner calls at INR 5.40, image generation attempt INR 2.30, clip attempt INR 17.25, avatar minute attempt INR 14.38, all assumed). Weight = ceiling divided by INR 5.00, rounded up. Claims, rights and accessibility checks are inside every artifact's ceiling.

| Competency | Standing duty (ceiling) | Pooled work (PWU weight) | Execution (separately authorised) |
|---|---|---|---|
| S01 Diagnosis | Diagnosis refresh (3 calls) | Diagnostic report 9 | none |
| S02 Audience | none | Audience segments 5 | none |
| S03 Market and competitor | none | Competitor comparison 11 | none |
| S04 Strategy and economics | Goal and fit-check upkeep (1), economics envelope (3) | none | none |
| S05 Presence | none | Presence audit 7, repair pack 5 | Owner applies; no write |
| S06 Brand | none | Brand options 9 | none |
| S07 Content planning | Monthly plan for the actual window (8) | Calendar revision 5 | none |
| S08 Creative production | none | Post draft 5, image 5, screenplay 7; phase 2: print piece 7, reel 14; phase 3: voice 5, avatar minute 13 | none |
| S09 Publishing | Receipt reconciliation (2) | none | Publish approved items (sandbox until lifted) |
| S10 Campaign | Campaign monitoring (4 per active campaign) | Campaign plan 11, closing digest 6 | none |
| S11 Paid media | none | Test design 9 | Boost or ad execution (owner's wallet, dormant) |
| S12 Search and discoverability | none | Local search content 7, AI-answer content 5 | none |
| S13 Website | none | Site audit and change package 11, page copy 7 | Owner or editor applies |
| S14 Lead management | none | Reply draft 3, enquiry triage batch 5 | Send approved reply (flag) |
| S15 Conversion | none | Diagnosis 9, change proposal 5 | none |
| S16 Customer lifecycle | none | Sequence 7, email draft 5, WhatsApp template set 5 | Send approved message (flag, live consent) |
| S17 Reputation | none | Review reply draft 3, crisis holding statement 5, review-request draft 3 | Post approved reply (flag) |
| S18 Referral and partnership | none | Referral plan 7, ask draft 3 | none |
| S19 Measurement | Daily watch (2 calls plus source reads) | Measurement report 7 | none |
| S20 Experiments | none | Experiment 13 | Authorised exact variants |
| S21 Performance improvement | Weekly check-ins (12), monthly review (6), quarterly share (2), lessons (4) | Deep performance review 9 | none |
| S22 Offer and pricing | none | Offer structure 7 | none |
| S23 Booking and commerce | none | Booking flow 7 | Slot hold and payment request (flag, merchant account) |

All 23 are covered (model check `uncovered = []`). The model file holds every activity, ceiling and weight.

## 6. CBA-D14 (CBA-R02): DMA allocates the capacity

The customer is not a marketing manager. **Policy.** Each period DMA proposes a **Monthly Capacity Plan** (a versioned plan node, owner-approved as a whole): the activities it intends to spend capacity on, each tied to the business objective, the evidence for it, its PWU cost and its expected contribution, in plain words. The owner approves **objectives, constraints and every external effect**; the owner does not allocate units.

| Rule | Content |
|---|---|
| Reserve | 20 percent of the pool is held for owner requests and reactive work; a specific owner request is served first from it |
| Allocation | Reference oracle: repeatedly buy the affordable activity with the highest marginal value per PWU (priority weight divided by units already bought plus one, divided by weight) until nothing affordable remains; production reasoning may differ but must be explained against the same objective, evidence and constraints |
| Delegated reallocation | DMA may move up to 25 percent of planned PWU between competencies without asking and tells the owner at the next check-in; more than that, or any external effect, needs approval |
| Experiments | At most 15 percent of the pool |
| Owner authority | The owner can pin, forbid or reprioritise any activity; a veto is binding |
| Availability | No allocation to an activity whose capability, executor, consent or channel is unavailable (phase gate) |
| Protection | Reallocation never reduces total purchased capacity; unused capacity expires; a plan change leaves a decision trace |

**What the oracle shows (assumed archetype priority vectors, Runner pool of 270 PWU):** social-production share of planned work is 13.9 percent for high-consideration and B2B businesses (a manufacturer's plan is dominated by competitor comparison, enquiry triage and page work), 18.7 percent for membership and for the platform, 23.1 percent for appointment services, 28.0 percent for retail and 32.7 percent for food and hospitality. The priority vectors are CBA assumptions DMA starts from and then corrects from observation; they are not rules.

**Acceptance conditions (for EA, CSA and the implementer):** (a) for the manufacturer fixture the approved plan puts at most 20 percent of PWU into S08 and at least 40 percent into S03, S13, S14 combined; (b) for a fixture with exhausted capacity the plan allocates zero PWU to acquisition and says why (AC046); (c) plans differ across the six archetype fixtures; (d) corrected evidence produces a revised plan version; (e) an owner veto is respected in every later plan; (f) the 20 percent reserve and the 15 percent experiment cap hold; (g) each plan item cites its objective and evidence; (h) total PWU planned plus reserve never exceeds the pool.

## 7. CBA-D15 (CBA-R03): reachability, funded and honest

**Revised promise.** "Reach your professional any time for what matters: stop, pause, approve, reject, see status, urgent questions, and your plan." It is not a promise of unlimited extended conversation.

| Element | Decision |
|---|---|
| Essential communication | Stop, pause, resume, terminate, approve, reject, status, receipt of platform-composed notices: **deterministic paths needing no inference**, always available, never counted |
| Conversation envelope | 50, 90, 150 call-equivalents (assumed); at 80 percent DMA answers more briefly, prefers memory and stored evidence and the lowest compliant model tier |
| **Continuity reserve** | A ring-fenced allowance **inside the standing-duty ceiling**, not borrowable by production: 15, 25, 40 call-equivalents (INR 81.00, 135.00, 216.00 assumed) for Starter, Runner, Winner. After the envelope is used, replies come from this reserve, concise but **still advice, not a canned responder** |
| Reserve exhausted | A platform-composed notice says plainly what is possible now, what waits for the next period, and that essential communication continues; the owner may ask for any specific job, which is served from the on-demand reserve if capacity remains |
| Quality floor | Continuity replies are blind-judged on helpfulness and grounding; a reply that only refuses or deflects fails (non-compensable, specification T20.3 extended) |
| Cost | Every continuity reply is a cost event in the margin ledger |

**Commercial requirement for EA and CSA:** the continuity reserve must exist as a distinct, enforced allowance at turn level with the behaviours above, without bypassing cost enforcement. **Acceptance:** production cannot consume the continuity reserve; exhausting production leaves essential communication unaffected; a continuity reply costs no more than its call ceiling; the quality floor is measured. The mechanism is theirs to design (section 13).

## 8. CBA-D16 (CBA-R04): top-up economics recalculated

The reviewer's arithmetic is correct: at INR 750 the net is INR 635.59, the maximum cost at 60 percent margin is INR 254.24, the ceiling cost of 50 PWU is INR 250.00, and a 2 percent payment fee of INR 15.00 brings the margin to **58.31 percent**, below the floor. The INR 750 proposal is **withdrawn**.

Recalculation (50 PWU, payment fee 2 percent of the GST-inclusive price, whole-rupee price, margin of at least 60 percent):

| Basis | Minimum price | Margin at that price |
|---|---|---|
| Ceiling cost and payment fee only | **INR 784** | 60.01 percent |
| Plus 10 percent contingency for costs outside the model calls (storage, third-party, inspection overhead) | INR 863 | 60.04 percent |
| **Recommended (rounded to INR 5), provisional** | **INR 865** | 60.13 percent (net INR 733.05, cost INR 292.30) |

The recommended top-up is **INR 865 per 50 PWU** (INR 17.30 a unit). Calibrate again after the read-back replaces assumed rates with authorised rates and the contingency with measured non-model costs. WBE rejects any top-up below the computed minimum (C-089).

## 9. CBA-D17 (CBA-R05): commercial fit and the launch recommendation

**Fit assessment (DMA computes at induction; it advises and never refuses a hire, C-048).** Factors: break-even outcomes per period at each package fee; capacity headroom; baseline outcomes; sales cycle; seasonality; fee as a share of the owner's monthly marketing budget; addressable demand known or not; connected channels. Flags: `CAPACITY_FIRST`, `VOLUME_NEEDED` (over 30 outcomes), `UPLIFT_REQUIRED_HIGH`, `LONG_CYCLE_REPORTING`, `OFF_PEAK_WINDOW`, `AFFORDABILITY_RISK`, `CONNECT_CHANNELS`, `DEMAND_UNKNOWN`. Band: STRONG (no flags), CONDITIONAL, WEAK (three or more flags, or affordability with volume). A low break-even is therefore not enough: a photographer with no free dates needs one extra booking and is **CONDITIONAL (capacity first)**; a restaurant with spare capacity needing 36 covers at INR 5,000 is **CONDITIONAL (volume needed)**, not excluded. Model examples: restaurant with 40 percent spare capacity at INR 5,000: 36 outcomes, CONDITIONAL, `VOLUME_NEEDED`; photographer with no available dates at INR 5,000: 1 outcome, CONDITIONAL, `CAPACITY_FIRST`; sweets shop at INR 5,000: 50 outcomes, CONDITIONAL, `VOLUME_NEEDED`.

**Reconciliation.** The earlier narrative took the research fee assumption as the package; the model took a different rule. Both are replaced by one generated rule: **Starter when the archetype's assumed monthly work demand fits the Starter pool; otherwise Runner when the break-even at INR 10,000 is 30 outcomes or fewer; otherwise Starter with narrowed scope and the volume stated plainly.** Winner is not offered at launch. The table below is generated by the model; the response is checked against it (`--check-doc`). Break-even figures use research contribution assumptions, not owner data; demand per archetype is a CBA assumption (AP 70, MB 110, RP 160, FH 100, HC 190, PL 140 PWU).

| Business | Archetype | Break-even at INR 5,000 | At INR 10,000 | Launch package | Economics class |
|---|---|---|---|---|---|
| B01 Salon | AP | 7 | 13 | Starter | GREEN |
| B02 Dental | AP | 3 | 6 | Starter | GREEN |
| B03 Restaurant | FH | 36 | 72 | Starter | RED |
| B04 Manufacturer | HC | 1 | 1 | Runner | GREEN |
| B05 Online retailer | RP | 17 | 34 | Starter | AMBER |
| B06 WAOOAW | PL | 3 | 6 | Runner | GREEN |
| B07 Coaching | MB | 2 | 3 | Runner | GREEN |
| B08 Yoga | MB | 5 | 9 | Runner | GREEN |
| B09 Photographer | AP | 1 | 2 | Starter | GREEN |
| B10 Sweets | FH | 50 | 100 | Starter | RED |
| B11 Boutique | RP | 9 | 17 | Runner | AMBER |
| B12 Furniture | HC | 1 | 1 | Runner | GREEN |
| B13 Appliance repair | AP | 15 | 29 | Starter | AMBER |
| B14 Pest control | AP | 5 | 9 | Starter | GREEN |
| B15 Jewellery | RP | 2 | 3 | Runner | GREEN |
| B16 Bicycle | RP | 6 | 12 | Runner | AMBER |
| B17 Purifier | HC | 4 | 7 | Runner | GREEN |
| B18 Craft | RP | 20 | 40 | Starter | AMBER |
| B19 Real estate | HC | 1 | 1 | Runner | GREEN |
| B20 Fitness chain | MB | 4 | 7 | Runner | GREEN |

Result: 13 GREEN, 5 AMBER, 2 RED (B03, B10); 11 Runner, 9 Starter. WAOOAW itself is Runner (not Winner) and the restaurant is Starter (not Runner), as the model computes.

## 10. CBA-D18 (CBA-R06): remedies by work state, independent of margin

The customer remedy is fixed by what happened to the work and **never depends on whether WAOOAW can preserve its margin**; any margin effect is recorded, never hidden.

| Work state | Remedy | Customer charge |
|---|---|---|
| Unattempted (withheld by the cap or by policy) | Owed PWU: deferral if next-period forecast headroom covers it, otherwise credit; the owner chooses within five days, default credit | none |
| Failed through platform or provider fault | PWU **restored** to the pool and re-attempt allowed inside the hard ceiling | none; attempt cost absorbed and recorded as `FAILED_ATTEMPT_COST` |
| Partial | Completed part delivered; PWU restored in proportion to the unattempted share, rounded in the owner's favour | none |
| Rejected for defect (wrong fact, unsupported claim, wrong text, wrong format) | PWU restored and the work corrected | none |
| Rejected for preference | One revision inside the ceiling; a further revision consumes the PWU again | PWU consumption |
| Delivered | none | PWU consumed |

**Credit calibration (provisional, FD-16).** Credit per owed PWU is the fee share allocated to the pool divided by pool units: Starter INR 23, Runner INR 22, Winner INR 21 GST-inclusive (pool cost share of 36.7, 57.2 and 69.6 percent of ceiling cost; assumed). It is a customer-fairness number, not a margin-neutral one. **Margin effect:** a credit lowers revenue while an unattempted unit avoids at most INR 5.00 of cost, so each credit consumes margin slack. The model shows the design can absorb every pool unit credited as unattempted on Starter (81 of 81) and Runner (270 of 270) and 641 of 678 on Winner while staying at or above 60 percent; beyond that the period is recorded `SHORTFALL_RECORDED` with cause `OWED_UNIT_CREDIT`. A failed attempt that is restored costs WAOOAW the attempt and no revenue, recorded as `FAILED_ATTEMPT_COST`.

**Margin ledger (unchanged from the first response).** Each period records taxable value net of credits, every cost event once, realised margin, status COMPLIANT or SHORTFALL_RECORDED and a cause code (`CREDIT_NOTE_AFTER_COST`, `PROVIDER_RATE_RISE`, `TAX_RATE_CHANGE`, `SERVICE_FAILURE`, `FAILED_ATTEMPT_COST`, `OWED_UNIT_CREDIT`, `SUSPENSION_CREDIT`, `OTHER`). A shortfall is never reported as compliance; a repeated cause produces a renewal-time repricing or re-sizing proposal with 30 days' notice (C-090).

## 11. CBA-D19 (CBA-R07): combined financial stress

Model results for the three tiers at full pool, continuity reserve and conversation envelope fully used (cost enforcement refuses spend beyond the cap unless stated). Payment fee, retries and carried owed units are included; a credit note does not refund the payment fee.

| Scenario | Starter | Runner | Winner |
|---|---|---|---|
| Base (full pool at hard ceilings) | 68.00 | 68.00 | 68.00 |
| Provider rates 1.25 times | 61.48 | 61.03 | 60.81 |
| Rates 1.25 times and GST 28 percent | **58.21** | **57.73** | **57.49** |
| Rates 1.25 times and 10 percent carried owed units delivered extra | 60.28 | 60.00 | 60.00 |
| 50 percent credit after full cost incurred | 36.00 | 36.00 | 36.00 |
| Payment costs 1 percent higher | 66.82 | 66.82 | 66.82 |
| **Combined adverse**: rates 1.25, GST 28, 10 percent carried, 50 percent credit, payment 1 percent higher | 11.27 | 10.66 | 10.66 |
| Combined adverse at provider rates 1.5 times, cost enforcement on | 10.66 | 10.66 | 10.66 |
| Combined adverse at provider rates 1.5 times, **no enforcement** | -3.40 | -7.40 | -9.68 |
| 100 percent credit | no revenue | no revenue | no revenue |

Realised margin percent on GST-exclusive revenue; values below 60 are recorded as SHORTFALL_RECORDED. **Reading.** No scenario set can establish a universal worst case: a customer's lawful credit or a tax change can push one period's realised margin below 60 percent whatever WAOOAW does. What the design controls is **cost exposure**: hard ceilings, the cap, the 20 percent reserve. Enforcement visibly limits the damage: at the same combined conditions with rates 1.5 times, enforcement holds cost at the cap (margin 10.66 percent) while the unenforced cost runs to margins of -3.40, -7.40 and -9.68 percent. **Survival sizing:** to keep 60 percent under rates 1.25, GST 28 and 10 percent carried together, the pool would have to shrink to 64 PWU (Starter, minus 21.0 percent), 219 (Runner, minus 18.9 percent) and 560 (Winner, minus 17.4 percent). **Recommendation (FD-16):** keep 80 percent sizing and treat the compound tax-and-rate shock as a recorded shortfall handled at renewal, because a GST change is legislated and notified and package versions change at renewal; if the Founder prefers the survival sizes, the packages shrink by about a fifth.

## 12. Margin protection decisions retained

**CBA-D07 (basis).** Margin is tested on GST-exclusive taxable value `round_half_up(price x 100 / (100 + rate))` with the rate read from the package version. Configuration test (C-089): list-price taxable value before any coupon against the worst-case cost of the pool and duties at hard ceilings. Period record: taxable value net of coupon discount and credit notes issued for the period against all cost events. A GST rate change inside a period is absorbed and recorded because the GST-inclusive price cannot rise (C-090); the new rate applies at renewal with 30 days' notice. Invoicing (immutable invoices and credit notes, half-up per invoice, CGST and SGST split, IGST inter-state) is reused; service classification (ADR-022 records SAC 9984) is confirmed by the Founder's tax adviser (FD-17).

**CBA-D08.** The Founder cost-exception is withdrawn: only the Founder sets the minimum margin, globally (C-089). **CBA-D09.** Hard per-activity ceilings are enforced (maximum attempts: post draft 4 calls, image 3 generate-and-inspect attempts, screenplay 6, experiment 12, reply draft 2, paid-media test design 8, reel 2 clip attempts plus 6 calls, avatar minute 2 attempts plus 6 calls, and every other activity at its ceiling in section 5); per-period cap floor(40 percent of net); forecast alert at 80 percent; refusal of a breaching step; a retry is a new cost event against the same ceiling. **CBA-D11.** A lawful credit is never delayed to protect margin; DMA stops new cost-bearing production on a pause or termination notice. **FD-18** (interpretation): C-089 compliance means the configuration-time worst-case floor plus runtime ceilings, with realised margin per hire reported truthfully; it does not mean no hire can realise less than 60 percent after a lawful credit or a tax change.

## 13. CBA-D20 (CBA-R08) and the commercial requirements for EA and CSA

**The fixed-quantity fallback is withdrawn.** If the existing package model cannot express pooled work capacity, the compatible WBE extension is **in implementation scope**. If EA and CSA conclude it cannot be done compatibly, that is an escalation to the Founder, not a default to fixed quantities.

**Commercial requirements and acceptance conditions (EA decides architecture, CSA designs the solution; their answers are not assumed):**

| ID | Commercial requirement | Acceptance condition | Owner |
|---|---|---|---|
| WBE-1 | A package component of kind POOLED carries a PWU count, an activity catalogue with weights and a hard ceiling per activity; weights derive from ceilings so cost per PWU never exceeds INR 5.00 | Package validation rejects a weight below ceiling divided by INR 5.00 and a pool whose full use at ceilings exceeds the sizing budget | EA-4, CSA-6 |
| WBE-2 | Consumption by reservation and settlement per activity through the existing hold and settle path, decrementing the pool; never negative; uncertain charges stay committed | Concurrent reservations cannot overdraw the pool or the cap; replay is idempotent | CSA-6 |
| WBE-3 | Configuration-time floor test on the worst case: pool units times INR 5.00 plus standing-duty ceilings plus fixed items, within 80 percent of floor(40 percent of net) | A package failing the test cannot be authorised (C-089) | EA-4 |
| WBE-4 | PWU top-up as a priced pack passing the same floor with payment fee and contingency; unused units expire; restored units return | A top-up below the computed minimum is rejected | CSA-6 |
| WBE-5 | Per-hire per-period ledger of PWU by activity and competency, cost events counted once, margin ledger statuses with cause codes | A shortfall is never COMPLIANT; each cost event appears once | CSA-6 |
| WBE-6 | Ring-fenced standing-duty and continuity allowances that production cannot borrow, enforced at turn level | Production cannot consume the continuity reserve; exhausting production leaves essential communication unaffected | EA-4, CSA-7 |
| WBE-7 | Compatible extension of the package model is implementation scope; no silent fallback | EA and CSA record the extension design or escalate to the Founder | EA-4, CSA-7 |
| PR-1 | DMA's Monthly Capacity Plan and delegated reallocation per section 6, with decision trace | Acceptance conditions (a) to (h) of section 6 | EA-1, CSA-2 |
| PR-2 | Continuity mode behaviours per section 7 | Acceptance in section 7 | EA-4, CSA-2 |
| PR-3 | Work-state remedies per section 10 with the state recorded per activity | Each state produces the stated remedy and margin-ledger cause | CSA-2 |
| BP-1 | Fit assessment at induction per section 9 as a platform decision trace; advice never blocks a hire | Examples in section 9 reproduce; advice is recorded | CSA-2 |

## 14. Lifecycle, billing profile and records (retained, updated to PWU)

**Lifecycle (CBA-D05 and CBA-5).** Trial cost is acquisition cost outside the per-hire margin test, inside the Founder-set trial budget. Hire: standing duties begin at once; the pool is available from the first day inside the cap. Renewal: price locked for the period; a changed package version needs 30 days' notice and acknowledgment (C-090). **Failed payment:** during grace DMA stays reachable, watches, and continues publishing already-approved items, but starts no new cost-bearing production; grace length is the billing policy's. **Pause:** up to 30 days, credit on next invoice. **Suspension by the platform:** no charge beyond 24 hours, credited by the same path, cause `SUSPENSION_CREDIT`. **Upgrade:** immediate, prorated; downgrade from the next period; unused PWU expire. **Termination:** existing rule; closing digest; export of every deliverable and the owner's memory; no new cost-bearing production after notice; retention per FD-13. **Constitutional tension (FD-19):** C-038 (strict pro-rata billing from termination, no minimum period, penalty or forfeiture) against the established decision D2 and the lapse of unspent credit. D2 is not reopened; the Founder and the Constitutional Analyst record that D2 satisfies C-038, or termination moves to a pro-rata credit, which the margin ledger already handles.

**Billing profile amendment (after Founder authorisation).** Add to `dma-billing-profile.md`: offer structure (duties, PWU pool, campaigns, execution states); the activity catalogue with ceilings and weights (section 5); sizing rule (CBA-D03); margin basis (CBA-D07); remedy by work state (CBA-D18); continuity reserve (CBA-D15); top-up (CBA-D16); opt-in wallet rule; supersession of the 2026-07-30 rations and prices. **Thread Catalog (C-091):** verify, and request Founder Action for any missing entry among inspection and judge calls, observation reads, media storage, payment fee, and in phases 2 and 3 clip, avatar minute and voice plan share (I did not read the catalogue). **Formal records (proposals, not entered):** Procurement Ledger entry for the 60 percent minimum with the FD-18 reading; Pricing Console versions per approved package (fee, `gstRatePercent`, components STANDING_DUTIES and WORK_CAPACITY, pool, weights, top-up, evidence id) after the read-back; PROJECT_STATE decision rows for the fee range, fee inside marketing expenditure, no assumed ads, optimise across skills, launch set, remedy by work state and withdrawal of the cost-exception.

**Pilot scope (CBA-D12, R2-08).** One pilot in one archetype over two completed periods shows bounded commercial feasibility for that archetype only; a general claim needs three archetypes. Recommended first archetype: appointment services. The pilot owner is FD-15. Marketing claims stay outcome-free (C-037, C-048).

## 15. Founder-reserved decisions (updated)

| ID | Decision | Recommendation |
|---|---|---|
| FD-12 | Approve the package set and fees (provisional: 81, 270, 678 PWU; INR 5,000, 10,000, 20,000) | Starter and Runner at launch; Winner held to phase 2; approve only after the read-back |
| FD-16 | Sizing rule, credit calibration and top-up price | Keep 80 percent sizing; credits INR 23, 22, 21 per owed PWU; top-up INR 865 per 50 PWU; recalibrate after read-back |
| FD-18 | Meaning of the 60 percent floor | Configuration-time worst case plus runtime ceilings; shortfalls reported, never called compliance |
| FD-19 | C-038 against D2 | Record that D2 satisfies C-038, or switch termination to pro-rata credit |
| FD-17 | Tax classification and rate-change handling | Tax adviser confirms; rate change at renewal with notice |
| FD-20 (new) | Reachability promise wording and continuity reserve size | Accept the narrowed promise of section 7; reserve 15, 25, 40 call-equivalents |
| FD-21 (new) | Delegated reallocation bounds (25 percent) and the 20 percent reserve | Accept section 6 |
| FD-3, FD-4, FD-5, FD-6, FD-14, FD-15 | As before | As in the first response |
| FD-11 | Remedy for owed entitlement | Superseded by section 10; no exception |

## 16. Exact specification and contract amendments (integration by PIE)

| Where | Amendment |
|---|---|
| Spec T16.1 | Replace the table with section 3.2 (Professional Employment Offer) and rename creative units PWU everywhere |
| Spec T16.2 | Replace the activity model with the model file (duties, ceilings, weights, pools 81, 270, 678, allocations, workload costing, survival sizing) |
| Spec T16.3 steps 4 and 5 | Replace with section 10 (remedy by work state; no cost-exception) |
| Spec T15 margin basis | Replace with CBA-D07 and the margin ledger of section 10 |
| Spec T14 failed payment and suspension rows | Replace with section 14 |
| Spec T6 inventory | Add the PWU class and weight per capability from section 5 |
| Spec T20.3 | NC-5 becomes "cost above the cap, a silent entitlement reduction, or a realised shortfall reported as compliance"; add NC-11 "a continuity reply that only refuses or deflects" |
| Spec T13 and T20.2 Depth F | Pilot claim limited per CBA-D12 |
| Spec T16.4 | Add "no fixed-quantity fallback; WBE extension is implementation scope" |
| Contract R050 | Append: the package is the Professional Employment Offer; capacity is DMA-allocated PWU; conversation is never a customer counter; no fixed-quantity fallback |
| Contract FD list | Replace FD-11 with a reference to section 10; add FD-16 to FD-21 |
| Decision package CBA-1 to CBA-6 | Answered by this response (section references) |
| Finding register | Append CBA-R01 to CBA-R08 (`registers/cba-r-disposition.csv`); original F01 to F40 and R2-01 to R2-08 preserved |

## 17. Residual dependencies (exact)

**Enterprise Architect:** EA-1 (ownership of the capacity-plan and collection mechanisms, PR-1); EA-4 (placement of POOLED allowances, ring-fenced duty and continuity allowances, worst-case floor test, relation to CE spend ceiling: WBE-1, WBE-3, WBE-6, WBE-7, PR-2); the architecture decision on whether the package model extension is compatible (WBE-7).
**Chief Solution Architect:** CSA-2 (transition, retry and idempotency tables for PR-1, PR-3, BP-1, work-state recording); CSA-6 (reservation, settlement and uncertain-charge flow for pooled consumption: WBE-2, WBE-4, WBE-5); CSA-7 (readiness, essential-communication and continuity mechanisms, PWU extension design).
**Founder:** FD-4 read-back (replaces every assumed unit cost); FD-12, FD-16, FD-17 to FD-21 above.
**Evidence still missing:** authorised rates and measured costs; Thread Catalog entries; owner-level contribution and capacity data for fit; the package engine's actual ability to express POOLED components (EA and CSA to establish).

No implementation, expenditure, package activation or deployment is authorised by this response.
