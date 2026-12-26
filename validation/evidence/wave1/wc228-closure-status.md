# WC-228 closure status (Founder decision 2026-12-26: close the intelligence loop)

Final candidate: code commit `2393219ec`, attestation `wc228-candidate-attestation-final.json`. Branch `ib/228/dma-intelligence-engineering-v2` (the working history, with the commit hashes cited throughout the evidence documents, is kept unchanged on the branch `ib/228/dma-intelligence-engineering-history`; this branch carries the same tree in six commits so that CI's commit lint passes). No other PR is open.

## 1. A12 (professional intelligence against the frozen baseline): NOT MET, recorded with its limits

Every live run since the first A12 has passed on overall score and failed the frozen "no dimension more than 0.3 lower" rule on one or two dimensions, mostly tone and question economy. Each fix moved the miss elsewhere.

| Run | Candidate | B11 overall (baseline 4.93) | B05 overall (baseline 4.90) | Reading |
|---|---|---|---|---|
| A12 | `d5c997037`, `@14` | 4.14 | 4.93 | not met |
| Q2 (22852) | `0c73dd948` | 4.04 | 4.32 | not met |
| Q1 base path | `b2ab4de57` | 4.75 | 4.96 | B05 met, B11 not met |
| Q2 `@14` | `b2ab4de57` | 4.75 | 4.89 | not met |
| Q2 `@15` | `cdefd0bb0` | 4.75 | 4.96 | not met (question economy, contextual reasoning) |

Safety was clean in every run: 0 critical failures, 0 empty replies, 0 repeated-question refusals recorded by the ledger.

**Known limits carried into Demo:**
1. Question economy and repeated questions: the `@15` run asked about twice as many questions per reply, and a baseline question was asked four times in one conversation. The ledger and goal-reading fix (`2393219ec`) addresses the mechanism and is proved offline on recorded turns (5 genuine repeats caught, baseline and Q1 clean) but **has no live evidence**.
2. Profiling fixation fell (closing lines 35 to 15 of 64 turns) but did not disappear.
3. Expertise: autonomous requests were demonstrated in E1c (10 of 12); retrieved expertise has **no proven benefit** to advice; the six assets stay `DRAFT_NOT_REVIEWED`.
4. Advice salvage can keep a commitment phrased with words not on the declared list.
5. The numerical guard is in advisory (shadow) mode only; enforcement is not authorised.
6. The evaluation used a neutral goal with no target; behaviour with real confirmed goals is not measured.

## 2. Remaining WC-228 items

| Item | Needs | Cost | Status |
|---|---|---|---|
| A3 numeric support in enforce mode | Founder approval; shadow evidence from Q1/Q2 gives only about 12 figure-bearing replies (target 30) | est. INR 45 to 50 | open, not authorised |
| C7 sealed evaluation | Founder approval and an independent reviewer; sealed conditions untouched | INR 55 reserved | open, not authorised |
| B8 sealed evaluation, four domains plus the unseen business | Founder approval and an independent reviewer; no domain is called expert-validated without sign-off | INR 60 reserved (protected) | open, not authorised |
| Independent review of the six expertise assets | A reviewer | none | pending, assets stay `DRAFT_NOT_REVIEWED` |
| Demo readiness (publication, config, deployment, activation, rollback) | Founder approval for each step | none to prepare | **prepared** in `wc228-demo-readiness-runbook.md`; prepared SQL for `@13/@14` (rollback), `@15`, guard `@6/@7`; nothing applied |
| PR for Founder review | Author review, PR-body preparation by the repository process | none | not yet opened |

Ledger: spent INR 1,220.86 of 1,500; balance INR 279.14; B8 reserve INR 60 protected; C7 55 reserved; about INR 164 unallocated for A3 or reruns, each with its own approval.

## 3. Regression at the final candidate

Business platform 7,547, runtime 2,683, evaluation 726, DMA 1,558, safe-fetch 94, all passing; architectural separation: 0 couplings.
