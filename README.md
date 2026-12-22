# WAOOAW Platform

> **Ways Of Working for the Autonomous World**
>
> An institution that enables businesses to employ autonomous digital professionals under constitutional governance.

---

## Roadmap (single source)

```
Roadmap:           ROADMAP.md is the only roadmap and progress record. Read it before proposing or starting work that is not assigned by a Work Contract.
Strategy:          Platform-led, DMA-proved
Current iteration: Iteration 1 (WC-168), implementation in progress
Deviation rule:    Any change to iterations, order, scope or Work Contract numbers (WC-168 to WC-173 are reserved) needs the Founder's written approval.
```

## Platform Status

```
Version:              v1.45.0 — state as of 2026-12-23: WC-211 delivered (PR #739 merged as c40fe8f28a)
Epoch:                1 — Foundation
Constitutional Claims: 98 ratified (gaps at C-087/C-092/C-093) | ADRs: 74
Customer Agents:      DMA v3.1 gate-pass (Founder-approved through v3.0) · Trading v1.8 / Agri v2.8 / Tutor v1.1 gate-pass records without current-version Founder approval · none customer-proven
Internal Agents:      5 — Platform IT Expert (16 active + 1 proposed skill, §2.4 Pipeline-First Rule) · Steward Assistant · Self-Improvement Analyst ·
                          Platform Operations · RepoNav (AVD-001 v1.0 RATIFIED — INST-014)
Gates:                G5 CLEAR
Phase:                IMPLEMENTATION — latest delivered WC-211 · in progress WC-226 (+14 earlier)
Infrastructure:       Azure live — waooaw-dev-kv (Key Vault) · OIDC auth · Sprint Dashboard: Issue #7
Monitoring:           Sprint Dashboard: github.com/dlai-sd/waooaw-platform/issues/7
Web:                  Next.js App Router — WC-078 public acquisition + WC-077 identity foundations merged
CCT inventory:        82 institutionally declared · 82 centrally catalogued · no unified 72/72 run
Sprint Registry:      SPRINT-REGISTRY.md — 217 Work Contracts recorded · 158 with merged-PR evidence · 59 without
Agent references:     Current state=PROJECT_STATE.md · WC/PR coverage=SPRINT-REGISTRY.md · services=COMPONENT-QUICK-REF.md · decisions=ADR-INDEX.md
Company:              DLAI Satellite Data (OPC) Pvt Ltd · CIN: U62090PN2024OPC230499 · Pune, India
Stewards:             Yogesh Khandge (Founder) · Sujay Khandge (Business Growth) · Ojal Khandge (Ethics Officer)
```

### What "Implementation Phase" Means (2026-07-27)

The platform has entered full autonomous implementation. The Autonomous Sprint Agent runs every 3 hours,
generates production-grade code, reviews its own PR, merges, and advances to the next sprint — without human intervention.

```
Last sprint:     WC-211 — DMA Mesh Decision Record And Build Packs, Batch 2
Sprint status:   DONE — 2026-12-21 · PR #739 merged as c40fe8f28a
Next work:       constitution/PROJECT_STATE.md → Next Authorized Action · Production apply/activation prohibited
Sprint registry: SPRINT-REGISTRY.md
```

### Autonomous Codegen Pipeline (built 2026-07-27, groomer added 2026-07-30)

12-item industry-grade pipeline now active. See `standards/AUTONOMOUS-PIPELINE-STANDARD.md` for full spec.

| Capability | Implementation |
|---|---|
| Phase-gated generation | Skeleton → Logic → Test with compile gate between each |
| Self-healing advisor | New CS error codes auto-classified via Haiku + committed to main |
| Failure taxonomy routing | 17 C# error families (CS0101–CS8629) + Python/Terraform/TypeScript |
| Learning cache | Successful retry fixes cached; re-used before LLM fallback |
| **Multi-stack compile gate** | **ruff inside retry loop (Python); sqlfluff (SQL); yamllint (YAML); hcl2 (TF); biome (TS) — ADR-038** |
| **Ruff violation classifier** | **ANN201/ANN001/B017/B006/F841 → combined fix instruction (all violations, not just first)** |
| **Lint-violations cache** | **sprint-context/lint-violations.json: first occurrence writes; subsequent runs see it in SYSTEM slot** |
| USING_MAP injection | Type→namespace index injected every prompt — prevents CS0246 |
| Forbidden API list | Known non-existent methods blocked in every LLM prompt |
| Cost-aware tiering | Skeleton pass → Haiku; Logic/CCT → Sonnet (10× cost reduction) |
| Canary-file validation | First file compiled in isolation before batch proceeds |
| Branch freshness | Sprint branch always rebuilt from latest main on clean start |
| Stop-loss economics | LLM retry skipped if advisor confidence < 30% |
| False spec-gap prevention | Diagnosable build failures routed to cascade, not GitHub issues |
| Fail-fast gate | Pre-run preflight checks all prerequisites before any LLM call |
| **Sprint Groomer** | **groom_sprint.py: WC table + EA skeleton → SubTaskDefs via Haiku (ADR-036)** |

**Decision gate: autonomous pipeline vs. Copilot session** → `standards/AUTONOMOUS-VS-COPILOT.md`

---

## 1. The Problem

Every business — a dental clinic in Pune, a cotton farmer in Vidarbha, a salaried trader in Mumbai, a parent in Bangalore — needs professional help that costs less than a full-time hire, works 24/7, and can be trusted with real decisions.

Today's AI tools are not trustworthy professionals. They have no governance. They do not know when to stop. They cannot prove what they did or why. They exploit the customer's lack of domain knowledge to appear capable when they are not. They have no constitutional obligation to the customer's outcome — only to generating plausible text.

The result: businesses either hire expensive humans or accept ungoverned AI that they cannot trust with anything consequential.

**WAOOAW solves this with a constitutional employment model for AI professionals.** Every agent operates under a written constitution, a verified Decision Space, an Evidence First obligation, and an Emergency Stop that works in ≤250ms. Every action the agent takes is evidence-backed, auditable, and honest about its limitations.

