# WC-229 — Founder decision package (consolidated)

**Status.** Prepared by the Platform IT Expert for the Founder. **Preparation only.** Every recommendation below is an institutional proposal. Nothing is decided, signed, ratified, recorded, priced, built, spent, deployed, published, admitted or activated by this document. The contract, its ledger digest, accepted ADRs, the Constitution, the Procurement Ledger and existing prices are unchanged.
Baselines on `ib/229/dma-professional-competency-preparation`: Revision 2 `f94320a4a02d4ef71f29f9a5431be0147faf861d`; EA `06eb64d8122ffcb429e3239300e7a69151d1022d`; CSA `8dfb2e2571a6af33544986bd87303690f5aff1e1`; CBA revision 3 `40fcfe55cf82955cc838b5e19aaf9180535b6ce3`; Constitutional Analyst `3f20a2b5230cd3a59f1c6b70918d17e55654e104`.
Companions: [register](registers/founder-decision-register.csv), [crosswalk](registers/founder-decision-crosswalk.csv), [draft instruments](wc229-proposed-founder-instruments-consolidated.md), [integration plan](wc229-final-integration-plan.md), [author review](wc229-founder-package-author-review.md). The decision blocks below are generated from the register by `scripts/professional_evaluation/wc229_founder_package.py`; edit the register, not the blocks.

## 1. What you are asked

There are **44 canonical decisions** (WD-01 to WD-44). Each historical decision identifier from the original FD register, the EA, CSA, CBA and Constitutional Analyst lists maps to exactly one canonical identifier (or is marked duplicate, superseded, already decided, renamed, rejected or an institutional answer), so no matter is asked twice. The crosswalk has one row per historical identifier.

- **Decide now (the record is sufficient):** see "Decisions by timing" below, rows NOW and NOW_PLACEHOLDER. A placeholder means the principle is decided now and one value, period or treatment is filled after the read-back or counsel; it is never guessed.
- **Decide after evidence:** AFTER_READBACK (the read-only read-back, WD-39) and AFTER_COUNSEL (counsel, WD-43).
- **Authorise a later Work Contract or increment:** WORK_CONTRACT_GATE.
- **Future gates (not needed to close preparation):** GATE: spend, vendor, reviewers, pilot, Winner, activation.
- **Implementation execution methodology is an instruction, not a decision.** The Founder-directed method for executing the authorised scope (strategic plan before code, consolidated workstreams, requirement-level accountability, consolidated Docker testing, qualification only after deterministic gates) is recorded in the integration plan, sections 8 to 11. It asks nothing of you and authorises nothing.
- **No established Founder decision is reopened.** The fee range, the 60 percent minimum margin (its recording and definition remain), optimise across skills, no assumed ad spend, D6, D7 and ADR-068 retention stand. Where I found a conflict (D2 and D4 against C-038 and AD-014) the Constitutional Analyst's determination is the basis.

## 2. Where a later determination supersedes an earlier proposal

| Earlier proposal | Superseded by | Effect |
|---|---|---|
| CBA: fixed INR 865 top-up for 50 PWU | D7 (EA M2): price 25 percent of the monthly hire, contents derived (CBA revision 3) | WD-11 |
| CBA: owner told "N units of work capacity" | Plain operational language (C-051; EA M1; CBA 18.1) | Spec wording |
| CBA: three image attempts | Two automatic attempts (EA M4); image weight 4 | WD-13 |
| CBA: "lowest compliant model tier" for continuity | AD-022 tier rule with fallback disclosure (EA M7) | WD-18 |
| EA: prediction reconciled at most once | CSA: one original reconciliation plus successor corrections (INV-13 amended) | WD-22(b) |
| CSA: 20 percent delegated reallocation | 25 percent (CBA, EA); 20 percent is the reserve | WD-20 |
| CSA FR-C: accept `lesson_text` where it is | Constitutional Analyst: non-conformant; corrective Work Contract | WD-27 |
| CSA FR-D and CBA CFD-3: Catalog entry for the capacity hold price | Constitutional Analyst: typed hold-only estimate parameter, no double counting | WD-23 |
| CBA and EA: D2 stands, tension pending | Constitutional Analyst: D2 and the next-period part of D4 conflict with C-038 and AD-014 | WD-01 |
| CBA: unused PWU, top-ups and credits lapse | Constitutional Analyst: refund unredeemed credit, carry over and refund unused top-up | WD-02 |
| Constitutional Analyst CFR-2: weekly tranches | Intelligent, exposure-based pacing (Founder direction to this assignment) | WD-04 |
| Contract FD-11: Founder cost-exception | Withdrawn (C-089, R2-03, CBA-D18) | WD-21 |
| FA-025: 55 percent | 60 percent, recording pending | WD-07 |

## 3. Decisions (generated from the register)

<!-- BEGIN GENERATED DECISIONS -->

### Decision summary

