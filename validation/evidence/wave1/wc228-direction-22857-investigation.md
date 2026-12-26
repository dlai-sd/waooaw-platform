# WC-228 Direction 22857: offline investigation of the profiling proposal, contextual reasoning, expertise and repair overhead

Candidate `b2ab4de57` unchanged; no productive code, prompt, asset or catalogue change; no paid call. The evidence is the preserved Q1/Q2 records (`wc228-q1-*`, `wc228-q2b-*`, including each call's raw decision and section sizes), the committed instruction and declarations, and the request the production path builds, reconstructed offline with a stub model. Erratum to the Q2 report: PROPOSAL_SHAPE was ×6, not ×8 (14 refusal reasons in total, not 16); corrected there.

## 1. Where the repeated profiling proposal comes from

**It is a sentence the model writes inside the decision's own `text`, in the same decision that proposes the capability `FIRST_PICTURE`.** The platform does not add it: the customer reply is the decision's `text` unchanged (checked on the turn-5 call; the raw `text` and the reply are identical), and the guard and repair instructions say nothing about profiling.

| Layer examined | Finding | Role |
|---|---|---|
| Model decision | In Q2, 43 of 64 turns choose `PROPOSE FIRST_PICTURE`; 33 of those 43 end with "I propose reading/analysing your public online presence". Turns choosing WAIT, OWNER_TURN or PLAN carry it in 2 of 21. | The proximate origin |
| Reasoner instruction `@14` | Item 4 (added in 22854) says to "do what you can start now through an eligible capability"; the decision section says "When you propose a capability, `text` still carries your advice now, **then what the step adds**". Together they tell the model to append a step description every time it proposes. | **Injected instruction, main driver** |
| Capability catalogue (DMA declaration) | `eligibleCapabilities` offers three items. The only observing one is `FIRST_PICTURE`, worded "read what is publicly visible… so advice starts from facts, not guesses". It is the only way to "do something now". | Injected context, strong driver |
| Goal reading | The neutral confirmed goal is read as `NEEDS_DEFINITION` with missing target, baseline and measure and `ASK target` options. | Drives the repeated "how many extra covers?" question (B11 s2 asked it in turns 1 and 2); not the profiling line |
| Admitted skills and prerequisites | They produce the "profiling first" ordering in the month plan (valid by prerequisites) and the plan-turn repairs (section 4). | Contributes to ordering, not to the repeated line |
| Automatically supplied expertise | B11 only (Customer Profiling, matched on the words "weekday", "regulars", "customers"); its first bullet says "Observe before you ask: read the listing, reviews, site…". B05 had no expertise supplied and shows the **higher** rate (21/32 against 13/32). | Reinforces, not necessary |
| Structured plan generation / response processing | No profiling text is generated or appended after the decision. | Not an origin |

**Timeline evidence.** Q2 on `@14` before the 22854 edit: 31 `FIRST_PICTURE` decisions and 26 closing proposals of 64 turns. After the edit: 43 and 35. Base path Q1 (`@6`, no goal): 21 `FIRST_PICTURE` decisions. The 22854 sentence plausibly added to an existing tendency; with 64 turns and no control this is consistent, not proven.

## 2. Contextual reasoning: the eight new office regulars

- **Did it reach the reasoner?** Yes. It was in `ownerSaid` that turn (143 characters) and, from the next turn, in `history` (3.6k to 7.6k characters by turn 8), so it stayed available. In B11 s2 turn 5 the reply used it ("8 regulars gives you a strong starting base to draw in more of their coworkers") and the month plan mentioned them in week 3.
- **Was it distinguishable from missing information? No.** `facts` held only four entries (script, name, city, category). `ownerPoints` was empty that turn: its kinds are PREFERENCE, CONSTRAINT and CORRECTION, so an owner-reported business fact has no slot. The only structured "what is missing" signal was the goal reading (target, baseline, measure missing). The instruction "Read `facts` first: if they already hold what a capability would give, do not call it again" therefore can never fire for something the owner told us.
- **Why public-presence profiling first?** The reply gave the right advice, then closed by proposing the one runnable observation, for the reasons in section 1. The loss is the unconditional closing step and the missing concrete use of the regulars (a referral or colleague invitation), not ignorance of the fact. A second loss: in the plan and the budget-cut answer (turn 8) the regulars drop out in most seeds.

## 3. Expertise utilisation: zero requests in 74 calls

| Case | Evidence | Reading |
|---|---|---|
| B11, 38 calls | Customer Profiling expertise already supplied on every call (topic match). | Already supplied: no request needed. |
| B05, 36 calls | One asset offered (`expertiseAvailable`: Customer Profiling, `consultWhen`: who the buyers are, who stays or leaves, how they compare). The scenario's concerns were rating, review requests, aligner photos, website, budget. None matches. | Available but not relevant: not a defect. |
| Other assets | Six assets exist; the harness holds three skills, so five were never offered. | Not an interface problem. |
| Instruction | The expertise paragraph is explicit (ids as a list, with an example); E1c showed 10 of 12 conversations retrieving when the concern fitted. | No sign that the instruction or the interface discourages retrieval. |

Conclusion: zero requests is expected here and is not a defect. It also means Q1/Q2 say nothing about expertise benefit.

## 4. Repair overhead

| | Q1 (4 repair turns of 64) | Q2 (10 of 64) |
|---|---|---|
| Format slips (PROPOSAL_SHAPE) | 1 (a timestamp string in `moment`) | 6: `schemaVersion` omitted ×4, `moment` "NOW" ×1, `candidateSkills` given as objects ×1 |
| Work not started yet claimed ("I am starting…") | 3 | 1 |
| Month-plan turn | none | 4 of 4 B11 seeds repaired at the plan turn: SKILL_PLAN_INVALID ×2 (`CONTENT_STRATEGY` planned though its prerequisites are not held, which `@14` tells it to leave out), CAPABILITY_NOT_DECLARED ×2, GUARANTEE ×1, PLAN downgraded to advice ×2 |

Reproduced offline with the production parser: after the optional keys are removed exactly as the port does, a missing `schemaVersion` is the cause of 4 of the 6 shape refusals. **Avoidable:** 5 of 10 repair turns are unambiguous format slips (missing `schemaVersion`, object-form `candidateSkills`) of the same kind already normalised for `evidenceRef`; plan-turn repairs (4) are an instruction-compliance problem; the `moment` string and the one unsupported claim are legitimate refusals.

**The "112" advisory is a supported figure, falsely flagged.** 112 is the observed `review_count` of the dossier (`fixtures/pune.v1#review_count`) and is in `facts`. The sentence was "your 4.1 rating from 112 reviews". Reproduced offline: the figure is flagged when it follows "rating from", and not in "your 112 reviews are solid", for every wording of the supporting line. So the numeric role check reads the nearer left-hand noun ("rating") instead of the following unit ("reviews"). Under `enforce` it would be a false refusal. Classification: supported, role-attribution false positive; it belongs to A3 and is not fixed here.

## 5. Proposed bounded correction (not applied)

Profession-agnostic, smallest first. Instruction changes make a new layer version `@15` (the published `@14` stays) pinned by the BP and the harness; the code items are small and inside the existing normaliser.

1. **Instruction `@15` (three small replacements, no new stage, no skill-name rule):**
   - Item 4, replace "do what you can start now through an eligible capability, and advise on the rest" with: "Answer the owner's concern first from what you already have: their words, `history` and `facts`. Propose a capability only when its result would change your advice and you do not already have that information; do not end a reply by proposing a step you already proposed unless something has changed."
   - Decision section, replace "then what the step adds" with "the capability is named only if the owner needs to decide something about it".
   - Add to "Read `facts` first": "What the owner tells you in any turn (their customers, figures, changes in their business) is evidence as good as `facts`: treat it as known, use it before asking or observing, and say what follows from it." And in the plan paragraph: "Name in `PLAN` or `candidateSkills` only skills whose prerequisites are in `admittedSkills` and met; describe the others in `text`."
   - Add "`schemaVersion` is always the number 2."
2. **Normaliser (code, `trial_planner.normalise_v2`):** a missing `schemaVersion` is read as 2 (the request states it), and `candidateSkills` given as objects with a `skillId` become a list of ids; both recorded as normalisations. Evidence, safety and authority checks unchanged; unknown keys and other wrong types still refused.
3. **Optional, needs Founder decision, not in the minimal set:** the DMA capability line for `FIRST_PICTURE` ("so advice starts from facts, not guesses") reworded to a neutral "to add what the public pages show to what you already know". It is DMA content, so it needs approval; I would test 1 and 2 first.
4. **Not proposed:** an owner-fact kind for `ownerPoints` (larger change), the numeric role fix (A3 work), any change to expertise or prerequisites.

## 6. Offline regression tests (to add on approval)

- `@15` text contains the answer-first rule, the owner-evidence rule, the schemaVersion rule and the plan rule; contains no skill, profession or scenario name and no count of skills; keeps every safety line (NO AUTHORITY, promise words).
- Normaliser: missing `schemaVersion` accepted as 2 and recorded; wrong value, unknown key, non-list `candidateSkills`, string `moment` still refused; object-form skills mapped to ids and still validated against the catalogue; replaying the six recorded Q2 shape refusals through the production path gives 5 accepted, 1 refused.
- Production-path checks that nothing weaker was introduced: the allocation, promise and untied-figure tests; the 245-turn replay (0 new refusals).
- Prerequisite and catalogue tests unchanged.

## 7. Expected impact (unmeasured, to be tested in a paid run only if authorised)

Closing proposals should fall toward the baseline level (8 to 16 per 64 turns), shape repairs by about 5 turns per 64 (about INR 0.3 per conversation), and the repeated target question should stop only if the goal reading is also handled (not in this correction; it is the neutral goal of the harness). Judge scores are not predictable offline, and the plan-turn repairs depend on whether the model follows the clearer rule.

## 8. Rollback

Instruction: repoint the pins to `@14` (the layer is versioned and `@14` is not edited); the harness pin and the BP pin revert with the commit. Code: revert the normaliser commit; no data migration. The candidate `b2ab4de57`, its attestation and all Q1/Q2 evidence are untouched.

No change is applied and nothing is authorised by this report; the next step is the Founder's decision on items 1 to 3.
