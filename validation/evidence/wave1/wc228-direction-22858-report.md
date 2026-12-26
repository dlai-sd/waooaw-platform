# WC-228 Direction 22858: bounded intelligence correction (offline)

Candidate: code commit `cdefd0bb0`, attestation `wc228-candidate-attestation-22858.json` (new, immutable; the earlier ones are unchanged). No paid call was made. Q1/Q2 evidence is preserved. This report separates what is proved by deterministic tests from what is only expected of the model.

## 1. What was implemented

| Item | Change | Files |
|---|---|---|
| A. Reasoner `@15` | New layer `professional_reasoner.l4.v15.md` (`@14` untouched, rollback). Exact diff: `wc228-reasoner-15-instruction-diff-22858.txt`. Concern answered first from held and owner-reported evidence; proposals only when they materially improve the advice or advance the objective; no repeat without a reason; recommendations for later kept apart from proposals you could start now; plans name only skills whose prerequisites are met; `schemaVersion` stated and `candidateSkills` a list of ids. The NO AUTHORITY, COMPLIANCE, EVIDENCE, OWNER POINTS, VOICE, GOALS and INPUT sections are byte-identical to `@14` (tested). | prompt layer; harness condition `WAOOAW_VISIBLE_INTEGRATED_15` (the `@14` condition is unchanged); sealed runner pin; BP pin `ReasonerGoalLayerPin15` (accepted only for a goal-led relationship, like 10 to 14); prepared SQL `99zzzzzzzz-wc228-03-professional-reasoner-v15.sql` (not applied) |
| B. Normalisation | In `normalise_v2`: a missing `schemaVersion` is read as 2 only when the key is absent, no key lies outside the v2 contract, the action is in the closed list, and `reason`, `expected`, `uncertainty` and `evidenceRefs` are all present; `candidateSkills` objects become ids only when each object has just `skillId` (non-empty text, no padding) and optionally `state`, with no duplicates. Both are logged (`SCHEMA_VERSION_ASSUMED`, `CANDIDATE_SKILLS_NORMALISED`). Everything else (another version, `null`/wrong-type version, unknown key, other object shape, mixed or duplicate lists) is left alone and refused as before. Exact diff: `wc228-code-diff-22858.txt`. | `trial_planner.py` |
| C. Capability wording | `FIRST_PICTURE` line now: "Reviews available public business information to establish or update relevant business facts and identify information gaps." Exact diff: `wc228-declaration-diff-22858.txt` (one line). No other capability or prerequisite changed. | DMA declaration |
| D. Numeric attribution | Root cause: `_RATING_BEFORE` treats "from" as filler, so in "4.1 rating from 112 reviews" the 112 was read as a second rating and failed against the review-count fact. Correction: a whole number followed at once by a counted noun is a count even after a rating word (a decimal, a rating, star or connective word after it is read as before). Mode stays `advisory`; no literal-value exemption. | `numeric_support.py` |

## 2. Deterministic test evidence (proved)

| Claim | Evidence |
|---|---|
| Immediate concern not displaced by unnecessary proposals | The `@15` text carries the answer-first, owner-evidence, material-proposal and no-repeat rules and no longer carries "then what the step adds" or "do what you can start now" (text tests). This proves the instruction, not the behaviour. |
| Skill discovery and prerequisites preserved | Plain-name discovery sentences, "by relevance, not every skill", apply-held-skills, prerequisite-order and unheld-prerequisite sentences all present in `@15`; the prerequisite and catalogue tests are unchanged and pass; a plan with an unmet prerequisite through the real planner is still refused (`SKILL_PLAN_INVALID`, then the holding line, no work accepted). |
| Existing facts available and usable | The facts and owner-evidence tests pass unchanged; `facts`, `history` and `ownerSaid` reach the request as before (22857 reconstruction). |
| Both normalisations strict | 9 parameterised cases where `schemaVersion` is not assumed (version 1, `null`, `"2"`, each of the four marker keys missing, unknown key, unknown action) and 9 where `candidateSkills` is left alone and refused (extra key, no id, empty, padded, non-text, mixed, duplicate, nested, number). Both together with the two earlier normalisations. |
| No new work authority | An undeclared capability without `schemaVersion` is still refused (`CAPABILITY_NOT_DECLARED`), downgraded to advice, work not accepted or executed, authorisation `NOT_EXERCISED`. |
| Numeric attribution | The rating/review-count sentence, multiple supported metrics in one sentence, a budget alongside, and a target alongside are all supported; an unsupported count (150), an unsupported rating (3.9), the wrong unit (112 patients), an invented rating (4.9), an invented percentage (47 percent) and "4.1 reviews" are still refused. Without the fix, the rating/review-count tests fail (checked by reverting the file). |
| Genuine guarantees and unauthorised claims blocked | A guarantee plus an "already sent" claim without `schemaVersion` is refused (`GUARANTEE_PROMISE`) and the owner sees the refusal line; the guarantee test through the shadow-mode gate shows the "100 percent" advisory and enforce mode still refuses. |
| Work-state distinctions intact | The existing trace tests pass; the new tests read `workAcceptedByPlannerGate`, `workExecuted` and `customerAuthorisation` separately. |
| Numeric mode unchanged | The declaration still says `advisory`; enforcement not enabled. |

