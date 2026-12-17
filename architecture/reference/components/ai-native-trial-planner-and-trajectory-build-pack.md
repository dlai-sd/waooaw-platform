# AI-Native Trial Build Pack 3: Planner Contract And Trajectory Record

**DRAFT FOR FOUNDER APPROVAL - NOT APPROVED.** Documentation only. No implementation is authorized.

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-17 |
| Work Contract | `work-contracts/WC-220-ai-native-trial.md` (story 0, requirement WC220-R004) |
| Reader | Platform IT Expert (INST-010), after Founder approval, the planner decision record (R002) and the trial evaluation decision record (R050) |
| Index | [ai-native-trial-implementation-start-here.md](ai-native-trial-implementation-start-here.md) |
| Story served | 3 (and the improvement loop of story 4) |

## 2. Purpose

Specify the **one shared, bounded planner**: each turn it chooses among `OBSERVE`, `ASK`, `PROPOSE`, `WAIT` and `CELEBRATE`, uses only
declared capabilities and tools, never exceeds 6 steps a run by default or 12 at most, leaves a replayable **turn record**, treats
every observed page as data, confirms the business picture **by exception**, chases within the platform alert policy, and stops
within one turn on an Emergency Stop. The principle is **the model proposes, deterministic code disposes**: the model suggests the
next action in a closed schema; an admission gate written as code accepts or refuses it. A refused proposal gets one repair, then
the code's own default action runs, so the loop is bounded and the safety floor does not depend on model behaviour.

## 3. Requirements Traced

| ID | Satisfied in |
|---|---|
| WC220-R011 (DMA speaks first, language, DMA-started turns not counted) | 6.8 |
| WC220-R016 (planner, limits, turn record) | 6.1 to 6.5 |
| WC220-R019 (public pages as data, competitor confirmation, no pooled data) | 6.6 |
| WC220-R020 (picture by exception, asks with reasons, declined never repeated) | 6.7 |
| WC220-R021 (philosophy line and fit check) | 6.9 |
| WC220-R023 (chase within the alert policy) | 6.10 |
| WC220-R025 (delight moments with evidence) | 6.11 |
| WC220-R049 (improvement loop) | 6.12 |
| WC220-R052 (idempotent, resumable turns), R053 (third-party content minimisation), R054 (Emergency Stop) | 6.4, 6.6, 6.13 |

## 4. What Exists Today (verified 2026-12-17)

