# Handover To The Chief Solution Architect: WC-226 Commercial And Operational Readiness

**From:** Chief Enterprise Architect (Office 04), 2026-12-22, under the Founder's delegated authority
**To:** Chief Solution Architect (Office 05); then Platform IT Expert (Office 10)
**Status:** Instruction and evidence. It grants no implementation, deployment, spend, provider, credential or activation authority. **The Founder accepted the architectural direction on 2026-12-22 (G-1, G-2 and their safeguards; F-6, F-10; the deferral of S9). Implementation is NOT authorised**: nothing here is built until the Founder separately authorises implementation in the current conversation. Where this brief and the contract differ, the contract and ledger control.
**Baseline:** `origin/main` = `a1a50a10`. Read the contract's section 4 before anything else.

## 1. What You Receive

| File | Purpose |
|---|---|
| `work-contracts/WC-226-commercial-and-operational-readiness.md` | The contract: outcome, evidence summary, four confirmed gaps with solutions, verification obligations, opportunity dispositions, 53 requirements (three deferred), four completion gates, priorities, components, coordination, roadmap advancement, Founder decisions, boundaries |
| `work-contracts/WC-226-requirements.yaml` | The ledger, bound to the contract digest |
| `work-contracts/WC-226-investigation-and-instruction-traceability.md` | Evidence for the ten areas, the seven-dimension assessment, the 62-row instruction reconciliation, limitations |
| `strategy/WAOOAW-ENTERPRISE-PRODUCT-MATURITY-ASSESSMENT-2026-12-22.md` | The enterprise context and roadmap milestones R0 to R8 this contract serves |

## 2. Fixed Decisions (do not reopen)

- Decisions D2 (no mid-period refund except a documented service failure) and D6 (payment succeeds without a GST identity and reconciliation reports it) stand. WC-226 changes neither.
- The Article XI position on the WC-213 removal operations is unresolved and is a constitutional-track matter. **No WC-226 code or test may call or extend `EraseRelationshipAsync` or `PurgeGoogleDerivedAsync`** (R032).
- Founder-configured package pricing is the runtime source of truth. No pricing decision is requested.
- The halting semantics of C-004 are unchanged by G-3.
- Existing artefacts are reused as they are: the real-money gate (`payment/money_gate.py`), the Founder go-live checklist (`go_live_checklist`, `GoLiveChecklist.tsx`), the lifecycle web controls (`LifecycleActions.tsx`), the money-event feed and `FounderAlertService`, the validation catalogue, the generic-platform fence.
- WC-172 and WC-192 are historical and are not recreated.
- **No live payment, provider call, deployment, Production action, customer traffic, spend or credential use is authorised.** Anything needing one is a Founder or external item, not a WC-226 task. A Razorpay TEST-mode run (R052) needs the Founder's credential and a separate authorisation and moves no real money.
- **Spending authority stays with the Founder.** No professional declaration may grant a quantity, funding ceiling or activation (R019).
- **Environment protection is proportionate.** Demo and UAT keep the existing automated verification and acceptance flow with no added reviewers; a protected Production environment is proportionate when Production is first authorised (F-6).

## 3. What You Must Do

1. **Run task 0** (below) before grooming any story; a false check returns the item to the Enterprise Architect.
2. **Groom the contract** into implementation-ready instructions for the Platform IT Expert: per story, the files, contracts, fixtures, adapters and validation infrastructure; common files across stories identified once; one Docker pass after each related batch; mandatory baseline, security, constitutional and exact-head checks retained. Do not reopen completed architecture without a material reason.
3. **Keep requirement traceability** to `WC226-R001` to `R053`. Mandatory engineering (Gate 1) is R001 to R024, R026 to R029, R031 to R037, R041 to R051 and R053 (F-10 is approved, so R053 is unblocked). **R025, R030 and R052 are commercial-prerequisite requirements reported under Gate 3, separately**, each `BLOCKED` with its named external condition (F-3, F-4, F-12 with separate execution authority) and never dropped. **R038 to R040 (S9) are deferred and are not delivery obligations.** Report completion against the **four distinct gates** of the contract: any blocked mandatory engineering requirement (for example R026 if the runner cannot host a real Temporal server) yields **`ENGINEERING_INCOMPLETE_BLOCKED`**; external commercial prerequisites never change that verdict and are reported separately; Razorpay TEST-mode verification (R052) is mandatory before commercial qualification and needs separate execution authority.
4. **Confirm sequencing** against section 9 of the contract (waves) and the coordination rules in section 10.
5. **Produce the optimised engineering sequence** and acceptance evidence plan for Office 10, including the qualification run (S8) as the closing evidence.

## 4. Task 0 Confirmations (read-only, recorded in the first pull request)

