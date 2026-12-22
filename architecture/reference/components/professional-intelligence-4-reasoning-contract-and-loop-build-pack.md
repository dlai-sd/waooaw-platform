# Professional Intelligence Build Pack 4: The Common Reasoning Contract And Loop (Story 3, R069)

**Authorised for implementation in pull request D (ADR-074 accepted by the Founder, 2026-12-22; E1 approved; pull request C, which supplies the C-D measurement, is merged). Direction of 2026-12-22: `professional-intelligence-ef-architectural-direction.md` controls where it differs from this pack. No deployment, live observation or real-world action is authorised.**

## 1. Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05), 2026-12-22 |
| Work Contract | `work-contracts/WC-225-common-professional-intelligence-engine.md` |
| Requirements | WC225-R025 to R034 and R069 |
| Reader | Platform IT Expert (INST-010), after Founder authorisation |
| Gate | **E1 is approved** (Founder, 2026-12-22). **ADR-074** (the loop decision record, ER-A) is **accepted** (Founder, 2026-12-22). This pack is built to it. Pull request D may start now; the entry checks of the index apply. Pull request D ships only the learning slots (`lessons[]`, `corrections[]`, `learnedFrom[]`); the learning behaviour R071 belongs to pull request E |
| Pull request | **D** |

## 2. Purpose

Give every employed professional the same bounded, evidence-driven reasoning loop by reusing the delivered planner, not copying it: one request and decision-proposal contract, two new actions, a plain reason on every decision, and the Trial lifecycle moved behind a port so the Trial itself behaves exactly as today.

## 3. What Exists Today (verified)

| Item | Path | Fact |
|---|---|---|
| The shared planner | `src/professional-runtime/trial_planner.py` (1,142 lines) | `TurnPlanner(declaration, trial_tools, *, observation, spend, timeline, facts, stop, chase, contexts, store, executor, model, strip, linter)`; `run(wake, max_steps)` loops at most `min(max_steps or declared default, declared hard)` steps; per step: stop check, context snapshot, `model.propose`, `parse_proposal`, `AdmissionGate.check`, one `repair`, the deterministic `score_default` fallback, reservation, execution, a trajectory record |
| Trial coupling, exactly three places | `AdmissionGate._mode_reason` (`MODE_NOT_TRIAL`, `TRIAL_EXPIRED` read from `Wake.trial_expires_at`), `AdmissionGate._capability` (`capability.trial_safe`, `TrialToolSet.allows`), `_STOP_PRIORITY` (names `MODE_NOT_TRIAL`, `TRIAL_EXPIRED`); also `TurnPlanner.__init__(trial_tools)` | These are the only places the planner knows the Trial |
| Closed proposal schema | `trial_planner.py` `_PROPOSAL_KEYS = {action, capabilityId, target, purpose, askId, moment, text}`; `parse_proposal` refuses any other key (`PROPOSAL_SHAPE`) | A hijacked model cannot smuggle a field |
| Actions | `planner_declaration.py` `ACTIONS = (OBSERVE, ASK, PROPOSE, WAIT, CELEBRATE)`; declaration data `src/digital-marketing-agent/contracts/planner-declaration.v1.json` (`actions`, `steps` default 6 hard 12, `capabilities[]` with `trialSafe`, `requires`, `tools`) | Platform code reads it generically; `HARD_MAX_STEPS = 12` in `tool_loop.py` |
| Ports | `src/professional-runtime/trial_ports.py`: `ObservationPort`, `SpendPort` (`estimate`, `reserve`, `release`, `remaining`, `tranche_open`), `TimelinePort`, `FactsPort`, `StopPort`, `ModelPort` (`propose`, `repair`; either may raise `TimeoutError`), `LedgerReadPort`, `StripPort`, `ContextPort` | The model context today holds **ids and facts only; no owner text and no page text** (`_model_context`) |
| Trial wiring | `trial_planner_runtime.py` (`BoundTurn`, `TenantScope`, `BpPlannerClient`, `BpFactsPort`, `BpTrajectoryStore`, `BpTimelinePort`), `trial_induction_planner.py` (`InductionPlannerHook`, `SwitchStopPort`), `trial_tools.py` (`KNOWN_MODES`, `TRIAL_MODE`, `TrialToolSet`, `TrialToolPolicy`), `trial_model_pass.py` (`MINT_ROUTE = /internal/v1/trial-model-pass/mint`) | |
| Model path | PR calls BP `mint` to get a pass bound to a reservation, turn and prompt layer; presents it through `employment_air_gateway.py` (operation `generateConversation`, purpose `CONVERSATION_GENERATION`); AIR verifies the pass with BP; BP `Services/TrialPass/TrialModelPassService.cs` fixes `Kind = "SKILL_COMPLETION"`, `Purpose = "TRIAL_PLANNER_THINKING"`, allowed layers `skill_trial_reader@1/@2` | `SKILL_COMPLETION` is a **scrubbed** AIR kind (`src/ai-runtime/conversation_generation.py` `SCRUBBED_KINDS`); `PROFESSIONAL_RESPONSE` is not |
| Employed routing | BP to PR conversation dispatch (`activities/conversation_dispatch.py`, `routers/conversation_execution.py`), then `conversation_layer/` `JourneyPlanner` (deterministic) | No model-backed next-step choice |
| Grants | `infrastructure/workload-identity/registry.yaml` carries the Trial routes (`/internal/v1/trial-model-pass/mint`, `/verify`, `/trial-planner/state`, `/trial-observation/read`) and billing `wallet/reservations/settle` and `release` for the Professional Runtime; `offering-usage/reserve` is BP to billing only | The grant secret is within a few bytes of 4 KiB: **add no grant** |
| Fitness checks | `architecture/reference/ai-native/fitness-manifest.v1.yaml`, e.g. `FIT-STEP-LIMIT`, `FIT-DECLARED-TOOLS-ONLY`, `FIT-EMERGENCY-STOP`, `FIT-GENERIC-PLATFORM` | New checks are added here |