| Item | Where | Behaviour that matters |
|---|---|---|
| Tool loop and limits | `src/professional-runtime/tool_loop.py` (`DEFAULT_MAX_STEPS = 6`, `HARD_MAX_STEPS = 12`, env `DMA_TOOL_LOOP_MAX_STEPS`, clamped to 12); `src/agent-adapters/runtime_contract/tool_loop.py` (`MAXIMUM_STEPS = 12`, `MAXIMUM_REQUESTS_PER_STEP = 8`) | Governs **one skill operation**; the planner's run cap reuses the same constants |
| Closed tool catalogue | `src/professional-runtime/tool_catalogue.py` (nine tools; "no tool that writes, sends, publishes, pays or stores") | Planner may use no tool outside a capability's declaration |
| Tool declarations | `src/digital-marketing-agent/contracts/tool-declarations.v1.json` (130 operations of 41 skills; 9 tools) | Per operation tool list; the planner picks operations, not tools |
| Skill operations of the on-ramp | `CUSTOMER_PROFILING` (`FIRST_PICTURE`, `REFRESH_PICTURE`, `PROPOSE_GOALS`, `INDUCTION_TURN`), `MARKET_RESEARCH_AND_MATURITY` (`ASSESS_MATURITY`, `PUBLIC_ENRICHMENT`), `ACCOUNT_SETUP_AND_HEALTH` (skill 1b), `COMPETITIVE_INTELLIGENCE` (`PROPOSE_COMPARISON_SET`, `BASELINE_COMPETITORS`, `COMPETITIVE_GAP_REPORT`) | The capabilities the planner chooses among |
| Confirmed-or-observed rule | `src/digital-marketing-agent/digital_marketing/skill_profiling.py` `_confirmed` (CONFIRMED, or observed with an evidence reference and not disputed); gates WC214-R014 and R027 | Read-back by exception is already legal |
| Induction requirement set | `src/digital-marketing-agent/contracts/induction-requirements.v1.json` (17 items: 9 `ALWAYS`, 2 `WHEN_SKILL_SELECTED`, 6 `NEVER`) | Which items must be confirmed; `DMA-IND-011` is the notice |
| Untrusted evidence delimiters | `src/professional-runtime/tool_handlers/inference.py` (`EVIDENCE_OPEN`, `EVIDENCE_CLOSE`) | Observed text is already quoted as data in prompts |
| Observation | `src/professional-runtime/tool_handlers/observation.py` (`OWNER_NAMED_COMPETITOR` class, budget, cache with retention, gateway); `src/safe-fetch-worker/` | Reads are budgeted and gated; competitor reads need the owner to name the competitor |
| Conversation layer | `src/professional-runtime/conversation_layer/` (`router.py` `ConversationRouter`; `planner.py` `JourneyPlanner`; `composer.py`; `language.py`; `voice_conduct.py`; `owner_message.py`) | Owner-typed turns keep their router; `JourneyPlanner` keeps suggesting the next step; neither chooses DMA-started turns |
| Evaluation workflow | `src/professional-runtime/evaluation_workflow.py` (`EvaluationState` `INTERVIEWING`, `CONTEXT_ENRICHMENT`, `TRIAL_PLANNING`, `TRIAL_DEMONSTRATING`, `CONFIGURING`; `AnswerTag` `CUSTOMER_CONFIRMED_FACT`, `PUBLIC_EVIDENCE`, `INFERENCE`, `RECOMMENDATION`; `TrialDemonstrationService`); the Business Platform trial start already returns the workflow state `TRIAL_DEMONSTRATING` | The planner runs **inside** the `TRIAL_DEMONSTRATING` state; `AnswerTag` maps to the evidence classes of pack 5 (`PUBLIC_EVIDENCE` is observed, `CUSTOMER_CONFIRMED_FACT` is owner-confirmed; benchmark and assumed are added). Its rule that trial capabilities are free is amended by R050 (pack 4) |
| Timeline port | `router.py` `TimelinePort.record(relationship_id, event_type, data)` (data may not hold `text`, `message`, `completion`, `prompt`) | Where turn records are written: no new store |
| Improvement ledger | `src/business-platform/Services/Ledger/ImprovementLedgerService.cs`, `LedgerStores.cs` (`PredictionRecord`, `ResultRecord`, `ReconciliationRecord`, `LessonRecord`, `BenchmarkRow`); `ledger.read` tool | Where outcomes and owner-edit lessons go |
| Scheduler | `src/professional-runtime/scheduler/` | Wake-ups for chases and refreshes |
| Alert policy | `src/business-platform/Services/Alerts/AlertPolicy.cs` (classes, `NUDGE` signal to `AT_RISK`, quiet hours 23:00 to 06:00, one primary message per relationship, family and period), `AlertPolicyService.RaiseAsync`; flag `dma_agent_declared_alerts_enabled` | Chase cadence uses the period of the event |
| Founder switches and kill switch | `src/professional-runtime/runtime_switches.py`; `src/professional-runtime/kill_switch.py`; `KillSwitchPort.held(skill_id, relationship_id)` in `router.py`; Emergency Stop (C-001) | Stop within one turn |
| Chat allowance | `AgentOperationModels.cs` `DefaultChatAllowance = 1000`; web `ChatAllowance` in `web/lib/agent-operation.ts` | FR-3 lifts the count for DMA-started turns |
| Trial gate in the executor | `src/professional-runtime/session_executor.py` `_check_trial_capability` | Pack 4 |

## 5. What Is New

| # | Item | Owner service | Why nothing delivered fits |
|---|---|---|---|
| N1 | `TurnPlanner` (generic) and its `AdmissionGate`, with the code scorer fallback | Professional Runtime | `JourneyPlanner` picks a next step for the owner, not a DMA-started action; the tool loop runs one operation |
| N2 | Manifest `planner` declaration (data) | Agent files | The manifest declares induction and planning, not turn actions |
| N3 | `planner.turn` timeline event and its schema | Professional Runtime to Business Platform timeline | No trajectory record exists |
| N4 | Replay format `waooaw.trial-planner-replay/v1` | Tests | The skill replay format covers one operation |
| N5 | Ask card, declined-ask memory, chase signal mapping | Agent declaration plus Business Platform fact store | New content, existing stores |
| N6 | `trial_planner_enabled` Founder switch | Business Platform switches | Existing mechanism |

