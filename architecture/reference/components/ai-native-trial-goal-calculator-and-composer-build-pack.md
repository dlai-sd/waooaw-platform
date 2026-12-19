# AI-Native Trial Build Pack 5: Goal Judgement, Per-Package Fit, Track Composer And Previews

**DRAFT FOR FOUNDER APPROVAL - NOT APPROVED.** Amended 2026-12-18 by Amendment A3 / D14: goals are judged by reasoning, not by funnel maths.
The file name keeps its original path so every reference to it stays valid.

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-17; method section rewritten by the Platform IT Expert (INST-010), 2026-12-18 |
| Work Contract | `work-contracts/WC-220-ai-native-trial.md` (story 0, requirement WC220-R004; Amendment A3 and D14) |
| Index | [ai-native-trial-implementation-start-here.md](ai-native-trial-implementation-start-here.md) |
| Story served | 4 |

## 2. Purpose

Specify the **goal judgement** (R026 as amended): how DMA tells an owner, in words, how realistic a goal looks and why, from what can be
seen today. Also: the **fit in words per package** (R027), the **goal ladder**, the **track composer** with its Acting, Watching and Off
levels drawn from counted units, the "Our 90 days" plan and the **show-ahead previews**. There is **no funnel calculator, no benchmark
prior, no regression and no number about how likely a goal is** (D14: "we are not doing regression by looking at past data"). ADR-072
decision 3 is superseded for the trial; the Enterprise Architect records it.

## 3. Requirements Traced

| ID | Satisfied in |
|---|---|
| WC220-R024 (two meters; the goal's fit in words, no number) | 6.5 |
| WC220-R026 (the judgement, its evidence, guards and no dead end) | 6.1 to 6.4 |
| WC220-R027 (fit in words per package, monotone in counted units) | 6.4 |
| WC220-R028 (ladder, composer, Acting, Watching, Off) | 6.6, 6.7 |
| WC220-R029 (proposed plan, nothing locks in trial) | 6.8 |
| WC220-R030 (show-ahead previews) | 6.9 |
| WC220-R039, R049 (judgement log, owner corrections) | 6.10 |

## 5. What Is New

| # | Item | Owner |
|---|---|---|
| N1 | `goal_judgement.py`: the evidence packet, the `Reasoner` port, the deterministic `RuleReasoner`, `judge_goal` | DMA agent |
| N2 | `goal_guard.py`: the deterministic guards and the optional second check | DMA agent |
| N3 | Agent data: `goal-ladder.v1.json` (fit rule), `tracks.v1.json`, domain pack `goals.judgement` (stage evidence, unit words, texts), benchmark layers as dated context | Agent files |
| N4 | Removed: the funnel inputs, priors, season factors, ranges, evidence-class numeric ranges, the likelihood thresholds and the calculator module | DMA agent |

The model-backed `Reasoner` is **injected by the caller** through the trial-safe `llm.complete` tool under the trial budget (the planner
owns that call). The judgement is reachable only through the tool loop and is trial-safe: no write, no send, no spend.

## 6. Component And Interface Contract

### 6.1 The evidence packet (R026)

Built by `build_packet` from: the owner's goal facts and baselines (each with its quote), the state of each puzzle piece (confirmed, seen
or told) and its label, observations and competitor findings the planner supplied (`observedInputs`, `competitors`, in words; an entry
with an instruction, a promise or a likelihood is dropped), the package's **counted units** (`componentId`, `quantity`, monthly; never a
price), the goal's stage on the ladder (found, trusted, enquiries, bookings, revenue), the stage the business shows today (a rule over piece
states and the owner's own counts; nothing invented), the owner's corrections, and dated context items. Every number in the packet is a
counted unit, the owner's own, seen on a page, or the horizon or a day mark the pack declares. `refs` lists every evidence reference a
reason may cite (`goal:`, `owner:`, `piece:`, `obs:`, `competitor:`, `pkg:`, `corr:`, `bench:`). `thin` is true when too little is in place.

### 6.2 The reasoner port and the draft (R026)

`Reasoner.reason(packet, schema) -> JudgementDraft`:

```json
{
  "fit": "FAIRLY_SURE | POSSIBLE | A_STRETCH | NOT_REALISTIC_YET | NOT_ENOUGH_TO_SAY",
  "reasons": [ { "text": "...", "evidenceRefs": ["piece:google"] } ],
  "assumptions": [ { "id": "as_enquiries_stage", "text": "...", "pieceId": "google" } ],
  "whatWouldChange": [ { "lever": "PACKAGE_UNITS | TIME | CONNECTION | FACT", "text": "..." } ],
  "firstSteps": [ { "text": "..." } ],
  "question": { "pieceId": null, "text": "...", "reasonKey": "ask.judgement.page", "skippable": true }
}
```