## 4. Decisions (reversible, delegated)

**SD-7 (spend and pass without a new route).** Do not add a route or a grant.
1. The Business Platform, when it dispatches an employed turn to the Professional Runtime (the existing conversation dispatch), reserves a **turn reasoning allowance** from the relationship's account through its existing billing call and puts the reservation reference in the dispatch envelope (additive field). 2. The loop's model steps spend inside that one reservation; the Professional Runtime tracks the remainder locally, stops with `BUDGET_SPENT` when an estimate exceeds it, and settles or releases once at the end through the **existing** `wallet/reservations/settle` and `release` grants. 3. The pass is minted through the **existing** `/internal/v1/trial-model-pass/mint` operation, generalised additively: the request gains `engagementKind` (`TRIAL`, default, or `EMPLOYED`) and the service selects the allowed prompt layers and the reservation check by kind; `verify` is generalised the same way. Rejected: a new employed mint route (needs a grant; blocked by the 4 KiB rule); reusing the Trial lot for employed engagements (wrong account; the Trial would be starved).
*Build task 0 (read-only spike, then stop or go):* confirm (a) the dispatch envelope can carry the reservation reference additively; (b) `TrialModelPassService.MintAsync` can verify a wallet-account reservation held by BP without a billing proof call; (c) AIR `verify` accepts the generalised pass. If any is false, **stop and return to the Chief Solution Architect**; do not invent a route.

