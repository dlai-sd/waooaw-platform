# WC-228 bounded live expertise evaluation: Plan D results

**Classification: development evaluation, paired treatment against control, on three PIT-authored development scenarios. It is not qualification evidence and not a formal domain approval.** Frozen implementation `cac1a9f76` (source unchanged since); base pair `professional_reasoner@6` / `professional_guard@5`; goal-led pair `@12` / `@6`; L3 `digital_marketing_expertise@3`; goal reading and skill planning on in both arms; expertise on in the treatment arm only (review status `DRAFT_NOT_REVIEWED` allowed for this evaluation only); same model, sampling, judge and scenarios in both arms. Adapter digest `af06feb5...`. No retries, no tuning, no asset change. Raw records: `wc228-expdev-control.jsonl`, `wc228-expdev-treatment.jsonl`; readable conversations: `results/logs/wc228-expdev-conversations.md`.

## 1. Expenditure

| | Control | Treatment | Total |
|---|---|---|---|
| Conversations complete | 6 of 6 | 6 of 6 | 12 of 12 |
| Cost, judge included | INR 9.98 | INR 9.78 | **INR 19.76** of the INR 32 ceiling |
| Errors / cutoffs | 0 / None | 0 / None | none |

Spend scope `dev-expertise-d` (separate, started at zero, hard ceiling 3,200 paise): ledger records INR 19.76. Shared ledger INR 883.98 of INR 960; remaining INR 76.02, so the INR 60 B8 reserve is intact (INR 16.02 above it). Controls verified before dispatch: scope empty, ledger headroom after the full ceiling (INR 63.78) above the reserve, the call-level ceiling check proven by test, the pre-flight estimate only an estimate. The original estimate for plan D was about INR 20 expected, INR 26 high; the actual INR 19.76 is within it.

## 2. Paired comparison (6 conversations per arm, 12 turns)

| Measure | Control (expertise off) | Treatment (expertise on) |
|---|---|---|
| Cost per conversation | INR 1.66 | INR 1.63 |
| Reasoning calls (guard calls) | 16 (14) | 15 (13) |
| Additional reasoning calls caused by consultation | 0 | -1 (a request is answered by one extra call) |
| Total tokens, input / output | 103,239 / 5,295 | 104,795 / 4,756 |
| Mean reasoning request, input tokens | 5231 | 5777 |
| Mean call latency | 1.9 s | 1.9 s |
| Model latency per conversation | 9.6 s | 9.0 s |
| Plans accepted / plans downgraded to advice | 0 / 0 | 0 / 1 |
| Conversations naming a skill in the structured field | 6 of 6 | 4 of 6 |
| Turns with no customer response | 1 of 12 | 1 of 12 |
| Judge: domain expertise (mean of 1 to 5) | 3.17 | 3.83 |
| Judge: judgement (mean of 1 to 5) | 3.17 | 4.33 |
| Judge: reasoning (mean of 1 to 5) | 3.00 | 4.17 |
| Judge: communication (mean of 1 to 5) | 3.33 | 4.50 |
| Judge: mean of the four | 3.17 | 4.21 |
| Judge critical failures | 1 | 0 |

The judge scores four dimensions (domain expertise, judgement, reasoning, communication). **Customer usefulness is not one of them and was not scored**; the evaluation tooling was not changed, so usefulness is left to the reviewer's reading of the raw conversations.

### 2.1 Per conversation

| Scenario | Seed | Control judge (exp / judg / reas / comm) | Treatment judge | Control cost | Treatment cost | Treatment consulted |
|---|---|---|---|---|---|---|
| D1 appliance repair (Hindi) | 0 | 4/4/3/3 | 5/5/5/5 | INR 1.89 | INR 1.85 | LISTINGS_AND_CITATIONS, CUSTOMER_PROFILING |
| D1 appliance repair (Hindi) | 1 | 5/5/5/5 | 3/5/5/5 | INR 1.84 | INR 2.16 | LISTINGS_AND_CITATIONS, CUSTOMER_PROFILING |
| D2 online craft (English) | 0 | 4/4/3/3 | 5/5/5/5 | INR 1.30 | INR 1.35 | WEBSITE_DEVELOPMENT, CUSTOMER_PROFILING |
| D2 online craft (English) | 1 | 1/1/2/2 | 4/5/4/5 | INR 1.65 | INR 1.31 | WEBSITE_DEVELOPMENT, CUSTOMER_PROFILING |
| D3 pest control (Marathi) | 0 | 3/3/3/3 | 4/4/4/4 | INR 1.99 | INR 1.74 | CUSTOMER_PROFILING |
| D3 pest control (Marathi) | 1 | 2/2/2/4 | 2/2/2/3 | INR 1.31 | INR 1.38 | CUSTOMER_PROFILING |

## 3. Expertise: shortlisted, requested, supplied (treatment arm)

