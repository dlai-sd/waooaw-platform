# DMA Mesh Decision Record (Founder Role, By Delegation)

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-mesh-decision-record.md` |
| Authoring office | Chief Solution Architect (Office 05), analysing in the Founder's role |
| Work Contract | WC-211 |
| Status | **FOUNDER DECISIONS BY DELEGATION.** On 2026-12-10 the Founder wrote: "you analyse it getting my founder shoes and document your proposal and proceed with it", having already written "i am good with your proposal to address such points" |
| Effect | Each decision below is recorded as the Founder's and is the working basis for the build packs. It is **reversible** by the Founder at any time, and each row says what would make me bring it back |
| Not covered by this delegation | An ADR (Enterprise Architect records it), the reading of a ratified claim (C-056), any legal opinion (counsel), edits to `ROADMAP.md` or Class 1 documents, real prices published to customers, any deployment, provider activation, spend or customer traffic. Those keep their own authority |
| Parent documents | [dma-platform-mesh-adr-requests.md](dma-platform-mesh-adr-requests.md), the build packs A, F, D, H, K, N |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 record ([EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) item 26) and the Business Architect batch 2 record ([BA batch 2](dma-mesh-ba-batch-2-2026-12-10.md) sections 2, 5 to 8 and 12): section 3.8 below records FD-26 to FD-34 **as taken in the Founder's role, pending his confirmation**. The Founder-only acts that remain are listed in section 4 (FA-10 to FA-18) |

## 2. How The Founder's Role Was Applied

Five tests, in this order, for every point:

1. **The owner's day.** A small local business owner gives the agent about two minutes a day. A rule that adds owner effort without adding trust is wrong.
2. **Trust first.** Nothing goes out in the owner's name without her seeing the exact version, at launch. Autonomy is earned after evidence.
3. **Cost and margin.** No metered thing without a catalogue entry and a basis; the 55% floor stays.
4. **Speed to proof.** Prefer the choice that lets a pilot owner see value on Demo soonest, with the least new machinery.
5. **Reversibility.** Prefer the choice that can be changed after the pilot without a migration.

## 3. Decisions

### 3.1 Decisions already taken (carried)

| # | Decision | Date |
|---|---|---|
| FD-1 | REQ-01: Professional Runtime is the only caller of DMA; DMA asks through a tool loop | 2026-12-10 |
| FD-2 | REQ-05: the included boost is treated as inside C-056 for segregation, visibility and read access; the wallet and 10% fee only for a top-up the owner chooses | 2026-12-10 |

FD-2 binds the design as a working rule. Its constitutional reading is still the Enterprise Architect's and counsel's to confirm; until then boost executors are not built. **FD-27 (section 3.8) refines it:** the one wallet model of the Enterprise Architect's batch 3 record.

### 3.2 Approvals

| # | Point | Founder-view analysis | Decision | Revisit when |
|---|---|---|---|---|
| FD-3 | Exception-only approval (REQ-10) | Approving everything protects trust but costs time; the digest keeps it near two minutes. Auto-approval changes what the Constitutional Engine accepts, so it should not be first | **Not at launch.** The owner approves every consequential item through one daily digest. Design a later `STANDING_RULE` approval for named low-risk types only (answers inside the approved price list, reminders from an approved template). **Never eligible:** first message to a new contact, anything with spend, any claim about results, any media of a real person, any boost change. Evidence is bound to the rule version, revocable by the owner, with a weekly review line | Pilot owners average more than 5 minutes a day approving, or more than 70% of approvals are accepted unchanged |
| FD-4 | Approval window | Offers and prices change in days; a 24-hour window matches the worked cases | **24 hours** for posts and replies; **72 hours** for a campaign brief or content calendar; set per plan | Pilot shows owners approving late in the evening |
| FD-5 | Who may approve | Many owners have an assistant; the Decision Space already names delegates | **Owner plus one named delegate** the owner invites; the timeline shows who approved | A pilot owner asks for more |

### 3.3 Owner alerts (policy PG-24, as built)

| # | Point | Founder-view analysis | Decision | Revisit when |
|---|---|---|---|---|
| FD-6 | Quiet hours | The policy is built and tested; a second rule set would confuse owners | **23:00 to 06:00 India time** stays. Owner hours become an optional per-owner preference later | Owners complain of night messages |
| FD-7 | Does the daily digest count against the 30 a month | One WhatsApp message to the owner costs about ₹0.115 as a utility message and about ₹0.86 as a marketing message (cost model placeholders); a digest only on days with items is at most 30 a month, about ₹3.5 as utility or ₹26 even if priced as marketing, inside a plan's cost model (corrected on review: the first draft used the marketing rate) | **It counts** as a normal alert. It is sent on WhatsApp **only on days with at least one waiting item**, always in the portal. No change to the 30 | Counted alerts exceed 25 a month for a pilot owner |
| FD-8 | Weekly note on WhatsApp | `INFORMATION` is portal-only by policy; an extra weekly message adds cost and noise | **Portal only.** The weekly summary line is **appended to the digest** on days a digest is sent, so there is no extra message | Owners say they do not open the portal |
| FD-9 | Language | Owners think in Marathi, Hindi or English; WhatsApp needs an approved template per language | Language comes from the profiling conversation; **three templates (digest, urgent, repair) in English, Hindi and Marathi** are submitted for approval; fallback English | Template approval is refused or slow (Founder action: submit templates) |

### 3.4 Gateway, skills and money

| # | Point | Founder-view analysis | Decision | Revisit when |
|---|---|---|---|---|
| FD-10 | Gateway form (REQ-02, [ADR-063](../../../adr/ADR-063-platform-tool-gateway-form-and-executors.md) PROPOSED) | Fewest moving parts; every external call already passes the gateway library | **Keep the library form** (no sixth service). Observation tools run in Professional Runtime through it; media jobs run in AI Runtime beside inference; **executors are `ICustomerConnectionInterface` operations in Business Platform, not gateway tools** (corrected by the Enterprise Architect) | Latency or isolation needs force a service |
| FD-11 | Kill switch (ADR-063) | The Founder must be able to stop one skill or one customer at once | **Business Platform data per skill and per relationship, toggled from the Founder operations area, not a deployment setting**; checked by Professional Runtime before invoking, at every loop step and at dispatch; **fails closed**; takes effect within one invocation | None |
| FD-12 | Token custody | The custody experiment is running and hides the answer behind one interface | **Keep Key Vault behind `ICustomerConnectionInterface`** through AO-M1; callers see only the interface; decide the vault after the first Demo runs | AO-M1 review |
| FD-13 | Skill catalogue authority (REQ-03) | Two catalogues invite drift | **The adapter manifest is the source**; the Business Platform table holds the copy admitted at assignment | Enterprise Architect finds a gap |
| FD-14 | Skill completion kind (REQ-11) | Skills need models outside a conversation reply | **Approve** the second operation kind with composed, versioned layers and one-tier fallback. Layers L1 and L2 are the Founder's; L3 the domain owner's (the Founder until one exists); L4 drafted by the skill owner, **released only after the replay set passes** | A layer change causes a replay regression |
| FD-15 | Top-up and allowances (REQ-04) | The Founder already fixed a top-up of 25% of the monthly hire price and allowances from the reverse estimate plus 50% | **D7 prevails** over the old unit-priced top-up table, which stays an internal cost reference only. Every metered unit gets a Thread Catalog entry **before** it is enabled | Pilot costs differ from the estimate by more than 25% |
| FD-16 | Price against the 55% floor | The candidate prices do not meet the floor; lowering the floor breaks C-089 | **Keep the floor.** Pilot owners are named and served as a concierge pilot **without a customer price**; package prices are set after the pilot from measured cost. No price is published by this record | Pilot cost data is in |

### 3.5 Rules, data and privacy

| # | Point | Founder-view analysis | Decision | Revisit when |
|---|---|---|---|---|
| FD-17 | Policy order (REQ-06) | Two authorities need an order | **Group I runs before the owner sees an item; the Constitutional Engine is final at execution; the stricter verdict wins and is stored with the digest.** If either is down: held for the owner, nothing sent | A real disagreement appears in a replay |
| FD-18 | Rule-set owners (D8) | The Founder and the domain owner own the rules; counsel advises | **Founder:** claims and voice; **domain owner (the Founder until named):** the domain pack. Versioned, each verdict names the version | A domain owner is named |
| FD-19 | Legal readings pending counsel | No counsel is engaged; the safe default must not depend on one | Until counsel answers, apply the **stricter reading**: visible AI label on generated media; the first reply says it is an assistant; no real person's likeness or voice without written, revocable consent; **review replies and comment replies are proposals the owner approves, never automatic**; no cross-customer data | Counsel advises otherwise |
| FD-20 | Contact data (REQ-07) | A business's customers' data needs the tightest boundary | **A new Business Platform aggregate per relationship, beside the workspace**, with row security by relationship; contacts merge automatically only when the person typed the link herself (D11); erasure on request | ADR-057 is accepted and changes the base |
| FD-21 | Retention | C-056 gives 90 days after termination for ad data; Google limits derived data to 30 days | **Per customer, for the life of the relationship plus 90 days**; raw Google-derived data 30 days; derived numbers kept with their date and source; public benchmarks only for comparison; counsel to confirm | Counsel advises |
| FD-22 | Cross-customer learning | Conflicts with Meta and Google terms and with C-056 and C-048 | **Never.** Each skill learns from the customer's own results and public sources | None |

### 3.6 Launch defaults for the build packs

These are placeholders the packs named. They are **adopted as launch defaults for Demo and the pilot** and measured in the replay and the pilot:

| Setting | Value | Pack |
|---|---|---|
| Tool loop steps per invocation | 6 (hard maximum 12) | A |
| Continuation size | 65,536 bytes | A |
| Daily cap per channel | 2 Instagram posts, 1 Facebook post | K |
| Publishing quiet window | 22:00 to 08:00 in the business's time zone (India default) | K |
| Gap between posts on one channel | 30 minutes | K |
| Retry delay (non-spending only) | 5 minutes, once | K |
| Connection health cache | 60 seconds | H |
| Model call ceiling | 30 seconds | D |
| Approval window | 24 hours (72 for briefs and calendars) | F |

### 3.7 Found while writing batch 2: two approval lifecycles already exist

Reading the code for pack G showed that the platform has **two built lifecycles** that the packs A to N had not reconciled: the
**Agent Operation** of WC-174 (AO-M1), where the owner sees calendar items with versions, approves a version, schedules and
publishes (`AgentOperationService`, `ApproveAsync`, `MoveAsync`, `PublishAsync`, states `PROPOSED`, `DRAFT`, `APPROVED`,
`SCHEDULED`, `PUBLISHED`, `PUBLISH_FAILED`), and the **real-work artifact** of WC-170 (`RealWorkArtifactService`, CE
`ArtifactBindingEvaluator`). `AgentOperationService` has no reference to real work. The owner lives in the first; Constitutional
Engine binding lives in the second.

| # | Point | Founder-view analysis | Decision | Revisit when |
|---|---|---|---|---|
| FD-23 | System of record for DMA content (**corrected by the Enterprise Architect session of 2026-12-10, REQ-12**) | The owner already knows the calendar screens. A second place to approve would double her work and break trust. But a constitutional record must be a decision the owner actually made about an exact artifact; a standing permission set before any artifact exists is not one (C-023, DC-3) | **The Agent Operation item is the owner's one record.** A DMA proposal becomes an item through the agent intake `ProposeAsync`. **Act 1:** she approves a version (`ApproveAsync`); in the same act the platform creates the WC-170 artifact from exactly what will be sent, computes the digest and records `APPROVAL` through the decision service. **Act 2:** she (or a named delegate) confirms **this** artifact on **this** account and time at scheduling or publish-now; that records `SCOPE_CONFIRMATION` bound to the digest, the Decision Space version and the target. `PublishAuthority` stays a **permission gate**, never evidence. A slot the system proposes is a proposal until she confirms it, one tap or a batch from the digest, so her day stays about two minutes. A system actor may trigger a publish only for a slot that already has both records. (First draft derived scope from `PublishAuthority`; the session **rejected** that part.) | A later standing scope grant is considered only with REQ-10 and pilot evidence |
| FD-24 | Where publishing is allowed | AO-M1 limits publishing to test accounts through `PublishSandboxOnly` and `SandboxAccountIds` | **Keep the sandbox limit** until the Founder lifts it for a named pilot owner; no executor bypasses it | The Founder names a pilot owner for live publishing (FA-3) |
| FD-25 | Graph API version (REQ-08) | **Founder direction, 2026-12-10, not delegated** | Use the latest stable version as of today (**v27.0**, introduced 2026-11-04) and keep it a setting (`graph_api_version`, no default in code) so a newer version is adopted by a settings change only | Demo proof fails: fall back to v25.0 |

REQ-12 was **answered on 2026-12-10** by the Enterprise Architect single-pass session
([dma-mesh-ea-decisions-2026-12-10.md](dma-mesh-ea-decisions-2026-12-10.md)): accept with conditions C1 to C12, with the
publish-authority scope mapping rejected (see FD-23 above). No ADR-062 is needed. Hardening changes CE-1 to CE-3 to the
Constitutional Engine need their own Work Contract; **CE-2 must land before the sandbox limit (FD-24) is lifted.**
REQ-13 was answered the same day as **ADR-061 (PROPOSED)**: Azure AI Content Safety in `southindia`, a library in AI Runtime;
Founder acceptance required.

### 3.8 Decisions from the Enterprise Architect batch 3 and Business Architect batch 2 records (2026-12-10)

**Taken in the Founder's role, pending his confirmation**, on the same basis as the rows above: reversible, with the Enterprise Architect's and the Business Architect's reasoning as the analysis. Each row names what would reopen it. Nothing here accepts an ADR, reads a claim, gives legal advice, publishes a price or authorizes a purchase, a deployment or spend; the acts only the Founder can do are FA-10 to FA-18 in section 4.

| # | Point | Reason | Decision | Revisit when |
|---|---|---|---|---|
| FD-26 | Acceptance state of ADR-069, ADR-070 and ADR-071 | An ADR cannot be self-accepted (C-031): the Enterprise Architect drafted three ADRs on 2026-12-10, so the packs need one citation form until the Founder answers. ADR-069 (executors E1 to E5, addendum 1 to ADR-063), ADR-070 (the conversation layer, REQ-14) and ADR-071 (closed proposal kinds and stable skill ids) are the basis of the packs A, D, F, G, H, I, J, O | All three are cited as **"PROPOSED, taken in the Founder's role"** pending his confirmation. He accepts, amends or rejects each on its own (batch 3 Q1). **Decision 6 of ADR-069** (the safe-direction pause while the Constitutional Engine is unavailable) is severable and needs his separate acceptance: until he decides, the **stricter rule stands** (no provider call without a CE decision, including a pause) and the provider-side cap plus the alert bound the exposure. This resolves the "pause carve-out when decided" of batch 3 item 26 as **not yet decided** | The Founder accepts, amends or rejects an ADR, or declines decision 6 |
| FD-27 | One wallet model for the boost (batch 3 section 3.10) | ADR-026 builds a customer-funded wallet, Invoice 2 and a 10% fee; the register (2026-12-09) grades that wallet NO for "customer pays nothing"; FD-2 keeps a wallet for a top-up the owner chooses; C-056 duty 1 needs spend traceable to one customer's wallet. One model satisfies all while no customer money is held | The customer's Ad Spend Wallet **record** stays as the C-056 segregation instrument. The included boost is typed WAOOAW-funded **`GRANT_INCLUDED`** entries (no cash value, not refundable, not transferable, lapse at period end), spent first, no fee, no invoice. The **customer-funded top-up, Invoice 2 and the 10% fee are dormant**: not offered, not opened, not enabled, until the Founder decides after the chartered accountant's and counsel's advice. The wallet record holds no customer money until then. A credit top-up never funds ad spend and ad spend never buys units. **Contingent on the Founder's acceptance of the batch 2 reading (FF-2); one confirmation is routed to him (Q2)** | The Founder prefers to retire the top-up outright (ADR-026 sections 2 to 4 are then superseded by an amendment and the grant model still stands), or the accountant or counsel advises otherwise |
| FD-28 | Approval class for offers and emails (BA batch 2 section 2; refines FD-4) | Offers and prices change in days (FD-4, WG3-12, WG4-10); the executors pack already defaults to 24 hours; a 72-hour working value for an email send (wave 4 G15-7) lets an old yes stand | **24 hours for an offer and for every email send**; a Winner email sequence plan keeps the 72-hour plan window, but each send is approved separately and re-checks the offer at dispatch (`offer.terms`). It is a launch default (LD) until the Founder names a window (batch 3 Q4, routed to him) | The Founder names another window, or pilot owners approve late |
| FD-29 | Candidate skills (BA batch 2 section 7) | All eight are already inside the cost model's totals; the verdict rests on value, cost and the conditions of section 7.1 of the record; candidate status is the Founder's | **ACCEPT WITH CONDITIONS:** brand identity kit (BR), storyboard and preview (SB), screenplay writer (SP), offer and pricing advisor (OFR), campaign manager (CMP), availability planner (AVL), print collateral (PR), each with the conditions of BA section 7.1 (no AI-made logo until counsel answers; text scripts only; the owner's figures only; the boost part waits for the memo and counsel; files handed over with no release before a print-export route exists; the other conditions of that section apply). **HOLD: local lead sources (LDS)** until a directory's terms or an email-forward intake is verified, counsel answers CQ-BA-17, the P4 and skill 6 chain exists and a response-time measure exists on a real channel. This records the acceptance the Founder-in-role is asked to confirm (BA section 12, item 7) | The Founder rejects a candidate, or the LDS revisit conditions are met after the pilot |
| FD-30 | Owner-hosted websites, and metered clips, avatar and voice (BA batch 2 section 7.2) | No hosting or domain mechanism exists and `website.publish` is "not first"; no hosting cost is in the cost model; clips, avatar and voice are the largest cost lines of Winner and the plan text for Starter says images only | **Websites: the owner holds the domain and hosting; WAOOAW does not host at launch** (it delivers the audit, a ranked fix list and approved change packages the owner applies); "WAOOAW hosts" is revisited only after counsel on hosted-content liability (CQ-BA-18) and a hosting unit. **Clips, avatar and voice are metered credits, not included allowances; images stay included; Starter has no clips; no music is promised or generated; the Marathi voice vendor is on HOLD** until the register's Marathi test is run (any voice needs a native-speaker check and the owner's approval of a spoken sample) | Counsel advises on hosting liability, or the Founder chooses another allowance model after the floor decision |
| FD-31 | Who marks an item "simple" (BA batch 2 section 8.2) | Skills must not pick their own cost gate; the sketch rung is a text rung, so skipping it saves owner effort, not media cost | **The plan, never a skill, the model or the owner at run time.** The Business Architect defines the class rule (LD: a single still image, no person-like figure, no text-heavy layout, made from an approved brand-kit template or an approved earlier image, one variant); the **Founder sets which classes are simple per plan in the Pricing Console**; the ladder guard reads it. Clips, avatar, voice, any person-like image, ad creative, print pieces and more than one variant are never simple. The sketch rung is skipped; preview and final remain | The Founder changes the class rule or the plan setting |
| FD-32 | Email provider for executor E2 (BA batch 2 section 5) | One cloud, one bill and managed identity (ADR-010), India data location, managed suppression and one-click tooling; the price gap to the alternative is rupees per thousand emails | **Recommendation, not a purchase:** Azure Communication Services Email (India geography) as the primary; **Amazon SES Mumbai** as the fallback behind the same `IEmailProviderClient`, its registry row disabled. Condition: Microsoft confirms **in writing** that third-party marketing sending from owners' domains is allowed and grants the quota. The first build stays on a fake client; no account is opened; registering the `email.message` unit follows the choice | Microsoft's answer or a pilot deliverability test is negative; counsel's answer on processing location (CQ-BA-10) |
| FD-33 | Merchant model for E4 and skill P8 (BA batch 2 section 6) | WAOOAW must stay outside the flow of funds; a WAOOAW-held collecting account is a payment-aggregator exposure the executors pack calls a stop | **Recommendation pending counsel and Razorpay's written answers:** **Model A**, the owner's own Razorpay account connected by the owner through Razorpay's Technology Partner OAuth; the owner is merchant of record. First build on a fake client; pilot only with an owner who already has an **activated** account. If Razorpay will not enrol WAOOAW or the scope cannot create payment links, P8 runs **without payment** (the owner collects; "paid" is recorded only on her confirmation). Model B is not recommended; Route (Model C) only if turnover and counsel allow. `counsel_status` stays `NOT_REVIEWED` (CQ-BA-5, CQ-BA-6, CQ-BA-7) | Razorpay or counsel answers negatively, or the Founder chooses another model |
| FD-34 | Interim consent rule for a business's own customers (batch 3 section 3.9) | No ratified claim names end-customer consent; ADR-057 is a single-workspace ADR and is not a consent record; the skill packs need one citable text | The **interim rule** of eight points is the cited text: live purpose-specific consent entry rechecked at dispatch; a customer-initiated chat gives reply-only consent; STOP revokes marketing within minutes and survives erasure as a keyed hash; an imported list or a declaration is not consent; no automatic send; every consent-dependent rule `NOT_REVIEWED` with the stricter default; the first reply says it is an assistant; no use of a customer's own content, face, voice or words without a platform-supplied written revocable consent reference (default: no use). Cited as **"interim rule, ADR-067 and ADR-068, PROPOSED; FD-19"**, never as law and never as ADR-057 (full text: pack I section 4.5). A **claim** on end-customer consent is the Founder's act, which the Enterprise Architect recommends he consider **after counsel's first answer** (batch 3 Q3) | Counsel answers, or the Founder proposes a claim |

## 4. Founder Actions That Cannot Be Delegated

| # | Action | Why it stays with the Founder |
|---|---|---|
| FA-1 | Engage counsel and send the one brief (labels, likeness, DPDP, retention, WhatsApp AI clause, review automation, tax of an included boost, and the reporting procedure for the reportable class of C-061, items L-1 to L-6 of the session record) | Legal advice must come from qualified counsel |
| FA-2 | Submit the nine WhatsApp templates (three templates in three languages) | Meta account action |
| FA-3 | Choose a pilot owner with a verified Google profile older than 60 days, and two further pilot owners; lift the sandbox limit for her only after CE-2 has landed | Relationship and consent |
| FA-4 | Start any Demo deployment, provider connection, spend or customer traffic, including the small test spend on the Azure Content Safety resource | Authority boundary of PROJECT_STATE |
| FA-5 | Ask the Enterprise Architect to record REQ-01, 02, 03, 04, 05, 06, 07, 10 and 11 as ADRs or references; accept or amend ADR-061 | ADRs need the Enterprise Architect office |
| FA-6 | Register the Thread Catalog units `media.scan_image`, `media.scan_text`, `media.scan_waste` (C-091) | Founder-set rates |
| FA-7 | Name the designated officer for the reportable class (the Founder until named) | Accountability |
| FA-8 | Apply to PhotoDNA Cloud Service and, as an alternative, the Google child-safety toolkit; qualification is not assured and uploads depend on it | Applications are the Founder's |
| FA-9 | Ask the Business Architect to re-confirm the first image vendor, price and region (the register's GO for Imagen 4 Fast looks stale) and update the Go / No-Go register | The register is Founder-served |
| FA-10 | Accept, amend or reject ADR-069, ADR-070 and ADR-071, each on its own, and decision 6 of ADR-069 (the safe-direction pause) separately (batch 3 Q1) | An ADR cannot be self-accepted (C-031); FD-26 only fixes how the packs cite them |
| FA-11 | Confirm the one wallet model: the customer-funded top-up, Invoice 2 and the 10% fee stay dormant until the accountant's and counsel's advice, with the included boost as grant entries (batch 3 Q2, FF-2 of batch 2) | A constitutional reading and a commercial choice (FD-27) |
| FA-12 | Engage counsel and merge CQ-BA-1 to CQ-BA-20 into the brief (extends FA-1); consider proposing a claim on end-customer consent after counsel's first answer (batch 3 Q3) | Legal advice and a claim are the Founder's acts (FD-34) |
| FA-13 | Register the Thread Catalog units of pack M section 4.1a (including `email.message` and the Google connected reads), set their values in the Pricing Console and re-baseline the FX (extends FA-6, C-091) | Founder-set rates |
| FA-14 | Choose the E2 email provider and authorize the account at a separate start (recommended Azure Communication Services Email, fallback Amazon SES Mumbai; FD-32) | A purchase and a provider contract |
| FA-15 | Open the Razorpay Technology Partner conversation himself, name the pilot owner and confirm Model A (FD-33) | A conversation and a contract only he can hold |
| FA-16 | Authorize the Google Cloud project and the OAuth verification to start when the Google connection is demonstrable on Demo, and take the custody keep-or-exit decision before any live Google token (batch 3 Q6) | Provider account, spend and custody |
| FA-17 | Authorize the Temporal Cloud account and namespaces and accept the usage-based premise before UAT (batch 3 Q7); name the approval window for an offer and an email (Q4); say whether one named delegate is enough for an agency's staff or keep skill 18 out of the launch (Q5) | Spend, the approval window and a launch scope |
| FA-18 | Confirm the Business Architect's launch defaults (scores, thresholds, windows, caps), the candidate-skill acceptance (FD-29), owner-hosted websites and metered media (FD-30), the plan-marks-simple rule (FD-31), and decide how to close the floor gap once the cost-model defects are corrected (BA batch 2 section 12) | Business values and the margin floor (FD-16) |

No decision of section 3.8 authorizes a purchase, an account, a deployment, spend or customer traffic: those stay FA-4.

## 5. What Proceeds Now

**ADR numbers (all PROPOSED, 2026-12-10, awaiting the Founder):** FD-1 → ADR-062; FD-10, FD-11, FD-12 → ADR-063; FD-13 → ADR-064; FD-14 → ADR-065; FD-15 → ADR-066; FD-17 → ADR-067; FD-20 → ADR-068; FD-23 and the scanner → ADR-061. **Batch 3 (2026-12-10, PROPOSED, taken in the Founder's role, FD-26):** executors E1 to E5 → ADR-069; REQ-14 the conversation layer → ADR-070; closed proposal kinds and stable skill ids → ADR-071. FD-2 is read in the EA memo (`dma-mesh-ea-batch-2-2026-12-10.md` section 4), pending acceptance and counsel. Exception-only approval (REQ-10) is deferred.

With these decisions the groups that waited on them can be written: C (observation), G (executors, Instagram publish first), M
(credit guard on the WC-170 spend chain), I (consent and policy), E (media), and J, B, L (inbox, context, ledger). They are WC-211.
Boost executors stay held for FD-2's constitutional confirmation.

## 6. Author Review

Each decision was checked against its source: the policy contract (FD-6 to FD-9), the WC-170 lifecycle (FD-3 to FD-5), the
custody decision (FD-12), C-056 and the Founder decisions D1 to D15 (FD-2, FD-15, FD-16, FD-21, FD-22). No decision lowers a
constitutional floor, publishes a price, or authorizes spend or deployment.