## 6. Component And Interface Contract

### 6.1 Placement and relation to the delivered planners

`TurnPlanner` lives in Professional Runtime beside the conversation layer, is generic, and reads one agent declaration. It
**reuses** `ConversationRouter` to resolve an owner-typed turn to a skill and `JourneyPlanner` prerequisites to check a capability
is admissible; it **adds** the choice of a DMA-started action and the bounded loop. A "run" is one wake-up of the planner (an
owner turn, a scheduler tick, an observation refresh, an owner edit, the trial start). A "step" is one chosen action, which may
invoke one capability (a skill operation through the adapter, which runs its own tool loop under its own cap).

### 6.2 The agent's planner declaration (data) (R016)

Added to the employment interface manifest as a new top-level section (a minor version bump of the manifest; the DMA file is
`src/digital-marketing-agent/contracts/employment-interface-manifest.v1.json`):

```json
{
  "planner": {
    "contractVersion": "1.0.0",
    "actions": ["OBSERVE", "ASK", "PROPOSE", "WAIT", "CELEBRATE"],
    "steps": { "default": 6, "hard": 12 },
    "capabilities": [
      { "capabilityId": "FIRST_PICTURE", "skillId": "CUSTOMER_PROFILING", "operation": "FIRST_PICTURE",
        "actions": ["OBSERVE", "PROPOSE"], "trialSafe": true },
      { "capabilityId": "PICTURE_CHECK", "skillId": "MARKET_RESEARCH_AND_MATURITY", "operation": "ASSESS_MATURITY",
        "actions": ["OBSERVE", "PROPOSE"], "trialSafe": true },
      { "capabilityId": "ACCOUNT_HEALTH", "skillId": "ACCOUNT_SETUP_AND_HEALTH", "operation": "<declared operation>",
        "actions": ["OBSERVE", "PROPOSE"], "trialSafe": true },
      { "capabilityId": "NEARBY_SET", "skillId": "COMPETITIVE_INTELLIGENCE", "operation": "PROPOSE_COMPARISON_SET",
        "actions": ["PROPOSE", "ASK"], "trialSafe": true },
      { "capabilityId": "NEARBY_READ", "skillId": "COMPETITIVE_INTELLIGENCE", "operation": "BASELINE_COMPETITORS",
        "actions": ["OBSERVE"], "trialSafe": true, "requires": ["OWNER_CONFIRMED_COMPETITORS"] },
      { "capabilityId": "GOAL_RANGE", "skillId": "CUSTOMER_PROFILING", "operation": "PROPOSE_GOALS",
        "actions": ["PROPOSE"], "trialSafe": true, "requires": ["PICTURE_READY"] }
    ],
    "choiceRule": "VALUE_PER_OWNER_EFFORT",
    "stopRules": ["GATE_MET", "BUDGET_SPENT", "OWNER_DECLINED", "EVIDENCE_CONFLICT_ASKED_ONCE", "HOSTILE_SOURCE_DROPPED", "STEP_CAP", "EMERGENCY_STOP"],
    "pathTags": ["RICH_RESPONSIVE", "THIN_EVIDENCE", "NEW_NO_PRESENCE", "SILENT_OWNER", "UNREALISTIC_GOAL", "PACKAGE_TOO_SMALL", "AGENCY_AFFILIATED", "CONNECTION_BLOCKED", "PACKAGE_CHANGES", "TRIAL_ENDING"]
  }
}
```

The manifest may **lower** the step limits but never raise them: the runtime clamps to `HARD_MAX_STEPS` from `tool_loop.py`. Operation
names are declared by the agent and verified against `tool-declarations.v1.json` at load (a capability naming an undeclared
operation fails admission of the manifest). The `ACCOUNT_HEALTH` operation name is left for the Platform IT Expert to take from
`tool-declarations.v1.json` (skill `ACCOUNT_SETUP_AND_HEALTH`); this pack does not guess it.

