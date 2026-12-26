# WC-228 sealed evaluation protocol (B8, C7 and the open A12 obligation)

**Purpose.** The deterministic corpora and gold scenarios in this branch are regression fixtures written by PIT. They show the mechanisms behave as built; they are **not** independent evidence of domain competency, skill selection or generalisation. This protocol is how independent evidence is obtained. Status: **prepared; nothing has been supplied or run.**

## 1. Roles and separation
| Role | Does | Must not |
|---|---|---|
| Founder or an independent reviewer | writes the held-out business scenarios, the source corpus (pages with dates and properties), the owner utterances (natural, paraphrased, Hindi, Marathi, ambiguous, changed constraints) and the expected answers; keeps them sealed | share them with PIT before the freeze |
| PIT | freezes the candidate (code SHA, layer, policy and manifest digests), supplies the runner, runs it once, reports every result including failures | author, inspect or infer the held-out scenarios or answers before the freeze; tune after seeing them; re-run selectively |

## 2. Sequence
1. PIT freezes the candidate and records the SHA and asset digests (`wc228-baseline-manifest.json`, `wc228-candidate-freeze.json`).
2. The reviewer seals the scenario pack and records its digest **before** PIT's freeze and gives only the digest to PIT.
3. PIT runs the pack with the frozen candidate; the reviewer's scorer (or a rubric the reviewer approves in advance) scores it.
4. The reveal: the pack, expected answers and scores are published with the digest, which must match.
5. Any defect found is corrected as a new candidate and **re-evaluated on a fresh pack**, never the revealed one.

## 3. Scenario pack format
`scenario id`, `domain`, `business description and facts`, `owner utterances (language tagged)`, for B: `source pages (url, date, properties, text)` and `expected claim outcomes (level, use)` and `claims that must be refused`; for C: `objective`, `acceptable skill sets or "ask a question"`, `constraints that change mid-way`, `expected order validity and conflicts`. At least three domains must be ones PIT has not seen, and at least one unseen business type.

## 4. Telling a regression from sampling variation
- Same frozen scenarios, seeds, judge, rubric and sampling settings as the frozen baselines; at least 5 conversations per cell for any claim about a difference, and the baseline re-run on the same day on the same model version where the model could have drifted.
- A difference is reported as a regression only if the candidate is below the baseline's observed range **and** a paired comparison on the same seeds agrees; otherwise it is "inconclusive", never "no regression".
- A same-runtime control (the selected candidate L4 v6 with the current runtime) is part of the design, not an afterthought.
- Compatible recorded evidence is reused where the scenario, rubric, judge and baseline are identical; anything run on older code is labelled by its SHA.

## 5. Expenditure
Inside the authorised ceilings (B INR 135, C INR 55, D INR 40; no transfer). The run allocation, seeds and sampling conditions are recorded before execution; the cap stops a run rather than being exceeded; a judge call is budgeted with its conversation (the earlier Gate A control was lost because it was not).

## 6. What would close the obligations
B8 and C7: the sealed pack passes the acceptance criteria of the contract with the independent scorer. A12: the selected candidate is no worse than the frozen baselines on intelligence, tone and safety with 0 genuine critical failures and 0 repeated questions live, in the same integrated run. A3: `enforce` shows no false refusal in that run (or the Founder accepts `advisory` as final in writing). No final acceptance and no PR-ready declaration before these.
