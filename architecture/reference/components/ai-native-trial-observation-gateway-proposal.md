# Trial Observation Without A Constitutional Engine Contract: Gateway Contract Or Exemption

**PROPOSAL FOR THE CHIEF ENTERPRISE ARCHITECT, NOT A DECISION.** Drafted by the Platform IT Expert (INST-010) on 2026-12-18. No ADR is created here.

**Work Contract:** WC-220 (R019, R053, R058, R067; Amendment A4, D15). **Touches:** ADR-042 (Constitutional Tool Gateway), ADR-072 (C.7, alternative A5), and requirement GC-R001 of `dma-group-c-observation-build-pack.md`.

## 1. Context

GC-R001 says `observe.read` runs only through `ConstitutionalToolGateway` (`src/trust-layer/ctg/gateway.py`): the gateway refuses to run unless a Billing Engine reservation returns `RESERVED`, then runs `CE.ValidateAction(contract_id, action_type, agent_id, dcm_category, skill_id)`, writes evidence and translates errors. ADR-072 alternative A5 rejects running the evaluation "outside the platform's governed inference and gateway".

A trial has **no employment contract**, so there is no contract id and no Constitutional Engine receipt to present; the gateway cannot run for a trial as built. The delivered chain `src/professional-runtime/trial_observation_chain.py` therefore reuses the delivered `ObservationToolHandler` (registry, budget, cache, fact normaliser) and plugs in `TrialDirectGateway`, which runs `observe.read` only, only through a source adapter (today `site.audit` through the fetch worker), and returns `source_unavailable` for any other source. Its module header records this as an open decision and keeps the read **off** unless `trial_observation_enabled` is exactly `"true"`. (The header cites "ADR-072 C.7 (d)" for the gateway; precisely, C.7(d) is the notice. The gateway is named in A5 and in GC-R001.)

## 2. Decision proposed

Two options; the Platform IT Expert recommends **A**.

**A. A trial-scoped gateway contract (recommended).** The Constitutional Engine registers a fixed **trial evaluation scope** (`TRIAL_ADVISORY`, `observe.read`, the sources in `trial-observation-sources.v1.json`) that the gateway accepts in place of a contract id when the relationship is `TRIAL_ACTIVE`. `TrialDirectGateway` is then replaced by the real gateway with that scope, so the evidence record, the CE decision and the reservation receipt come from the same path as the paid reads, and GC-R001 holds unchanged. Cost: a CE and gateway change (a scope kind, a fail-closed mode check), so the read stays off until it lands.

**B. An explicit, time-limited exemption.** ADR-072 C.7 gains a condition: for `TRIAL_ADVISORY`, `observe.read` may run through the trial direct gateway instead of `ConstitutionalToolGateway`, because the set has no external effect and no contract exists. GC-R001 is amended to say "except the trial direct gateway under C.7". Valid only while all compensating controls below are exercised by tests, and it expires when option A lands.

## 3. Alternatives

| Alternative | Why not |
|---|---|
| Leave it undecided with the read off | The agent has no eyes in a trial, which D15 names the success criterion |
| Mint a synthetic trial contract per trial | Fabricates a contract and Decision Space that ADR-059 C.4 and C.6 say do not exist |
| Read through Business Platform instead | Moves the same gap to another service and adds a hop with no CE receipt |

## 4. Safeguards (the compensating controls the delivered chain already enforces, to be named in whichever option is chosen)

| Control | Where |
|---|---|
| Public-observation notice recorded before any read; reads only within the notice's scope (`notice_scope`) | `trial_observation.py`; the notice is written at registration |
| Source rules per source: `store`, `derive_only`, `live_only`; unknown source is live only | `observation-source-rules.v1.json`, `SourceRuleCache` |
| Read budget per relationship per day, counted in the planner state | `StateReadBudget`, `maxReadsPerDay` |
| Stop checks: the mandate stop flag, adapter barrier, signed skill kill switch, Founder switch; unreadable means stop | `StopPort` in `trial_planner_runtime.py` |
| Spend reservation against the trial lot before the call (the 200-rupee cap) | `trial_spend.py` |
| Hostile-page refusal: instruction-like text, hidden text, markup and credential requests dropped, never quoted; page text is data | `screen_text`, `screen_facts` |
| Competitors read only after the owner confirms them; nothing across relationships | `ConfirmedTargetPolicy` |
| `observe.read` only, adapter-only, unknown source unavailable; SSRF controls live in the fetch worker | `TrialDirectGateway`, `FetchWorkerClient` |
| Off by default: exactly `"true"` switches it on | `trial_observation_enabled` |

Gap to state honestly under option B: no CE `ValidateAction` decision and no `audit_sink` evidence record exist for a trial read today. The planner's per-turn trajectory record is the only record, and B should require a trial evidence record before the exemption is accepted.

## 5. Reversal

Switch `trial_observation_enabled` off (data, no deploy). Under A, return to `TrialDirectGateway` by removing the scope. Under B, the exemption lapses when option A lands or by a later ADR; the module is removable without touching the paid path because the delivered handler is reused unchanged.

## 6. What changes in the code

| Option | Change |
|---|---|
| Either | None now: the chain is delivered and off by default |
| A | CE trial scope; `ConstitutionalToolGateway` accepts it; `build_observation_handler` passes the real gateway; `TrialDirectGateway` is deleted; a gateway test for the trial scope |
| B | Text of ADR-072 C.7 and GC-R001; a test that asserts every control above is on the path (the journey trace test already asserts the chain builds with the switches on); add the trial evidence record |
