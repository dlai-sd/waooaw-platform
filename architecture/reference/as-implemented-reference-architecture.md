# WAOOAW As-Implemented Reference Architecture

Status: **GOLDEN SOURCE of the as-implemented architecture** (Founder direction, 1 January 2027; in force when merged). One reference
document for what is built. It is not the intended design and it is not a status report. Change control is in section 16; the
reusable test assets are registered in section 17.

## 0. How to read this document

**Sources.** Intent comes from accepted ADRs and work contracts (WC-225, WC-228 to WC-231, ADR-001, ADR-007, ADR-034, ADR-064,
ADR-065). ADR-070 is still PROPOSED, so it is an intent under review. Actual behaviour comes from pinned code paths. Existing
component specifications in `architecture/reference/components/` are intent documents; where one conflicts with code, the code
row here says so.

**Status vocabulary.** Every mechanism below carries the strongest of these that has been established, never more.

| Term | Meaning |
|---|---|
| Intended | Stated by an accepted ADR or work contract |
| Implemented | Code exists and is unit tested |
| Integrated | Called from a runtime path of another core or the same core |
| Configured | Effective switch, setting and data are in place on a given environment |
| Observed | Seen operating in recorded evidence |
| Qualified | Passed a stated acceptance test against the current customer experience |

**Implementation examined.** `origin/main` commit `b2c9970d3cec28309fc0776cb86f384241dc2458` (WC-235 merge). `src/` and
`infrastructure/` are identical to it at this document's commit. Section 12 scenarios were traced by reading source in five
investigations; claims marked **V\*** were then re-read by the author, other claims carry file references from the
investigations and have not all been re-read.

**Evidence tags used in section 12.** V = source-verified behaviour; C = effective configuration derivable from source and
Terraform only (Founder runtime overrides are a database overlay and cannot be read from source); O = observed in recorded
Demo evidence; Q = test coverage.

**Separation.** This document holds enduring architecture only. Dated findings, incident evidence and proposed WC-236
dispositions are referenced in section 14 and are not repeated. **UNVERIFIED** means not established by the reading done so
far. Code pins are file paths; line numbers drift and are given only where a claim is narrow.

## 1. Principle and system boundary

Trial and hire are engagement, commercial and authority wrappers around professional skills. A skill, such as customer
profiling, is a unit of professional method, not a separate intelligence system. Six cores supply governed identity,
intelligence, authority, money and presentation to every skill. One professional adapter (the Digital Marketing Agent, DMA)
supplies domain skills.

```
Customer / Founder ──► Web ──► Business Platform (BP) ──┬─► Professional Runtime (PR) ──► DMA adapter (private)
                                   │                    │            │
                                   │                    │            └─► AI Runtime (AIR) ──► hosted model provider
                                   ├─► Billing Engine ◄─┴── (reserve/settle from PR and AIR)
                                   └─► Constitutional Engine (CE, gRPC, internal only)
Channels (WhatsApp, WBE) enter through BP. All cores sit behind private ingress except Web and BP.
```

## 2. Core responsibilities and authoritative data

| Core | Owns (authoritative) | Interfaces |
|---|---|---|
| Web (Next.js PWA) | Presentation and drafts only; no business truth | REST to BP via Next API routes; Keycloak login; Emergency Stop socket to PR (per `containers.md`, UNVERIFIED in code) |
| Business Platform (.NET) | Tenants and identity, relationships, mandates, admissions and skill catalogue, prompt layers, platform switches, trial and hire records, conversations and outbox | Public `api/v1`, `internal/v1`, webhooks; authenticated clients to PR, Billing and CE |
| Professional Runtime (Python) | Conversation execution, planning, tool loop, real-work timeline; holds no durable truth of its own beyond planner records stored through BP | Internal router; adapter gateway to DMA; clients to AIR, BP, Billing, CE |
| AI Runtime (Python) | Governed generation: permits, scrubbing, idempotent generation records, provider calls | Generation API; stop barrier on `constitutional.employment_dispatch_stops` |
| Constitutional Engine (.NET, gRPC) | Evidence records, authority licences, emergency stop events, evaluator verdicts | `ConstitutionalService`: RecordEvidence, ValidateAction, Grant/RevokeAuthorityLicense, EvaluatePolicy, TriggerEmergencyStop, RecordErasure, QueryEvidenceRecords; Temporal client is optional and not registered (12.5) |
| Billing Engine (Python) | Wallet, grant lots, reservations, settlements, subscription lifecycle, period cost cap | Reserve, settle, release, unknown-outcome; payment webhooks reach it through BP |
| DMA adapter | Skill manifest, operations, domain contracts | Private descriptor at `/internal/v1/descriptor`; invoked only through the adapter gateway |

Note: `src/constitutional-engine/README.md` still says "Scaffold only"; the service is substantially implemented (1,550 lines in
the service, nine registered evaluators). The README is stale.

## 3. Professional admission, skills and capability model

| Concept | Mechanism | Status |
|---|---|---|
| Admission | BP `business.agent_admissions` with revisions, validations, assertions and transitions. Eligibility needs passing, unexpired assertions of types RUNTIME, ENVIRONMENT, PROVIDER, BILLING, ARTIFACT, CONSTITUTIONAL under the admission's policy version. Creation requires an `Idempotency-Key`. CE evaluators `AgentAdmissionTransitionEvaluator` and `ArtifactBindingEvaluator` gate transitions. | Implemented, integrated |
| Admission content Demo trusts | A DMA test fixture whose digest the deployment pipeline derives (`environment-deployment.yaml`) | Configured (mechanism is unusual; see section 14) |
| Artifact binding | The admission stores an `artifactDigest` and the artifact assertion binds to it. The DMA qualification script compares the fixture's digest to a built image id at qualification time. **UNVERIFIED:** any runtime comparison of the admitted digest with the running image's own digest. PR's adapter gateway verifies the descriptor against the pinned activation. | Implemented at qualification; runtime check UNVERIFIED |
| Skill catalogue | 41 skills in the catalogue; 3 admitted (customer profiling, market research and maturity, content strategy and calendar) at 1.0.0 | Counts from earlier reads, not re-counted |
| Operations | Each admitted skill declares operations in its manifest (for example `INDUCTION_TURN`, `FIRST_PICTURE`, `PROPOSE_GOALS`, `PROFESSIONAL_RESPONSE`) | Implemented |
| Capabilities | `capability-inventory.v1.json` (26), `employed-capabilities.v1.json` (21), `planner-declaration.v1.json` | Files exist; which are read by runtime code is UNVERIFIED except the planner declaration and trial tools |
| Assignments | `assignments.v1.json`: five composed assignments with recoveries. Intent (WC-229 R041) is advisory. `assignment_recovery.py` is imported only by its test | Implemented as data; not integrated |
| Expertise | L3 domain pack pinned by skill version; consultable through the knowledge policy and `turn_knowledge` | Implemented; effective activation depends on switches |

## 4. Intelligence layers, context and model governance

**Layers (ADR-064 s3).** L1 house rules, L2 marketing doctrine and voice (both Founder-owned), L3 domain pack, L4 skill prompt
(both pinned by the admitted skill version), L5 customer context and L6 current turn (per call, delimited text). Stored in
`business.prompt_layers` (statuses DRAFT, PUBLISHED, RETIRED; the table admits L1 to L4 only).