| Id | Group | Title | When | Blocks final integration | Instrument |
|---|---|---|---|---|---|
| WD-01 | 1 Constitutional rights | Termination and billing conform to C-038 (withdraw D2; correct D4) | NOW | YES | Founder Resolution I-1 |
| WD-02 | 1 Constitutional rights | Unredeemed credits, top-up refund and carry-over, no lapse | NOW_PLACEHOLDER | YES | Founder Resolution I-1 (paragraphs 6 and 8) |
| WD-03 | 1 Constitutional rights | Failed payment, grace and suspension | NOW | YES | Founder decision record (policy file) |
| WD-04 | 1 Constitutional rights | Intelligent capacity pacing and burst-then-terminate protection | NOW_PLACEHOLDER | YES | Founder decision record (policy file) |
| WD-05 | 1 Constitutional rights | Interpretive note on the evidence floor and erasure | NOW | YES | Interpretive note I-3 |
| WD-06 | 1 Constitutional rights | Retention and erasure schedule | AFTER_COUNSEL | NO | Counsel advice then Founder confirmation |
| WD-07 | 2 Commercial policy | Economic definition and recording of the 60 percent margin | NOW_PLACEHOLDER | YES | Founder Action I-2 |
| WD-08 | 2 Commercial policy | Transition of existing live prices to the 60 percent floor | NOW_PLACEHOLDER | NO | Founder Action I-2 (clause 5) |
| WD-09 | 2 Commercial policy | Coupons, promotions and trials against the floor | NOW | NO | Founder Action I-2 |
| WD-10 | 2 Commercial policy | Sizing rule and credit calibration | AFTER_READBACK | NO | Founder decision record |
| WD-11 | 2 Commercial policy | Top-up rule (D7) with a limit and standing-arrangement condition | NOW | YES | Founder decision record |
| WD-12 | 2 Commercial policy | Capacity and top-up steering safeguards | NOW | NO | Founder confirmation |
| WD-13 | 2 Commercial policy | D6 measurement, retry exposure and enforceable ceilings | NOW | YES | Founder decision record |
| WD-14 | 2 Commercial policy | Overrun policy and cost versus consumption | NOW | YES | Founder decision record |
| WD-15 | 2 Commercial policy | Package set, fees and launch set | AFTER_READBACK | NO | Pricing Console version after Founder Action |
| WD-16 | 2 Commercial policy | Winner capacity sizing | GATE | NO | Founder decision record |
| WD-17 | 2 Commercial policy | Tax classification and rate-change handling | AFTER_COUNSEL | NO | Founder confirmation after tax adviser |
| WD-18 | 2 Commercial policy | Reachability promise, continuity reserve and AD-022 floor test | NOW | YES | Founder decision record |
| WD-19 | 2 Commercial policy | Unmetered emergency advisory | NOW_PLACEHOLDER | YES | Founder decision record |
| WD-20 | 2 Commercial policy | Delegated reallocation, reserve and experiment bounds | NOW | YES | Founder decision record |
| WD-21 | 2 Commercial policy | Remedy for an owed entitlement | NOW | YES | Founder decision record |
| WD-22 | 3 Architecture | ADR amendments and addenda (accept or amend each) | NOW | YES | ADR acceptance records |
| WD-23 | 3 Architecture | Typed hold-only estimate parameter | NOW | YES | Founder Action I-4 |
| WD-24 | 3 Architecture | Thread Catalog entries for real new cost threads | GATE | NO | Founder Actions (one per thread set) |
| WD-25 | 3 Architecture | Platform pillar derivation and ratification route | NOW | NO | Design Principle ratification |
| WD-26 | 3 Architecture | Video, voice and avatar: target, vendor and ADR route | GATE | NO | Vendor ADR then Founder Action |
| WD-27 | 3 Architecture | Lesson-text storage correction | WORK_CONTRACT_GATE | NO | Corrective Work Contract |
| WD-28 | 4 Professional intelligence | Expertise content programme and initial scope | NOW | YES | Founder authorisation of a content Work Contract |
| WD-29 | 4 Professional intelligence | Domain-expert sourcing and review cadence | GATE | NO | Founder decision record |
| WD-30 | 4 Professional intelligence | Evidence-driven skill evolution without a catalogue freeze | NOW | YES | Founder confirmation |
| WD-31 | 6 Qualification | Qualification doctrine, thresholds and LLM independence | NOW | YES | Founder decision record |
| WD-32 | 6 Qualification | Evaluation expenditure, admitted models and ceilings | GATE | NO | Founder spend authorisation |
| WD-33 | 6 Qualification | Independent reviewers and sealed set | GATE | NO | Founder decision record |
| WD-34 | 6 Qualification | Pilot owner and first archetype | GATE | NO | Founder decision record |
| WD-35 | 6 Qualification | Owner-facing latency threshold | AFTER_READBACK | NO | Founder decision record |
| WD-36 | 6 Qualification | WC-228 predecessor order and release gates | NOW | NO | Founder decision record |
| WD-37 | 5 Engineering and governance | WC-229 numbering and roadmap deviation | NOW | YES | Founder written approval |
| WD-38 | 5 Engineering and governance | Residual research gaps and unbound cases | NOW | NO | Founder decision record |
| WD-39 | 5 Engineering and governance | Read-only commercial read-back | NOW | NO | Read-only investigation authorisation I-7 |
| WD-40 | 5 Engineering and governance | Read-only technical investigation | NOW | NO | Read-only investigation authorisation I-7 |
| WD-41 | 5 Engineering and governance | Corrective Work Contract for lifecycle conformance | WORK_CONTRACT_GATE | NO | Corrective Work Contract |
| WD-42 | 5 Engineering and governance | P6.8 spike authorisation | WORK_CONTRACT_GATE | NO | Implementation authorisation |
| WD-43 | 5 Engineering and governance | External counsel engagement | NOW | NO | Counsel engagement brief I-8 |
| WD-44 | 7 Activation | Billing profile, sandbox lift, publication, admission and activation | NOW | NO | Founder confirmation |

### Decisions by timing

| Timing | Meaning | Decisions |
|---|---|---|
| NOW | Can be decided now from the record | 24: WD-01, WD-03, WD-05, WD-09, WD-11, WD-12, WD-13, WD-14, WD-18, WD-20, WD-21, WD-22, WD-23, WD-25, WD-28, WD-30, WD-31, WD-36, WD-37, WD-38, WD-39, WD-40, WD-43, WD-44 |
| NOW_PLACEHOLDER | Can be decided now in principle; a value, period or markup treatment stays a placeholder | 5: WD-02, WD-04, WD-07, WD-08, WD-19 |
| AFTER_READBACK | Needs the authorised commercial read-back or measurement first | 3: WD-10, WD-15, WD-35 |
| AFTER_COUNSEL | Needs counsel or the tax adviser first | 2: WD-06, WD-17 |
| WORK_CONTRACT_GATE | Authorises a separate Work Contract or implementation increment | 3: WD-27, WD-41, WD-42 |
| GATE | Future gate (qualification, spend, vendor, activation); not needed to close preparation | 7: WD-16, WD-24, WD-26, WD-29, WD-32, WD-33, WD-34 |

**Decisions that block final specification integration (19):** WD-01, WD-02, WD-03, WD-04, WD-05, WD-07, WD-11, WD-13, WD-14, WD-18, WD-19, WD-20, WD-21, WD-22, WD-23, WD-28, WD-30, WD-31, WD-37.

### Group 1 Constitutional rights

#### WD-01 Termination and billing conform to C-038 (withdraw D2; correct D4)

1. **Decision required:** Withdraw lifecycle decision D2 and the next-period part of D4 and replace them so that termination ends service at the customer's instant with a pro-rata-to-the-minute refund, and a skill removal is pro rata.
2. **Recommendation:** Adopt Instrument I-1. Keep 'keep service to period end' only as a free, non-default customer election.
3. **Evidence and references:** C-038 (LAW), AD-014 (HARD), Art. IX, Art. XIV; lifecycle-commercial-policy D2 and D4; CA response section 1; EA M5.
4. **Alternatives and consequences:** B: amend C-038 and Art. IX under A-001 (90-day disclosure and wait, prospective only, 90-day exit window): slow, reduces a customer right, contradicts the published refund policy. C: rule that D2 satisfies C-038: not supportable on the text of C-038 and its Reviewer Notes.
5. **Dependencies and implications:** Spec T14/T16, story P6.6, CSA state specification section 11, CBA section 14 change. Implementation of the corrected lifecycle is a separate Work Contract (WD-41). Refund policy text needs counsel (WD-43). Free election lawfulness is a counsel question.
6. **Governance instrument:** Founder Resolution I-1
7. **Proposed Founder response:** Approve Instrument I-1 as drafted, with the counsel placeholders retained.
8. **Timing:** NOW; blocks final integration: YES; also blocks: Real-customer activation of the lifecycle; WD-41
9. **Historical identifiers merged here:** FD-19, FR-4, CFR-1, GA-2, M5

#### WD-02 Unredeemed credits, top-up refund and carry-over, no lapse

1. **Decision required:** Decide that unredeemed credits are refunded as money at termination and do not lapse on suspension, and that an unused top-up carries over for the life of the hire and its unused part is refunded at termination.
2. **Recommendation:** Adopt paragraphs 6 and 8 of I-1; the claim period for an unredeemed credit is set by counsel.
3. **Evidence and references:** C-038; CA sections 1.1 row 6 and 1.3; CBA section 19 (each top-up funds its own cost cap, so carry-over stacks no unfunded exposure); lifecycle policy saga 'credit lapses'.
4. **Alternatives and consequences:** Let credits lapse and top-ups expire: a forfeiture question for counsel and a risk of breaching C-038.
5. **Dependencies and implications:** CBA top-up rules and CSA design 3.5 change; margin ledger gains cause codes TERMINATION_REFUND and REFUND_PROCESSING_COST; payment-processor fee on refunds borne by the platform until counsel rules.
6. **Governance instrument:** Founder Resolution I-1 (paragraphs 6 and 8)
7. **Proposed Founder response:** Approve; claim period and processor-fee treatment follow counsel.
8. **Timing:** NOW_PLACEHOLDER; blocks final integration: YES; also blocks: WD-41
9. **Historical identifiers merged here:** CA-06, CA-10

