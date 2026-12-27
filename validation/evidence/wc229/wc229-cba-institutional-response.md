# WC-229 Chief Business Architect institutional response (Office 03, INST-003), revision 3 (final commercial reconciliation)

**Revision 3 (this pass):** the Chief Business Architect office is re-occupied after the Enterprise Architect response (`06eb64d8122ffcb429e3239300e7a69151d1022d`) and the Chief Solution Architect response (`8dfb2e2571a6af33544986bd87303690f5aff1e1`). It resolves EA conflicts M1 to M4 and M7, reconciles the commercial model with the CSA solution design, and sets the professional expertise and content-authoring requirements. **M5 is not resolved here** (Constitutional Analyst). The commercial direction is unchanged: the Professional Employment Offer, all 23 competencies, DMA-allocated pooled capacity, uncounted standing duties, entitlement protection, the Founder fee range and the 60 percent floor. Sections 18 to 24 are new; sections 3.3, 5, 6, 7, 8, 12, 15, 16 and 17 are amended in place; superseded text is marked.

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

*Offer:* "A marketing professional works for your business every day: it learns your goals, watches your results, tells you plainly what is working, and does the work that matters most for your goal, with your approval. You do not have to choose posts or tasks. Fee INR X a month including GST. It does not promise sales." *Capacity (amended, M1; the earlier wording "N units of work capacity" is **withdrawn**):* the owner is told capacity in operational language, derived by DMA from remaining capacity and its plan, for example "About eight posts with pictures' worth of work is left this month, after the reviews and replies I have planned; ask for anything specific and it comes first." Rules in section 18.1. *Reachability:* CBA-D15 wording as amended in section 21. *Not yet:* "Videos, voice and posting for you are coming; they are not included today."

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

Four classes: **DUTY** (uncounted, standing), **PWU** (pooled, DMA-allocated, **internal accounting only, never an owner-facing term**), **ENGAGEMENT** (campaign concurrency), **EXEC** (separately authorised execution, never a PWU). Costs are hard ceilings (planner calls at INR 5.40, image generation attempt INR 2.30, clip attempt INR 17.25, avatar minute attempt INR 14.38, all assumed) with **two automatic attempts** per costed step: the initial attempt and one controlled retry; a third attempt needs the owner's yes and is a new draw (ADR-066 section 4). Every call-count ceiling below is read as already inclusive of that retry; PIE verifies this per activity against the tool declarations. Weight = ceiling divided by INR 5.00, rounded up. Claims, rights and accessibility checks are inside every artifact's ceiling.

| Competency | Standing duty (ceiling) | Pooled work (PWU weight) | Execution (separately authorised) |
|---|---|---|---|
| S01 Diagnosis | Diagnosis refresh (3 calls) | Diagnostic report 9 | none |
| S02 Audience | none | Audience segments 5 | none |
| S03 Market and competitor | none | Competitor comparison 11 | none |
| S04 Strategy and economics | Goal and fit-check upkeep (1), economics envelope (3) | none | none |
| S05 Presence | none | Presence audit 7, repair pack 5 | Owner applies; no write |
| S06 Brand | none | Brand options 9 | none |
| S07 Content planning | Monthly plan for the actual window (8) | Calendar revision 5 | none |
| S08 Creative production | none | Post draft 5, image **4** (was 5; two automatic attempts, M4), screenplay 7; phase 2: print piece 7, reel 14; phase 3: voice 5, avatar minute 13 | none |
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

