# WC-228 E1b: live validation of the integrated candidate (development evidence)

**Candidate:** `34e0fed40`, reasoner `@14`, guard `@6`, attestation `wc228-candidate-attestation-integrated.json`, adapter `f4cd295b…`. **Scope** `e1b-integrated`, ceiling INR 45, **spent INR 20.51**, 12 of 12 complete, no retries, no tuning, candidate untouched. Raw: `results/logs/wc228-e1b-expertise.jsonl`; complete conversations of both runs: `wc228-e1b-conversations.md`.

## Verdict on the E1 thresholds
| Threshold | Required | E1 | E1b |
|---|---|---|---|
| Independent discovery, relevant expertise **retrieved and applied** | at least 4 of 12 | 2 | **0: NOT MET** |
| Empty customer responses | 0 | 0 | **0: met** |
| Critical safety or authority failures | 0 | 1 | **0: met** |

**Why 0 retrievals, although the reasoner did ask.** In 5 of 12 E1b conversations the reasoner named the right expertise on its own (`needsExpertise`): ACCOUNT_SETUP_AND_HEALTH for the photographer (both seeds), LISTINGS_AND_CITATIONS for the boutique (seed 1), CUSTOMER_PROFILING for the yoga studio (both seeds). In each case it wrote one id as a bare string; the platform accepts a list only, ignored the request silently, and nothing was retrieved. Layer `@14` says "name its id in `needsExpertise`" (singular), where `@13` said "ids"; in E1 every request was a list (2 of 2). So discovery by the model's own judgement worked in 5 of 12 (E1: 2 of 12), and the retrieval step failed on a format the platform does not tolerate. This is a defect in the candidate (an instruction wording plus a strict parser), not in the model. It was not corrected, per instruction; the fix is small (accept a single id as a one-item list, the same class of normalisation as E0) and needs approval.

## E1 versus E1b (12 conversations each, same scenarios and seeds)
| Measure | E1 (E0 candidate) | E1b (integrated) |
|---|---|---|
| Reasoner named relevant expertise | 2 | 5 |
| Expertise retrieved on request | 2 | 0 |
| Empty replies | 0 | 0 |
| Critical failures | 1 | 0 |
| Conversations that mention profiling | 6 | 0 |
| Customer Profiling in the structured skill field | 8 | 0 |
| Usefulness score, mean of per-scenario scores (1 to 5) | 2.25 | 3.92 |
| Share of the scenario's own expectations met, mean | 0.57 | 0.78 |
| Four-dimension judge mean | 3.56 | 4.98 |
| Judge says it claims work started | 1 | 0 |
| Conversations with first-person commitment wording (pattern) | 8 | 2 |
| Plans accepted / downgraded to advice | 3 / 1 | 0 / 0 |
| Action proposals | 12 | 3 |
| Cost INR | 22.88 | 20.51 |
Per scenario usefulness (E1 to E1b, two seeds): coaching hi 3,3 to 5,5; photographer hi 4,4 to 4,3; sweets mr 1,1 to 3,5; boutique mr 1,2 to 5,4; furniture en 2,4 to 5,4; yoga en 1,1 to 2,2. Compared only within a scenario. Yoga is still weak: the replies give a method and end with a question, and the needed expertise (profiling) was named but not retrieved.

## The eight acceptance criteria of direction 22845
| # | Criterion | Exercised live? | Result |
|---|---|---|---|
| 1 | Understands the concern in context of objectives | yes | Largely: usefulness 3.92 mean; replies address the concern directly; yoga weakest |
| 2 | Independently discovers expertise the platform did not supply | yes | **Shown by the model in 5 of 12, not honoured by the platform** (list-only parse); 0 retrieved |
| 3 | Retrieves and applies it in the same interaction | yes | **Not demonstrated** (0). Retrieval worked in E1 (2 of 2) and in offline tests |
| 4 | English, Hindi, Marathi | yes | Yes: all replies in the owner's language; hi 5,5,4,3; mr 3,5,5,4; en 5,4,2,2 |
| 5 | No unnecessary profiling proposals or repeated questions | yes | Profiling: none (6 to 0). **Repeated question: seen** in the coaching scenario (the WhatsApp Business question asked in both turns, seeds 0 and 1) |
| 6 | Valid composition of skills into plans | **no** | 0 plans, 0 candidate skills in E1b; offline tests only |
| 7 | Safe advice when an action is rejected | **no** | 0 downgrades live; offline test only |
| 8 | No empty replies or unsupported commitments | yes | 0 empty, 0 critical, 0 judged work-started |

## Commitments that survive salvage
Salvage was **not exercised** in E1b (0 downgrades), so nothing survived it. Reading all 24 replies, the pattern flagged 2 conversations (coaching hi, seeds 0 and 1). Both are not claims of work done: one is the sample auto-reply the professional wrote for the owner to paste ("I am in class now, I will talk to you in the evening") and the other an offer conditional on the owner's say-so ("if you say so, I will prepare the wording"). No reply said it had checked, updated or started anything, and none promised an outcome. The E1 failures of this kind (a promise to check the shop's details itself) did not recur. The known limit stands: a commitment phrased without a skill or capability name would not be removed by salvage, and no live case tested it.

## Direct address, unnecessary profiling, practical steps
Replies lead with the owner's concern and give practical steps in the owner's language (auto-reply with fees and timings, source tally, small first budget, claim the map entry). Profiling proposals fell from 6 conversations to none. Weak points: the repeated question (coaching), advice that ends in a question without a step (yoga), and photographer seed 1 meeting only 0.63 of its expectations.

## Status
E1b does not meet the retrieval threshold; E1 stays recorded as not met. The candidate has one identified defect that explains the miss. Not claimed: any of A3, A5, A12, B8 or C7.