---

## 2. Vision

> A world where a small dental clinic in Viman Nagar has the same quality of digital marketing professional as a hospital chain — not because they can afford the same salary, but because they hired the same constitutional AI professional.

**WAOOAW** is an institution, not a software product. The software is the embodiment; the institution is the enduring asset. Every agent on the platform is designated **WAOOAW AI Agent — [Profession]**, carries the same constitutional obligations, and is governed by the same 97 ratified claims regardless of domain.

The three human stewards — Yogesh (Founder), Sujay (Business Growth & Prompt Intelligence), Ojal (Ethics Officer) — govern the institution. They do not build software. They ratify claims, approve agents, review quality, and ensure the constitutional promise to customers is kept.

→ `constitution/CONSTITUTION.md` · `constitution/GENESIS.md` · `constitution/ORGANIZATION.md`

---

## 3. The Solution

### 3.1 Constitutional Employment Model

A customer does not "use a chatbot." They hire a **WaooaW Expert** — a constitutionally governed digital professional with a declared Decision Space, published skills, honest limitation disclosures (C-049), and a non-exploitation pledge (C-048). The employment contract defines exactly what the agent can and cannot do. The Constitutional Engine enforces this on every action.

```
Customer hires WaooaW Expert Dental Marketing
  → Decision Space locked (19 authorized skills, no others)
  → CE.ValidateAction called before every MCP tool execution
  → Evidence First: every action recorded before returning success
  → Emergency Stop: ≤250ms from customer command to session frozen
  → Monthly Business Review: agent proves its value to the customer
```

### 3.2 The Four WaooaW Experts (Customer-Facing Agents)

| Agent | Customer | Business goal | Primary channel |
|---|---|---|---|
| **WaooaW Expert Digital Marketing** (DMA v2.9) | Dr. Mehta, dental clinic; Sana, beauty artist | +20% patient bookings; +30% enquiries | Instagram, Facebook, WhatsApp, Google Business |
| **WaooaW Expert Trading Advisor** (v1.7) | Rahul, salaried F&O trader | Consistent risk-managed NIFTY returns | Web portal (PAAS — pre-authorized execution) |
| **WaooaW Expert Agricultural Advisor** (v2.7) | Suresh, cotton farmer, Vidarbha | Better price timing; weather loss prevention | WhatsApp voice (Marathi, Hindi, Telugu) |
| **WaooaW Expert Private Tutor** (v1.0) | Priya's child, Class 8 CBSE | Geometry + Maths improvement | Web whiteboard; parent reports via WhatsApp |

→ `architecture/reference/agents/digital-marketing-agent.md`
→ `architecture/reference/agents/trading-agent.md`
→ `architecture/reference/agents/agricultural-advisor-agent.md`
→ `architecture/reference/agents/private-tutor-agent.md`

### 3.3 The Three Basic Instincts (C-070 — Constitutional DNA)

Every agent on the platform — customer-facing or internal — inherits three constitutional instincts. These are not features; they are the genetic code of every WAOOAW agent.

**Instinct 1 — Follow the Constitution**
CE.ValidateAction before every MCP tool call. Evidence First before every world-state change. Emergency Stop always reachable in ≤250ms. All 73 claims bind every agent unconditionally.

**Instinct 2 — Improve Itself**
Every session produces quality signals. C-049 escalations feed the Self-Improvement Analyst (C-069). Prompt updates accepted automatically via DB versioning. Grade A required in every environment before deployment.

**Instinct 3 — Autonomous and Trust-Based Execution**
Sessions run in durable Temporal workflows. Trust score earned through observable evidence (C-002). After 30 sessions at trust ≥ 0.95: Tier 0 autonomy within that customer's Decision Space. CE.ValidateAction still runs — autonomy expands the scope, not the constitutional gate.

→ `architecture/reference/agents/CONSTITUTIONAL_DNA.md` · `knowledge/claims/C-070.md`

---

## 4. Design Approach

### 4.1 Constitutional Governance Architecture

The platform is governed by a layered constitutional hierarchy:

```
CONSTITUTION.md (17 Articles — immutable)
    ↓
GENESIS.md (engineering operating system)
    ↓
97 Ratified Claims (C-001 to C-100, with reserved gaps — the rules in machine-readable form)
    ↓
29 ADRs (architectural decisions derived from claims)
    ↓
Agent Specifications (Constitutional DNA Section 0 mandatory in every spec)
    ↓
Source Code (C-073 @constitutional annotations on every constitutional function)
    ↓
Runtime Evidence (constitutional.audit_records — append-only, C-007)
```

No step may be skipped. No implementation may contradict a higher layer.

→ `knowledge/claims/` · `adr/ADR-INDEX.md` · `architecture/reference/TRACEABILITY-PROTOCOL.md`

### 4.2 Four-Core-Service Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│  Customer (Browser / WhatsApp)                                  │
└──────────────────────────┬──────────────────────────────────────┘
                           │
              ┌────────────▼────────────┐
              │   Business Platform     │  .NET 9 · REST · Port 5001
              │   (BP)                  │  Employment, billing, auth
              └────────────┬────────────┘
                    gRPC   │     gRPC
         ┌─────────────────▼──────────────────┐
         │   Constitutional Engine (CE)        │  .NET 9 · gRPC · Port 5002
         │   ValidateAction · RecordEvidence   │  INTERNAL ONLY
         │   EmergencyStop · 6 CCT evaluators  │  C-041/043/048/049/051/062
         └─────────────────┬──────────────────┘
                           │
              ┌────────────▼────────────┐
              │  Professional Runtime   │  Python 3.12 · FastAPI · Port 5003
              │  (PR)                   │  PAAS sessions · Temporal workflows
              │                         │  WebSocket Emergency Stop
              └────────────┬────────────┘
                           │
              ┌────────────▼────────────┐
              │     AI Runtime (AIR)    │  Python 3.12 · FastAPI · Port 5004
              │                         │  Provider Selection Engine (ADR-029)
              │  Gemini 2.0 Flash (MID) │  LLM Gateway · RAG · MCP executor
              │  Sarvam Saaras (Agri)   │  INTERNAL ONLY
              │  Gemini 2.5 Pro (FRON.) │
              └─────────────────────────┘
