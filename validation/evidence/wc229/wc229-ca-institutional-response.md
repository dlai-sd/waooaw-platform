# WC-229 — Constitutional Analyst institutional response (final institutional conformance)

> **Revision 3 integration note (PIE).** The Founder accepted the dispositions recommended on this response's determinations (WD-01 to WD-05, WD-07 to WD-09, WD-12, WD-19, WD-23, WD-27). The weekly-tranche control proposed in 1.4 (CFR-2) is replaced, as the Founder directed, by **intelligent exposure-based pacing** (WD-04, specification Part III CM-15). Instruments remain drafts; counsel placeholders remain.

Office: Constitutional Analyst (INST-002, Office 02). Status: **PREPARATION ONLY; every determination below is a proposed institutional determination for the Founder.** Nothing here amends or ratifies the Constitution, accepts an ADR (C-031), records a Founder decision, registers a price or authorises implementation, expenditure, deployment, publication, admission or activation.
Baselines: Revision 2 `f94320a4a02d4ef71f29f9a5431be0147faf861d`; EA `06eb64d8122ffcb429e3239300e7a69151d1022d`; CSA `8dfb2e2571a6af33544986bd87303690f5aff1e1`; CBA revision 3 `40fcfe55cf82955cc838b5e19aaf9180535b6ce3`. Branch `ib/229/dma-professional-competency-preparation`.
Companions: [proposed Founder instruments](wc229-ca-proposed-founder-instruments.md), [conformance register](registers/ca-conformance-register.csv), [author review](wc229-ca-response-author-review.md).

**Decision space used.** Claim production, confidence assessment, relationship mapping, contradiction detection and graduation recommendations (INST-002). The WC-065 legal-determination amendment (FA-044) is bounded to WC-065 PDR-065-07 and is **not** available for WC-229: I make **no legal determination**. Where law or retention periods decide the answer, the item is marked COUNSEL. I read the Constitution, GENESIS-level claims, `knowledge/` (claims, drivers, principles), ADRs, the lifecycle commercial policy, the published refund policy, the Founder Action record, and the WC-229 institutional artifacts. Facts about code are cited from committed records (the lifecycle policy names its code paths; the ledger SQL was read as a committed repository file). No other office is simulated.

## 0. Authority and precedence applied

| Rank | Source | Standing | Applied here |
|---|---|---|---|
| 1 | Constitution articles and Constitutional Floors (Art. IX Bill of Rights, Art. XI Floors, Art. VI ledgers); ratified amendments A-001 to A-005 and Amendment 002; Founder Resolutions recorded in `CONSTITUTION.md` (FR-001) | Ratified law. Only a new version of the Constitution authorised by the Founder may change a Floor (Art. XI). Amendments that reduce rights or alter Floors need A-001 governance (disclosure to all active customers, 90-day wait, prospective only, 90-day penalty-free termination window) | Art. IX "terminate ... immediately and without restriction"; Art. XI "no evidence in any ledger may be retroactively modified or deleted"; Art. VI Customer Evidence Ledger "owned by the Customer" |
| 2 | Ratified claims of type LAW and OBLIGATION (`knowledge/claims`) | Ratified; derived from rank 1; the chain says nothing below may contradict what is above (Art. XIV) | C-038, C-001, C-036, C-048, C-049, C-051, C-052, C-063, C-078, C-089, C-090, C-091, C-088 |
| 3 | Accepted architectural drivers and ADRs | Architecture level; must not contradict rank 1 or 2 | AD-014, AD-022, ADR-044, ADR-065, ADR-066, ADR-068, ADR-074 |
| 4 | Recorded Founder decisions of product policy (lifecycle commercial policy D1 to D5, 2026-11-25; the 60 percent margin of 2026-12-26; D6, D7) | Recorded decisions; they are **not** amendments and were not taken under A-001 | D2 is rank 4 |
| 5 | Proposed institutional decisions (CBA, EA, CSA responses and proposed ADR amendments) | Proposals; not in force | all WC-229 artifacts |
| 6 | Founder Actions, Resolutions and constitutional amendments still to be made | Founder only | section 5 |
**Rule used.** Under Art. XIV a lower artifact that contradicts a higher one is *presumed incorrect* until constitutional review decides whether it reveals an implementation defect or a constitutional deficiency. A later date does not raise a rank-4 decision over rank-1 or rank-2 law. A Founder decision does not become an amendment by being a Founder decision; it needs the amendment route.

