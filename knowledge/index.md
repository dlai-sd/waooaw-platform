# Knowledge Claim Index

**Produced by:** Constitutional Analyst (Sprint 001)
**Date:** 2026-07-07
**Work Contract:** WC-001
**Total Claims:** 98 ratified · **ADRs:** 72 · **CCT inventory:** 82 declared / 82 centrally catalogued / no unified 72/72 run · **Last Updated:** 2026-12-17

---

## By Type

### LAW — 11 claims
Constitutional first principles. Source: Constitution and GENESIS. Cannot be contradicted by architecture or implementation.

| ID | Statement |
|---|---|
| C-001 | Human override is absolute and architecturally guaranteed |
| C-002 | Trust earned through observable evidence (First Law) |
| C-003 | Authority licensed through constitutional evidence (Second Law) |
| C-004 | Capability, Trust, and Authority are three independent systems |
| C-005 | Three-Ledger Model — three owners, never merged |
| C-006 | Doctrine of Institutional Independence |
| C-007 | No evidence deleted or modified — append-only |
| C-008 | Constitutional Chain — lower artifacts must not contradict higher |
| C-031 | No significant architectural decision without an ADR |
| C-032 | Implementation may not create architecture — gaps escalate upstream |
| C-033 | Phase Gate passage is constitutionally binding — no skipping |

---

### CONFIRMED — 3 claims
Ratified Constitutional Precedents (CPs). Binding on architecture.

| ID | Statement | Source Precedent |
|---|---|---|
| C-009 | Pre-employment rights visibility is a constitutional obligation | CP-001 |
| C-010 | Proposed state is a first-class institutional concept | CP-002 |
| C-011 | Scope-boundary confirmation is mandatory and distinct from approval | CP-003 |

---

### EMPIRICAL — 7 claims
Direct observations from cases or RED_TEAM audit. Neutral, no inference.

| ID | Statement | Source |
|---|---|---|
| C-012 | Rights visibility influenced Dr. Mehta's hiring decision | Case 001 |
| C-013 | Customer independently invented shadow authority trial | Case 001 |
| C-015 | Creative voice mismatch was primary rejection criterion | Case 002 |
| C-017 | Review-before-execute was incoherent for trading | Case 003 |
| C-019 | Emergency Stop deterministic latency makes PAAS constitutional | Case 003 |
| C-021 | Founder amendment authority unchecked (CRITICAL) | RED_TEAM Attack 001 |
| C-022 | Professional Identity is institutionally dependent (CRITICAL) | RED_TEAM Attack 003 |

---

### HYPOTHESIS — 4 claims
Supported by case evidence, not yet cross-validated. May be contradicted by future cases.

| ID | Statement | Confidence | Needs |
|---|---|---|---|
| C-014 | Shadow authority trial is convergent natural customer behavior | 70% | Case 002/003 cross-validation |
| C-016 | Creative Standard Profile is a constitutional document | 80% | Healthcare/Legal cross-validation |
| C-018 | PAAS is the constitutionally coherent model for millisecond-scale professions | 90% | One additional high-velocity professional domain |
| C-020 | Absolute time guarantee required for human override in high-velocity contexts | 90% | Same cross-validation as C-018 |

---

### ARCHITECTURAL_IMPLICATION — 10 claims
Derived from CONFIRMED or LAW claims. These authorize specific architectural decisions.

| ID | Statement | Authorizes |
|---|---|---|
| C-023 | Evidence First — Constitutional Engine records before success returned | ADR-001 (gRPC synchronous protocol) |
| C-024 | Emergency Stop ≤250ms hard architectural guarantee | ADR-004 (Azure SignalR) |
| C-025 | PAAS is a first-class execution model | ADR-005 (PAAS session isolation) |
| C-026 | Three-ledger separation enforced at database level | ADR-003 (JWT + RLS), Data Architecture |
| C-027 | Constitutional Audit Ledger append-only at database level | ADR-011 (no destructive migrations on constitutional schema) |
| C-028 | Proposed state is a first-class enum in the evidence schema | Data Architecture — evidence schema design |
| C-029 | Scope-boundary confirmation is a distinct record type | Data Architecture — audit record schema |
| C-030 | Decision Space is the single architectural primitive | Enterprise Architecture — core domain model |
| C-034 | Employment lifecycle: Evaluation, Active, Suspended, Terminated states | Enterprise Architecture — employment domain model |
| C-035 | Runtime Universality — all scenarios on one codebase, zero code changes | Professional Runtime architecture |

---

## By Status

