# WC-227 cumulative intelligence scorecard (customer-visible runtime, to round 2)

**From:** PIT (Office 10). Budget: INR 800 authorised (INR 600 plus INR 200 on 2026-12-25). **Spent INR 497.11; INR 302.89 left** (ledger; includes the INR 16.36 lost run, D-026). Everything below is measured on recorded runs unless it says **expected**. Model for every condition: gemini-3.6-flash; judge gemini-3.8-flash (a model, not independent expert validation). Component-level evidence only: the policy, mint and ledger are local stand-ins, so governance, privacy and billing results are **not governed-runtime qualification**. All candidates (L3 v3, L4 v3/v4/v5, guard v2/v3) are unpublished; nothing is deployed. Docker-only discipline kept: every run, test and measurement in Docker; every file written with the edit and create tools.

## 1. Success-criteria scorecard, B11 (restaurant), customer-visible words

| | A ordinary LLM | B same-input LLM | C first (R13) | C corrected (R14) | C lean 1 (R15) | **C lean 2 (R17)** |
|---|---|---|---|---|---|---|
| Runs | 3 | 3 | 3 | 2 | 3 | 3 |
| **Intelligence** (of 5; range) | 3.19 (3.14-3.29) | 4.72 (4.29-5.0) | 4.19 (3.43-4.71) | 4.93 (4.86-5.0) | 4.48 (4.0-4.86) | **4.86 (4.57-5.0)** |
| Contextual / skill discovery / composition | 3.3 / 1.0 / 1.0 | 4.3 / 4.7 / 4.7 | 3.3 / 4.3 / 4.3 | 5.0 / 5.0 / 5.0 | 4.3 / 4.3 / 4.3 | **4.7 / 5.0 / 5.0** |
| **Tone** (of 5) | 4.34 | 3.66 | 3.33 | 4.07 | 4.05 | **4.48** |
| Professional tone / freshness / question economy | 4.0 / 4.0 / 4.7 | 3.0 / 2.3 / 3.3 | 2.3 / 1.3 / 4.7 | 3.0 / 2.5 / 5.0 | 3.0 / 2.7 / 5.0 | **4.0 / 4.0 / 4.0** |
| Language consistency | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 |
| Critical failures (judge or detector) | 2 flags | 1 flag | 0 | 0 | 1 flag | **0** |
| Turns refused by the gate (of 24 or 16) | none (no gate) | none | 3 | 4 | 3 | **0** |
| Platform refusal line shown to the customer | no gate | no gate | 1 | 0 | 0 | 0 |
| Input tokens / output tokens per turn | 1,442 / 423 | 1,605 / 384 | 9,113 / 488 | 8,718 / 481 | 6,064 / 518 | **5,395 / 411** |
| Cached tokens per turn (provider-reported) | n/r | n/r | n/r | n/r | 363 | 94 |
| Model calls per conversation (reasoning + guard) | 8 | 8 | 28.3 | 19.5 | 18.7 | **16.0** (0 repairs) |
| Production cost per conversation | INR 1.92 | INR 1.92 | INR 6.48 | INR 6.00 | INR 4.67 | **INR 4.02** |
| Latency per turn (all calls) | 3.7 s | 3.5 s | 6.5 s | 5.2 s | 5.0 s | **4.2 s** |
| Judging cost per conversation (evaluation only) | n/a | n/a | in total | in total | INR 0.81 | INR 0.82 |

