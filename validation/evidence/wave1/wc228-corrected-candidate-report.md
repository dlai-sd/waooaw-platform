# WC-228 corrected candidate (C7 corrections F1 to F3): consolidated report

**Authority:** Founder direction following the C7 reviewer findings. Scope: F1, F2, F3 and the new reasoner layer version; KD-3 accepted. **Not done, by instruction:** no paid call, no publication, no deployment, no goal-scoping of the reviewer's business-level verified skills. The original candidate `ffd84be21`, its attestation (`wc228-candidate-attestation.json`), the confidential packs, the raw C7 records, scores and the INR 15.09 expenditure are preserved unchanged. A3, A5, A12, B8 and C7 stay OPEN; the corrected candidate is **not qualified** by anything here.

## 1. The corrected candidate

| Change | File | What it does |
|---|---|---|
| F1 state | `intelligence/skill_readiness.py`, `intelligence/reasoning_contract.py` | A skill's view now carries its own recorded `state` (`VERIFIED`, `APPROVED`, `NOT_VERIFIED`), the same words and source as a prerequisite's state; allow-listed in the request. |
| F1 layer | `prompt-layers/professional_reasoner.l4.v11.md` (new, unpublished) | A skill whose own `state` is `VERIFIED` is not proposed again to repeat that work; use what it found and move to the next skill or the goal's open gap, unless the owner asks again or the situation changed. |
| F2 PLAN | `intelligence/employed_runtime.py`, `contracts/planner-declaration.v1.json` | New professional switch `intelligence.skillPlanning`. With it on and the skill catalogue held, the employed turn is offered `PLAN`, so `candidateSkills` is validated by the existing skill-plan check. The trial planner keeps its five actions (a first attempt that put PLAN in the shared `actions` list broke 208 trial-planner tests and was reverted for this switch). Committed value: `off`. |
| F2 layer | `professional_reasoner.l4.v11.md` | A sequence of two or more skills is a `PLAN` with `candidateSkills` in order, prerequisites first or already `VERIFIED`, with the order explained in `text`. |
| F3 gate | `trial_planner.py` (`_conversational_ask`) | A v2 `ASK` that carries words but an `askId` the platform never offered is treated as the plain question it is: the id is dropped, recorded as `ASK_ID_NOT_OFFERED`, the words go through the same text gate, linter and policy, and no ask card is created. An `ASK` with no words stays refused. |
| F3 layer | `professional_reasoner.l4.v11.md` | A question in your own words carries `askId` null. |
| Pin | `TrialModelPassService.cs` | `professional_reasoner@11` joins the goal-led pins, refused unless an active goal exists (the same rule as `@10`). `@10` stays accepted for rollback. |
| Evaluation | `sealed_runner.py` | Goal pair is `@11` + guard `@6`; `skillPlanning` on; PLAN proposals recorded. |

Unchanged on purpose: the goal reading. A business-level verification stays a prerequisite and an input, never goal completion; the goal still reads `NOT_STARTED` (test pins this). The guard, the knowledge layer and every other pin are unchanged.

**Deliberate change to an earlier test:** `test_a_question_that_names_an_unregistered_question_id_is_still_refused` (WC-227) asserted the very behaviour F3 identifies as the defect. It is replaced by a test that the question is delivered with the drop recorded, plus a test that an unknown id with no words is still refused.

## 2. Deterministic integration evidence

13 tests in `tests/professional_evaluation/test_wc228_c7_corrections.py`, through the real employed runtime over a scripted transport (every answer is fenced, as the real model's are).

| Finding | Evidence |
|---|---|
| F1 | The request the model sees carries each skill's own state (`CUSTOMER_PROFILING` `VERIFIED`, others `NOT_VERIFIED`), prerequisite readings unchanged; the goal reading is unchanged; the layer holds the rule and its other sections are identical to `@10`. |
| F2 | `PLAN` is in the request only with the switch on; a valid ordered plan is accepted and becomes a `PLAN_NODE`; an unknown skill and a prerequisite-before-need order are each refused `SKILL_PLAN_INVALID`, repaired once, never shown; with the switch off `PLAN` is refused `ACTION_NOT_DECLARED` as before. |
| F3 | The question with an invented id is delivered, gate `ACCEPTED` from the model, refusals exactly `["ASK_ID_NOT_OFFERED"]`, no fallback; the same ASK with no words is still refused. |
| Candidate | The goal pair actually minted is `professional_reasoner@11` + `professional_guard@6`. |
| KD-3 | Fenced answers parse; garbage is never guessed; re-analysis corrects a stale record and leaves the source file byte-identical. |

## 3. Regression results

| Suite | Result |
|---|---|
| Business Platform (full, Docker with Postgres) | **7,542 passed, 0 failed** (was 7,541; +1 for the new pin) |
| professional-runtime | 2,664 passed, 11 skipped, 1 expected failure |
| professional_evaluation | 552 passed (the known flaky KD-1 test did not fire in the final run) |
| Digital marketing agent | 1,558 passed |
| Safe-fetch worker | 94 passed |
| Architectural separation | 237 paths classified, 0 unclassified, 0 couplings |
| `ruff` | clean on the changed files |

## 4. Attestation of the corrected candidate

`validation/evidence/wave1/wc228-candidate-attestation-corrected.json`: reasoner `@11` digest `e2cd0f71...`, runtime digest `e212e83d...`, contract digest `52a69b18...`; the other layer digests equal the original attestation. Both confidential packs still validate against their manifests with the corrected adapter. Adapter digest: see the execution log (recorded at commit).

## 5. Known limits (not hidden)

1. **Nothing here shows the model behaves better.** These tests show the context, the actions, the gate and the layer text are correct and deterministic. Whether the model stops repeating Customer Profiling, names ordered sequences and avoids invented ids is only measurable by a paid run, which is not authorised. The prompt sentences are my wording and have not been tried on a model.
2. **The third empty response** (a `PROPOSE` turn) is still unexplained from the preserved evidence; the turn-gate capture added earlier will show it on any future run.
3. **`PLAN` is a proposal, not an execution.** It becomes a plan node; this change does not make Business Platform start work from it.
4. **Switch is off in the committed declaration**, like `goalFocus`; Demo activation is a separate, unauthorised step. The goal-led pin `@11` needs the platform settings `EMPLOYED_REASONER_GOALS_PIN` changed from `@10`, also not authorised.
5. LIM-1 to LIM-4 and the original A12 failure are untouched.

## 6. Rollback

Set the goal pin back to `professional_reasoner@10` (still accepted by Business Platform) and leave `skillPlanning` off: the runtime then behaves as `ffd84be21`, except that the skill view carries `state` and the gate accepts the plain question with a dropped id; both are additive and need no setting.