```

Supporting runtime services extend, but do not replace, the four core ownership boundaries:

- **oauth-vault** (Python FastAPI, port 8130): OAuth token custody and refresh for CTG-mediated calls.
- **WAOOAW Billing Engine** (Python FastAPI, port 8140): prepaid wallet, pricing, metering, procurement, payment, and reconciliation controls.
- **Constitutional Tool Gateway:** shared Python library, not a separately deployed service.

**Evidence boundary:** the services above are implemented and tested in repository scope. This status does not by itself assert deployment, production operation, or customer proof.

→ `architecture/reference/COMPONENT-QUICK-REF.md` · `architecture/reference/proto/constitutional_service.proto`

### 4.3 LLM Provider Strategy — Conscious, DPDPA-Primary (ADR-029)

The platform uses a **Provider Selection Engine** (PSE) that applies rule-based filtering (DPDPA compliance, language requirements, plan tier) followed by performance-based ranking (composite score from 1h rolling latency + success rate data). The platform is conscious about its API choices — provider selection is never static.

| Tier | Primary | Agricultural override | Fallback |
|---|---|---|---|
| LOCAL (₹0) | Ollama Llama 3.2 3B | AI4Bharat IndicBERT | — |
| MID_TIER | Google Gemini 2.0 Flash (Mumbai) | Sarvam AI Saaras (India) | Azure GPT-4o-mini (UAE) |
| FRONTIER | Google Gemini 2.5 Pro (Mumbai) | — | Azure GPT-4o (UAE) |
| STEWARD | Always FRONTIER (bypasses PSE — C-068) | — | — |

**DPDPA compliance:** Google Vertex AI `asia-south1` (Mumbai) keeps all data in India — the strongest regulatory position. Azure UAE North retained as fallback with Microsoft DPA.

→ `adr/ADR-029-multi-provider-llm-strategy.md` · `infrastructure/postgres/init/08-provider-performance.sql`

### 4.4 Steward Interface Design (C-068)

Yogesh, Sujay, and Ojal interact with the platform exclusively via **chat** — web or WhatsApp. They never touch code, markdown files, or GitHub directly. The **WAOOAW AI Agent — Steward Assistant** has full constitutional context and executes GitHub API actions on their behalf.

- **Yogesh** — approvals queue, constitutional claims, cost vs C-067 ceiling, active blockers
- **Sujay** — agent simulation grades, C-049 escalation signals, prompt improvement via Prompt Workspace (chat → simulate → Grade A → PR auto-created)
- **Ojal** — C-048/C-049 event log, compliance reports, Constitutional Blocker filing (form → auto-creates blocker file + GitHub Issue)

Entry point: `ops.waooaw.ai` — separate subdomain, not linked from any customer-facing page, Google OAuth allowlist of exactly 3 accounts (C-068: Steward Access Isolation).

→ `architecture/reference/steward-interface.md` · `knowledge/claims/C-068.md`

---

## 5. Development Approach

### 5.1 Constitutional Traceability — The Full Chain (C-059 + C-073)

Every line of code traces back to the constitution. Not as a convention — as a machine-readable annotation.

```
Constitution
    → Claim C-041 (Tool Authorization — LAW)
    → IB-009 Work Contract (authorizes this sprint)
    → Component spec: ce-validate-action-evaluators.md §C-041 Evaluator
    → Source file: src/constitutional-engine/Evaluators/C041Evaluator.cs
      [ConstitutionalClaim(claims: new[]{"C-041"}, ibItem:"IB-009",
       spec:"architecture/reference/ce-validate-action-evaluators.md")]
    → CCT: tests/constitutional/test_cct_ce_01_tool_authorization.py
      @pytest.mark.cct(code="CE", sequence=1, claim="C-041")
    → OTel span: waooaw.claim_id = "C-041"
    → DB: constitutional.audit_records.constitutional_basis = "C-041"
```

**Amendment detection:** When `knowledge/claims/C-041.md` changes in a PR, CI runs `scripts/scan-traceability.py --amended-claims` and surfaces every source file tagged with `C-041` for reviewer attention.

→ `architecture/reference/TRACEABILITY-PROTOCOL.md` · `src/constitutional.py` · `scripts/scan-traceability.py`

### 5.2 Coding Standards — Five Dimensions (C-072)

Tools decide style. Agents decide logic. No debates.

| Dimension | .NET 9 | Python 3.12 | TypeScript |
|---|---|---|---|
| **Cosmetic** | CSharpier (opinionated formatter) | Ruff format | Biome |
| **Quality** | Roslyn analyzers + StyleCop (-warnaserror) | mypy strict + Ruff lint | Biome lint + tsc strict |
| **Security** | Bandit patterns via SonarAnalyzer; no sync-over-async | Bandit HIGH/CRITICAL blocks PR; no f-string SQL | Biome XSS rules; no `any` |
| **Observability** | Mandatory OTel spans: `waooaw.{service}.{operation}` | structlog contextvars | — |
| **Unit tests** | AAA pattern; no Thread.Sleep(); hypothesis property tests | pytest + hypothesis | Vitest + Testing Library |

→ `standards/CODING-STANDARDS.md` · `.editorconfig` · `pyproject.toml` · `web/biome.json`

### 5.3 Quality Framework — Seven Layers (C-071)

Quality is constitutional. No gate bypass. No exception.

```
Layer 7: Chaos (Azure Chaos Studio — monthly)
Layer 6: Security DAST (OWASP ZAP — weekly in production)
Layer 5: Performance (k6 — Emergency Stop ≤250ms P99 constitutional floor)
Layer 4: Accessibility (axe-playwright — WCAG 2.1 AA — every QA deploy)
Layer 3: E2E + Acceptance Scenarios (Playwright + DeepEval — Grade A required)
Layer 2: Integration + Contract (testcontainers + Schemathesis — every merge)
Layer 1: Unit + SAST + CCTs (xUnit/pytest/Vitest — every PR commit)
```

**Acceptance Scenarios — Grade A required in every environment:**
AS-001 Dr. Mehta (DMA) · AS-003 Rahul (Trading) · AS-005 Suresh (Agricultural) · AS-006 Priya (Tutor)

→ `tests/QA-STRATEGY.md` · `tests/QA-POLICY.md` · `tests/QA-CHECKLIST.md`

### 5.4 Cloud Deployment Strategy

WAOOAW builds one signed exact-seven release and deploys its immutable OCI digests through
environment-isolated Azure Container Apps infrastructure. Environment configuration, identities and
Key Vault references remain external to images. Deployment fails closed on authorization, release,
cost, plan, security, health, cleanup or evidence failure.

**Canonical deployment handbook and FAQ:**

→ `architecture/reference/pipeline/azure-deployment-topology.md#deployment-operator-handbook`

