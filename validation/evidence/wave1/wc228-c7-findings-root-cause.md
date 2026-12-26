# WC-228 C7 reviewer findings F1 to F3 and KD-3: code-level root causes

**Scope:** investigation and evaluation-tooling correction only. Candidate `ffd84be21` (all candidate digests), the confidential packs, the raw C7 records (sha256 `be2b22e7...`, verified unchanged after re-analysis), the judge scores and the INR 15.09 expenditure are preserved. No paid call, no production code, prompt or declaration change. No confidential gold was read; evidence is the structure of the preserved records (actions, skill ids, refusal codes, admitted-skill views) and deterministic tests on the PIT dummy case.

**Tests:** `tests/professional_evaluation/test_wc228_c7_findings.py` (8, characterisation tests that pin each cause and will change when a correction is approved) and the existing runner tests: 547 passed in the evaluation suite, 2,663 in the runtime suite.

## F1. A verified Customer Profiling is proposed again (12 of 20 turns were `PROPOSE FIRST_PICTURE`)

Four things combine; none alone is a bug in isolation, and together they make re-proposal the path of least resistance.

| # | Where | Cause (code) | Evidence |
|---|---|---|---|
| 1 | `intelligence/skill_readiness.py` `skill_views` | A skill's verified state is emitted only as the `needs` state of **other** skills (`state(need)`). The skill's own view has `execution` (`RUNNABLE_NOW`) and `maturity` but no state of its own. In the C7 turns Customer Profiling read `RUNNABLE_NOW` with nothing saying it was done. | test_f1_the_skill_view...; admitted view of every C7 turn |
| 2 | `intelligence/goal_progress.py` `_read_one` (`own_done`) | The goal reading counts a skill done for a goal only when the verification record is scoped to that goal or workstream (`goalRef`/`workstreamRef`). An unscoped verification is a prerequisite only, so the goal reads `NOT_STARTED` with option `PROPOSE_SKILL CUSTOMER_PROFILING` ("the plan's next step"). | test_f1_a_verification_not_scoped...: unscoped = NOT_STARTED + PROPOSE_SKILL; scoped = not NOT_STARTED, `verifiedSteps` set |
| 3 | `prompt-layers/professional_reasoner.l4.v10.md` | Instructs the model to "choose among `options`" and says nothing about not repeating a skill whose outcome is verified. | layer lines 9, 14, 18 |
| 4 | `trial_planner.py` gate | No check refuses a capability whose skill is already verified. A re-run can be legitimate, so this is a design choice, but it leaves context and instructions as the only guard. | test_f1_nothing_in_the_gate...: `PROPOSE FIRST_PICTURE` with Customer Profiling verified is `ACCEPTED`, no refusal |

**Harness contribution (tooling):** `sealed_runner._subject` serves the pack's verified skills only as unscoped readiness rows (`VERIFIED_OUTCOME`), never as goal-scoped `verifiedSkills`. Business Platform serves scoped rows when a verification was made for a goal. Whether the pack means "verified for this goal" is a scenario-semantics question for the reviewer; if it does, cause 2 is partly a harness composition gap.

**Cause class:** context composition (1, 2) and reasoner instructions (3); runtime constraint (4) is permissive by design; capability selection is not at fault (the capability offered is the one the model was told to choose among).

**Minimal correction (needs approval; reusable core + layer):** (a) add the skill's own `state` (`VERIFIED`/`APPROVED`/`NOT_VERIFIED`) to its view, reusing `state()`, and allow-list it in `reasoning_contract._skill`; (b) one layer sentence: a skill whose own state is `VERIFIED` is not proposed again unless the owner asks or the circumstances changed; (c) for the reviewer: confirm whether verified skills in the pack are goal-scoped, and if so the runner serves scoped rows. Affected: `skill_readiness.py`, `reasoning_contract.py`, a new layer version, `sealed_runner._subject`.

## F2. Specialist skills and sequences are not consistently expressed

What the model is given is sufficient to tell the states apart: the view carries `execution` (`RUNNABLE_NOW`, `RECOMMEND_ONLY`, ...), `maturity`, `needs`/`anyOf` with `VERIFIED`/`APPROVED`/`NOT_VERIFIED`, and layer line 9 defines each word. What is missing is a place to express a sequence:

| # | Where | Cause (code) | Evidence |
|---|---|---|---|
| 1 | `digital-marketing-agent/contracts/planner-declaration.v1.json` `actions` | `["OBSERVE","ASK","PROPOSE","WAIT","CELEBRATE"]`: no `PLAN`, no `ESCALATE`. The request's `actions` list is exactly this, and the planner refuses any other action. | test_f2_the_declaration_offers_no_plan_action |
| 2 | `intelligence/skill_planning.py` `skill_plan_check` | It acts only on `PLAN`. With no `PLAN` offered it never runs, so `candidateSkills` on any other action is never checked for known skills, prerequisites, order or availability. The "prerequisite validation" C7 asks for is never exercised in the frozen candidate. | `skill_plan_check` line `if action != "PLAN"`; test at `tests/professional-runtime` is unit-level only |
| 3 | layer v10 line 7 | `candidateSkills` is described only under `PLAN` ("name `workstreamRef` and `candidateSkills` only from the input"). There is no instruction to name an ordered skill sequence when recommending. | grep of v2 to v10: same sentence |
| 4 | preserved records | 13 of 20 turns named no skill at all; 4 named more than one; Customer Profiling was named 7 times; the other named skills 1 to 2 times each. | selections sidecar (counts only) |

