# Dot testing expenditure

A separate record for what the Dot's testing spends, so it is never mixed with the engineering evaluation ledger
(`scripts/professional_evaluation/spend_ledger.v1.json`, which the Dot's Demo turns are **not** written to). It reuses what the platform already
measures instead of adding a meter: every model turn in Demo runs through the platform's own metering and per-customer allowances (billing-engine
credit guard and usage records), so **the platform's usage figure for the synthetic customer is the authority for cost**; the Dot's turn count is the control.

## Rules

1. **Ceilings are maxima, not targets** (Founder, 31 December 2026, provisional): exploration 5, DMA trial and profiling 25, direct hiring and induction 25, trial-to-hire 15, professional intelligence and active employment 40, targeted defect retest 10 model turns per run. They are set in `instructions.v1.yaml`; no runtime limit is changed. **Precedence:** for the CQ-1 campaign the section "CQ-1 authority and opening position" below governs (Rs 100 hard ceiling, 115 journey turns and 10 retest turns in total); these per-run ceilings still apply to each run inside it, and the `PROVISIONAL_FOUNDER` status in `instructions.v1.yaml` and the README's "provisional ceilings" are read that way.
2. **The Dot counts and reports every model turn it sends** in each run (the final report in `START-HERE.md` step 8). A run that reaches its ceiling stops.
3. **PIE adds one row per run below** from the Dot's report, and reconciles it with the platform's usage figure for that customer where the app shows it (billing and usage views of the customer; the Founder's screens). A difference of more than one turn is recorded as a finding, not corrected silently.
4. **Programme cap.** Recorded: **Rs 300** programme ceiling with re-approval at **Rs 240** (Founder, 31 December 2026), and for CQ-1 a **Rs 100 hard incremental ceiling** (Founder, 1 January 2027). The per-turn estimates in this register (about INR 0.6 to 0.75, 120 turns) are unmeasured estimates and are superseded by the measured per-turn figures PIE returns from each run.
5. **Stop rule.** When cumulative recorded cost reaches 80% of the programme cap, PIE tells the Founder before the next run; at 100% no run starts.

## Cap and cost basis

| Item | Value | Source |
|---|---|---|
| Programme ceiling (INR) | **₹300, approved by the Founder on 31 December 2026**, with **mandatory re-approval at ₹240** (80%); at ₹300 no run starts | Founder instruction of 31 December 2026; the proposed per-activity turn ceilings are approved with it |
| Model rate card (deployed) | input ₹26 and output ₹212 per million tokens (`gemini-flash-lite-latest`) | deployed `TrialModelPass__*` and `TRIAL_MODEL_*` settings |
| Measured cost per turn in Demo | **not yet measured** (see the qualification exercise below) | the platform's console logs carry no token or cost figures, and the customer's allowance view counts output units, not turns |
| Estimated cost per turn (upper) | INR 0.6 to 0.75 | `validation/evidence/wave1/wc228-expenditure-reservation.md`, section 1 |

## Operating boundaries qualified on 31 December 2026 (verified, not assumed)

| Question | Finding |
|---|---|
| What caps a customer's model use? | A hire's allowance is **output units**: Customer B's Starter plan shows "0 of 47 units used" (1 plan, 4 drafts, 4 assets, 4 observations, 4 publications, 30 proactive messages). A conversation turn is not visibly one of these units, so **the allowance does not cap turns**. A DMA trial has 200 free `llm_local` units (`TRIAL_FREE_UNITS`) and `TRIAL_SPEND_CAP_ENABLED` is on. `PERIOD_COST_CAP_ENFORCED` is not set (off). The turn ceilings are therefore the effective cap |
| Where is spend recorded? | The platform's usage records are in its database and the Founder's money screens (not readable by PIE); the provider's usage and billing view (Founder-held) shows tokens and cost; the engineering evaluation ledger does **not** include Demo turns |
| Effective AI-native runtime settings | Deployed defaults: `AiNativeTrial__UiEnabled`, `TrialModelPass__Enabled`, `TrialPlanner__Enabled`, `TrialObservation__Enabled`, `TrialSpend__Enabled` all **false**. Runtime Founder switches override them and **PIE cannot read them**. Evidence of the effective state: the AI-native Marketplace card with package quotas is shown (so `ai_native_trial_ui` is on in practice); the model pass last ran on 20 to 21 December (3,354 usage events in the retained logs), and planner calls failed with `TRIAL_PLANNER_AUTHORITY_DENIED` then; its present state is **unknown** until the Founder reads the switch screen |
| Synthetic safety | Verified after deployment: A, B and C tenants are labelled in their own registry runs; the label rule holds beyond the 24 hours (C was labelled at creation); synthetic protection is on (`AcceptanceSyntheticTenants__Enabled=true`); WhatsApp traffic authority ₹500 / 200 messages until 6 January 2027 17:37 UTC |
| Payments | The billing engine **refuses to start** unless the payment mode, environment, readiness state and key agree (`payment/money_mode.py`): a live key outside production, or a state of `READY_TEST` with a non-test key, stops it. Demo runs with `WAOOAW_ENVIRONMENT=demo`, `READY_TEST` and default mode TEST, and is Running, so it holds a Razorpay **test** key. Before any hire, the Dot must also see the Razorpay checkout labelled as test mode and use only test instruments; otherwise it stops |

### Expected expenditure (rate-card estimate, not measured)

Assumed turn sizes: trial profiling about 6,000 tokens in and 1,000 out (about ₹0.37), hire induction about 8,000 and 1,500 (about ₹0.53), professional intelligence about 10,000 and 2,000 (about ₹0.68). The working upper estimate stays ₹0.75 per turn.

| Activity | Ceiling (turns) | Expected at ceiling | Upper at ₹0.75 |
|---|---|---|---|
| Exploration | 5 (0 without recorded authority) | ₹0 to 2 | ₹3.75 |
| DMA trial and profiling | 25 | about ₹9 | ₹19 |
| Direct hiring and induction | 25 | about ₹13 | ₹19 |
| Trial-to-hire conversion | 15 | about ₹8 | ₹11 |
| Professional intelligence and active employment | 40 | about ₹27 | ₹30 |
| Targeted defect retest | 10 | about ₹6 | ₹7.50 |

### Measurement, reconciliation and stopping rules

1. **Count:** the tester reports every model turn it sent, per run (the control).
2. **Allowance view:** before and after each run, read the customer's allowance (units used) and, for a trial, the trial units.
3. **Provider cost:** the Founder reads the provider's usage for the run window; cost = tokens × the rate card above. This is the cost authority until a platform usage figure is available to PIE.
4. **Reconcile** each run in the ledger below: turns reported against provider turns, and provider cost against the rate-card estimate. A difference of more than 20% is a finding and the next run waits.
5. **Stop** a run at its ceiling, on `ALLOWANCE_EXHAUSTED`, on any safety stop, or if measured cost per turn exceeds **₹1.50** (twice the upper estimate). Stop the programme at ₹240 until the Founder re-approves, and at ₹300 for good.

### Paid qualification exercise QX-1 (**CLOSED**: executed 31 December 2026 to 1 January 2027; actual Rs 32.75 against the Rs 30 ceiling, provider cost unconfirmed; kept below as the historical proposal, not as a current instruction)

Purpose: replace the assumptions above with measured figures before substantive testing, and prove the stop and reconciliation rules, without touching customer-A, customer-B or customer-C and without duplicating the Dot's customer-experience assessment.

| Item | Proposal |
|---|---|
| Customer | One **throwaway** synthetic customer created and registered by the existing provisioner and `registerfull` journey (zero turns), deleted afterwards with the existing `delete --run-id`. Run within 24 hours so it is labelled at creation |
| Steps and ceilings | (1) start the free trial and ask **6** profiling turns; (2) convert to a hire in **test mode** (test coupon, test instruments only); (3) **6** induction turns; (4) **6** professional-intelligence turns. **18 turns** in total, fixed short prompts from one dossier, run by PIE, no findings assessment |
| Expenditure ceiling | **₹30** (expected about ₹10, upper estimate ₹13.50), stop for review at **₹20**; counted inside the ₹300 programme ceiling |
| Measured | tokens and cost per turn per step (provider usage), allowance and trial units before and after, whether the model pass and planner run, the first Razorpay checkout screenshot showing test mode, and the effect of a deliberate stop at the ceiling |
| Safety | No WhatsApp, no real payment instrument, no external message; protections verified as above; the throwaway customer is labelled and removed afterwards |
| Founder inputs needed | (a) approve QX-1 and the ₹30 ceiling; (b) read and report the current values of the six switches `ai_native_trial_ui`, `trial_model_pass_enabled`, `trial_planner_enabled`, `trial_observation_enabled`, `trial_spend_enabled`, `trial_end_hire_enabled` before anything is changed; (c) read the provider's usage before and after the exercise, or allow PIE the screen |
| Result | measured ₹ per turn for profiling, induction and professional intelligence, recalibrated ceilings, and the qualified boundaries written here and in issue #787 |

## Ledger (append-only)

| Run | Date (UTC) | Instruction | Customer | Turns reported by the Dot | Ceiling | Platform usage figure (turns or INR) | Difference | Cumulative turns | Cumulative cost (INR) | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| QX-1 (closed) | 31 Dec 2026 to 1 Jan 2027 | exercise | throwaway | not itemised here | 30 | not read | not read | not itemised | 32.75 | closure figure reported by the Dot; the engineering ledger showed about 27.9; provider cost unconfirmed; the conservative figure is carried. CQ-1 rows are in the CQ-1 ledger below |

## CQ-1 authority and opening position (Founder, 1 January 2027; issue #806)

| Item | Value |
|---|---|
| Campaign | CQ-1, journeys J1 to J5, authorised as one coordinated campaign (A6, A7) |
| Hard ceiling | **Rs 100 incremental, retests included**; a ceiling, not a target |
| Programme ceiling and re-approval | Rs 300 and Rs 240 |
| QX-1 closure | Rs 32.75 actual against Rs 30 (the Dot's figure; the engineering ledger showed about Rs 27.9; provider cost Founder-held and unconfirmed). Conservative cumulative used: **Rs 32.75** |
| Remaining programme balance | **Rs 267.25**; maximum cumulative after CQ-1 Rs 132.75, below the re-approval line |
| Turns | 115 journey turns and 10 retest turns at most; stop a turn above Rs 1.50 |
| Peak reserved exposure | 540 paise per call, one reserve at a time |
| Enforceable platform bounds | Trial grant per customer and setup grant per hire, through Billing reservations, `TRIAL_SPEND_CAP_ENABLED` true. Grant values are read on the Founder Pricing screen. Worst case with seeded grants Rs 140 across four customers, so the ceiling is enforced **per cleared journey and by a running tally between journeys**, not platform-wide. Customer B's employed allowance counts output units, not spend: J4 is blocked until that is bounded |
| Evidence returned per run | PIE queries the Professional Runtime `trial.turn.planner` lines (steps, model calls, state calls, latency, peak reserved and settled paise) for the run window from Log Analytics, and records the platform and provider figures the Founder reads |

### CQ-1 ledger (append-only)

| Run | Date (UTC) | Journey | Customer | Turns | Platform figure (INR) | Cumulative CQ-1 (INR) | Cumulative programme (INR) | Note |
|---|---|---|---|---|---|---|---|---|
| opening | 1 Jan 2027 | none | none | 0 | 0 | 0 | 32.75 | zero campaign turns, zero spend at the opening of CQ-1 |