## 1. Assignment A: M5 / FR-4 / FD-19 (termination and billing)

### 1.1 Constitutional determination
**D2 as recorded is not compatible with C-038 and AD-014. It is an implementation and policy defect (rank 4 against rank 2), not a constitutional deficiency.** Conform D2 to C-038; no amendment is needed to do so, because the change moves toward the Constitution. Reasons, each with its source:

| # | C-038 / AD-014 / Art. IX requirement | D2 as recorded (`lifecycle-commercial-policy.md`) | Finding |
|---|---|---|---|
| 1 | "Billing calculated on a strict pro-rata basis **from the moment of** pause or termination" (C-038); AD-014: a billing event "reflects the exact duration used — never rounded up to the nearest day, week, or month" | "Service ends at the paid period end" | Billing is rounded **up to the period end**: AD-014 breach |
| 2 | "No minimum periods, no penalties, no forfeiture" (C-038) | "No mid-period refund" of the unused prepaid fee | The paid period operates as a **minimum period** and the unused fee is **forfeited**; the C-038 Reviewer Notes state that "any billing model that charges for periods after a customer-initiated pause is a constitutional violation" |
| 3 | Art. IX: "the right to terminate any digital professional engagement **immediately** and without restriction" | The customer may *give notice* on any day, but the engagement continues to period end | The engagement does not end when the customer terminates it |
| 4 | C-038 covers "any individual Skill" and C-036: the customer may "hire, configure, pause, and terminate individual Skills" | D4: a **downgrade takes effect at the next period** | Removing a skill mid-period keeps billing for it: same breach, narrower scope |
| 5 | C-038: pause billing from the moment of pause | D1: unused pause days are **credited to the next invoice**, never refunded | Conformant **while a next invoice exists**; at termination an unredeemed credit must be paid out, otherwise it is forfeiture |
| 6 | C-034: Suspended means "paused with evidence preserved" | Policy: after failed-payment grace "the relationship is suspended and **its credit lapses**" | Suspension for non-payment is lawful, but lapse of an earned credit is forfeiture: **unresolved, COUNSEL** (section 1.4) |
What conforms: the customer may terminate on any day; no deletion of evidence; export for 90 days (C-038 "no forfeiture of work produced"; Art. IX portability); the service-failure carve-out refunding pro rata; Emergency Stop never bills (C-001). The published `legal/refund-policy.md` (v1.0, 2026-07-18) states the opposite principle in its section 1 ("pro-rata refund ... is a Constitutional Floor") and then contradicts it in 3.2 (cancellation "at the end of the current billing month"), 4.1 (no refund from day 16), and 3.4 (pause up to 3 months, against D1's 30 days). It is also non-conformant on the same points and needs counsel.
**Why the Founder decision does not prevail by itself.** D2 was accepted in a build session ("D1 to D5 accepted as proposed") as product policy; it cites no constitutional discovery and did not follow A-001, and A-001 requires the full governance route for anything that reduces a customer right. Treating D2 as authority over C-038 would be an unrecorded amendment of a customer right. The Founder keeps the power to amend, only by the A-001 route (section 5, alternative B).
**What this does not decide.** Whether the customer could lawfully agree to a *non-refundable prepayment* as a free election is a question of consumer law (COUNSEL); this determination only says the platform may not make it the default or the only path.

### 1.2 Required corrective action (proposed; Founder-reserved)
Withdraw and replace D2 by a Founder Resolution (text in the instruments file, Instrument 1). Content, in short:
1. Termination ends service at the instant the customer chooses (default: the instant of the request); the billing event carries that timestamp to the minute.
2. The unused prepaid fee, **pro rata to the minute**, is refunded to the original payment method by a credit note, with GST reversed in proportion (the tax treatment is COUNSEL and the tax adviser).
3. The customer **may elect**, at the same step, to keep service to the paid-period end with no further billing and no refund; the election is free, explained in plain words, revocable until period end, and never the pre-selected default.
4. No early-termination fee, minimum period or forfeiture; deliverables stay the customer's and exportable for 90 days; nothing is deleted.
5. A credit balance is **refunded as money at termination** and does not lapse on suspension (period for claiming a refund: COUNSEL).
6. Removing a skill is a termination of that skill with a pro-rata credit; a **next-period downgrade is a customer election**, never the only path.
7. The refund policy and the pause window are corrected by counsel to match.
No constitutional amendment is required for this instrument. A reduction of any of these rights later is an A-001 amendment.

### 1.3 Implications
| Subject | Determination | Owner |
|---|---|---|
| Pause, resume | Billing stops at the exact minute of pause; the unused fee is a credit, redeemable at the next invoice **or refunded at termination**; the 30-day pause limit (D1) needs counsel and must match the refund policy; Emergency Stop never bills (C-001) | CBA, PIE |
| Termination | Section 1.2; billing event timestamped; AD-014 event ledger unchanged | PIE, CSA |
| Prepaid periods | Pro-rata to the minute: refund = net paid fee × remaining minutes / period minutes, the same rule as AD-014; half-up per invoice (existing) | PIE |
| Refunds and credit notes | One credit note per refund, immutable, numbered without gaps (existing); the payment-processor fee is **not deducted from the customer's refund** unless counsel confirms a deduction is not a "penalty"; until then WAOOAW absorbs it as `REFUND_PROCESSING_COST` in the margin ledger | CBA, counsel |
| Unused professional capacity (base pool) | Capacity is a time-boxed part of the prepaid period: on mid-period termination the **fee** is refunded by time; unused PWU simply stop, they are not separately refunded; at period end unused PWU expire (CBA) | CBA |
| Top-ups | A top-up is a separate prepaid item consumed by use, not by time: the **unused part is refunded at termination** (price × unused PWU ÷ pack PWU); at period end it **carries over while the hire lives**, because each top-up funds its own cost cap (CBA section 19), so carry-over stacks no unfunded exposure. Expiry of a paid, unused top-up while the hire continues is a forfeiture question (COUNSEL) and is avoided by carry-over | CBA |
| Failed payment, grace, suspension | Suspension for non-payment is not a customer termination; it is lawful if evidence is preserved (C-034), the customer can still terminate, no charge accrues while suspended, and earned credits are not forfeited. Grace length stays the billing policy's | CBA, PIE, counsel |
| In-flight work and committed external costs | After the termination instant no new cost-bearing production starts (CBA-D11); work already produced stays the customer's and exportable; costs WAOOAW already committed are absorbed and recorded, never charged as a penalty; the owner's own third-party commitments (for example ad spend in the owner's wallet) are the owner's and WAOOAW helps cancel them but does not bill an exit fee | CBA, PIE |
| Entitlement WAOOAW cannot deliver | The remedy is fixed by the state of the work (CBA-D18) and never by WAOOAW's margin; at termination any owed entitlement is paid out as money, not carried as account credit | CBA |

### 1.4 Findings the Founder must see (cost of conforming)
1. **Burst-then-terminate exposure.** If a customer spends the pool in the first days and terminates, pro-rata refund returns most of the fee while the cost stays. Assumed-cost illustration (Starter, GST-exclusive net INR 4,237.29, cost cap INR 1,694.91): terminate on day 2 of 30 after the cap is fully used, retained revenue INR 282.49, loss INR 1,412.42. This is a realised shortfall caused by a lawful right (FD-18 reading), not a pricing-configuration breach, but it is an exploitable pattern. **Recommended control (product term, Founder-reserved, CFR-2):** capacity is released to the owner in proportion to elapsed time within the period (weekly tranches, with the on-demand reserve always available), disclosed in plain words; unreleased capacity at termination is part of the refund. Alternative: accept the exposure and record `TERMINATION_REFUND` shortfalls. Consequence of the control: the owner cannot burn the whole month's capacity on day one; DMA's monthly plan already paces the work.
2. **Cooling-off.** The refund policy's 24-hour full refund has the same exposure; counsel to confirm it is a legal requirement and not a policy choice.
3. **Credit lapse after suspension** is the one point where a lawful-looking rule forfeits money already paid: I recommend no lapse; the claim period is COUNSEL.
4. **Existing implementation.** The lifecycle policy says every rule is a tested code path (`LifecycleService._terminate`, `service_ends_at`, `finalize_terminations`, `suspend_expired_grace`). Conforming is an implementation change under a Work Contract (WC-172 territory), **outside WC-229's preparation**; WC-229's lifecycle story (P6.6) must not encode D2.

## 2. Assignment B: lesson text and customer-owned memory (CSA D1 / FR-C)

### 2.1 Determination
**The current arrangement is not conformant and requires an implementation correction. It does not require an ADR amendment, and CSA recommendation FR-C is not accepted.** Whole-relationship erasure is necessary but not sufficient.

Evidence (committed files):
- ADR-068 decision 7 (accepted 2026-12-21): "The ledger holds numbers and metadata; **any free text sits in a separate, erasable operational store** (ADR-044 proof/payload split)."
- ADR-044 (Accepted): proof and payload in separate stores; erasure wipes the payload and leaves the proof with an erasure timestamp; its payload store exists (`infrastructure/postgres/init/15-payload-store.sql`, schema `payload_store`, column `erased_at`).
- The WC-213 ledger migration's own header says "The ledger keeps metrics and ids, **not message text**", yet `business.ledger_lessons` carries `lesson_text` (up to 400 characters), `hypothesis` and `outcome` (up to 300 each) as free text, with `BEFORE UPDATE OR DELETE` append-only triggers; the only delete is the whole-relationship erasure function.
- C-078 (customer PII must be erasable; evidence preserved), C-063 (PII must be redacted from **all** storage), Art. VI (the Customer Evidence Ledger is owned by the customer and private), C-052 (fidelity and isolation).
The ledger rows are customer-scoped lessons derived from one relationship's results. They belong in the **Customer Evidence Ledger** (customer-owned, WAOOAW custodian), not the Professional Experience Ledger: ADR-068 decision 8 forbids pooling "even anonymised", which is stricter than Amendment 002 A002.2 and is the controlling rule for this ledger.

### 2.2 The distinctions you asked for
| Case | What the current table supports | Conformance |
|---|---|---|
| Complete relationship erasure | Yes: the erasure function deletes the rows and writes a deletion record | Conformant for this case |
| Selective erasure (one lesson, one fact, one end-customer's data in the text) | **No.** Update and delete are refused by the trigger; only the whole relationship can be erased | **Non-conformant** (C-078, C-063, ADR-068 decision 7) |
| Withdrawal of consent to learn | No record of consent state is read before a lesson is used; a withdrawn consent cannot be honoured without deleting the row | **Gap**: a consent check at read and an append-only suspension marker are required |
| Remove free text, keep lawful audit evidence | No: text and proof are one row | **Non-conformant**: the proof/payload split is exactly this case |
| Append-only integrity (Art. XI floor) | Yes, for the table as built | Preserved if text moves to the payload store, because the ledger row is then never updated; erasure acts on the payload |
| Superseded or contradicted lessons | Supported by the CSA model (a new referencing row; the active state is computed) | Conformant; **condition**: the text of a contradicted lesson is not retained longer than its audit purpose; the retention of superseded text is COUNSEL |
| Retention after termination | ADR-068 FD-21: relationship life plus 90 days, then erased; the lifecycle policy's export lasts 90 days | Aligned; confirmed by counsel (FD-21 stays open) |
| Customer-owned memory, WAOOAW custodianship | The customer owns the ledger (Art. VI) and has a portability right (Art. IX) | **Condition**: the lessons, their text and their supersession history must be in the evidence export; PIE verifies that the export includes them |

### 2.3 Required correction (implementation, not amendment)
1. Move `lesson_text`, `hypothesis` and `outcome` to the erasable operational store (ADR-044 `payload_store`, or an equivalent erasable store that PIE identifies if the existing WC-213 memory store already has one); the ledger row keeps `lesson_id`, kind, skill, applicability tags, a payload reference, a digest of the text, `created_at` and `erasure_status`. Whether a digest of short free text is itself personal data is COUNSEL.
2. Add selective erasure that purges the payload and writes a deletion record and an erased timestamp, never updating the ledger row.
3. Add consent and withdrawal: a lesson is read only while learning consent is active; withdrawal is an append-only marker; text is purged on request.
4. Keep the proposed supersession and chain mechanisms (section 2.4).
5. Add the lessons to the evidence export.
6. Add acceptance tests: selective erasure leaves proof and removes text; withdrawal stops use; export includes lessons; no new caller of `EraseRelationshipAsync` (WC-226 R032).
**Why not amend ADR-068 instead (CSA's option).** Accepting the current location would weaken accepted ADR-068 decision 7 and the ADR-044 pattern in order to match a migration that departed from them; it would leave C-078 and C-063 unmet for selective cases. An amendment is the wrong remedy when the accepted text is already conformant.
**Why this is not a WC-229 blocker for preparation.** WC-229 proposes new learning behaviour that writes lessons and applied-lesson citations; the correction should land before WC-229 adds new lesson free text (story P4.7). Existing rows need a migration plan (PIE); the correction is a Work Contract for the PIE, outside the preparation authorisation.

### 2.4 The reconciliation-chain and supersession model
**Constitutionally compatible, with conditions.** A linear append-only chain (one original reconciliation per prediction; corrections as successor rows; lessons superseded by new rows; active state computed) preserves the Art. XI floor that no evidence is retroactively modified or deleted, and C-052 fidelity. Conditions: (a) when a correction changes a score or a statement already shown to the owner, the owner is told of the corrected figure and the reason (C-002, C-049); (b) the EA text of ADR-068 Amendment 1 item 3 ("reconciled at most once, enforced by a uniqueness constraint") must be replaced by the CSA's original-plus-successors rule, or it would forbid legitimate correction (INV-13 amended); (c) the lesson-application record is evidence of what the professional used (C-052) and stays append-only; (d) an improvement is never claimed from a citation alone (C-002, C-049); (e) nothing in the chain moves customer-scoped data to another customer or to shared knowledge.

### 2.5 Interpretation recorded and counsel boundary
- **Internal interpretation (U-1):** Art. XI "no evidence in any ledger may be retroactively modified or deleted" is read, consistently with ADR-044 and with Amendment A-004 ("where law requires action inconsistent with a Constitutional Floor, the law prevails"), as protecting the **proof** of what happened; erasure of **payload** by the customer's lawful right or the retention schedule, with a deletion record, is not a retroactive modification of evidence. The whole-row deletion in the current erasure function is acceptable only for the relationship-erasure and retention-purge cases ADR-068 names. I recommend the Founder record this as an interpretive note (Instrument 3), not an amendment.
- **COUNSEL (not decided here):** DPDP roles (whether WAOOAW is processor or fiduciary for the owner's customers), the lawful basis for learning, consent wording and withdrawal timing, retention length and any legal-hold, whether a hash of short text is personal data, and retention of invoices and tax records (different obligations from lessons).

## 3. Assignment C: targeted conformance of the DMA specification

Full register: `registers/ca-conformance-register.csv` (each row: item, source, determination, correction, owner). Summary by the twelve items.

| # | Item | Determination | Key finding and required action |
|---|---|---|---|
| 1 | C-089 minimum margin and the 60 percent record | **GOVERNANCE ACTION** | FA-025 (2026-07-30) records **55 percent**; the Founder's 60 percent is unrecorded. C-089 says the percentage is "set exclusively by Founder Action and recorded in the Platform Procurement Ledger". Also, C-089 says price must "exceed the cost floor by at least" the percentage and defines the floor as the **marked-up** thread costs at the declared ration; the Founder decision is margin on **GST-exclusive revenue**. WC-027's `derive_price` already uses margin on revenue, but the GST basis and the markup treatment are not recorded. **Founder Action text in Instrument 2** (60 percent, definition, GST-exclusive basis, markup treatment, transition for existing price configurations). Until recorded the CBA numbers are provisional |
| 2 | No margin override | **CONFORMANT** | C-089: only a Founder Action may change the minimum; INV-06 and CBA-D08 hold. Condition: **promotional and coupon prices must pass the floor at configuration time** (C-089 "no ... promotional price"); the CBA test of list price before coupon is not enough |
| 3 | Entitlement protection at ceilings | **CONFORMANT WITH CONDITIONS** | Remedy by work state, independent of margin (CBA-D18), is right. Conditions: the owner is told plainly when work is withheld for the cap (C-049, C-051); owed entitlement is paid as money at termination; the default of credit applies only after the five-day choice |
| 4 | Lawful credits, absorbed overruns, shortfalls | **CONFORMANT, interpretation to be recorded** | C-089 governs price configuration; a lawful credit or refund after the fact is not a price set below the floor. Record the FD-18 reading in the Founder Action. Overrun is absorbed and recorded, never charged to the customer (C-090). Condition: the Winner pool must not exceed the credit-absorbable 641 PWU unless the Founder accepts a shortfall; shortfalls are reported to the Founder, never labelled compliant |
| 5 | D6, D7 and C-090 | **CONFORMANT WITH CONDITIONS** | C-090 extends to "standing top-up arrangements" and "auto-refill authorizations". The CBA derivation of top-up **contents at purchase** is fine for a one-off purchase shown before payment; for any standing top-up the contents or the price may change **only at renewal with 30 days' notice and recorded acknowledgment**. A measured value may lower an activity weight at once (customer-favourable); a **raised** weight or a **smaller pool** is a price change and follows C-090. The reduction of existing customers' allowances is a price change (already in D6) |
| 6 | Delegated autonomy, plan approval, external effects | **CONFORMANT WITH CONDITIONS** | Delegated reallocation stays inside the licensed authority (Art. XI); the 25 percent bound is a parameter. Conditions: an owner veto or pin is binding (C-036); nothing external executes without the existing approval and CE authority (C-001, C-043); **C-048:** DMA must not use its information advantage to push capacity or top-up purchases; a top-up offer states the evidence of need, the alternatives (re-prioritise, wait) and no pressure; **CFR-5** |
| 7 | Essential communication, continuity, fallback | **CONFORMANT, one interpretation open (U-2)** | C-051 requires capacity in the owner's language, at regular intervals and thresholds (CBA 18.1), no silent degradation (fallback disclosure, M7). C-051 also says "**emergency advisory and constitutional obligations ... are always exempted from resource budgets**". The CBA continuity design meters urgent advice against the continuity reserve. For DMA the open question is what counts as emergency advisory. **Recommended:** an unmetered platform-composed urgent path (safety, legal, account-compromise, crisis-escalation to a human) that never refuses for allowance exhaustion; its cost is a platform cost recorded in the ledger (CFR-4) |
| 8 | Customer-owned memory, learning, consent, retention, erasure | **NON-CONFORMANT (implementation)** | Section 2 |
| 9 | Admission, skill evolution, activation | **CONFORMANT WITH CONDITIONS** | C-088: the Billing Profile is an independent Founder gate, not delegable; admission and activation stay Founder-reserved (ADR-069 Addendum is proposed only). Art. XI: no professional may change its own constitutional responsibilities, so DMA reallocating capacity never changes its skill set. **Condition:** retiring, replacing or adding a skill preserves each hired customer's entitlement mapping (existing `legacyAliases`) and a new skill in an existing engagement needs the customer's scope confirmation (C-031 scope boundary, C-036); the Founder's "evidence-driven skill evolution" needs the governed mechanism and an institutional record, not a runtime decision |
| 10 | Competence claims, expertise, unsupported business types | **CONFORMANT WITH CONDITIONS** | C-049 (honest limits), C-037 (no outcome promise), C-048. CBA EX-1 to EX-10 satisfy it if EX-9 (unsupported business types declared in plain words before hire, not after) and EX-10 (no qualification claim before WC-228 gates) are binding. L4 presence is not competence |
| 11 | Thread Catalog, hold-only proxy | **CONFLICT UNLESS TYPED (U-3)** | C-091 makes the Catalog "the single authoritative record of all **cost-generating** activities". A hold-only proxy generates no cost. If it is entered as an ordinary thread it would enter the C-089 floor (which sums marked-up thread costs) and be counted with the real costs. **Determination:** do not enter it as a cost thread; record it as a Founder-authorised **WBE estimate parameter**, or, if the engine can price only from the Catalog, as an entry typed HOLD_ONLY and excluded from the floor and markup sums. C-091 also still applies to every real new thread (inspection, image, observation reads, storage, payment fee, judge calls, and later clip, voice, avatar): each needs a Founder-authorised entry **before** the cost is incurred, and a customer cannot be onboarded to DMA while one is missing |
| 12 | Proposed ADR amendments; 17-pillar register | **CONFORMANT WITH CORRECTIONS; NOT RATIFIED BY ME** | None of the proposed amendments needs a constitutional amendment. Required corrections: ADR-068 Amendment 1 item 3 (single-use prediction) replaced by the chain rule; Amendment 1 gains the free-text clause of section 2.3; ADR-066 Addendum item 14 gains the standing-top-up condition; ADR-074 Amendment 1 gains the emergency-advisory path (U-2). ADR acceptance is the Founder's (C-031). The 17-pillar register is a strategic record with stale statuses; it is **architecture and product structure, not a constitutional claim**: recommended route is derivation as a Design Principles appendix by the Chief Business Architect and ratification by the Founder; I only check conformance (CFR-7) |

## 4. Unresolved interpretations and governance actions

| Id | Item | Status | Needed |
|---|---|---|---|
| U-1 | Art. XI evidence floor versus erasure | Reading proposed (section 2.5) | Founder interpretive note (Instrument 3) |
| U-2 | C-051 "emergency advisory" for DMA | Open | Founder choice of the unmetered urgent path (CFR-4) |
| U-3 | Hold-only proxy in the Thread Catalog | Open | Founder Action typing (CFR-3) |
| U-4 | C-089 basis: margin on revenue against markup; GST-exclusive against final price; marked-up cost floor | Open | Founder Action text (Instrument 2) |
| U-5 | Whether a free election to keep service to period end without refund is lawful | COUNSEL | Counsel |
| U-6 | Existing price configurations (INR 999, 1,999, 3,499 at the 55 percent floor) against a 60 percent floor | Open | Founder Action transition clause; C-090 forbids raising a live price |
| GA-1 | Record the 60 percent floor (FA-025 supersession) | Founder Action | Instrument 2 |
| GA-2 | Withdraw D2; replace by Instrument 1 | Founder Resolution | Instrument 1 |
| GA-3 | Correct the refund policy | Counsel, then Founder | Counsel |
| GA-4 | Correct lesson-text storage | Work Contract (PIE) | Founder authorisation of the Work Contract |
| GA-5 | Ratify the pillar register as Design Principles | CBA derivation, Founder | CFR-7 |

## 5. Consolidated Founder-reserved constitutional recommendations

| Id | Decision required (only the Founder can make it) | Evidence | Recommended | Alternatives and consequences | Exact decision |
|---|---|---|---|---|---|
| CFR-1 | Withdraw D2 and conform termination to C-038 (M5, FD-19) | C-038, AD-014, Art. IX, Art. XIV, `lifecycle-commercial-policy.md` D2 | Issue Instrument 1 | **B:** amend C-038/Art. IX under A-001 (90-day disclosure, wait, prospective only, 90-day exit window): slow, reduces a customer right against the founding purpose, contradicts the published refund policy. **C:** rule that D2 satisfies C-038: not supportable on the text | Adopt Instrument 1: yes or no |
| CFR-2 | Pace capacity release in proportion to elapsed time | section 1.4 | Adopt; weekly tranches; reserve always available | Accept the burst-then-terminate exposure and record `TERMINATION_REFUND` shortfalls | Yes or no |
| CFR-3 | Type of the hold-only price proxy | C-091, C-089 | WBE estimate parameter or Catalog entry typed HOLD_ONLY excluded from floor and markup | Ordinary Catalog entry: risks double counting | Choose one |
| CFR-4 | Unmetered urgent path for emergency advisory | C-051, C-001 | Platform-composed unmetered urgent path; cost recorded as platform cost | Meter it inside the continuity reserve: breaches C-051 on its words | Yes or no |
| CFR-5 | C-048 guard on capacity and top-up advice | C-048, C-049 | Require evidence of need and alternatives in every top-up offer | None: C-048 is LAW | Confirm |
| CFR-6 | Record the 60 percent margin and its definition | C-089, FA-025 | Adopt Instrument 2 | Leave 55 percent: contradicts the Founder's own decision | Yes or no |
| CFR-7 | Route for the 17-pillar register and the EA's proposed ADR amendments | C-031, DP derivation | Derive as Design Principles (CBA), then ratify; accept amendments only after the corrections in row 12 | Ratify the register as a claim: it is not one | Approve the route |
| CFR-8 | Correct lesson-text storage | ADR-068 decision 7, ADR-044, C-078, C-063 | Authorise a PIE Work Contract (section 2.3) before WC-229 story P4.7 writes new lesson text | Accept the current location: leaves selective erasure impossible | Authorise or decline |
| CFR-9 | Interpretive note on Art. XI and erasure (U-1) | ADR-044, A-004 | Adopt Instrument 3 | Leave the reading implicit: each erasure design reopens it | Yes or no |
CBA CFD-1 to CFD-8 and EA FR-1 to FR-8 are not repeated; the constitutional status of each is in the register.

## 6. Exact corrections required

| Artifact | Correction |
|---|---|
| CBA response section 14 (lifecycle) | Replace the D2 and "unused PWU expire" and "credit lapses" text by Instrument 1; top-up carry-over and refund (section 1.3); remove "FD-19 pending" once ruled |
| CBA sections 8, 19 (top-up) | Standing-arrangement condition (item 5); carry-over; refund of the unused part at termination |
| CBA FD-18 and commercial model | Add cause codes `TERMINATION_REFUND` and `REFUND_PROCESSING_COST`; Winner pool not above 641 PWU unless the shortfall is accepted; coupons tested against the floor |
| EA ADR-066 Addendum 1 | Item 14 standing-top-up condition; item 11 references the recorded Founder Action; item 13 unchanged |
| EA ADR-068 Amendment 1 | Item 3 replaced by the chain rule (INV-13 as amended by CSA); new item: free text lives only in the erasable store; selective erasure and consent withdrawal |
| EA ADR-074 Amendment 1 | Emergency-advisory unmetered path |
| CSA solution design 5.2, 5.3 | Add the corrected-figure disclosure (2.4a); lesson-text storage (2.3) |
| CSA state specification 11 | Lifecycle states follow Instrument 1: termination at the customer's instant; election to period end; no forfeiture; capacity release pacing if CFR-2 |
| CSA test register | Add tests: selective erasure; consent withdrawal; export includes lessons; corrected-figure disclosure; termination refund to the minute; top-up carry-over and refund; urgent path unmetered; coupon floor test |
| Contract and ledger | Story P6.6 re-scoped to Instrument 1; story P4.7 depends on the lesson-text correction; **ledger digest unchanged in this commit**; PIE integrates and recomputes it |
| Spec T14, T16, T17 | As above; no PWU in owner language remains (CBA 18.1) |

## 7. Counsel and legal dependencies (nothing decided here)
Consumer-law position on the refund schedule, cooling-off and any free "keep to period end" election; GST treatment of refunds and credit notes; payment-processor fee treatment on refunds; DPDP roles, lawful basis and consent wording for learning; retention length and legal hold for lessons and ledgers (ADR-068 FD-21); personal-data status of a digest of short text; retention of tax documents; credit-claim period after suspension; rights and consent for likeness, voice and avatar (ADR-061 addendum, deferred).

## 8. Residual risks and verification limits
- I read committed repository text and no running system; the statement that D2 is implemented rests on the lifecycle policy's own claim of tested code paths and was not re-run.
- The loss illustration in 1.4 uses assumed costs; it is not a forecast.
- The claim that the improvement ledger is customer-scope rests on the committed migration and ADR-068; a later change would alter the ledger classification.
- I did not verify whether the evidence export already includes lessons.
- No instrument here is in force; each needs the Founder. The Constitution, the ADRs, prices and Founder decisions are unchanged by this commit.

Preparation only: no implementation, expenditure, deployment, publication, pricing change, admission or activation is authorised by this response.