| Status | Count | IDs |
|---|---|---|
| RATIFIED | 98 | C-001 through C-101 (gaps: C-087, C-092, C-093) |
| DRAFT | 0 | — |

---

## C-036 through C-067 — All RATIFIED (compact index)

*Detailed claim files: `knowledge/claims/C-NNN.md`*

| ID | Type | Statement (condensed) | Ratified |
|---|---|---|---|
| C-036 | CONFIRMED | Agent requires declared skills — no ad-hoc task execution | 2026-07-09 |
| C-037 | CONFIRMED | Business KPI primacy — agent measures success by customer outcome | 2026-07-09 |
| C-038 | LAW | Pro-rata billing on pause/terminate — constitutional right, not policy | 2026-07-09 |
| C-039 | CONFIRMED | Conversational config — natural language must always be a path | 2026-07-09 |
| C-040 | LAW | Domain specialisation obligation — agent must be genuinely domain-specific | 2026-07-09 |
| C-041 | LAW | Every MCP tool call governed by Decision Space — default deny | 2026-07-09 |
| C-042 | LAW | Vocabulary Mandate — no technical data to low-literacy customers | 2026-07-09 |
| C-043 | CONFIRMED | Financial authority ceiling — agent cannot spend above customer-set limit | 2026-07-09 |
| C-044 | CONFIRMED | Synthetic Approval — all approvals via CE, no simulated approvals | 2026-07-09 |
| C-045 | CONFIRMED | LLM inference is professional judgment — not data retrieval | 2026-07-09 |
| C-046 | CONFIRMED | RAG retrieval is professional knowledge access — not search | 2026-07-09 |
| C-047 | LAW | AI Execution Loop — every skill runs the 5-step loop (SENSE/RETRIEVE/REASON/ACT/RECORD) | 2026-07-09 |
| C-048 | LAW | Information Non-Exploitation — agent's expertise used only for customer benefit | 2026-07-09 |
| C-049 | LAW | Honest Limitation Disclosure — agent must say when it cannot deliver | 2026-07-09 |
| C-050 | LAW | Strategic Cognition Obligation — agent plans beyond immediate task | 2026-07-11 |
| C-051 | LAW | Resource transparency and quality-preserving resource boundaries; routing savings are projections, not measured office results | 2026-07-11 |
| C-052 | CONFIRMED | Context Fidelity + SEBI Isolation + Creative Fingerprint Uniqueness | 2026-07-11 |
| C-053 | LAW | Signal Intelligence Layer — proactive signal detection (SIL) | 2026-07-12 |
| C-054 | LAW | Skill Intelligence Router — cross-skill capability awareness (SIR) | 2026-07-12 |
| C-055 | LAW | Campaign Coherence Obligation — all content serves the campaign | 2026-07-12 |
| C-056 | LAW | Ad Spend Transparency — customer sees every rupee spent | 2026-07-12 |
| C-057 | LAW | AI Agency Standard — WAOOAW DMA operates as a constitutional AI agency | 2026-07-12 |
| C-058 | LAW | Video Brief Primacy — brief before credits; concept before generation | 2026-07-12 |
| C-059 | LAW | Implementation Traceability — every code line traces to IB item + constitutional claim | 2026-07-13 |
| C-060 | LAW | Minor Student Protection — highest data tier; no camera; no commercial contact to student | 2026-07-13 |
| C-061 | LAW | Content Safety Scan — mandatory CSAM/explicit content gate before store/deliver | 2026-07-13 |
| C-062 | PLATFORM_SECURITY | AI Security — prompt injection defence; Decision Space cannot be bypassed by conversation | 2026-07-13 |
| C-063 | PRIVACY | Data Minimisation — PII detection and redaction; agents never solicit unnecessary PII | 2026-07-13 |
| C-064 | INSTITUTIONAL_IDENTITY | Three-Human Institution — Yogesh/Sujay/Ojal are the only humans; all else = WAOOAW AI Agent — [function] | 2026-07-18 |
| C-065 | PLATFORM_INTEGRITY | SDLC Separation of Duties — Author ≠ Reviewer ≠ Deployment Confirmer (Article VII for software) | 2026-07-18 |
| C-066 | PLATFORM_INTEGRITY | Autonomous Development Authorization Tiers — 4 tiers: 0=emergency / 1=Sujay / 2=Sujay+IB / 3=Yogesh | 2026-07-18 |
| C-067 | PLATFORM_INTEGRITY | Blue-Green + Cost-Constrained Deployment — ₹10k/env/month ceiling; blue deactivated ≤30min after green verified | 2026-07-18 |
| C-068 | SECURITY | Steward interface cryptographically separated from customer platform at every layer — not discoverable via any customer session | 2026-07-18 |
| C-069 | PLATFORM_INTEGRITY | Platform constitutional compliance self-monitoring — Self-Improvement Analyst raises Skill Proposal within 24h of degradation trigger | 2026-07-18 |
| C-070 | PLATFORM_INTEGRITY | Constitutional DNA inheritance mandatory for all agents — Evidence First, CE.ValidateAction, C-049 escalation, trust ledger contribution | 2026-07-18 |
| C-071 | PLATFORM_INTEGRITY | Quality is a constitutional obligation, not a project phase — mandatory gates, no skipping | 2026-07-18 |
| C-072 | PLATFORM_INTEGRITY | Every line of code must conform to WAOOAW Quality Framework (tests/QA-STRATEGY.md) | 2026-07-18 |
| C-073 | PLATFORM_INTEGRITY | Testing obligation for all platform modules implementing constitutional principles | 2026-07-18 |
| C-074 | ARCHITECTURAL_CONSTRAINT | On-the-fly MCP Provisioning — new domains served without deployment cycles via mcp_registry | 2026-07-19 |
| C-075 | COMMERCIAL | White-label reseller model — agency wholesale (₹899-1,299/seat) + customer retail billing via own MBM/MCC | 2026-07-19 |
| C-076 | PLATFORM_INTEGRITY | 90% Minimum Code Coverage Obligation — all platform services (CE/BP/PR/AIR/Web/scripts) must maintain ≥90% line coverage on unit tests; non-compliance blocks PR merge at Gate 1 | 2026-07-22 |
| C-077 | PLATFORM_INTEGRITY | Development Tooling Cost Ceiling — autonomous development agent token spend ≤ ₹5,000/month; zero-cost execution is default; paid models require explicit Founder authorization per sprint | 2026-07-23 |
| C-083 | ARCHITECTURAL_CONSTRAINT | Emit-Transport-Listen — every agent must emit structured signals at each significant action boundary | 2026-07-24 |
| C-084 | ARCHITECTURAL_CONSTRAINT | Step Dependency Ordering — step N+1 must not execute if step N produced FAIL/HALT/ERROR signal | 2026-07-24 |
| C-085 | ARCHITECTURAL_CONSTRAINT | Idempotency Obligation — before executing any step with external side effects, check for existing SUCCESS signal | 2026-07-24 |
| C-086 | PLATFORM_INTEGRITY | Pre-Execution Simulation Obligation — before any LLM code generation task runs for the first time, SIM-PL-002 with verdict PASS must exist; no LLM call without prior simulation | 2026-07-24 |
| C-088 | OBLIGATION | No WAOOAW agent may be offered to any customer in trial, demo, or live until it has a declared Agent Billing Profile (ABP); unprofiled agents must not be activatable | 2026-07-30 |
| C-089 | OBLIGATION | Final customer-facing price for any WAOOAW product must never fall below the platform cost floor; Markup Engine enforces minimum margin before any invoice is generated | 2026-07-30 |
| C-090 | LAW | A customer's subscription price may not increase during an active subscription period without explicit Founder authorization and customer notification (grandfather pricing) | 2026-07-30 |
| C-091 | OBLIGATION | Every cost incurred by WAOOAW in delivering any service must be recorded in the Thread Catalog; Thread Catalog is the single source of truth for all cost attribution | 2026-07-30 |
| C-094 | OBLIGATION | Every WAOOAW agent specification must declare compliance with the current Agent Base Spec version; agents below current version must not be published to customers | 2026-07-30 |
| C-095 | OBLIGATION | Every new WAOOAW platform service or component must have an EA-produced Code Skeleton before any implementation sprint fires (EA Skeleton Standard) | 2026-07-30 |
| C-096 | OBLIGATION | Before any sprint task executes in the autonomous pipeline, the Environment Contract must be validated; missing dependencies halt the sprint before LLM tokens are spent | 2026-07-31 |
| C-097 | OBLIGATION | Any sprint task implementing a function performing financial computation must have a corresponding CCT that validates the arithmetic to 6 decimal places | 2026-07-31 |
| C-098 | OBLIGATION | The platform software architecture must enforce the EA Skeleton Standard at the compile gate; skeletons missing from src/ block the sprint before code generation | 2026-07-31 |
| C-099 | OBLIGATION + ARCHITECTURAL_CONSTRAINT | Every WAOOAW agent must declare a Decision Consequence Map classifying all consequential decisions as DETERMINISTIC_REQUIRED or CONSISTENT_SUFFICIENT; DETERMINISTIC_REQUIRED decisions require independent verification before commit | 2026-08-04 |
| C-100 | SECURITY_OBLIGATION | Every WAOOAW HTTP service MUST NOT combine allow_origins=["*"] with allow_credentials=True; wildcard origin requires allow_credentials=False; credentials require explicit origin allowlist (OWASP A05) | 2026-08-04 |
| C-101 | LAW | Every digital professional and every customer touchpoint must be AI-native: the agent decides what to observe, ask and do next from evidence within its Decision Space; asks only what it cannot observe; states ranges with basis, never single-number promises; speaks the customer's language; learns from outcomes and corrections; keeps the customer in command with explicit confirmation of irreversible, costly or customer-facing acts; treats untrusted content as data; goes beyond the obvious with evidence. Measured by the six tests and ten rules of the AI-Native Standard | 2026-12-17 |

