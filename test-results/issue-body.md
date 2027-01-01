## Status first

| Item | State |
|---|---|
| Demo deployment of PR #804 (run 53154905489, commit `0d3d04b02`) | **Failed in the database update**, at `99zzzzzzzz-wc236-11-billing-hire-start-one-per-trial.sql`: `must be owner of table hire_starts`. The run stopped there, so **no service was redeployed**; Demo still runs the previous service versions. The earlier update files are additive and idempotent |
| Cause and repair | The principal hand-off makes `bp_owner` the owner of every `business` table; the file assumed `wbe_owner`. Reproduced and proven in Docker (bp_owner, wbe_owner, unexpected owner, second run). Fix: PR #805 (one SQL file and the infrastructure pin) |
| Technical readiness | **Blocked until #805 is merged and Demo is redeployed.** No customer journey has run, and none will run against a partly deployed Demo |
| What I can and cannot verify myself | I have no Azure or Demo database access. I verify from the deployment run artifacts and logs, and from what the customer interface and the Founder screens show. A read-only catalog check of the migrations needs your recorded authority (request A2) |

## 1. Readiness checks after the redeploy (no spend)

1. Deployed commit and image digests equal the merged head (run artifacts and the running revisions the run reports).
2. All five migrations applied; `hire_start_quarantine_open` and `trial_hire_link_quarantine_open` listed (open rows are historical duplicates, never hidden); the unique indexes present; application roles can read and write only what they should.
3. Service health and cross-core connectivity; effective settings read back on the Founder switches view (value, source, superseded static value).
4. Synthetic customer isolation: synthetic tenant label present, `AcceptanceSyntheticTenants__Enabled` on, external delivery suppressed for non-sandbox recipients, payments in test mode only.
5. Purchase readiness, reconciliation, model-policy enforcement and the two publication and activation switches are in their approved state; no publication, admission, activation or spend has happened.

## 2. Professional readiness (from the repository and the deployed pins; no spend)

| Finding | Evidence | Consequence |
|---|---|---|
| The L3 expertise layer in force is `digital_marketing_expertise@1`, marked DRAFT and NOT DOMAIN REVIEWED | layer header; register D4 | Unreviewed, so **not commercially qualified**. Qualification results are reported as "on unreviewed assets" until the DMA Review Expert has reviewed and you have decided on publication |
| L3 v2 and v3 exist, unpublished; v3 is a shorter candidate | layer files | Review before any publication; nothing is substituted |
| Nine layer files carry the NOT DOMAIN REVIEWED marker: the L3 v1 in force and L3 v2, and seven L4 skill layers, including customer profiling, market research and maturity and content calendar (the three admitted skills) | layer files | All three admitted skills run on unreviewed instruction layers. One independent review round covers them (request A5) |
| Only 3 of 41 catalogued skills are admitted; two declared skills are not admitted | register D1 | Not offered; admitting them is a separate, later act |
| Languages: none has a qualified reviewer yet | register D5 | Competency cases cover en, hi and mr on synthetic output; claims stay as they are |

Independent competency assessment uses the existing DMA Review Expert role and the competency cases (knowledge, methodology, diagnosis, judgement, uncertainty, collaboration, work-product integrity, reasonable outcomes). A technically successful conversation is not treated as proof of competence; the Dot's transcript is read against the dossier facts.

## 3. One integrated campaign (CQ-1): 22 requirements, six journeys

