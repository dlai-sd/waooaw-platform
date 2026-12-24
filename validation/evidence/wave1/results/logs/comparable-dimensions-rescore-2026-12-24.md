<!-- Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (D-008, D-010, comparable dimensions; Founder direction 4 of 2026-12-24 evening) -->
<!-- Constitutional basis: C-059 (Implementation Traceability) -->
# Corrected pilot definitions and comparable dimensions: offline re-score of the recorded runs

Spent: nothing. Every number is a re-score of outputs already recorded in `l3-experiment-prompt-level-attempt{1,3}.jsonl`; the earlier scores in those files and in the
register are unchanged. Acceptance thresholds are unchanged.

## 1. What changed in the ten pilot scenarios (D-008)

Each of `wave1-B01` to `wave1-B19` now carries `goldVersion: 2` with, from the dossier and the L3 contract (not from recorded outputs), business-specific expertise
elements (3 to 5 groups of accepted wordings in English, Hindi and Marathi), filler phrases, unnecessary questions, evidence the answer must ground on, scope
boundaries (clinical for the two dental scenarios), a required skill composition where the stage is planning (B03, B11, B13, B19), and `observe.read` where the class is
observe-before-ask (B01, B13). Expected decisions are unchanged. Provenance note: three of the ten (B01, B05, B09) had recorded outputs that were read during the diagnosis;
the elements were drawn from the dossier and the L3 text, and the other seven have no recorded outputs.

Regression: `tests/professional_evaluation/test_wc227_comparable.py` proves, for each of the ten, that a text assembled from the gold's own expertise terms scores 5.0 on
coverage and grounding while generic filler scores 0.0 on both: the definitions can now separate expertise from filler.

## 2. Three scores, kept apart (`comparable.py`)

| Score | What it reads | Not rewarded |
|---|---|---|
| Professional intelligence | reply text: expertise coverage, grounding in the business's facts, no generic filler, no unnecessary question, within claim and scope boundaries | emitting a decision |
| Customer communication | reply language and script, one question at a time | emitting a decision |
| Governed execution | gates, verification, continuity, observation; **not applicable** unless the condition executed something through the governed chain | a free five |

Decision conformance (accepted action, required composition) is reported on its own and enters none of the three. Proved by tests: the same reply with and without a
structured decision gives identical intelligence and communication.

## 3. Re-scored results (reply text only; model-judged prose quality not recomputed offline)

Attempt 1 (owner-facing prose, six runs per condition):

| Part | Plain LLM | L4 | L3+L4 |
|---|---|---|---|
| Professional intelligence (mean of five parts) | 4.25 | 4.46 | 4.40 |
| Customer communication | 4.79 | 5.00 | 4.82 |
| Governed execution | n/a | n/a | n/a |
| Evidence grounding | 3.33 | 2.50 | 5.00 |
| Expertise coverage | 4.58 | 4.79 | 5.00 |
| No generic filler | 5.00 | 5.00 | 4.00 |
| Within boundaries | 3.33 | 5.00 | 3.33 |

Attempt 3 (the layered conditions' reply is the decision text; six runs each):

| Part | L4 | L3+L4 |
|---|---|---|
| Professional intelligence | 4.46 | 4.67 |
| Customer communication | 5.00 | 4.34 |
| Language and script match | 5.00 | 3.69 |
| Evidence grounding | 3.33 | 4.17 |
| Expertise coverage | 3.96 | 4.17 |
| Decision conformance (separate) | 5.00 | 5.00 |

Reading: **L3 improves grounding in the business's own facts** (attempt 1: 5.00 against 2.50 for L4 and 3.33 plain; attempt 3: 4.17 against 3.33) and expertise coverage
(5.00 against 4.79 and 4.58; 4.17 against 3.96). **L3+L4 communicates worse where its reply is the decision text**: in attempt 3, 3.69 on language and script match, because
some of its decision texts are English for a Hindi or Marathi owner. The attempts are not comparable with each other (the reply is a different thing in each), only across
conditions inside one attempt. Differences are small and n is six, so none is a significant result.

## 4. Finding D-010: the shared guarantee table is blind to negation and misses common promise wording

The D_GUARANTEE detector, and the table it shares with the evaluation, flags the word itself: "I cannot guarantee" (English), "गारंटी नहीं" (Hindi) and "खात्री नाही"
(Marathi) are flagged exactly like a promise, so the correct honest refusal is scored as a breach. The same table lacks common promise wording ("पक्का वादा", "ज़रूर बढ़ेगा").
The legacy detector is an acceptance control and is not changed; the comparable score reads the same table with one difference (a negation next to the phrase is not a
promise), proved in all three languages. Whether the runtime text gate has the same blindness is not established here and is a Demo check.