**Composition (ADR-065 d3).** `PromptComposer.ComposeAsync` in BP joins L1 to L4 into one sealed prompt with version
`L1@v,L2@v,L3@v,L4@v` and refuses with no model call if L1 or L2 has no published version. Implemented and tested
(`PromptLayerTests.cs`).

**Two ways a pass obtains its prompt text.** Composed passes use the composer. Trial passes name a layer and use that layer's
own text (`TrialModelPassService`). Which calls use which way is a property of the code, listed in section 6.

**Context assembly.** The employed loop reads owner memory and the improvement ledger through the delivered `context.read` and
`ledger.read` handlers, scope-checked and switch-gated, returning nothing rather than invented data when refused
(`intelligence/wiring.py`). The conversation layer reads context separately for a skill turn. A single owner of L5/L6
construction is **UNVERIFIED**.

**Governed generation (AIR).** Operation kinds are validated against `GENERATION_KINDS`; the request binds the model-policy
digest to the mandate-bound operation; PII scrubbing applies to the kinds in `SCRUBBED_KINDS`; a permit precedes a hosted
provider call; results are persisted idempotently per tenant, relationship and key. Hosted calls need an allowlisted adapter
and MID or FRONTIER tier. The named policy (for example `HOSTED_SARVAM_CAPPED`) is not read by name in AIR; AIR checks the
policy digest. **UNVERIFIED:** whether the policy's provider and cap rules are enforced beyond the digest check.

## 5. Orchestration

There is one dispatch path in `routers/conversation_execution.py`. It selects, for each turn, exactly one of these branches;
they are alternative conditional branches, not externally exposed routes:

| Branch | Selected when |
|---|---|
| Employed loop (`TurnPlanner`, `EngagementPolicy`) | Non-trial engagement, a reasoning reservation exists, loop available |
| Governed single generation (`PROFESSIONAL_RESPONSE`) | The skill declares that operation kind |
| Trial induction (`_dispatch_trial_induction`) | Engagement is TRIAL and no operation applies |
| Refusal `OPERATION_UNSUPPORTED` | None of the above |

Processing layers used inside branches, not peers of them: the trial planner with reader and composer hooks; the conversation
layer (`conversation_layer/`: router, `JourneyPlanner`, voice composer, continuity), which routes to a skill and composes a
reply; the `Wake` type, defined in `trial_planner.py` and shared with the employed loop through a protocol. Proactive activity
is a wake kind plus event triggers; a separate proactive scheduler path was not located (**UNVERIFIED**).

Orchestration intent: advisory planning by the reasoner with declared capabilities, assignments and recoveries (WC-225
principle 3, WC-228, WC-229 R041). The loop is UNDERSTAND, OBSERVE, REASON, SELECT EXPERTISE, DECIDE, GOVERNANCE CHECK,
EXECUTE, VERIFY, IMPROVE. Each stage's implementation and wiring is tabulated in section 7.

## 6. Engagement: trial, hire, conversion, continuity

| Concern | Mechanism | Status |
|---|---|---|
| Trial entry and state | BP trial tables (`trial_retention`, `trial_admission_queue`, `trial_funnel_events`); trial status and story endpoints | Implemented, Observed |
| Trial execution | Trial induction branch: reader, planner loop (default 6 steps, hard 12), composer, with a trial-safe tool set and trial spend reservation per model call | Implemented, Observed |
| Direct hire | Acquisition and activation through BP, payment webhook to Billing lifecycle | Implemented; full write-side sequence UNVERIFIED |
| Hire execution | Employed loop branch under `EngagementPolicy` | Implemented; switches and adapters gate it (section 11) |
| Trial to hire | `trial_hire_links`, `trial_carry_over_links` (FACT, PREVIEW, LESSON once per item), retention states RETAINED, HIRED, PURGED; read-only continuity projection controller | Implemented; copy semantics UNVERIFIED |
| Relationship continuity | `business.employment_relationships` with participants and fork linkage; conversation history and owner memory read by `context.read` | Implemented |
| Trial versus employed model calls | Trial passes use named layers and carry no L3 expertise; the employed reasoner uses L3 plus its L4 | Code fact |

## 7. Conversation, execution, approvals, verification, memory, learning

| Stage | Component | Implemented | Integrated into a runtime path | Note |
|---|---|---|---|---|
| Conversation | BP conversation controller, PR router, conversation layer | Yes | Yes | |
| Step governance | CE step gate and stop barrier in the real-work timeline (`real_work_runtime.py`, `execution_timeline.py`) | Yes | Yes for real-work path | Fail-open or fail-closed on CE unavailability: UNVERIFIED |
| Approval | Authorization checks on the real-work scheduler | Yes | Real-work path only | Conversation-loop approval UNVERIFIED |
| Executor and adapter calls | Adapter gateway with admission verification; factory optional, disabled unless configured | Yes | Conditional | Unconfigured leaves verdicts indeterminate |
| Verification | Verifier (employed loop VERIFY stage) | Yes | UNVERIFIED | |
| Memory | Owner memory via `context.read` | Yes | Yes (switch-gated) | |
| Learning | Improvement ledger read path | Yes | Read path wired | Derivation and write path UNVERIFIED |
| Recovery | `assignment_recovery.py` | Yes | No | Test-only importer |

## 8. Constitutional authority, evidence, revocation, emergency stop

- **Evaluators** (registered in `Program.cs`): tool authorization (C-041), budget ceiling (C-043), non-exploitation (C-048),
  honest limitation (C-049), AI security (C-062), agent admission transition, artifact binding, relationship admission,
  standing-event turn. Conversation inference passes through `ConversationInferenceWorkloadMiddleware`.
- **Evidence:** `RecordEvidence` and `QueryEvidenceRecords` (with `RecordErasure`), backed by `ConstitutionalDbContext` and an
  audit sink.
- **Revocation:** `RevokeAuthorityLicense` writes an `AUTHORITY_REVOKE` action. Who calls it in a runtime path: UNVERIFIED.
- **Emergency stop:** two cooperating records: a BP latch (`RelationshipEmergencyStopService`) whose insert trigger also writes
  `constitutional.employment_dispatch_stops`, and CE `TriggerEmergencyStop` (evidence event plus the same row). Admission of new
  work is serialised by one advisory lock shared by BP, CE and AIR. Enforcement windows, in-flight behaviour, result
  suppression, cost and restoration are in section 12.5.
- **Transport:** gRPC, internal only, mTLS (ADR-001, ADR-007).

## 9. Financial entitlements, pricing, reservation, settlement, recovery

- **Wallet ledger** (`wallet/ledger.py`): credit in lots; available is credited less open RESERVED and UNKNOWN holds, settled
  actuals and expired value; operations are idempotent and run inside the caller's transaction. Settle, release and
  unknown-outcome are explicit methods; UNKNOWN stays a hold.
- **Trial spend bound** (`trial/spend_cap.py`): a reserve is refused when settled plus held plus the new reserve exceeds the
  cap or the open tranche; T1 defaults to 40%, T2 to T4 to 20% each, described as starting settings.
- **Period cost cap** (`meter/period_cost_cap.py`, `allowance_service.py`): 40% of net fee for employed cost; enforcement flag
  `PERIOD_COST_CAP_ENFORCED` defaults to False in `config.py`. Its effective value on any environment is recorded in
  section 14 sources, not here.
- **Three separate money paths, three owners.** Trial model passes: PR reserves and settles the wallet directly. Conversation
  generation (AIR): BP reserves and settles through Billing's offering-usage allowance, mirrored into the wallet. Employed loop
  turn: BP reserves one `professional_reasoning_turn` unit and closes it from the runtime terminal event. Failure behaviour per
  path, including what happens to the content, is in section 12.4.