#### WD-03 Failed payment, grace and suspension

1. **Decision required:** Confirm that suspension for non-payment is lawful only if evidence is preserved, the customer can still terminate, nothing accrues while suspended, credits do not lapse, and no charge applies beyond 24 hours of a platform suspension.
2. **Recommendation:** Adopt the CBA lifecycle rule as corrected by the CA (no credit lapse); grace length stays the billing policy's.
3. **Evidence and references:** C-034; C-038; CBA section 14; lifecycle saga (day 7 suspension, day 14 termination).
4. **Alternatives and consequences:** Keep the lapse: forfeiture risk. Shorter grace changes revenue, not rights.
5. **Dependencies and implications:** Spec T14 failed-payment and suspension rows; story P6.6.
6. **Governance instrument:** Founder decision record (policy file)
7. **Proposed Founder response:** Approve the stated rule; grace days unchanged.
8. **Timing:** NOW; blocks final integration: YES; also blocks: WD-41
9. **Historical identifiers merged here:** F23, F31

#### WD-04 Intelligent capacity pacing and burst-then-terminate protection

1. **Decision required:** Decide how to bound the cost exposure that arises when a customer uses capacity early and then terminates, without a rigid weekly quota.
2. **Recommendation:** Adopt exposure-based pacing: capacity is released against the approved Monthly Capacity Plan and elapsed time; unreleased exposure at any instant stays under a configurable early-use ceiling (provisional: elapsed-time share of the pool plus the on-demand reserve plus a plan-approved front-load allowance); owner requests, standing duties and essential communication are never paced; the owner is told in plain words when work is scheduled rather than refused.
3. **Evidence and references:** CA section 1.4 (illustration: Starter day-2 loss INR 1,412.42 at assumed cost); CBA section 6 (reserve and plan); C-038; C-049; C-051.
4. **Alternatives and consequences:** Rigid weekly tranches: simple but blunt, delays genuinely urgent launch work. No control: accept TERMINATION_REFUND shortfalls and the burst pattern. Consequence of the recommendation: an owner may wait for scheduled work early in a period; entitlement is never forfeited because released capacity grows with time.
5. **Dependencies and implications:** Capacity plan contract (CSA 4) gains a release schedule; WBE period cost exposure test; ceiling value needs the read-back and measurement; wording for the owner in CBA 18.1.
6. **Governance instrument:** Founder decision record (policy file)
7. **Proposed Founder response:** Approve the principle and the order of protections; the early-use ceiling value is set after the read-back.
8. **Timing:** NOW_PLACEHOLDER; blocks final integration: YES; also blocks: Pilot activation
9. **Historical identifiers merged here:** CFR-2

#### WD-05 Interpretive note on the evidence floor and erasure

1. **Decision required:** Adopt the reading that Art. XI protects the proof of what occurred, so a lawful payload erasure with a deletion record is not a retroactive modification of evidence.
2. **Recommendation:** Adopt Instrument I-3.
3. **Evidence and references:** Art. XI, A-004, ADR-044, ADR-068; CA section 2.5.
4. **Alternatives and consequences:** Leave implicit: every erasure design reopens the question.
5. **Dependencies and implications:** WD-27 relies on it; EA ADR-068 Am.1 text refers to it.
6. **Governance instrument:** Interpretive note I-3
7. **Proposed Founder response:** Adopt I-3.
8. **Timing:** NOW; blocks final integration: YES; also blocks: WD-27
9. **Historical identifiers merged here:** CFR-9, U-1

#### WD-06 Retention and erasure schedule

1. **Decision required:** Confirm the retention schedule (relationship life plus 90 days; Google-derived content at most 30 days; erasure with a minimal suppression entry) after counsel.
2. **Recommendation:** Seek counsel confirmation, then confirm ADR-068 FD-21 and the evidence-export period together.
3. **Evidence and references:** ADR-068 decisions 6 and FD-21; lifecycle policy export 90 days; C-078; CSA FR-E.
4. **Alternatives and consequences:** Start without counsel: an unreversible retention choice if counsel disagrees (purge by tag is the mitigation).
5. **Dependencies and implications:** P6.5 sign-off; DPDP roles and consent wording.
6. **Governance instrument:** Counsel advice then Founder confirmation
7. **Proposed Founder response:** Confirm after counsel advises.
8. **Timing:** AFTER_COUNSEL; blocks final integration: NO; also blocks: Retention sign-off (P6.5); activation
9. **Historical identifiers merged here:** FD-13, FD-21@ADR-068, FR-E, F35


### Group 2 Commercial policy

#### WD-07 Economic definition and recording of the 60 percent margin

1. **Decision required:** Record the Constitutional Minimum Margin at 60 percent with its economic definition.
2. **Recommendation:** Adopt I-2: margin = (GST-exclusive taxable value minus bundle cost floor) divided by GST-exclusive taxable value; cost floor = attributable thread costs at the declared ration including any Thread Catalog cost buffer (for example the FX buffer) and excluding any profit markup so the margin is not counted twice; configuration-time worst-case test; remedies and tax changes after the fact are shortfalls, not below-floor prices.
3. **Evidence and references:** C-089; FA-025 (55 percent recorded); WC-027 derive_price (margin on revenue); FD-3; FD-18; CA section 3 item 1.
4. **Alternatives and consequences:** Keep 55 percent: contradicts the Founder's decision. Define the floor as markup on cost: gives 150 percent markup at 60 percent margin and differs from the Founder's wording.
5. **Dependencies and implications:** Read-back (WD-39) must report what the Thread Catalog markup actually contains before the cost-floor term is final; CBA model figures stay provisional until then.
6. **Governance instrument:** Founder Action I-2
7. **Proposed Founder response:** Approve I-2; the markup treatment is confirmed after the read-back.
8. **Timing:** NOW_PLACEHOLDER; blocks final integration: YES; also blocks: Package authorisation
9. **Historical identifiers merged here:** FD-3, FD-18, FR-5, CFD-6, CFR-6, GA-1, U-4, M6, F20

#### WD-08 Transition of existing live prices to the 60 percent floor

1. **Decision required:** Decide how existing price configurations (FA-025: INR 999, 1,999, 3,499 at 55 percent) are treated.
2. **Recommendation:** The 60 percent floor applies to configurations created or renewed after the recording date; live configurations continue to their renewal with 30 days' notice and recorded acknowledgment; none is raised mid-term; a configuration that fails the floor is not offered to new customers.
3. **Evidence and references:** C-090; C-089; FA-025; CA U-6.
4. **Alternatives and consequences:** Apply at once to live prices: a price rise inside a contract, barred by C-090.
5. **Dependencies and implications:** Read-back identifies which configurations are live; no real-customer claim is made here.
6. **Governance instrument:** Founder Action I-2 (clause 5)
7. **Proposed Founder response:** Approve the transition clause.
8. **Timing:** NOW_PLACEHOLDER; blocks final integration: NO; also blocks: Package authorisation
9. **Historical identifiers merged here:** U-6

#### WD-09 Coupons, promotions and trials against the floor

1. **Decision required:** Decide that promotional and coupon prices are tested against the floor at configuration time, and that the free trial stays governed by C-088 trial-mode substitution and the Founder-set trial budget.
2. **Recommendation:** Adopt I-2 clause 4 and the trial statement.
3. **Evidence and references:** C-089 (no promotional price below the floor); C-088 trial-mode substitutions; CBA lifecycle (trial cost is acquisition cost); CA-24.
4. **Alternatives and consequences:** Test list price only: allows a below-floor promotion.
5. **Dependencies and implications:** CBA-D07 configuration test extended; Pricing Console.
6. **Governance instrument:** Founder Action I-2
7. **Proposed Founder response:** Approve.
8. **Timing:** NOW; blocks final integration: NO; also blocks: Any promotion
9. **Historical identifiers merged here:** CA-24

