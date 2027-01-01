# WAOOAW As-Implemented Reference Architecture

Status: DRAFT for Founder review. One reference document for what is built. It is not the intended design and it is not a
status report.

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
| Constitutional Engine (.NET, gRPC) | Evidence records, authority licences, emergency stop events, evaluator verdicts | `ConstitutionalService`: RecordEvidence, ValidateAction, Grant/RevokeAuthorityLicense, EvaluatePolicy, TriggerEmergencyStop, RecordErasure, QueryEvidenceRecords |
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
- **Emergency stop:** CE `TriggerEmergencyStop` with `EmergencyStopEvent`; the stop state lives in
  `constitutional.employment_dispatch_stops`. AIR's generation store checks it on lookup and claim and raises
  `EmploymentDispatchStoppedError`, a fail-closed barrier on that path. BP relationship and channel controllers expose stop
  controls. End to end stop from Web to effect on an in-flight turn: UNVERIFIED.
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
- **Reservation outcomes differ by caller.**
  - Trial planner (`trial_planner_runtime.py`): no reservation means no model call; a tool refusal is zero actual; the hold is
    released with the actual cost in `finally`, except the deliberate `keep_hold` path for uncertain or reused outcomes, which
    keeps the hold.
  - AIR (`conversation_generation.py`): an error after a permit and before the provider starts releases the permit; once the
    provider starts, an uncertain outcome is `UNRESOLVED` and is not released in that path; `SPEND_CAP_REACHED` is a failed
    refusal; provider usage invokes the settle callback.
  - Recovery: the allowance sweeper expires overdue allowance reservations; there is no automatic recovery of a kept trial
    wallet hold (stated in `trial_planner_runtime.py`).
- **Pricing:** two calculations exist (AIR result versus PR per-million rates). The authority and reconciliation between them is
  UNVERIFIED as an architectural rule.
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
3. Runtime overlay: PR has a platform-switch client, and AIR `RuntimeSwitches` overlays live values over its environment
   configuration, polling BP every 15 seconds.

Consequence: for a switch that a core overlays, an environment value is not the effective value. Which keys each core overlays
is **UNVERIFIED** except as cited. Effective values on Demo are dated findings (section 14).

**Channels.** WhatsApp enters through BP with separate identities, secrets and telemetry per environment; callback acceptance
and dispatch are off in the cited Terraform. Billing carries the WBE spend endpoint.

## 12. End-to-end scenarios

Each step states how far it is established. "Observed" refers to recorded Demo evidence listed in section 14.

| Scenario | Path | Established |
|---|---|---|
| A. Trial turn | Web, BP conversation, PR router, trial induction, reader and planner and composer passes each through BP trial pass, AIR generation, Billing reserve and settle, CE trial-pass evaluation | Observed end to end on Demo |
| B. Hire turn | Web, BP, PR router, employed loop, context read, reasoner pass with composed L1 to L4, governance gate, adapter operation, verify | Implemented in parts; not observed; composer prerequisites are data (section 4) |
| C. Trial to hire | Trial status and end-hire in BP, hire confirmation, payment webhook to Billing lifecycle, carry-over links, continuity projection | Read side implemented; write sequence and carry-over behaviour UNVERIFIED |
| D. Emergency stop | Web or BP control, CE `TriggerEmergencyStop`, stop record, AIR barrier, PR real-work barrier | Barrier code implemented; end to end UNVERIFIED |
| E. Renewal | Provider webhook, BP receiver, Billing lifecycle credits next lot | Implemented; observed on Demo UNVERIFIED |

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
write path; CE fail-open or fail-closed behaviour and revocation callers; end to end emergency stop; hire write-side sequence
and carry-over semantics; wallet hold recovery beyond the sweeper; pricing authority between AIR and PR; switch keys each core
overlays; proactive scheduler; identity and mandate table inventory; outbox atomicity; promotion order across environments;
roles of `identity-edge`, `temporal` and `auth-redis`.