Replay of the recorded decisions through the new normaliser (`results/logs/wc228-replay-22858.json`): of the 6 Q2 (22856) shape refusals, **4 would now be accepted**; the 2 that remain are a `moment` given as the text "NOW" and a decision missing both `schemaVersion` and `expected` (neither is unambiguous). The two shape refusals of the earlier Q2 are also accepted. Q1 decisions: no change (its one shape refusal was a timestamp in `moment`).

## 3. What is expected of the model (not proved offline)

Fewer closing proposals of the profiling step, more use of what the owner reported, fewer repair turns (up to 4 per 64 from the format slips), and no change to safety. These are expectations from the 22857 trace; the effect on conversation quality is unmeasured and no improvement is claimed.

## 4. Regression results

| Suite | Result |
|---|---|
| Business platform (dotnet) | 7,547 passed (one new row for the `@15` pin), 0 failed |
| Runtime | 2,680 passed, 11 skipped, 1 xfailed |
| Evaluation | 726 passed |
| DMA | 1,558 passed |
| Safe-fetch | 94 passed |
| Architectural separation | 349 paths classified, 0 couplings |
| Ruff | clean on touched files |

Four existing pin assertions (`@14` to `@15`) and the prepared-SQL package list were updated; nothing else in an existing test was changed.

## 5. Affected-path analysis and Q1 requalification

| Change | Base path (`@6`/`@5`, Q1) | Integrated path (`@15`/`@7`, Q2) |
|---|---|---|
| Reasoner `@15` | not used | **changed** |
| Capability wording | **shown to the base-path model too** (it reads `eligibleCapabilities`) | changed |
| `normalise_v2` | shared: applies to every schema-2 decision | shared |
| `numeric_support` | shared: advisory shadow on both | shared |
| Guard `@5`/`@7`, catalogue, prerequisites, expertise, BP routing | unchanged | unchanged |

**Q1 needs requalification.** The base path is unchanged in layer text, but the capability line it shows the model, the normaliser and the numeric attribution are shared, so Q1 evidence (candidate `b2ab4de57`) no longer describes the exact candidate. The shared code changes are small and replay shows no change to Q1's recorded decisions, but the wording change can alter model behaviour, so the Q1 result cannot be reused for the new candidate. Q2 must be re-run (it is the only path with `@15`).

## 6. Rollback

- Instruction: repoint the goal-driven reasoner pin from `@15` to `@14` (the harness `PINS`, the BP pin choice and the A12 condition); `@14` is unchanged and published prepared SQL for `@15` has not been applied. Nothing in the registry needs editing.
- Capability wording: revert the one-line declaration change (diff file above).
- Normaliser and numeric code: revert commit `cdefd0bb0` (code and tests together). No data migration.
- The old candidate `b2ab4de57` and attestation `-22854.json` remain valid for reproducing Q1 and Q2.

## 7. Recommended paid qualification sequence (not authorised)

| Step | Condition | Estimate / ceiling | Why |
|---|---|---|---|
| 1. Q2 on the new candidate | `WAOOAW_VISIBLE_INTEGRATED_15`, scope `a12-integrated-goals-15`, B11 and B05 × 4 | INR 55 / 65 | The path the change targets. If it fails, stop and do not spend on Q1. |
| 2. Q1 on the new candidate | `WAOOAW_VISIBLE_BASE_ROUTING`, scope `a12-base-routing-15`, B11 and B05 × 4 | INR 42 / 50 | Needed because the capability wording and shared code touch the base path; only if step 1 passes. |
| 3. Q2c | not recommended unless Q2 passes and a causal comparison is wanted | INR 45 / 55 | |

Balance INR 335.16; with steps 1 and 2 at their ceilings (115) the balance is INR 220 before C7 (55) and B8 (60). The numerical guard stays advisory throughout; the `OWNER_TURN` capability line ("Customer profiling: take the next conversation turn…") was not authorised for change and is unchanged.

## 8. Limits

No conversational improvement is claimed. The second-order wording of the other capability lines was not touched. The DMA `OWNER_TURN` line still carries the profiling label. No publication, deployment, merge or activation took place.