---

## Internal Platform Agents

| Agent | Type | Status | Spec |
|---|---|---|---|
| Platform IT Expert | Internal development | RATIFIED | `architecture/reference/agents/platform-it-expert-agent.md` |
| Self-Improvement Analyst | Internal intelligence | RATIFIED 2026-07-19 | `architecture/reference/agents/self-improvement-analyst-agent.md` |
| Platform Operations | Internal operations | RATIFIED | `architecture/reference/agents/platform-operations-agent.md` |
| Reasoning Sprint Analyst | Internal intelligence | RATIFIED 2026-08-04 — Activation Gate PASS (v1.4) | `architecture/reference/agents/reasoning-sprint-analyst-agent.md` |

---

## By Source

| Source | Claims Produced |
|---|---|
| Constitution CONSTITUTION.md | C-001 through C-008 |
| GENESIS.md | Contributes to C-008 (Constitutional Chain) |
| PRECEDENTS.md CP-001 | C-009 |
| PRECEDENTS.md CP-002 | C-010 |
| PRECEDENTS.md CP-003 | C-011 |
| PRECEDENTS.md ECI-001 | C-030 |
| Simulation Case 001 | C-012, C-013, C-014 |
| Simulation Case 002 | C-015, C-016 |
| Simulation Case 003 | C-017, C-018, C-019, C-020 |
| RED_TEAM.md | C-021, C-022 |
| Derived (ARCH_IMPL) | C-023 through C-030 |

