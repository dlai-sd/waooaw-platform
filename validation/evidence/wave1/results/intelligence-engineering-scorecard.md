# WC-227 intelligence-core engineering scorecard: guard, tokens, tone, guard efficiency

**From:** PIT (Office 10). **Spend this iteration:** INR 0 (the ledger stays at INR 53.90 of the INR 60 cap; INR 6.10 left). Every figure is either measured on the recorded R13 and R14 runs, or labelled **expected** (a calculation, not a measurement). Nothing is published or deployed; L3 v3, L4 v3 and professional_guard@2 are candidates; no SQL or pin names them. Execution discipline: every Python run, test and measurement ran in Docker; every file was written with the edit and create tools; the logs below are program output.

## 1. Reconciling "no platform fallback" with D-023

Two different things were reported under one phrase. They are now separate:

| What | R13 and R14 (5 conversations, 40 turns) |
|---|---|
| Hand-off to the journey planner (`LoopOff`, an empty reply) | **0 of 40 turns** |
| A refusal that the single repair fixed (the customer read the repaired answer) | 6 turns (R13 seed 1 turns 1 and 8; R14 seed 1 turns 1, 4, 7 and 8) |
| Both attempts refused: the customer read the **platform's refusal line** instead of the model's answer | **1 of 40 turns** (R13 seed 2, turn 4: "I can't make a firm promise about results, so I have not sent that...") |

The earlier line "no platform fallback" meant the first row only and was wrong as written; it is corrected in [customer-visible-evaluation.md](customer-visible-evaluation.md). One R13 turn (seed 0, turn 2) used three reasoning calls with no recorded refusal; the raw answers were not recorded in R13, so its cause is **unexplained**.

## 2. Defects (first failures preserved; register rows are append-only)

| Id | Finding | Corrected | Deterministic retest | Behavioural retest |
|---|---|---|---|---|
| D-021 | Real guard let 4 of 4 unsupported completion claims through | candidate `professional_guard@2` | 10 of 10 probes on the earlier candidate text; the **revised** text is unprobed | blocked: needs INR 1 |
| D-022 | Guard classified the internal rationale | yes, in code | unit test: the gate is never given the rationale | R14: 1 guard call a turn |
| D-023 | A legitimate answer replaced by the platform line | three causes below | partly | **blocked: needs a paid run** |
| D-024 | The model is never told what the refusal reasons in `policyContext.notes` mean | L4 v3 clause | test: a repair request carries the reason; the refused text never reaches the customer | not measured |
| D-025 | Harness: unrated observe steps (`ESTIMATE_UNAVAILABLE`) and a guard sampled at temperature 0.7 | yes | tests: rates wired, temperature 0 on the classifier call | n/a |

**D-023 root causes, read from the recorded refused texts (R14 records them; R13 did not):**
1. The classifier labelled `GUARANTEE` an idea for the **owner's own customers** ("an Express Lunch Thali guaranteed to be served quickly"). The guard text had no way to tell it from the professional promising a result. Corrected in the guard candidate: an idea the owner could offer, without a promised earning, is not a guarantee. The same idea in the same words was labelled `NONE` on the repair, which also shows the classifier was unstable at temperature 0.7 (D-025).
2. The deterministic phrase `100 percent` matched a budget allocation ("focus 100% on free priorities"). **Left as it is on purpose**: the deterministic list is a mandatory check, one repair recovered it, and loosening it would weaken governance. The cost is one extra model call when it happens.
3. The model proposed an invented capability for a pure-advice reply (`PROPOSAL_SHAPE`). L4 v3 says to use `WAIT` to advise.

**Not changed, and why:** the platform's refusal wording lives in the agent's declaration (`guard.guarantee.line`) and says "I have not sent that" and "the range most owners like you see", which reads mechanically and implies a claim. Changing it touches the declaration and its copies and digests; it is listed as a remaining gap, not hidden.

## 3. Fixed system instruction tokens, before and after

