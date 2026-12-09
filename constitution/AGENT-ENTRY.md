# WAOOAW Agent Entry Point

**Read this file first. It routes you to exactly what you need. Do not scan the full repository.**

**All offices and agents:** [AI Resource Governance](../standards/AI-RESOURCE-GOVERNANCE.md)
applies to every execution: cheapest qualified route, deterministic/reuse first, compact context,
quality-preserving escalation, and usage/outcome disclosure. It does not grant execution authority.

On occupying any office, emit one bold `Model recommendation:` line per
[section 2.1](../standards/AI-RESOURCE-GOVERNANCE.md#21-office-activation-model-notice).
Do not assume Auto is free or claim an office assignment switches the client's model.

**Roadmap and planning:** [ROADMAP.md](../ROADMAP.md) is the only roadmap and progress record
(Founder Resolution FR-006). Strategy is platform-led, DMA-proved. Do not propose, plan or start work
that is not assigned by a Work Contract without reading it. Any change to iterations, order, scope or
reserved Work Contract numbers (WC-168 to WC-173) needs the Founder's written approval first.

**Feature flags, per-environment values, staff roles/sign-in, WhatsApp visitor flow:** follow
[Platform Settings And Access Policy](../standards/PLATFORM-SETTINGS-AND-ACCESS-POLICY.md)
(WC-137). Config is data per environment, never code; do not invent another mechanism.

---

**Tests, validation gates, pre-checks, CI run time:** follow
[CI Validation Speed Policy](../standards/CI-VALIDATION-SPEED-POLICY.md) (IB-139). Cheap checks gate
expensive ones; Postgres tests use the pooled helper; reuse evidence only by exact input digest.

## ⛔ IMPLEMENTATION GATE — READ BEFORE ANYTHING ELSE

```
CURRENT PLATFORM PHASE: IMPLEMENTATION
  → G5 CLEAR. Autonomous sprint execution authorized.
  → Implementation gate: confirmed per session (semi-autonomous mode).

AUTONOMOUS_HALT: false
```

---

## Current Platform State (updated each session)

```
Version:    1.45.0  |  Gate: G5 CLEAR  |  Epoch: 1 — Foundation  |  Phase: IMPLEMENTATION
Last update: 2026-12-09 — WC-205 Agent Workbench Repaint: Who Am I, Our Business With Account Connections, Goals, Performance, And A Name Of The Customer's Choice delivered
Latest completed sprint: WC-205 — Agent Workbench Repaint: Who Am I, Our Business With Account Connections, Goals, Performance, And A Name Of The Customer's Choice (PR #712 merged as 0942d64630)
Latest recorded Work Contract: WC-205 — Agent Workbench Repaint: Who Am I, Our Business With Account Connections, Goals, Performance, And A Name Of The Customer's Choice (merged PR #712)
Constitutional Claims: 97 RATIFIED (gaps C-087/C-092/C-093) | ADRs: 60 recorded
Agents (customer): DMA v3.1 gate-pass (Founder-approved through v3.0); Trading v1.8, Agri v2.8, Tutor v1.1 gate-pass records without current-version Founder approval; none customer-proven
Agents (internal): Platform IT Expert · Steward Assistant · Self-Improvement Analyst · Platform Operations · RepoNav (INST-014)
CCTs: 82 institutionally declared and 82 centrally catalogued; no unified 72/72 run
Web: Next.js App Router — WC-078 public acquisition + WC-077 identity foundations merged
Three Humans: Yogesh Khandge (Founder) · Sujay Khandge (Business Growth) · Ojal Khandge (Ethics Officer)
Company: DLAI Satellite Data (OPC) Pvt Ltd | CIN: U62090PN2024OPC230499 | GSTIN: 27AAKCD8188R1ZH
```

## Sprint Dashboard (mandatory check for autonomous agents)

```
Sprint Dashboard Issue: https://github.com/dlai-sd/waooaw-platform/issues/7
  → Current sprint status, open PRs, and Founder actions needed
  → Every autonomous sprint run updates this issue automatically
  → Agents: check this issue at session start. If label = founder-action-needed,
    surface it to Yogesh before doing anything else.

Azure infrastructure:
  Tenant ID:       0471534c-1bbe-40ab-ae65-3f721b62582c
  Subscription ID: 2ed11839-6a0f-4eaa-bd94-44ca96ff5d84
  Resource Group:  waooaw-dev-rg (Central India)
  Key Vault:       waooaw-dev-kv (all runtime secrets stored here, fetched via OIDC)
  App Registration: waooaw-platform-sp (Client ID: ccd13909-d004-4340-aa26-990a00bed9c0)
```

**Open Constitutional Blockers:** None

**Active Founder Resolutions:**
- FR-001 (CS Agents) · FR-002 (Trial) · FR-003 (Learning IP) · FR-004 (Teams — deferred)
- **FR-005 (Skill 14 WAOOAW Self-Marketing — AUTHORIZED: ₹5k/month, 50+ diverse customers)**
- **FR-006 (Single roadmap, 2026-11-24): `ROADMAP.md` is the only roadmap; platform-led, DMA-proved; deviation needs Founder approval; one sizable PR per iteration**

**CRITICAL before Trading implementation:** `TRADING/EXECUTION/ESCALATION_DECISION` is BREAKING — Founder must acknowledge before Trading sprint begins.

**Customer Agent Lifecycle Evidence:**
- **DMA v3.1** — Activation Gate PASS; Founder approval recorded through v3.0; not customer-proven.
- **Trading v1.8** — Activation Gate PASS recorded; FA-005 authorized the escalation protocol only, not v1.8; no current-version Founder approval or customer proof.
- **Agricultural Advisor v2.8** — Activation Gate PASS recorded; no current-version Founder approval or customer proof.
- **Private Tutor v1.1** — Activation Gate PASS recorded; standalone review and Founder approval not recorded; NOT ACTIVATED.
- **Platform IT Expert v1.3.6** — supersedes Platform IT Expert v1.3.5. Skills 1–17 ACTIVE; Skill 17 Governed Cloud Delivery Engineering activated by FA-049. Operational controls require the WC-108 four-identity and four-tier model: no image build for ordinary story edits, disposable mounted-source focused execution, bounded milestone checks, and one final qualification per immutable candidate. The WC-106 catalog path, exact-container preflight, deterministic-first token efficiency, Docker Azure CLI proof where applicable, and commit-bound C-059/C-065 preparation remain mandatory without changing Decision Space. Direct Docker commands remain diagnostic and cannot create authoritative evidence. Skill activation does not itself grant cloud, deployment, spend, DNS, Production, or Work Contract authority.
- **Steward Assistant v1.0** — APPROVED. ops.waooaw.ai entry (C-068). Always FRONTIER (ADR-028).
- **Self-Improvement Analyst v1.0** — APPROVED. C-069. Prompt improvement pipeline.
- **Platform Operations v1.0** — DRAFT; EA review and Founder approval pending; NOT ACTIVATED.
- **Test Champion v1.0** — INST-015 CHARTERED; capability-development candidate with Docker-only CI campaign; Activation Gate and observed quality blockers pending; NOT ACTIVATED.

**Key constitutional claims C-068 → C-075:**
- C-068: Steward Access Isolation (ops.waooaw.ai, 3-account OAuth allowlist)
- C-069: Platform Self-Improvement (Self-Improvement Analyst loop)
- C-070: Constitutional DNA (3 instincts — inherited by every agent)
- C-071: Quality Framework (7 layers — Layer 1 CCTs through Layer 7 Chaos)
- C-072: Coding Standards (5 dimensions per language)
- C-073: Constitutional Annotations (@constitutional in source, CCT-TR-01)
- C-074: On-the-Fly MCP Provisioning (09-mcp-registry.sql, no deployment cycles)
- C-075: White-Label Reseller (agency commercial model, 10-reseller-agency.sql)
- **C-076: 90% Minimum Code Coverage Obligation (all services ≥90% line, unit tests, blocks PR merge)**

**Claims C-059 → C-067 (previously new, now ratified):**
- C-059: Implementation Traceability | C-060: Minor Student Protection (LAW) | C-061: Content Safety (LAW)
- C-062: AI Security (OWASP LLM Top 10) | C-063: Data Minimisation | C-064: Three-Human Institution
- C-065: SDLC Separation of Duties | C-066: Authorization Tiers | C-067: Blue-Green + Cost Ceiling

**Founder Actions Outstanding (P0):** See `security/FOUNDER-ACTIONS.md` — FA-001 to FA-021+
- **FA-021** (GCP Vertex AI SA key) — needed for Sprint 015 AI Runtime integration tests and test/demo env. NOT required for Sprint 011–014 (infrastructure, CE, BP, PR — use mocks)
- **FA-002** (Meta BM verification) — START NOW: 2-4 week lead time for WhatsApp/DMA
- **FA-005** (Trading ESCALATION_DECISION ack) — 5 min, unblocks Trading sprint
- **Azure SP + GitHub Secrets** — blocks ALL CI/CD from running

---

## Office Routing — Read ONLY what your office needs

**Conditional delivery lookup for every office:** When a task asks what a WC or PR delivered, search
only that identifier in `SPRINT-REGISTRY.md`, then open the exact Work Contract if scope or acceptance
detail is required. Do not read the full registry or scan `work-contracts/` during bootstrap.

| Office / Agent | Read | Skip entirely |
|---|---|---|
| **Runtime Professional** | This file + Work Contract + [COMPONENT-QUICK-REF.md](../architecture/reference/COMPONENT-QUICK-REF.md) + [ADR-INDEX.md](ADR-INDEX.md) + engineering-standards.md | Full ORGANIZATION.md, full ADRs, knowledge/claims/, simulation/ |
| **Enterprise Architect** | This file + WC + [ADR-INDEX.md](ADR-INDEX.md) + knowledge/index.md + architectural-drivers.md + design-principles.md | Full individual ADRs, ORGANIZATION.md, simulation/, src/ |
| **Solution Architect** | This file + WC + [ADR-INDEX.md](ADR-INDEX.md) + [COMPONENT-QUICK-REF.md](../architecture/reference/COMPONENT-QUICK-REF.md) + architecture/reference/ (all) | knowledge/claims/, simulation/, ORGANIZATION.md in full |
| **Data Architect** | This file + WC + [COMPONENT-QUICK-REF.md](../architecture/reference/COMPONENT-QUICK-REF.md) + architecture/reference/data/ + ADR-011, ADR-003 | Other ADRs, ORGANIZATION.md, simulation/ |
| **Platform Architect** | This file + WC + [ADR-INDEX.md](ADR-INDEX.md) + architecture/reference/security/ + docker-compose.yml + ADR-027 | knowledge/claims/, ORGANIZATION.md, simulation/ |
| **Security Architect** | This file + WC + architecture/reference/security/ + ADR-003, ADR-007, ADR-008, ADR-014 full + [ADR-INDEX.md](ADR-INDEX.md) | knowledge/claims/, simulation/, src/ |
| **Business Architect** | This file + WC + knowledge/claims/ (all) + knowledge/index.md + knowledge/confidence-register.md + GENESIS Part 01 | simulation/ (cases), architecture/, src/, ORGANIZATION.md in full |
| **Constitutional Analyst** | This file + WC + CONSTITUTION.md + GENESIS.md + simulation/PRECEDENTS.md + simulation/ (cases) + RED_TEAM.md | architecture/, src/, knowledge/ (you produce it) |
| **Product Owner** | This file + INSTITUTIONAL_BACKLOG.md + PROJECT_STATE.md + ORGANIZATION.md (office charters) | architecture/, src/, knowledge/claims/, simulation/ |
| **Platform Delivery Tracker** | This file + INSTITUTIONAL_BACKLOG.md + PROJECT_STATE.md + GitHub Issues | Everything else — read-only |
| **WAOOAW AI Agent — Platform IT Expert** | [.github/agent-context/office-platform-it-expert.md](../.github/agent-context/office-platform-it-expert.md) + assigned Work Contract + selected Skill section + touched engineering files/tests; ADR/claim sections only when named by the task | Full agent spec, full ADR index, full GEOM/ORGANIZATION, unrelated workflows, knowledge/claims/, simulation/, legal/ |
| **WAOOAW AI Agent — Legal** | This file + legal/ (all 5 documents) + knowledge/claims/C-060.md + C-061.md + C-063.md | architecture/, src/, simulation/, agent specs |
| **Program Management Office** | This file + pmo/PROGRAM-PLAN.md + constitution/PROJECT_STATE.md + constitution/INSTITUTIONAL_BACKLOG.md + work-contracts/ (active WCs only) + security/FOUNDER-ACTIONS.md | architecture/ (detailed), src/, knowledge/claims/, simulation/, constitution/CONSTITUTION.md full |
| **Operations Management / Customer Success** | This file + standards/INCIDENT-MANAGEMENT-POLICY.md + standards/CHANGE-MANAGEMENT-POLICY.md + standards/RELEASE-MANAGEMENT-POLICY.md + pmo/PROGRAM-PLAN.md §6 (SLA/OLA) + constitution/PROJECT_STATE.md | architecture/, src/, knowledge/claims/, simulation/ — read operational artefacts only |
| **Goal Orchestrator** | This file + active Work Contract + constitution/GEOM.md + standards/GOAL-ORCHESTRATOR-VNEXT-STANDARD.md + compressed INST-013 charter | Full architecture, src/, knowledge/claims/, and simulation/ unless a material owner contribution explicitly requires routing |
| **WAOOAW AI Agent — Test Champion** | This file + active Goal/GOA + test-champion-agent.md + CI workflow + approved contracts and raw evidence for the campaign | Production implementation and unrelated customer/domain records |

---

## Key File Map (where things live)

```
Architecture
  Context / Containers / Domain model   architecture/reference/{context,containers,domain-model}.md
  Component specs                       architecture/reference/components/{service-name}.md
  Agent specs (customer + internal)     architecture/reference/agents/{agent-name}-agent.md
  API contracts (REST)                  architecture/reference/api-specs/{service}.openapi.yaml
  API contract (gRPC)                   architecture/reference/proto/constitutional_service.proto
  Data architecture                     architecture/reference/data/{ledger-design,evidence-schema}.md
  Security architecture                 architecture/reference/security/{security-architecture,threat-model}.md
  Prompt library                        architecture/reference/prompts/
  Skill dependency register             architecture/reference/skill-dependency-register.md
  Component quick-reference             architecture/reference/COMPONENT-QUICK-REF.md
  ADR quick reference                   adr/ADR-INDEX.md  ← read this before individual ADRs
  Individual ADRs                       adr/ADR-NNN-*.md  (ADR-001 to ADR-049)
  Engineering standards                 architecture/reference/engineering-standards.md

UX & Brand
  Constitutional UX Vocabulary (spec)   architecture/reference/ux/constitutional-ux-vocabulary.md
  Suresh portal walkthrough             architecture/reference/ux/suresh-portal-walkthrough.md
  Brand assets (logos, preview)         architecture/reference/ux/brand/
  Logo dark-bg conversion script        scripts/convert-logos-dark.py

Legal
  Privacy Policy (DPDPA 2023)           legal/privacy-policy.md
  Terms of Service                      legal/terms-of-service.md
  Refund Policy                         legal/refund-policy.md
  Cookie Policy                         legal/cookie-policy.md
  Grievance Policy                      legal/grievance-policy.md

Constitutional
  Backlog + gate status                 constitution/INSTITUTIONAL_BACKLOG.md
  Session state                         constitution/PROJECT_STATE.md  ← read for full briefing
  Work Contract + PR delivery index     SPRINT-REGISTRY.md  ← search exact WC/PR only; do not read in full
  Bootstrap protocol                    constitution/BOOTSTRAP.md
  Office charters + C-064 naming        constitution/ORGANIZATION.md
  Quick-start cards (per office)        .github/agent-context/office-{name}.md

Knowledge
  Constitutional claims (97 ratified)   knowledge/claims/C-001.md through C-100.md
  Claim index + summary                 knowledge/index.md
  Architectural drivers (AD-001–028)    knowledge/architectural-drivers.md
  Design principles (DP-001–025)        knowledge/design-principles.md
  Confidence register                   knowledge/confidence-register.md
  Business capabilities                 knowledge/business-capabilities.md

Steward Interface
  Steward web entry point (C-068)       ops.waooaw.ai (hidden URL — Google OAuth, 3 accounts)
  Steward agent spec                    architecture/reference/agents/steward-assistant-agent.md
  Steward interface design              architecture/reference/steward-interface.md

Operations & Standards
  Goal Orchestrator vNext standard       standards/GOAL-ORCHESTRATOR-VNEXT-STANDARD.md
  PMO program plan                      pmo/PROGRAM-PLAN.md
  Incident Management Policy            standards/INCIDENT-MANAGEMENT-POLICY.md  (pending — ITSM)
  Change Management Policy              standards/CHANGE-MANAGEMENT-POLICY.md    (pending — ITSM)
  Release Management Policy             standards/RELEASE-MANAGEMENT-POLICY.md   (pending — ITSM)

Implementation (repository baseline v1.44.0; deployment/customer proof tracked separately)
  Source code                           src/{service-name}/
  CCT framework                         tests/constitutional/README.md + tests/constitutional/{service}/
  Infrastructure init                   infrastructure/postgres/init/*.sql
  Keycloak realm                        infrastructure/keycloak/
  Container Apps scaling                infrastructure/container-apps/scaling-rules.yaml
  Dev environment                       docker-compose.yml + .env.example
  Blue-green deployment script          scripts/blue-green-deploy.sh
  Dev JWT script                        scripts/get-dev-token.sh

GitHub Operations
  Issue templates                       .github/ISSUE_TEMPLATE/
  PR template                           .github/pull_request_template.md
  CI pipeline                           .github/workflows/ci.yaml  (C-059 gate + CodeQL + OWASP)
  Deploy application                    .github/workflows/deploy.yaml  (sole manual entry)
  Emergency deployment halt             Pending integration in deploy.yaml  (C-001)
  Post-deploy verification              .github/workflows/environment-deployment-verification.yaml  (C-065 + auto-rollback)
  CODEOWNERS                            .github/CODEOWNERS  (all paths require @dlai-sd)

Security
  Founder action list                   security/FOUNDER-ACTIONS.md  (FA-001 to FA-021+)
  Security headers                      security/SECURITY-HEADERS.md
```

---

## The Three Facts Every Agent Must Know

**Fact 1 — Constitutional Engine is gRPC only, never exposed externally.**
All services call CE via gRPC. CE does not expose REST. CE is internal-only.

**Fact 2 — Evidence First is not optional.**
Every governance event must call CE.RecordEvidence() and receive OK before the calling service returns success. CCT-EF-01 and CCT-EF-02 verify this in every environment.

**Fact 3 — tenant_id comes from JWT, never from request body.**
The JWT middleware extracts tenant_id and stores it in HttpContext. The EF Core interceptor calls `SET LOCAL app.tenant_id` before every query. PostgreSQL RLS enforces isolation from there. An agent that accepts tenant_id from a request body has created a security vulnerability.