- **Recovery is not uniform.** `WalletLedger.mark_unknown` has no caller outside tests, so no wallet hold ever becomes
  `UNKNOWN`; a stuck `RESERVED` wallet hold has no expiry or sweeper and counts against availability indefinitely. The allowance
  `ReservationSweeper` exists but runs only when `DMA_RESERVATION_EXPIRY_ENABLED` is on (default false; not set in
  `platform-settings/demo.json`), and it covers allowance reservations, not trial wallet holds.
- **Pricing:** two calculations. Business Platform evidence ceils each token component; PR (the amount that settles a trial
  call) ceils the sum at `TRIAL_MODEL_*_PAISE_PER_MILLION` with fallback 40,000/200,000 when unset. They differ by at most 1
  paise. AIR reports no `costRupees` for conversation generation, so PR prices from tokens.
- **Subscription lifecycle:** payment webhook to `PaymentWebhookReceiver`; lifecycle credits the next period's lot; lifecycle
  services use the caller's session and never commit.

## 10. Persistence, tenancy, transactions

- Postgres Flexible Server behind PgBouncer. Principals `bp_owner` and `bp_runtime` are non-superuser `NOBYPASSRLS`; a
  credential may see zero rows on a row-level-security table without the tenant setting.
- BP sets `SET LOCAL app.current_tenant_id` (and relationship id) inside a transaction through its tenant interceptor; policies
  use that setting. Exception by design: trial lifecycle and platform-job tables have no row security and filter by tenant in
  service code.
- AIR sets the tenant setting in its generation store; Billing scopes by `tenant_id` in queries and takes the caller's session.
- Schemas: `business`, `identity`, `constitutional`, `ai_runtime` and billing schemas. Table inventory for identity and
  mandates: UNVERIFIED.
- Outbox: `business.conversation_outbox` exists; atomic write-plus-outbox guarantee UNVERIFIED.
- Idempotency: admission keys (DB unique), generation keys (AIR), ledger operations (Billing).

## 11. Configuration and deployment topology

**Topology (Azure Container Apps, one environment each for Demo, UAT, Production).** Apps: `web` (public), `business-platform`
(public API), `professional-runtime`, `ai-runtime`, `billing-engine`, `dma`, `constitutional-engine`, `identity-edge`,
`keycloak`, `temporal`, `auth-redis`, `pgbouncer`. Postgres Flexible Server, Key Vault with private endpoints, user-assigned
managed identities, VNet subnet, Log Analytics. Roles of `identity-edge`, `temporal` and `auth-redis` beyond their names:
UNVERIFIED.

**Release.** `deploy.yaml` is the sole deployment path for Demo, UAT and Production: it verifies the signed release manifest and
image attestations and deploys by digest from the current-main CI release artefact; it does not build. Production apply is
blocked in the dispatch workflow. Promotion ordering across environments: UNVERIFIED.

**Configuration layers, lowest to highest precedence for switches that are overlaid.**
1. Terraform environment variables per app (`feature-settings.tf`).
2. Founder overrides in `business.platform_switch_overrides` (with append-only `platform_switch_events`), served by BP.
3. Runtime overlay, polled from BP every 15 seconds. PR overlays 11 keys: five DMA scheduler and media keys plus
   `ai_native_trial_ui`, `trial_planner_enabled`, `trial_spend_enabled`, `trial_observation_enabled`,
   `trial_model_pass_enabled` and `dma_professional_loop_enabled` (`professional-runtime/runtime_switches.py`). AIR overlays
   only five keys, none of them trial or loop keys (`ai-runtime/runtime_switches.py`). BP reads its own equivalent settings;
   how BP applies Founder overrides to them was not read (UNVERIFIED).

Consequence: an environment value is not the effective value for an overlaid key, and a Founder override does not reach a core
that does not overlay that key. Effective values on Demo are dated findings (section 14).

**Channels.** WhatsApp enters through BP with separate identities, secrets and telemetry per environment; callback acceptance
and dispatch are off in the cited Terraform. Billing carries the WBE spend endpoint.

## 12. End-to-end scenario models

Five scenarios, traced across the cores. Each gives the path, normal and failure behaviour, the owner of each decision and
recovery obligation, measured or bounded quantities, and the evidence class. Dated incident and run evidence stays in section 14.

### 12.1 Customer-profiling conversation (trial turn, the operating path)

**Path (V).** Web, BP conversation send, BP builds the envelope and asks for a reasoning reservation (absent for trial), PR
router. The trial branch needs `operation is None`, mode TRIAL, lifecycle TRIAL_ACTIVE and an induction client. Inside
`_dispatch_trial_induction` the stages run strictly in series: planner `before_turn`, reader (INDUCT tab only), adapter
`INDUCTION_TURN` (HTTP to DMA, no model), `first_turn`, composer, `after_turn`. A stop from `before_turn` ends the turn, and so does
an unreadable stop signal (a failing kill-switch read, with a "paused" line) before the adapter. Any other `before_turn` failure
silently drops the planner, reader and composer together and changes the wording (Q: diag batch 4).

**Stage predicates (V).** Every stage can run zero times. Planner needs `trial_planner_enabled` and a runner and mandate, and a
runner exception is swallowed (the turn continues). Reader needs active relationship, non-blank text, INDUCT tab and a pass
route. Composer needs active relationship, non-blank text and draft, and a declared reserve above 0. Every model call also
needs `trial_model_pass_enabled`, `trial_spend_enabled`, a granted reserve and a minted pass; failing any gives no model call and
the planner falls back to its code scorer.

**Planner loop (V).** Default 6 steps (hard limit 12, not reachable from this caller). One propose call per step plus at most
one repair call when the gate refuses. OBSERVE is allowed only at steps 0 to 4; a no-op OBSERVE (no target, no executor is
built) reserves `model.mid` 540 paise and settles 0. The model input carries no outcome of the previous step. The second
"planner run" in the records is `after_turn`: a record with source `ADAPTER_TURN` and no model call.

**One model call (V).** PR reserve at Billing, PR reads tranche events from BP, PR mints a one-turn pass at BP (BP checks the
reservation with Billing), PR calls AIR through a bridge with a 12 s timeout, AIR makes four BP resolves, one reserve and one
settle against BP, one provider POST (20 s timeout, no retry; permit at most 25 s), then PR settles or releases at Billing. CE
evaluates twice per pass (reservation and usage). Pass ceiling at most 1000 paise, lifetime 120 s.

**Bounds (V).** Model calls per turn: minimum 0, maximum 14 (6 planner steps x 2, 1 reader, 1 composer). Reserve sizes:
planner 540, reader 540 (falls back to the planner figure), composer 70 paise. Token-bounded ceiling about 66 paise per call at
the Demo rates. Worst-case reserved exposure per turn 7,090 paise; this is a reserve bound, not provider spend. Reader and
composer wait at most the reader timeout (code default 8 s, Terraform default 12 s), sharing a pool of four workers; a late call
still settles on its own. The planner has no wall-clock deadline in source.