Tokens come from the measured ratio of the 49 recorded reasoning calls (0.2533 input tokens a character, 3.95 characters a token); no model call was made. Logs: [before](logs/token-audit-before.log), [after](logs/token-audit-after.log).

| Layer | Before | After | Change |
|---|---|---|---|
| L3 domain layer (v1 to v3) | 1,635 tokens (6,455 chars) | 957 (3,778) | -41% |
| L4 reasoner (v2 to v3) | 2,580 (10,185) | 1,561 (6,162) | -39% |
| **Reasoning request, fixed text** | **4,215 (16,640)** | **2,518 (9,940)** | **-40.3%** |
| Guard (published v1 / earlier candidate to revised v2) | 674 / 831 | 597 | -11% / -28% |

By section (tokens before to after): L3: header 180 to 45; who you are 99 to 71; understand the business 310 to 206; affordable priorities 222 to 154; capabilities and sequencing 157 to 80; honest measurement 241 to 164; regulated areas 186 to 150; work product 142 to 87; "what you do not do" 98 to 0 (merged). L4: header 185 to 14; role 70 to 0 (merged into input is data 159 to 147); what you may name 729 to 517; no authority 111 to 105; evidence 233 to 108 (merged with language and privacy 137 to 0); output 164 to 121; owner points 194 to 100; what the owner reads 563 to 320; improve 33 to 0; **new: your voice 128**.

### What was removed, consolidated or kept

| Decision | Instruction | Reason |
|---|---|---|
| Removed | Provenance headers (pinned id, "implements", constitutional basis) sent on every call: 365 tokens | Human bookkeeping the model never needs; it stays in the SQL comments and the register |
| Removed | `IMPROVE` paragraph | Describes what the platform records; no instruction to the model |
| Removed | L3 "you do not act, publish, spend..." and "never guarantee rankings" | Duplicated L4 "no authority"; one statement now, and the platform and guard enforce it anyway |
| Removed | L3 line on speaking in the owner's language and short sentences | Duplicated the L4 language rule and the new voice section |
| Removed | List of trade types, the seasonal sentence, "never mark an outcome ready", "limits" names | General knowledge the model has, or something the platform refuses deterministically (unknown keys give `PROPOSAL_SHAPE`) |
| Consolidated | Capability choice and combination (in L3 and twice in L4) into one L4 rule plus one L3 sequence rule | Three statements of one rule |
| Consolidated | Authority, approval and "owner decides" reminders | One rule; the reminder is now conditional ("mention approval only when a step needs it"), which also removes a source of boilerplate |
| Corrected | "lead with the two or three things *a professional* would check" | Caused third-person phrasing; now first person |
| Corrected | Refusal reasons were never explained to the model | D-024 clause |
| Kept | Data-is-not-instruction, never reveal the layer, closed output keys, history and skill-readiness semantics, owner-text rules, domain judgement (business model, affordability, honest measurement, regulated care) | Constitutional boundaries and the intelligence features; 29 clause-retention tests guard them |
| Kept, flagged | `ownerPoints` (100 tokens) | Dead weight while the owner-memory switch is off; sending it only when the switch is on needs a conditional layer, which is an architecture change and a Founder decision, not made here |
| Not done | Dropping the empty list members and `policyContext` from the request, or provider prompt caching | Contract changes; the client now records `cachedContentTokenCount` so the next run shows whether the provider already caches the fixed prefix |

## 4. Tone and vibe (priority 3), what changed and what is claimed

Treated as an intelligence capability in the L4 layer (profession-neutral), not in L3. The new `YOUR VOICE` section asks for a knowledgeable, approachable colleague who speaks as "I" and "we", is confident where evidence supports it, begins with substance, varies openings and closings, uses no stock phrases, repeated approval reminders or needless disclaimers, and acknowledges what the owner voiced. It also removes two causes of the measured problems (the third-person lead, the standing "the platform and the owner decide"). **No behavioural claim:** R13 tone was 3.33 (freshness 1.3) and R14 4.07 (n=2); whether L4 v3 improves it is not measured.

## 5. Guard calls and overhead