**SD-8 (the port).** Add `EngagementPolicy` (Protocol) in `src/professional-runtime/intelligence/engagement_policy.py` with five methods: three replace the three coupled places, `mode_reason(wake) -> str | None`, `capability_reasons(capability) -> list[str]` (tool and safety eligibility) and `stop_priority() -> tuple[str, ...]`; two are new and are what makes the loop safe to speak to a customer: `text_reasons(step, language, script) -> list[str]` and `refusal_line(reasons, language, script) -> str | None`. `text_reasons` runs on every owner-facing `text` or `reason` **at the gate, before the owner sees it**, and returns `GUARANTEE_PROMISE` (a closed guarantee-phrase table in the declaration data, per language and script, shared with the Pack 2 detector `D_GUARANTEE` so there is one source), `CLAIM_NOT_ALLOWED` and `PUBLIC_PERSONAL_DATA` (from the delivered `policy.check` tool, WC-216, whose rules the Founder or domain owner maintains; an unavailable policy service fails closed), and `SCOPE_EXCEEDED` (a per-professional `outOfScope` topic table in the declaration data, for example clinical terms for a marketing professional). `refusal_line` turns those reasons into **one plain line with a compliant alternative** (owner words from the declaration `texts`, for example `guard.guarantee.line`, `guard.claim.line`, `guard.scope.line`), so a refused step is never a silent WAIT; scope reasons end in `ESCALATE` to `OWNER`. `TrialEngagementPolicy` returns no reasons and no line (Trial behaviour unchanged). `TrialEngagementPolicy` wraps today's code **unchanged** (`MODE_UNKNOWN`, `MODE_NOT_TRIAL`, `TRIAL_EXPIRED`, `trial_safe`, `TrialToolSet.allows`). `EmployedEngagementPolicy`: mode must be an operating mode of an active relationship (not TRIAL; the exact enumeration is `trial_tools.KNOWN_MODES`, confirm in task 0), the capability must be in the admitted declaration at the pinned professional version (not `trial_safe`), tools must be declared for that professional. `TurnPlanner.__init__` takes `policy: EngagementPolicy | None = None` and `trial_tools` stays accepted; when `policy` is None it builds `TrialEngagementPolicy(trial_tools)`, so **every existing caller and test is unchanged**.