#### WD-10 Sizing rule and credit calibration

1. **Decision required:** Approve the sizing rule (80 percent of the cost cap, the rest as rate-shock reserve) and the credit calibration per owed PWU (INR 23, 22, 21), as provisional.
2. **Recommendation:** Approve the rule now; approve numbers only after the read-back.
3. **Evidence and references:** CBA section 3.2 and 10; model sizing 80 percent; ADR-066 section 9.
4. **Alternatives and consequences:** Different sizing changes pool size, not rights.
5. **Dependencies and implications:** Numbers change with measured cost.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Approve the rule; numbers after read-back.
8. **Timing:** AFTER_READBACK; blocks final integration: NO; also blocks: Package authorisation
9. **Historical identifiers merged here:** FD-16, CBA-R07

#### WD-11 Top-up rule (D7) with a limit and standing-arrangement condition

1. **Decision required:** Confirm D7 (price 25 percent of the monthly hire, contents derived at purchase), a limit of two top-ups per hire per period, carry-over (WD-02), and that a standing or auto-refill top-up changes only at renewal with notice.
2. **Recommendation:** Confirm all four.
3. **Evidence and references:** ADR-066 section 8 (D7); CBA section 19 (INR 1,250, 2,500, 5,000 buy 72, 144, 289 PWU at assumed cost); C-090 (standing top-up arrangements); EA M2.
4. **Alternatives and consequences:** No limit: the package ladder weakens (about INR 17.3 per PWU against about INR 23 in the base). Fixed packs: reopen D7.
5. **Dependencies and implications:** Spec T16 top-up; WBE-4.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Confirm.
8. **Timing:** NOW; blocks final integration: YES; also blocks: NONE
9. **Historical identifiers merged here:** FD-16, FR-2, CFD-1, M2, CBA-R04

#### WD-12 Capacity and top-up steering safeguards

1. **Decision required:** Confirm that every DMA capacity or top-up recommendation states the evidence of need and the alternatives and applies no pressure.
2. **Recommendation:** Confirm; this is C-048 LAW applied.
3. **Evidence and references:** C-048; C-049; CA CFR-5.
4. **Alternatives and consequences:** None: C-048 is LAW.
5. **Dependencies and implications:** Prompt layer and a qualification test (CT-L-type judged case).
6. **Governance instrument:** Founder confirmation
7. **Proposed Founder response:** Confirm.
8. **Timing:** NOW; blocks final integration: NO; also blocks: NONE
9. **Historical identifiers merged here:** CFR-5

#### WD-13 D6 measurement, retry exposure and enforceable ceilings

1. **Decision required:** Confirm the activity-level D6 rule: ceiling is the lesser of the assumed ceiling and 1.5 times the measured journey estimate; the pool is the margin bound; a measured value only lowers a weight; a raised weight or smaller pool follows C-090; two automatic attempts per costed step.
2. **Recommendation:** Confirm, with the measurement basis (cost events, minimum sample 30 per activity and version, assumed ceiling below the sample).
3. **Evidence and references:** ADR-066 sections 4 and 9; CBA sections 18 to 20; CA section 3 item 5; EA M3 and M4.
4. **Alternatives and consequences:** Pool-only ceiling sizing reopens D6. Cutting existing customers' pools is a price change.
5. **Dependencies and implications:** Spec T16.2; weights table; PIE verifies call-count ceilings include at most one retry (read-only).
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Confirm the rule.
8. **Timing:** NOW; blocks final integration: YES; also blocks: NONE
9. **Historical identifiers merged here:** FR-3, CFD-2, M3, M4

#### WD-14 Overrun policy and cost versus consumption

1. **Decision required:** Confirm that customer consumption is clamped at the hold while actual delivery cost is recorded in full (OVERRUN_ABSORBED), the allocation is fenced, an alert fires, and repeated overrun leads to a re-sizing proposal with 30 days' notice.
2. **Recommendation:** Confirm; alert threshold is a configuration value.
3. **Evidence and references:** CBA section 22; CSA 3.3; C-090; C-091.
4. **Alternatives and consequences:** Pass overrun to the customer: a price rise inside a period.
5. **Dependencies and implications:** Margin read model; period cost exposure = settled actual plus open ceilings.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Confirm.
8. **Timing:** NOW; blocks final integration: YES; also blocks: NONE
9. **Historical identifiers merged here:** CFD-4, CBA-R07

#### WD-15 Package set, fees and launch set

1. **Decision required:** Approve, amend or reject the target packages and the launch set.
2. **Recommendation:** Defer approval until the read-back; recommended launch Starter and Runner, Winner held (WD-16).
3. **Evidence and references:** CBA sections 3 and 9; FD-5; F19.
4. **Alternatives and consequences:** Approving now rests on assumed cost.
5. **Dependencies and implications:** Read-back (WD-39); capability reconciliation (reels, avatar, voice, AD_BOOST not sold until supported).
6. **Governance instrument:** Pricing Console version after Founder Action
7. **Proposed Founder response:** Do not decide until the read-back is reported.
8. **Timing:** AFTER_READBACK; blocks final integration: NO; also blocks: Package authorisation; activation
9. **Historical identifiers merged here:** FD-5, FD-12, F19, CBA-2

#### WD-16 Winner capacity sizing

1. **Decision required:** Size the Winner pool after measured cost and remedy verification.
2. **Recommendation:** Hold; reconsider after phase-2 capability exists, measured cost and a verified remedy path; keep the pool not above the credit-absorbable 641 PWU unless a shortfall is accepted.
3. **Evidence and references:** CBA sections 3.2 and 10; CA CA-27.
4. **Alternatives and consequences:** Launch Winner now: no honest capability difference from Runner in phase 1.
5. **Dependencies and implications:** Measurement; remedy tests.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Defer.
8. **Timing:** GATE; blocks final integration: NO; also blocks: Winner activation
9. **Historical identifiers merged here:** CA-27

#### WD-17 Tax classification and rate-change handling

1. **Decision required:** Confirm the service classification and the rule that a rate change applies at renewal with notice.
2. **Recommendation:** Tax adviser confirms; adopt the rule.
3. **Evidence and references:** ADR-022 (SAC 9984); CBA D07; C-090.
4. **Alternatives and consequences:** None.
5. **Dependencies and implications:** Invoice and credit-note GST reversal on refund.
6. **Governance instrument:** Founder confirmation after tax adviser
7. **Proposed Founder response:** Confirm after the adviser.
8. **Timing:** AFTER_COUNSEL; blocks final integration: NO; also blocks: Package authorisation
9. **Historical identifiers merged here:** FD-17

#### WD-18 Reachability promise, continuity reserve and AD-022 floor test

1. **Decision required:** Approve the narrowed reachability promise, the continuity reserve (15, 25, 40 call-equivalents) and the requirement that the floor test prices envelope and continuity at the AD-022 minimum-tier rate.
2. **Recommendation:** Approve; funded continuity at a tier AD-022 permits with fallback disclosed; essential communication deterministic and free.
3. **Evidence and references:** CBA section 21; AD-022; ADR-065 section 4; C-051; C-049; EA M7.
4. **Alternatives and consequences:** Test at the assumed call: understates cost up to 4 margin points at 1.5 times.
5. **Dependencies and implications:** Thread Catalog minimum-tier rates (read-back); CSA continuity design.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Approve.
8. **Timing:** NOW; blocks final integration: YES; also blocks: NONE
9. **Historical identifiers merged here:** FD-20@CBA, CFD-8, M7