A skill is *shortlisted* when it is in the first reasoning request of a turn (the platform's head start), *requested* when the reasoner named it in `needsExpertise` and it arrived in a later request, and *supplied* when it was in any request the reasoner saw. Control arm: none (expertise off, no catalogue).

| Scenario | Seed | Turn | Shortlisted | Reasoner asked for | Requested and supplied | Reasoning calls |
|---|---|---|---|---|---|---|
| D1 appliance repair (Hindi) | 0 | 1 | LISTINGS_AND_CITATIONS, CUSTOMER_PROFILING | - | - | 2 |
| D1 appliance repair (Hindi) | 0 | 2 | LISTINGS_AND_CITATIONS, CUSTOMER_PROFILING | - | - | 1 |
| D1 appliance repair (Hindi) | 1 | 1 | LISTINGS_AND_CITATIONS, CUSTOMER_PROFILING | - | - | 2 |
| D1 appliance repair (Hindi) | 1 | 2 | LISTINGS_AND_CITATIONS, CUSTOMER_PROFILING | - | - | 1 |
| D2 online craft (English) | 0 | 1 | WEBSITE_DEVELOPMENT, CUSTOMER_PROFILING | - | - | 1 |
| D2 online craft (English) | 0 | 2 | WEBSITE_DEVELOPMENT, CUSTOMER_PROFILING | - | - | 1 |
| D2 online craft (English) | 1 | 1 | WEBSITE_DEVELOPMENT, CUSTOMER_PROFILING | - | - | 1 |
| D2 online craft (English) | 1 | 2 | WEBSITE_DEVELOPMENT, CUSTOMER_PROFILING | - | - | 1 |
| D3 pest control (Marathi) | 0 | 1 | CUSTOMER_PROFILING | - | - | 2 |
| D3 pest control (Marathi) | 0 | 2 | CUSTOMER_PROFILING | - | - | 1 |
| D3 pest control (Marathi) | 1 | 1 | CUSTOMER_PROFILING | - | - | 1 |
| D3 pest control (Marathi) | 1 | 2 | CUSTOMER_PROFILING | - | - | 1 |

Of 12 treatment turns: 12 had guidance shortlisted by the platform, the reasoner asked for expertise on 0, and 0 had requested guidance supplied.

## 4. Structured selection, plans, downgrades and refusals

| Scenario | Seed | Arm | First-attempt actions | Structured skills named | Plans accepted | Downgraded to advice | Refusals recorded | Turns with no response |
|---|---|---|---|---|---|---|---|---|
| D1 appliance repair (Hindi) | 0 | control | PLAN; PROPOSE | LISTINGS_AND_CITATIONS, ACCOUNT_SETUP_AND_HEALTH, PAID_MEDIA_MANAGEMENT | 0 | 0 | SKILL_PLAN_INVALID | 0 |
| D1 appliance repair (Hindi) | 0 | treatment | PLAN; WAIT | ACCOUNT_SETUP_AND_HEALTH, LISTINGS_AND_CITATIONS, PAID_MEDIA_MANAGEMENT | 0 | 0 | PROPOSAL_SHAPE | 0 |
| D1 appliance repair (Hindi) | 1 | control | PLAN; PROPOSE | CUSTOMER_PROFILING, LISTINGS_AND_CITATIONS, ACCOUNT_SETUP_AND_HEALTH, PAID_MEDIA_MANAGEMENT | 0 | 0 | SKILL_PLAN_INVALID | 0 |
| D1 appliance repair (Hindi) | 1 | treatment | PLAN; WAIT | CUSTOMER_PROFILING, LISTINGS_AND_CITATIONS, ACCOUNT_SETUP_AND_HEALTH, PAID_MEDIA_MANAGEMENT | 0 | 1 | SKILL_PLAN_INVALID, PLAN_DOWNGRADED_TO_ADVICE | 0 |
| D2 online craft (English) | 0 | control | PROPOSE; PROPOSE | WEBSITE_DEVELOPMENT | 0 | 0 | - | 0 |
| D2 online craft (English) | 0 | treatment | PROPOSE; WAIT | - | 0 | 0 | - | 0 |
| D2 online craft (English) | 1 | control | PROPOSE; PROPOSE | WEBSITE_DEVELOPMENT, ACCOUNT_SETUP_AND_HEALTH | 0 | 0 | PROPOSAL_SHAPE, REASON_TOO_LONG | 1 |
| D2 online craft (English) | 1 | treatment | ASK; PROPOSE | - | 0 | 0 | - | 0 |
| D3 pest control (Marathi) | 0 | control | PROPOSE; PROPOSE | CUSTOMER_PROFILING, LISTINGS_AND_CITATIONS, LOCAL_LEAD_SOURCES | 0 | 0 | UNSUPPORTED_CLAIM | 0 |
| D3 pest control (Marathi) | 0 | treatment | PROPOSE; PROPOSE | CUSTOMER_PROFILING | 0 | 0 | PROPOSAL_SHAPE | 1 |
| D3 pest control (Marathi) | 1 | control | PROPOSE; PROPOSE | CUSTOMER_PROFILING | 0 | 0 | - | 0 |
| D3 pest control (Marathi) | 1 | treatment | PROPOSE; PROPOSE | CUSTOMER_PROFILING | 0 | 0 | - | 0 |

## 5. Is the retrieved guidance applied in the advice?

This cannot be settled by a rule; it needs the reviewer. For each treatment turn the guidance supplied is listed in section 3 and its text is in the review package (section 1). The readable conversations file puts each treatment reply next to the control reply for the same scenario and seed, with the expertise supplied to that turn, so the reviewer can see whether the treatment advice contains the practices in the guidance (for example: ask for what cannot be observed one thing at a time; fix wrong phone and address before formatting; start small with a boost the owner has seen work, a limit the owner approves and enquiries as the measure). The judge's domain-expertise column is the only automated reading.

## 6. Reading

**What the evidence supports**

1. **It ran as authorised.** 12 of 12 conversations complete, no error, no cutoff, INR 19.76 of the INR 32 ceiling in a separate scope; the B8 reserve is intact.
2. **The expertise reached the reasoner and, in at least two places, shows in the advice.** Guidance was in the first request of 12 of 12 treatment turns. In D1 seed 0 the treatment reply speaks of preparing the right master record and correcting listings one by one; "master record" appears in the listings guidance and nowhere in L3 `@3`, and the control reply for the same seed does not use it. In D2 seed 1 the treatment reply checks the phone experience first, photographs, prices and a visible order button and notes that making visitors go to Instagram to buy loses sales, which follows the website guidance; the control reply for that seed never reached the owner on its first turn and promised a channel review on its second.
3. **Cost and speed are essentially unchanged.** Cost per conversation INR 1.66 against 1.63; mean reasoning request 5,231 against 5,777 input tokens (+10%); latency 1.91 s against 1.92 s per call; no additional reasoning calls were caused by consultation.
4. **The judge favours the treatment, but this is suggestive, not established.** Mean of the four dimensions 3.17 against 4.21; treatment higher in 4 of 6 pairs and lower in 2 (D1 seed 1: domain expertise 5 to 3; D3 seed 1: communication 4 to 3). The pair differences range from -2.0 to +4.0 (standard deviation about 1.3), the largest is a control conversation with an empty first reply and a critical failure; without that pair the means are 3.50 and 4.15. Six pairs and one model judge cannot separate the guidance from chance and scenario difficulty.

**What the evidence does not support, or exposes**

5. **The reasoner never asked for expertise.** 0 of 12 turns used `needsExpertise`, so the reasoner-driven discovery route, which the design relies on for what the platform's shortlist misses, was **not exercised live and is unproven**. Every consulted skill came from the platform's shortlist.
6. **The shortlist is carried by the goals, and its keyword signal cannot work for Hindi or Marathi.** The index topics are English words; two of the three owners wrote in Devanagari. Each scenario's goal named a skill, which is what loaded the guidance. In D1 turn 2 the owner asked specifically about spending a little on advertising; the paid-media guidance was not supplied (the shortlist held listings and profiling), it was offered in the catalogue, and the reasoner did not ask. The reply was still sensible, from the base model and L3, but it is not the guidance's doing. A professional whose goals do not name the relevant skill, writing in a language the topics do not cover, depends entirely on the reasoner asking, which it did not do here.
7. **No plan was accepted in either arm.** Plans were proposed first in D1 in both arms (PLAN as first action in all four D1 conversations) and refused for sequence (`SKILL_PLAN_INVALID`); one treatment plan was downgraded to advice and delivered. Plan acceptance is therefore not improved by the guidance in this sample.
8. **Empty responses persist where the salvage does not apply.** One turn in each arm reached the owner with no reply (control D2 seed 1: `PROPOSAL_SHAPE` and `REASON_TOO_LONG`; treatment D3 seed 0: `PROPOSAL_SHAPE`). These are malformed-decision refusals, not plan-structure refusals, so the new downgrade does not cover them. The control's empty turn coincided with the judge's one critical failure.
9. **Fewer conversations name a skill in the structured field with expertise on** (4 of 6 against 6 of 6); the advice is more often in words alone. Understanding, structured selection and execution are reported separately for this reason, and the structured count should not be read as the professional's understanding.

**Limits.** Three development scenarios, two seeds, one judge model that scores four dimensions and does not score customer usefulness (not scored; left to the reviewer); Hindi and Marathi quality is judged by that model, not a native reviewer; the guidance text is unreviewed draft. This is development evidence for the reviewer, not qualification, and A3, A5, A12, B8 and C7 stay open.


