# DMA Mesh: Business Architect Batch 2 (Scores, Customer Rules, Units, Vendors, Candidate Skills, Margin)

**Model recommendation:** a strong reasoning model is worth using here (many linked business rules, cost arithmetic and source comparison); a cheaper model is enough only to re-run the section 10 arithmetic.

| Field | Value |
|---|---|
| Office | Chief Business Architect (Office 03), one focused session at the Founder's request, 2026-12-10 |
| Branch | `ib/211/dma-skill-packs-batch-2` (no commit, no push, no branch change) |
| Status | **ADVISORY, FOR THE FOUNDER-IN-ROLE.** Documentation only. Nothing in any pack, skill data, cost model, Thread Catalog, register, counsel brief or ROADMAP was edited. The Chief Solution Architect applies the pack changes in section 11; the Founder serves the strategy files |
| Authority used | Business questions (value, score definitions, thresholds, plan placement, price structure, business rules) are **DECIDED** here, as launch defaults the Founder-in-role confirms (section 12). Counsel matters and the Founder's own acts (engaging counsel, spending, signing providers, opening accounts) are only **formulated with a recommendation** |
| Office-card note | The office standard (`standards/business-architect.md`) says the office does not select technologies or design components. Requests 5 and 6 ask for a commercial comparison. I give the **business side** (price structure, data location, who is merchant, who bears risk) and name a recommended option; the **technology choice stays with the Enterprise Architect and the Founder-in-role** |
| Sources | Repository files named in each section; web sources read **2026-12-10**. Marks: **VERIFIED** (vendor or regulator page read in full or in an official excerpt), **SECONDARY** (third-party page or search excerpt), **UNVERIFIED** (not found, or my inference). Section 13 lists them |
| Exchange rate | USD/INR **92.4109** (FBIL reference, 2026-12-09, SECONDARY), taken from the earlier session record [dma-mesh-ba-image-vendor-2026-12-10.md](dma-mesh-ba-image-vendor-2026-12-10.md). The Thread Catalog baseline of 87.00 is stale |
| Cost arithmetic | Hand arithmetic from `strategy/dma-brainstorm/cost-model.js` inputs and the plan depths in `skills-data.js`. **No code was run.** The simulation's P50 should sit within about 1 percent of the nominal means used here (my inference from mean-corrected spreads); cross-check in the Founder's Docker run before any use |
| No invented money | Every rupee figure below is a cost-model input, a cited vendor price converted at the stated rate, or arithmetic on those. Anything else reads "Pricing Console, Founder values" |

## 0. Answers In One Table

| # | Request | Outcome | Needs |
|---|---|---|---|
| 1 | Scores and thresholds | **DECIDED** (launch defaults) | Founder-in-role confirms; Enterprise Architect maps fields |
| 2 | Customer-message rules | **DECIDED** (launch defaults; interim stricter set in force) | Founder-in-role confirms; counsel (CQ-BA-8, 11) |
| 3 | Review-asking policy | **DECIDED** (identical ask to all; no gating, no incentive) | Counsel (CQ-BA-13) |
| 4 | Thread Catalog units | **RECOMMENDED** structure; values only where sourced | **NEEDS FOUNDER** (C-091 registration) |
| 5 | Email provider for E2 | **RECOMMENDED**: Azure Communication Services Email first, Amazon SES Mumbai as fallback | **NEEDS FOUNDER** (provider, account) and counsel |
| 6 | Merchant model for E4 and P8 | **RECOMMENDED**: the owner's own Razorpay account, reached through Razorpay's Technology Partner OAuth | **NEEDS COUNSEL**, **NEEDS FOUNDER** (Razorpay written answers) |
| 7 | Candidate skills | **DECIDED**: 7 ACCEPT WITH CONDITIONS, 1 HOLD (LDS); P7 and 8 recommendations given | Founder-in-role confirms acceptance |
| 8 | Print sizes, "simple" marking | **DECIDED** (presets as data; the plan marks "simple") | Platform Architect (print export route) |
| 9 | Counsel questions | **NEEDS COUNSEL**: CQ-BA-1 to CQ-BA-20 formulated | Founder-in-role merges into the brief |
| 10 | Margin check | Floor **not met** at either candidate price set in any plan, except Winner at the spec price once media is metered | **NEEDS FOUNDER** (FD-16 keeps the floor and no price) |

## 1. Score And Threshold Definitions (Request 1)

Common rules for every score here: it is computed by the platform or by code from stored items, never by the model (the pattern of the maturity score in `employment.py`, pack wave 1 section on skill 1); a score shows its **coverage** (the share of its inputs that could be observed) and reads "not enough information" instead of guessing; a DMA-derived score never reconciles a prediction on its own (GL-R004, wave 1 G1b-6). Every value below is a **launch default** (label LD), to be tuned from pilot data, not a market benchmark (no benchmark source exists, BL 13.4, G1-7).

### 1.1 Profile completeness and claims-checked share (skill 0; wave 1 G0-2, G0-5)

| Item | Decision |
|---|---|
| Completeness definition | **Confirmed mandatory fields ÷ mandatory fields.** "Mandatory" is the set marked mandatory in `induction-requirements.v1.json` (the Enterprise Architect owns the list and reconciles the 6, 13 and 17 field lists of G0-2); optional fields never lower the score. A field counts as **confirmed** only when the owner confirmed it (`CONFIRMED`) or it is `OBSERVED` with an evidence reference and not disputed. `OWNER_SAID` counts as **half** until confirmed (LD) |
| Readiness gate G1 | Met only at **100 percent of mandatory fields confirmed** (package design gate G1: "profile complete: all skills"); below that the result is `NOT_READY` with the plain reason (SK-0-R014) |
| Claims-checked share | **Checkable owner claims that now carry an evidence verdict (supported or contradicted) ÷ checkable owner claims.** A claim is *checkable* if a buildable source can observe it (posting rhythm, rating, hours, site contact path); the rest are listed as "not checkable" and excluded from the denominator, never counted as checked. Computed by the platform from `PROFILE_LABEL` provenance and `evidenceRefs` (pack wave 1 line 172: completeness is counted from item states) |
| Inputs | `PROFILE_LABEL` items, evidence references, owner confirmations |
| Reason | The goal measure names both numbers with no formula (G0-5); the package design says "no score without proof" and that the owner's claims are checked against evidence (package-design section 1b) |
| Pack change | PC-1 |
| Who else | Enterprise Architect (mandatory-field list, G0-2); Chief Solution Architect (item-state count in pack B and L) |

### 1.2 Account completeness (skill 1b; wave 1 G1b-2, WG-5)

| Item | Decision |
|---|---|
| Checklist (WG-5) | One checklist **per channel** (Google profile, Facebook Page, Instagram profile, website) built from the baseline list in the skill data: name, photo, bio, hours, services, buttons, links, linked accounts, tracking, policy pages. Items apply by channel and business type; a service-area business that hides its address has the address item marked **not applicable** and removed from the denominator |
| Weights (LD) | **Core** weight 3: name, category, a working contact route (phone, WhatsApp or enquiry button), address or service area, hours. **Standard** weight 2: services list, bio, profile photo, links. **Polish** weight 1: banner, linked accounts, tracking, policy pages |
| Formula | Channel score = weight of items passing ÷ weight of applicable and observed items, as a percent. Overall = mean of the owner's connected channels, equal weights |
| Coverage rule | A score is shown only when observed items carry at least **70 percent of the applicable weight** (LD); otherwise the result reads "coverage N percent, no score". Facebook and Instagram fields cannot be read today (WG-6, G1b-3): until they can, those items count only as `OWNER_SAID` and lower coverage |
| "Complete" label | All Core items pass **and** the score is at least 80 percent (LD) |
| Goal | Score at 30, 60 and 90 days as the skill data says; DMA-derived, so independent results (calls, directions) come only from an approved Google source (G1b-6) |
| Reason | Core items are those without which a customer cannot find, trust or reach the business (package design lanes A and B); equal channel weights because there is no evidence to weight channels differently (the maturity score also uses equal weights, `employment.py`) |
| Pack change | PC-2 |
| Who else | Enterprise Architect (item list per channel and what each source can report) |

### 1.3 Site health score (skill P7 and skill 12; wave 5 GP7-6)