| # | Check | Blocks |
|---|---|---|
| 1 | Both deploy workflows have no halt reference today, and the actor allow-list used by `deploy.yaml` can be reused by a Founder-only halt workflow | S1 |
| 2 | The five reader suites for the grant format run in their own Docker invocations and the headroom test reproduces as XFAIL on the working baseline | S2 |
| 3 | Where `wbe:billing_halted` is cleared today (Founder-only, reason, audit) or that no such path exists (R014) | S3 |
| 4 | The money-event feed accepts additive kinds without a schema bump and `FounderAlertService` is kind-agnostic | S3 |
| 5 | Every caller of `FounderActionGenerator.maybe_create` and what it does with a False result | S3 |
| 6 | The deployed billing image never needs `security/FOUNDER-ACTIONS.md` (the runtime write can be removed safely) | S3 |
| 7 | The fence test's scan roots can include `src/billing-engine` and the current coupling baseline (three known: registry map, `"DMA"` attribution literal, Terraform trial allowance) | S4 |
| 8 | The manifest `billingProfile` block can carry the registry id and a trial allowance declaration additively, without a manifest version bump that breaks admission | S4 |
| 9 | The Docker runner can host a real Temporal test server for R026; if not, state the limit and keep R026 `BLOCKED` | S6 |
| 10 | The validation catalogue contract accepts a non-service component, else use the `quality-scripts` fallback and say so | S8 |
| 11 | Whether WC-225's synthetic Tutor and Agriculture fixtures exist at the time of S4, to reference rather than duplicate | S4 |
| 12 | The workflow token can read repository variables by API at run time and the read is fast enough to repeat before each mutating step; list every workflow with a cloud login, apply or release publish step | S1 |
| 13 | The issuer can publish a policy manifest and per-target policy secrets additively, and each of the five readers can load a per-target policy with a fail-closed default and a reader flag for rollback | S2 |

## 5. Engineering Boundaries And Designs To Follow

| Story | Follow | Do not |
|---|---|---|
| S1 halt (G-1) | Repository variable `WAOOAW_EMERGENCY_HALT` holding `{haltId, reason, actor, at}`; first job `halt-gate` plus a live re-check before each mutating step (R041); fail closed on an unreadable state (R042); best-effort cancellation of queued and in-progress runs recorded (R043); clear needs `haltId`, reason and cause reference, then a fresh plan (R044); the enumerated mutating workflows all carry the gate (R045); Founder-only set and clear dispatch | Read runtime state from CI; add an input that skips the gate; let the workflow enable anything; **claim protection beyond the mechanism**: an executing step completes, out-of-band changes and runtime activity are not covered |
| S2 headroom (G-2) | Option B retained: per-target policy secrets (`wid-policy-<service>`) with a policy manifest carrying version and rule digest (R046), atomic rotation (R047), fail closed (R048), three-phase shadow migration (R049), rollback by reader flag (R050) and exact authority preservation (R051), after the Founder chooses (F-5); ADR-046 amendment first | Add a live route; relax the test; fall back to a permissive rule or the old list once migrated |
| S3 notification (G-3) | Additive feed kinds `BILLING_HALTED`, `PROVIDER_RUNWAY_LOW`; the adapter returns True only if the event was durably recorded; metric plus scheduled-query alert rule referencing an action group | Add a billing-to-BP route (needs a new grant while G-2 is open); add a table; write a repository file at runtime; change halting semantics |
| S4 independence (G-4) | Extend the fence with a shrink-only baseline; resolve the registry id from the manifest; require attribution for catalogue-marked thread types; validate the **Founder-set** per-environment trial allowance against the admitted professional types and report gaps (R019) | Rename `"DMA"` to a constant; change DMA behaviour; add a Founder screen now; **let a professional declaration carry a quantity, funding ceiling or activation (a declaration names only unit kinds and grants no spending authority)** |
| S5 to S7 verification | Stand-ins labelled as such; chain tests extending existing ones | Call a live provider; run any removal operation |
| S8 qualification | A catalogue component, a runner writing evidence bound to the commit, static IaC checks, read-only settings checks that report `NOT_EVIDENCED` without a token; **four gate verdicts reported separately** (R037) and the mandatory money-gate prerequisite rows (R053; F-10 is approved) | Claim go-live readiness; mutate GitHub or Azure; merge the four gates into one verdict |
| S9 realised margin (**deferred**) | Design and requirements preserved for the first paying cohort | Build it now: it is not a current delivery obligation |

## 6. Coordination Rules

- **WC-225 (D, E, F):** WC-226 owns the halt gate in `deploy.yaml` and `environment-deployment.yaml`; WC-225 F8 rebases rather than editing it. Catalogue components use separate keys; the second merge rebases. WC-225 F fault #10 uses fake ports and WC-226 R026 to R028 use real components; neither consumes the other's code. WC-225's rule of no new workload route or grant stands; only WC-226 changes the grant format. Reference WC-225's synthetic fixtures, never duplicate. WC-225 PR A's record reconciliation is not touched.
- **WC-224:** no shared files.
- **Interim work:** none of WC-226 may delay WC-225's approved order D, E, F.

## 7. Founder Items That Gate Specific Work

| Item | Gates |
|---|---|
| F-2 halt authority list and flag location | R001 to R005 |
| F-5 trust-bundle direction | R006 to R009 |
| F-3 tax professional determination | R025 |
| F-4 refund-policy and deletion-statement reconciliation | R030 |
| F-14 activate deferred realised margin | R038 to R040 (deferred; not a delivery obligation) |
| F-12 TEST credential and separate authorisation | R052 (commercial readiness gate, not engineering completion) |
| F-10 mandatory safety prerequisites classification (**approved**) | R053 is a mandatory engineering requirement |
| F-1, F-6, F-7, F-8, F-9, F-11, F-13, F-15 | Not WC-226 engineering; see the contract, section 12 |

## 8. Definition Of Handover Complete

The Chief Solution Architect has recorded the task 0 results, returned an implementation-ready contract and sequence for Office 10, and kept all 53 requirements traceable (R038 to R040 as deferred). Completion is reported against the four distinct gates, with `ENGINEERING_INCOMPLETE_BLOCKED` whenever a mandatory engineering requirement is blocked and external commercial prerequisites reported separately under Gate 3. The Enterprise Architect remains available for the ADR work in R004 and R009 and the Platform Operations Agent specification review (F-15).

## 9. Author Review

Checked against the contract, the ledger and the instruction table. Every boundary above is taken from a verified finding or a recorded Founder decision. No independent review was requested.
