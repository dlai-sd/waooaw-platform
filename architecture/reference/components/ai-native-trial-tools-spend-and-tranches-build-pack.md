# AI-Native Trial Build Pack 4: Trial Tool Set, Spend Cap And Tranches

**DRAFT FOR FOUNDER APPROVAL - NOT APPROVED.** Documentation only. No implementation is authorized.

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-17 |
| Work Contract | `work-contracts/WC-220-ai-native-trial.md` (story 0, requirement WC220-R004) |
| Reader | Platform IT Expert (INST-010), after Founder approval and the trial evaluation decision record (R050) |
| Index | [ai-native-trial-implementation-start-here.md](ai-native-trial-implementation-start-here.md) |
| Stories served | 2 (trial-safe tools and no external action), 3 (cap, tranches, spend record) |

## 2. Purpose

Specify which tools the agent may use in a trial, how every other tool is denied, how a **200-rupee ceiling per trial** is enforced
(the Founder's decision D2), how spend is released in **tranches that follow engagement**, what happens **at the cap**, and how each
trial's spend becomes an **acquisition cost** record. Two findings shape this pack and both change the contract's wording
(WC220-R017, R018):

1. **The delivered trial denial is not on the delivered DMA tool path.** `trial_safe_tools` and `_check_trial_capability` live in the
   legacy `src/professional-runtime/session_executor.py` (and `skill_resolver.py`), which no production module imports (only tests do).
   The path DMA actually uses is `ToolLoopOrchestrator` in `src/professional-runtime/tool_loop.py`, which checks the emergency stop,
   the kill switch, the step limit, the deadline, declared tools and credential-looking arguments, but **has no notion of a trial**.
   The denial must therefore be built into the new path; the legacy executor is the precedent for its error semantics only.
2. **The credit guard holds nothing.** `src/billing-engine/meter/credit_guard.py` produces an *estimate* and a decision; it
   explicitly "holds nothing". A rupee ceiling is enforced by **wallet reservations against a bounded lot**, with the credit guard as
   the pre-flight check. The platform already has the mechanism: a per-relationship `TRIAL` wallet account credited from an
   effective **GRANT** (`PlatformAccounts.credit_trial_grant` in `src/billing-engine/wallet/platform_accounts.py`).

## 3. Requirements Traced

| ID | Satisfied in |
|---|---|
| WC220-R015 (no external action in trial; connection offered, never required, read-only) | 6.3, 6.4 |
| WC220-R017 (declared trial-safe tools; every other tool denied) | 6.1, 6.2 |
| WC220-R018 (200-rupee cap by the credit guard, tranches, at-cap behaviour, spend record) | 6.5 to 6.9 |
| WC220-R048 (the daily ceiling uses the same spend record) | 6.8 |

## 4. What Exists Today (verified 2026-12-17)

| Item | Where | Behaviour that matters |
|---|---|---|
| Closed tool catalogue | `src/professional-runtime/tool_catalogue.py`: `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `media.estimate`, `media.render`, `policy.check`, `credit.estimate`, `contact.read`; cost classes `none`, `read`, `model_local`, `model_mid`, `model_frontier`, `media_*` | The set to classify |
| Delivered DMA tool path | `src/professional-runtime/tool_loop.py` `ToolLoopOrchestrator._loop` | Emergency stop (`gateway.is_stopped`), kill switch, `limit = min(max_steps, maxSteps, HARD_MAX_STEPS)`, deadline, `declared = tools_for(skill, version, operation)`, credential check; fails with `ADAPTER_TOOL_NOT_DECLARED` etc. |
| Declarations | `src/digital-marketing-agent/contracts/tool-declarations.v1.json` (schema 3, manifest 5; 130 operations, 41 skills): `contact.read` in 11 operations, `media.estimate` or `media.render` in 10 | What trial must exclude |
| Legacy trial denial | `session_executor.py` `_check_trial_capability` (`TrialCapabilityDeniedError`, `TrialExpiredError`, `TrialEntitlementUnavailableError`); `skill_resolver.py` reads `trial_safe_tools` from a skill definition and intersects it with `tools`; no skill definition declares it, only tests (`tests/professional-runtime/test_skill_runtime.py`) | Error semantics and the fail-closed rule (expiry unknown means denied) |
| Trial demonstration rule | `src/professional-runtime/evaluation_workflow.py` `TrialDemonstrationService`: capabilities must be local, free, approved or synthetic and non-mutating (`paid` or `external_mutation` is refused); `AnswerTag` values `CUSTOMER_CONFIRMED_FACT`, `PUBLIC_EVIDENCE`, `INFERENCE`, `RECOMMENDATION` | **Conflicts with paid model calls in trial**: it must be amended by R050 |
| ADR-059 C | `adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md` section C: the Trial advisory mandate (C.4); "a skill with a tool is never derived" (C.2); the PR trial path "deterministic with no model and no paid call" and the billing grant "free local classification only" (C.5); the customer must still accept "every skill with a tool or effect" (C.6) | **Conflicts with a planner that reads and calls a model in trial**: R050 |
| Trial mode on generation | `src/ai-runtime/conversation_generation.py` (mandate `relationshipLifecycle` of `TRIAL_ACTIVE` or `ACTIVE`; `engagementMode` `TRIAL` or `LIVE`; a reserve port) | The inference chain already recognises a trial engagement |
| Credit guard and ladder | `src/billing-engine/meter/credit_guard.py` (estimate, decision `PROCEED`, `NEEDS_OWNER_YES`, `DENY`; "holds nothing"); `src/billing-engine/meter/allowance_service.py`; `src/professional-runtime/credit/ladder.py`; `tool_handlers/credit.py` (`credit.estimate`) | The pre-flight |
| TRIAL account and grant | `src/billing-engine/wallet/platform_accounts.py`: `effective_grant("TRIAL", agent_type, version)` returning `PlatformGrant(paise, duration_days, disabled)`; `credit_trial_grant` credits a GRANT lot with window = the trial window, idempotent by `trial:{trial_id}`; fallback `TRIAL_FREE_UNITS x GRANT_PAISE_PER_UNIT (100)` | **The bounded lot that enforces a per-trial rupee ceiling** |
| Hierarchical budgets | same file: `BudgetCap`, `effective_budget`, `reserve_acquisition` (levels `TENANT`, `CAMPAIGN`, `LEAD`; raises `ACQUISITION_BUDGET_EXHAUSTED`) | Pattern for the daily platform ceiling (pack 1) |
| Spend client | `src/professional-runtime/spend_client.py` `WbeSpendClient` (reserve before a costing step, charge after proof, reconcile) | Real-work spend; the model path goes through the inference chain |
| Observation budget | `src/professional-runtime/tool_handlers/observation.py` (budget before cache before gateway) | Read cost control |

## 5. What Is New

| # | Item | Owner service |
|---|---|---|
| N1 | `operationMode` on the invocation context, set by Professional Runtime from the authoritative relationship state (never from a model or adapter), and the trial check in `ToolLoopOrchestrator._loop` | Professional Runtime |
| N2 | Agent-side data file `trial-tools.v1.json` declaring the trial-safe tools (DMA: `src/digital-marketing-agent/contracts/`) | Agent files |
| N3 | The trial GRANT of 20,000 paise for the trial agent type (a pricing `GRANT` version, Founder-governed), and reservations for model and observation spend against the relationship's `TRIAL` account | Billing Engine, Founder pricing |
| N4 | Tranche release function and its record | Professional Runtime (derived), Billing read model |
| N5 | `trial_acquisition_cost` read model (acquisition cost per trial) | Billing Engine |
| N6 | The R050 amendment of `TrialDemonstrationService` and ADR-059 C.2, C.5, C.6 | Enterprise Architect (decision), Professional Runtime |

## 6. Component And Interface Contract

### 6.1 The trial-safe tool set for the DMA (R017)

Declared as **data** in `src/digital-marketing-agent/contracts/trial-tools.v1.json`, digest-bound by the manifest:

```json
{
  "schemaVersion": "1.0",
  "setVersion": "1.0.0",
  "mode": "TRIAL_ADVISORY",
  "trialSafeTools": [
    "context.read",
    "observe.read",
    "ledger.read",
    "llm.complete",
    "policy.check",
    "credit.estimate"
  ],
  "futureTrialSafeTools": [ { "tool": "goal.calculate", "when": "the tool exists and is in the closed catalogue (R026, R050)" } ],
  "deniedInTrial": [
    { "tool": "contact.read", "reason": "reads a customer's contact data; no customer relationship exists in trial" },
    { "tool": "media.estimate", "reason": "media is not used in trial previews (text and layout only)" },
    { "tool": "media.render", "reason": "a paid render; previews are not pictures" }
  ],
  "defaultForUnlisted": "DENY"
}
```

Reasoning per tool: `context.read`, `ledger.read` read the owner's own context and ledger (no effect). `observe.read` reads public
sources through the budget, the cache and the Constitutional Tool Gateway (no effect on the owner). `llm.complete` is a model call
through the governed inference chain (a cost, bounded by 6.5). `policy.check` and `credit.estimate` are checks with no effect.
`contact.read`, `media.estimate` and `media.render` are denied; whether media previews are ever allowed in trial is OI-4.2.

**Where it is enforced (N1).** `ToolLoopOrchestrator._loop` already computes `declared = tools_for(skill, version, operation)`.
When `operationMode == "TRIAL_ADVISORY"` the allowed set becomes `declared ∩ trialSafeTools`, and a request outside it ends the
invocation `FAILED` with the new reason `ADAPTER_TOOL_DENIED_IN_TRIAL` (same family as `ADAPTER_TOOL_NOT_DECLARED`). The mode is
resolved by Professional Runtime from Business Platform's authoritative relationship state and the billing trial status. **Fail
closed** (the precedent of `TrialEntitlementUnavailableError`): if the mode cannot be resolved, or the trial expiry is not
confirmed, or the trial has expired (`TrialExpiredError` semantics), every costed tool is denied and the planner records a `WAIT`.

### 6.2 Test that every other tool is denied (R017)

One parametrised test enumerates `tool_catalogue.TOOLS` (all nine) and every operation in `tool-declarations.v1.json` (130) and asserts,
for a trial invocation, that exactly `declared ∩ trialSafeTools` is allowed and every other tool is denied with
`ADAPTER_TOOL_DENIED_IN_TRIAL`; a second test fails the build when `trial-tools.v1.json` names a tool absent from the catalogue or
omits `defaultForUnlisted: DENY` (T4-01, T4-02).

### 6.3 No external action in trial (R015)

Trial runs in `TRIAL_ADVISORY`: no publishing, sending, spending or any external action. This is enforced in layers that each have a test:
(1) the **tool catalogue** has no tool that writes, sends, publishes, pays or stores; (2) the trial-safe set of 6.1; (3) the
mandate: the existing `TRIAL_ADVISORY` mandate profile of ADR-059 C.4 (`src/business-platform/Services/OperationalMandateResolver.cs`)
issues no action outside advisory actions and never a verified goal; (4) the executors of group G must refuse a relationship in
`TRIAL_ACTIVE` (the Platform IT Expert first verifies what the delivered routes do and adds the refusal where it is absent; T4-04
proves it); (5) previews are objects in the `PREVIEW` state that no publish
route accepts (pack 5). The catalogue's trial disclosure keeps `externalActionsAllowed: false` (pack 1).

### 6.4 Connecting an account in trial (R015)

Offered, never required. A connection in trial is **read-only** and only with the owner's consent (induction item `DMA-IND-012`,
`NEVER` mandatory), through the delivered connections flow (`dma-group-h-connections-build-pack.md`); a connection that needs a
platform approval that is pending shows `CONNECTION_BLOCKED` and the planner works read-only on public data. The planner never
asks for a password to any service.

### 6.5 The 200-rupee ceiling per trial (R018)

**Mechanism.** At trial start billing credits the trial's `TRIAL` account with one `GRANT` lot equal to the trial grant: 20,000
paise (200 rupees, D2), through the existing `credit_trial_grant`, with the lot window equal to the trial window. The grant amount
is a Founder-governed `GRANT` pricing version for the trial agent type, not a code constant. Every model and observation cost in a
trial is a **reservation against that lot before the call, then a settlement after**; the lot balance is the hard bound, so the
ceiling holds even if the planner misbehaves. `credit.estimate` runs first (the ladder returns `PROCEED`, `NEEDS_OWNER_YES` or
`DENY`); a `DENY` or an estimate above the released tranche stops the call before it happens.

**Verification before building (OI-4.1).** The generation path recognises `engagementMode: TRIAL`; the Platform IT Expert must show
that the AI Runtime and observation reservations resolve to the relationship's `TRIAL` account and are refused when the lot is
exhausted. If they resolve elsewhere, the fix is a routing rule on the reserve port, not a second ledger.

```json
{
  "trialSpend": {
    "relationshipId": "b1f0c9a2-0000-4000-8000-000000000001",
    "trialId": "2b9d7e3a-0000-4000-8000-000000000002",
    "capPaise": 20000,
    "releasedPaise": 8000,
    "reservedPaise": 1500,
    "settledPaise": 5200,
    "remainingToCapPaise": 13300,
    "tranche": "T1"
  }
}
```

### 6.6 Engagement-based tranches (R018)

The cap is a ceiling, not a target. Spend is released in tranches; the planner may reserve only up to `releasedPaise`. Release is a
**pure function of timeline events** (so it is derived and replayable, with no new store):

| Tranche | Release trigger (counted from turn records and facts) | Share of the cap |
|---|---|---|
| T1 | Trial start with the notice recorded (the first picture) | set by Founder-approved data after measurement (R039); the test fixture uses 40 percent |
| T2 | The owner responded to an ask or confirmed or disputed a finding | set after measurement; fixture 20 percent |
| T3 | The owner opened or pointed at an output, or confirmed competitors | set after measurement; fixture 20 percent |
| T4 | The picture is `READY` and the owner returned on a second day | set after measurement; fixture 20 percent |

```json
{
  "tranchePolicy": {
    "policyVersion": "1.0.0",
    "capPaise": 20000,
    "tranches": [
      { "id": "T1", "releaseOn": "TRIAL_START_WITH_NOTICE", "sharePercent": null },
      { "id": "T2", "releaseOn": "OWNER_RESPONDED", "sharePercent": null },
      { "id": "T3", "releaseOn": "OWNER_OPENED_OUTPUT_OR_CONFIRMED_COMPETITORS", "sharePercent": null },
      { "id": "T4", "releaseOn": "PICTURE_READY_AND_RETURNED_NEXT_DAY", "sharePercent": null }
    ],
    "sumMustEqual": 100
  }
}
```

`sharePercent` is `null` in this specification on purpose: **no share is invented here**. The measured cost per skill and the
Founder's approval set them (R039, FR-13). The policy file is data, digest-bound, and a test asserts the shares sum to 100 and the
released amount never exceeds `capPaise`. A silent owner therefore releases only T1, which is why a silent trial spends little.

### 6.7 At the cap (R018)

When the cap or the released tranche is reached: the planner stops costed steps, says plainly "I am still learning about your
business and I have used what a trial allows; here is what I have found so far", keeps `OBSERVE` on already cached data, and offers
the way to hire. **It never lowers quality silently**: no cheaper model is substituted without saying so, and no output is quietly
degraded; an output that cannot be completed shows what is missing. The turn record carries `stop.reason = "BUDGET_SPENT"`.
`allowance_reached` (the existing inference reason code) maps to this message. The owner is never asked to top up in a trial
(C-048, C-049).

### 6.8 Spend as acquisition cost (R018, R036, R048)

Each trial's spend is recorded as **acquisition cost** (sales and marketing, D2). There is no second ledger: the books are the wallet
reservations and settlements on the `TRIAL` account. Billing exposes a read model:

```json
{
  "trialAcquisitionCost": {
    "trialId": "2b9d7e3a-0000-4000-8000-000000000002",
    "agentType": "<opaque type id>",
    "domainTag": "dental_clinic",
    "startedAt": "2026-12-17T09:30:00Z",
    "capPaise": 20000,
    "settledPaise": 5200,
    "byTranche": [ { "tranche": "T1", "settledPaise": 3100 }, { "tranche": "T2", "settledPaise": 2100 } ],
    "byComponent": [ { "component": "model.mid", "settledPaise": 4300 }, { "component": "observe.read", "settledPaise": 900 } ],
    "outcome": "ACTIVE"
  }
}
```

`outcome` becomes `CONVERTED` or `EXPIRED` from the billing trial status (pack 6). The Founder board (pack 7 and 8) reads this view;
it holds no customer text, no credential, no agency money. The same view feeds the daily ceiling of pack 1 (`spendToday` is a sum over it).

### 6.9 Concurrency, units and rounding

All amounts are integer paise. A reservation has an idempotency key `uuid5(runId, stepIndex, "spend")` (pack 3). Reservations expire
(the delivered sweeper `src/billing-engine/meter/reservation_sweeper.py` releases an unsettled one), so a crashed run frees its hold.

## 7. Test Plan

| Test | Proves | Where (Docker) | Fixture |
|---|---|---|---|
| T4-01 exactly `declared ∩ trialSafeTools` is allowed for every operation; all else denied with `ADAPTER_TOOL_DENIED_IN_TRIAL` | R017 | `tests/professional-runtime` | `trial-tools-all-operations` |
| T4-02 the set file names only catalogue tools and denies unlisted by default | R017 | same | `trial-tools-file-lint` |
| T4-03 mode unknown, expiry unconfirmed or trial expired denies every costed tool | R017, R015 | same | `trial-mode-unknown`, `trial-expired` |
| T4-04 no executor, publish, send or spend route accepts a trial relationship; a preview cannot be published | R015 | PR and BP tests | `trial-no-external-action` |
| T4-05 a connection in trial is read-only and consent-bound; a blocked connection runs read-only | R015 | connection tests | `trial-connection-readonly` |
| T4-06 spend never exceeds the 20,000 paise lot, even when the planner asks for more; the lot refuses | R018 | `tests/billing-engine` | `cap-never-exceeded` |
| T4-07 reservations before calls, settlement after; a crashed run releases its hold; replay reserves once | R018 | `tests/billing-engine`, PR | `reserve-settle-replay` |
| T4-08 tranche release is derived from turn records; shares sum to 100; a silent owner releases only T1 | R018 | PR | `tranche-silent`, `tranche-engaged` |
| T4-09 at the cap the planner says "still learning", does not lower quality silently, offers hire and never offers a top-up | R018 | PR and web | `at-cap-message` |
| T4-10 `trialAcquisitionCost` sums equal wallet settlements; outcome follows billing status; no customer text or credential | R018, R036 | `tests/billing-engine` | `acquisition-cost-view` |
| T4-11 the AI Runtime and observation reservations resolve to the `TRIAL` account (OI-4.1) | R018 | `tests/ai-runtime`, PR | `reserve-routes-to-trial-account` |

## 8. Failure Modes And Handling

| Failure | Handling |
|---|---|
| Cap reached mid-run | Reservation refused; the run ends with `BUDGET_SPENT`; the message of 6.7 |
| Credit guard or estimate unavailable | Fail closed: no costed step; `WAIT`; the owner sees "I am checking something and will be back" |
| Billing grant missing or disabled for the agent type | Trial start refuses with the delivered `TRIAL_CONFIG_MISSING` path; never an uncapped trial |
| Mode cannot be resolved | Costed tools denied (6.1) |
| Provider outcome unknown (`PROVIDER_OUTCOME_UNKNOWN`) | The delivered `outcome_unknown` reason; the reservation is held until reconciled; the planner does not retry blindly |
| Estimate is wrong (real cost above estimate) | The lot still bounds the loss; the delivered overrun handling applies; the discrepancy appears on the board |
| Owner connects an account | Read-only reads draw from the same cap |

## 9. Observability

`trial.spend.reserved_paise`, `trial.spend.settled_paise`, `trial.cap.reached`, `trial.tool.denied{tool}`, `trial.tranche.released{id}`.
The `trialAcquisitionCost` view is the board's source. An alert (class `OPERATIONS`, operator page) fires when the daily settled
trial spend crosses the warning level the Founder sets for the ceiling or when a trial settles above its cap (which would mean a bug).

## 10. Security And Privacy

No tool can write, send, publish, pay or store; no external action in trial; fail closed on unknown mode or expiry; the mode comes
from the platform, not from the model or adapter; amounts are integers; the read model carries no personal data; no credential
reaches the model (`tool_catalogue.py` rejects credential-looking arguments). Observed third-party content follows pack 3 section 6.6.

## 11. Build Order

Story 2: (1) `operationMode` on the invocation context and the trial check in `ToolLoopOrchestrator` (N1); (2) `trial-tools.v1.json`
and its lint (N2); (3) T4-01 to T4-05. Story 3: (4) the trial `GRANT` version and the reservation routing check (N3, T4-11);
(5) cap and tranche logic (N4); (6) `trialAcquisitionCost` (N5); (7) the at-cap message. R050 (N6) is a prerequisite of story 2.

## 12. Gates

Leave story 2 when T4-01 to T4-05 pass; leave story 3 when T4-06 to T4-11 pass in Docker at the recorded head and the delivered
tool-loop, credit guard, wallet and AI Runtime tests are unchanged; the ratchet passes. No spend path is switched on outside Docker
without a separate Founder start. Flag `trial_ai_native_enabled`.

## 13. Open Items And Who Decides

| # | Item | Decider | Recommendation |
|---|---|---|---|
| OI-4.1 | Do generation and observation reservations resolve to the `TRIAL` account today | Platform IT Expert verifies first in story 3 | If not, add the routing rule to the reserve port |
| OI-4.2 | Whether picture previews (media) are ever trial-safe | Founder (cost) | No; previews are text and layout |
| OI-4.3 | Tranche shares and the cap review thresholds | Founder (FR-13, R039) | After the first measured trials; keep 200 rupees while payback is three months or less |
| OI-4.4 | R050: amend ADR-059 C.2, C.5, C.6 and `TrialDemonstrationService` so a trial evaluation may read and call a model under the cap | Enterprise Architect proposes, Founder approves | Required before story 2 |
| OI-4.5 | Whether the observation tool has a rupee cost class to reserve (it is a count budget today) | Platform IT Expert measures | Reserve a measured paise value per read from the source registry |

## 14. Review Notes

Author review (Chief Solution Architect, 2026-12-17). Checked against rules 6 and 10, D2 and the failure-mode lens. This pack carries the two
corrections with the most consequence: the trial denial is **not** on the delivered DMA tool path, and the credit guard **holds nothing**.
Choices recorded: fail closed on unknown mode or expiry; the per-trial ceiling is the bounded `TRIAL` grant lot; tranche release is a pure
function of timeline events; tranche shares are `null` (no figure is invented). Verified in code: tool catalogue, declarations counts
(`contact.read` in 11 operations, media tools in 10), grant and account mechanism, executor denial semantics. Residual: reservation routing for
generation and observation (OI-4.1), whether observation has a paise cost class (OI-4.5), and R050. No PASS is claimed.