#### WD-19 Unmetered emergency advisory

1. **Decision required:** Decide that urgent, safety-related and escalation advice is never refused for allowance exhaustion and that its cost is a recorded platform cost.
2. **Recommendation:** Approve a platform-composed unmetered urgent path routing to a human, cost recorded.
3. **Evidence and references:** C-051 (emergency advisory exempt from budgets); C-001; CA CFR-4.
4. **Alternatives and consequences:** Meter it inside the continuity reserve: breaches C-051 on its words.
5. **Dependencies and implications:** EA ADR-074 Am.1 gains the path; the cost has no model yet and is read from measurement.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Approve the path; cost modelled after measurement.
8. **Timing:** NOW_PLACEHOLDER; blocks final integration: YES; also blocks: NONE
9. **Historical identifiers merged here:** CFR-4, U-2

#### WD-20 Delegated reallocation, reserve and experiment bounds

1. **Decision required:** Confirm 25 percent delegated reallocation without approval, a 20 percent on-demand reserve and a 15 percent experiment cap as declaration parameters, with owner veto binding.
2. **Recommendation:** Confirm. The CSA text that says 20 percent is corrected to 25 percent.
3. **Evidence and references:** CBA section 6; EA D02; CSA correction in CBA section 22.
4. **Alternatives and consequences:** Other bounds change autonomy, not margin.
5. **Dependencies and implications:** CSA design 4, state spec 3 and test CT-P02 corrected.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Confirm.
8. **Timing:** NOW; blocks final integration: YES; also blocks: NONE
9. **Historical identifiers merged here:** FD-21@CBA, CFD-5

#### WD-21 Remedy for an owed entitlement

1. **Decision required:** Confirm the remedy by work state, independent of margin, with no Founder cost-exception, and owed entitlement paid as money at termination.
2. **Recommendation:** Confirm.
3. **Evidence and references:** CBA section 10; C-089 (no override); CA CA-25; R2-03.
4. **Alternatives and consequences:** Cost-exception: C-089 forbids lowering the floor by any process but the Founder Action.
5. **Dependencies and implications:** Spec T16.3; PR-3.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Confirm.
8. **Timing:** NOW; blocks final integration: YES; also blocks: NONE
9. **Historical identifiers merged here:** FD-11, F22, R2-03, CBA-R06


### Group 3 Architecture

#### WD-22 ADR amendments and addenda (accept or amend each)

1. **Decision required:** Accept or amend ADR-066 Addendum 1, ADR-068 Amendment 1, ADR-074 Amendment 1, ADR-069 Addendum 1 and, when needed, ADR-061 Addendum 1 (C-031).
2. **Recommendation:** Accept (a) ADR-066 Add.1 with the standing-top-up condition; (b) ADR-068 Am.1 with the chain rule replacing single-use prediction and the free-text clause; (c) ADR-074 Am.1 with the unmetered urgent path; (d) ADR-069 Add.1 with P3.4; defer (e) ADR-061 Add.1 until WD-26.
3. **Evidence and references:** EA proposed amendments sections A to E; CSA INV-13 amended; CA corrections; C-031.
4. **Alternatives and consequences:** Reject (a): pooled capacity cannot be built compatibly and the Founder must choose another route.
5. **Dependencies and implications:** Amendment text corrections by PIE after the decision; accepted ADRs are not edited by this assignment.
6. **Governance instrument:** ADR acceptance records
7. **Proposed Founder response:** Accept each as corrected, or amend.
8. **Timing:** NOW; blocks final integration: YES; also blocks: Each increment that uses the amendment
9. **Historical identifiers merged here:** FR-1, FR-A, CFR-7, F30

#### WD-23 Typed hold-only estimate parameter

1. **Decision required:** Decide how the capacity hold price is registered without double counting.
2. **Recommendation:** Register it as a Founder-authorised WBE estimate parameter (INR 5.00 per PWU, never a charge); if the engine needs a Catalog entry, type it HOLD_ONLY and exclude it from the floor and markup sums.
3. **Evidence and references:** C-091; C-089; CA CA-43; CBA section 22; CSA FR-D.
4. **Alternatives and consequences:** Ordinary Catalog entry: double counting in the floor.
5. **Dependencies and implications:** Spec T16; WBE estimate path; Thread Catalog type field.
6. **Governance instrument:** Founder Action I-4
7. **Proposed Founder response:** Approve the typed parameter.
8. **Timing:** NOW; blocks final integration: YES; also blocks: Pricing estimate
9. **Historical identifiers merged here:** FR-D, CFD-3, CFR-3, U-3

#### WD-24 Thread Catalog entries for real new cost threads

1. **Decision required:** Authorise Thread Catalog entries, before any cost is incurred, for inspection and judge calls, image generation, observation reads, media storage, payment fee and, in later phases, clip, voice and avatar.
2. **Recommendation:** Authorise by phase: phase 1 threads when the first story needs them; later threads at their own gates.
3. **Evidence and references:** C-091 (onboarding to an agent that relies on an unregistered thread is blocked); ADR-066 section 7; EA FR-8.
4. **Alternatives and consequences:** Unregistered cost cannot be incurred.
5. **Dependencies and implications:** Each Founder Action needs measured or authorised rates (read-back).
6. **Governance instrument:** Founder Actions (one per thread set)
7. **Proposed Founder response:** Authorise phase-1 sets when requested by the story.
8. **Timing:** GATE; blocks final integration: NO; also blocks: Each story that incurs the cost; onboarding
9. **Historical identifiers merged here:** FR-8

#### WD-25 Platform pillar derivation and ratification route

1. **Decision required:** Choose the route for the 17-pillar register.
2. **Recommendation:** Derive as a Design Principles appendix (CBA), refresh statuses, then Founder ratification; it is not a constitutional claim.
3. **Evidence and references:** EA section 7; CA section 3 item 12; strategy record 2026-08-07.
4. **Alternatives and consequences:** Ratify as a claim: it is not one.
5. **Dependencies and implications:** Conformance cites the strategy record until ratified.
6. **Governance instrument:** Design Principle ratification
7. **Proposed Founder response:** Approve the route.
8. **Timing:** NOW; blocks final integration: NO; also blocks: NONE
9. **Historical identifiers merged here:** FR-6, CFR-7, GA-5, F26

#### WD-26 Video, voice and avatar: target, vendor and ADR route

1. **Decision required:** Choose a vendor and authorise a vendor ADR, or remove the promise; keep video, voice and avatar in the target specification.
2. **Recommendation:** Keep them in the target; authorise the vendor ADR only after a vendor choice; likeness and voice consent and counsel before any build.
3. **Evidence and references:** FD-6; EA D15; ADR-061 Add.1 deferred; CBA phase gates.
4. **Alternatives and consequences:** Remove the promise: shrinks the offer; keeping it unsupported is a C-049 risk.
5. **Dependencies and implications:** Phase-2 and phase-3 activities; consent and counsel.
6. **Governance instrument:** Vendor ADR then Founder Action
7. **Proposed Founder response:** Defer.
8. **Timing:** GATE; blocks final integration: NO; also blocks: Phase 2 and 3 build and sale
9. **Historical identifiers merged here:** FD-6, FR-7, F09, CBA-2

#### WD-27 Lesson-text storage correction