Use that handbook for deployment strategy, component boundaries, tool ownership, identity and
database authority, exact workflow sequencing, Terraform exit codes, plan provenance, migration
ordering, evidence requirements, failure diagnosis, operator checklists, and next-agent handoff.
Do not infer deployment behavior from an isolated workflow log or an older run.

This section is an operator routing summary, not a second cloud specification. The normative design,
environment invariants, private-runner topology, promotion and rollback contract are owned only by
`architecture/reference/pipeline/azure-deployment-topology.md`. Current execution status is owned by
`constitution/PROJECT_STATE.md` and the assigned Work Contract; immutable run details remain in the
GOAL-006 finalization evidence.

#### Active Workflow Graph

| Surface | Single responsibility |
|---|---|
| `.github/workflows/ci.yaml` | Test, scan, build, attest and publish the current-main exact-seven release. |
| `.github/workflows/deploy.yaml` | Sole manual application deployment entry for `demo`, `uat` and `prod`; selects the trusted current-main release and delegates execution. |
| `.github/workflows/environment-deployment.yaml` | Reusable environment deployment engine using environment-derived private runners, OIDC, external configuration, Terraform policy, cost controls and always-run cleanup. |
| `.github/workflows/environment-deployment-verification.yaml` | Independent environment verification of the release, live inventory, revisions, functional probes and returned URL. |
| `.github/workflows/private-runner-infrastructure.yaml` | Preview, apply and qualify operations for private-runner Deployment Stacks and private Storage/Terraform access. |
| `.github/workflows/private-runner-image.yaml` | Build, scan and attest the immutable private-runner image when image inputs change. |
| `.github/workflows/workload-lease-reconciliation.yaml` | Environment lease expiry and zero-idle reconciliation. |

PR #371 removed the temporary `deploy-demo.yaml` wrapper and deny-only `promote.yaml`. PR #388 moved
offline release qualification into CI and private-path qualification into the runner infrastructure
workflow. Do not recreate project-phase or evidence-only wrappers. Approval and environment boundaries
belong in the canonical entry, protected GitHub Environments and executable contracts.

#### Current Posture

| Environment | Verified state | Authority boundary |
|---|---|---|
| Demo | Prior exact-six deployment accepted; exact-seven DMA migration is code-prepared and awaits authorized execution. | Further mutation requires current authority. |
| UAT | Prior exact-six deployment accepted; exact-seven promotion has not been executed. | Evidence is a Production-readiness input, not Production authority. |
| Production | Terraform and runner blueprints are code-prepared; runner remains inactive. | Plan, apply, DNS, customer traffic and acceptance require separate Founder authorization. |

Operator entry point:

```bash
# Read-only change preview for an authorized environment
gh workflow run deploy.yaml --ref main -f environment=demo -f execution=plan

# Apply only with exact current environment/provider authority
gh workflow run deploy.yaml --ref main -f environment=demo -f execution=apply \
  -f access_ipv4=<founder-browser-public-ipv4>
```

The operator never supplies a release SHA or artifact ID. `deploy.yaml` resolves the successful
current-main CI artifact and reusable workflows verify the same release identity. Production remains
dark and plan-only until its separately accepted prerequisites and authorization exist.

→ `architecture/reference/pipeline/azure-deployment-topology.md` ·
`constitution/PROJECT_STATE.md` · `work-contracts/WC-076-goal006-phase3-execution.md` ·
`goals/GOAL-006-cloud-platform-finalization-evidence.md`

### 5.5 Database Architecture — Three Constitutional Schemas

```
constitutional/   Audit Ledger — append-only (C-007). audit_records, authority_licenses.
                  NO UPDATE, NO DELETE. Ever. RLS-exempt (constitutional records belong to the institution).

business/         Customer data — CRUD with Row-Level Security. employment_contracts,
                  customers, billing_events, usage_ledger. Tenant-isolated via SET LOCAL app.tenant_id.

professional/     Professional Experience Ledger — agent-owned, portable.
                  agent_prompts (runtime prompt store, DB-seeded from .md files — ADR-028),
                  trust_ledger (trust score per agent-customer pair),
                  improvement_proposals (Self-Improvement Analyst output — C-069).

institutional/    WAOOAW IP — aggregate intelligence, not customer data.
                  provider_dispatch_events (PSE performance tracking — ADR-029),
                  pse_provider_ranking (materialized view — conscious provider selection),
                  quality_metrics (CI run metrics — C-071 self-improvement loop).
```

→ `infrastructure/postgres/init/` (01-schemas through 08-provider-performance)

### 5.6 Autonomous Execution Engine

WAOOAW builds its own platform the same way it serves its customers — through AI agents operating under constitutional governance. Agents author the work, but the Founder reviews and merges every pull request: no agent merges its own work, and nothing reaches `main` without that Founder decision. When the autonomous pipeline is enabled, a GitHub automation wakes up every two hours, reads a work plan (called a Work Contract), picks the next task, writes the code, opens a pull request for review, and updates a progress log. The founders are notified at milestones that matter — gate closures, constitutional changes, or when the automation encounters a genuine blocker it cannot resolve on its own.