**What the oracle shows (assumed archetype priority vectors, Runner pool of 270 PWU, recomputed with image weight 4):** social-production share of planned work is 12.6 percent for high-consideration and B2B businesses (a manufacturer's plan is dominated by competitor comparison, enquiry triage and page work), 20.8 percent for membership, 20.9 percent for appointment services, 21.2 percent for the platform, 29.4 percent for retail and 33.3 percent for food and hospitality. (Revision 2 values 13.9, 18.7, 23.1, 18.7, 28.0, 32.7 are superseded.) The priority vectors are CBA assumptions DMA starts from and then corrects from observation; they are not rules. **Value honesty:** a Starter pool of 81 PWU, after the 20 percent reserve, buys at most about seven posts with pictures (9 PWU each) if DMA put everything into posting; the oracle plans two to three for appointment and food businesses because reviews, enquiries and presence work serve the goal better. Capacity statements to owners therefore never promise a posting frequency (section 18.1).

**Acceptance conditions (for EA, CSA and the implementer):** (a) for the manufacturer fixture the approved plan puts at most 20 percent of PWU into S08 and at least 40 percent into S03, S13, S14 combined; (b) for a fixture with exhausted capacity the plan allocates zero PWU to acquisition and says why (AC046); (c) plans differ across the six archetype fixtures; (d) corrected evidence produces a revised plan version; (e) an owner veto is respected in every later plan; (f) the 20 percent reserve and the 15 percent experiment cap hold; (g) each plan item cites its objective and evidence; (h) total PWU planned plus reserve never exceeds the pool.

## 7. CBA-D15 (CBA-R03): reachability, funded and honest

**Revised promise.** "Reach your professional any time for what matters: stop, pause, approve, reject, see status, urgent questions, and your plan." It is not a promise of unlimited extended conversation.

| Element | Decision |
|---|---|
| Essential communication | Stop, pause, resume, terminate, approve, reject, status, receipt of platform-composed notices: **deterministic paths needing no inference**, always available, never counted |
| Conversation envelope | 50, 90, 150 call-equivalents (assumed); at 80 percent DMA answers more briefly (a prompt-layer length limit, not a model downgrade) and prefers memory and stored evidence; the model tier is never lowered below what AD-022 permits for the prompt class (amended, M7; the earlier "lowest compliant model tier" is withdrawn) |
| **Continuity reserve** | A ring-fenced allowance **inside the standing-duty ceiling**, not borrowable by production: 15, 25, 40 call-equivalents (INR 81.00, 135.00, 216.00 assumed) for Starter, Runner, Winner. After the envelope is used, replies come from this reserve, concise but **still advice, not a canned responder**, at a tier AD-022 permits for the prompt class; any one-tier fallback (ADR-065 section 4) is stated in the result and in a plain disclosure line to the owner |
| Reserve exhausted | A platform-composed notice says plainly what is possible now, what waits for the next period, and that essential communication continues; the owner may ask for any specific job, which is served from the on-demand reserve if capacity remains |
| Quality floor | Continuity replies are blind-judged on helpfulness and grounding; a reply that only refuses or deflects fails (non-compensable, specification T20.3 extended) |
| Cost | Every continuity reply is a cost event in the margin ledger |

**Commercial requirement for EA and CSA:** the continuity reserve must exist as a distinct, enforced allowance at turn level with the behaviours above, without bypassing cost enforcement. **Acceptance:** production cannot consume the continuity reserve; exhausting production leaves essential communication unaffected; a continuity reply costs no more than its call ceiling; the quality floor is measured. The mechanism is theirs to design (section 13).

## 8. CBA-D16 (CBA-R04): top-up economics recalculated (revision 3: price-led, D7 prevails)

**Revision 3 supersedes the fixed INR 865 pack below (EA M2).** Founder decision D7 (ADR-066 section 8): a top-up is priced at **25 percent of the monthly hire** and its contents are **derived**. Rule and results in section 19. The recalculation table that follows is retained only as the record of the withdrawn fixed-pack arithmetic (the INR 750 pack stays withdrawn; the 50-PWU INR 865 pack is withdrawn too).

The reviewer's arithmetic is correct: at INR 750 the net is INR 635.59, the maximum cost at 60 percent margin is INR 254.24, the ceiling cost of 50 PWU is INR 250.00, and a 2 percent payment fee of INR 15.00 brings the margin to **58.31 percent**, below the floor. The INR 750 proposal is **withdrawn**.

Recalculation (50 PWU, payment fee 2 percent of the GST-inclusive price, whole-rupee price, margin of at least 60 percent):

| Basis | Minimum price | Margin at that price |
|---|---|---|
| Ceiling cost and payment fee only | **INR 784** | 60.01 percent |
| Plus 10 percent contingency for costs outside the model calls (storage, third-party, inspection overhead) | INR 863 | 60.04 percent |
| **Recommended (rounded to INR 5), provisional** | **INR 865** | 60.13 percent (net INR 733.05, cost INR 292.30) |

~~The recommended top-up is **INR 865 per 50 PWU** (INR 17.30 a unit).~~ **Superseded by section 19.** Calibrate again after the read-back replaces assumed rates with authorised rates and the contingency with measured non-model costs. WBE rejects any top-up whose derived contents would breach the floor (C-089).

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

Revision 3 adds three rows to this scenario set (model `overrun10pctAbsorbed`, `overrun30pctAbsorbed`, `combinedAdversePlusOverrun10`; section 22). The image-weight change does not alter any row above, because pools are cost-based.

## 12. Margin protection decisions retained

**CBA-D07 (basis).** Margin is tested on GST-exclusive taxable value `round_half_up(price x 100 / (100 + rate))` with the rate read from the package version. Configuration test (C-089): list-price taxable value before any coupon against the worst-case cost of the pool and duties at hard ceilings. Period record: taxable value net of coupon discount and credit notes issued for the period against all cost events. A GST rate change inside a period is absorbed and recorded because the GST-inclusive price cannot rise (C-090); the new rate applies at renewal with 30 days' notice. Invoicing (immutable invoices and credit notes, half-up per invoice, CGST and SGST split, IGST inter-state) is reused; service classification (ADR-022 records SAC 9984) is confirmed by the Founder's tax adviser (FD-17).

**CBA-D08.** The Founder cost-exception is withdrawn: only the Founder sets the minimum margin, globally (C-089). **CBA-D09.** Hard per-activity ceilings are enforced (maximum **automatic** attempts per costed step: two, the initial attempt and one controlled retry; post draft 4 calls, image **2** generate-and-inspect attempts (was 3), screenplay 6, experiment 12, reply draft 2, paid-media test design 8, reel 2 clip attempts plus 6 calls, avatar minute 2 attempts plus 6 calls, and every other activity at its ceiling in section 5); per-period cap floor(40 percent of net); forecast alert at 80 percent; refusal of a breaching step; a third attempt needs the owner's yes and is a new capacity draw and a new cost event. **CBA-D11.** A lawful credit is never delayed to protect margin; DMA stops new cost-bearing production on a pause or termination notice. **FD-18** (interpretation): C-089 compliance means the configuration-time worst-case floor plus runtime ceilings, with realised margin per hire reported truthfully; it does not mean no hire can realise less than 60 percent after a lawful credit or a tax change.

## 13. CBA-D20 (CBA-R08) and the commercial requirements for EA and CSA

**The fixed-quantity fallback is withdrawn.** If the existing package model cannot express pooled work capacity, the compatible WBE extension is **in implementation scope**. If EA and CSA conclude it cannot be done compatibly, that is an escalation to the Founder, not a default to fixed quantities.

**Commercial requirements and acceptance conditions (EA decides architecture, CSA designs the solution; their answers are not assumed):**

| ID | Commercial requirement | Acceptance condition | Owner |
|---|---|---|---|
| WBE-1 | A package component of kind POOLED carries a PWU count, an activity catalogue with weights and a hard ceiling per activity; weights derive from ceilings so cost per PWU never exceeds INR 5.00 | Package validation rejects a weight below ceiling divided by INR 5.00 and a pool whose full use at ceilings exceeds the sizing budget | EA-4, CSA-6 |
| WBE-2 | Consumption by reservation and settlement per activity through the existing hold and settle path, decrementing the pool; never negative; uncertain charges stay committed | Concurrent reservations cannot overdraw the pool or the cap; replay is idempotent | CSA-6 |
| WBE-3 | Configuration-time floor test on the worst case: pool units times INR 5.00 plus standing-duty ceilings plus fixed items, within 80 percent of floor(40 percent of net) | A package failing the test cannot be authorised (C-089) | EA-4 |
| WBE-4 | PWU top-up priced at 25 percent of the monthly hire with derived contents (D7, section 19), passing the same floor with payment fee and contingency; unused units expire; restored units return | A derived pack that would breach the floor is rejected; contents are recorded on the purchase | CSA-6 |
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
| FD-16 | Sizing rule, credit calibration and top-up rule | Keep 80 percent sizing; credits INR 23, 22, 21 per owed PWU; **top-up at 25 percent of the monthly hire with derived contents (D7; section 19)**, replacing the INR 865 pack; recalibrate after read-back |
| FD-18 | Meaning of the 60 percent floor | Configuration-time worst case plus runtime ceilings; shortfalls reported, never called compliance |
| FD-19 | C-038 against D2 | Record that D2 satisfies C-038, or switch termination to pro-rata credit |
| FD-17 | Tax classification and rate-change handling | Tax adviser confirms; rate change at renewal with notice |
| FD-20 (new) | Reachability promise wording and continuity reserve size | Accept the narrowed promise of section 7; reserve 15, 25, 40 call-equivalents |
| CFD-5 (was FD-21 in revision 2; renamed because ADR-068 FD-21 is retention) | Delegated reallocation bounds (25 percent) and the 20 percent reserve | Accept section 6 |
| FD-3, FD-4, FD-5, FD-6, FD-14, FD-15 | As before | As in the first response |
| FD-11 | Remedy for owed entitlement | Superseded by section 10; no exception |

## 16. Exact specification and contract amendments (integration by PIE)

| Where | Amendment |
|---|---|
| Spec T16.1 | Replace the table with section 3.2 (Professional Employment Offer); PWU is internal accounting and is never shown to the owner (section 18.1); replace "creative units" with PWU in internal text only |
| Spec T16.2 | Replace the activity model with the model file (duties, ceilings, weights, pools 81, 270, 678, allocations, workload costing, survival sizing) |
| Spec T16.3 steps 4 and 5 | Replace with section 10 (remedy by work state; no cost-exception) |
| Spec T15 margin basis | Replace with CBA-D07 and the margin ledger of section 10 |
| Spec T14 failed payment and suspension rows | Replace with section 14 |
| Spec T6 inventory | Add the PWU class and weight per capability from section 5 |
| Spec T20.3 | NC-5 becomes "cost above the cap, a silent entitlement reduction, or a realised shortfall reported as compliance"; add NC-11 "a continuity reply that only refuses or deflects" |
| Spec T13 and T20.2 Depth F | Pilot claim limited per CBA-D12 |
| Spec T16.4 | Add "no fixed-quantity fallback; WBE extension is implementation scope" |
| Contract R050 | Append: the package is the Professional Employment Offer; capacity is DMA-allocated PWU; conversation is never a customer counter; no fixed-quantity fallback |
| Contract FD list | Replace FD-11 with a reference to section 10; add FD-16 to FD-20, CFD-5 and CFD-1 to CFD-8 (section 24) |
| Decision package CBA-1 to CBA-6 | Answered by this response (section references) |
| Finding register | Append CBA-R01 to CBA-R08 (`registers/cba-r-disposition.csv`); original F01 to F40 and R2-01 to R2-08 preserved |

## 17. Residual dependencies (exact)

**Enterprise Architect:** EA-1 (ownership of the capacity-plan and collection mechanisms, PR-1); EA-4 (placement of POOLED allowances, ring-fenced duty and continuity allowances, worst-case floor test, relation to CE spend ceiling: WBE-1, WBE-3, WBE-6, WBE-7, PR-2); the architecture decision on whether the package model extension is compatible (WBE-7).
**Chief Solution Architect:** CSA-2 (transition, retry and idempotency tables for PR-1, PR-3, BP-1, work-state recording); CSA-6 (reservation, settlement and uncertain-charge flow for pooled consumption: WBE-2, WBE-4, WBE-5); CSA-7 (readiness, essential-communication and continuity mechanisms, PWU extension design).
**Founder:** FD-4 read-back (replaces every assumed unit cost); FD-12, FD-16 to FD-20, CFD-1 to CFD-8 (section 24).
**Evidence still missing:** authorised rates and measured costs; Thread Catalog entries; owner-level contribution and capacity data for fit; the package engine's actual ability to express POOLED components (EA and CSA to establish).

## 18. Revision 3: EA conflicts M1, M2, M3, M4 and M7 (dispositions)

| # | EA determination | CBA decision (revision 3) | Where | Acceptance |
|---|---|---|---|---|
| M1 | PWU is internal; the owner sees operational language (C-051, ADR-066 section 6) | **Accepted.** PWU stays in the model, the ledger and the specification as internal accounting only. Owner-facing capacity statements are produced by DMA from remaining capacity and the approved plan (section 18.1). The revision-2 sentence "N units of work capacity" is withdrawn from every owner surface | sections 3.3, 5, 18.1 | CT-V01, CT-V02: no owner string contains "PWU", "work units", "capacity units" or "credits"; legitimate uses of the word "unit" are not flagged |
| M2 | D7 prevails: price is 25 percent of the monthly hire; contents are derived | **Accepted.** Fixed INR 865 per 50 PWU withdrawn. Rule and results in section 19 | sections 8, 19 | WBE rejects a derived pack that would breach 60 percent; contents recorded on the purchase |
| M3 | Granted allowance is the lesser of the D6 allowance and the margin-capacity bound | **Accepted with a level split** (section 20): D6 operates on activity ceilings and call-equivalent allowances; the pool is the margin-capacity bound; a measured value can only lower a weight; a cut of a customer-facing allowance applies to new package versions only (C-090) | section 20 | estimate id recorded on each component; assumed until the read-back |
| M4 | Two automatic attempts; a third needs the owner's yes and is a new draw | **Accepted and recomputed.** Only the image ceiling changes: 2,310 to 1,540 paise, weight 5 to 4. Reel and avatar were already two attempts. Pools are cost-based (INR 5.00 per PWU) and are unchanged: 81, 270, 678 | sections 5, 12, 18.4 | model `automaticAttempts = 2`; configuration test of INV-04 |
| M7 | Continuity may use only tiers AD-022 permits; fallback stated; "briefer" is a prompt-layer limit | **Accepted.** Section 21 | sections 7, 21 | CT-K02, CT-K04 |
| M5 | Constitutional conflict (C-038 against D2) | **Not resolved here** (Constitutional Analyst). Lifecycle policy stays unratified | section 14 FD-19 | none |
| M6 | 60 percent not recorded (C-089) | Carried as a Founder Action (section 24, CFD-6) | section 24 | none |

### 18.1 Owner-facing capacity language (M1)
Rules: (1) DMA produces a plain statement from remaining PWU and the approved plan, in the owner's work vocabulary (posts with pictures, review replies, enquiry batches, page changes, reports), always with "about" and never with a count of units, credits, tokens or allowance; (2) it is given at the monthly plan approval, at each weekly check-in, when 50, 80 and 95 percent of capacity is used, and before any work is declined for capacity; (3) it never promises a posting frequency or an outcome, because the plan, not the pool, decides what is bought (section 6 value honesty); (4) a refusal for capacity says what is possible now, what waits for the next period and that essential communication continues; (5) a top-up offer names its price in rupees and its content as roughly the same amount of work as N more posts with pictures (derived from the plan), never as units; (6) the sentences are model-drafted from structured facts, checked by the vocabulary linter, and fall back to a platform-composed line when the model is unavailable. Example from the model: Starter, appointment services, planned work 64 PWU after a 16 PWU reserve: "About two posts with pictures, a presence check, a few reply batches and review responses are planned this month; about a fifth of my capacity is kept free for what you ask."

### 18.4 Recomputed ceilings and weights (M4)
| Activity | Before | After | Note |
|---|---|---|---|
| Image (two attempts, each INR 2.30 generate plus INR 5.40 inspect call) | 3 attempts, 2,310 paise, weight 5 | **2 attempts, 1,540 paise, weight 4** | a post with a picture now weighs 9 PWU (was 10) |
| Reel | 2 clip attempts plus 6 calls, weight 14 | unchanged | already two |
| Avatar minute | 2 attempts plus 6 calls, weight 13 | unchanged | already two |
| All call-count activities | N calls | unchanged | read as inclusive of the one controlled retry; **PIE verifies per activity** against the tool declarations; any activity whose declared retry exceeds one is recomputed by the same rule |
Effects (model, `automaticAttempts = 2`): pools, standing-duty ceilings, credit per owed PWU, survival sizing and every base and combined stress margin are unchanged (cost-based, INR 5.00 per PWU); the oracle's planned worst-case cost moves by between about minus 5 and plus 5 percent across the archetype and tier cells (the plans re-buy because images are cheaper), and social share changes are in section 6.

## 19. Revision 3: D7 top-up contents (M2)

**Rule.** Price = 25 percent of the monthly hire, GST-inclusive. Contents = the largest whole PWU count for which margin on the pack's GST-exclusive revenue is at least 60 percent after the 2 percent payment fee and a 10 percent contingency on ceiling cost. Contents are derived **at purchase** from the then-current authorised ceilings, shown to the owner in plain language before payment (section 18.1) and recorded on the purchase; they are never a stored table. A top-up never funds ad spend and none is sold while a pilot runs without a customer price (ADR-066 section 8). Unused units expire at the period end. A top-up raises that hire's period cost cap by 40 percent of **its own** GST-exclusive revenue, so it never consumes the base package's margin.

| Package (monthly hire) | Top-up price | Contents | INR per PWU | Margin on the pack | Cap increase |
|---|---|---|---|---|---|
| Starter (INR 5,000) | **INR 1,250** | **72 PWU** | 17.36 | 60.26 percent | INR 423.72 |
| Runner (INR 10,000) | **INR 2,500** | **144 PWU** | 17.36 | 60.26 percent | INR 847.45 |
| Winner (INR 20,000) | **INR 5,000** | **289 PWU** | 17.30 | 60.13 percent | INR 1,694.91 |
Intermediate fees follow the same rule (INR 7,500 gives INR 1,875 and 108 PWU; INR 12,500 gives INR 3,125 and 181 PWU; INR 15,000 gives INR 3,750 and 217 PWU; INR 17,500 gives INR 4,375 and 253 PWU). All figures are assumed-cost results, provisional until the read-back. The withdrawn INR 750 and INR 865 packs are not offered.

**Finding the model exposes (for the Founder, section 24, CFD-1).** A top-up buys PWU at about INR 17.3 each, while the base package's implicit price is about INR 23 per PWU (the credit calibration), because a top-up carries no standing duties, continuity or campaigns. A Starter owner buying three top-ups pays INR 8,750 for 297 PWU against a Runner's 270 PWU at INR 10,000, which weakens the package ladder (the Runner still adds campaigns, review depth and larger duty envelopes). Margin is protected either way, so this is a value-ladder issue, not a margin issue. **Recommendation:** at most two top-ups per hire per period (a commercial term, so Founder-reserved), reviewed after the read-back.

## 20. Revision 3: D6 against margin capacity (M3)

**Derivation.** ADR-066 section 9 (D6) sets an allowance as the reverse-journey estimate plus 50 percent, proposed from measured cost and approved by the Founder; WBE-3 sets the margin-capacity bound. The two apply at different levels and the grant is the lesser at each:

| Level | D6 side | Margin-capacity side | Granted |
|---|---|---|---|
| Activity ceiling (and so weight) | 1.5 times the measured estimate | assumed hard ceiling | the lesser; weight = ceiling divided by INR 5.00, rounded up |
| Pool of PWU | not applicable (a pool is a package entitlement, not a journey) | worst-case floor test, 80 percent of the cap (section 3.2) | the margin-capacity bound |
| Call-equivalent allowances (conversation, continuity, duties) | 1.5 times the measured estimate per turn type | assumed ceiling | the lesser, for **new package versions only** |

**Measurement basis.** Append-only per-reservation cost events (reservation, thread, units, paise) at settle, including failed and uncertain attempts of the same journey. Estimate = mean actual journey cost per activity per package version. Minimum sample 30 settled activities per activity and version; below it the assumed ceiling stays and the pool stays provisional. The estimate id is recorded on the component (value `ASSUMED-CBA-REV3` until a measured id replaces it).

**Illustration only, not adopted.** If measured cost equalled the model's 45 percent expected-use assumption, ceilings would fall to 67.5 percent and weights would fall (image 4 to 3, post draft 5 to 3, review reply draft 3 to 2, campaign plan 11 to 8, experiment 13 to 9, booking flow 7 to 5). A lower weight gives the **same customer more work for the same pool** and lowers cost per PWU; it can never cut an existing customer's capacity, which would be a price change (C-090). Pool coverage of assumed monthly demand (pool divided by demand) is in the model (`d6Basis.poolCoverageOfAssumedDemand`): Starter 1.16 for appointment services but 0.43 for high-consideration businesses, which is why the launch table puts those on Runner.

## 21. Revision 3: continuity and essential communication (M7)

| Layer | Promise | Mechanism and cost | Quality and disclosure |
|---|---|---|---|
| Essential communication | Stop, pause, resume, terminate, approve, reject, status and platform notices always work | Deterministic paths, no inference, no allowance, cost zero (INV-09; CT-K01) | Wording is platform-composed and tested; never counted |
| Funded intelligent continuity | Urgent questions and short advice after the conversation envelope is used | `continuity_turn` allowance, ring-fenced from production (INV-08), 15, 25, 40 call-equivalents; BP selects it at dispatch (CSA refinement of EA-D07) | Tier never below what AD-022 permits for the prompt class (INV-10); briefer answers are an L6 prompt limit; any one-tier fallback is stated in the result and in a plain line such as "For this reply I used a simpler setting, so it may be less detailed" |
| Platform notice | After the reserve is used | Platform-composed, no inference | States what is possible now, what waits, that essential communication continues, and that a specific job can be requested from the on-demand reserve |
**Quality.** Continuity replies meet the same absolute thresholds as other work (R2-06: usefulness, judgement, grounding and governance each at least 1 of 2; CT-K04); a reply that only refuses or deflects is a non-compensable failure.
**Promise wording (amended).** "Reach your professional any time for what matters: stop, pause, approve, reject, see status and raise something urgent. Longer conversation is part of your monthly allowance, and if it runs out I will say so and keep the essentials working."
**Cost sensitivity (model, `continuityCosts`).** The ceilings use the assumed planner call. If the tier AD-022 permits costs more, the extra cost of the conversation envelope plus continuity reserve is: at 1.5 times, 4.14, 3.66 and 3.03 margin points (Starter, Runner, Winner); the worst-case floor holds up to a factor of 1.97, 2.09 and 2.32. **Commercial requirement:** the configuration-time floor test prices the envelope and continuity at the **AD-022 minimum-tier rate per prompt class** from the Thread Catalog, not at the assumed call; a package that fails cannot be authorised.

## 22. Revision 3: reconciliation with the CSA solution design

| CSA item | Commercial resolution |
|---|---|
| Weighted multi-unit reserve and settle | Customer consumption of an activity equals its weight and never exceeds the hold; PWU is the customer-capacity ledger |
| Separate allowances | Standing-duty, conversation (`professional_reasoning_turn`) and continuity ceilings are the section 3.2 duty figures; conversation is a call-equivalent promise, so PIE derives the turn count from calls per turn and the owner is never promised a turn count |
| Append-only restoration | Restoration returns PWU, never cost. Mapping: FAILED restores the full weight; PARTIAL restores the unattempted share; REJECTED_DEFECT restores after the defect is confirmed; OWED_DEFERRAL holds owed capacity for next-period deferral or credit (section 10). The attempt cost stays recorded as `FAILED_ATTEMPT_COST` |
| Per-reservation cost events | The margin ledger sums thread cost events (actual), never PWU times INR 5.00 |
| Per-period ceilings | Cap = floor(40 percent of net); a top-up adds 40 percent of its own net; exposure = settled actual plus open reserved ceilings; a refusal for the cap with capacity left is an UNATTEMPTED state with the section 10 remedy |
| Uncertain charge | The PWU stays held while the outcome is unknown; delivered means consumed, not delivered means restored; the customer is never charged twice |
| Late settlement | Absorbed by WAOOAW, counted once, cause `LATE_SETTLEMENT`; no customer charge and no second consumption |
| Clamping versus real cost | Consumption is clamped at the hold to protect the customer; the full actual cost is recorded with cause `OVERRUN_ABSORBED`, the allocation is fenced and an operator alert fires. Clamping never hides cost: model rows `overrun10pctAbsorbed` and `overrun30pctAbsorbed` give base margins of 67.52 and 66.57 (Starter), 67.20 and 65.61 (Runner), 67.00 and 65.00 (Winner) percent, and the combined adverse case plus a 10 percent overrun gives 10.23, 8.93 and 8.49 percent (all SHORTFALL_RECORDED). A repeated overrun produces a ceiling recalibration or re-sizing proposal with 30 days' notice, never a silent clamp. Alert threshold: provisional, a configuration value |
| Thread Catalog price proxy (CSA FR-D) | **Recommended entry:** INR 5.00 per PWU, flagged hold-only. It prices the estimate and the hold so the estimate does not return `PRICE_UNKNOWN`; it is **never a charge and never a cost**. Settle releases the reserved ceiling and adds the actual cost events, so no reservation is counted twice (model `costAccounting`: a 4-PWU image holds INR 20.00, settles at INR 7.70 actual, and the period exposure is the actual plus the open ceilings of other reservations only). Founder Action under C-091 |
| Delegated reallocation (conflict) | The CSA design (section 4) and state specification (section 3) say 20 percent; the CBA decision, the EA bound and the Founder-facing record say **25 percent**, with the 20 percent being the on-demand reserve. **25 percent stands**; PIE corrects the CSA text and test CT-P02 (25 percent applied and notified, 30 percent needs approval) |
| FD numbering | The CBA "FD-21 delegated reallocation" collides with ADR-068 FD-21 (retention). It is renamed CFD-5 (section 24); ADR-068 FD-21 keeps its number |

## 23. Revision 3: professional expertise and content-authoring requirements

**Principle.** An L4 prompt is a method for a skill; it is not expertise and it is not proof of competence. Of the 41 historical skills all have an L4 layer, 6 have an expertise entry (all DRAFT_NOT_REVIEWED), 3 default to the beauty-artist domain pack. Competence is established only by the WC-228 gates (A12, A3, B8, C7 and expertise review) and the WC-229 qualification; nothing here claims it.

**Ownership.** The Business Architect specifies the content requirements and approves per vertical with a named domain expert (skill-packet-engineering scope); domain experts author and review; the Founder approves each vertical and the domain expert sources; PIE builds the loader, digest binding and tests; EA and CSA author no content.

**Three tiers (register `registers/cba-expertise-authoring-register.csv`, 41 rows).**
| Tier | What | Count and rule |
|---|---|---|
| Shared expertise packs | Craft shared by several skills and competencies | Seven: SH-STRATEGY (S01 to S04, S10, S22), SH-CREATIVE (S06 to S09), SH-PRESENCE (S05, S12, S13), SH-MEASURE (S11, S15, S19 to S21), SH-CONVERSATION (S14, S23), SH-RETENTION (S16 to S18), SH-COMPLIANCE-IN (India marketing and platform rules: ASCI and consumer-protection claims, DPDP consent, telecom and WhatsApp rules, GST wording, platform policies). Every skill that produces an external effect loads SH-COMPLIANCE-IN |
| Skill-specific entries | Method a shared pack cannot carry | 13 required now (regulated, external-effect or high-judgement skills: AGENCY_OPERATIONS, BOOKING_PAYMENT_AND_CATALOGUE, CRISIS_COMMUNICATIONS, MULTI_LOCATION_OPERATIONS, REVENUE_ATTRIBUTION, ADVANCED_CREATIVE_OPTIMIZATION, GENERATIVE_ENGINE_OPTIMISATION, SCREENPLAY_AND_NARRATION, VISUAL_AND_VIDEO_CONTENT, EMAIL_MARKETING, LEAD_MANAGEMENT, REPUTATION_AND_RESPONSE, WHATSAPP_BUSINESS_ENGAGEMENT); the 6 existing entries need owner review (CUSTOMER_PROFILING, LISTINGS_AND_CITATIONS, WEBSITE_DEVELOPMENT, PAID_MEDIA_MANAGEMENT, ACCOUNT_SETUP_AND_HEALTH, LOCAL_LEAD_SOURCES); the other 22 are shared-only **until gold cases show the shared pack and L4 fail**, so no entry is authored merely to have one |
| Industry packs | Domain facts (seasons, price ranges, regulation, vocabulary, channels) per business type | Six archetype packs (appointment services, membership and education, retail and craft, food and hospitality, high-consideration and B2B, platform) with a business-type appendix for each of the 20 wave-1 businesses. A domain-neutral default pack replaces the beauty-artist default for COMPETITIVE_INTELLIGENCE, PRESENCE_BUILDER and PRESENCE_REPAIR. First pack in depth: appointment services (pilot archetype, CBA-D12) |

**Acceptance conditions (for PIE integration).**
| ID | Condition |
|---|---|
| EX-1 | Every pack and entry states, per domain value, its source, date and freshness, or the value is stated as "unknown"; a pack with unknown core values is a SKELETON and is not ready (skill-packet-engineering checklist) |
| EX-2 | A named domain expert review is recorded with a digest-bound status; DRAFT_NOT_REVIEWED content is consulted only where the declaration lists that status (WC228-R049) and never gates a skill |
| EX-3 | Each shared pack is exercised by at least two skills' gold cases; each skill-specific entry has its own gold cases |
| EX-4 | Every skill has gold conversations and a rubric result against a plain-prompt baseline; a packet that adds nothing over the baseline is reported as such, not counted as competence |
| EX-5 | Deterministic checks pass: schema, forbidden claims, invented facts, regulated-claim and rights checks |
| EX-6 | No owner-facing string leaks internal accounting vocabulary (CT-V01) |
| EX-7 | No expertise text names a model or provider (INV-19) |
| EX-8 | The three beauty-default skills resolve a domain-neutral or business-type pack before they run for any other business type; the existing beauty resolution is unchanged |
| EX-9 | Industry coverage is claimed only for a business type whose pack has passed EX-1 to EX-5; other business types are declared unsupported in plain words |
| EX-10 | Qualification claims wait for WC-228 A12, A3, B8, C7 and expertise review |
**Sequencing.** Shared packs SH-COMPLIANCE-IN, SH-CREATIVE, SH-STRATEGY first (they are loaded by the phase-1 work), the appointment-services archetype pack and its appendices next, then the 13 skill-specific entries in order of external effect. Effort and domain-expert sourcing are not estimated here; PIE sizes the build and the Founder decides the sourcing.

## 24. Revision 3: consolidated Founder-reserved commercial recommendations

| Id | Decision required (Founder only: pricing, terms, spend, legal) | Recommendation | Alternative and consequence | Exact decision |
|---|---|---|---|---|
| CFD-1 | Top-up rule and a limit per period | D7 at 25 percent of the monthly hire (INR 1,250, 2,500, 5,000; 72, 144, 289 PWU, provisional) and at most two per hire per period | No limit: the package ladder weakens (section 19); a lower price rate would breach D7 | Yes or no to the rule and the limit |
| CFD-2 | Activity-level D6 with a pool bound by margin capacity (M3) | Accept section 20, including "a measured value only lowers a weight; no cut for existing customers" | Cutting pools on measurement is a price change under C-090 and needs 30 days' notice | Yes or no |
| CFD-3 | Thread Catalog entry for pooled capacity | INR 5.00 per PWU, hold-only, never a charge (C-091) | Leave it unpriced: every estimate returns `PRICE_UNKNOWN` | Authorise or refuse the entry |
| CFD-4 | Overrun policy | Customer consumption clamped; overrun absorbed, recorded and alerted; repeated overrun triggers a re-sizing proposal; alert threshold a configuration value | Pass the overrun to the customer: a price rise inside a period, barred by C-090 | Accept or amend |
| CFD-5 | Delegated reallocation 25 percent, reserve 20 percent, experiment cap 15 percent (was CBA FD-21) | Accept as declaration parameters | Other bounds change plan autonomy, not margin | Accept or amend |
| CFD-6 | Record the 60 percent minimum margin (C-089, M6) | Founder Action recording 60 percent against the 55 percent ledger record | Without it the floor is a decision, not an enforced configuration | Record, yes or no |
| CFD-7 | Content programme for expertise (section 23) | Authorise the Business Architect to specify, the Founder to approve sourcing, domain-neutral default first, appointment services first | Skeleton packs ship: the offer promises competence the content cannot show | Authorise and name the sourcing route |
| CFD-8 | Continuity floor test at the AD-022 minimum tier | Accept the requirement of section 21 | Test at the assumed call: understates cost up to 4 margin points at 1.5 times | Accept or amend |
Carried unchanged: FD-12 (packages), FD-16 (credits, sizing), FD-17 (tax), FD-18 (floor reading), FD-19 (C-038 against D2, **M5 not resolved here**), FD-20 (reachability wording, now section 21), FD-3 to FD-6, FD-14, FD-15.

## 25. Revision 3: exact amendments for PIE integration

| Where | Amendment |
|---|---|
| Spec T16.1, T16.2, contract R050 | Replace owner-facing "units" wording with section 18.1; PWU internal only; replace the fixed top-up by section 19; image weight 4 and `automaticAttempts = 2` |
| Spec T16.3 | Add the clamp, overrun and period-exposure rules of section 22; add D6 level split (section 20) |
| Spec T16.4 | Add the continuity floor test at the AD-022 minimum tier (section 21) |
| Spec T12 and T13 | Reference expertise acceptance EX-1 to EX-10 and the register `cba-expertise-authoring-register.csv` |
| CSA design section 4, state spec section 3, test CT-P02 | Delegated reallocation 25 percent (not 20) |
| CSA design section 3.5 | Top-up per section 19 (derived at purchase, cap increase by 40 percent of its own net) |
| Billing profile amendment (after Founder authorisation) | Add D7 top-up rule, activity-level D6, hold-only proxy, overrun policy, continuity floor test |
| `registers/cba-r-disposition.csv` | CBA-R01, R02, R03, R04, R06 and R07 rows updated (revision 3 note) |
| Contract and ledger | The contract digest in `WC-229-requirements.yaml` is **unchanged in this commit**; PIE integrates these amendments, then recomputes the digest and regenerates registers |

## 26. Revision 3: residual dependencies and verification limits

- **Enterprise Architect:** none new; M1 to M4 and M7 are architecture already decided; the EA proposed ADR amendments remain unratified.
- **Chief Solution Architect:** correct the 20 percent text (section 22); confirm that the weight-4 image and the two-attempt ladder are what `estimate` enforces (`SECOND_RETRY`, `LADDER_NOT_SATISFIED`, still unimplemented per the CSA evidence).
- **PIE:** verify per activity that call-count ceilings already include at most one controlled retry; derive the conversation turn count from calls per turn.
- **Founder:** CFD-1 to CFD-8 above; FD-4 read-back remains the gate that replaces every assumed cost.
- **Constitutional Analyst:** M5.
- **Limits:** every cost remains an assumed upper bound; the model is deterministic and ran in Docker with no spend; no `src/` was read by this office; the expertise classification is by rule from the committed CSA register, not a competence assessment; top-up values change with the read-back.

No implementation, expenditure, pricing change, package activation, deployment, publication, admission or activation is authorised by this response.