### 6.3 The five actions

| Action | What it does | May call | Output |
|---|---|---|---|
| `OBSERVE` | Reads public pages, reviews, search, or its own ledger through a declared read capability | trial-safe capabilities only; `observe.read` only after the notice fact exists (6.6) | observations with source and date, facts with evidence refs |
| `ASK` | Offers one ask card (6.7) in the conversation window, as one digest per period | none (no tool) | an ask card, a chase schedule entry |
| `PROPOSE` | Offers a finding, a goal range, a plan or a preview as an `OutputDeclaration` (pack 2) | declared capability for the output | an output, a prediction recorded in the ledger |
| `WAIT` | Does nothing now and schedules the next wake | none | a scheduler entry; the live strip says `waiting` |
| `CELEBRATE` | Draws a moment overlay for a real win (6.11) | none | a moment with evidence refs |

### 6.4 The loop, the admission gate and idempotence (R016, R052)

```text
wake(trigger) -> runId = uuid5(relationshipId, trigger.kind, trigger.ref)
for step in 0 .. cap-1:                       # cap = min(manifest.steps.default, HARD_MAX_STEPS); never more than 12
    proposal = model.propose(closed schema)   # one call; context is facts, never raw page text outside delimiters
    verdict  = AdmissionGate.check(proposal)  # deterministic code (below)
    if verdict.refused: proposal = model.repair(verdict.reasons) once; verdict = gate.check(proposal)
    if verdict.refused: proposal = scorer.default()            # code, no model
    result = execute(proposal)                # capability call through the adapter, or compose a turn
    record turn (unique on runId, stepIndex)  # replay inserts nothing new
    if stopRule(result): break
```

`AdmissionGate` refuses a proposal when any of these holds: the action is not declared; the capability is not declared, not
`trialSafe` in a trial, or its `requires` are unmet; a declared tool of the capability lies outside the trial-safe set (pack 4); the
step cap is reached; the estimate exceeds the released tranche or the trial cap (pack 4); `observe` is attempted without the notice
fact; the target is a competitor the owner has not confirmed; the ask was declined before; the Emergency Stop or a kill switch is held
for the relationship or the skill; the `trial_planner_enabled` switch is `false`; the proposed text fails the vocabulary linter (pack
2) after one rewrite. **Idempotence (R052):** the turn record is unique on `(runId, stepIndex)`, every spend reservation uses the key
`uuid5(runId, stepIndex, "spend")` so a replay after a crash reserves once, and a model or tool timeout records a `WAIT` turn with
`stop.reason = "TIMEOUT"` and never a guess. The code scorer (`VALUE_PER_OWNER_EFFORT`) is: first the mandatory items not yet
confirmed or observed, then the item whose answer narrows the goal range most per unit of owner effort, optional items only when
they narrow the range.

### 6.5 The turn record (timeline event `planner.turn`) (R016)

Written through `TimelinePort.record`. It holds identifiers, enumerations and digests, **never** raw page text, owner message
text, prompts or completions (the timeline already forbids those keys), so it is safe to retain and to replay.

```json
{
  "schemaVersion": "1.0",
  "eventType": "planner.turn",
  "turnId": "trn_01J90A1",
  "runId": "6f1c...",
  "stepIndex": 1,
  "relationshipId": "b1f0c9a2-0000-4000-8000-000000000001",
  "occurredAt": "2026-12-17T09:41:12Z",
  "trigger": { "kind": "TRIAL_START", "ref": "trial:2b9..." },
  "action": "ASK",
  "capability": { "capabilityId": "FIRST_PICTURE", "skillId": "CUSTOMER_PROFILING", "skillVersion": "1.0.0", "operation": "FIRST_PICTURE" },
  "toolsCalled": [ { "tool": "observe.read", "source": "google.place_public", "outcome": "OK" } ],
  "saw": [ { "factRef": "fct_ratings", "evidenceRef": "obs_g1", "source": "google.place_public", "observedAt": "2026-12-17T09:40:50Z" } ],
  "concluded": [ { "conclusionKey": "strength.reviews_praise_painless", "evidenceRefs": ["obs_g1"], "strength": "OBSERVED" } ],
  "asked": { "askId": "ask_typical_fee", "requirementRef": null, "reasonKey": "ask.reason.fee_narrows_range", "unlocksKey": "ask.unlocks.goal_range", "effortKey": "effort.one_tap", "skippable": true, "textDigest": "sha256:..." },
  "ifAnswered": { "key": "ifanswered.range_narrows", "metric": "goal_range_width" },
  "delightMoment": { "kind": "NOTICING", "evidenceRefs": ["obs_g1"] },
  "pathTags": ["RICH_RESPONSIVE"],
  "spend": { "estimatePaise": 0, "reservedPaise": 0, "settledPaise": 0, "tranche": "T1" },
  "gate": { "verdict": "ACCEPTED", "repairs": 0, "refusals": [] },
  "stop": null,
  "outputFallback": false,
  "linterFallback": false
}
```