| Journey | Customer and start state | Turns (ceiling) | Requirements evidenced |
|---|---|---|---|
| J1 Trial | customer-A, fresh trial, dossier `salon-new` | 25 | R001 R003 R004 R006 R008 R009 R010 R011 R012 R013 R015 R018 R020 R022; R007 observed on the trial reservation |
| J2 Direct hire | customer-C, no trial, no hire, test-mode payment | 25 | R021 (an unavailable offering cannot capture payment, then the positive path), R001 R002 R003 R010 R008 |
| J3 Trial-to-hire | customer-A after J1 | 15 | R005 R006 R007 R008, R020 (no repeated profiling), R001 |
| J4 Continuing relationship | customer-B, hire ACTIVE | 40 | R003 (advice, proposal and execution kept apart) R004 R011 R012 R013 R015 R022 |
| J5 Operational trust | a **throwaway** customer-D, plus the existing deterministic suites; two rapid messages inside J1 and J4 | 10 | R019 (stop, authorised release, repeated stop, no new work after stop), R007 and R016 (recovery, read from the obligation views), R020 (ordering and corrections), R008 (pricing parity), R009 |
| J6 Competency review | no customer; the Review Expert reads L1 to L4, versions and the J1 and J4 transcripts | 0 | R011 R012 R013 R017, and classifies each defect as activation or expertise |
| J7 Retirement (only after J1 to J6 pass) | none | 0 | R014 |

Common to every journey: the customer interface only; the Dot plays the owner from the dossier and never reads the held-out answers; PIE collects, from the same journeys, the correlated evidence listed below; findings go to `synthetic-finding` issues and the Dot retests them independently.

**Correlated evidence per journey:** end-to-end latency per turn, planner steps and the share that changed the reply, model calls, Business Platform state calls, provider cost, institutional cost and customer charge, peak reserved exposure, settled consumption and open obligations, compared with the WC-235 and WC-236 diagnostic baselines (57% of model cost in no-effect planner steps, 38 no-op observations in 10 turns). Fewer calls or lower cost are never counted as better intelligence on their own.

**Hard stops:** a real payment prompt or a payment that is not test mode; any message outside the sandbox; a host other than Demo; a credential on screen; allowance exhausted; measured cost above Rs 1.50 per turn; an open reconciliation obligation after a run; a charge that differs from the settled consumption; a refused purchase-readiness check that does not match the expectation.

**Expenditure:** at most 115 model turns (105 plus 10 for the stop scenario) and 10 retest turns. At the recorded upper estimate of Rs 0.75 per turn this is at most **Rs 94**, inside the approved Rs 300 programme ceiling (re-approval at Rs 240). **Peak reserved exposure** is one call's reserve, 540 paise, per turn, and each customer is bounded by its own grant: trial Rs 50, setup grant Rs 20, and the hired allowance.

## 4. One consolidated Founder authorization request

| # | Authorization | Why it is needed |
|---|---|---|
| A1 | Merge #805, then dispatch the Demo deployment again | The deployment failed before any service changed |
| A2 | A **read-only** catalog verification job on Demo (constraint, index, grant and view definitions only; no business row; deleted afterwards), as done for the goal-status check | I have no other way to verify the migrations and roles |
| A3 | Demo configuration in one sitting: the Founder switches in `register/configuration.md` (AI-native trial, planner, spend, model pass, conversation layer, professional loop, daily ceiling, admission not paused), and authority for **one** Demo settings PR that I prepare: purchase readiness enabled (fail closed) and wallet reconciliation enabled with the 10-minute grace. Model-policy enforcement stays observe | The journeys cannot run with these off, and R021 and R007 cannot be evidenced without them |
| A4 | State-changing authority and test-mode payment for customer-A (trial, then hire), customer-B, customer-C and one new throwaway customer-D (stop is irreversible) | Recorded in `register/customers.md`; no real card, UPI handle or phone |
| A5 | The DMA Review Expert review of the L3 and L4 layers and the competency cases, by reviewers **independent** of the authors (you name them; the role needs no named holder), with publication only after it and only with your decision | Unreviewed assets are not commercially qualified |
| A6 | The expenditure above within the Rs 300 ceiling, and the provider usage reading as the cost authority | Measured cost per turn is still unknown |
| A7 | Your sentence to start each journey ("Test DMA trial" and so on) | The Dot starts from your sentence |

**Not requested:** real WhatsApp (needs its own authorization and verified synthetic recipients), production or UAT access, asset publication, admitting more skills, claiming more languages, or any switch beyond A3.

Until A1 is done, no journey starts. I will not enable a switch, publish an asset or spend on a model call without the matching item above.