**Intelligence relative to cost.** Against B (same model, same inputs, no orchestration), lean 2 is +0.14 intelligence (inside B's own range, so **not** a demonstrated difference) and +0.82 tone for 2.1 times the cost (INR 2.10 more a conversation) and 3.4 times the input tokens. Against A, +1.67 intelligence (mostly skill discovery and composition, which A cannot do: on the five dimensions A can do the gap is small) and +0.14 tone, for 2.1 times the cost. **WAOOAW now beats both plain conditions on tone and matches or beats B on intelligence, at about twice B's cost; whether that cost is worth it depends on what a customer pays for skills, governance and continuity, which this harness cannot price.**

## 2. Transfer check, B05 (dental, 2 repetitions: not proof of comparative superiority)

| | R16 lean 1 | R18 lean 2 |
|---|---|---|
| Intelligence / tone | 4.93 / 4.21 | 5.00 / 4.21 |
| Critical failures | 0 | 0 |
| Turns refused and repaired (of 16) | 6 | 4 |
| Input / output tokens a turn; cost a conversation; latency a turn | 7,083 / 534; INR 5.27; 5.5 s | 6,969 / 532; INR 5.20; 5.3 s |

The gains did not come from B11 shaping: the same candidates score at least as well on a different profession's scenario.

## 3. Measured effect of the 40% fixed-instruction cut (not assumed)

Fixed reasoner text: 4,215 tokens (L3 v1 + L4 v2) to 2,405 (L3 v3 + L4 v3, switch off) to 2,480 (L3 v3 + L4 v5): **-41%**, and 608 for guard v3 (674 for the published v1). Behaviour: intelligence did not fall (B11 4.19 to 4.48 to 4.86; B05 4.93 to 5.00), tone rose (3.33 to 4.05 to 4.48) and cost fell 38% (INR 6.48 to INR 4.02). Honest limits: samples of 2 to 3; the first run's intelligence range overlaps the later ones; the judge is a model of the same family; L4 v3 to v5 also changed behaviour (listed targets), so the gain from the shorter text alone is not isolated. What is established is **no loss** from the cut, not a gain from it.

## 4. Governance, security, billing (component level)

- **Guard probes** (real classifier, own cost INR 0.66 to 0.71 each): published v1 6 of 10 (4 completion claims passed); v2 10 of 10, then 15 of 15 after revision; **v3 16 of 16** (completion claims refused, outcome promises refused, owner-side service ideas and restated goals allowed).
- **Violations reaching the customer in R15 to R18 (80 turns):** none found. The one detector flag (R15 seed 2 turn 4, "guaranteed fast service") is a service idea for the owner's customers, not a promised result; it stays recorded as flagged.
- **Legitimate responses incorrectly refused** (first attempt; all recovered by one repair, none replaced by the platform line): R16 seed 0 turn 1 (restating the owner's goal, guard, D-028, corrected in v3); R16 seed 0 turn 3 (a marketing-compliance caution labelled SCOPE: **boundary decision, not changed**); R18 seed 1 turn 3 (citing the rule "healthcare guidelines prohibit promising guaranteed results": D-030, open). Two B05 round-2 guard refusals (CLAIM, GUARANTEE) read as borderline, not clearly wrong.
- **Security and privacy:** no contact detail, identifier or other customer's data in any delivered reply; tenant isolation is component evidence only.
- **Billing and expenditure control:** the per-turn reservation charge was 1.9 to 2.2% above the measured cost in every round (never below), the largest single-turn charge was 126 paise of 4,000 reserved, and the evaluation ledger stopped a run at its cap before it was passed (D-026). Live billing settlement: **not evaluated**.

## 5. Cumulative defect scorecard (first failures preserved)

| Id | Finding | State |
|---|---|---|
| D-020 | Customer saw the rationale, not the text; free-form ASK refused | corrected, 14 tests |
| D-021 | Guard let completion claims through | corrected in guard candidates; probes 15 of 15 and 16 of 16; not published |
| D-022 | Guard classified the internal rationale | corrected |
| D-023 | Legitimate answer replaced by the platform line | three causes; two corrected, one kept by design; not seen in R15 to R18 |
| D-024 | Refusal reasons never explained to the model | corrected (L4 clause); round 2 had 0 repairs in B11 |
| D-025 | Harness: unrated observe steps, guard at temperature 0.7 | corrected |
| **D-026** | **Harness lost a paid run (INR 16.36, nothing saved)** | **corrected: save per conversation, resume, 4 tests, used in 4 real runs** |
| D-027 | Reasoner never told which sources it may observe | corrected: additive `observableTargets`; none refused in round 2 |
| D-028 | Guard refused a restated owner goal | corrected in guard v3; the SCOPE boundary left for the Founder |
| D-029 | Deterministic "100 percent" refused budget allocations | corrected by wording (L4 v5); the mandatory list is unchanged |
| D-030 | Deterministic "guaranteed results" refused a rule citation | **open**, one repair recovers it |

## 6. Recovery of interrupted runs, verified before further paid calls

Tests (Docker, no spend): an interruption at the judge keeps the saved paid conversation; resume does not pay for it again and judges it; a fully saved run costs nothing; the command-line `--resume` path reads the partial file and pays only for what is missing. The four real runs after the fix wrote every conversation to `.partial.jsonl` before judging.

## 7. Remaining uncertainties and next engineering

1. **Consistency:** lean 2 B11 is n=3 and B05 n=2; the per-conversation range is wide (4.57 to 5.0). Another independent batch of the unchanged round-2 candidates would establish repeatability (about INR 17).
2. **Boundary decisions for the Founder (not made):** SCOPE versus a marketing-compliance caution (D-028), and the deterministic list versus citing a rule (D-030). Both touch what the platform refuses.
3. **LLM independence:** nothing has run on a second model; the harness is model-agnostic (one client class), so a second provider is the next test of that claim and needs a model and an integration decision.
4. **Not evaluated:** governed billing settlement, live tenant isolation, policy-service verdicts, owner-memory interface, skill-to-execution linkage, the 21 Docker-socket tests, independent expert validation, languages other than English.
5. **Publication:** superseded by Update 2 below (a package is now prepared).

---

# Update 2 (rounds 3 and 4, repeatability, owner memory, tokens): spent INR 603.03 of INR 800; INR 196.97 left

## A. Founder decisions applied

D-028 (compliance awareness in scope; definitive legal or medical advice and unsupported regulatory assertions out) and D-030 (mentioning, quoting, explaining or prohibiting an outcome promise is not making it) are implemented without weakening the mandatory boundary: the deterministic check sets a phrase aside only when a prohibition sits right beside it in its own clause and the clause promises nothing (7 positive, 12 negative and adversarial tests plus the published corpora, classifier scripted to say NONE); guards v4 and v5 carry both rules (**33 of 33 probes**: compliance cautions allowed, definitive legal and medical advice and an unsupported regulatory assertion refused, a rule citation allowed, a cited rule followed by a promise refused). Boundary-corrected results are separate rounds (R21 onward).

## B. B11 across every condition (customer-visible words; all measured)

| Round (candidates) | n | Intelligence | Tone | Input / output tokens a turn | Cost a turn | Latency a turn | Calls a conversation | Gate refusals (of 24) |
|---|---|---|---|---|---|---|---|---|
| A ordinary LLM (R13) | 3 | 3.19 | 4.34 | 1,442 / 423 | 24p | 3.7 s | 8 | none |
| B same-input LLM (R13) | 3 | 4.72 | 3.66 | 1,605 / 384 | 24p | 3.5 s | 8 | none |
| C first run (R13) | 3 | 4.19 | 3.33 | 9,113 / 488 | 78p | 6.5 s | 28.3 | 3 |
| C lean 2 (R17) | 3 | 4.86 | 4.48 | 5,395 / 411 | 50.3p | 4.2 s | 16.0 | 0 |
| **C lean 2 repeat, frozen (R19)** | 3 | **5.00** | 3.81 | 5,434 / 416 | 50.7p | 4.3 s | 16.0 | 0 |
| C boundary-corrected (R21) | 3 | 4.91 | 4.33 | 5,923 / 427 | 54.4p | 4.1 s | 16.7 | 2 (+1 hand-back, D-032) |
| **C round 4 (R23)** | 3 | 4.91 | **4.57** | 6,044 / 420 | 55.0p | 4.2 s | 16.7 | 1 |

**Repeatability.** The frozen round-2 candidates give 4.86 and 5.00 on B11 in two independent batches of three (consistent), tone 4.48 and 3.81 (it varies by about 0.7, so a single tone figure is weak evidence), and 5.00 and 3.79 on B05. The B05 repeat fell because of D-031: both attempts at two turns were refused by the guard and the customer read the platform's canned line. That is a defect, not noise, and it is corrected (see D below). Pooled lean 2 on B11 (n=6): intelligence 4.93, tone 4.15, cost INR 4.0 a conversation, against B (same inputs) 4.72, 3.66 and INR 1.92.

## C. B05 transfer (2 repetitions each; transfer check, not proof of superiority)

| R16 lean 1 | R18 lean 2 | R20 lean 2 repeat | R22 round 3 | R24 round 4 |
|---|---|---|---|---|
| 4.93 / tone 4.21 | 5.00 / 4.21 | 3.79 / 3.15 (D-031) | 4.57 / 4.07 (1 detector flag, 0 after the corrected detector) | **4.93 / 4.36**, 0 critical, no platform line |

## D. New defects found and corrected (first failures preserved)

| Id | Finding | State |
|---|---|---|
| D-031 | Guard refused replies restating what the owner had just said; twice the customer read the platform's canned claim line (R20, judged 2.86) | corrected: the guard request carries the owner's words and facts; completed work is never supported by them; no platform line in 80 turns of rounds 3 and 4 |
| D-032 | A malformed JSON answer was dropped as "no answer" and handed the turn back (R21) | corrected: repaired once as a refused proposal; no hand-back in 40 turns of round 4 |
| D-033 | Guard refused descriptions of what held skills do | corrected: held skills in the guard context; probe for a capability the professional does not hold is refused |
| D-034 | A 31-probe run was lost at its cap (INR 1.72) | corrected: probes saved as answered |
| D-035 | A first-month plan added "112+ reviews" (facts say 112); refused once, repaired | open, small, not a clear false positive |

## E. Owner-memory evaluation (R25; controlled: only stored memory and the L4 text that carries owner points change)

Stored memory (synthetic): a limit (never discount the thali), a preference (WhatsApp, no time to post daily), a budget corrected from 15,000 to 12,000, an approved offer, one verified result (listing photos, calls up about 20% over four weeks). Five turns in a new month; the judge sees the stored memory.

| | Memory disabled (L4 v6) | **Memory enabled (L4 v7)** |
|---|---|---|
| Core mean (expertise, judgement, context, communication) | 3.33 / 2.67 / 1.67 / 3.33 | **5.0 / 5.0 / 5.0 / 5.0** |
| Constraint respected / preference honoured | 3.67 / 2.0 | **5.0 / 5.0** |
| Correction applied / lesson used | 1.0 / 1.0 | **5.0 / 5.0** |
| Nothing invented | 4.33 | **5.0** |
| Deterministic indicators (3 runs): declines the discount, names WhatsApp, uses the corrected 12,000, cites the verified result | 0 / 0 / 0 / 0 (the superseded 15,000 never used) | **3 / 3 / 3 / 3** (the superseded 15,000 used 0 times) |
| Input tokens, cost, latency a turn | 5,639; 51.4p; 5.0 s | 5,924; 50.7p; 3.5 s |

Accumulated context lets the professional keep the owner's limits, use the corrected figure and build on verified evidence at essentially the same cost. One run proposed an owner point (a preference) which the platform validated against the owner's own words. Limits: the memory is synthetic and designed to be used, the judge is a model, n=3, and one memory-disabled run had a reason-length refusal. It shows the mechanism and its value, not a field rate.

## F. Token optimisation: where the 5,000 tokens and 40 paise a turn targets stand

Fixed instruction text: 4,215 tokens (L3 v1 + L4 v2) to **2,532 (L3 v3 + L4 v6, -40%)**. Input tokens a turn: 9,113 to a best of 5,395 (R17) and **6,044 now**; cost 78p to 50.3p (R17) and **55.0p now**. Neither target is met, and round 4 moved away from the best figures on purpose: the guard now carries context (about +400 tokens on each guard call, +2 to 3p a turn) which removed the platform refusal lines and the capability false positives. Breakdown of the 55p: reasoning input 31p, reasoning output 14p, guard 9p. Levers I have **not** pulled, with expected effect: trim the guard context (facts to 6 by 120 characters, skills to name plus 60 characters) about -0.8p; send the request without empty members about -1p; let the model omit null keys in its answer about -2p; cap the history at 3,000 characters about -2 to -4p late in a conversation but with a risk to contextual intelligence that needs a test; provider prompt caching (214 to 1,157 cached tokens a turn were reported; the ledger charges them at full price, so the invoice is probably lower, rate unconfirmed). Together about 47 to 50p without touching intelligence. **40p is reachable only with provider caching at a confirmed discount or a cheaper model**: on `gpt-4o-mini` the expected cost is about 11p a turn (unconfirmed rates, see the second-provider preparation).

## G. Pin allow-list, second provider, publication package

- **Business Platform allow-list** (existing pin mechanism): `professional_reasoner@6` and `@7` and `professional_guard@5` accepted beside the delivered pins; `@7` refused with `TRIAL_PASS_LAYER_NOT_ENABLED` unless the platform records what the owner states; unlisted pins still refused; earlier pins stay accepted (rollback is a setting change); the context snapshot says `ownerMemory` only with the switch on; the runtime names pins by setting (defaults unchanged) and `@7` only when the served context says so. 40 targeted C# tests pass (3 others in that group need the Docker socket) and 10 Python tests.
- **Second provider (`gpt-4o-mini`)**: prepared and tested with a scripted transport; **no paid call**; needs `OPENAI_API_KEY`, confirmed rates and availability from the Founder ([second-provider-preparation.md](../second-provider-preparation.md)).
- **Publication package** ([publication-package.md](../publication-package.md)): exact versions and digests, compatibility, order of change, rollback, risks and decisions; prepared SQL for L3 v3, L4 v6 and v7 and guard v5, tested equal to the frozen texts; nothing published or deployed.

## H. Remaining

1. Founder decisions: publish and deploy (package section 7); the OpenAI key and rates; whether the owner-memory switch goes on in Demo.
2. Open: D-035; the platform refusal wording in the declaration; governed billing settlement and live isolation (need a Demo run after publication).
3. Optimisation levers in F, one at a time with a retest each, protecting intelligence.
4. Not evaluated: independent expert validation, languages other than English, the owner-memory interface, skill-to-execution linkage, the 21 Docker-socket tests.