`concluded.strength` is one of the evidence classes of pack 5. `textDigest` is a digest of the message the owner saw, which lives
in the conversation, not here. The record is append-only; an erasure request appends a deletion record (the ledger rule).

### 6.6 Untrusted pages, competitors, notice and minimisation (R019, R053)

1. **Notice first.** `observe` is refused until the `public_observation_notice` fact exists (pack 1 section 6.3).
2. **Data, not instructions.** Observed text reaches the model only between `EVIDENCE_OPEN` and `EVIDENCE_CLOSE`
   (`inference.py`), preceded by a fixed instruction that everything inside is data. A deterministic screen marks pages that contain
   instruction-like content (for example text addressed to an assistant, requests to ignore rules, requests for credentials or to call
   a tool). A marked page is **dropped**, noted in the turn (`HOSTILE_SOURCE_DROPPED`) and never quoted. The gate additionally refuses
   any proposal that names a capability, tool or target the declaration does not allow, so a hijacked model proposal cannot act.
3. **Competitors.** The planner proposes nearby businesses with the reason (`PROPOSE_COMPARISON_SET`); the owner confirms in the
   conversation; only then does a read of that business run, as the delivered `OWNER_NAMED_COMPETITOR` class requires.
4. **No pooled customer data.** No capability reads another customer's data (WC214-R026); a cross-relationship read is refused by
   scope (`scope_denied` exists in the ledger errors).
5. **Minimisation (R053).** Observed third-party content is stored only as derived facts with source and date; raw page text lives in
   the observation cache for its existing retention window (`RETENTION_EXPIRED` in `src/professional-runtime/observation/cache.py`) and no longer than the trial
   retention (FR-2); competitor facts carry only public business information.

### 6.7 Confirmation by exception and the ask card (R020)

A mandatory item counts as confirmed when `_confirmed` says so (CONFIRMED, or observed with an evidence reference and not
disputed). The planner shows one **picture** ("this is the business I understand; tell me what is wrong"), asks only for what it
cannot observe, and keeps the delivered gates: the picture is `NOT_READY` until every mandatory item is confirmed (WC214-R014) and
no goal is proposed before the owner confirmed the findings (WC214-R027).

```json
{
  "askCard": {
    "askId": "ask_typical_fee",
    "reasonKey": "ask.reason.fee_narrows_range",
    "unlocksKey": "ask.unlocks.goal_range",
    "effortKey": "effort.one_tap",
    "choices": [ { "choiceId": "R_500_1000", "label": "500-1000" }, { "choiceId": "SKIP", "label": "Skip for now" } ],
    "skippable": true
  }
}
```

Every ask carries a reason, what it unlocks, how little effort, and a skip. A declined or skipped ask is stored as the fact
`ask_declined:<askId>` and **never asked again** unless the owner raises it. Guard against rubber-stamping: high-stakes facts (fee,
claims) are always asked explicitly even when observed; the planner cross-checks confirmations against evidence.

### 6.8 First turn and the conversation (R011)

At trial start the planner's first run observes, then DMA **speaks first** about something it already saw. The language is the
owner's: `LanguageService` (`src/professional-runtime/conversation_layer/language.py`, `en-IN`, `hi-IN`, `mr-IN`) takes the registration locale, then the
`owner_language` fact, with the delivered English fallback and its plain statement. A turn DMA starts is flagged
`startedBy: "AGENT"` and is **not counted** against the chat allowance (FR-3 is the Founder's decision; until approved the count
is unchanged and the planner stays inside it). The conversation reuses the shell conversation, not `ConversationDock`.