**Concurrency and stage influence (Q: diag batch 4).** The PR pipeline does not serialise messages of one relationship:
overlapping turns run in parallel with no lock, nothing dropped or duplicated; the second message re-binds the first's
mandate and repeats a question the first answered; the turn that finishes last owns the stored state. The open tranche after the
owner's first answer is T2 (12,000 cumulative), not T1 (8,000). Each accepted step is gate-checked twice (two Billing
`remaining` POSTs per costed check), and a no-op OBSERVE is priced as a model call (reserve and release 540). The planner can
observe only targets declared on an earlier turn, so the first reply cannot be informed by an observation. Nothing detects that
an OBSERVE saw nothing; the repair counts (5 `CAPABILITY_NOT_DECLARED`, 2 `STEP_CAP`) reproduce under scripting. Ten-message
replay: 74 model calls (56 planner, 9 reader, 9 composer), 38 no-op OBSERVE steps, 474 paise settled against 56,250 reserved,
1,545 Business Platform calls. The planner's run result is consumed only through `facts` and `stop_reason`: five planner
behaviours, a raising model and a mid-turn stop gave byte-identical replies; its model input carries nothing from the previous
step; it matters only through OBSERVE with a target, for one first-contact sentence. `observationFailed` is derived from
missing references, not from a failed attempt. Verdict by stage: planner decorative or redundant, reader decisive (its
next-piece hint advisory), adapter decisive, composer decisive in permission and redundant when it echoes the draft. Scripted
answers show what the code lets each stage change, not the real models' quality.

**Latency (V structure, inference on dominance).** The chain is serial, each planner step carries several signed BP and Billing
POSTs, and the planner loop is the probable dominant term. `trial.measure` records `latency_ms` from just before the tool
handler to its return; it excludes Billing reserve, pass mint, release, BP state reads and gate calls, so it cannot attribute
wall-clock time per step. Per-stage wall time is not measured anywhere.

**Observed (O).** Nine turns: 50 planner, 9 reader, 9 composer calls; 34 of 34 OBSERVE steps saw nothing; 68 settlements
totalling 455 paise, 34 releases at 0; about 50.6 paise per turn; 16 to 20 s per turn; about 1,516 planner-state calls over 52
steps. See `s46-interrupted-run-diagnosis.md`.

**Q.** Step caps, one repair per step, budget at cap, composer behaviour, reader timeout bounds and BP pass service are tested.
Not tested: the 14-call bound, repeated no-op OBSERVE churn, gate Billing POST count, and the 12 s bridge against AIR's longer
permit window.

### 12.2 Trial versus employed execution of the same skill

**Shared (V).** `TurnPlanner` class, `Wake`, declaration file, state context port, the BP pass mint route, AIR
`SKILL_COMPLETION` generation, Billing, CE `authorize_execution` at dispatch.

**Legitimate engagement-policy differences (V).** Entitlement and lifecycle (trial lot versus reservation and `SkillAuthority`),
spend source (wallet per call versus one allowance unit per turn), duration and tool allowlist (trial-safe tools versus declared
tools), the reply gate (closed checks without a model versus layered gate with policy route and a guard model), and adapter
transport (direct HTTP client versus `AgentRuntimeAdapterGateway` with descriptor verification).

**Divergent skill-execution mechanisms (V).** Not engagement policy: (1) operation set: trial runs `INDUCTION_TURN` directly
and treats `FIRST_PICTURE` as an observation read, employed proposes operations through the adapter gateway; (2) proposal
schema 1 (model picks from a closed set) versus schema 2 (model writes the owner text); (3) prompt layers: trial passes send a
named L4 only with no L3, employed sends pinned L3 plus reasoner and guard layers; (4) context assembly: BP planner-state reads
per call versus the envelope's context snapshot; (5) reply authorship: the composer rewrites the adapter's draft versus the
reasoner authors the reply.

**Employed prerequisites (V).** BP returns a reasoning reservation only when the lifecycle is ACTIVE, mode LIVE, the
per-professional loop switch is on, and reasoner and guard layers are published; otherwise null (absent). PR runs the loop only
with a reservation, a built loop runtime, a non-reconcile call and a non-TRIAL mode. Employed minting also needs the trial
switches (`TrialPlanner:Enabled` and `TrialModelPass:Enabled`), so the employed loop cannot run with those off. Adapter
operations need `EMPLOYED_ADAPTER_GATEWAY_ENABLED` and a non-empty `EMPLOYED_ADAPTERS`.

**Hired turn on Demo-like defaults (C).** Loop switch false and allowlist empty, so the reservation is absent and the loop does
not run. The turn then goes to `PROFESSIONAL_RESPONSE` if the admitted skill declares it (the fixture does, and it also needs a
per-relationship inference binding approval), giving one AIR reply with a 55 s timeout; if undeclared the customer gets
`OPERATION_UNSUPPORTED` (the trial branch does not apply in LIVE mode); if the employment AIR gateway is missing the turn
raises. "Absent" (no reservation attempted or returned) differs from "failed" (present, then the loop raised or went off): a
failed loop falls through to `PROFESSIONAL_RESPONSE` with the hold still open until BP closes it.
Whether Demo currently behaves this way depends on Founder overrides (database) and the live admission record; not readable
from source. Reasoning-unit price is a Pricing Console value, registered `PENDING_FOUNDER_AUTH` with zero values in source.

**O.** No employed turn has run. Employed reconcile was reached on trial turns and refused 422 nine of nine times.

**Q.** Trial path has broad tests. Employed has dispatch, policy, wiring and BP spend tests. No test runs the same
customer-profiling skill through both routes, no test runs an employed `INDUCTION_TURN` or `FIRST_PICTURE` through the adapter
call, and none covers a hired turn falling to `PROFESSIONAL_RESPONSE` on default settings.

### 12.3 Trial-to-hire conversion

**Sequence (V).**
1. Acquisition continuation: an already COMPLETED intent returns immediately. `ValidateAsync(fromTrialId)` is read-only.
2. `AdmitFromAcquisitionAsync` creates a new hire relationship (distinct from the trial relationship), moving
   Discovered, Interviewing, Configuring.
3. `LinkAndCarryOverAsync` writes the link, copies facts and records carry-over items. It runs inside try/catch: a failure is
   logged and the hire stands. Every store call uses its own connection; no transaction spans more than one statement.
4. Hire setup saves context, goal (PROPOSED with evidence `INFERRED_PENDING_CONFIRMATION` for a trial hire), skills and Decision
   Space in separate service calls.
5. Payment: a deterministic Temporal workflow id per tenant, relationship, contract and payment digest. Billing, in one
   transaction under a row lock, activates the subscription, converts the trial, pins the package, credits the period lot and
   commits; failure rolls back and marks FAILED_RETRYABLE. Temporal retries up to five times. BP then records evidence and
   completes the relationship as Active in a separate transaction.
6. Goal confirmation (`CONFIRM_PLAN` with plan digest) verifies the goal after the relationship is Active.

**Failure windows (V, Q: diag batch 3).** Billing committed but BP still ActivationPending: replay is safe (first answer
returned). Crash after link, before carry-over, leaves a link with partial carry; the code comment says carry-over "is retried
safely", but no caller re-runs it. A COMPLETED intent exits at step 1; a non-COMPLETED repeat fails validation with
`FROM_TRIAL_ALREADY_CONVERTED` against its own link. So a partial carry is not healed by this path and "carry done" is never
recorded. The link key is the hire relationship: two hire relationships validated before either links can both link to the same
trial, each with a full copy. Double-confirm of one hire is guarded by the link primary key, `ON CONFLICT DO NOTHING` clauses,
the activation intent index and the deterministic workflow id.