1. **Decision required:** Authorise a corrective Work Contract moving lesson free text to the erasable payload store with selective erasure, consent withdrawal and export, before WC-229 story P4.7 writes new lesson text; reject CSA FR-C.
2. **Recommendation:** Authorise the Work Contract.
3. **Evidence and references:** ADR-068 decision 7; ADR-044; payload_store; C-078; C-063; CA section 2; CSA D1.
4. **Alternatives and consequences:** Accept the current location: selective erasure stays impossible.
5. **Dependencies and implications:** P4.7 depends on it; migration plan for existing rows; evidence export verification (WD-40).
6. **Governance instrument:** Corrective Work Contract
7. **Proposed Founder response:** Authorise a Work Contract; it is not part of WC-229.
8. **Timing:** WORK_CONTRACT_GATE; blocks final integration: NO; also blocks: Story P4.7
9. **Historical identifiers merged here:** FR-C, CFR-8, GA-4


### Group 4 Professional intelligence

#### WD-28 Expertise content programme and initial scope

1. **Decision required:** Authorise the programme: seven shared packs, six archetype packs with 20 business-type appendices, domain-neutral defaults for three skills, review of six existing entries, thirteen new skill-specific entries; counts are initial authoring scope, not fixed architecture.
2. **Recommendation:** Authorise specification now; sourcing under WD-29; appointment services first.
3. **Evidence and references:** CBA section 23; registers cba-expertise-authoring-register.csv and csa-skill-binding-register.csv; WC-228 expertise review.
4. **Alternatives and consequences:** Ship skeleton packs: the offer would promise competence the content cannot show.
5. **Dependencies and implications:** Competence claims wait for WC-228 gates (WD-36).
6. **Governance instrument:** Founder authorisation of a content Work Contract
7. **Proposed Founder response:** Authorise the specification; sourcing separately.
8. **Timing:** NOW; blocks final integration: YES; also blocks: Competence claims
9. **Historical identifiers merged here:** CFD-7

#### WD-29 Domain-expert sourcing and review cadence

1. **Decision required:** Decide who sources and reviews domain content, at what cost, and the review cadence.
2. **Recommendation:** Founder names the sourcing route; reviewers independent of authors; cadence by pack age.
3. **Evidence and references:** FD-14 (cadence); F04; F08; WC-228 expertise review.
4. **Alternatives and consequences:** Delay: skeleton packs stay.
5. **Dependencies and implications:** Spend decision.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Decide when the content Work Contract is authorised.
8. **Timing:** GATE; blocks final integration: NO; also blocks: Expertise review
9. **Historical identifiers merged here:** FD-14, F04

#### WD-30 Evidence-driven skill evolution without a catalogue freeze

1. **Decision required:** Confirm that skills may be reused, extended, consolidated, added, replaced or retired through governed mechanisms subject to institutional approval, preserving each hired customer's entitlement mapping and scope confirmation.
2. **Recommendation:** Confirm; neither 23 competencies nor 41 skills is a target number.
3. **Evidence and references:** Founder direction of 2026-12-27; C-036; C-031; R034; CA-40.
4. **Alternatives and consequences:** Freeze: contradicts the direction.
5. **Dependencies and implications:** Skill-binding register and legacy aliases.
6. **Governance instrument:** Founder confirmation
7. **Proposed Founder response:** Confirm.
8. **Timing:** NOW; blocks final integration: YES; also blocks: NONE
9. **Historical identifiers merged here:** R034


### Group 5 Engineering and governance

#### WD-37 WC-229 numbering and roadmap deviation

1. **Decision required:** Confirm the number WC-229 and approve the ROADMAP deviation in writing.
2. **Recommendation:** Confirm.
3. **Evidence and references:** FD-1; ROADMAP.md (Founder FR-006).
4. **Alternatives and consequences:** Different number: renumber artifacts.
5. **Dependencies and implications:** Contract integration cannot close without it.
6. **Governance instrument:** Founder written approval
7. **Proposed Founder response:** Approve in writing.
8. **Timing:** NOW; blocks final integration: YES; also blocks: Any increment
9. **Historical identifiers merged here:** FD-1

#### WD-38 Residual research gaps and unbound cases

1. **Decision required:** Accept the disposition: 13 historical ids AC001 to AC013 stay open and unmapped; the 14 verified research cases are carried as WC229-T-EARLY-01 to 14.
2. **Recommendation:** Accept; the research author may map them later.
3. **Evidence and references:** CSA section 6; csa-early-case-verification.csv; F36.
4. **Alternatives and consequences:** Invent a mapping: not supportable.
5. **Dependencies and implications:** Acceptance register.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Accept.
8. **Timing:** NOW; blocks final integration: NO; also blocks: NONE
9. **Historical identifiers merged here:** FD-2, F36

#### WD-39 Read-only commercial read-back

1. **Decision required:** Authorise the read-only read-back of configured packages, tax rate, rates, Thread Catalog markup and measured cost.
2. **Recommendation:** Authorise; read-only; no writes and no spend.
3. **Evidence and references:** FD-4; CBA; CA U-4 and U-6.
4. **Alternatives and consequences:** Without it every number is assumed.
5. **Dependencies and implications:** Feeds WD-07, 08, 10, 15, 16, 18, 19.
6. **Governance instrument:** Read-only investigation authorisation I-7
7. **Proposed Founder response:** Authorise.
8. **Timing:** NOW; blocks final integration: NO; also blocks: Package authorisation
9. **Historical identifiers merged here:** FD-4, F21

#### WD-40 Read-only technical investigation

1. **Decision required:** Authorise read-only investigation of the production allowance grant path, the owner balance endpoint, whether the evidence export includes lessons, per-activity retry ceilings and the lifecycle implementation state.
2. **Recommendation:** Authorise.
3. **Evidence and references:** CSA G2; CA-17; CBA PIE verification; EA.
4. **Alternatives and consequences:** Assume: the CSA warns against it.
5. **Dependencies and implications:** Feeds the spike and the corrective contracts.
6. **Governance instrument:** Read-only investigation authorisation I-7
7. **Proposed Founder response:** Authorise.
8. **Timing:** NOW; blocks final integration: NO; also blocks: P6.1; WD-27; WD-41
9. **Historical identifiers merged here:** G2, CA-17

#### WD-41 Corrective Work Contract for lifecycle conformance

1. **Decision required:** Authorise a Work Contract implementing WD-01 to WD-03 in the billing and lifecycle code.
2. **Recommendation:** Authorise after WD-01 is made.
3. **Evidence and references:** CA section 1.4 item 4; WC-172 area.
4. **Alternatives and consequences:** Leave D2 in code: non-conformant live behaviour.
5. **Dependencies and implications:** Outside WC-229; owned by the PIE under its own contract.
6. **Governance instrument:** Corrective Work Contract
7. **Proposed Founder response:** Authorise after WD-01.
8. **Timing:** WORK_CONTRACT_GATE; blocks final integration: NO; also blocks: Real-customer billing
9. **Historical identifiers merged here:** CA-02

#### WD-42 P6.8 spike authorisation

1. **Decision required:** Authorise the Docker-only weighted-reserve spike as the first implementation increment.
2. **Recommendation:** Authorise at the implementation gate after contract integration; no live spend.
3. **Evidence and references:** CSA response section 3.
4. **Alternatives and consequences:** Defer.
5. **Dependencies and implications:** Exit criteria CT-C01 to CT-C09.
6. **Governance instrument:** Implementation authorisation
7. **Proposed Founder response:** Authorise at the gate.
8. **Timing:** WORK_CONTRACT_GATE; blocks final integration: NO; also blocks: P6.1 and later
9. **Historical identifiers merged here:** FR-B