| Item | Decision |
|---|---|
| Inputs | Only what `site.audit` reports (pack C 4: speed, pages, mobile, contact path). Policy pages and tracking tags join as two further items **only when the source reports them or the owner states them** (GP7-4); until then they read "not enough information" |
| Item values | Each reported fact is scored **pass 100, partial 50, fail 0** using the pass and partial bands of the audit source itself; the Platform IT Expert records which band set the source uses on the first fixture run. **No speed number is invented here** |
| Score | Mean of the observed items, equal weights, scale 0 to 100. At least 3 of the 4 core items must be observed, else "not enough information" |
| Contact-path cap | If the contact path **fails**, the score is capped at 50: a fast, pretty site with no way to enquire is not healthy (the skill's own outcome is "turns visitors into enquiries") |
| Bands (LD) | Under 50 needs work; 50 to 79 acceptable; 80 and above healthy |
| Reason | Equal weights and a cap are the least-assumption rule: nothing in any pack says which fact predicts enquiries; the ledger can re-weight **per customer only** later (FD-22 bans pooling) |
| Pack change | PC-7 |
| Who else | Platform IT Expert (band set of the audit source); Enterprise Architect |

### 1.4 Minimum data for a conversion or creative test (skills 12, 11c, CMP; wave 2 G12-2, wave 5 G11C-4, wave 4 GCMP-9)

| Item | Decision |
|---|---|
| Rule (one for all three skills) | **No minimum visit count is fixed in the pack, because the right number depends on the baseline rate and the lift to detect.** A test may run only if the visits (or impressions) forecast **within 28 days** (the horizon TH uses) reach the **required sample per variant** from the standard two-proportion calculation at **80 percent power and 5 percent significance**, with the owner's own baseline rate and the smallest lift worth acting on. If the forecast falls short, **no test runs**; best-practice changes are made and reported as "directional, not tested" |
| What the number looks like | The cited worked example needs 4,163 per group to tell 38 percent from 41 percent (SECONDARY, morrisonkuhlsen.com formula page, undated). Conversion rates near 38 percent are not realistic for a local site, so most local sites will not qualify; that is the data's own finding ("most local sites have too little traffic", package design and wave 2 G12-5) |
| Presentation | A result outside a test is shown with its range and "not enough data" is an allowed answer |
| Reason | A fixed visit count would either block valid tests or bless noisy ones; the formula uses only the owner's measured baseline (no invented figure) |
| Pack change | PC-8 |
| Who else | Platform IT Expert (the calculator as a deterministic function); Enterprise Architect (`ExperimentEnvelope` field) |

### 1.5 Minimum data for the quarterly review (skill 21; wave 1 G21-4, G21-6)

| Item | Decision |
|---|---|
| Gate | **Confirm the stricter gate** the skill already applies: the review runs when at least **90 days** (one quarter) have passed since the baseline **and** each goal it scores has at least **60 days** of ledger results (the platform placeholder, BL 13.1). A goal with less reads "not enough data" and is carried forward |
| Fallback | If fewer than half the active goals are scorable, the review becomes a **plan-setting review** (reconfirm goals, no scoring, no upgrade talk) |
| Upgrade suggestion (G21-6) | A closing **advisory section** of the review, never a separate proposal or a push. Triggers are the four in package design section 4 (goal ceiling reached, a skill the owner keeps asking for, data volume crossing a threshold, and the step-down option). Price shown only from the Pricing Console; the change itself is made by the owner in the portal |
| Reason | 60 and 90 are the numbers the packs already carry (BL 13.1; the data gate "one quarter of data"); fewer would invite scores on noise |
| Pack change | PC-5 |
| Who else | Founder-in-role confirms (G21-4 names the Founder) |

### 1.6 Agency and multi-location scores (skills 18 and 19; wave 3 D-18-5, G19-3)

| Score | Decision |
|---|---|
| Location consistency (19) | Per location: **core facts that match the master record ÷ checkable core facts**, core facts being name, address, phone, hours, category, services list, website address. Master record = the versioned hierarchy of the contract (demand and search contract section 8.3). A recorded **location override is not an inconsistency**. Overall = mean over locations, shown with **coverage** (locations checked ÷ locations). A location is "consistent" when all of name, phone, address and hours match (LD). Sources: `google.place_public` and owner statements until `google.business_profile` exists |
| Per-location Google results (19) | The same measures as skill 6 (calls, directions, searches), **each location against its own baseline**, never ranked against another customer (FD-22). Not observable until Google access approval (G6-1); shown as "not observed" until then |
| Portfolio delivery score (18) | Per client business: **approved items delivered in the period ÷ approved items due**, and **customer enquiries first-answered within the target of section 2 ÷ enquiries**. The agency view is the **mean of the per-client shares plus the list of clients below target**, carrying counts and shares only, **never content** of another relationship. Capacity input: pending approvals per approver and their age |
| Blocked until | D-18-1 and D-18-3 (Enterprise Architect): no roll-up across relationships is built until the authorization is decided; the definitions above stay valid either way |
| Pack change | PC-9 |
| Who else | Enterprise Architect (D-18-1, D-18-3, D-19-1); Platform Architect |

### 1.7 Other thresholds and definitions the packs ask the Business Architect for

| Pack gap | Decision (LD unless stated) | Reason |
|---|---|---|
| G1-1, G1-5, G1-7 (skill 1) | **Equal weights stay** (code and test use them). A dimension is "evidenced" when it has at least one evidence reference. No per-domain "good enough" bands until a benchmark source exists; the owner's own goal ladder defines good enough. Re-weighting only per customer from the ledger | Code is the stricter and tested form; no benchmark source (BL 13.4); FD-22 |
| G13-4, G13-5 (skill 13) | **Three** competitors, Winner only (the gate says three). Owner-facing wording draft: "Here are the three businesses I would compare you with. Tell me if any is a friend, a relative or not really a competitor, and I will swap it." The owner confirms the set | Skill data gate; GTH wording rule |
| G10-5 (P10) | Reviews up to **90 days old** get a proposed reply; older ones only on the owner's request; negative ones always to the owner first | The baseline reads 90 days (package design section 1b); Google data limits |
| G6-5 (skill 6, P5) | **Negative review** = three stars or fewer, **or** any review the classifier flags as complaint, safety or legal. Every reply is owner-approved anyway (FD-19) | Adopts the working position |
| G20-7 (skill 20) | **Crisis alert** when any of: (a) a review, comment or message mentions injury, illness, safety, legal action, police or press; (b) three or more reviews of two stars or fewer within 7 days. Class-based first, count second | Wave 2 crisis classes; counts are LD to tune on pilot data |
| G9-2, G-P1-3 (skills 9, P1) | Reword the rungs: "**enquiries per channel** (owner-counted) and, where a boost ran, **spend per enquiry** from platform spend events"; "cost per paying customer" shown only where boost spend and the owner's paying-customer count both exist | The rung names data no source yet produces |
| G-P1-6, G12-6, G10-6 | **Frontier-tier calls are for steps whose output the owner acts on as a ranked or simulated recommendation** (infer, explain, simulate, improve); never for reading, drafting or formatting. The per-skill counts in the cost model (`f`) are the ceiling | Keeps the 55 percent floor; the model already prices `f` per skill |
| G6-9, G2-9 (Google profile posts) | **One Google profile post a day at most**, quiet window 22:00 to 08:00 in the business's time zone: the Facebook launch default of pack K until a source says otherwise | Pack K section 3.6 defaults; no Google rule read |
| GTH-9, GCMP-10 (entitlement) | Plan allowances are the skill-data depths (TH: one master theme a month, weekly, full cascade; CMP: Runner one campaign at a time, Winner parallel). **Counts of parallel campaigns: Pricing Console, Founder values** | Entitlement, not skill logic |
| G9-6 (P9) | No promise of automated account creation; wording: "I prepare everything and guide you; you create the account and press Allow" | Founder rule of 9 Dec 2026 (package design section 4b) |
| G9-8 (P9) | Ask the owner to confirm she is an adult account holder; personal accounts are not converted; a taken name goes back to the owner with three options | Data risks |
| PC rows | PC-3, PC-4, PC-6, PC-10 | |

Who else for 1.7: Enterprise Architect (G1 items, class lists), Founder-in-role (LD confirmation).

## 2. Rules For Messages To The Owner's Customers (Request 2)

Scope: skills 7, 7b, 15, 16, B, P5, LDS and the replies of E5. Basis: FD-3 (no standing rule; a first message to a new contact is never eligible), FD-4 (24 and 72 hour windows), FD-6 (owner alert quiet hours 23:00 to 06:00, separate setting), FD-19 (the stricter reading until counsel answers; replies are proposals the owner approves), pack K section 3.6 (publishing quiet window 22:00 to 08:00, separate), pack I section 13.1 (customer quiet hours and caps are rule-set data with no content yet), WG7-9, executors pack section 11 (interim defaults).

| Rule | Launch default (when counsel has answered and the Founder starts live sending) | Interim stricter default (now, counsel not engaged) | Reason |
|---|---|---|---|
| Send window, marketing and review asks | **10:00 to 21:00 IST** | Marketing, review asks and win-back to a customer **off**, except to allow-listed pilot contacts | TRAI's SMS and call rules are the nearest Indian reference: a 9 to 21 reading (Exotel docs, 2024, SECONDARY) and a 10 to 21 default under the consolidated rules of November 2026 (msgclub, SECONDARY). I take the **stricter edge**. They do not govern WhatsApp or email by their terms (counsel, CQ-BA-11) |
| Send window, reminders tied to a booking | **08:00 to 21:00 IST** | Only for a customer with a live booking and consent for that purpose, owner-approved | Utility items are not held to the promotional band (msgclub, SECONDARY) but a night reminder harms trust |
| Replies inside a customer-started thread | No time block; inside the channel window (WhatsApp 24 hours, rule-set data, pack I 13.1); owner-approved; thread muted when the owner types | Same (reply-only consent, CQ-MSG-1 default) | The customer wrote first |
| Frequency per customer | At most **1 marketing message per rolling 7 days and 4 per rolling 30 days, counted across every channel and skill**; at most **2 reminders per booking**; review ask: **1 ask and 1 reminder per completed service** | None sent | Numbers are LD and have no external source; chosen below any provider limit read. Meta treats very frequent bot messages as spam (executors pack 7.4 fact 5); Gmail and Yahoo need user-reported spam under 0.3 percent (SECONDARY) |
| Per business volume | **Cost cap, not a count:** the skill data's WhatsApp cap of **₹50 a month** per business (INV row 7). At the Meta INR card (marketing ₹0.8631, utility ₹0.115, register WA5) that is **57 marketing or 434 utility messages** at most; WAOOAW's own sender enforces it (G7-2). Any other daily count: Pricing Console, Founder values | Same cap, nothing sent | Arithmetic on cited rates |
| Approval window for an email send | **24 hours**, for every send. A Winner sequence plan keeps the 72-hour plan window, but each send is approved separately and re-checks the offer at dispatch (`offer.terms`) | Same; sends only to allow-listed contacts | Offers and prices change in days (FD-4, WG3-12, WG4-10); the executor pack already defaults to 24; this supersedes the 72-hour working value of G15-7 |
| Reply-time targets | **Draft ready for the owner within 2 minutes** of an enquiry (the walkthrough's figure, measured by the platform); **owner alerted at once** (a new-enquiry alert kind is needed, WG7-18); **customer's first reply within 1 hour during the owner's stated business hours** (the LDS goal in the skill data). The 2-minute customer reply of the walkthrough needs a standing rule for answers inside the approved price list (FD-3, deferred) | Same targets; **no customer-facing promise** is published | Every reply is owner-approved at launch (FD-19), so a 2-minute customer reply cannot be promised; the 2 minutes bind the part WAOOAW controls |
| Opt-out | STOP and an unsubscribe click revoke marketing consent within minutes (pack J, GX-EML-R006); suppression lasts while the relationship lives (ADR-068) | Same | Already specified |
| Email | Treated as **marketing** needing live consent (CQ-EML-4 default); sender is the business's own authenticated domain, never a WAOOAW domain (GX-EML-R007) | **No email to customers** beyond allow-listed pilot contacts (G15-2: no send) | Executors pack 4.6 and 11 |

Pack changes: PC-11 (wave 7 WG7-9, G16-4, G7b-7, G-LDS-4), PC-12 (wave 4 G15-7, WG4-10; executors pack 4.7 and D-EML-3), PC-13 (pack I section 13: the rule-set content), PC-24 (pack K 15.1, the Google profile post cap). Who else: Platform IT Expert (alert kind, pack N, GN-R004), Founder-in-role (confirm every number as LD), counsel (CQ-BA-8, CQ-BA-11).

## 3. Review-Asking Policy (Request 3; skills 6, P5, B, 7, 15, 16)

**DECISION: one identical ask to every eligible customer. "Ask happy customers" is rejected.**

| Question | Decision |
|---|---|
| Who is asked | **Every customer who completed a service, has live consent for the channel, and is not on STOP.** No sentiment pre-screen; no choice of who gets the Google link based on a survey, a rating or a guess |
| Exclusions allowed | Only objective ones: no consent, STOP, an apparent minor (to the owner), asked within the frequency rule of section 2, or the thread is **in an owner hand-over**: the ask is **held until the thread closes**, then sent, so no one is silently dropped |
| Content | The same link and wording for all, no requested rating, no requested content, no incentive of any kind, no pressure to review on the premises |
| Private feedback | May be offered **alongside** the public link (skill B's NPS), **never instead of it and never as a gate**. An unhappy private answer does not remove the customer from the ask list |
| Staff | The skill never tells an owner to ask staff to solicit a number of reviews or specific content |
| Channel and cost | The ask is a marketing-class message on WhatsApp (register WA5 notes review requests may be recategorised as marketing, ₹0.8631) and marketing email (CQ-EML-4); consent for marketing applies |
| Ownership | **P5 owns the policy, wording and eligibility rule.** Skill 7 and skills 15 and 16 only carry the send; skill B owns NPS, not the review ask. This closes WG7-14, G7-5 and G-P5-6 |
| Skill data | The act text "ask happy customers" (skill 6 entry, per G6-4) must be rewritten to "ask every customer, the same way" |

**Basis.** Google's policy page "Prohibited and restricted content" (Google Business Profile Help, support.google.com/contributionpolicy/answer/7400114, **read 2026-12-10; the page carries no date**, VERIFIED) states that merchants may **not** "offer incentives ... in exchange for posting any review", "discourage or prohibit negative reviews, or **selectively solicit positive reviews from customers**", "require or pressure users to leave ratings or write reviews while on the premises", or "request that specific content be included". It does allow merchants to "solicit or encourage the posting of content that does represent a genuine experience, without offering incentives ... or attempting to influence the rating or the contents". The data's "ask happy customers" is selective solicitation; the skill's own rule (the same request to everyone, G6-4) matches the policy. A third-party guide reaches the same reading and says private feedback alongside the same link is allowed (directfeedback.net, 2026-09-04, SECONDARY).

Pack changes: PC-14 (wave 4 skill 6, G6-4), PC-15 (wave 7 P5, G7-5, G-P5-6; wave 4 B, GBF-4), PC-13 (pack I gains a deterministic "fair ask" check: no gating field in the ask list, no incentive text). Who else: Enterprise Architect (skill data text, a Founder-served strategy edit), counsel (CQ-BA-13).

## 4. Thread Catalog Structure (Request 4)

Rule C-091 and FD-15: every metered unit gets a Thread Catalog entry **before** it is enabled; a component without an entry is `price_unknown` and does not run (GM-R008). Existing units (pack M 4.1, ADR-066): `observation.read.google_place`, `.site_audit`, `.youtube_public`; `model.local`, `.mid`, `.frontier`; `media.image`, `.clip_5s`, `.avatar_minute`; `media.scan_image`, `.scan_text`, `.scan_waste`; `whatsapp.template_utility`, `.template_marketing`; `boost.included_spend`. Cost-model inputs: `u_r` ₹0.4 (labelled placeholder), `u_m` ₹0.06, `u_f` ₹1.26, `u_i` ₹2.3, `u_c` ₹13, `u_a` ₹85, `u_v` ₹2 per 1,000 characters, `u_wm` ₹0.8631, `u_wu` ₹0.115, infra ₹180, boost ₹300 / 500 / 500.

| New unit (proposed name) | Measures | Skill and operation that uses it | Basis for its value |
|---|---|---|---|
| `observation.read.instagram_media` | One connected-media read | Skills 0, 1, 2, 4, 9 (`instagram.connected_media`; wave 1 WG-11, wave 5 WG5-12) | Cost model `u_r` ₹0.4 is a **placeholder**; no provider fee found in the packs. **Pricing Console, Founder values** |
| `observation.read.google_business_profile` | One read of reviews or insights after Google access approval | Skills 6, P5, 20, 9, 19 | Same placeholder. The register records **no per-call Google fee** (executors pack 3.9). Founder values |
| `observation.read.<source>` rule for every other source (`search_console`, `analytics`, `meta_page_insights`, `meta_ads_insights`, directory intake) | One read of that source | Skills 9, 10, 12, 11, 11c, P4 | Each source registers **its own unit before it is enabled**; value starts at the `u_r` placeholder until measured. Founder values |
| `email.message` | One email accepted by the provider for one recipient | E2: skills 15, 16, B, TH | Provider price, set by the Founder's choice (section 5). Indicative, hand arithmetic at 92.4109 with 15 percent markup and 0.2 MB a message: **Azure Communication Services about ₹0.029**, **Amazon SES about ₹0.013**, MSG91 ₹0.01 to ₹0.02 plus a monthly plan. **Founder values** |
| `whatsapp.service_reply` | One free-form reply inside the 24-hour window | E5 `whatsapp.session.reply`; skill 7b (G7b-6, D-MSG-4) | Register WA5: service messages ₹0.115 each **after the free 1,000** from 1 Oct 2026. Meta's card is per message, not per conversation. Founder decides whether to register or absorb |
| `whatsapp.template_marketing` and `.template_utility` (existing) | One template message | E5 `whatsapp.template.send`; skills 7, 16, B | ₹0.8631 and ₹0.115 (WA5). Hard monthly cap of ₹50 per business enforced in WAOOAW's own sender (G7-2); not a unit |
| `boost.included_spend` (existing) | Rupees of platform-funded boost granted | E3; skills 11, CMP | Plan grant ₹300, 500, 500 (package design; cost model `bs`, `br`, `bw`); held until the boost memo and CB-2, CB-4 are answered |
| `ads.topup_fee` | The fee on an owner-chosen ad top-up | E3 wallet | The declared fee of C-056 and ADR-026 (FD-2: 10 percent, top-up only). Not a free-standing price |
| `ads.audience_upload` | One customer-list upload to an ad platform | Skill 11b (blocked by counsel, CQ-BA-1) | **Pricing Console, Founder values**; no vendor fee found |
| `media.voice_1k_chars` (**missing in pack M**) | 1,000 characters of generated speech | Skill 8 (Winner narration), SP scripts later | Cost-model `u_v` ₹2 equals register MD4: Sarvam Bulbul V4 Flash ₹2 per 1,000 characters, INR invoice, India processing; **Marathi support not shown on the pages read** (go-no-go MD4). Founder values after a Marathi test |
| `media.image` (existing name, **new value**) | One 1K image | Skills 4, 5, 8, SB, BR, PR, P7, P9, P10, 11c | The earlier session: Vertex `gemini-3.1-flash-lite-image` $0.034, about **₹3.61 marked up**, against the model's ₹2.3 |
| `media.clip_5s` and `media.avatar_minute` (existing) | 5 seconds; one minute | Skill 8 | Model ₹13 and ₹85. **Flag:** HeyGen's cited per-second range ($0.0167 to $0.0667, SECONDARY, register MD5) is ₹92.6 to ₹369.8 a minute at 92.4109 **before** markup, so ₹85 sits below even the low end; the clip unit ("/ 1 count") is also unconfirmed (MD2). Confirm both on a real invoice |
| `print.export` | One print-ready file (PDF with bleed) | PR (GPR-1) | No vendor in the first build; compute only. Founder values |
| E1 Google profile post, hours, reply | none | E1 | No unit: no per-call fee recorded (executors pack 3.9) |
| E4 booking and payment | none | E4 | No unit; the gateway fee is on the owner's own merchant account (executors pack 6.9) |

Also at the same Founder action: re-baseline the FX from 87.00 to 92.4109 (earlier session), and mark `image_gen_per_image` (Kling or Stable Diffusion, 230 paise) superseded for DMA.

Pack changes: PC-16. Who else: **Founder** (registers units, C-091); Platform IT Expert (provider fee facts); Enterprise Architect (D-MSG-4).

## 5. Email Provider For Executor E2 (Request 5)

Need (executors pack section 4): an API that sends one email per recipient from the **owner's own authenticated domain**, per-recipient idempotency and a status lookup, signed bounce and complaint events, working unsubscribe with suppression, one platform account with many sender identities (D-EML-1), and data location the counsel can accept (CQ-EML-5).

### 5.1 India and mailbox sender requirements (all providers)

Gmail and Yahoo have enforced since February 2024, and Microsoft for Outlook.com senders of more than 5,000 a day since 5 May 2025: SPF and DKIM, then DMARC with alignment, one-click unsubscribe (RFC 8058 headers) on marketing mail, and a user-reported spam rate under 0.3 percent, aim under 0.1 (nhimg.org 2026-10-27 and ddmarc.com 2026-11-26, SECONDARY). Yahoo asks that unsubscribes be honoured within 2 days (SECONDARY). I found **no India-specific email sender registry** comparable to the SMS DLT (UNVERIFIED absence); consent and withdrawal are DPDP matters for counsel (CQ-BA-8).

### 5.2 Comparison

| | **A. Azure Communication Services Email (India geography)** | **B. Amazon SES, Mumbai (`ap-south-1`)** | **C. MSG91 Email** |
|---|---|---|---|
| Deliverability | Custom domain with DKIM and SPF; the managed domain is test only; higher limits need a **quota request** (Microsoft Learn 2026-09-23, VERIFIED). Track record for third-party marketing sending **UNVERIFIED** | Strong, widely used. Production access must be requested; sandbox 200 messages a day (AWS docs, VERIFIED excerpt). Per-tenant isolation exists (quota page lists tenants, 10,000 per region) | Indian provider; DMARC compliance listed (MSG91 page, VERIFIED excerpt). Reputation track record **UNVERIFIED** |
| Unsubscribe and suppression | **Managed unsubscribe list and suppression per sender address; supports one-click guidance** (Microsoft Learn, 2025-04-16, VERIFIED) | SES suppression list and List-Unsubscribe headers are the sender's to implement (UNVERIFIED in the pages read) | UNVERIFIED |
| Pricing structure | $0.00025 per email plus $0.00012 per MB (Azure pricing, VERIFIED). At 0.2 MB: $0.000274 each, about **₹25.3 per 1,000 raw**, ₹29.1 with the 15 percent markup | $0.10 per 1,000 à la carte (flat); from 21 July 2026 plans: Essentials $0.16 per 1,000, Pro $105 a month plus $0.22 (smtpedia 2026-07-21, SECONDARY). Data transfer $0.12 per GB. About **₹11.5 per 1,000 raw** at 0.2 MB | INR plans: free 5,000 a month; ₹2,000 a month for 1,00,000; ₹4,600 for 2,50,000; ₹7,500 for 5,00,000, extra ₹0.02 to ₹0.01 per email (official page excerpt, crawled 2026-12-08). About **₹15 to ₹20 per 1,000** at plan fill, with a fixed monthly fee |
| Data location (DPDP-relevant) | Choose the **India** geography: data at rest stays there; **content is processed in the resource's data location**; data "may transit or be processed in other geographies" for global endpoints (Microsoft Learn privacy page, read 2026-12-10, VERIFIED). Stores sender usernames and recipient addresses of hard bounces for abuse checks | Mumbai and Hyderabad regions exist, billed in INR with GST through AWS India (siriusstar.in, SECONDARY). Region choice keeps sending in India; processor terms **not read** | **UNVERIFIED** (not found) |
| Billing and tax | One Azure bill, same custody (ADR-010) | Second cloud and key; INR GST invoice available | INR invoice, wallet model |
| API fit for E2 | Resource, domain and sender identities by API; status polling and delivery events. Page warns of "breaking changes and some services being retired" (Learn, 2026-09-23): **which services is UNVERIFIED** | Mature API, tenant management, event destinations | Indian-support API; multi-tenant sender identities UNVERIFIED |
| Marketing use | Allowed in principle with opt-out tooling; Microsoft's acceptable-use wording for third-party marketing **UNVERIFIED, ask in writing** | Allowed under AWS policy with consent and low complaints (UNVERIFIED in the pages read) | UNVERIFIED |

Excluded: **Zoho ZeptoMail** is transactional only and its terms ban newsletters and promotions, so it cannot carry skills 15, 16 or B (bulkemailsetup.com 2026-11-18, SECONDARY); **Brevo** hosts data in France, Germany and Belgium (stacklegal.eu 2026-10-04, SECONDARY) and is a contact-list SaaS, so it is a worse fit for a per-recipient executor and for India location.

### 5.3 Recommendation

| Item | Content |
|---|---|
| **RECOMMENDED primary** | **Azure Communication Services Email, India geography.** Reasons: one cloud, one bill and managed identity (ADR-010), India data location, managed suppression and one-click tooling, price low enough that the 2.2 times gap to SES is rupees per thousand emails. Condition: Microsoft confirms **in writing** that third-party marketing sending from owners' domains is allowed and grants the quota |
| **Fallback** | **Amazon SES Mumbai** behind the same `IEmailProviderClient`, registry row disabled; chosen if the quota or acceptable-use answer is negative, or a pilot deliverability test on a real owner domain shows a gap |
| Decision for the Founder-in-role | Choose the primary (A or B) and authorize the provider account; **the first build stays on a fake client**, no account is opened by this record. Registering the `email.message` unit follows the choice |
| Facts still owed | Quota and limits, acceptable-use for marketing, bounce and complaint event shapes, lookup by message id (executors pack 4.4 facts 4 to 7), SES processor terms, MSG91 location |
| Counsel | CQ-BA-8; CQ-EML-1 to CQ-EML-6 stand |

Pack change: PC-17. Who else: Enterprise Architect (technology choice, ADR-063 addendum), Platform IT Expert (facts), Founder (account), counsel.

## 6. Merchant Model For Executor E4 And Skill P8 (Request 6)

### 6.1 Razorpay facts read on 2026-12-10

| Fact | Source and mark |
|---|---|
| **Technology Partner OAuth:** a platform signs up as a Technology Partner (by contacting Razorpay support), registers an application on the Partner Dashboard, asks each business to authorise, and receives a per-business access token to "access the payments, refunds, disputes etc." on **that business's own Razorpay account**; "the security information remains safe with Razorpay"; the business is not asked for key and secret. Tokens expire every 90 days and are refreshed; access can be revoked | Razorpay docs, "About OAuth" and "Build Integration" (VERIFIED, page and excerpt). **Scopes available to a partner, partner terms and fees: not read** |
| **Route (marketplace model):** the platform is the Razorpay merchant, sellers are **Linked Accounts**, funds are split and settled to them; refunds with reversals; VPA settlement up to ₹1 lakh per transfer. Under RBI payment-aggregator guidelines of September 2025 a Route user must show **domestic turnover above ₹40 lakh (GST-3B) or export turnover above ₹5 lakh** in the current or preceding year, and a **payer-payee transparency** declaration (the linked party must deal with the customers directly); Route access of users who missed the 31 December 2025 deadline was disabled | Razorpay docs, "About Route" (VERIFIED) |
| Live activation for WAOOAW's **own** account needs a live website with policy pages; website verification within 3 working days; per-method approval averages 10 working days; OPC treatment unstated. Prohibited: bulk marketing tools and resellable credits. Terms 2.34: the account holder is responsible for all actions initiated through an AI agent on its platform. Fees 2 percent plus 18 percent GST on the fee (about 2.36 percent), settlement T+2, refunds never reverse the fee | Register RZ1 to RZ3 (VERIFIED, May 2026) |

### 6.2 Comparison

| | **A. The owner's own Razorpay account, connected by the owner (OAuth)** | **B. A WAOOAW-held account that collects and pays out** | **C. Marketplace or Route model** |
|---|---|---|---|
| Merchant of record | **The owner.** The customer pays the owner's merchant account | **WAOOAW** collects on behalf of owners | WAOOAW is the Razorpay customer; **the linked owner supplies the service**; who is merchant of record is a counsel point |
| KYC burden | The owner completes her own Razorpay KYC (private firm documents, RZ1). WAOOAW needs Technology Partner status | WAOOAW's own KYC plus an owner payout set-up | WAOOAW's own KYC and Route eligibility; Razorpay verifies each linked account |
| Settlement | Razorpay to the **owner's bank**, her terms | To WAOOAW first, then payout | Razorpay to the linked account, optionally instant to UPI |
| Refunds | The owner's gateway; E4 has no refund operation (D-BKP-4) | WAOOAW's liability | WAOOAW initiates, with automated reversal |
| GST and invoices | The owner invoices her own supply; WAOOAW's software fee is a separate supply | WAOOAW may bear collection-side duties (CQ-BA-5, 6) | Counsel (CQ-BA-5, 6) |
| Payment-party status | WAOOAW is **outside the flow of funds**, an authorised technology agent | WAOOAW is in the flow of funds: payment-aggregator exposure (CQ-BA-6); the pack says **Stop** (D-BKP-1, executors 6.12) | WAOOAW's Razorpay account is the aggregator-facing party; the Route turnover rule is a gate |
| Platform risk | Dependence on Razorpay partner approval and token refresh; Terms 2.34 puts agent actions on the **owner's** account, so owner terms must carry it; scopes **UNVERIFIED** | Highest: licence, treasury, chargebacks, custody | WAOOAW may not meet the turnover test (a Founder fact: GST-3B); chargeback and reversal responsibility to be confirmed in writing |
| Fits the pack's stops | Yes: no payment secret in DMA, no WAOOAW money handling | **No** | Only with counsel and turnover |

### 6.3 Recommendation

| Item | Content |
|---|---|
| **RECOMMENDED** | **Model A.** WAOOAW never touches the customer's money; the owner is merchant of record; the OAuth token (not the key secret) is a smaller custody class than D-BKP-2 feared, though it still needs the Security Architect's review |
| First build | Against a fake client, as the pack says; pilot only with an owner who already has an **activated** Razorpay account |
| Fallback | If Razorpay will not enrol WAOOAW as a Technology Partner or the scope cannot create payment links: **P8 without payment**, i.e. catalogue and booking with the owner collecting by her own UPI or link, and the agent recording "paid" only on the owner's confirmation; and later Route (Model C) only if turnover and counsel allow. **Model B is not recommended** |
| **NEEDS RAZORPAY (written)** | Technology Partner eligibility for an OPC SaaS, partner terms and fees; the scopes a partner token can hold (create order or payment link, read payment, refund or not); whether a token can be limited to read-and-create without refund; webhook event ids, retries and signature header (executors 6.4 fact 5); test-mode behaviour; whether an AI-agent product is permitted (Terms 2.34); token revocation behaviour |
| **NEEDS COUNSEL** | CQ-BA-5, CQ-BA-6 (and CQ-BKP-1 to CQ-BKP-5 stand) |
| **NEEDS FOUNDER** | Open the Razorpay Technology Partner conversation (the Founder's own act); name the pilot owner; confirm Model A |

Pack change: PC-18. Who else: Platform IT Expert (facts), Security Architect (custody), Enterprise Architect (ADR-063 addendum), counsel, chartered accountant (GST code, RZ5).

## 7. Candidate Skills (Request 7)

Cost basis: `cost-model.js` with the plan depths of `skills-data.js` (F 1, L 0.4, B 0.3), the 50 percent buffer, and the fit-price formula `cost ÷ (1 − 0.55) × 1.18`. "Buffered cost" is the monthly platform cost the skill adds at the model's inputs (image unit ₹2.3); "fit effect" is the price it adds to the plan's fit price. **All eight candidates are already inside the model's totals**, so accepting them changes nothing in section 10 Scenario A; holding one removes its line.

| Skill | Verdict | Value to the customer | Buffered cost a month S / R / W (₹) | Fit-price effect S / R / W (₹) | Plan placement | Release |
|---|---|---|---|---|---|---|
| **BR** Brand identity kit | **ACCEPT WITH CONDITIONS** | Everything made looks like one brand; SP, SB, PR and 8 depend on it | 4.5 / 15.2 / 15.2 | 11.9 / 39.7 / 39.7 | Built in (Starter, captured at set-up), Runner full, Winner full (as the data) | WC-218 with pictures, first of the candidates |
| **SB** Storyboard and preview | **ACCEPT WITH CONDITIONS** | The owner sees the idea cheaply before any costly render: the credit-safe ladder | 6.6 / 22.1 / 22.1 | 17.3 / 57.8 / 57.8 | Built in for every plan | WC-218 |
| **SP** Screenplay writer | **ACCEPT WITH CONDITIONS** | Words for a reel the owner can film herself or later have made | none / 5.6 / 5.6 | none / 14.6 / 14.6 | Runner and Winner; Starter not | WC-218, after BR |
| **OFR** Offer and pricing advisor | **ACCEPT WITH CONDITIONS** | A reason to answer: what offer, for whom, when | none / 8.5 / 21.4 | none / 22.4 / 56.0 | Runner lite, Winner full | WC-214 (step 2, no outside gate) |
| **CMP** Campaign manager | **ACCEPT WITH CONDITIONS** | One campaign from offer to result, one story across channels | none / 23.0 / 23.0 | none / 60.4 / 60.4 | Runner one at a time, Winner parallel (count: Pricing Console) | WC-218, organic and owner-run first |
| **AVL** Availability planner | **ACCEPT WITH CONDITIONS** | Real slots, no double booking, no wasted trips | none / 0.4 / 0.9 | none / 0.9 / 2.4 | Runner lite, Winner full | WC-217 (step 5) |
| **PR** Print collateral | **ACCEPT WITH CONDITIONS** | Cards, flyers and banners in her brand: offline is real for local businesses | none / 5.9 / 14.7 | none / 15.4 / 38.5 | Runner lite (card and flyer), Winner full | After WC-218, last of the candidates |
| **LDS** Local lead sources | **HOLD** | Directory leads answered fast and tracked | none / 3.5 / 8.7 | none / 9.1 / 22.8 | Runner lite, Winner full, **when released** | Revisit after the pilot |

Margin effect of all eight together (buffered cost, fit effect): Starter 11.2 and 29.3; Runner 84.1 and 220.5 with LDS (80.6 and 211.4 without); Winner 111.5 and 292.3 with LDS (102.8 and 269.5 without). None is the reason the floor fails (section 10).

### 7.1 Conditions and reasons per candidate

| Skill | Conditions | Why this verdict |
|---|---|---|
| BR | No AI-made logo is offered until counsel answers ownership and clash (CQ-BA-15); the kit is built from the owner's facts and any existing logo; fonts only from the owner's named ones (GBR-5); the owner applies it by hand (GBR-3); brand-consistency measure is the owner's own "on brand" answer, since no independent source exists (GBR-2) | Cheap, a prerequisite for four skills, and `NEEDS` makes 8, SP, SB and PR wait for it |
| SB | The sketch rung is **text with no media call** (GSB-4); only keyframe images are previewed (no animatic renderer, GSB-2); SB proposes the release and 8 renders (GSB-3); "simple" marking per section 8 | The ladder is what keeps the media line inside the floor; skipping previews is the costly path |
| SP | **Text scripts only**; no avatar or voice scripts until likeness and voice consent are settled (CQ in brief row 6, GSP-7); Marathi and Hindi narration needs a native-speaker check before any voice (GSP-3); the script goes into skill 2's `STORY` node (GSP-2, with the Enterprise Architect) | Trivial cost; the owner can film a reel herself, so value exists before clips are enabled |
| OFR | Every price and discount is the **owner's** figure (GOFR-4); discount claims wait for counsel (CQ-BA-14); no competitor price claims without a source (GOFR-3); capacity cap from AVL when it exists (GOFR-5); an offer change needs a **24-hour** approval so an old yes does not stand (WG3-12) | Offers drive every campaign and reply; early and free of outside gates |
| CMP | Thresholds come only from the owner's approval, no figure from the walkthrough (GCMP-7); the boost part waits for the Founder's acceptance and CB-2 and CB-4 (GCMP-1); test volume per section 1.4; the reply path before step 7 is by hand (GCMP-8) | High value, moderate cost, and a release that is honest if organic-only at first |
| AVL | Sees only bookings the owner tells it, said plainly (GAVL-1); owner states hours and travel buffers (GAVL-4); needed because skill **7b needs any of AVL or P8**, and P8 is a Winner add-on, so **without AVL Runner's 7b cannot be released** | Near-zero cost; unblocks a Runner skill |
| PR | Files are **handed over**, the owner pays the printer separately (data risk); tracking is a **code word only**, no QR or landing page until a producer exists (GPR-3); no AI-label claim for a printed image until counsel (CQ-BA-16); **no release until a print-export route exists** (GPR-1, Platform Architect) | Real value, but the platform has no layout, PDF or delivery route yet |
| LDS | **HOLD** until: one directory's written terms or an email-forward intake is verified (G-LDS-1, G-LDS-3); counsel answers first contact to a directory lead (CQ-BA-17); the P4 and skill 6 chain exists (G-LDS-5); a response-time measure exists on a real channel (G-LDS-4) | Nothing verified to build on; cost is not the issue, evidence is |

### 7.2 Skills P7 and 8 (not candidates; open business questions)

| Skill | Question | RECOMMENDATION |
|---|---|---|
| **P7** hosting model (GP7-8) | Customer hosts or WAOOAW hosts | **The owner holds the domain and hosting; WAOOAW does not host at launch.** WAOOAW delivers the audit, a ranked fix list and approved change packages, applied by the owner or an invited editor on her own platform. Reasons: the Founder rule that customers bring their own accounts (9 Dec 2026), no hosting or domain mechanism exists and `website.publish` is "not first" (GP7-1), no hosting cost is in the cost model, and who owns the site after build and lock-in stay with the owner. Revisit "WAOOAW hosts" only after counsel on hosted-content liability (CQ-BA-18) and a hosting unit in the Thread Catalog. Plan: Runner lite, Winner as the data |
| **8** clips, avatar, voice (G8-2, G8-4, G8-8, G8-9) | Allowances, voice unit, Marathi voice vendor, music, variants | (1) **Clips, avatar and voice are metered credits, not included allowances**; images stay included. (2) Starter has **no clips**: the model currently charges Starter 1.6 clips a month (₹20.8 nominal) against the plan text "Starter: images" (section 10.4). (3) New unit `media.voice_1k_chars` (section 4). (4) **No music** is promised or generated (G8-8); owner-supplied only. (5) Variants: previews per brief fixed by the plan (the pack E sample uses three); values from the Pricing Console. (6) Marathi voice vendor: **HOLD** until the register MD4 test of Sarvam, Gemini TTS and ElevenLabs is run; any voice needs a native-speaker check and the owner's approval of a spoken sample (GSP-3) |

Pack changes: PC-19 to PC-22 (candidate lines in waves 3, 4, 6, 7), PC-7 (P7), PC-23 (skill 8). Who else: **Founder-in-role** records acceptance (candidate status is the Founder's, GSB-1, GBR-1, GOFR-1, GSP-1, G-LDS-6); Chief Solution Architect (sequencing table); Enterprise Architect (stable ids and proposal kinds, GOFR-1, GCMP-3).

## 8. Print Rules And Who Marks An Item "Simple" (Request 8)

### 8.1 Print presets to carry (as versioned rule-set data, not code)

| Item | Presets | Bleed and finishing | Source |
|---|---|---|---|
| Visiting card | **88.9 × 50.8 mm (3.5 × 2 in)** default; also 90 × 54 mm and 88 × 55 mm; the owner's printer decides | 3 mm bleed each side (file 94.9 × 56.8 mm for the default), safe zone about 3 to 4 mm inside the trim, 300 dpi, CMYK PDF, fonts outlined | onlineprintout.in (2026-10-17), printwithdg.in (2026-05-19), sacreative.store (2026-07-12); **SECONDARY**, and they **disagree** on the card size, which is why the printer's size is asked |
| Flyer and pamphlet | **A5 148 × 210 mm** (hand-out default), A4 210 × 297 mm, A6 105 × 148 mm, DL 99 × 210 mm | 3 mm bleed, text at least 4 mm inside the trim; A4 with bleed is 216 × 303 mm | robosouls.com (2026-05-30), graphicdesigncourses.in leaflet guide (2026-10-16); **SECONDARY** (ISO 216 sizes) |
| Banner (flex) | Sizes in **feet**: 3 × 2, 4 × 3, 6 × 3, 8 × 4, 10 × 5; also 2 × 3, 3 × 6, 4 × 6 | **Printer-specific extra margin** for eyelets and stitching, so no bleed value is carried; about 72 to 100 pixels per inch at full size | graphicdesigncourses.in banner guide (2026-11-06), kavinarulraj.com (2026-11-15); **SECONDARY** |

No Indian standards-body page was read; the owner's printer is the authority and the owner confirms the size before any file is made. The data's "print sizes and bleed rules" knowledge item is thereby authored as these presets.

### 8.2 Who marks an item "simple" (GSB-5; pack M rule: "a preview needs an approved sketch unless the plan marks the item simple")

| Question | Decision |
|---|---|
| Who | **The plan, never the skill, the model or the owner at run time.** The Business Architect defines the class rule; the **Founder sets which classes are simple per plan in the Pricing Console**; the ladder guard reads it |
| Class rule (LD) | An item is **simple** only if it is a single still image, no person-like figure, no text-heavy layout, made from an approved brand-kit template or an approved earlier image, one variant |
| Never simple | Clips, avatar, voice, any person-like image, ad creative, print pieces, more than one variant |
| Effect | The **sketch** rung is skipped; **preview and final remain** (so the owner still approves before any final render) |
| Reason | Skills must not pick their own cost gate; the sketch is a text rung (GSB-4), so skipping it saves owner effort rather than media cost |

Pack changes: PC-25 (wave 6 SB GSB-5; pack M ladder rule), PC-26 (wave 6 PR GPR-1 and presets). Who else: Platform Architect (print export route), Founder (Pricing Console class setting).

## 9. Counsel Questions To Add To The Brief (Request 9)

Formulated, **not answered**. Numbered for the Founder-in-role to merge into `dma-mesh-counsel-brief-draft.md` after row 15. Existing rows 7, 10, 11, 12, 13, 14 and the executor questions CQ-EML, CQ-BKP, CQ-MSG, CQ-ADS stand.

| # | Question (one sentence, with the risk it addresses) | Used by | Interim default |
|---|---|---|---|
| CQ-BA-1 | May WAOOAW's agent hash and upload an owner's customer list to Meta or Google for audience matching, and who is data fiduciary and who processor, with what lawful basis, minors rule, cross-border transfer, retention and deletion, **so that WAOOAW does not process personal data unlawfully or lose an ad account**? | 11b | Blocked; a consent entry per contact |
| CQ-BA-2 | Can an owner's written declaration that her list is consented ever be sufficient evidence, or must WAOOAW hold a consent entry per contact, **so that liability is not shifted to WAOOAW on an unproven declaration**? | 11b, 15, 16 | Declaration is not proof |
| CQ-BA-3 | Are referral rewards, discounts and incentives to customers or creators lawful, how are GST and TDS applied to them, and what disclosure applies (ASCI guidelines due about 29 December 2026), **so that rewards do not create undisclosed tax or advertising breaches**? | P6, B | No reward from the skill |
| CQ-BA-4 | Does a creator or influencer deal arranged through WAOOAW's drafts create payment, tax or disclosure duties for WAOOAW, **so that WAOOAW is not treated as the paying or contracting party**? | P6 | No creator-deal operation |
| CQ-BA-5 | What GST and TDS apply to booking advances and invoices (service code, who must invoice) and could WAOOAW's facilitation make it an e-commerce operator with collection duties, **so that no tax liability arises unseen**? | P8, E4 | No tax treatment implemented |
| CQ-BA-6 | Does creating payment requests through an owner's own Razorpay account under Technology Partner OAuth, or using Route, make WAOOAW a payment aggregator or intermediary under RBI rules, and who is merchant of record in each model, **so that WAOOAW does not operate an unlicensed payment activity**? | P8, E4 | Owner's account only; fake client |
| CQ-BA-7 | Who is liable when an AI agent acting under an OAuth token on the owner's gateway account initiates a payment action (Razorpay Terms 2.34), and what must the owner terms say, **so that agent errors do not fall on WAOOAW unprotected**? (Extends CQ-BKP-3) | P8, E4 | Every request owner-approved |
| CQ-BA-8 | For marketing email sent from the owner's domain through WAOOAW's provider, what consent evidence, sender identification, unsubscribe timing (Yahoo's 2 days against DPDP withdrawal) and treatment of an owner-imported customer list are required, **so that email is not sent without a lawful basis**? (Extends CQ-EML-1 to 3) | 15, 16, B | No email beyond allow-list |
| CQ-BA-9 | May email and WhatsApp reminders and review asks to existing customers rely on legitimate use of the owner's customer records, or is explicit consent for each purpose needed, **so that reminders do not breach DPDP**? | 16, B, P5 | Live consent per purpose |
| CQ-BA-10 | Is the location of the email provider's processing (India geography versus a region that may transit elsewhere) acceptable for DPDP, **so that the provider choice does not cause a cross-border breach**? (Extends CQ-EML-5) | E2 | Allow-list only |
| CQ-BA-11 | Do TRAI's commercial-communication rules (consent registry, scrubbing, time bands) apply to WhatsApp business messages sent for a business through a partner, and is Meta opt-in alone sufficient, **so that WhatsApp marketing does not breach telecom rules**? | 7, 16, B | Business-number messaging parked |
| CQ-BA-12 | What neutral wording may a public reply to a bad review or crisis use to acknowledge a complaint **without admitting fault or liability** (contract section 9.4 forbids admitting fault; the walkthrough's reply admits it), **so that the agent's wording does not create legal exposure for the owner or WAOOAW**? | 20, 6, P5 | Replies never admit fault |
| CQ-BA-13 | Does an identical review request to all customers, sent as a marketing-class message, meet Indian rules on solicited reviews (including any standard on online consumer reviews, for example the BIS standard IS 19000:2022, **UNVERIFIED by me**) and Google's policy, **so that the ask is not treated as biased or misleading**? | 6, P5, B | Same ask to all, no incentive |
| CQ-BA-14 | What do consumer-protection and misleading-advertisement rules require for discount, "was and now" price and limited-offer claims the agent drafts, **so that offers do not mislead customers**? (Extends row 13) | OFR, CMP, 11 | Owner's figures only; strict blocklist |
| CQ-BA-15 | Who owns an AI-generated logo or brand kit, and what exposure arises if it resembles a registered mark, **so that no infringing or unowned identity is given to an owner**? (Extends row 5 and BA vendor point L2) | BR | No AI-made logo offered |
| CQ-BA-16 | Does the AI-label requirement (IT Rules amendment in force 20 February 2026; ASCI) apply to an AI-generated image used on a printed card, flyer or banner, and in what form, **so that print is not an unlabelled AI use**? | PR | Owner told; no claim made |
| CQ-BA-17 | What lawful basis and consent allow a first contact to a person who enquired through a third-party directory, and what do directory terms allow, **so that WAOOAW does not contact people unlawfully or breach directory terms**? | LDS | Hold; nothing automatic |
| CQ-BA-18 | If WAOOAW ever hosts an owner's website, what intermediary and content liability does it take, and who is responsible for privacy and terms text it drafts, **so that hosting does not make WAOOAW liable for owner content**? | P7 | Owner-hosted only |
| CQ-BA-19 | Under what contract chain may an agency use WAOOAW for its clients (white-label, fiduciary and processor roles, who holds consent), **so that agency use does not break the one-relationship isolation or the consent chain**? | 18 | Add-on not sold |
| CQ-BA-20 | May WAOOAW use a customer's own photo, review or post (user-generated content) in an owner's posts, with what consent wording, retention and children's-data handling, **so that personal data and personality rights are not misused**? (Extends rows 6 and 7; GP6-2) | P6 | Drafts only; no store |

## 10. Margin Check (Request 10)

### 10.1 Method

`cost = nominal usage × (1 + 50 percent buffer) + infrastructure ₹180 + included boost (₹300 Starter, ₹500 Runner, ₹500 Winner)`; `fit price = cost ÷ 0.45 × 1.18`; `margin = (price ÷ 1.18 − cost) ÷ (price ÷ 1.18)`; floor 55 percent (FD-16 keeps it; **no price is published by this record**). Nominal usage is the sum over every skill at its plan depth of reads, calls, images, clips, minutes and messages times the unit inputs listed in section 4. Candidate price sets: the billing note **₹999 / ₹1,999 / ₹3,499** (cost-model `P0`) and the spec **₹1,499 / ₹2,499 / ₹3,999** (package design). Executors: E3's included boost is already in the model; E1 and E4 add no unit; E5's WhatsApp units are already in the model; **E2's email volume is not in the model** (no plan has a send count), so it is shown as a per-1,000 sensitivity.

### 10.2 Scenarios

| Scenario | Content |
|---|---|
| **A** | The model as it stands: all 42 skills and the eight candidates at the data's depths, `u_i` ₹2.3 |
| **B** | My recommendation on candidates (**LDS held**; the other seven accepted) **and** the image unit at ₹3.61 (earlier session; pending the Founder's vendor decision) |
| **C** | B **plus** clips, avatar minutes and voice moved out of the included allowance into metered credits (section 7.2): removes Starter 1.6 clips, Runner 4 clips, Winner 8 clips, 2 avatar minutes and 10 voice thousands (nominal ₹20.8, ₹52, ₹294) |

| | Starter A | Runner A | Winner A | Starter B | Runner B | Winner B | Starter C | Runner C | Winner C |
|---|---|---|---|---|---|---|---|---|---|
| Nominal usage (₹) | 148.5 | 365.9 | 741.3 | 168.2 | 415.5 | 798.9 | 147.4 | 363.5 | 504.9 |
| Platform cost with buffer, infra, boost (₹) | **702.8** | **1,228.9** | **1,791.9** | **732.2** | **1,303.2** | **1,878.3** | **701.0** | **1,225.2** | **1,437.3** |
| Fit price at the 55 percent floor (₹) | **1,843** | **3,222** | **4,699** | **1,920** | **3,417** | **4,925** | **1,838** | **3,213** | **3,769** |
| Margin at ₹999 / 1,999 / 3,499 | 17.0% | 27.5% | 39.6% | 13.5% | 23.1% | 36.7% | 17.2% | 27.7% | 51.5% |
| Margin at ₹1,499 / 2,499 / 3,999 | 44.7% | 42.0% | 47.1% | 42.4% | 38.5% | 44.6% | 44.8% | 42.1% | **57.6%** |

### 10.3 Reading, stated plainly

1. **The floor is not met at the billing-note prices in any plan, in any scenario.** At the spec prices it is **not met for Starter or Runner in any scenario**; **Winner meets it only in Scenario C at ₹3,999** (57.6 percent). Winner at ₹3,499 reaches 51.5 percent in C, still under the floor.
2. **The failure is structural, not the candidates.** Infrastructure and the included boost are fixed: ₹480 Starter and ₹680 Runner and Winner. Even with **zero** usage the plan prices would have to exceed about **₹1,259, ₹1,784 and ₹1,784** to meet the floor (fixed ÷ 0.45 × 1.18). Starter at ₹999 allows ₹381 of total cost; the fixed part alone is ₹480. All eight candidates together add only about ₹29 (Starter), ₹211 to ₹220 (Runner) and ₹269 to ₹292 (Winner) to the fit price.
3. **Winner's largest line is skill 8** (₹318 of ₹741 nominal in A): avatar minutes ₹170, clips ₹104, voice ₹20, images ₹23. Metering them (C) cuts Winner's fit price by about ₹1,156 against B.
4. **Model defects that make A to C optimistic or wrong** (Founder's run to correct): (a) **skill 9 has no row in the estimator** (G9-6), so its cost is zero; (b) **Starter is charged 1.6 clips** a month by depth scaling although the plan says images only; (c) `u_a` ₹85 is below the low end of the cited avatar range (section 4); (d) the FX baseline and `u_i` are stale; (e) the add-ons P8, 18, 19 and 20 (Starter, Runner) carry no cost and no price here: **Pricing Console, Founder values**.
5. **Email sensitivity (E2):** each **1,000 emails** a month adds about ₹29 marked up at Azure's rate (₹13 at SES's), ×1.5 for the buffer = about ₹44 (₹20) of cost, and about **₹115 (₹52) to the fit price**, per owner. Plans need a send allowance before skill 15 is priced.
6. **FD-16 stands:** pilot owners are served without a customer price; the table above is the evidence for setting package prices after the pilot, and for choosing between lowering fixed cost (infra, boost), metering media, or raising prices. Lowering the floor breaks C-089.

## 11. Pack Changes The Chief Solution Architect Applies (not made here)

Pack and register files only; items for the Founder-served strategy files and the Thread Catalog are listed after the table and are not counted.

| # | File and section | Change |
|---|---|---|
| PC-1 | `dma-skills-wave-1-pack.md`, skill 0: goal measure and section 11 G0-5 | Insert the completeness and claims-checked definitions (1.1) |
| PC-2 | wave 1, skill 1b: section 11 G1b-2; shared gaps WG-5 | Insert the checklist, weights, formula, coverage rule (1.2) |
| PC-3 | wave 1, skill 1: section 11 G1-1, G1-5, G1-7 | Equal weights; evidenced rule; no domain bands (1.7) |
| PC-4 | wave 1, skill 13: section 11 G13-4, G13-5 | Three competitors; owner wording (1.7) |
| PC-5 | wave 1, skill 21: section 11 G21-4, G21-6 | Gate 90 and 60 days; upgrade as advisory section (1.5) |
| PC-6 | wave 1, skills P9 and P10: section 11 G9-6, G9-8, G10-5 | Wording, age check, 90-day reply window (1.7) |
| PC-7 | `dma-skills-wave-5-pack.md`, skill P7: section 11 GP7-6, GP7-8 | Site health definition (1.3); owner-hosted at launch (7.2) |
| PC-8 | wave 2 skill 12 (G12-2); wave 5 skill 11c (G11C-4); wave 4 skill CMP (GCMP-9) | One test-size rule (1.4) |
| PC-9 | `dma-skills-wave-3-pack.md`, skills 18 (D-18-5) and 19 (G19-3) | Portfolio and consistency definitions (1.6) |
| PC-10 | wave 2 skills 20 (G20-7), 9 (G9-2), P1 (G-P1-3, G-P1-6), 12 (G12-6), 10 (G10-6) | Crisis triggers, reworded rungs, frontier-call rule (1.7) |
| PC-11 | `dma-skills-wave-7-pack.md`: shared WG7-9; G16-4, G7b-7, G-LDS-4 | Customer-message windows, caps, reply-time targets (2) |
| PC-12 | `dma-skills-wave-4-pack.md` G15-7, WG4-10; `dma-executors-pack.md` section 4.7 and D-EML-3 | Email approval window 24 hours (2) |
| PC-13 | `dma-group-i-consent-policy-build-pack.md` section 13 | Rule-set content for customer quiet hours and caps; new deterministic "fair ask" check (2, 3) |
| PC-14 | wave 4, skill 6: section 11 G6-4, G6-5 | Review-ask rule; negative-review definition (3, 1.7) |
| PC-15 | wave 7 skill P5 (G7-5, G-P5-6); wave 4 skill B (GBF-4) | P5 owns the review ask (3) |
| PC-16 | `dma-group-m-credit-guard-build-pack.md` section 4.1; wave 1 WG-11; wave 5 WG5-12; wave 4 WG4-9; wave 6 WG6-13 and G8-2; executors 4.9 and 7.9 (D-MSG-4) | New unit names and bases (4) |
| PC-17 | `dma-executors-pack.md` sections 4.4 and 4.12 (D-EML-1) | Recommended provider, fallback, facts owed (5) |
| PC-18 | executors 6.4 fact 4, 6.12 D-BKP-1 and D-BKP-2; wave 4 P8 GP8-2, GP8-6 | Model A, Razorpay Technology Partner facts and questions (6) |
| PC-19 | wave 3, skills SP and OFR: section 11 candidate lines | Acceptance and conditions (7.1) |
| PC-20 | wave 4, skills CMP and AVL: section 11 candidate lines | Acceptance and conditions (7.1) |
| PC-21 | wave 6, skills SB, BR, PR: section 11 candidate lines | Acceptance and conditions (7.1) |
| PC-22 | wave 7, skill LDS: section 11 G-LDS-6 | HOLD and its revisit conditions (7.1) |
| PC-23 | wave 6, skill 8: section 11 G8-2, G8-8, G8-9 | Metered credits, no music, variants, Marathi voice hold (7.2) |
| PC-24 | `dma-group-k-scheduler-build-pack.md` section 15.1 | Google profile post cap and window (1.7) |
| PC-25 | wave 6 SB (GSB-5); pack M ladder rule (line "unless the plan marks the item simple") | Who marks simple, class rule (8.2) |
| PC-26 | wave 6 PR (GPR-1); pack E section 2 | Print presets as rule-set data (8.1) |

**Pack changes: 26.** Founder-served or Founder-action items (not counted): `skills-data.js` (act text for skill 6; Starter clip depth; candidate status), `cost-model.js` (skill 9 row, `u_i`, `u_a`, clip unit, FX), `go-no-go.html` rows, the Thread Catalog (C-091 registrations and the FX re-baseline), `dma-mesh-counsel-brief-draft.md` (merge CQ-BA-1 to CQ-BA-20), and the sequencing document table for the candidate decisions.

## 12. Decisions The Founder-In-Role Must Confirm

1. Confirm the score and threshold definitions of section 1 as launch defaults, including every number marked LD.
2. Confirm the send windows, frequency caps, 24-hour email window and reply-time targets of section 2 as launch defaults, and that the interim stricter set stays in force until counsel answers.
3. Confirm that review asks go identically to every eligible customer and that "ask happy customers" is retired.
4. Register the section 4 units under C-091 (names now, values after the cited facts and your choices) and re-baseline the FX.
5. Choose the E2 provider (recommended: Azure Communication Services Email, fallback Amazon SES Mumbai) and authorize the account only at a separate start.
6. Confirm Model A (the owner's own Razorpay account) and open the Technology Partner conversation yourself.
7. Record acceptance of BR, SB, SP, OFR, CMP, AVL and PR with their conditions, and the HOLD of LDS.
8. Confirm owner-hosted websites at launch and metered credits for clips, avatar and voice.
9. Confirm that the plan, not a skill, marks items "simple", and the class rule.
10. Engage counsel and merge CQ-BA-1 to CQ-BA-20 into the brief.
11. Decide how to close the floor gap (lower fixed cost, meter media, or set higher package prices after the pilot) once the model defects of section 10.3 point 4 are corrected.

## 13. Sources

| # | Source | Used for | Mark |
|---|---|---|---|
| 1 | support.google.com/contributionpolicy/answer/7400114 (Google Business Profile Help mirror: support.google.com/business/answer/7400114), read 2026-12-10, page undated | Review policy: incentives, selective solicitation, pressure, specific content | VERIFIED |
| 2 | directfeedback.net review-gating guide, 2026-09-04 | Same reading; private feedback alongside the same link | SECONDARY |
| 3 | developer.exotel.com calling-hours, 2024-02-01; msgclub.net SMS sending-time rules, 2026-11-22 | TRAI 9 to 21 and 10 to 21 bands | SECONDARY |
| 4 | nhimg.org bulk-sender guide 2026-10-27; ddmarc.com 2026-11-26 | Gmail, Yahoo, Microsoft sender rules | SECONDARY |
| 5 | learn.microsoft.com Azure Communication Services: email pricing (2026-09-23), privacy and data residency (read 2026-12-10, updated 2026-09-23), quota increase (2026-09-23), opt-out management (2025-04-16); azure.microsoft.com pricing page excerpt | ACS Email price, India geography, quota, suppression | VERIFIED |
| 6 | smtpedia.com SES pricing (2026-07-21); emercury.net (2026-03-31); docs.aws.amazon.com SES production access and quotas (excerpts); siriusstar.in AWS India (2026-05-24, 2026-06-30) | SES price, sandbox, tenants, Mumbai and INR billing | SECONDARY (docs excerpts VERIFIED) |
| 7 | msg91.com/in/pricing/email, crawled 2026-12-08 | MSG91 INR price and plans | VERIFIED (excerpt) |
| 8 | whichdevtool.com ZeptoMail (2026-07-01); bulkemailsetup.com (2026-11-18); G2 and emailsoftwareinsights Brevo (2026-04-29, 2026-11-03); stacklegal.eu (2026-10-04); the-power-of.ai (2026-11-15) | Exclusions: ZeptoMail terms, Brevo hosting and price | SECONDARY |
| 9 | razorpay.com/docs/payments/route (fetched 2026-12-10); razorpay.com/docs/partners (OAuth, fetched 2026-12-10; integration steps excerpt 2026-12-09); Linked Accounts (excerpt 2026-10-08) | Route eligibility and flow; Technology Partner OAuth | VERIFIED |
| 10 | onlineprintout.in (2026-10-17); printwithdg.in (2026-05-19); sacreative.store (2026-07-12); robosouls.com (2026-05-30); graphicdesigncourses.in leaflet (2026-10-16) and banner (2026-11-06); kavinarulraj.com (2026-11-15) | Print sizes and bleed | SECONDARY |
| 11 | morrisonkuhlsen.com two-proportions formula page; statstest.com sample-size guide (both undated) | Test sample size at 80 percent power and 5 percent significance | SECONDARY |
| 12 | Repository: `strategy/dma-brainstorm/cost-model.js`, `skills-data.js`, `package-design.html`, `pricing-screen-mockup.html`, `go-no-go.html` (WA5, RZ1 to RZ5, MD2, MD4, MD5); `dma-mesh-decision-record.md` (FD-2 to FD-7, FD-15, FD-16, FD-19, FD-22); `dma-mesh-counsel-brief-draft.md`; `dma-mesh-sequencing-analysis-and-decision.md`; `dma-executors-pack.md`; `dma-skills-wave-1` to `7-pack.md` (every section 11 and the shared gap tables); packs I, K, M, E; `dma-mesh-ba-image-vendor-2026-12-10.md`; `standards/business-architect.md` | Everything else | Read in repo |

## 14. Execution Note

No code, interpreter or Docker run was used; all arithmetic is by hand from the cited inputs (section 10 should be re-run in the Founder's cost-model run). Files written: this one only. One **stray read-only shell call** was made by mistake: a `wc -c` on four strategy HTML files to see their sizes. It changed nothing, ran no Python or interpreter, and wrote nothing; it nonetheless breached the instruction not to use bash at all, and I disclose it here. No git state was changed.