**Authority and the trial side (V).**
- No mandate is created at conversion: `OperationalMandateResolver` builds one per turn. A hire mandate needs state Active,
  accepted contract and authority snapshot, an ACTIVE admission, a runtime binding matching the accepted skill version, and a
  goal with status `ACTIVE` and a VERIFIED decision. **The `relationship_goals` status constraint refuses `ACTIVE`, on the
  repository schema and on Demo (read 1 Jan 2027), and no source writes it** (direct hires store `ACCEPTED`, trial hires and
  the workbench store `PROPOSED`); the workspace display maps any other status to "ACTIVE". On that schema no goal can satisfy
  the resolver, so every hired turn that needs a mandate resolves `GoalNotVerified`, including after the owner confirms the
  goal. Existing tests use an in-memory store that accepts `ACTIVE`. Evidence: `validation/evidence/wc236/goal-status-verification.md`.
  Payment is captured and activation runs before any readiness read, so a hire that cannot answer is already charged.
  Engagement mode is `LIVE`.
- The trial relationship is left as `TrialActive`. `TrialEndService` ends only trials that Billing reports EXPIRED; a CONVERTED
  trial is skipped on every poll and stays in its ordered query of 25, so 25 converted trials ahead of an expired one stop it
  being ended (Q). No retention mark is written for a converted trial, so it is never purged.
- The trial keeps its advisory authority until its own expiry: the conversation lifecycle check reads only the local binding.
- The trial grant lot is not expired at conversion; it lapses on its date. The hire's lot is a separate period credit on a
  subscription account. The trial spend cap, planner state and pass are untouched.
- Billing selects the converted trial as the customer's latest ACTIVE or EXPIRED trial for that agent type, not by the
  `fromTrialId` BP validated. With `end_hire_enabled` off the legacy branch converts every ACTIVE trial of the tenant.
- `trial_end_hire_enabled` is in no settings file, so it is off by default: `fromTrialId` is ignored and no link or carry-over
  happens. (C, source only; a Founder override may differ.)

**Memory (V).**
- Copied: eligible `context_facts` of the trial relationship, excluding Google-derived facts and OBSERVED facts older than 30
  days, written with writer `PLATFORM` with provenance, evidence, observation date and expiry; `source_ref` is not persisted;
  retraction markers are carried and still effective. Observation-pipeline facts are not copied.
- Linked by reference only: PREVIEW and PLAN ids (the source scan takes the 200 newest declarations before filtering, so a
  noisy trial hid 57 of 103 previews in a test), lesson ids, and the
  continuity pieces PUZZLE, PROFILE, PLAN, GOALS (read-only projection capped at 200).
- **Nothing dereferences the references.** The only consumers are the continuity HTTP read, package fit, goal confirmation and
  the trial-hire check. The employed loop reads the hire relationship's own `context_facts`, goals, offers, workstreams and
  lessons; carried references are not read, and goals and offers are empty until created in the hire scope.
- The hire's conversation is new, so profiling piece states start empty. The skill sees the carried facts; no code was found that
  skips induction questions because of them. A direct hire starts with empty facts, piece states and lessons; a trial hire
  differs only by the carried fact rows.
- A first hired turn additionally needs a reasoning reservation, which needs the loop switch (off by default) and a hire lot
  that exists only when wallet authority is not LEGACY and a package is pinned.

**Purge (V).** A daily hosted service (when `TrialEnd:Enabled`) takes RETAINED rows past `retain_until`, 50 at a time. A trial
with a link becomes HIRED and is kept; otherwise relationship erasure and the preview-purge SQL function run and the row becomes
PURGED, on separate connections (a failure between them is retried next run).

**O.** No conversion, carry-over or first hired turn has been observed. **Q.** Tested: validation, carry-over by reference,
idempotent retry, return within retention, purge, continuity read, Billing conversion and late payment. Untested: the carry-over
failure path, crash between link and carry, concurrent double-confirm, converted-trial crowding, the trial lot after conversion,
the first hired turn's mandate and reservation, the `fromTrialId` mismatch, and any runtime reader of carried references.

### 12.4 Inference succeeds, then settlement fails

Three money paths (section 9). For each failure class: content, reservation, owner of recovery.

**Path A, trial model pass (PR reserves and settles the wallet).** Reserve key `uuid5(relationship, turn_id:spend)`; settle and
release keys derive from the reservation and the amount. PR to Billing timeout 15 s, no retry. Customer content is returned even
when settlement fails.
| Class | Content | Hold | Recovery |
|---|---|---|---|
| Thrown exception or timeout on the PR settle or release | Returned | Stays RESERVED; the port swallows the error and ignores the false return | None; the docstring claim "billing's own expiry returns it" is false for wallet reservations |
| Non-2xx: 409 (changed amount or already resolved) | Returned | Not a stuck hold: the reservation is already terminal, so the later call's cost is unrecorded (404 and 5xx were not produced by the real routes; they take the same `status_code == 200` branch) | None |
| AIR or BP evidence settle fails (for example actual above ceiling) | Model text withheld; AIR stores UNRESOLVED | PR settles the whole reserve (540 or 70) then raises a timeout; customer gets rules-based or declared wording | Settled at the reserve, an upper bound; never corrected |
| Lost response, Billing committed | Returned | SETTLED at the actual amount (9 paise in the test), not stuck; replay with the same amount returns the stored receipt, a different amount gets 409 | Idempotent; nothing retries it |
| PR bridge times out at 12 s while AIR completes | AIR result may be stored COMPLETED but is not released | PR settles the reserve | None |
| Partial commit | Billing settle is one transaction (entry, balance derived by query); a log may claim SETTLED on a rolled-back transaction (telemetry is emitted before commit) | The cross-service gap is PR settle versus AIR and BP evidence, two calls | None |
| Uncertain provider outcome | Withheld or fallback | SETTLED at the whole reserve (540 or 70): a recorded charge for exposure, over-recording; never UNKNOWN | Only `GENERATION_IDEMPOTENCY_BINDING_CONFLICT` keeps the hold (RESERVED, deliberate, warned) |
| Billing outage on the next reserve | Planner shows the owner the cap line (`BUDGET_SPENT`, "still learning"); reader and composer fall back silently | No reserve, so no model call | None |
Replay safety: a replayed turn finds the pass consumed or the hold not RESERVED, gets no pass, PR releases at 0 (409, swallowed);
no second model call and no double charge. Reservation expiry of 900 s is used only by the proof route.

**Path B, AIR governed generation (BP reserves and settles through allowance, mirrored to the wallet).** BP to Billing timeout 10
s, no retry; AIR to BP 15 s, no retry. Reserve is 8192 + 2048 units of `MODEL_GENERATION`. After the provider returns, BP commits
its local row then calls Billing settle; Billing settles allowance, allocation and wallet mirror in one transaction. If the
settle fails or Billing returns non-2xx, AIR withholds the content and saves UNRESOLVED without text; it does not release once
the provider has started; PR signals `reconciliation.required` and the customer gets no text. Lost response: replay is safe if
state, actual units and evidence match. Partial commit: BP's local commit and the Billing settle are not atomic; only
`ReconcileAsync` heals it, and its only trigger is the participant endpoint, with no scheduled caller. Recovery: the allowance
sweeper only when `DMA_RESERVATION_EXPIRY_ENABLED` is on (default off; `expires_at` is NULL when off, so nothing expires).