The process is governed by the same constitutional rules the platform enforces for customer agents. Every code file must declare which specification it implements and which constitutional principle it upholds. Every commit must reference the backlog item that authorised it. No code can be merged without passing a set of Constitutional Compliance Tests — automated checks that verify the platform cannot accidentally violate its own principles such as Evidence First or Emergency Stop. The review of each pull request is performed by the Founder, who alone merges it; agents perform author review of their own work but never approve or merge it. The founders retain one absolute control: a single flag in a text file (`AUTONOMOUS_HALT: true`) that, if set by any of the three stewards, stops all autonomous execution immediately.

The practical result is that a founder can authorise a sprint and then spend their time on one thing only: reviewing and merging the pull requests the agents propose, without writing a line of code. Deployment is a separate Founder act. The constitution ensures the institution builds itself correctly.

**Self-healing capability (operational from 2026-07-27):** When the autonomous runner encounters a compiler error it has never seen before, the Monitor Agent automatically generates a fix handler using a cheap AI model (Haiku, ~$0.001), validates and tests it, commits it to the repository, and uses it from the very next run. The platform repairs its own diagnostic intelligence without any human intervention.

### 5.7 Institution Operating Model

The platform is governed by three constitutional documents beyond the Constitution itself:

- **WIOM** (`constitution/WIOM.md`) — Institution Operating Model: how WAOOAW as an institution operates, charters institutions (INST-001 through INST-014), and governs itself.
- **GEOM** (`constitution/GEOM.md`) — Goal Execution Operating Model: how every piece of work is registered as a Goal, executed through a 16-step Engineering Execution Model, and closed with evidence. Every autonomous sprint run is a Goal.
- **INSTITUTION-REGISTRY** (`constitution/INSTITUTION-REGISTRY.md`) — 14 chartered institutions: Constitutional Engine (INST-001), Business Platform (INST-002), Professional Runtime (INST-003), AI Runtime (INST-004), Runtime Implementation Professional (INST-010), Goal Orchestrator (INST-013), RepoNav Engineering Intelligence (INST-014), and more.

The Goal Orchestrator (INST-013) is the AI institution that coordinates all autonomous work. It understands goals, routes them to the right institutions, monitors execution, and triggers remediation cascades (L1 retry → L2 research → L3 redesign → Founder) when work stalls — with the Founder as the last resort, not the first escalation.

→ `.github/workflows/autonomous-sprint.yaml` · `scripts/autonomous_sprint_runner.py` · `constitution/PROJECT_STATE.md` (SPRINT_STATE_MACHINE)

---

## 6. Technology Stack

| Layer | Technology | Version | Decision |
|---|---|---|---|
| Constitutional Engine | .NET 9 / gRPC | 9.0 | ADR-001, ADR-016 |
| Business Platform | .NET 9 / REST | 9.0 | ADR-002, ADR-016 |
| Professional Runtime | Python 3.12 / FastAPI | 3.12 | ADR-016 |
| AI Runtime + PSE | Python 3.12 / FastAPI | 3.12 | ADR-016, ADR-029 |
| Web Portal | Next.js 14 / TypeScript | 14 | ADR-017 |
| Database | PostgreSQL 16 + pgvector | 16 | ADR-011, ADR-019 |
| Identity | Keycloak 25.0.6 | 25.0.6 | ADR-008 |
| Workflow engine | Temporal (self-hosted dev → Cloud prod) | 1.24 | ADR-015, ADR-018 |
| LLM PRIMARY | Google Vertex AI (Gemini 2.0 Flash / 2.5 Pro) | — | ADR-029 |
| LLM AGRI | Sarvam AI Saaras | 1.0 | ADR-029, C-042 |
| LLM LOCAL | Ollama + Llama 3.2 3B + AI4Bharat IndicBERT | — | ADR-024, ADR-029 |
| LLM FALLBACK | Azure OpenAI (UAE North) | gpt-4o-mini/gpt-4o | ADR-003, ADR-029 |
| Infrastructure | Azure Container Apps (Consumption) | — | ADR-010, ADR-027 |
| IaC | Terraform + AzureRM 3.110 | 1.7+ | ADR-010 |
| CI/CD | GitHub Actions | — | ADR-013 |
| Observability | OTel → Jaeger (dev) / Azure Monitor (cloud) | — | ADR-009 |
| Payments | Razorpay Subscriptions | — | ADR-022 |
| WhatsApp | Meta WABA | — | ADR-023 |

---

## 7. Key File Map

| What you need | Where to find it |
|---|---|
| **Start here (agent onboarding)** | `constitution/AGENT-ENTRY.md` |
| Constitutional law | `constitution/CONSTITUTION.md` |
| Engineering operating system | `constitution/GENESIS.md` |
| All 73 claims (compact index) | `knowledge/index.md` |
| Individual claim detail | `knowledge/claims/C-NNN.md` |
| All 29 ADRs (one-line each) | `adr/ADR-INDEX.md` |
| Current platform state | `constitution/PROJECT_STATE.md` |
| Active work queue | `constitution/INSTITUTIONAL_BACKLOG.md` |
| **DMA agent spec** | `architecture/reference/agents/digital-marketing-agent.md` |
| **Trading agent spec** | `architecture/reference/agents/trading-agent.md` |
| **Agricultural agent spec** | `architecture/reference/agents/agricultural-advisor-agent.md` |
| **Private Tutor agent spec** | `architecture/reference/agents/private-tutor-agent.md` |
| Constitutional DNA (all agents) | `architecture/reference/agents/CONSTITUTIONAL_DNA.md` |
| New agent authoring | `architecture/reference/agents/AGENT-AUTHORING-GUIDE.md` |
| CE evaluator design | `architecture/reference/ce-validate-action-evaluators.md` |
| Steward interface design | `architecture/reference/steward-interface.md` |
| LLM provider strategy | `adr/ADR-029-multi-provider-llm-strategy.md` |
| Traceability protocol | `architecture/reference/TRACEABILITY-PROTOCOL.md` |
| QA strategy | `tests/QA-STRATEGY.md` |
| QA policy + gates | `tests/QA-POLICY.md` |
| Coding standards | `standards/CODING-STANDARDS.md` |
| DB schema (all migrations) | `infrastructure/postgres/init/` |
| Terraform (all environments) | `infrastructure/terraform/` |
| **Deployment handbook and FAQ** | `architecture/reference/pipeline/azure-deployment-topology.md#deployment-operator-handbook` |
| Deployment workflows | `.github/workflows/deploy.yaml` and `.github/workflows/environment-deployment*.yaml` |
| PMO program plan | `pmo/PROGRAM-PLAN.md` |
| Founder actions outstanding | `security/FOUNDER-ACTIONS.md` |
| Simulation walkthrough (DNA) | `simulation/SIM-018-constitutional-dna-inheritance-walkthrough.md` |

