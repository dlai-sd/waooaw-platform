# ADR-072 Amendment Proposal: Goals Are Judged By Reasoning, Not By A Funnel Calculator

**PROPOSAL FOR THE CHIEF ENTERPRISE ARCHITECT, NOT A DECISION.** Drafted by the Platform IT Expert (INST-010) on 2026-12-18. No ADR is created here; the Enterprise Architect decides whether to amend ADR-072 and how.

**Work Contract:** WC-220 (D14, Amendment A3, R026 as amended, R003, R066). **Amends if accepted:** ADR-072 decision 3 and the `goal.calculate` entry in C.7(b); ADR-062 section 4 returns to nine tools.

## 1. Context

ADR-072 decision 3 added `goal.calculate`, a pure deterministic funnel-range calculator (a funnel with input ranges, updated by the owner's own history), as a tenth tool, and C.7(b) lists it as trial-safe. On 2026-12-18 the Founder directed (D14): "we are not doing regression by looking at past data". A goal is to be judged by reasoning over what can be seen today (how the business shows up, what nearby competitors visibly do, the package's counted units, the owner's own words), explained in words with its evidence and correctable assumptions, and never a dead end. The contract records that this supersedes ADR-072 decision 3 for the trial and that the Enterprise Architect records the amendment (Amendment A3).

The code has already moved (WC-220 commit `eeb41ff3`), ahead of the record:

- `src/digital-marketing-agent/digital_marketing/goal_calculator.py` (488 lines) is **removed**.
- `goal_judgement.py` is **new**: an evidence packet, a reasoner port, a deterministic `RuleReasoner` fallback and the guarded judgement. The model-backed reasoner is injected by the caller through the existing trial-safe `llm.complete` tool under the trial budget.
- `goal_guard.py` (deterministic guards), `goal_composer.py` (counted units and the track a package acts on), `goal_data.py` and `goal_benchmarks.py` (dated context items only) were reshaped around it.
- `trial-tools.v1.json` lists no `goal.calculate`; no tenth tool was built, so the closed catalogue of ADR-062 stays at nine.

## 2. Decision proposed

1. Replace ADR-072 decision 3. A goal's realism is a **reasoning step** over a packet of today's evidence. It returns a fit in words, reasons each tied to an evidence reference, assumptions the owner can correct, what would change the fit (package counted units, time, a missing connection) and first steps. It never returns a number or percentage as a likelihood and never a single-number promise (WC214-R009).
2. Do **not** add `goal.calculate`. The reasoner runs through `llm.complete` (already trial-safe, governed inference, reserved against the trial lot). Remove `goal.calculate` from C.7(b); ADR-062 section 4 stays a closed catalogue of nine.
3. Deterministic guards run on every draft, the model's or the rule's: a reason without evidence, a digit expressing likelihood, a fit above what the package's counted units allow, and an over-claim are refused; a second check runs before the owner sees the text. Observations and owner text pass the shared injection rules and are data, never commands.
4. Benchmark data (R003, R066) stays only as **optional dated context** with source, date and licence. It is never a prior and never an input to a number. The method sentence of R003 ("a funnel with input ranges") is replaced by this decision; the benchmark source list is unchanged.
5. Where there is too little to judge the agent says what it can already see, what it needs, and asks the one question that narrows most. It never ends in a dead end.
6. Cross-customer learning stays deferred and needs the Founder's written consent (WC214-R026).

## 3. Alternatives

| Alternative | Why not |
|---|---|
| Keep the funnel calculator (ADR-072 as accepted) | Contradicts D14; its priors read as a model of past data |
| Keep the calculator but hide the numbers | Still a statistical method under the words; the Founder's direction is about the method |
| Model-only reasoning with no guards | Allows invented numbers and over-claims; C-049 honest limitation needs deterministic guards |
| Add `goal.judge` as a tenth tool | The judgement is reached through the existing `llm.complete` and the tool loop; a new tool adds a catalogue change with no new capability |

## 4. Safeguards

Deterministic guards before the owner sees anything (item 3); a rule reasoner as fallback when the model is off or the cap is reached, so quality is never lowered silently; the 200-rupee trial reservation bounds the model use; the fit can never exceed the counted units; ranges and fits carry "still learning" until calibrated by pilots; replay tests (the ten golden paths and the journey trace) assert no digits as likelihood.

## 5. Reversal

Restore `goal_calculator.py` from `eeb41ff3^` and re-add `goal.calculate` by addendum to ADR-062 and C.7(b). The judgement module and the guards remain usable beside it, and the packet schema is additive. Reversal needs a new Founder decision because D14 states the opposite.

## 6. What changes in the code (already done unless marked)

| Item | State |
|---|---|
| `goal_calculator.py` removed; `goal_judgement.py`, `goal_guard.py`, `goal_benchmarks.py` added; `goal_composer.py`, `goal_outputs.py`, `goal_turn.py` rewired | Done (`eeb41ff3`) |
| `trial-tools.v1.json` carries no `goal.calculate`; `planner-declaration.v1.json` added | Done |
| Domain-pack `goals.v1.json` files carry the judgement words and dated context | Done |
| ADR-072 decision 3 and C.7(b) text, ADR-062 section 4 note, R003 method sentence | **Awaiting the Enterprise Architect** |
| Build pack "goal calculator and composer" sections 6.1 to 6.4 | Rewritten for D14; its file name still says calculator |