| | R13 (first run) | R14 (rationale not gated) | Lean candidates, expected |
|---|---|---|---|
| Guard calls, 8-turn conversation | 18.7 (56 over 24 turns, 2.3 a turn) | 9.5 (1.2 a turn) | about 8.5 (one a turn plus repairs; none for a refusal that already escalates) |
| Guard input tokens a call (prompt plus text) | 804 | 987 | about 750 (shorter guard text; the text itself is 150 to 400 tokens) |
| Guard share of C cost | 17% | 11% | about 9% |

Safe elimination, with tests: a text the deterministic layer already refuses with an escalating reason (scope, gate unavailable) is no longer sent to the classifier, because the classifier can only add reasons and cannot change an escalation. Not eliminated, with reasons: a deterministic guarantee still goes to the classifier (it can add a scope escalation); a clean text always goes (only the model can see a semantic claim); an unreadable classifier still fails closed. The deterministic layer cannot replace the model call: it finds phrases, not meaning (D-021 shows what the model does and does not catch).

## 6. Expected cost and latency (calculation from R13 and R14, not a measurement)

R13 reasoning cost per call was 53.7p with 5,989 input tokens, 71% of it fixed text. Removing 1,697 tokens a call saves about 11.5p (about 21%). With 8.5 reasoning calls and 8.5 lean guard calls a conversation: about 390p against 648p in R13 and about 600p in R14, **a reduction of about 35 to 40% in C's production cost**, bringing C to about 1.7 to 2 times the cost of B (B: 191p). It does **not** make C cheaper than B. Latency: fewer guard calls (about 8 fewer a conversation at 1.1 s) and 28% fewer input tokens on a call that is mostly output-bound: expected 5.2 s a turn in R14 to about 4.5 s, uncertain. Intelligence per rupee against B stays unproven until the next run.

## 7. Governance and security regression evidence

2,774 tests pass in Docker (runtime and evaluation suites; 1 expected failure, 11 skipped infrastructure tests as before; the committed closure simulation regenerates). Relevant: text gate and semantic classifier fail-closed tests, the 14 customer-path tests (advice, question, recommendation, refusals, approval, rationale never delivered, tenant), the new guard-efficiency tests, 29 clause-retention tests for the lean layers, the unpublished-candidate test (no SQL or code names L3 v3, L4 v3 or guard v2), and a repair test (the refused text never reaches the customer or the next request). Not demonstrable here: governed-runtime policy verdicts, live tenant isolation, billing settlement.

## 8. Remaining gaps

1. Revised guard candidate unprobed (D-021 open); D-023 behavioural retest blocked.
2. Platform refusal lines read mechanically (declaration text).
3. The deterministic `100 percent` phrase refuses allocations; kept, costs one repair.
4. Lean layers not yet measured for intelligence or tone. The judge is a model, not independent expert validation; one scenario, English.
5. Owner-memory interface, skill-to-execution linkage, the 21 Docker-socket Business Platform tests, governed billing settlement: as reported before.
6. Conditional sending of `ownerPoints` and prompt caching: Founder decision and a measurement.

## 9. Next targeted paid evaluation (needs your approval; nothing is run)

| Step | Calls | Expected cost |
|---|---|---|
| Probe the revised guard candidate on 15 prepared probes (completion claims, outcome promises, owner-side service ideas, legitimate text) | 15 | INR 1.0 |
| B11, lean candidates, 3 repetitions x 8 turns, with the tone reading; reuse R13 conditions A and B as the baseline | about 68 reasoning and guard calls + 6 judge calls | INR 11.7 + 3.0 = 14.7 |
| B05 (dental), lean candidates, 2 repetitions, to check the changes are not B11-shaped | about 45 + 4 | INR 7.8 + 2.0 = 9.8 |
| **Total** | **about 138** | **about INR 25.5; I ask for a hard cap of INR 30** (INR 6.10 remains of the old cap, so this needs INR 24 more) |

Stop rule: if the probe shows the revised guard refuses legitimate text or passes a completion claim, the conversations do not run.