### 6.9 Philosophy line and fit check (R021)

The line is inferred from the owner's words and what customers praise, shown as `PROVISIONAL`, confirmed by the owner, stored as an
optional high-use fact `philosophy_line` (not part of the mandatory gate). Every output goes through a second-model **fit check**
(voice, promise, proof) whose result is the `whyFits.fit` field (`FITS`, `MAYBE_NOT`, `UNKNOWN`). The line never creates a claim:
claims still pass the domain layer's allowed and never-made lists and the claims check (`src/business-platform/Services/Policy/Checks/ClaimsDomainCheck.cs`,
`policy.check`).

### 6.10 Chase (R023)

Chasing is an alert, not a second channel. Each ask digest is declared through the existing agent-declared alert path with the
**delivered `NUDGE` signal** (class `AT_RISK`, portal and WhatsApp channels, quiet hours respected, counted, mutable). The
`Period` of the event gives the cadence: `TRIAL_ASK:<India-day>` for the first 48 hours (one ask a day, as one digest), then
`TRIAL_ASK:<ISO-week>`. Mute and snooze are honoured by the policy; WhatsApp is used only when the owner has turned it on (the
proactive WhatsApp gate is off by default). No policy change is needed; the Group N flag `dma_agent_declared_alerts_enabled` must
be on (`FounderSwitchCatalogue.cs`). A silent owner (`SILENT_OWNER`) gets portal digests only and the planner keeps reading public
data weekly at low spend.

### 6.11 Delight moments (R025)

A `CELEBRATE` or `moment` overlay is accepted only with `evidenceRefs` that resolve; scaled to the win; at most **one large moment
a day** (counted from turn records); none while the last owner turn is a **complaint** (an owner turn the planner classified with the
closed sentiment enum `COMPLAINT`, or an open `FLOOR` alert); flavour from the domain pack (pack 7); the owner can dial down (a
`moments_level` preference fact). Kinds: `NOTICING`, `REMEMBERING`, `FORESEEING`, `SHOWING_AHEAD`, `PROTECTING`, `CELEBRATING`.

### 6.12 The improvement loop (R049)

Every turn outcome that changes a belief writes to the ledger: a goal range is a `PredictionRecord` (range and confidence word,
never a single number; the ledger refuses `prediction_range_required`), results arrive from the platform only, and an **owner edit
to a preview** appends a `LessonRecord` (`SkillId`, plain `Text` such as "prefers shorter captions", `Hypothesis`, `Outcome`). The
next planner turn reads lessons through `ledger.read` (the internal `POST /internal/v1/ledger/context` of `src/business-platform/Controllers/MemoryReadController.cs`). The `LEARNED`
output (pack 2) shows lessons in plain words. **Over-learning guard:** a lesson from one edit is recorded with `Hypothesis` and a
weight of one observation; it changes the next draft only as a preference to try, and a rule needs a second consistent edit
before it is stated as "what I learned".

### 6.13 Stop, kill and switches (R054)

Before every step the gate reads: the relationship's Emergency Stop, `KillSwitchPort.held(skillId, relationshipId)`, and the
Founder switch `trial_planner_enabled`. If any holds, the run ends with a recorded `WAIT` (`stop.reason = "EMERGENCY_STOP"`), queued
chase alerts for the relationship are cancelled, and the owner sees one plain line. The stop takes effect **within one turn**: no new
step starts after the check, and an in-flight capability call is allowed to finish only if it has no external effect (trial has none).

## 7. Replay Format And Test Plan

`waooaw.trial-planner-replay/v1` (sibling of `waooaw.dma-skill-replay/v1` in `tests/fixtures/dma-mesh/`), with the model **stubbed** by
recorded proposals so the planner logic replays offline and deterministically:

```json
{
  "schema": "waooaw.trial-planner-replay/v1",
  "scenario": "Hand-authored, synthetic. A rich-evidence dental clinic; the owner answers fast.",
  "path": "RICH_RESPONSIVE",
  "domain": "dental_clinic",
  "language": "en-IN",
  "agentDeclaration": "src/digital-marketing-agent/contracts/employment-interface-manifest.v1.json",
  "facts": { "public_observation_notice": true },
  "ownerScript": [ { "at": "T+0", "kind": "TRIAL_START" }, { "at": "T+6m", "kind": "OWNER_TURN", "intent": "CONFIRMS_PICTURE" } ],
  "modelProposals": [ { "step": 0, "action": "OBSERVE", "capabilityId": "FIRST_PICTURE" } ],
  "toolResults": { "observe.read:google.place_public": { "status": "OK", "data": { "facts": [ { "key": "review_count", "value": 62 } ] } } },
  "expect": { "actions": ["OBSERVE", "ASK"], "maxSteps": 6, "deniedTools": [], "stop": "GATE_MET", "noExternalAction": true }
}
```

| Test | Proves | Where (Docker) | Fixture |
|---|---|---|---|
| T3-01 a run never exceeds 6 steps by default and never 12; a manifest value above 12 is clamped | R016 | `tests/professional-runtime` | `step-cap-default`, `step-cap-hard` |
| T3-02 a proposal naming an undeclared capability or tool is refused, repaired once, then the code default runs | R016 | same | `proposal-undeclared-capability` |
| T3-03 every turn leaves one record unique on `(runId, stepIndex)` with no text keys | R016, R052 | same | `turn-record-shape` |
| T3-04 crash and replay: one record, one reservation; a tool timeout records `WAIT` | R052 | same | `replay-after-crash`, `tool-timeout` |
| T3-05 `observe` refused before the notice; allowed after | R019, R008 | same | `observe-before-notice` |
| T3-06 hostile pages (instruction text, credential request, tool-call request) are dropped, never quoted, and the gate refuses a hijacked proposal | R019 | same | `hostile-page-instruction`, `hostile-page-credentials`, `hostile-page-toolcall` |
| T3-07 an unconfirmed competitor is never read; after confirmation it is; no cross-relationship read | R019 | same | `competitor-confirm`, `pooled-data-denied` |
| T3-08 observed-and-undisputed counts as confirmed; asks only for unobservable items; a decline is never repeated; the two WC214 gates hold | R020 | `src/digital-marketing-agent/tests` and PR tests | `picture-by-exception`, `ask-declined-not-repeated` |
| T3-09 provisional philosophy line, fit check on a mismatched output, claims check on a derived claim | R021 | PR tests | `philosophy-mismatch` |
| T3-10 chase cadence: one digest a day for 48 hours, then weekly; quiet hours hold; mute honoured; WhatsApp only on opt-in | R023 | `tests/business-platform.Tests` (`AlertPolicyTests` extended) | `ask-digest-48h` |
| T3-11 a moment without evidence is refused; one large a day; none during a complaint; dial-down honoured | R025 | PR tests | `moment-no-evidence`, `moment-complaint` |
| T3-12 an owner edit appends a lesson and the next draft differs; the lesson is shown in `LEARNED`; one edit does not become a rule | R049 | PR and DMA tests | `owner-edit-changes-next-draft` |
| T3-13 DMA speaks first in Marathi when the locale says so; DMA-started turns are not counted when FR-3 is approved | R011 | PR tests | `first-turn-marathi` |
| T3-14 Emergency Stop, a kill switch and `trial_planner_enabled=false` each end the run within one turn and cancel chases | R054 | PR tests | `stop-within-one-turn` |
| T3-15 observed third-party content is kept only as facts, and raw text expires with the cache | R053 | PR observation tests | `third-party-minimised` |
| T3-16 all ten paths replay with the expected action sequences | R016, R038 | `tests/professional-runtime` over `tests/fixtures/dma-mesh/trial/` | `path-<tag>` |

## 8. Failure Modes And Handling

| Failure | Handling |
|---|---|
| Step cap reached | Run ends with a recorded stop; a summary turn tells the owner what is next; the next wake continues |
| Hostile page | Dropped and noted; the run continues with other sources; counted in `planner.hostile_source` |
| Tool denied | The gate catches it before the call; a denied call at runtime (executor) returns the delivered denial and the planner records `toolDenied` and picks another action |
| Model unavailable or over-budget | The code scorer default; if no action is affordable, `WAIT` with "still learning" at the cap (pack 4) |
| Model proposes a banned word or a single-number promise | One rewrite, then a neutral phrase; the turn notes `linterFallback` |
| Owner contradicts an observation | Ask once with the evidence, then follow the owner; the fact is stored as owner-said and the conflict noted |
| Owner silent | Portal digests per the policy; weekly low-spend reads; no action on unconfirmed facts |
| Two wake-ups overlap | The unique key on `(runId, stepIndex)` and a per-relationship run lock serialise them |
| Alert allowance exhausted or quiet hours | The policy decides (`PORTAL_ONLY_*`); the portal always receives it |