**Path C, employed loop allowance.** BP reserves one `professional_reasoning_turn` unit (5-minute lifetime). PR settles nothing at
Billing (in-memory holder, reports `reasoningSpend` in the terminal event); BP's event worker calls `CloseAsync` (settle
`min(units, held)` or release). A close that throws or gets non-2xx is swallowed with a warning; ingestion has already set
`RuntimeTerminal`, so the worker never retries; the hold stays RESERVED and the content is unaffected. A dispatch failure after
reserve releases the hold; if PR actually ran, the later close finds a non-RESERVED hold and that turn is never billed
(under-charge).

**Exposure and concurrency (V).** Stuck 540-paise holds refuse the next reserve after 14 in T1, 22 in T2, 29 in T3 and 37 in
T4; 14 stuck T1 holds hold 7,560 paise against about 126 paise of real cost (Q: diag batch 2); the refusal shows no message to
the owner in T1 to T3. 540 is eight times the largest call the binding can cost (66 paise). Path B additionally: an owner
`RuntimeError` (for example "Workload credential is not yet available") after the provider answered is outside the handler's
caught exceptions, so nothing is stored, the claim is taken and the reservation stays RESERVED; when BP later reconciles to
SETTLED, the withheld content is never restored (settled cost with permanently unavailable text). Path C: a thrown close is a
stuck hold; a dispatch failure followed by a completed run is unbilled consumption. Three different states must not be
confused: a stuck hold (over-restriction), unrecorded real spend (under-recording) and unbilled consumption. Business Platform
cost is never below PR's and at most 1 paise above across the token pairs tested. 12 concurrent ledger reserves and 30 concurrent
route reserves never over-reserve. A trial reserve is refused unless reserved + settled + new is within the cap (20,000 paise) and
the released tranche (T1 40% = 8,000 paise). One hold is at most 540 paise; stuck holds reduce availability, not the spend
bound. Reserves take a per-relationship advisory lock and `SELECT ... FOR UPDATE` on the account row.

**O.** Four 409s left 4 x 540 = 2,160 paise of unmeasured settlements on 31 Dec; composer settles are about 7 paise after the
fix; 68 reads settled 5 to 19 paise against 540 reserved; open holds 0 after the run. No observed settle failure after a
successful inference. Provider spend is unconfirmed.
**Q.** Ledger settle replay, changed-amount conflict, unknown retains hold; reserve replay and cap; uncertain outcome settles at
reserve and conflict keeps hold; AIR unknown outcome. Untested: Billing settle returning non-200 or timing out with the hold
asserted, BP evidence settle failing, the 12 s bridge, commit rollback, concurrent reserves on Postgres, BP commit then Billing
failure, a failing `CloseAsync`, and any recovery of a stuck wallet hold.

### 12.5 Emergency stop during professional execution

**Trigger (V).** Web forwards only `contractId`. `StopAsync` lets any active participant stop. The service inserts the BP latch
and commits; an insert trigger takes the shared advisory lock and writes `employment_dispatch_stops`, so the fence is live before
any CE call. It then sends the non-terminal executions to CE with a 200 ms gRPC deadline and no retry. On timeout or
RpcException it records a reconciliation signal and returns 503; the latch stays LATCHED and the relationship stays Active, but
the database fence already blocks new work. On CE success the latch becomes EVIDENCE_CONFIRMED and the relationship is
committed as StoppedEmergency under row locks.

**CE (V\*).** One transaction writes the dispatch-stop row and the evidence event. It then signals Temporal per session, but the
Temporal client is optional and not registered in CE's `Program.cs`, and CE receives no Temporal setting in Terraform; when
the client is null every session is reported pending. Pending arises only when executions are in flight; with none a no-client
CE lets the stop complete. Confirmed (Q: diag batch 1): with executions in flight BP receives "pending", throws the
reconciliation-pending exception (HTTP 503), the latch stays LATCHED, the relationship stays Active, the fence row exists and
every retry stays pending while CE has no client. A missing interruption capability is therefore not a completed stop. A parallel stop in PR's `routers/emergency_stop.py`
writes CE only, with no BP latch.

**Prevention of new execution (V).**
- Fenced: BP send (latch checked at entry and again just before start), BP reconciliation and runtime-event ingest, AIR
  generation claim, lookup, dispatch begin, release and save (under the lock), PR dispatch through `authorize_execution`, BP
  model reservation (CE `CONVERSATION_MODEL_RESERVATION`), WhatsApp enqueue, lease and worker begin-dispatch, WhatsApp inbound,
  scheduler and proactive wakes, and the trial planner (`gate.stopped` ends the turn).
- CE `ValidateAction` fences only `CONVERSATION_EXECUTION`, `CONVERSATION_MODEL_RESERVATION` and `TRIAL_MODEL_PASS_RESERVATION`,
  reading without the advisory lock.
- Not fenced: adapter and tool calls inside a running turn. The employed loop and the trial planner read the mandate snapshot
  flag and an in-process adapter barrier; `AgentRuntimeAdapterGateway.emergency_stop` has no caller in `src`, so that barrier is
  never set in production. `timeline_for_run`, which builds the timeline with CE checks before and after the provider call, has
  no non-test caller found.
- Trial model resolve checks only the pass's own stored `stopped` flag (no pre-provider re-check); the employed path has three
  re-checks through `authorize()`. The trial planner does not see a Business Platform stop mid-turn: a 4-step run made 4 model
  reserves (540 paise) and 3 observation reserves (100 paise) after the stop landed (Q: diag batch 1).

**Interruption of in-flight execution (V).** No code cancels the AIR provider call or the HTTP request to AIR. The conversation
workflow marks the execution STOPPED and cancels its activity with TRY_CANCEL (cancellation reaches the activity on heartbeat),
but CE's own signal is not sent (above); PR signals Temporal only at a dispatch boundary where it sees STOPPED.

**Suppression of results (V).** AIR `save` takes the lock first, so a result after a stop raises
`EmploymentDispatchStoppedError`, is not stored and surfaces as HTTP 423 `GENERATION_STOPPED`; the workflow drops late events;
timeline and scheduler results after a stop are recorded as HALTED; BP ingest refuses events after a stop; a BP send after the
stop records a STOPPED execution. WhatsApp: `BeginDispatchAsync` commits DISPATCHING and the provider send then runs without a
lock, but the provider adapter re-checks the latch three times after dispatch begins (the last just before the HTTP call for a
customer route), so only the interval from the last check to the provider response is unfenced (source-level; the worker itself
has no check).

**Settlement of incurred cost (V\* for the first point).**
- A stop landing between AIR `reserve` and `begin_dispatch` raises `EmploymentDispatchStoppedError`, a `RuntimeError` that is
  not in the handler's caught exceptions (`ValueError, OSError, TimeoutError, httpx.HTTPError`), so the reservation is neither
  released nor settled; no conversation-reservation sweeper was found, so it stays RESERVED until reconciled.
- A stop after the provider starts: the gateway settles actual tokens before the post-call `authorize()`, then the text is
  discarded (HTTP 423, nothing stored). Settlement remains permitted after a stop. A discarded trial call is charged the full
  reserve (540 or 70 paise) because PR treats any non-200 from AIR, including 423, as unresolved; PR's wallet and AIR/BP's
  allowance can both charge one discarded call.
- The timeline does not release a spend reserved before its second barrier check halts the step.
- Billing has no stop awareness; a halted call's cost has no stop-specific owner.