---

## 8. Operating Commands

### Local Development

```bash
cp .env.example .env          # add real credentials
./scripts/setup.sh            # starts all services via docker compose

# Test JWT
export TOKEN=$(./scripts/get-dev-token.sh)
curl -H "Authorization: Bearer $TOKEN" http://localhost:5001/health

# Seed agent prompts (after .md files have PROMPT: markers)
python scripts/seed-prompts.py --env dev --dry-run

# Traceability scan
python scripts/scan-traceability.py --changed-only
python scripts/scan-traceability.py --claim C-041
```

### Autonomous Batch Runs — Code Generation

The autonomous sprint runner operates in four modes. Full specification: `adr/ADR-041-autonomous-batch-operating-model.md` and `standards/AUTONOMOUS-PIPELINE-STANDARD.md §11`.

#### How a Batch Run Works

```
PLAN (₹0)     → validates dependency graph, checks C-086 SIM, estimates LLM calls
     ↓ PASS
EXECUTE / RESUME → processes tasks in dependency order, writes heartbeat + task state
     ↓ always
CLOSE (₹0)    → appends to failure registry, updates sprint state, opens/closes PR
```

**EXECUTE** runs all pending tasks from scratch.
**RESUME** detects a prior partial run (via heartbeat), skips `done` tasks, retries `failed_structural` tasks only. Use after a container kill or PARTIAL result.

#### Triggering a Run

```bash
# Via GitHub Actions (primary path — runs every 3 hours or on dispatch)
gh workflow run autonomous-sprint.yaml -f sprint_name=WC-027

# Via Docker (local / debug)
docker compose --profile sprint run --rm sprint-runner

# Force a specific task (skips dependency check, useful for re-running a failed subtask)
docker compose --profile sprint run --rm sprint-runner --force-task WC027-02
```

#### Reading Batch Status

```bash
# Current sprint state (halt flag, failure counters, current sprint)
python3 scripts/sprint_state.py get

# Task progress (WC file is the authoritative source)
grep "| WC027" work-contracts/WC-027-wbe-s3-markup-engine.md

# Failure history for this sprint
python3 -c "
import json
entries = [json.loads(l) for l in open('logs/failure-registry.jsonl') if l.strip()]
for e in entries:
    if 'WC027' in e.get('sprint',''):
        print(e['subtask_id'], e['result'], e.get('error_codes'))
"
```

#### Task Status Values (WC file)

| Status | Meaning | What to do |
|---|---|---|
| `pending` | Not yet attempted | Runs automatically next batch |
| `in-progress` | Started — container may have been killed | RESUME detects and reclassifies |
| `done` | All gates passed | Skipped on RESUME — never re-executed |
| `failed_structural` | Compile/ruff/LLM gate failure | Retried next run with failure context |
| `failed_transient` | API timeout / rate limit | Retried same run automatically |
| `failed_terminal` | Constitutional violation / confirmed spec gap | `autonomous_halt=true` — requires Founder review |
| `skipped_cascade` | Upstream task failed | Retried automatically when root cause passes |

#### Error Codes and Actions

| Code | Severity | Action |
|---|---|---|
| `LLM_IMPORT_VIOLATION` | STRUCTURAL | Auto-retry. LLM invented an import not in scaffold. Closed-world constraint re-enforced. |
| `PTR_GATE_FAILURE` | STRUCTURAL | Auto-retry. TIS references symbol not in workspace index. |
| `COMPILE_GATE_FAILURE` | STRUCTURAL | Auto-retry with error context. |
| `LLM_NO_RESPONSE` / `API_TIMEOUT` / `RATE_LIMIT` | TRANSIENT | Auto-retry same run with backoff. Never halts. |
| `WRITE_BOUNDARY_VIOLATION` | TERMINAL | **HALT.** LLM attempted write outside `src/`/`tests/`. Requires investigation. |
| `SPEC_GAP` | TERMINAL | **HALT.** GitHub Issue opened. EA/SA/Founder review required. |
| `CONTAINER_KILLED` | STRUCTURAL (auto-detected) | Auto-detected via heartbeat mismatch. RESUME handles. |

#### Manual Recovery

```bash
# After a TERMINAL failure — investigate, then reset
python3 scripts/sprint_state.py set autonomous_halt false
python3 scripts/sprint_state.py set consecutive_failures 0
git add constitution/PROJECT_STATE.md && git commit -m "fix(pm): reset halt after investigation"
git push origin main

# Run completion protocol after a container kill (CLOSE never ran)
python3 scripts/complete_sprint.py --dry-run   # inspect first
python3 scripts/complete_sprint.py             # apply state + registry
```

#### Cost Model

| Scenario | LLM calls vs. baseline |
|---|---|
| Fresh sprint, all tasks pending | N calls (baseline) |
| RESUME after 1 subtask failure | Only failed + downstream tasks — 40–67% savings |
| RESUME after container kill (tasks were in-progress) | Same as partial failure — good work preserved |
| PLAN mode validation | ₹0 — zero LLM spend |
| Infra failure (API timeout) | Auto-retry same run — no wasted sprint |

---

### Sprint Operations (Founder)