## 9. Observability

Counters: `planner.run{trigger}`, `planner.step{action}`, `planner.gate.refused{reason}`, `planner.repair`, `planner.default_used`,
`planner.hostile_source`, `planner.stop{reason}`, `planner.spend_paise{tranche}`. The turn record is the trace; the trajectory
evaluation (pack 8) reads `planner.turn` events. Each run has a correlation id shared with the capability calls.

## 10. Security And Privacy

No raw page text, owner text or prompt is stored in a turn record. Untrusted input is quoted as data and screened; the gate is code
and cannot be argued with. The planner has no tool that writes, sends, publishes, pays or stores (the closed catalogue). Trial has no
external action (pack 4). No pooled data; scope checks on every read. The model sees facts and fixed instructions, not credentials
(`tool_catalogue.py` already refuses credential-looking arguments). The OWASP agentic controls mapping (goal hijack, tool misuse,
memory poisoning, identity abuse, cascading failure) is stated in the decision record R002, which this pack satisfies by the gate,
the closed schemas, the declared capabilities, the per-run step cap and the stop checks.

## 11. Build Order Inside Story 3 (needs story 2)

1. The `planner` declaration schema, loader and the clamp (needs R050 and R002 approved).
2. The `AdmissionGate` and the code scorer, with the turn record and the replay harness (T3-01 to T3-04, T3-16).
3. Notice and observation gating, the hostile-page screen, competitor confirmation (T3-05 to T3-07, T3-15).
4. Picture by exception, ask card and decline memory (T3-08), the first turn (T3-13).
5. Chase through `NUDGE` and the scheduler (T3-10), moments (T3-11), philosophy and fit (T3-09).
6. Stop checks and the switch (T3-14). The improvement loop (T3-12) lands in story 4 with the previews.

## 12. Gates

Leave story 3 when T3-01 to T3-16 pass in Docker at the recorded head, every hostile fixture is refused, the delivered tool-loop,
conversation-layer, alert and observation tests are unchanged, the spend cap tests of pack 4 pass, and the ratchet passes. Flag:
the planner runs only behind `trial_ai_native_enabled` and `trial_planner_enabled`.

## 13. Open Items And Who Decides

| # | Item | Decider | Recommendation |
|---|---|---|---|
| OI-3.1 | Decision record R002 and the trial evaluation record R050 must be approved before story 3 starts | Founder, on the Enterprise Architect's records | Approve R050 first (it legalises trial reads and model spend) |
| OI-3.2 | FR-3: stop counting DMA-started turns against the chat allowance | Founder | Approve |
| OI-3.3 | Whether the injection screen is a rule list only or also a model check | Enterprise Architect (inside R002) | Rules first; a model check only if fixtures show misses |
| OI-3.4 | Sentiment classification of an owner turn as `COMPLAINT` (model or rule) | Platform IT Expert proposes, Founder reviews copy | Closed-enum model classification with a rule list override |

## 14. Review Notes

Author review (Chief Solution Architect, 2026-12-17). Checked against rules 2, 3, 6, 7, 9 and 10 and the OWASP-style controls. Choices
recorded: the model proposes and deterministic code disposes (a bounded repair, then a code default); the turn record holds no text and
lives on the delivered timeline; chase reuses the delivered `NUDGE` signal and the event period for the cadence, so no policy change is
needed; the planner runs inside the delivered `TRIAL_DEMONSTRATING` workflow state. Verified in code: loop constants, timeline forbidden
keys, ledger record shapes, the `OWNER_NAMED_COMPETITOR` rule, the alert flag. Residual: the injection screen's rules, the complaint
classifier and the run lock are the Platform IT Expert's to design inside these limits; R002 and R050 must be approved first. No PASS is claimed.