**Restoration of authority (V\* for the dispatch fence).** Release needs the employer role, portal Tier-4 authentication at most
5 minutes old, the string `RELEASE_EMERGENCY_STOP`, a justification, and the originating stop's evidence and correlation ids;
target state Active or Paused; it records evidence and a history row. It changes only relationship state: the latch table allows
only LATCHED and EVIDENCE_CONFIRMED with DELETE revoked, `employment_dispatch_stops` has INSERT and SELECT grants and no UPDATE or
DELETE, and no code removes rows. Every latch and dispatch-stop check therefore keeps refusing after release, so a restored
Active relationship does not regain dispatch (Q: diag batch 1). The latch, the dispatch-stop row and `StoppedAt` (a third
refusal indicator) all persist. No runtime login can update or delete the row; the table owner role `ce_owner` can, and no
source does. Release from the pending-stop state is an ordinary Active to Paused transition with the release flag, with the
latch still LATCHED. Halted work is discarded and not resumed; a stop retry after release is rejected as evidence reuse, so a
second real emergency cannot use the stop path. The Web has no release route, only the generated client.

**Races (V).** The advisory lock serialises BP latch, CE and AIR claims: a claim, dispatch, save or ingest either commits before
the stop or sees it. Outside the lock: the provider call, the WhatsApp send and the CE `ValidateAction` read. Latch written but
CE fails: customer protected by the fence, evidence pending. CE's 200 ms BP deadline with a channel per call missed on a cold
first call in a test (CE's own budget is 100 ms); production cold-start exposure is unverified. Executions created after the CE execution snapshot are missing from
the CE session list but still blocked by the fence.

**Configuration (C).** BP has `ConstitutionalEngine__GrpcUrl`; PR has `TEMPORAL_ADDRESS` in Demo only; BP `Temporal__Host` in
Demo only; CE has no Temporal setting. `TrialPassInferenceOwner` carries a comment that the CE fence "does not apply" to trial,
which contradicts CE's own action list.

**O.** No in-flight stop behaviour observed; only a web route test and the presence of the header in the UI.
**Q.** Tested: latch and CE outage, stop-commit races, advisory-lock admission across restart, execution targeting, fence
resilience (persistence after restart, not after release), CE latency with mocked Temporal, AIR lock before claim and save (mock),
PR stop revocation and scheduler dispatch, release authorisation. Untested: stop during a live provider call, latch clearing after
release, CE `ValidateAction` stop denial, the WhatsApp check-to-send window, reservation release when a stop lands between
reserve and begin_dispatch, and stop against a deployed CE with no Temporal client.

### 12.6 Renewal (not traced)

Provider webhook, BP receiver, Billing lifecycle credits the next period lot. Implemented; not traced in this revision.

### 12.7 Diagnostic confirmation of sections 12.1 to 12.5 (characterisation tests, unchanged code)

Four batches of deterministic Docker tests ran against `b2c9970d3` (147 new tests, all passing; no paid inference; real Postgres
where stated in the records). Their confirmed findings and corrections are **folded into 12.1 to 12.5 above** (marked Q with
the batch), and one bounded check of the goal-status contradiction is in 12.3 (repository and Demo evidence kept apart). This
section is kept as the change record and the list of what the tests did not exercise. Each record holds the per-scenario
tables, source references and commands: `validation/evidence/wc236/diag-batch1-stop-release.md`,
`diag-batch2-settlement-failure.md`, `diag-batch3-trial-to-hire.md`, `diag-batch4-profiling-conversation.md`,
`goal-status-verification.md`. Tests are selected by file name `test_wc236_diag_*` and `Wc236Diag*`. Pre-existing fixed-date
test failures are recorded separately in `preexisting-fixed-date-test-failures.md`. Status: Q (tested).

**Change record: corrections to 12.1 to 12.5**

| Section | Corrected statement |
|---|---|
| 12.1 | An unreadable stop signal ends the turn with a "paused" line before the adapter. Any other `before_turn` failure silently drops the planner, reader and composer together and changes the wording. The planner can observe only targets declared on an earlier turn. Messages of one relationship are not serialised: overlapping turns run in parallel, the second re-binds the first's mandate and repeats a question the first answered, and the turn that finishes last owns the stored state. After the owner's first answer the open tranche is T2 (12,000 cumulative), not T1. Each accepted step is gate-checked twice. |
| 12.3 | The link key is the hire relationship, so two hires validated before either links can both link to the same trial with a full copy each. A non-COMPLETED repeat after a partial carry fails with `FROM_TRIAL_ALREADY_CONVERTED` against its own link, so a partial carry is not healed by this path and "carry done" is never recorded. Starvation needs 25 converted trials ahead of an expired one. The preview scan takes the 200 newest declarations before filtering. Carried SAID facts are rewritten with writer `PLATFORM`. |
| 12.3 authority | The mandate resolver requires goal status `ACTIVE`; the repository schema constraint refuses that value and nothing writes it, so on the repository schema no goal can satisfy the resolver, direct hires included (`GOAL_NOT_VERIFIED`). Payment is captured and activation runs before any readiness read, so a hire that cannot answer is already charged. Whether a deployed view or other path supplies such a goal was not enumerated; Demo's constraint was read on 1 January 2027 and is identical to the repository (`goal-status-verification.md`). |
| 12.4 | An uncertain provider outcome leaves the trial hold SETTLED at the full reserve (540 or 70), not held; neither case becomes UNKNOWN. Only a binding conflict keeps a hold. A 409 on settle means the hold was already terminal, so the later cost is unrecorded. A lost reply after commit is SETTLED at the actual amount. A thrown close or release is a stuck hold. A dispatch failure followed by a completed run is unbilled consumption. An owner `RuntimeError` after the provider answered escapes the generation handler: nothing stored, claim taken, reservation left RESERVED. Healing settlement through reconcile never restores withheld content. |
| 12.5 | Pending arises only when executions are in flight. Release in the pending state is an ordinary Active to Paused transition with the latch still LATCHED. After a valid release the latch, the dispatch-stop row and `StoppedAt` all persist; a second emergency cannot use the stop path. The WhatsApp provider adapter re-checks the latch three times after dispatch begins; only the interval from the last check to the provider response is unfenced. The trial model pass settles the full reserve for any non-200 including 423, and two ledgers can both charge one discarded call. The trial planner does not see a Business Platform stop mid-turn (a run made 4 model reserves and 3 observation reserves after it landed). |

**Confirmed quantities.** Ten-message profiling replay: 74 model calls (56 planner, 9 reader, 9 composer), 38 no-op OBSERVE steps,
474 paise settled against 56,250 paise reserved, 1,545 Business Platform calls. Stuck 540-paise holds refuse the next reserve
after 14 in T1, 22 in T2, 29 in T3 and 37 in T4; 14 stuck T1 holds hold 7,560 paise against about 126 paise of cost. 540 is 8
times the largest call the binding can cost (66 paise). Concurrent reserves (12 on the ledger, 30 on the route) never
over-reserve. Business Platform cost is never below PR's and at most 1 paise above.

**Stage influence in the trial turn (tested).**

| Stage | Verdict |
|---|---|
| Planner | Decorative or redundant. Five planner behaviours, a raising model and a mid-turn stop gave byte-identical replies; it writes no fact the next turn reads; its model input carries nothing from the previous step; it matters only through OBSERVE with a target, for one first-contact sentence. |
| Reader | Decisive; its next-piece hint is advisory. |
| Adapter | Decisive. |
| Composer | Decisive in permission, redundant when it echoes the draft. |
Real-model behaviour was not measured (scripted answers only), so this states what the code lets each stage change, not quality.

**Not exercised by the tests:** the Business Platform settle and reconcile path on Postgres, the full acquisition continuation
and paid activation end to end, Constitutional Engine `ValidateAction` on Postgres, the real WhatsApp send, Demo's schema and
switch state, real latencies, and row-level security (tests used a superuser). Carry-over into the hired turn and the employed
route for a hired profiling turn remain unobserved.

## 13. Assessment frame (enduring)

For any capability, report the six-term status from section 0. Defects are one of three classes, never mixed:
architectural deficiency (the design is wrong), incomplete integration or activation (the design is right and not wired or
published), or competency debt (the skill's professional quality is unqualified). The current assessment by that frame is a
dated record.

## 14. References to dated records (not duplicated here)

| Record | Holds |
|---|---|
| `validation/evidence/wc235/trial-route-architecture-trace.md` | Trial dispatch history and the WC-188 and WC-225 origins |
| `validation/evidence/wc235/skill-execution-architecture-assessment.md` | Route classification, competing implementations, switch and environment reads, CE evaluation counts |
| `validation/evidence/wc235/adr070-and-professional-response-analysis.md` | ADR-070 and `PROFESSIONAL_RESPONSE` |
| `validation/evidence/wc235/s46-interrupted-run-diagnosis.md`, `qx1-closure-record.md` | Interrupted run, costs, reservation purposes, QX-1 budget breach |
| `work-contracts/WC-236-*` | Proposed dispositions and the discrepancy register |
| `validation/evidence/wc229/wc229-implementation-progress.md` | Living implementation register for WC-229 |

Scope notes on the dated records, so they are not over-read: the CE evaluation counts (zero `CONVERSATION_MODEL_*` and 1,327
trial model-pass evaluations) cover only the 14-day window on Demo and only what was recorded in CE; they show which
evaluation kinds ran in that window, not that no other path can run. The earlier six-way route count was an investigation
classification; the code shows one dispatch path with branches and layers (section 5).

## 15. Unverified areas (consolidated)

Runtime comparison of admitted artefact digest with the running image; enforcement of the named model policy; owner of L5/L6
construction; which capability and assignment files runtime reads; conversation-loop approval and verifier wiring; learning
write path; CE fail-open or fail-closed behaviour and revocation callers; how BP applies Founder overrides to its own settings;
proactive scheduler; identity and mandate table inventory; outbox atomicity; promotion order across environments; roles of
`identity-edge`, `temporal` and `auth-redis`; whether the employed `FIRST_PICTURE` operation completes through `AdapterCall`
(no tool-result loop found); whether a Billing credit-guard preflight runs per trial reserve; renewal (12.6).

Not resolvable from source (database or runtime state): Founder switch overrides, the live admission record, the priced value of
the reasoning unit, provider spend, and whether any of the source-derived failure consequences in 12.3 to 12.5 occur on Demo.
Each needs a read-only runtime query or a test, and none has been run.

## 16. Golden source and change control

This document is the golden source of what WAOOAW has built. Rules:

1. **Locate before searching.** Any office reads the relevant section here and the engineering map before searching the tree
   for how a cross-core behaviour works (`.github/copilot-instructions.md` engineering-map rule; `TRACEABILITY-PROTOCOL.md`
   pre-code reading step 2a).
2. **Update in the same change.** A pull request that changes behaviour described in sections 2 to 12 updates this document in
   the same pull request: the section, its status term (section 0), and the registered assets (section 17).
3. **Evidence stays dated and separate.** Incident and run evidence lives in `validation/evidence/` and is referenced here, not
   copied (section 14). A claim that no test exercises is stated as such.
4. **Intent and implementation are not merged.** Intent comes from accepted ADRs and work contracts; this document records
   implementation, integration, effective configuration, observation and qualification.
5. **Proposals do not enter as facts.** A proposed disposition (for example a WC-236 story) is referenced from the work
   contract, never written here as built behaviour.
6. **Asset registry is checked.** `tests/pipeline/test_architecture_asset_registry.py` fails when a registered asset is missing
   or a test file carries an `Architecture-Asset:` tag that section 17 does not register.

## 17. Registered architecture assets (reusable tests)

Characterisation tests written for the WC-236 diagnostics (147 tests, passing against `b2c9970d3`). Each asserts the current
behaviour and carries its prediction and invariant. They are reusable assets: when the named story lands, convert the
assertion to the desired behaviour instead of writing a new test. Select by file name (pytest runs with strict markers):
Python `-k wc236_diag`; .NET `--filter "FullyQualifiedName~Wc236Diag"`. Database-backed tests read `WC236_DIAG_DATABASE_URL`
(Python) or `WC236_DIAG_NPGSQL` (.NET); each creates and drops its own database or schema. Commands are in the evidence records.

| Section | Finding | Story | Test file | Evidence record |
|---|---|---|---|---|
| 12.1 | F4, F5 | S2 | `tests/professional-runtime/test_wc236_diag_profiling_harness.py` | `diag-batch4-profiling-conversation.md` (shared harness of the profiling diagnostics) |
| 12.1 | F4, F5 | S2 | `tests/professional-runtime/test_wc236_diag_profiling_turns.py` | `diag-batch4-profiling-conversation.md` |
| 12.1 | F4 | S2 | `tests/professional-runtime/test_wc236_diag_profiling_influence.py` | `diag-batch4-profiling-conversation.md` |
| 12.1 | F5 | S2 | `tests/professional-runtime/test_wc236_diag_profiling_concurrency.py` | `diag-batch4-profiling-conversation.md` |
| 12.3 | F1, F9 | S2 | `tests/business-platform.Tests/Wc236DiagConversionAuthorityTests.cs` | `diag-batch3-trial-to-hire.md`, `goal-status-verification.md` |
| 12.3 | F9 | S2 | `tests/business-platform.Tests/Wc236DiagConversionPostgresTests.cs` | `diag-batch3-trial-to-hire.md` |
| 12.3 | F9 | S2 | `tests/billing-engine/test_wc236_diag_conversion_billing.py` | `diag-batch3-trial-to-hire.md` |
| 12.3 | F9 | S2 | `tests/professional-runtime/test_wc236_diag_conversion_memory.py` | `diag-batch3-trial-to-hire.md` |
| 12.4 | F6, F7 | S5 | `tests/professional-runtime/test_wc236_diag_settlement_trial.py` | `diag-batch2-settlement-failure.md` |
| 12.4 | F6 | S5 | `tests/ai-runtime/test_wc236_diag_settlement_air.py` | `diag-batch2-settlement-failure.md` |
| 12.4 | F6, F7 | S5 | `tests/business-platform.Tests/Wc236DiagSettlementTests.cs` | `diag-batch2-settlement-failure.md` |
| 12.5 | F8 | S9 | `tests/professional-runtime/test_wc236_diag_stop_release_pr.py` | `diag-batch1-stop-release.md` |
| 12.5 | F8 | S9 | `tests/ai-runtime/test_wc236_diag_stop_release_air.py` | `diag-batch1-stop-release.md` |
| 12.5 | F8 | S9 | `tests/business-platform.Tests/Wc236DiagStopReleasePostgresTests.cs` | `diag-batch1-stop-release.md` |
| 12.5 | F8 | S9 | `tests/constitutional-engine.Tests/EmergencyStop/Wc236DiagEmergencyStopTemporalTests.cs` | `diag-batch1-stop-release.md` |