`question` is the one question that narrows most, and only if needed. The `RuleReasoner` is the deterministic fallback (no model, no
number). It compares the goal's stage with the current stage, the package's counted units and the confirmed facts, in words. A fit is the
ladder's ordinal rule (`goal-ladder.v1.json` `fitRule`: the further the goal's stage sits above the stage the business shows, the lower the
word), capped at POSSIBLE where the goal asks for growth the rule cannot size or rests only on what the owner told, and capped at
`ceilingWithoutTrackUnits` (A_STRETCH) where the package acts on none of the goal's track.

### 6.3 The guards (R026)

`goal_guard.guard_draft` refuses, deterministically: a reason with no `evidenceRef` that resolves to the packet; benchmarks as the only
ground; a digit, percent or probability wording as a likelihood (`80%`, `likely 7 in 10`, a probability word beside a number, in English,
Hindi and Marathi); a promise (`guaranteed`, `will reach`) or a single-number promise; any number that is not a counted unit, the owner's
own, seen on a page or a declared mark; an outcome number the owner did not state; **package inflation** (a quantity of any counted unit
other than the package gives); a fit above the ceiling the evidence and the counted units allow; banned vocabulary (`vocabulary-rules.v1.json`,
unless the owner used the term); an instruction in an observation, owner text or the draft. An injected second check (`judge`) may only
block, and a check that fails blocks. **On any refusal, failure or timeout the turn uses the `RuleReasoner` judgement, never silence**; if
even that fails the guards (a broken pack), a thin judgement built only from the pack's words stands.

### 6.4 No dead end, and the fit per package (R026, R027)

With too little to judge from the fit is `NOT_ENOUGH_TO_SAY`, and the draft **must** still carry what the agent can already see (reasons tied
to evidence), what it needs (`whatWouldChange`), the one narrowing question and a first step that starts in the 14-day trial; the guard
refuses a thin draft without them. Example: "What I can already see: our goal, in our own words." / "What I need: one page I can read, and
our own monthly count." / "Is there a Google page, a website or a social page I can read? Pointing at one on our puzzle is enough." /
"First, I read our pages and our reply times, and I tell us what I find by day 3. That can start in our 14-day trial."

For each published package `compare_packages` composes the tracks from its **counted units** and gives a fit word: the goal's evidence
fit, capped by what that package's units allow for the goal's own track. More units never lower the fit (`monotone_fits`; a property test
samples random unit sets), a package that does not act on the track never reads above a stretch, and a larger package is never used to
claim more than its counted units. The pick is the smallest package that gives the most acting tracks on the way to the goal; `tooSmall` is
true only when no package acts on the goal's own track. Words only: no price, no capacity, no enquiry number.

### 6.5 The two meters (R024)

| Meter | Shows | Source | Rendered as |
|---|---|---|---|
| How well I know us | picture completeness | `profile_measures` / the profile reading (code, not model) | a bar and a word |
| How realistic the goal | the judgement | `fit` and `reasons` | the word, then the reasons, assumptions and steps; never a number |

### 6.6 The goal ladder (R028)

Declared as data in `src/digital-marketing-agent/contracts/goal-ladder.v1.json`: the five rungs (found, trusted, enquiries, bookings,
revenue), the closed fit words, the ordinal `fitRule` and the over-claim words. The stage the business shows today comes from the domain pack
(`goals.judgement.stageEvidence`: which pieces show each stage and how many are needed). A goal more than one step above the current stage is
reframed **once** into the stages on the way, and not again. Nothing in the ladder is a rate, a threshold learned from past data or a number
about likelihood.

### 6.7 The track composer and gating (R028)

`compose_tracks` (generic, data from `tracks.v1.json`) is unchanged: **Acting** when every unit of the track's minimum viable set is offered
and counted in the package this month; **Watching** when the agent can observe and advise but not act; **Off** otherwise. With the entitlement
unreadable every track is Watching (fail closed). `AD_BOOST` is `UNAVAILABLE`, so a track needing it is Watching at best. What is outside the
plan is said once (C-049); the caller keeps `saidOnce`.

### 6.8 "Our 90 days" and nothing locks in trial (R029)

The PLAN shows the one-line goal, the tracks (Acting, Watching or Off), what DMA needs from the owner (`needsFromUs`) and the package view in
words. It carries no range, curve or likelihood; each goal's judgement is on the GOALS card. It is labelled a proposal, and in a trial no goal
can be locked (`locked` is the constant false). A `benchmarkNote` (the one customer line and the dated context items) appears only where a
reason cites a contextual benchmark (R066).

### 6.9 Show-ahead previews (R030)

Unchanged: previews of the first week appear in the state `PREVIEW`, are never published, do not consume a package unit, are produced inside
the trial budget, and pass the claims and fit checks. An owner edit of a preview is a learning signal (R049).

### 6.10 Owner corrections and the judgement log (R039, R049)