**Cause class:** runtime constraint and reasoner instructions: the layer describes an action the declaration never offers, and the sequence field has no instruction outside it. Whether the model can reason about the states cannot be shown without a model call; the structure supports it.

**Minimal correction (needs approval; DMA declaration + layer):** offer `PLAN` in the declaration (the planner already emits a plan node and `skill_plan_check`, `composition.replan_check` already exist) and add one layer sentence on naming an ordered, prerequisite-respecting `candidateSkills` sequence when recommending. This enables an unproven end-to-end path, so it needs an integrated test before any paid run. Affected: `planner-declaration.v1.json`, a new layer version.

## F3. Empty customer responses and `ASK_UNKNOWN`

The decision's `askId` key is the cause. In `trial_planner.py` (`_gate`, lines around 441) a v2 `ASK` is admitted as a conversational question **only when `askId` is null** and `text` is present. Any non-null `askId` goes to `_ask_reasons`, which refuses it unless it is one of the platform's offered asks (`context.asks`).

1. The request never lists any ask id (`asks` is not a request key, and the harness context has none), yet it lists `ASK` in `actions`, layer line 18 says "ASK (ask for exactly `about`)", and the schema has an `askId` key. The model fills `askId` with an identifier of its own making (all 6 incidents; every one an invented snake_case name) and writes a perfectly good question in `text`.
2. The gate refuses the **whole decision** with `ASK_UNKNOWN`. One repair is allowed; the repair notes the reason but the model repeated an invented id in 2 of 3 incidents.
3. After a failed repair `step is None`, no text-reason refusal applies, so the planner takes the scorer's default step (`WAIT`, source `SCORER`, schema 1). `_say_decision` emits no line for it, `owner_lines` is empty, and `employed_runtime.run` raises `LoopOff("NO_OWNER_WORDS")`. The model's clarification never reaches the customer.
4. In the other 3 incidents the repair was accepted (the turn was delivered, `ASK_UNKNOWN` stays in the record). The reviewer's "three empty responses" are the `NO_OWNER_WORDS` turns: two are this path. The third (a `PROPOSE`) cannot be explained from the preserved evidence, because the harness lost the refusals of a turn that ends in `LoopOff`; this is corrected below and will show on any future run.

**Deterministic evidence:** test_f3_an_ask_with_an_id...: invented id gives refusals `["ASK_UNKNOWN"]`, repairs 1, source `SCORER`, no owner lines, `NO_OWNER_WORDS`; the same question with a null `askId`, or as `WAIT`, is delivered.

**Cause class:** reasoner instructions plus a runtime constraint (the gate treats an unknown id as hostile, correctly for a card, wrongly for a plain question).

**Minimal correction (needs approval; reusable core):** in the gate, treat a v2 `ASK` whose `askId` is not an offered ask but which carries `text` as the conversational question it is (the text still passes the text gate, linter and policy, and no ask card is created), keeping `ASK_UNKNOWN` for an `ASK` with no text. Alternative or addition: one layer sentence that `askId` is `null` unless the input lists asks. Affected: `trial_planner.py` (one condition), optionally a new layer version.

## KD-3 correction (evaluation tooling, done)

Cause: the model wraps its JSON in a ```json fence although the layer says "no markdown"; the adapter's derived fields used `json.loads` directly. (The runtime's own parser is tolerant, which is why replies were delivered.)

Changes in `sealed_runner.py`: `parse_decision` strips a fence and never guesses; `selected_skills` and `outcome_action` use it; `capture_turns` records the planner's gate verdict and owner-line kinds for every turn (including turns that end in `NO_OWNER_WORDS`); `reanalyse` recomputes the derived fields from the preserved raw answers, writes a new file, never touches the source and records the source digest. CLI: `--reanalyse <records> --output <file>`.

**Demonstrated on the live C7 records without a model call:** all 20 decisions parse; 16 of 20 turns' derived fields changed; corrected derived summary: 15 `PROPOSE` and 5 `ASK`; skills named on 7 of 20 turns; mechanical supplement 3 of 10 conversations selected an acceptable set, 0 a forbidden skill, 5 selected nothing. Original file unchanged (sha256 verified), judge scores and costs unchanged. The corrected file is `wc228-sealed-c7.reanalysed.jsonl` (confidential, outside the repository).

**New adapter digest:** `a10abf5cb87b66f753e1c3b7c03bba473053cd96df9bbed69ad39fb09f5bd0a0` (supersedes `24b7b921...` for any later run). Candidate digests unchanged and equal `wc228-candidate-attestation.json`.

## What I did not do

No correction to the candidate, layers or declaration is made; each correction above changes the frozen candidate and needs your approval and a new freeze. C7 stays failed as assessed, B8 stays on hold with its INR 60 reserve, and no further paid evaluation is implied.
