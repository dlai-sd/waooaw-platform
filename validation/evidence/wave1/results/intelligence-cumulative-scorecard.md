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
5. **Publication:** nothing is published. Decision pending: which of L3 v3, L4 v5 (and v4/v6 for engagements with the owner-memory switch on) and guard v3 to publish, and the Business Platform pin allow-list change that publishing L4 versions would need.