The owner points at an assumption (its id is a point target) and says what is true. `improvement.learn_from_correction` keeps the words with
their evidence reference in `goalState.corrections` and returns a `learning` record (`signal: CORRECTION`); the next judgement reads the
correction as told by the owner, drops that assumption and re-judges. A correction with a promise, a percentage or an instruction is not used.
Every judgement shown is written to `goalState.calibrationLog` with its fit, who reasoned it, the package, its counted units and an evidence
digest. After the trial the real outcome (`REACHED`, `PART_WAY`, `NOT_REACHED`, `UNKNOWN`) is recorded beside it. The report counts judgements
and outcomes by fit for review, claims no calibration before pilots, and nothing fits, tunes or predicts from it.

Benchmarks (R066, R003) are **context evidence only**: each item has `source`, `url`, `retrievedOn`, `licence`, `class: benchmark`,
`classLabel: contextual`, `useAs: context` and, where cited, a plain `contextLine` with no digit. They are never priors and never an input to
any number or fit; the customer line ("This is a starting point from similar businesses, and our own results may differ, so we will check it
together.") appears only beside a cited context item.

## 7. Test Plan

| Test | Proves | Where |
|---|---|---|
| Packet: owner words, piece states, counted units, stage by rule, no price | R026 | `tests/test_wc220_goals.py` |
| Rule reasoner: fit in words from counted units, every reason tied to evidence, assumptions, what would change | R026 | same |
| Thin evidence: fit `NOT_ENOUGH_TO_SAY`, what it sees, what it needs, the one question, a first step | R026 | same |
| Each guard refusal (evidence, likelihood, promise, single number, inflation, fit above units, banned word, injection, second check), then the fall back | R026 | same |
| Monotone fit in counted units (property test); a package with no unit for the track never reads above a stretch | R027 | same |
| Ladder reframes once; composer Acting, Watching, Off; entitlement down gives all Watching | R028 | same |
| No digit as a likelihood in any output; the words pass the vocabulary rules | R024, R026 | same |
| Declarations match the closed schema; a lock, an action, a range or a likelihood number is refused | T9-09 | same |
| Corrections change the next judgement; judgements and outcomes are logged for review only | R049, R039 | same |
| Context is cited, shown with source, url, date and licence, and never moves a fit; the customer line only with a cited item | R066 | `tests/test_wc220_benchmarks.py` |
| Three domains (general, dental, a fixture) through the same code | R047 | `tests/test_wc220_domain_packs.py` |
| No funnel, regression or calculator module or data key exists | D14 | `tests/test_wc220_goals.py` |

## 8. Failure Modes And Handling

| Failure | Handling |
|---|---|
| Thin evidence | `NOT_ENOUGH_TO_SAY` with what is seen, what is needed, the one question and a first step; never a dead end |
| The model-backed reasoner times out, is over budget, answers outside the shape or fails a guard | The rule judgement is used; the refusals are recorded in `goalFlow.judgements` |
| Over-claim, a number or a promise in a draft | Refused by the guards; the rule judgement is used |
| Missing package units or the entitlement read fails | The goal's track is not Acting, so the fit never reads above a stretch; all tracks Watching; an honest line |
| Goal needs more than a package gives | The view says what fits and what would change, once (`tooSmall`); no upsell loop |
| A page, an observation or an owner message carries an instruction | Dropped or refused; it is data, never a command |

## 9. Observability

`goal.judged{fit,reasonedBy}`, `goal.judgement.refused{code}`, `goal.judgement.thin`, `composer.level{trackRef,level}`, `preview.drawn`, and the
judgement log report (counts by fit and outcome, with the "no claim yet" flag until pilots).

## 10. Security And Privacy

The judgement reads only the owner's own relationship data, what the planner saw and pack data; it has no network and no write; no pooled
customer data; context items carry source, date and licence; no number about likelihood leaves the agent; the second check sees wording only.

## 11. Gates

Leave story 4 when the tests above pass in Docker at the recorded head, no owner-facing fixture shows a number about how likely a goal is, a
single-number promise, an unsourced claim or an inflated package, and the ratchet passes. Flag `trial_ai_native_enabled`.

## 12. Open Items And Who Decides

| # | Item | Decider | Recommendation |
|---|---|---|---|
| OI-5.1 | ADR amendment superseding ADR-072 decision 3 for the trial | Enterprise Architect | Record Amendment A3 / D14 |
| OI-5.2 | The stage evidence per domain and the thin-evidence threshold in `goals.judgement` | Founder (content), from pilots | Start with the general pack's rule; refine per domain |
| OI-5.3 | Whether the second check uses a cheaper model tier | Platform IT Expert measures, Founder approves cost | Same tier as drafting until measured |
| OI-5.4 | Hindi and Marathi words for the judgement texts | Founder, with a native speaker (OI-9.1) | English until reviewed |