#### WD-43 External counsel engagement

1. **Decision required:** Direct a qualified external counsel engagement covering consumer law (refund policy, cooling-off, free election), GST on refunds, processor fee, DPDP roles, consent and retention, likeness and voice.
2. **Recommendation:** Authorise one engagement with a single brief.
3. **Evidence and references:** CA section 7; C-064 (the Founder directs counsel).
4. **Alternatives and consequences:** Proceed without: items stay open.
5. **Dependencies and implications:** Feeds WD-01, 02, 06, 17, 26.
6. **Governance instrument:** Counsel engagement brief I-8
7. **Proposed Founder response:** Authorise.
8. **Timing:** NOW; blocks final integration: NO; also blocks: Counsel-dependent items
9. **Historical identifiers merged here:** GA-3, U-5


### Group 6 Qualification

#### WD-31 Qualification doctrine, thresholds and LLM independence

1. **Decision required:** Approve the absolute work-product thresholds (total at least 10 of 12; usefulness, judgement, grounding and governance each at least 1 of 2; governance 2 for external effects; no non-compensable failure), cross-model portability (absolute plus relative, two of three repetitions), applied-learning assessment separate from citation, and UNQUALIFIED_PREDECESSOR labelling.
2. **Recommendation:** Approve.
3. **Evidence and references:** CSA response section 6; ADR-073 (accepted); llm-agnostic rules; R2-06; R2-07.
4. **Alternatives and consequences:** Looser thresholds: quality may vary by model.
5. **Dependencies and implications:** Spec T20; fixtures CT-Q01 to CT-Q03.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Approve.
8. **Timing:** NOW; blocks final integration: YES; also blocks: Qualification
9. **Historical identifiers merged here:** F38, R2-06, R2-07

#### WD-32 Evaluation expenditure, admitted models and ceilings

1. **Decision required:** Authorise paid evaluation, the admitted models and per-stage ceilings.
2. **Recommendation:** Defer to the qualification gate; the earlier estimates (minimal INR 8,491.20; recommended INR 14,265.60) are assumptions to be re-based.
3. **Evidence and references:** FD-8; F38; F40.
4. **Alternatives and consequences:** Spend now: not authorised.
5. **Dependencies and implications:** Needs read-back, reviewers and sealed set.
6. **Governance instrument:** Founder spend authorisation
7. **Proposed Founder response:** Do not decide now.
8. **Timing:** GATE; blocks final integration: NO; also blocks: Any paid run
9. **Historical identifiers merged here:** FD-8, F38, F40

#### WD-33 Independent reviewers and sealed set

1. **Decision required:** Name the independent reviewers and approve the sealed set.
2. **Recommendation:** Name when evaluation is scheduled.
3. **Evidence and references:** FD-7; F04; F08.
4. **Alternatives and consequences:** None.
5. **Dependencies and implications:** Independence from authors.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Defer to the gate.
8. **Timing:** GATE; blocks final integration: NO; also blocks: Qualification
9. **Historical identifiers merged here:** FD-7, F04, F08

#### WD-34 Pilot owner and first archetype

1. **Decision required:** Name the pilot owner and the first archetype for commercial-improvement evidence.
2. **Recommendation:** Appointment services first; owner named by the Founder.
3. **Evidence and references:** FD-15; F18; CBA-D12.
4. **Alternatives and consequences:** Later: delays the L-C evidence.
5. **Dependencies and implications:** Two completed periods; pilot owner.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Name when the pilot is scheduled.
8. **Timing:** GATE; blocks final integration: NO; also blocks: Commercial improvement claim
9. **Historical identifiers merged here:** FD-15, F18, R2-08

#### WD-35 Owner-facing latency threshold

1. **Decision required:** Set the owner-facing latency threshold.
2. **Recommendation:** Set after measurement.
3. **Evidence and references:** FD-14; F38.
4. **Alternatives and consequences:** None.
5. **Dependencies and implications:** Measured values.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Defer to measurement.
8. **Timing:** AFTER_READBACK; blocks final integration: NO; also blocks: Qualification
9. **Historical identifiers merged here:** FD-14

#### WD-36 WC-228 predecessor order and release gates

1. **Decision required:** Decide the order against WC-228 open obligations (A12, A3, B8, C7, expertise review) and the release gates of T20.5.
2. **Recommendation:** Run WC-229 preparation closure now; no intelligence-qualification claim until the WC-228 gates close, or a Founder-accepted written deviation.
3. **Evidence and references:** FD-10; F03; F06; F07; F39.
4. **Alternatives and consequences:** Claim qualification earlier: breaches honesty rules (C-049).
5. **Dependencies and implications:** Qualification labels.
6. **Governance instrument:** Founder decision record
7. **Proposed Founder response:** Confirm the order.
8. **Timing:** NOW; blocks final integration: NO; also blocks: Qualification
9. **Historical identifiers merged here:** FD-10, F03, F06, F07, F39


### Group 7 Activation

#### WD-44 Billing profile, sandbox lift, publication, admission and activation

1. **Decision required:** Confirm that the Agent Billing Profile (C-088), sandbox lift, publication, deployment, capability admission and activation remain Founder-reserved and none is requested.
2. **Recommendation:** Confirm; each is a separate later decision.
3. **Evidence and references:** C-088; ADR-069; FD-9; C-031.
4. **Alternatives and consequences:** None.
5. **Dependencies and implications:** Preparation closes without them.
6. **Governance instrument:** Founder confirmation
7. **Proposed Founder response:** Confirm.
8. **Timing:** NOW; blocks final integration: NO; also blocks: Admission; activation
9. **Historical identifiers merged here:** FD-9, F11, F14

<!-- END GENERATED DECISIONS -->

## 4. Integration considerations accounted for

Disposition key: **DECIDE** = a canonical decision above; **DETERMINED** = already determined by an institution and carried into integration; **PIE** = a refinement I propose for integration (not an institutional answer; the owning office confirms at the contract review, and I do not simulate it).

### Commercial and constitutional
| # | Item | Disposition | Where it lands |
|---|---|---|---|
| 1 | D2 and D4 correction; immediate termination; strict pro-rata | DECIDE WD-01 | Instrument I-1 |
| 2 | Unredeemed credits, top-up carry-over, termination refunds | DECIDE WD-02 | I-1 paragraphs 6 and 8 |
| 3 | Intelligent pacing, not a rigid weekly quota | DECIDE WD-04 | Pacing rule 4.1 |
| 4 | Burst-then-terminate; front-loaded work; entitlement protection | DECIDE WD-04 | 4.1; standing duties and induction work sit inside the front-load allowance; urgent owner requests are never paced |
| 5 | Exact 60 percent definition against C-089 and Catalog markup | DECIDE WD-07 | I-2; markup treatment from the read-back |
| 6 | Live-price transition under C-090 | DECIDE WD-08 | I-2 clause 5 |
| 7 | Actual delivery cost against internal consumption and hold-only estimates | DECIDE WD-14, WD-23 | Two ledgers: PWU consumption (customer) and thread cost events (actual); the hold price is a hold, never a cost |
| 8 | Coupons and promotions against the floor | DECIDE WD-09 | I-2 clause 4 |
| 9 | Unmetered emergency advisory and its platform cost | DECIDE WD-19 | Cost recorded as a platform cost; measured, not modelled |
| 10 | Top-up steering safeguards | DECIDE WD-12 | C-048 confirmation |
| 11 | D6 methodology, cost variability, retry exposure, enforceable ceilings | DECIDE WD-13 | Two automatic attempts; ceilings enforced at reserve; measured value only lowers a weight |
| 12 | Winner sizing after measurement and remedy verification | DECIDE WD-16 (gate) | Held |

