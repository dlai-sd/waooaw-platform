# WC-228 Direction 22854: skill discovery correction and candidate freeze

Candidate commit `b2ab4de57`. Zero paid calls. A12 remains OPEN. Attestation: `wc228-candidate-attestation-22854.json`.

## 1. Instruction correction (reasoner @14)

Exact diff: `wc228-reasoner-14-instruction-diff-22854.txt` (against `fb1954814`). Three changes:

- Item 4 ("Authority and skills"): skills are things you can do or recommend, not stages, never a reason to delay advice. When the owner asks for specific work, choose the held skills that fit it and apply them, start what can start now through an eligible capability, and advise on the rest.
- `admittedSkills`: a skill whose `needs`/`anyOf` names a skill that is not itself in `admittedSkills` cannot be planned or started. Leave it out of `candidateSkills`, say in plain words what it would need and that you do not hold that yet, and give the advice it informs.
- "What can you do": say which of your skills matter for their situation, each by plain name, what it does for them, whether it can start now or only be recommended (and what it waits for), and what the owner does. Choose by relevance, not by listing every skill.

No skill name, no profiling text, no count or minimum number of names. A test checks all of this.

## 2. Does the reasoner get enough readiness information?

Yes for what each held skill needs; no explicit signal for what it does not hold. The request carries `execution`, `maturity`, `needs` and `anyOf` with a `state` for each. An unheld prerequisite shows only as a name missing from `admittedSkills` (in the harness, `CONTENT_STRATEGY_AND_CALENDAR` needs `CAMPAIGN_THEME_ENGINE` and one of the presence skills, none held). The instruction now tells the reasoner to read it that way. The catalogue, the prerequisites and the validator are unchanged (tested).

## 3. Salvage safety

- A first attempt refused for a promise is not salvaged (test).
- When a step was declined for execution reasons, salvage now also removes sentences that commit the professional to the declined work. The terms are declared by the professional (`guards.commitmentTerms` in the DMA declaration, English, Hindi, Marathi) and carried through the real guard merge. The core holds no wording.
- A repeated-question-only salvage keeps them. Salvaged text still passes the text gate. Sentence splitting now handles the danda.
- Limitation: a commitment phrased with words not on the declared list still survives. The list is a floor, not a proof.

## 4. Harness label

`WAOOAW_VISIBLE_INTEGRATED` now says "guard @7". Earlier result rows keep their original label.

## 5. Regression

BP 7,546 passed; runtime 2,669; evaluation 692; DMA 1,558; safe-fetch 94; 0 failures. Architectural separation: 0 couplings. Ruff clean on touched files. Seven new tests in `test_wc228_targeted.py`.

## 6. Digests

`@14` `7d4905ac…` (was `a706e52c…`); guard `@7` `32bfff06…` unchanged; runtime `76085474…`; contract `86d7124e…`; adapter `891efd43…` unchanged. Reasoner SQL package regenerated, still unapplied.

## 7. Proposed Q1 (not authorised)

Base routing (`WAOOAW_VISIBLE_BASE_ROUTING`, `@6`/`@5`), scope `a12-base-routing`, B11 and B05 × 4 seeds, frozen A12 thresholds, 0 empty, 0 critical, advisories classified. Estimate INR 42, ceiling INR 50. This covers the base-routing path only; the `@14` effect needs a following Q2 (est. 52, ceiling 65). Balance INR 431.29; B8 reserve 60 protected.