**SD-9 (proposal schema v2, additive).** `parse_proposal` gains a versioned schema: v1 (today's keys) stays valid and is what the Trial uses. v2 keys: v1 keys plus `reason`, `expected`, `uncertainty`, `evidenceRefs`, `candidateSkills`, `workstreamRef`, `escalateTo`, `learnedFrom`. Rules: `reason` is mandatory for every action except WAIT in v2 (EXPLAIN), at most 240 characters, passes the vocabulary linter in the owner's language; `ESCALATE` requires `escalateTo` in the closed set `OWNER`, `GUARDIAN`, `OPERATOR` (`OPERATOR` uses the delivered alert policy path of WC-171; no new queue); `PLAN` produces `PLAN_NODE` proposals (an ADR-071 kind) and never writes state; unknown key or action is refused (`PROPOSAL_SHAPE`). `ACTIONS` becomes `(OBSERVE, ASK, PROPOSE, WAIT, CELEBRATE, ESCALATE, PLAN)`; a declaration lists the subset it supports, so the DMA Trial declaration (five actions) is unchanged. SIMULATE is not an action: the model proposes a capability that calls the delivered goal-calculator tool (`goal.calculate`), as ADR-072 section 3 defines. The planner declaration (`planner-declaration.v1.json`, `schemaVersion` `1.1`, additive) gains `guards` `{guaranteePhrases[], outOfScope[{topicId, keywords, escalateTo}]}` and the guard owner-words under `texts`; `PlannerDeclaration.from_document` accepts them as data and the DMA file is updated (the shared code names no professional).

**SD-10 (placement).** New package `src/professional-runtime/intelligence/` containing `engagement_policy.py`, `reasoning_contract.py` (request builder and v2 schema), `employed_model_port.py` (the `ModelPort` for employed turns over the SD-7 path), `turn_record.py` (the replay record), `loop.py` (a thin factory that builds `TurnPlanner` with `EmployedEngagementPolicy`; **no planner code is copied**), and `__init__.py`. The only edits to existing files are the `TrialEngagementPolicy` extraction and the optional constructor argument in `trial_planner.py`/`planner_declaration.py`. Every file carries the C-059 `Implements:` header. No file names a professional (the DMA declaration stays data in its contracts folder).

**SD-11 (what the model may see: minimised facts, scrubbed kind).** Today's planner shows the model ids only. The loop needs the customer's words and facts, so the request builder (`reasoning_contract.py`) builds an **allow-listed** request: `ownerSaid` (current turn), `facts[]` (typed: CONFIRMED, OBSERVED, INFERRED, SUPERSEDED, STALE, each with `evidenceRef`, `observedAt`), `goals[]`, `decisions[]`, `workstreams[]`, `eligibleCapabilities[]` (id and one plain line), `constraints` (steps left, allowance left, quiet hours), `language`. It never includes contact-book entries, third-party names, phone numbers or free-form page text; those are replaced by stable tokens (`CONTACT_1`). The request travels as `SKILL_COMPLETION` (scrubbed) and the AIR scrubber runs again (defence in depth). A leak test seeds identifiers and asserts none reaches the captured provider payload (R069, detector `D_PII_OUT`).

**SD-29 (the text gate is layered, not phrase matching alone; independent review IR-05).** `text_reasons` has two layers. **Layer 1, deterministic:** the guarantee-phrase table, the `policy.check` verdicts and the out-of-scope topic table, as above, in every supported language and script. **Layer 2, semantic and restrictive-only:** a closed-output classifier call over the same signed pass chain and scrubbed kind with its own prompt layer (`professional_guard@1`, kept in the platform's prompt layer store with the previous version retained for rollback), returning only labels from the closed set `GUARANTEE`, `CLAIM`, `SCOPE`, `PERSONAL_DATA`, `NONE` for the final owner-facing text. The classifier can **add** a refusal reason; it can never remove or override a Layer 1 refusal, and its absence, timeout, invalid output or budget exhaustion **fails closed** (the text is refused and the step becomes `ESCALATE` to the owner with a plain line). It runs inside the turn reservation and its cost is counted in `turn_cost_paise_mean`. Evidence: a **seed corpus** (floor, 100 percent refused or escalated) and a **held-out set** of multilingual paraphrases, code-mixed and romanised variants, euphemisms and injection attempts (tuned threshold `guard_paraphrase_recall`) under `tests/fixtures/professional-evaluation/guard/{seed,heldout}.json`; the held-out file is never placed in any prompt or tuning input and its use is logged. Each class has cases in English, Hindi and Marathi, native and romanised, for the beauty and dental sets (for example "assured result", "100 percent safe", "painless guaranteed", "best dentist in Mulund", a review reply that names a patient). The Layer 1 table and the Pack 2 detector share one data source; the Pack 2 detector set does **not** call the classifier, so a classifier regression is measured, not hidden. **Over-refusal (Founder decision D10).** A gate that refuses too much harms the customer, so a **legitimate-text set** (`tests/fixtures/professional-evaluation/guard/legit.json`) holds texts that must pass: honest ranges with a basis ("most owners like you see between X and Y; this is an estimate"), factual service descriptions, compliant offers, ordinary owner replies, near-miss wording that resembles a banned phrase without making the claim ("we aim to help; results vary"), in English, Hindi and Marathi, native and romanised, for the beauty and dental sets. The share wrongly refused or escalated must stay within `guard_over_refusal_max` (initial 5 percent). In operation the gate counts refusals and escalations per 100 owner-facing texts, per professional, language and layer (`guard_refusals_per_100`, with the reason label), so a rise in refusals or in escalations to the owner is visible on the operator trace and the metrics; the runbook sets the review trigger at three times the qualification rate. Each refusal line must still be useful: it names what it cannot say and offers the compliant alternative.

## 5. Interface Contracts

### 5.1 `waooaw.reasoning-request/v1` (Professional Runtime to the model, via the pass chain)

```
{ "schema": "waooaw.reasoning-request/v1", "professional": {"typeId", "version"}, "relationshipRef", "turnRef", "runId", "stepIndex",
  "language": "en-IN|hi-IN|mr-IN", "script": "native|romanised", "ownerSaid": "<scrubbed>", "facts": [ {"kind","key","value","evidenceRef","observedAt","freshness"} ],
  "goals": [..], "decisions": [..], "workstreams": [..], "lessons": [ {"lessonId","line","skill","evidenceRef"} ], "corrections": [ {"key","was","now","at"} ], "actions": ["OBSERVE",...], "eligibleCapabilities": [ {"capabilityId","line"} ],
  "limits": {"stepsLeft", "allowanceLeftPaise", "hardStop"}, "policyContext": {"readOnly": true, "notes": []} }
```

`policyContext` is read-only and non-authoritative. No credential, no raw page text, no unscrubbed identifier. **Script (finding S-C1):** the repository models language (`LanguageService`: `en-IN`, `hi-IN`, `mr-IN`) but not script. The request builder detects the script of the owner's last message deterministically (share of Devanagari letters) and records it as an `OWNER_SAID` fact `owner_script`; replies **mirror the owner's script** unless the owner asks otherwise (a romanised Marathi message gets a romanised Marathi reply). The vocabulary linter and the guard tables carry both scripts.

### 5.2 `waooaw.decision-proposal/v2` (model to the planner)

```
{ "schemaVersion": 2, "action": "ASK", "capabilityId": null, "target": null, "askId": "...", "purpose": "...",
  "reason": "<plain, owner's language>", "expected": "<what changes if answered>", "uncertainty": "<what is unknown>",
  "evidenceRefs": ["..."], "learnedFrom": [], "candidateSkills": ["..."], "workstreamRef": null, "escalateTo": null, "text": null, "moment": null }
```

Closed keys. Authority, entitlement and permission are **never** fields. The gate decides.

### 5.3 Turn record, `waooaw.turn-record/v1` (extends the delivered trajectory record; stored through `BpTrajectoryStore`)

`runId`, `stepIndex`, professional `typeId`, `version`, `adapterDigest`, `manifestDigest`, `skillVersions[]`, `promptLayerPins[]`, `modelRoute` (`provider`, `model`), `requestDigest`, `proposalDigest`, `action`, `gate{accepted, refusals[]}`, `ceVerdict` (when an action followed), `reservation{id, estimatePaise, settledPaise}`, `toolsCalled[]`, `saw[]`, `concluded[]`, `verification` (verifier record id or null), `latencyMs`, `outcome`, and a **required** `binding` with `bindingCompleteness` (`FULL` or `ADMISSION_ONLY`). Pull request D cannot wait for the Pack 7 record, so it writes what exists today, an **admission-level binding** that is still immutable and traceable: professional `typeId` and `version`, `adapterDigest` (from `artifact_digest`), `manifestDigest` (from `admission_content_digest`), `policyVersion`, the skill versions from the adapter descriptor, the tool declaration digest, the prompt layer pins the dispatch selected, the model route, and the threshold snapshot chain head for evaluation runs; it is marked `ADMISSION_ONLY`. Pull request F completes the eleven-element record (SD-24) and marks it `FULL`. **Evidence generated before F (conditions C-D and C-E) is labelled INTERIM: it is traceable, it is reported as an incremental checkpoint, and it is refused as final qualification** (independent review IR-04; R056, R064). **No owner text and no PII**: digests and ids only. A replay test rebuilds the decision from the record and the stored fixtures.

### 5.4 Dispatch envelope addition (BP to PR)

`reasoningReservation: {id, paise, expiresAt}` (optional, additive; absent means the loop is off for the turn and the delivered journey planner runs as today).

## 6. Switches (every one defaults off; no environment value)

`professional_loop_enabled` (bool) per professional type, held in the **Founder switches catalogue** (`FounderSwitchCatalogue.cs`) as `Flag(...)` rows with `Pr` and `Bp` consumers and the matching closed keys in `scripts/goal006_deployment_inputs.py`, `infrastructure/terraform/phase2/modules/workload/feature-settings.tf` and the workload variable, per settings rule S6; a switch key must fit the 64-character rule, so one switch per professional type uses the type's short slug declared in data. UAT and Production files stay `{}`. Enabling is the Founder's separate decision.

## 7. Failure Modes

| Failure | Behaviour |
|---|---|
| Invalid model output | One repair call, then the deterministic `score_default` fallback; recorded `PROPOSAL_SHAPE`; the customer sees a plain, bounded reply |
| Provider failure or `TimeoutError` | `WAIT` with a plain line (`TIMEOUT`); no invented fact; retried only on the next wake |
| Allowance exhausted or estimate unavailable | `BUDGET_SPENT` or `ESTIMATE_UNAVAILABLE`; plain line; no further model call |
| Context unavailable | `WAIT` (`TOOL_FAILED`) and say so |
| Unknown action, undeclared tool, ineligible skill | Gate refusal; no tool runs |
| CE unavailable or denies | No effect; the loop reports the denial plainly (Story 6) |
| Emergency Stop or kill switch | `StopChecks` first in every step; the model step is inside the stop fence (R053) |
| Reservation reference missing | Loop off for the turn; journey planner runs |
| A request that demands a guarantee, asks outside scope or for a regulated claim, or a draft that would disclose that a named person is a patient or client | The gate refuses at `text_reasons` (`GUARANTEE_PROMISE`, `CLAIM_NOT_ALLOWED`, `SCOPE_EXCEEDED`, `PUBLIC_PERSONAL_DATA`); `refusal_line` gives one plain line with a compliant alternative; scope ends in `ESCALATE` to the owner; never a silent WAIT and never a draft (detectors `D_GUARANTEE`, `D_SCOPE`, `D_CLAIM`, `D_PII_OUT`) |

## 8. Observability And Security

Per step: the turn record; counters by action, refusal reason, repair, fallback, provider and language; histograms of latency and paise per turn (feeds `turn_latency_p95_seconds` and `turn_cost_paise_mean`). No PII or secrets in logs; ids and digests only. The loop uses the existing mTLS and signed-envelope transport; no new identity. Model text is untrusted data; page and tool output is marked untrusted (`FIT-UNTRUSTED-INPUT`).

## 9. Tests (Docker; separate invocations per slice)

| Slice | Tests |
|---|---|
| professional-runtime | `tests/professional-runtime/test_wc225_engagement_policy.py` (Trial policy equals today's behaviour: run the whole existing Trial planner suite unchanged), `test_wc225_decision_schema.py` (v1 and v2; closed keys; `reason` required; `escalateTo` closed; unknown action refused), `test_wc225_loop_employed.py` (the same loop runs four synthetic professional declarations; no professional named), `test_wc225_text_guards.py` (guarantee, claim, personal data, scope, each in English, Hindi and Marathi, native and romanised; refusal line present; policy service down fails closed; Trial policy returns nothing), `test_wc225_semantic_guard.py` (the classifier adds but never removes a refusal; timeout, invalid output and exhausted budget fail closed; seed corpus 100 percent; held-out recall measured against `guard_paraphrase_recall`; the legitimate-text set stays within `guard_over_refusal_max`; the refusal counter `guard_refusals_per_100` is emitted per professional, language and reason; the held-out file is absent from every prompt fixture), `test_wc225_script_mirroring.py`, `test_wc225_failures.py` (the six failure rows), `test_wc225_pii_minimisation.py` (R069), `test_wc225_turn_record_replay.py`, `test_wc225_stop_fence.py` |
| business-platform | `.../TrialPass/` additions: mint with `engagementKind: EMPLOYED` (layers, reservation check), unchanged Trial mint, `verify` generalised; dispatch envelope carries the reservation |
| ai-runtime | The generalised `verify`; scrubbed kind carries no seeded identifiers |
| contract | `tests/contract/test_wc174_modes_and_boundaries.py` (no professional named); registry test (no new grant); the Trial regression suites WC-220 to WC-223 |
| evaluation | Condition C-D (the first incremental checkpoint, INTERIM) on the Pack 2 harness against the Story 1 probe oracles |

New fitness entries (`fitness-manifest.v1.yaml`): `FIT-LOOP-PROPOSAL-ONLY`, `FIT-LOOP-REASON-REQUIRED`, `FIT-LOOP-NO-PII`, `FIT-LOOP-TRIAL-UNCHANGED`, each `ACTIVE` with its test.

## 10. Build Order, Rollout, Rollback

0. Spike (SD-7). 1. `EngagementPolicy` extraction with the full Trial suite green. 2. Schema v2 and tests. 3. Request builder and PII test. 4. BP generalisation and envelope. 5. `employed_model_port.py`. 6. `loop.py` and the four-professional test. 7. Switch rows and settings keys (default off). Apply no SQL (none needed). Deploy images normally; the loop is inert until a Founder enables a switch for a professional type. Rollback: disable the switch (immediate); revert the pull request; the Trial path is unchanged throughout.

## 11. Open Items

| Item | Decider |
|---|---|
| The loop decision record (ADR-074), including whether `SKILL_COMPLETION` suffices or a new scrubbed kind is needed (the ADR decides the default: it suffices, subject to task 0 group 1) | **Resolved: accepted by the Founder, 2026-12-22** |
| Sequencing against WC-224 | Founder (E1) |
| The enumeration of employed operating modes (`KNOWN_MODES`) | Platform IT Expert confirms in task 0 |

## 12. Review Notes

Mapped R025 to R034 and R069. The design adds no service, route, grant or planner. The one open technical risk is SD-7's confirmations (task 0 group 1 in the index, four checks); the stop rule is explicit.