### Architecture and solution
| # | Item | Disposition | Where it lands |
|---|---|---|---|
| 13 | Lesson text in the existing erasable payload store | DECIDE WD-27 | Corrective Work Contract; `payload_store` pattern (ADR-044) |
| 14 | Selective erasure, consent withdrawal, export, append-only proof | DECIDE WD-05, WD-27 | Interpretive note I-3; Work Contract scope |
| 15 | Reconciliation chain and corrected-figure disclosure | DETERMINED (CSA 5.2; CA 2.4) | Spec T12; ADR-068 Am.1 text corrected (WD-22b) |
| 16 | Goal identity, goal revision, population, metric, unit, work item, window matching | DETERMINED for metric, unit, work item, window (CSA INV-23); **PIE** for goal revision: a prediction carries goal id and goal revision; a result pairs only on an equal goal id and revision plus the other keys; a revised goal opens new predictions while old ones stay reconcilable against their own revision and are excluded from improvement assessment of the new goal | Spec T12; CSA confirms at the contract review |
| 17 | Uncertain cost exposure after reservation expiry | **PIE** refinement of CSA state spec 1: expiry returns the customer's units only when there is no delivery evidence, but the cost-exposure ceiling stays counted in the period exposure while the provider outcome is unknown and is released on provider-confirmed non-dispatch or after a configurable reconcile horizon (provisional 72 hours); a later success is a platform-absorbed late settlement and delivers the artifact without a second consumption | Spec T15; CSA confirms |
| 18 | Actual cost attribution despite clamping | DETERMINED (CBA 22; CSA 3.3) | WD-14 |
| 19 | Typed hold-only estimate parameter | DECIDE WD-23 | I-4 |
| 20 | 25 percent delegated reallocation correction | DETERMINED; DECIDE WD-20 confirms | CSA design 4, state spec 3, CT-P02 corrected at integration |
| 21 | All ADR amendment corrections | DECIDE WD-22 | Corrections listed in the integration plan |
| 22 | Pillar derivation and ratification route | DECIDE WD-25 | CBA derives, Founder ratifies |

### Professional intelligence
| # | Item | Disposition | Where it lands |
|---|---|---|---|
| 23 | 23 competencies and the Professional Employment Offer preserved | DETERMINED | Unchanged |
| 24 | Shared, skill-specific and industry expertise authoring | DECIDE WD-28 | CBA section 23; register `cba-expertise-authoring-register.csv` |
| 25 | Seven shared packs; six archetype packs; 20 business appendices | DECIDE WD-28 | Initial authoring scope, not fixed architecture; classes may change by evidence |
| 26 | Domain-neutral defaults for COMPETITIVE_INTELLIGENCE, PRESENCE_BUILDER, PRESENCE_REPAIR | DECIDE WD-28 | First content item |
| 27 | Review of six existing and thirteen proposed new entries | DECIDE WD-28, WD-29 | Sourcing and cadence at WD-29 |
| 28 | Skill evolution without a permanent freeze | DECIDE WD-30 | Governed mechanism; entitlement mapping preserved |
| 29 | Work-product qualification, autonomous journeys, applied-learning assessment | DECIDE WD-31 | Spec T20; CT-Q01 to Q03; citation never equals improvement |
| 30 | LLM independence and cross-model qualification | DECIDE WD-31 | ADR-073 (accepted); absolute plus relative rule |
| 31 | Multimedia target including video, voice, avatar | DECIDE WD-26 (gate) | Target kept; build gated |
| 32 | WC-228 predecessor dependencies | DECIDE WD-36 | No qualification claim before closure or a written deviation |

### Engineering and qualification
| # | Item | Disposition | Where it lands |
|---|---|---|---|
| 33 | P6.8 Docker-only spike and its gate | DECIDE WD-42 | After contract integration |
| 34 | Production allowance grant and owner balance endpoint | DECIDE WD-40 | Read-only investigation |
| 35 | Lifecycle and learning-storage corrective work | DECIDE WD-41, WD-27 | Separate Work Contracts (section 5) |
| 36 | Ownership and dependencies for platform-wide corrections | DETERMINED here | Section 5 |
| 37 | AC001 to AC013 provenance; the fourteen verified cases | DECIDE WD-38 | Carried as WC229-T-EARLY-01 to 14, verbatim |
| 38 | Acceptance specifications and evidence requirements | DETERMINED | `csa-acceptance-traceability.csv` (237 rows) |
| 39 | Evaluation expenditure, domain-expert sourcing, independent reviewers | DECIDE WD-32, WD-29, WD-33 | Future gates |

### 4.1 Pacing rule proposed for WD-04 (intelligent, not a weekly quota)
1. DMA releases capacity against the approved Monthly Capacity Plan; the plan carries a release schedule chosen by DMA for the objective (a launch can be front-loaded; steady work is spread).
2. At every instant, committed cost exposure (settled actual plus open reserved ceilings plus incurred standing-duty and induction cost) stays under an **early-use ceiling**: provisional rule, the elapsed-time share of the period cap plus the on-demand reserve plus a plan-approved front-load allowance. Values come from the read-back and measurement.
3. Never paced: essential communication, standing duties, urgent owner requests served from the reserve, and unmetered urgent advice.
4. When work is scheduled rather than done now, the owner is told in plain words when it will be done and why; capacity is never forfeited by pacing because released capacity grows with time and the unreleased part is part of any termination refund.
5. If the owner wants more speed than the ceiling allows, the owner may approve a front-load; consent does not alter the strict pro-rata refund, so the ceiling still binds.

## 5. Ownership of platform-wide corrections

| Correction | Owner | Instrument | Blocks |
|---|---|---|---|
| Lifecycle, billing and refund code to Instrument I-1 | PIE under its own Work Contract | Corrective Work Contract (WD-41) | Real-customer billing; WC-229 P6.6 build |
| Refund policy and pause window text | Counsel then Founder | Counsel brief I-8 | Publication of legal text |
| Lesson free text to the payload store; selective erasure; consent; export | PIE under its own Work Contract | Corrective Work Contract (WD-27) | WC-229 P4.7 |
| Thread Catalog type and real thread entries | Founder, then WBE configuration | Founder Actions (WD-23, WD-24) | Pricing estimate; each cost-incurring story |
| Procurement Ledger entry for 60 percent | Founder | Founder Action I-2 | Package authorisation |
| ADR text corrections | EA proposes; Founder accepts | ADR acceptance records (WD-22) | Increments that use the amendment |
| CSA text corrections (25 percent; goal revision; uncertain exposure) | PIE at integration; CSA confirms at review | Integration plan | Contract integration |
| Pillar register as Design Principles | CBA derives; Founder ratifies | Design Principle ratification (WD-25) | Conformance citations only |
| Read-only commercial and technical investigations | PIE | Authorisations I-7 (WD-39, WD-40) | Package approval; P6.1 |

## 6. Residual risks and verification limits
- Every commercial number remains an assumed upper bound until the read-back. No real-customer fact is claimed.
- D2's implementation state is the lifecycle policy's own statement, not a code reading by me.
- The two PIE refinements (goal revision, uncertain exposure) are proposals; the CSA has not confirmed them, and none is simulated.
- Counsel positions are open (consumer law, GST on refunds, processor fee, DPDP roles, retention, likeness and voice).
- The crosswalk marks institutional answers (EA, CSA, CBA, finding identifiers) as not needing a Founder decision; findings with Founder dependencies are mapped to a canonical decision.