```bash
# Start implementation sprint (IB-009)
# → Create GitHub Issue using IB Implementation template
# → Assign to @copilot
# → Label: type:implementation, office:runtime-professional, gate:G5

# Approve a PR (constitutional Tier 3)
# → Comment on PR: /approved

# Request architectural review
# → Comment on PR: @copilot review this PR as the Enterprise Architect

# Platform status report
@copilot You are Platform Delivery Tracker. Status report.
```

### Steward Operations (Yogesh / Sujay / Ojal)

```
Entry: https://ops.waooaw.ai  (hidden URL — Google OAuth, 3 accounts only)
Chat:  "What's pending my approval?"
       "Run DMA simulation for Dr. Mehta"
       "Generate this week's compliance report"
       "Is the platform safe to take a new customer today?"
```

---

## 9. Founder Actions Outstanding

**P0 — Do before any live customer:**

| ID | Action | Unlocks | Time |
|---|---|---|---|
| **FA-021** | GCP project + Vertex AI SA key → Azure Key Vault | Gemini as primary LLM (Sprint 015 AI Runtime integration tests + test/demo env). Not needed for Sprints 011–014. | 2h |
| **FA-022** | sarvam.ai Saaras API key → Azure Key Vault | Agricultural Grade A regional language | 1h |
| **FA-002** | Meta Business Manager verification | WhatsApp WABA, DMA Instagram ads | 2-4 weeks |
| **FA-003** | Azure OpenAI UAE North (GPT-4o + GPT-4o-mini) | Fallback LLM chain | 1h |
| **FA-005** | Acknowledge `TRADING/EXECUTION/ESCALATION_DECISION` | Trading agent implementation unblocked | 5 min |

→ Full list: `security/FOUNDER-ACTIONS.md`

---

## 10. The Governing Sequence

```
Constitution → GENESIS → 73 Claims → 29 ADRs → Agent Specifications
                                                         ↓
                              Constitutional DNA (3 instincts — C-070)
                                                         ↓
                              IB-009 AUTHORIZED → Implementation sprint
                                                         ↓
                              @constitutional annotations in source
                                                         ↓
                              CCTs pass → Grade A simulations → QA deploy
                                                         ↓
                              Evidence in constitutional.audit_records
                                                         ↓
                              Trust ledger → Autonomy earned → Better outcomes
                                                         ↓
                              Self-Improvement Analyst → Quality proposals → Sujay
                                                         ↓
                              Platform improves. Constitution holds. Trust grows.
```

> The institution must exist before the software. Architecture exists to faithfully embody the institution — not define it. The software is one embodiment. The institution is the enduring asset.

---

*WAOOAW AI Agent — Platform IT Expert maintains this README.*
*Yogesh Khandge ratifies changes to the governing sequence and founding vision.*
*Last updated: v0.90.0 · 2026-07-19*

---

## Operating Commands

> These are the only commands needed to operate the full GitHub-grounded agent model.
> The constitutional framework handles all sequencing, validation, and governance.

### Development Environment

```bash
# Initial setup (one-time)
cp .env.example .env          # edit .env with real values
./scripts/setup.sh            # brings up the full local stack

# Get a local dev JWT for API testing
./scripts/get-dev-token.sh                     # prints access_token
./scripts/get-dev-token.sh --full              # prints full JSON response
export TOKEN=$(./scripts/get-dev-token.sh)
curl -H "Authorization: Bearer $TOKEN" http://localhost:5001/api/v1/employment/contracts
```

### Sprint Operations (Founder commands)

```bash
# ── Sprint Start ──────────────────────────────────────────────────────────────
# 1. Activate Product Owner (Office 11) — produces sprint plan
@copilot You are Product Owner. Produce Sprint Plan for Sprint N.

# 2. Founder approves sprint plan (comment on the sprint plan issue)
/approved

# ── Sprint Execution ──────────────────────────────────────────────────────────
# Create an issue using the IB Implementation template, then assign it:
# GitHub UI: Issues → New Issue → "IB — Implementation Task" → fill form → Assign to @copilot

# Or via CLI:
gh issue create --repo dlai-sd/waooaw-platform \
  --template "ib-implementation.yml" \
  --title "[IB-009] Foundation Implementation" \
  --assignee "@copilot" \
  --label "type:implementation,office:runtime-professional,sprint:1,gate:G5"

# ── Constitutional Review ──────────────────────────────────────────────────────
# After CI passes on a PR, request review (comment on the PR):
@copilot review this PR as the Enterprise Architect

# ── Raise a Constitutional Blocker ────────────────────────────────────────────
gh issue create --repo dlai-sd/waooaw-platform \
  --template "constitutional-blocker.yml" \
  --title "[CB-NNN] Missing input: ..." \
  --label "constitutional-blocker,priority:critical"
```

### Platform Status (Platform Delivery Tracker — Office 12)

```bash
# On-demand status report via GitHub Actions
gh workflow run pm-report.yaml --repo dlai-sd/waooaw-platform

# Narrative status report via Copilot (comment anywhere in GitHub)
@copilot You are Platform Delivery Tracker. Status report.

# View the live platform status issue
gh issue list --repo dlai-sd/waooaw-platform --label "platform-status"
```

### CI/CD Pipeline

```bash
# The pipeline runs automatically on PR and merge.
# To manually trigger the PM report:
gh workflow run pm-report.yaml

# View latest build and constitutional gate results
gh run list --repo dlai-sd/waooaw-platform --workflow "ci.yaml" --limit 5

# View current image tags in GHCR
gh api /orgs/dlai-sd/packages/container/constitutional-engine/versions --jq '.[0:3]'
```

### Agent Label Reference

When creating GitHub Issues, use these labels to route agents correctly:

| Label prefix | Values | Purpose |
|---|---|---|
| `type:` | `implementation`, `architecture`, `constitutional-blocker`, `sprint-plan` | Issue category |
| `office:` | `runtime-professional`, `enterprise-architect`, `solution-architect`, `data-architect`, `platform-architect`, `security-architect`, `business-architect`, `constitutional-analyst` | Executing office |
| `component:` | `constitutional-engine`, `business-platform`, `professional-runtime`, `ai-runtime`, `web`, `infrastructure`, `platform-ops` | Component affected |
| `domain:` | `d1-hire`, `d2-govern`, `d3-execute`, `d4-authority`, `d5-terminate`, `d6-platform`, `d7-portal`, `d8-cs-agents`, `nfr-security`, `nfr-performance`, `nfr-cost`, `nfr-observability` | Capability domain |
| `gate:` | `G5`, `G5-parallel`, `G5-prerequisite`, `post-G5` | Gate authorization |
| `sprint:` | `sprint:1`, `sprint:2`, ... | Sprint number |
| `status:` | `waiting`, `in-progress`, `blocked`, `done`, `approved` | Current state |

---

## Repository Purpose

This repository does not exist to produce software.

It exists to discover, govern, derive, and embody the constitutional institution known as WAOOAW.

Software is one embodiment.

The institution is the enduring asset.

---

## What WAOOAW Is

> **WAOOAW is an institution that enables organizations to employ autonomous digital professionals under constitutional governance.**

WAOOAW stands for Ways Of Working for the Autonomous World.

---

## The Four Founding Discoveries

**Discovery 1 — Constitutional Governance**

The problem is not building autonomous systems. The problem is governing delegated professional judgment with legitimacy. This became the purpose of WAOOAW.

**Discovery 2 — Constitutional Discovery Engineering (CDE)**

Requirements are not invented. They are discovered through structured confrontation between reality and constitutional principles. This became the development methodology.

**Discovery 3 — Decision Space**

Decision Space is the constitutional primitive. Not actions. Not authority. Not employment. Everything else is a consequence of Decision Space. This became the architectural primitive.

**Discovery 4 — Institution Before Implementation**

The institution must exist before the software. Architecture exists to faithfully embody the institution — not define it. This became the engineering philosophy.

---

## The Engineering Method

> We do not begin with solutions.
>
> We begin with reality.
>
> We discover constitutional behavior through cases.
>
> We deliberate before we govern.
>
> We govern before we architect.
>
> We architect before we implement.
>
> We implement only what the institution has already earned.
>
> And when reality contradicts us, we change our understanding before we change our confidence.

---

## Naming Evolution

The vocabulary of WAOOAW evolved through Constitutional Discovery. Each name reflects a reduction toward a more fundamental abstraction.

```
Agent                 →  Digital Professional
Task                  →  Delegated Judgment
Permission            →  Licensed Decision Space
Employment            →  Delegation of Decision Space Occupancy
Trust Score           →  Trust Ledger
Simulation            →  Constitutional Discovery Case
Gap                   →  Constitutional Discovery
NFR                   →  Architectural Driver
Repository            →  Legal Record of the Institution
Architecture          →  Engineering Derivation of the Institution
Implementation        →  Embodiment
```

> **Vocabulary changes are constitutional events. New terminology shall not be introduced unless it reduces ambiguity or reveals a more fundamental abstraction than the term it replaces.**

---

## Current Institutional State

### Governing Documents

| Document | Purpose | Status |
|---|---|---|
| constitution/CONSTITUTION.md | The law. v1.2 — 17 Articles, 4 Amendments | Ratified |
| constitution/GENESIS.md | Engineering operating system. Parts 01–04 | Active |
| constitution/ORGANIZATION.md | Constitutional organization. 10 offices, 7 attributes each | Ratified — G1 ✓ |
| constitution/RED_TEAM.md | Constitutional Audit. 11 attacks. 0 failures | Complete |

### Constitutional Discovery Corpus

| Artifact | Constitutional Stress | Status |
|---|---|---|
| simulation/001 — Dr. Mehta Dental Clinic | Trust, lifecycle, shadow authority | Complete |
| simulation/002 — Sana Beauty Artist | Creative identity, seasonal employment | Complete |
| simulation/003 — High-Frequency Trading | Time, irreversibility, physics constraints | Complete |
| simulation/PRECEDENTS.md | CP-001 to CP-003 ratified; ECI-001, ECI-002 emerging | Active |

### Constitutional Confidence

```
Cases Executed:                 3
Constitutional Discoveries:    18
Precedents Ratified:            3
Constitutional Amendments:      4
Emerging Interpretations:       2
Under Deliberation:            15
Known Contradictions:           0
```

---

## Engineering Readiness

```
Gate G0   Institution                  ✓ Complete
Gate G1   Engineering Organization     ✓ Complete
Gate G2   Knowledge System             ○ Not Started
Gate G3   Reference Architecture       ⊘ Blocked (requires G2)
Gate G4   Technology Architecture      ⊘ Blocked (requires G3)
Gate G5   Reference Runtime            ✗ Prohibited
Gate G6   Reference Product            ✗ Prohibited
Gate G7   Marketplace                  ✗ Prohibited

Current Authorized Activity:
  Constitutional Analyst:  AUTHORIZED — produce knowledge claims (IB-001)
  All other offices:       WAITING — blocked by gate sequence
  Architecture work:       PROHIBITED until Gate G3
  Implementation work:     PROHIBITED until Gate G5
```

---

## What Comes Next — Epoch 2

The first Constitutional Office to become operational is the **Constitutional Analyst**.

Not a hire. An office activation.

The Constitutional Analyst processes the entire institutional corpus — Constitution, GENESIS, Cases, Precedents, Red Team — and produces typed, atomic, traceable claims in `knowledge/claims/`.

When Gate G2 passes — when the Enterprise Architect can derive reference architecture from knowledge without asking the Founder — Epoch 3 begins.

Architecture will be derived from knowledge. Technology will be derived from architecture. Runtime will be derived from technology. The software will be one embodiment of what the institution has already discovered.

---

## Governing Sequence

```
Constitution → GENESIS → Organization → Knowledge → Architecture → Implementation
```

No step may be skipped. No step may begin before the previous is approved.

---

*Founding Corpus v1 is ratified. The Constitutional Analyst is authorized to begin.*