---

## Cross-Reference: Claims that directly authorize architecture decisions

This section is for the Enterprise Architect. These claims are the constitutional basis for the architecture already documented in `architecture/` and `adr/`.

| Architecture Decision | Constitutional Authority |
|---|---|
| gRPC synchronous protocol for Constitutional Engine (ADR-001) | C-023 (Evidence First), C-002 (First Law) |
| OpenAPI spec-first (ADR-002) | C-008 (Constitutional Chain — interface before implementation) |
| JWT tenant_id for multi-tenancy (ADR-003) | C-005 (Three-Ledger), C-026 (DB-level enforcement) |
| Azure SignalR Emergency Stop (ADR-004) | C-024 (≤250ms guarantee), C-001 (human override absolute) |
| PAAS session isolation (ADR-005) | C-025 (PAAS first-class model), C-018 (PAAS hypothesis) |
| Keycloak identity broker (ADR-008) | C-009 (CP-001: rights visibility — customer must identify before rights are shown) |
| Constitutional Audit Ledger append-only (ADR-011 migration rule) | C-027, C-007 |
| Evidence state machine (Data Architecture) | C-028 (Proposed enum), C-029 (ScopeBoundaryConfirmation record) |
| Core domain: Decision Space as primitive | C-030, C-014 (ECI-001) |
| Provider Registry — runtime-configurable per-tenant credential routing (ADR-042) | C-041 (tool authorization), C-003 (authority licensed), ADR-014 (secret management) |
| Constitutional Tool Gateway as shared library — non-bypassable external call entry (ADR-042) | C-041, C-059 (traceability), C-031 |
| Skill Runtime in PR / Skill Catalog in BP — 4+1 service mesh (ADR-043) | C-036 (Skills are constitutional units), C-041 |
| Constitutional Audit Trail Sink — WORM INSERT-only schema (ADR-044) | C-059 (Traceability), C-027 (append-only audit), C-007 (no evidence deleted) |
| Proof/Payload decoupling — DPDPA Right-to-Erasure without destroying proof (ADR-044) | C-078 (personal data protection), C-059 |
