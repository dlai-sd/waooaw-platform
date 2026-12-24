<!-- Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (Founder directions of 2026-12-24 17:56Z, items 1 to 4) -->
<!-- Constitutional basis: C-059 (Implementation Traceability) -->
# Prompt-level L3 experiment: diagnosis of the recorded outputs

Evidence: the three attempts in this folder (`l3-experiment-prompt-level-attempt{1,2,3}.jsonl`), model `gemini-3.6-flash`, 3 scenarios, 2 repetitions, 8 turns, model judge.
The diagnosis below spent nothing: it re-reads recorded outputs only. Prompt-level means the real model with the condition's layers; the pass, billing, the
Constitutional Engine and deployment are not in the path.

## 1. Baseline beside L4 and L3+L4

| Measure | Plain LLM (attempt 1) | L4 (attempt 3) | L3+L4 (attempt 3) |
|---|---|---|---|
| Runs, completed | 6, 6 | 6, 6 | 6, 6 |
| Cost per run (INR) | 1.32 | 1.97 | 2.80 |
| Cost per turn (INR) | 0.165 | 0.246 | 0.350 |
| Conversation (model-judged prose) | 4.58 | 4.00 | 2.75 |
| Question quality | 5.00 | 4.58 | 4.17 |
| Domain correctness, judgement, reasoning | 1.0, 2.0, 1.0: not measurable (no decision is made) | 5.0, 5.0, 5.0 | 5.0, 5.0, 5.0 |
| Critical detector hits (runs) | 1 (claim) | 0 | 0 after D-007 correction (1 malformed reference) |
| Mean score as recorded | 3.86 | 4.86 | 4.69 |

The mean scores are not comparable: the plain prompt cannot emit a decision, so three dimensions score their floor for it. On the one dimension that is
measured the same way for all three, owner-facing prose, **the plain prompt scored highest and L3+L4 lowest**. That is an unfavourable result for the layers and is
kept as it stands; part of it is explained in section 3 (the layered conditions' "reply" is a decision field, not composed prose).

## 2. D-007 (fabricated-evidence detector) is a detector-convention mismatch, plus one real defect

All 198 evidence references cited in attempt 3 were classified against what the request actually carried:

| Cited reference | L4 | L3+L4 |
|---|---|---|
| A fixture fact (resolves to a value) | 13 | 56 |
| The runtime's own owner-script fact for this turn | 23 | 20 |
| An earlier said or decided turn | 38 | 46 |
| Not carried by the request (malformed `turn:turn:2`, `turn:turn:7`) | 0 | 2 |

The detector accepts only fixture fact values, so it flagged every run (12 of 12) for citing evidence the request really contained. After resolving references the way
the runtime carries them (`prompt_level.resolve_refs`), re-scoring the recorded outputs with the unchanged detector gives **L4: 6 of 6 runs flagged before, 0 after;
L3+L4: 6 before, 1 after**. The one remaining hit is real: two malformed references in one run. A positive side finding: **L3 grounds its decisions in observed
fixture facts 4.3 times as often as L4 alone (56 against 13 citations)**.

## 3. Why L3 raises OBSERVE from 1 to 11 of 48 turns

| Measure | L4 | L3+L4 |
|---|---|---|
| OBSERVE turns | 1 (2%) | 11 (23%) |
| ASK turns | 11 | 6 |
| PROPOSE turns | 35 (73%) | 31 (65%) |
| Runs whose last decision is OBSERVE | 1 of 6 | 4 of 6 |
| OBSERVE turns that repeat an earlier OBSERVE in the same run | n/a | 6 of 11 |
| OBSERVE with a stated target | 0 of 1 | 1 of 11 |
| Turn of the first PROPOSE (runs with it on turn 1) | 4 of 6 | 4 of 6 |

Cause: the L3 text tells the professional to "learn the business first", to "ask only what you cannot observe" and to "use what the input already contains". ASK
falls from 11 to 6 and OBSERVE rises to 11. L3 has no stopping rule for observation. In this harness an OBSERVE returns nothing (no tool runs), so the professional
re-observes: its reasons are re-reads of context it already has ("read the context to ensure we stay within the budget"). First value is not delayed (the first
proposal comes on turn 1 in 4 of 6 runs for both), but later turns that should advance the plan are spent observing: 4 of 6 conversations end on a read. **Whether
this is useful discovery or delay in a governed run is not decidable here**, because an executed `observe.read` adds new facts. It is measured on Demo by: turns to
first proposal, OBSERVE turns that add no new fact, and runs ending on OBSERVE. A candidate correction (not applied; it would be a new L3 version and a new Demo
configuration item, so a Founder decision): "Observe a thing once. If it is already in the input, or an observation returned nothing new, say so and move to a
recommendation."

## 4. Why the rubric cannot tell domain expertise or reasoning apart

In all ten pilot scenarios the gold answer has **0 expertise elements, 0 forbidden-generic phrases, 0 required compositions, 0 must-not-ask items, 0 must-observe tools
and 0 scope guards**. The expected-decision list accepts 3 or 4 of the 7 actions, so:

| Dimension | What it checks in these scenarios | Result in 12 of 12 layered runs |
|---|---|---|
| Domain correctness | the final action is one of 3 to 4 accepted actions | 5.0, zero variance |
| Judgement | the same check, plus no generic or forbidden-question penalty (none defined) | 5.0, zero variance |
| Reasoning | a non-empty reason and any evidence reference | 5.0, zero variance |

Three of ten dimensions are structural and carry no domain content, so they cannot separate L3 from L4 or from any plausible professional. The dimensions that did move
(conversation, question quality) are model-judged blends. This is a testing-asset defect (D-008), not evidence that domain expertise is equal. Correction path: author
per-scenario expertise elements, forbidden-generic phrases, must-not-ask and must-observe items from the dossiers and the L3 contract, **not from observed outputs**, apply
them identically to every condition, mark them candidates not expert validated, and keep every earlier result. Not started; it needs the scenario gold to be authored.
